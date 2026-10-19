# ===========================================
# ProjektHAI — SUPER KOLEKTOR, krok 1: swiece 1m Binance przez WebSocket (2026-10-19)
# ===========================================
# DLACZEGO ("niech kolektor sam zbiera wszystkie dane, a instancje tylko to, co niezbedne do handlu")
# FNL (98 monet x 5m co 5 min) i ZBR (98 x 1m co minute) pytaly Binance REST same, z jednego IP, razem z kolektorami
# z crona (przeplyw zlecen o :30). 19.10 o 9:30:59 i 12:30:59 Binance zablokowal caly serwer (HTTP 429): FNL 397 odmow.
# Kolektor slucha strumienia kline_1m dla wszystkich monet JEDNYM polaczeniem WebSocket (strumien nie zjada limitu
# zapytan) i odklada swiece do RAM. Zapytania REST tylko do dociagniecia historii przy starcie i dziur po rozlaczeniu.
#
# WYJSCIE: /dev/shm/hai_kolektor/1m/{MONETA}.json  (MONETA jak w nazwie kontraktu Binance: BTC, 1000PEPE, ...)
#   {"t": [...], "o": [...], "h": [...], "l": [...], "c": [...], "v": [...]   <- ZAMKNIETE swiece 1m, rosnaco, do 720 (12 h)
#    "biez": [t, o, h, l, c, v] albo null                                    <- swieca biezaca (dolek na zywo)
#    "akt": ms ostatniej aktualizacji}
#   /dev/shm/hai_kolektor/status.json — stan polaczenia, liczniki, dziury.
# Czytanie: hai_common/dane_kolektora.py (z bezpiecznikiem wieku — stare dane = instancja pyta gielde jak dotad).
# Lista monet: data_warehouse/meta/symbole_binance98.json (te same 98 co instancje) — HAI_KOLEKTOR_LISTA nadpisuje.
import asyncio
import json
import logging
import os
import time
import urllib.request
from pathlib import Path

import websockets

KAT = Path(os.environ.get("HAI_KOLEKTOR_KAT", "/dev/shm/hai_kolektor"))
LISTA = os.environ.get("HAI_KOLEKTOR_LISTA", "/root/ProjektHAI/data_warehouse/meta/symbole_binance98.json")
WS = "wss://fstream.binance.com/market/stream?streams="      # stara trasa /stream nie wysyla danych (14.10)
REST = "https://fapi.binance.com/fapi/v1/klines?symbol={s}USDT&interval=1m&limit={n}"
TRZYMAJ = 720                  # swiec 1m w pamieci i w pliku (12 h)
ZAPIS_S = 1.0                  # co ile sekund zapis zmienionych monet
KONTROLA_S = 120               # co ile sekund szukanie dziur w zamknietych swiecach (i zaraz po kazdym polaczeniu)
log = logging.getLogger("kolektor")


def monety():
    s = json.load(open(LISTA))["symbole"]
    return sorted({x.split("/")[0] for x in s})


