# ===========================================
# ZBIORCZA — jedna instancja gra zlecenia pozostalych (2026-10-19, instancja ZBR)
# ===========================================
"""Strategia NIE liczy wlasnych sygnalow. Co obieg czyta ksiegi zlecen instancji zrodlowych (ZBR_ZRODLA,
tylko do odczytu) i przepisuje kazde nowe zlecenie do WLASNEJ ksiegi (ZBR_KSIEGA) razem z limitem, dokladka,
waznoscia i czasem trzymania zrodla. Plus longi hybrydy z pliku sygnalow LAB/LIV (hybryda_live.sygnal).

  wypelnienie  dolek swiecy 5m <= limit, liczone TYLKO na swiecach otwartych PO chwili, w ktorej ZBR zobaczyl
               zlecenie (zrodlo moglo je wystawic do 5 min wczesniej — tego kawalka nie bierzemy, uczciwie)
  moneta       jedna pozycja na monete; pierwsze wypelnione wygrywa, remis -> kolejnosc ZBR_ZRODLA. Gdy moneta
               zajeta, kopie innych zrodel czekaja, ale ich swiece licza sie dopiero od zamkniecia pozycji
  dokladka     tylko zrodla, ktore wygralo; obie nogi naraz gdy dolek przebil tez limit 2 (jak doktryna)
  stawka       ORDER_SIZE_USDT x (ORDER_SIZE zrodla / ZBR_BAZA_USDT) x siatka zrodla; hybryda x ZBR_HYBRYDA_MULT
  wyjscie      po czasie zrodla (HAI_MAX_TRZYMANIE_H z jego .env) — sygnal CLOSE stad; hybryda ZBR_HYBRYDA_H lub
               cel/stop 1,5 rozstepu (silnik, tp/sl pozycji). HAI_MAX_TRZYMANIE_H tej instancji = zabezpieczenie.

CO ZMIERZONE (tools/zbr_portfel.py, zbr_hybryda.py; raporty/archiwum/WYNIK_zbr_*): 98 monet, 2025-02..2026-08,
saldo 1000, stawka 10% bez dzwigni: +1265/rok model A, +631 model C, spadek -12/-15%; longi hybrydy -60/rok.
"""
import json
import logging
import os
import time
import urllib.request
from pathlib import Path
from typing import Any, Dict, Optional

from .base import BaseStrategy, StrategyResult
from .doktryna_atr import AKCJA, _dziennik, _licznik

logger = logging.getLogger(__name__)

ROOT = Path(os.environ.get("HAI_ROOT", "/root/ProjektHAI"))
ZRODLA = [z.strip() for z in os.environ.get("ZBR_ZRODLA", "DEV,SNP,EPV,FNL").split(",") if z.strip()]
BAZA_USDT = float(os.environ.get("ZBR_BAZA_USDT", "50"))
HYB_MULT = float(os.environ.get("ZBR_HYBRYDA_MULT", "0.5"))
HYB_H = float(os.environ.get("ZBR_HYBRYDA_H", "6"))
HYB_K = float(os.environ.get("HAI_HYBRYDA_TP_ATR", "1.5"))
HYB_GLEB = float(os.environ.get("ZBR_HYB_GLEB", "1.0"))          # limit hybrydy: rozstepy pod zamknieciem swiecy sygnalu
HYB_WAZNOSC_H = float(os.environ.get("ZBR_HYB_WAZNOSC_H", "1"))  # liczone od konca swiecy sygnalu
# BLOKADA HYBRYDY (19.10, "jak hybrydy za mocno wtopia, niech je ZBR zablokuje poki doktryny nie odrobia 2x tego"):
# strata hybrydy od jej szczytu >= ZBR_HYB_BLOKADA_USDT -> brak nowych wejsc hybrydy, dopoki zysk doktryn od chwili
# blokady nie dojdzie do ZBR_HYB_ODROB_X x ta strata. Potem licznik strat hybrydy od zera. Wynik z bazy (po kosztach).
HYB_BLOKADA = float(os.environ.get("ZBR_HYB_BLOKADA_USDT", "30"))
HYB_ODROB_X = float(os.environ.get("ZBR_HYB_ODROB_X", "2"))
# BEZPIECZNIKI ZBR (19.10, tools/zbr_portfel.graj(bezp=...), WYNIK_zbr_bezpieczniki_19102026.txt — wariant I):
#   dzienny: zrealizowana strata doby (UTC) <= -ZBR_DZIENNY x saldo z poczatku doby -> zero nowych wejsc do polnocy UTC
#   hamulec: spadek salda zrealizowanego od szczytu >= 15% -> stawka x0,5, >= 25% -> x0,25 (ZBR_HAMULEC "p:m,p:m")
# Otwarte pozycje i dokladki do nich graja dalej (dokladka tez z mnoznikiem hamulca). Saldo = PAPER_START_BALANCE + baza.
DZIENNY = float(os.environ.get("ZBR_DZIENNY", "0.08"))
HAMULEC = sorted(((float(a), float(b)) for a, b in (x.split(":") for x in
                  os.environ.get("ZBR_HAMULEC", "0.15:0.5,0.25:0.25").split(",") if x.strip())), reverse=True)
KSIEGA = Path(os.environ.get("ZBR_KSIEGA", str(Path(__file__).resolve().parents[1] / "data" / "zbr_ksiega.json")))
ODSWIEZ_S = 60
# STREFA ZBLIZENIA (19.10, "koduj to ZBR"; pomiar HAI-badania zbr_strefa.py, WYNIK_zbr_strefa_GH_19102026.txt):
# na gieldzie nie da sie trzymac ~190 limitow (depozyt), wiec ZBR gra tak, jak bedzie gral na Gate: kopia jest WIRTUALNA,
# "na gieldzie" staje dopiero od minuty po tej, w ktorej dolek zszedl do limit x (1 + STREFA), i tylko jesli miesci sie
# w wolnym miejscu (pozycje + zlecenia na gieldzie <= MAX_POSITIONS i <= MAX_TOTAL_EXPOSURE), najblizsze limitowi pierwsze,
# jedno na monete. Zdjecie, gdy zamkniecie minuty > limit x (1 + 2 STREFA). Wypelnia sie tylko zlecenie "na gieldzie".
# Zmierzone: strefa 8% kosztuje -7% (doktryny) / -14% (z hybryda) wyniku; zgubione to najszybsze, najlepsze knoty.
STREFA = float(os.environ.get("ZBR_STREFA", "0.08"))
GIELDA_S = 30                                   # co ile sekund przeliczac, co stoi na gieldzie
SWIECA_MS = 60_000
URL = "https://fapi.binance.com/fapi/v1/klines?symbol={s}USDT&interval=1m&limit=180"


def pd_ts(t: str) -> float:
    """'2026-10-19 04:00:00' (UTC, z pliku sygnalow hybrydy) -> sekundy epoki"""
    from datetime import datetime, timezone
    return datetime.fromisoformat(str(t)).replace(tzinfo=timezone.utc).timestamp()

def _env(nazwa: str) -> Dict[str, str]:
    e = {}
    try:
        for lin in (ROOT / "HAI-NT" / nazwa / ".env").read_text().splitlines():
            lin = lin.strip()
            if lin and not lin.startswith("#") and "=" in lin:
                k, v = lin.split("=", 1)
                e[k.strip()] = v.split("#")[0].strip()
    except Exception:
        pass
    return e


def _zrodlo(nazwa: str) -> Dict[str, Any]:
    """parametry zrodla z JEGO .env (czytane przy starcie ZBR; zmiana zrodla -> restart ZBR)"""
    e = _env(nazwa)
    f = lambda k, d: float(e.get(k, d) or d)
    return {"plik": e.get("HAI_DOK_PLIK") or str(ROOT / "HAI-NT" / nazwa / "data" / "doktryna_zlecenia.json"),
            "waznosc_h": f("HAI_DOK_WAZNOSC_H", "24"), "trzymanie_h": f("HAI_MAX_TRZYMANIE_H", "24"),
            "stawka": f("ORDER_SIZE_USDT", str(BAZA_USDT)) / BAZA_USDT, "drabina": f("HAI_DOK_DRABINA_MULT", "2.0"),
            "siatka": f("HAI_DOK_SIATKA_SKALA", "0.5")}