class Kolektor:
    def __init__(self, lista):
        self.lista = lista
        self.zam = {m: {} for m in lista}       # moneta -> {t: [t,o,h,l,c,v]} zamkniete
        self.biez = {m: None for m in lista}
        self.brudne = set(lista)
        self.st = {"start": time.time(), "polaczony": False, "wiadomosci": 0, "ostatnia_wiadomosc": None,
                   "polaczen": 0, "rest_zapytan": 0, "rest_429": 0, "dziury_naprawione": 0, "monet": len(lista)}
        self.przerwa_do = 0.0

    # ---------- REST: dociaganie historii ----------
    def rest(self, m, n):
        while time.time() < self.przerwa_do:
            time.sleep(1)
        time.sleep(0.15)                                  # ~6/s, waga 5 przy n>500 -> ok. 2000/min max, realnie raz na start
        try:
            with urllib.request.urlopen(urllib.request.Request(REST.format(s=m, n=n), headers={"User-Agent": "hai-kolektor"}),
                                        timeout=15) as r:
                k = json.loads(r.read())
            self.st["rest_zapytan"] += 1
        except Exception as e:
            if getattr(e, "code", None) in (418, 429):
                self.st["rest_429"] += 1
                self.przerwa_do = time.time() + 60
                log.warning(f"REST {getattr(e, 'code', '')} — przerwa 60 s")
            else:
                log.warning(f"REST {m}: {e}")
            return
        teraz = time.time() * 1000
        for x in k:
            t = int(x[0])
            sw = [t, float(x[1]), float(x[2]), float(x[3]), float(x[4]), float(x[5])]
            if t + 60_000 <= teraz:
                self.zam[m][t] = sw
            else:
                self.biez[m] = sw
        self.przytnij(m)
        self.brudne.add(m)

    def przytnij(self, m):
        z = self.zam[m]
        if len(z) > TRZYMAJ:
            for t in sorted(z)[:len(z) - TRZYMAJ]:
                del z[t]

    def dziury(self):
        """monety, ktorym brakuje minut w zamknietych swiecach (albo ostatniej zamknietej minuty)"""
        teraz = int(time.time() * 1000) // 60_000 * 60_000
        out = []
        for m in self.lista:
            ts = sorted(self.zam[m])
            if not ts or teraz - 60_000 - ts[-1] > 120_000 or any(b - a != 60_000 for a, b in zip(ts, ts[1:])):
                out.append(m)
        return out

    # ---------- zapis do RAM ----------
    def zapisz(self):
        (KAT / "1m").mkdir(parents=True, exist_ok=True)
        teraz = int(time.time() * 1000)
        for m in list(self.brudne):
            z = [self.zam[m][t] for t in sorted(self.zam[m])]
            d = {"t": [x[0] for x in z], "o": [x[1] for x in z], "h": [x[2] for x in z], "l": [x[3] for x in z],
                 "c": [x[4] for x in z], "v": [x[5] for x in z], "biez": self.biez[m], "akt": teraz}
            p = KAT / "1m" / f"{m}.json"; tmp = p.with_suffix(".tmp")
            tmp.write_text(json.dumps(d, separators=(",", ":"))); tmp.replace(p)
        self.brudne.clear()
        s = dict(self.st, akt=teraz, wiek_wiadomosci_s=(round(time.time() - self.st["ostatnia_wiadomosc"], 1)
                                                        if self.st["ostatnia_wiadomosc"] else None))
        p = KAT / "status.json"; tmp = p.with_suffix(".tmp")
        tmp.write_text(json.dumps(s)); tmp.replace(p)

    # ---------- WebSocket ----------
    def zdarzenie(self, msg):
        d = json.loads(msg).get("data") or {}
        k = d.get("k")
        if not k:
            return
        m = str(k.get("s", ""))[:-4]
        if m not in self.zam:
            return
        sw = [int(k["t"]), float(k["o"]), float(k["h"]), float(k["l"]), float(k["c"]), float(k["v"])]
        if k.get("x"):
            self.zam[m][sw[0]] = sw
            self.przytnij(m)
            self.biez[m] = None
        else:
            self.biez[m] = sw
        self.brudne.add(m)
        self.st["wiadomosci"] += 1
        self.st["ostatnia_wiadomosc"] = time.time()

    async def ws(self):
        url = WS + "/".join(f"{m.lower()}usdt@kline_1m" for m in self.lista)
        retry = 0
        while True:
            try:
                async with websockets.connect(url, ping_interval=20, ping_timeout=10, max_size=2 ** 22) as w:
                    self.st["polaczony"] = True; self.st["polaczen"] += 1; retry = 0
                    log.info(f"WS polaczony ({len(self.lista)} monet)")
                    # minuta miedzy historia z REST a pierwszym zdarzeniem WS (i kazda przerwa w polaczeniu) nie dostaje
                    # zdarzenia "zamknieta" — kontrola dziur zaraz po polaczeniu (pierwsza wersja zostawiala 1 dziure)
                    self.ostatnia_kontrola = time.time() - KONTROLA_S + 75
                    async for msg in w:
                        self.zdarzenie(msg)
            except Exception as e:
                self.st["polaczony"] = False
                retry += 1
                log.warning(f"WS rozlaczony ({e}) — ponowienie za {min(2 ** retry, 30)} s")
                await asyncio.sleep(min(2 ** retry, 30))

    async def petla(self):
        self.ostatnia_kontrola = time.time()
        while True:
            await asyncio.sleep(ZAPIS_S)
            try:
                self.zapisz()
            except Exception as e:
                log.error(f"zapis: {e}")
            if time.time() - self.ostatnia_kontrola > KONTROLA_S:
                self.ostatnia_kontrola = time.time()
                dz = await asyncio.to_thread(self.dziury)
                for m in dz:
                    await asyncio.to_thread(self.rest, m, 120)
                if dz:
                    self.st["dziury_naprawione"] += len(dz)
                    log.info(f"dziury dociagniete: {len(dz)} monet")

    async def main(self):
        log.info(f"start: {len(self.lista)} monet, historia {TRZYMAJ} min z REST...")
        for m in self.lista:
            await asyncio.to_thread(self.rest, m, TRZYMAJ)
        self.zapisz()
        log.info("historia gotowa, WebSocket")
        await asyncio.gather(self.ws(), self.petla())


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    asyncio.run(Kolektor(monety()).main())