class ZbiorczaStrategy(BaseStrategy):
    """Kopia zlecen instancji zrodlowych + longi hybrydy na jednym saldzie."""

    def __init__(self):
        super().__init__()
        self.name = "zbiorcza"
        self.version = "1.0.0"
        self.min_history = 30
        self.top_n = 200
        self.min_confidence = 0.0
        self.zrodla = {z: _zrodlo(z) for z in ZRODLA}
        self._kopie: Dict[str, Dict[str, Dict]] = {}     # symbol -> zrodlo -> kopia zlecenia
        self._poz: Dict[str, Dict] = {}                  # symbol -> co ZBR otworzyl (zrodlo, czas, trzymanie, noga 2)
        self._hyb_swieca: Dict[str, str] = {}            # symbol -> swieca hybrydy juz zagrana
        self._wynik: Dict[str, Any] = {"hyb": 0.0, "hyb_szczyt": 0.0, "dok": 0.0, "blokada": None, "zrodla": {}}
        self._odswiezone = 0.0
        self._m5: Dict[str, tuple] = {}
        self._wczytaj()

    # ---------- wlasna ksiega ----------
    def _wczytaj(self):
        try:
            d = json.loads(KSIEGA.read_text())
            self._kopie, self._poz, self._hyb_swieca = d.get("kopie", {}), d.get("pozycje", {}), d.get("hyb", {})
            self._wynik.update(d.get("wynik", {}))
        except FileNotFoundError:
            pass
        except Exception as e:
            logger.error(f"zbiorcza: ksiega nieczytelna ({e}) — start z pusta")

    def _zapisz(self):
        try:
            KSIEGA.parent.mkdir(parents=True, exist_ok=True)
            tmp = KSIEGA.with_suffix(".tmp")
            tmp.write_text(json.dumps({"kopie": self._kopie, "pozycje": self._poz, "hyb": self._hyb_swieca, "wynik": self._wynik}))
            tmp.replace(KSIEGA)
        except Exception as e:
            logger.error(f"zbiorcza: nie zapisano ksiegi ({e})")

    # ---------- kopiowanie zlecen zrodel ----------
    def _odswiez(self, teraz: float):
        if teraz - self._odswiezone < ODSWIEZ_S:
            return
        self._odswiezone = teraz
        zmiana = False
        for zr, p in self.zrodla.items():
            try:
                ks = json.loads(Path(p["plik"]).read_text())
            except FileNotFoundError:
                continue
            except Exception as e:
                _licznik("zbr_ksiega_zrodla", udane=False, szczegol=f"{zr}: {e}")
                continue
            for sym, z in ks.items():
                if z.get("noga2"):
                    continue                    # zrodlo juz wypelnilo noge 1 — kopie mamy (albo jej nie widzielismy)
                st = self._kopie.get(sym, {}).get(zr)
                if st and abs(float(st["wystawione"]) - float(z["wystawione"])) < 1e-6:
                    if "cena_przy_wystawieniu" not in st:       # kopie sprzed 19.10 — dopisz dla panelu
                        st["cena_przy_wystawieniu"] = z.get("cena_przy_wystawieniu"); zmiana = True
                    continue
                wazne_do = float(z["wystawione"]) + p["waznosc_h"] * 3600
                if wazne_do <= teraz:
                    continue
                self._kopie.setdefault(sym, {})[zr] = {
                    "limit": float(z["limit"]), "limit2": float(z["limit2"]) if z.get("limit2") else None,
                    "siatka": bool(z.get("siatka")), "wystawione": float(z["wystawione"]), "wazne_do": wazne_do,
                    "od_ms": teraz * 1000, "cena_przy_wystawieniu": z.get("cena_przy_wystawieniu")}
                zmiana = True
                _dziennik("ZBR_KOPIA", sym, {"zrodlo": zr, "limit": float(z["limit"]), "limit2": z.get("limit2"),
                                             "siatka": bool(z.get("siatka")), "wazne_h": round((wazne_do - teraz) / 3600, 2)})
        for sym in list(self._kopie):
            for zr in [k for k, v in self._kopie[sym].items() if v["wazne_do"] <= teraz or (k not in self.zrodla and k != "HYB")]:
                del self._kopie[sym][zr]
                zmiana = True
            if not self._kopie[sym]:
                del self._kopie[sym]
        if zmiana:
            self._zapisz()

    # ---------- swiece 1m ----------
    def _swiece(self, symbol: str):
        """[(ts otwarcia ms, low, close)] ostatnich 180 swiec 1m (3 h), z biezaca (niezamknieta) wlacznie."""
        coin = symbol.split("/")[0]
        # 19.10 SUPER KOLEKTOR (hai_common/kolektor.py): swiece 1m z WebSocketu w RAM, bez zapytan do gieldy.
        # Brak/stare/dziura -> None i stara droga REST nizej.
        try:
            from ..dane_kolektora import swiece_1m
            d = swiece_1m(coin)
        except Exception:
            d = None
        if d:
            return d
        _licznik("zbr_kolektor_brak", udane=False, szczegol=coin)
        kub = int(time.time() * 1000 // SWIECA_MS)
        st = self._m5.get(coin)
        if st and st[0] == kub:
            return st[1]
        # 19.10: po restarcie 98 zapytan naraz + FNL dalo 429 od Binance (blokada calego adresu serwera).
        # Po 429/418 przerwa 60 s na stare dane; miedzy zapytaniami 50 ms (98 monet ~5 s na obieg).
        if time.time() < getattr(self, "_przerwa_do", 0.0):
            return st[1] if st else None
        time.sleep(0.05)
        try:
            with urllib.request.urlopen(urllib.request.Request(URL.format(s=coin), headers={"User-Agent": "hai-zbr"}),
                                        timeout=8) as r:
                k = json.loads(r.read())
        except Exception as e:
            if getattr(e, "code", None) in (418, 429):
                self._przerwa_do = time.time() + 60
                logger.warning(f"zbiorcza: Binance {e.code} — przerwa w pobieraniu swiec na 60 s")
            _licznik("zbr_pobranie_5m", udane=False, szczegol=f"{coin}: {e}")
            return st[1] if st else None
        d = [(float(x[0]), float(x[3]), float(x[4])) for x in k]
        self._m5[coin] = (kub, d)
        return d

    # ---------- strefa zblizenia: co stoi "na gieldzie" ----------
    @staticmethod
    def _dotyk(sw, limit, od_ms):
        """minuta wypelnienia limitu, ktory wszedl na gielde przez strefe: wejscie w strefe (dolek <= limit x (1+STREFA))
        w minucie m >= od_ms, zlecenie stoi od m+1, dotkniecie w pozniejszej minucie; ucieczka (zamkniecie > limit x (1+2 STREFA))
        zdejmuje zlecenie. None = brak wypelnienia."""
        stoi = False
        for ts, lo, cl in sw:
            if ts < od_ms:
                continue
            if stoi and lo <= limit:
                return ts
            if cl > limit * (1 + 2 * STREFA):
                stoi = False
            if lo <= limit * (1 + STREFA):
                stoi = True
        return None

    def _gielda(self, teraz: float):
        """Raz na GIELDA_S: dla kazdej monety z kopiami wybiera najblizsza limitowi kopie w strefie i stawia ja "na gieldzie"
        (gielda_od_ms = minuta po wejsciu w strefe), o ile miesci sie w wolnym miejscu. Zdejmuje te, ktore ucieklo."""
        if teraz - getattr(self, "_gielda_t", 0.0) < GIELDA_S:
            return
        self._gielda_t = teraz
        try:
            from ..state import state
            from ..config import config
            otw = state.get_open_positions(config.effective_mode)
            maks_poz, pulap = config.trading.max_positions, config.trading.max_total_exposure
            stawka = config.trading.order_size_usdt
        except Exception as e:
            _licznik("zbr_gielda", udane=False, szczegol=str(e))
            return
        zajete = {p["symbol"] for p in otw}
        ekspo = sum(float(p.get("size_usdt") or 0) for p in otw)
        mn = self._bezp(teraz)["mnoznik"]
        stoja, kandydaci = [], []
        for sym, kop in self._kopie.items():
            if sym in zajete or not kop:
                for k in kop.values(): k.pop("gielda_od_ms", None)
                continue
            sw = self._swiece(sym)
            if not sw:
                continue
            cl = sw[-1][2]
            najl = None
            for zr, k in kop.items():
                if zr == "HYB" and self._wynik.get("blokada"):
                    k.pop("gielda_od_ms", None); continue
                if "gielda_od_ms" in k and cl > k["limit"] * (1 + 2 * STREFA):
                    k.pop("gielda_od_ms", None)                    # ucieklo — zdjete
                    k["od_ms"] = max(k["od_ms"], sw[-1][0])
                if "gielda_od_ms" in k:
                    najl = None; stoja.append((sym, zr, k)); break  # na monecie juz cos stoi
                wej = next((ts for ts, lo, _ in sw if ts >= k["od_ms"] and lo <= k["limit"] * (1 + STREFA)), None)
                if wej is not None and (najl is None or k["limit"] > najl[2]["limit"]):
                    najl = (wej, zr, k)
            if najl is not None:
                kandydaci.append((cl / najl[2]["limit"] - 1, sym, najl[1], najl[2], najl[0]))
        rozmiar = lambda zr, k: stawka * mn * (HYB_MULT if zr == "HYB" else
                                               (self.zrodla.get(zr) or _zrodlo(zr))["stawka"] * ((self.zrodla.get(zr) or _zrodlo(zr))["siatka"] if k.get("siatka") else 1.0))
        miejsca = maks_poz - len(otw) - len(stoja)
        wolne = pulap - ekspo - sum(rozmiar(zr, k) for _, zr, k in stoja)
        nowe = 0
        for dist, sym, zr, k, wej in sorted(kandydaci):
            r = rozmiar(zr, k)
            if miejsca <= 0 or r > wolne + 1e-9:
                continue                                           # brak miejsca — zostaje wirtualne
            k["gielda_od_ms"] = wej + SWIECA_MS
            miejsca -= 1; wolne -= r; nowe += 1
            _dziennik("ZBR_NA_GIELDE", sym, {"zrodlo": zr, "limit": k["limit"], "dystans_pct": round(dist * 100, 2), "usdt": round(r, 2)})
        self._wynik["gielda"] = {"na_gieldzie": len(stoja) + nowe, "w_strefie": len(stoja) + len(kandydaci),
                                 "wirtualnych": sum(len(v) for v in self._kopie.values()), "wolne_miejsca": max(miejsca, 0),
                                 "wolne_usdt": round(max(wolne, 0), 2)}
        if nowe:
            self._zapisz()

    # ---------- silnik ----------
    def score_symbol(self, symbol, prices_1h, prices_4h=None, prices_1d=None, volumes=None, **kwargs):
        return 1.0, AKCJA                          # kazda moneta ma trafic do analyze()

    def analyze(self, symbol, prices, volumes=None, **kwargs) -> StrategyResult:
        teraz = time.time()
        self._odswiez(teraz)
        self._gielda(teraz)
        cena = float(prices[-1]) if prices else 0.0
        kopie = self._kopie.get(symbol, {})
        if kwargs.get("in_position"):
            return self._w_pozycji(symbol, kopie, cena, teraz)
        if symbol in self._poz:                    # pozycja zamknieta (zegar, cel/stop, recznie) albo odrzucona przez ryzyko
            self._rozlicz(symbol, self._poz.pop(symbol))
            self._zapisz()
        if self._bezp(teraz)["stop_dzien"]:
            for k in kopie.values():               # bez nowych wejsc; swiece kopii licza sie od konca blokady
                k["od_ms"] = teraz * 1000; k.pop("gielda_od_ms", None)
            return StrategyResult(indicators={"bezpiecznik": "dzienny"})
        if kopie:
            r = self._wypelnienie(symbol, kopie, cena, teraz)
            if r is not None:
                return r
        if HYB_MULT > 0:
            return self._hybryda(symbol, cena, teraz)
        return StrategyResult()

    def _w_pozycji(self, symbol, kopie, cena, teraz) -> StrategyResult:
        for k in kopie.values():                   # moneta zajeta: swiece kopii licza sie od zamkniecia pozycji
            k["od_ms"] = teraz * 1000; k.pop("gielda_od_ms", None)
        p = self._poz.get(symbol)
        if not p:
            return StrategyResult()
        if teraz - p["otwarto"] >= p["trzymanie_h"] * 3600 and cena > 0:
            _dziennik("ZBR_WYJSCIE_CZAS", symbol, {"zrodlo": p["zrodlo"], "trzymanie_h": p["trzymanie_h"], "cena": cena})
            return StrategyResult(signal=self.create_signal(
                "CLOSE", symbol, reason=f"ZBR[{p['zrodlo']}] CZAS {p['trzymanie_h']:.0f}h", confidence=1.0, price=cena))
        n2 = p.get("noga2")
        if not n2:
            return StrategyResult()
        if teraz >= n2["wazne_do"]:
            p.pop("noga2")
            self._zapisz()
            return StrategyResult()
        sw = self._swiece(symbol)
        if not sw or self._dotyk(sw, n2["limit"], n2["od_ms"]) is None:
            return StrategyResult(indicators={"oczekuje_dokladka": n2["limit"]})
        p.pop("noga2")
        self._zapisz()
        _dziennik("ZBR_DOKLADKA", symbol, {"zrodlo": p["zrodlo"], "limit2": n2["limit"], "size_mult": n2["mult"]})
        logger.info(f"zbiorcza: DOKLADKA {symbol} [{p['zrodlo']}] @ {n2['limit']:.6f} x{n2['mult']:.2f}")
        return StrategyResult(signal=self.create_signal(
            AKCJA, symbol, reason=f"ZBR[{p['zrodlo']}] dokladka @ {n2['limit']:.6f}", confidence=1.0, price=n2["limit"],
            indicators={"dokladka": True, "limit2": n2["limit"], "size_mult": n2["mult"] * self._bezp(teraz)["mnoznik"], "zrodlo": p["zrodlo"]}))

    def _wypelnienie(self, symbol, kopie, cena, teraz) -> Optional[StrategyResult]:
        sw = self._swiece(symbol)
        if not sw:
            return None
        traf = []
        if "HYB" in kopie and self._wynik.get("blokada"):     # blokada przyszla, gdy limit hybrydy czekal
            kopie.pop("HYB")
        for zr, k in kopie.items():
            if "gielda_od_ms" not in k:            # wirtualne — na gieldzie nie stoi, nie moze sie wypelnic
                continue
            t = next((ts for ts, lo, _ in sw if ts >= k["gielda_od_ms"] and lo <= k["limit"] * (1 - 1e-9)), None)
            if t is not None:
                traf.append((t, ZRODLA.index(zr) if zr in ZRODLA else 99, zr))
        if not traf:
            return None
        t_wyp, _, zr = min(traf)
        k = kopie.pop(zr)
        if not kopie:
            self._kopie.pop(symbol, None)
        if zr == "HYB":
            return self._wejscie_hybrydy(symbol, k, cena, teraz)
        p = self.zrodla.get(zr) or _zrodlo(zr)
        mult = p["stawka"] * (p["siatka"] if k["siatka"] else 1.0)
        limit, limit2 = k["limit"], k.get("limit2")
        obie = limit2 is not None and self._dotyk(sw, limit2, t_wyp) is not None   # noga 2 tez musiala zdazyc przez strefe
        if obie:
            dm = p["drabina"]
            cena_wej = (1.0 + dm) / (1.0 / limit + dm / limit2)
            mult_wej = mult * (1.0 + dm)
        else:
            cena_wej, mult_wej = limit, mult
        self._poz[symbol] = {"zrodlo": zr, "otwarto": teraz, "trzymanie_h": p["trzymanie_h"]}
        if limit2 is not None and not obie:
            self._poz[symbol]["noga2"] = {"limit": limit2, "mult": mult * p["drabina"], "wazne_do": k["wazne_do"],
                                          "od_ms": t_wyp + SWIECA_MS}
        self._zapisz()
        _dziennik("ZBR_WYPELNIENIE", symbol, {"zrodlo": zr, "limit": limit, "limit2": limit2, "obie_nogi": obie,
                                              "cena_wejscia": cena_wej, "size_mult": mult_wej, "rynek": cena,
                                              "zylo_h": round((teraz - k["wystawione"]) / 3600, 2)})
        _licznik("zlecenie_wypelnione", udane=True)
        logger.info(f"zbiorcza: WYPELNIONE {symbol} [{zr}] @ {cena_wej:.6f} x{mult_wej:.2f}"
                    + (" (obie nogi)" if obie else (f", dokladka czeka {limit2:.6f}" if limit2 else "")))
        return StrategyResult(signal=self.create_signal(
            AKCJA, symbol, reason=f"ZBR[{zr}] limit @ {cena_wej:.6f}" + (" obie nogi" if obie else ""),
            confidence=1.0, price=cena_wej,
            indicators={"limit": limit, "limit2": limit2, "size_mult": mult_wej * self._bezp(teraz)["mnoznik"], "zrodlo": zr,
                        "rynek_przy_wypelnieniu": cena}))

    def _wejscie_hybrydy(self, symbol, k, cena, teraz) -> StrategyResult:
        limit, ro = k["limit"], k["ro"]
        self._poz[symbol] = {"zrodlo": "HYB", "otwarto": teraz, "trzymanie_h": HYB_H}
        self._zapisz()
        _dziennik("ZBR_WYPELNIENIE", symbol, {"zrodlo": "HYB", "limit": limit, "cena_wejscia": limit, "size_mult": HYB_MULT,
                                              "rynek": cena, "zylo_min": round((teraz - k["wystawione"]) / 60)})
        _licznik("zlecenie_wypelnione", udane=True)
        logger.info(f"zbiorcza: WYPELNIONE {symbol} [HYB] @ {limit:.6f} x{HYB_MULT:.2f}")
        return StrategyResult(signal=self.create_signal(
            AKCJA, symbol, reason=f"ZBR[HYB] limit @ {limit:.6f}", confidence=1.0, price=limit,
            indicators={"limit": limit, "tp": limit + HYB_K * ro, "sl": limit - HYB_K * ro, "size_mult": HYB_MULT * self._bezp(teraz)["mnoznik"],
                        "zrodlo": "HYB", "rynek_przy_wypelnieniu": cena}))

    def _hybryda(self, symbol, cena, teraz) -> StrategyResult:
        """Sygnal LONG hybrydy -> kopia-zlecenie "HYB": limit HYB_GLEB rozstepu pod zamknieciem swiecy sygnalu, wazny do
        konca godziny PO swiecy sygnalu (HYB_WAZNOSC_H). 19.10: rynkowo -1 262 PLN/rok w ZBR, limit 1,0/1 h +499
        (tools/... WYNIK_zbr_hyb_limit_19102026.txt); 2 h i 0,5 rozstepu w portfelu traca."""
        try:
            from ..hybryda_live import sygnal, PLIK_SYG
            s, _ = sygnal(symbol)
        except Exception as e:
            _licznik("zbr_hybryda", udane=False, szczegol=str(e))
            return StrategyResult()
        if s is None or s.get("strona") != "LONG" or not cena > 0:
            return StrategyResult()
        if self._wynik.get("blokada"):
            return StrategyResult(indicators={"hybryda": "zablokowana"})
        try:
            swieca = json.loads(PLIK_SYG.read_text()).get("swieca", "")
            zamkn = (pd_ts(swieca) + 3600.0) if swieca else 0.0      # koniec swiecy sygnalu (s, UTC)
        except Exception:
            return StrategyResult()
        if not zamkn or self._hyb_swieca.get(symbol) == swieca:
            return StrategyResult()                # ten sygnal juz obsluzony
        self._hyb_swieca[symbol] = swieca
        # cena odniesienia = zamkniecie swiecy sygnalu (jak w pomiarze), z ostatniej swiecy 5m tej godziny
        sw = self._swiece(symbol) or []
        e = next((cl for ts, _, cl in reversed(sw) if ts + SWIECA_MS <= zamkn * 1000), None) or cena
        ro = float(s["atr_pct"]) / 100.0 * e
        if not ro > 0:
            return StrategyResult()
        limit = e - HYB_GLEB * ro
        wazne_do = zamkn + HYB_WAZNOSC_H * 3600
        if limit <= 0 or wazne_do <= teraz:
            return StrategyResult()
        self._kopie.setdefault(symbol, {})["HYB"] = {
            "limit": limit, "limit2": None, "siatka": False, "wystawione": teraz, "wazne_do": wazne_do,
            "od_ms": teraz * 1000, "cena_przy_wystawieniu": e, "ro": ro}
        self._zapisz()
        _dziennik("ZBR_HYBRYDA_LIMIT", symbol, {"swieca": swieca, "hyb_pct": s.get("hyb_pct"), "cena_sygnalu": e,
                                                "ro": ro, "limit": limit, "wazne_min": round((wazne_do - teraz) / 60)})
        logger.info(f"zbiorcza: HYBRYDA limit {symbol} @ {limit:.6f} ({HYB_GLEB} rozst. pod {e:.6f}, "
                    f"wazny {(wazne_do - teraz) / 60:.0f} min)")
        return StrategyResult(indicators={"hybryda_limit": limit})

    # ---------- bezpieczniki ZBR ----------
    def _bezp(self, teraz: float) -> Dict[str, Any]:
        """Stan liczony z bazy instancji raz na ODSWIEZ_S; szczyt salda trzymany w ksiedze (przezywa restart)."""
        st = getattr(self, "_bezp_st", None)
        if st and teraz - st["t"] < ODSWIEZ_S:
            return st
        from datetime import datetime, timezone
        polnoc = datetime.fromtimestamp(teraz, timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
        try:
            import sqlite3
            from ..config import BASE_DIR, config
            start = float(getattr(config, "PAPER_START_BALANCE", 0) or os.environ.get("PAPER_START_BALANCE", "1000"))
            c = sqlite3.connect(f"file:{Path(BASE_DIR) / 'data' / 'tai.db'}?mode=ro", uri=True, timeout=5)
            suma, dzis = c.execute("SELECT COALESCE(SUM(pnl),0), COALESCE(SUM(CASE WHEN exit_time >= ? THEN pnl END),0) "
                                   "FROM positions WHERE status='closed'", (polnoc.strftime("%Y-%m-%d %H:%M:%S"),)).fetchone()
            c.close()
        except Exception as e:
            _licznik("zbr_bezpieczniki", udane=False, szczegol=str(e))
            st = dict(st or {"stop_dzien": False, "mnoznik": 1.0}); st["t"] = teraz
            self._bezp_st = st
            return st
        saldo = start + float(suma)
        W = self._wynik
        W["szczyt_salda"] = max(float(W.get("szczyt_salda") or start), saldo)
        spadek = 1 - saldo / W["szczyt_salda"] if W["szczyt_salda"] > 0 else 0.0
        mnoznik = next((m for p, m in HAMULEC if spadek >= p), 1.0)
        poczatek_doby = saldo - float(dzis)
        stop = DZIENNY > 0 and float(dzis) <= -DZIENNY * max(poczatek_doby, 0.0)
        nowy = {"t": teraz, "saldo": round(saldo, 2), "dzis": round(float(dzis), 2), "spadek": round(spadek, 4),
                "mnoznik": mnoznik, "stop_dzien": stop}
        if st and (st.get("stop_dzien") != stop or st.get("mnoznik") != mnoznik):
            _dziennik("ZBR_BEZPIECZNIK", "-", nowy)
            logger.warning(f"zbiorcza: bezpieczniki — stop dzienny {stop}, stawka x{mnoznik} "
                           f"(saldo {saldo:.2f}, dzis {float(dzis):+.2f}, spadek {spadek:.1%})")
        W["bezp"] = {k: v for k, v in nowy.items() if k != "t"}
        self._bezp_st = nowy
        self._zapisz()
        return nowy

    # ---------- rozliczenie i blokada hybrydy ----------
    def _rozlicz(self, symbol: str, p: Dict):
        """Wynik zamknietej pozycji ZBR z bazy (po kosztach, z dokladka). Brak trafienia = pozycja nie powstala."""
        try:
            import sqlite3
            from datetime import datetime, timezone
            from ..config import BASE_DIR
            c = sqlite3.connect(f"file:{Path(BASE_DIR) / 'data' / 'tai.db'}?mode=ro", uri=True, timeout=5)
            w = c.execute("SELECT pnl, entry_time FROM positions WHERE symbol=? AND status='closed' "
                          "ORDER BY id DESC LIMIT 1", (symbol,)).fetchone()
            c.close()
        except Exception as e:
            _licznik("zbr_rozliczenie", udane=False, szczegol=f"{symbol}: {e}")
            return
        if not w:
            return
        try:
            t = datetime.fromisoformat(str(w[1]))
            t = (t if t.tzinfo else t.replace(tzinfo=timezone.utc)).timestamp()
        except Exception:
            return
        if t < p["otwarto"] - 600:                 # ostatnia zamknieta to starsza pozycja — ta nie powstala
            return
        pnl, zr, W = float(w[0] or 0.0), p["zrodlo"], self._wynik
        z = W["zrodla"].setdefault(zr, {"n": 0, "wyg": 0, "pnl": 0.0})
        z["n"] += 1; z["wyg"] += pnl > 0; z["pnl"] = round(z["pnl"] + pnl, 2)
        if zr == "HYB":
            W["hyb"] = round(W["hyb"] + pnl, 2)
            W["hyb_szczyt"] = max(W["hyb_szczyt"], W["hyb"])
            strata = W["hyb_szczyt"] - W["hyb"]
            if not W["blokada"] and HYB_BLOKADA > 0 and strata >= HYB_BLOKADA:
                W["blokada"] = {"od": time.time(), "strata": round(strata, 2), "dok_baza": W["dok"],
                                "do_odrobienia": round(HYB_ODROB_X * strata, 2)}
                _dziennik("ZBR_HYBRYDA_BLOKADA", symbol, W["blokada"])
                logger.warning(f"zbiorcza: HYBRYDA ZABLOKOWANA — strata {strata:.2f} od szczytu, doktryny musza "
                               f"odrobic {HYB_ODROB_X * strata:.2f}")
        else:
            W["dok"] = round(W["dok"] + pnl, 2)
            b = W["blokada"]
            if b and W["dok"] - b["dok_baza"] >= b["do_odrobienia"]:
                _dziennik("ZBR_HYBRYDA_ODBLOKOWANA", symbol, {**b, "odrobione": round(W["dok"] - b["dok_baza"], 2)})
                logger.warning(f"zbiorcza: hybryda ODBLOKOWANA — doktryny odrobily {W['dok'] - b['dok_baza']:.2f}")
                W["blokada"] = None
                W["hyb_szczyt"] = W["hyb"]         # licznik strat hybrydy od zera
        _dziennik("ZBR_ROZLICZENIE", symbol, {"zrodlo": zr, "pnl": pnl, "hyb": W["hyb"], "dok": W["dok"]})

    def stan_hybrydy(self) -> Dict[str, Any]:
        W = self._wynik; b = W.get("blokada")
        return {"zablokowana": bool(b), "strata_od_szczytu": round(W["hyb_szczyt"] - W["hyb"], 2), "prog": HYB_BLOKADA,
                "do_odrobienia": round(b["do_odrobienia"] - (W["dok"] - b["dok_baza"]), 2) if b else 0.0,
                "zrodla": W["zrodla"]}

    def get_parameters(self) -> Dict[str, Any]:
        return {"zrodla": ZRODLA, "hybryda_mult": HYB_MULT, "kopii": sum(len(v) for v in self._kopie.values()),
                "pozycji_zbr": len(self._poz), "hybryda": self.stan_hybrydy()}

    def set_parameters(self, params: Dict[str, Any]):
        logger.warning("zbiorcza: parametry ustawia .env (ZBR_*)")


from .registry import register_strategy  # noqa: E402

register_strategy("zbiorcza", ZbiorczaStrategy)
