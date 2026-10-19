# ===========================================
# ProjektHAI — wspolny pobieracz swiec (2026-09-14)
# ===========================================
# DLACZEGO
# Kazda instancja co obieg (~30 s) sama sciagala 48 symboli x 3 interwaly po 300
# swiec = 144 zapytania, ok. 5/s. Piec instancji z jednego IP to 20-24 zapytan/s
# przy limicie Bitget 20/s — stad seryjne 429 "Too Many Requests" w logach.
# Pobieracz sciaga to RAZ i odklada surowa odpowiedz ccxt do plikow w RAM
# (/dev/shm). Instancja z HAI_DANE_Z_POBIERACZA=1 czyta plik zamiast pytac gielde.
#
# ZAKRES (decyzja uzytkownika 14.09): 5 gield (Bitget, Binance, Bybit, OKX, Gate),
# perpetuale USDT, top 100 wg kapitalizacji CoinGecko bez stablecoinow (tylko coiny
# z perpem USDT na Bitget — gieldzie handlowej) + zawsze symbole instancji
# (TRADING_SYMBOLS). Interwaly 1h/4h/1d. Kazda gielda ma osobny watek i tempo
# (limity sa per IP per gielda, wiec gieldy sobie nie przeszkadzaja).
# Archiwum: co godzine zamkniete swiece -> data_warehouse/ohlcv_multi/{gielda}/{tf}/{COIN}.parquet
# (osobno od ohlcv/binance, na ktorym uczy sie trening — nic tam nie dotykamy).
#
# PARYTET (Bitget dla instancji)
# Podmieniamy WYLACZNIE zrodlo surowej listy [ms, o, h, l, c, v] — w miejscu, gdzie
# instancja wolala ccxt fetch_ohlcv. Te same opcje ccxt co exchanges/bitget.py
# connect(), ten sam symbol (TRADING_SYMBOLS) i limit 300. Dalsza obrobka zostaje
# w kodzie instancji. Test: tools/test_pobieracza.py.
#
# BEZPIECZNIK
# Plik starszy niz MAX_WIEK_S, z mniejszym limitem, nieczytelny albo brak pliku ->
# instancja pyta gielde jak dotad. Awaria pobieracza = stare zachowanie, nie slepa instancja.
#
# UWAGI DO DANYCH: ceny sa surowe dla kontraktu (1000PEPE na Binance = cena za 1000
# monet, patrz "mnoznik" w _symbole.json); wolumen OKX i Gate jest w KONTRAKTACH
# (BTC: 0.01 i 0.0001 monety — "kontrakt" w _symbole.json). Bitget 1d daje max 90 swiec.
#
# Bez Redisa celowo: modulu redis nie ma w srodowiskach instancji, a jego doinstalowanie
# obudziloby uspiony core/redis_cache.py w kazdej instancji przy restarcie.
#
# Uruchomienie: python -m hai_common.pobieracz   (usluga hai-pobieracz.service)
# ===========================================
import json
import logging
import os
import threading
import time
from pathlib import Path

logger = logging.getLogger(__name__)

KATALOG = Path(os.environ.get("HAI_POBIERACZ_DIR", "/dev/shm/hai_ohlcv"))
ARCHIWUM = Path(os.environ.get("HAI_POBIERACZ_ARCHIWUM", "/root/ProjektHAI/data_warehouse/ohlcv_multi"))
MAX_WIEK_S = float(os.environ.get("HAI_POBIERACZ_MAX_WIEK", "90"))
INTERWALY = ("1h", "4h", "1d")
TF_MS = {"1h": 3_600_000, "4h": 14_400_000, "1d": 86_400_000}
LIMIT = 300
ILE_TOP = 100

# id ccxt, opcje. Bitget: opcje 1:1 z exchanges/bitget.py. Tempo: HAI_POBIERACZ_TEMPO_BITGET
# (priorytet, domyslnie 6/s) i HAI_POBIERACZ_TEMPO_TLO (kazda gielda w tle, domyslnie 2/s).
GIELDY = {
    "bitget":  ("bitget",      {"defaultType": "swap"}, 3.0),
    "binance": ("binanceusdm", {},                      5.0),
    "bybit":   ("bybit",       {"defaultType": "swap"}, 5.0),
    "okx":     ("okx",         {"defaultType": "swap"}, 5.0),
    "gate":    ("gate",        {"defaultType": "swap"}, 5.0),
}
PREFIKSY = (("", 1), ("1000", 1000), ("10000", 10_000), ("1000000", 1_000_000), ("1M", 1_000_000))

_WLACZONY = os.environ.get("HAI_DANE_Z_POBIERACZA") == "1"
# 2026-10-14: gielda PRIORYTETOWA (symbole instancji, pelne 300 swiec). Bylo na sztywno "bitget".
PRIORYTET = os.environ.get("HAI_POBIERACZ_PRIORYTET", "bitget").strip() or "bitget"
_licz = {"plik": 0, "gielda": 0}
_licz_lock = threading.Lock()
_ost_raport = time.time()


# ---------------------------------------------------------------- pliki w RAM
def _plik(symbol: str, tf: str, gielda: str = "bitget") -> Path:
    return KATALOG / f"{gielda}__{symbol.replace('/', '_').replace(':', '-')}__{tf}.json"


def _zapisz_json(p: Path, obiekt):
    """Atomowo: plik tymczasowy + os.replace — czytelnik nigdy nie zobaczy polowy pliku."""
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.name + f".tmp{os.getpid()}.{threading.get_ident()}")
    tmp.write_text(json.dumps(obiekt))
    os.replace(tmp, p)


def zapisz(symbol: str, tf: str, limit: int, swiece: list, gielda: str = "bitget"):
    _zapisz_json(_plik(symbol, tf, gielda),
                 {"t": time.time(), "g": gielda, "s": symbol, "tf": tf, "limit": limit, "c": swiece})


def czytaj(symbol: str, tf: str, limit: int, max_wiek: float = MAX_WIEK_S, gielda: str = "bitget"):
    """Surowe swiece z pliku albo None (brak/stare/za krotkie -> pytaj gielde)."""
    try:
        d = json.loads(_plik(symbol, tf, gielda).read_text())
    except Exception:
        return None
    if (time.time() - d.get("t", 0) > max_wiek or d.get("limit", 0) < limit
            or d.get("s") != symbol or d.get("tf") != tf or not d.get("c")):
        return None
    # ccxt z mniejszym limitem zwraca po prostu `limit` najnowszych swiec
    return d["c"][-limit:]


def surowe_ohlcv(ex, symbol: str, tf: str, limit: int, gielda: str = "bitget"):
    """Zamiennik `ex.fetch_ohlcv(symbol, tf, limit=limit)` w exchanges/bitget.py i binance.py.
    Bez HAI_DANE_Z_POBIERACZA=1 — dokladnie stare wywolanie."""
    global _ost_raport
    if not _WLACZONY:
        return ex.fetch_ohlcv(symbol, tf, limit=limit)
    c = czytaj(symbol, tf, limit, gielda=gielda)
    with _licz_lock:
        _licz["plik" if c is not None else "gielda"] += 1
        if time.time() - _ost_raport > 600:
            logger.info(f"pobieracz: 10 min — z pliku {_licz['plik']}, z gieldy "
                        f"{_licz['gielda']} (brak/stary plik)")
            _licz["plik"] = _licz["gielda"] = 0
            _ost_raport = time.time()
    return c if c is not None else ex.fetch_ohlcv(symbol, tf, limit=limit)


# ---------------------------------------------------------------- lista symboli
def _gielda(nazwa: str):
    import ccxt
    cid, opcje, _ = GIELDY[nazwa]
    ex = getattr(ccxt, cid)({"enableRateLimit": True, "timeout": 20000, "options": opcje})
    ex.load_markets()
    return ex


def _perpy(ex) -> dict:
    """base -> rynek, tylko liniowe perpetuale rozliczane w USDT."""
    return {m["base"]: m for m in ex.markets.values()
            if m.get("swap") and m.get("linear") and m.get("settle") == "USDT"
            and m.get("active", True) is not False}


def _rynek(perpy: dict, coin: str):
    for pref, mn in PREFIKSY:
        m = perpy.get(pref + coin)
        if m is not None:
            return m, mn
    return None, None


def _coingecko(sciezka: str) -> list:
    import urllib.request
    u = f"https://api.coingecko.com/api/v3/coins/markets?vs_currency=usd&per_page=250&page=1{sciezka}"
    for _ in range(3):
        try:
            return json.loads(urllib.request.urlopen(
                urllib.request.Request(u, headers={"User-Agent": "hai-pobieracz"}), timeout=30).read())
        except Exception as e:
            logger.warning(f"CoinGecko: {e}")
            time.sleep(20)
    return []


def lista_coinow(perpy_bitget: dict) -> list:
    """Top ILE_TOP wg kapitalizacji bez stablecoinow, z perpem USDT na Bitget,
    plus symbole instancji. Przy awarii CoinGecko — ostatnia zapisana lista."""
    from hai_common.symbols import TRADING_SYMBOLS
    instancje = [s.split("/")[0] for s in TRADING_SYMBOLS]
    top = _coingecko("&order=market_cap_desc")
    stable = {x["symbol"].upper() for x in _coingecko("&category=stablecoins")}
    zapis = ARCHIWUM / "_lista_coinow.json"
    if not top or not stable:
        try:
            return json.loads(zapis.read_text())["coiny"]
        except Exception:
            return instancje
    wybrane, pominiete = [], []
    for x in top:
        c = x["symbol"].upper()
        if c in stable or c in wybrane:
            continue
        if _rynek(perpy_bitget, c)[0] is None:
            pominiete.append(c); continue
        wybrane.append(c)
        if len(wybrane) == ILE_TOP:
            break
    coiny = wybrane + [c for c in instancje if c not in wybrane]
    _zapisz_json(zapis, {"t": time.time(), "top": wybrane, "instancje": instancje,
                         "coiny": coiny, "pominiete_bez_perpa_bitget": pominiete})
    logger.info(f"lista: {len(wybrane)} z top kapitalizacji + {len(coiny) - len(wybrane)} "
                f"tylko z instancji = {len(coiny)} | pominiete (brak perpa Bitget): {pominiete[:15]}")
    return coiny


def zadania_gieldy(nazwa: str, ex, coiny: list) -> list:
    """[(coin, symbol_rynku, tf)] + zapis mapy coin -> rynek/mnoznik/kontrakt."""
    perpy = _perpy(ex); mapa = {}
    if nazwa == PRIORYTET:
        # Symbole instancji DOKLADNIE takie, jakich uzywa ich klient (parytet plikow).
        from hai_common.symbols import TRADING_SYMBOLS
        for s in TRADING_SYMBOLS:
            mapa[s.split("/")[0]] = {"symbol": s, "mnoznik": 1, "kontrakt": 1}
    for c in coiny:
        if c in mapa:
            continue
        m, mn = _rynek(perpy, c)
        if m is not None:
            mapa[c] = {"symbol": m["symbol"], "mnoznik": mn, "kontrakt": m.get("contractSize") or 1}
    _zapisz_json(ARCHIWUM / nazwa / "_symbole.json", {"t": time.time(), "mapa": mapa})
    return [(c, v["symbol"], tf) for c, v in mapa.items() for tf in INTERWALY]


# ---------------------------------------------------------------- petle
# 2026-09-14: pierwsza wersja (5 gield w watkach jednego procesu, kazde zapytanie po
# 300 swiec) zjadala caly rdzen: parsowanie ccxt ~50 ms CPU na odpowiedz, GIL wspolny
# dla 5 gield — obieg Bitget urosl do 90 s, a pliki do 200+ s. Teraz:
#  - PRIORYTET: Bitget x symbole instancji, pelne 300 swiec (parytet z instancja),
#    osobny proces, obieg ~24 s;
#  - TLO: reszta (pozostale coiny Bitget i 4 pozostale gieldy) PRZYROSTOWO — raz pelne
#    300, potem 5 ostatnich dopisywane do pliku (~60x mniej parsowania), osobny proces
#    na gielde, wolniej. Instancje nigdy nie czytaja plikow z tla.
def _jedno(ex, gielda, symbol, tf, przyrost=False):
    """-> (ok, byl_429). Wyjatki nie wychodza — jeden symbol nie zatrzymuje obiegu."""
    try:
        if przyrost:
            try:
                stare = json.loads(_plik(symbol, tf, gielda).read_text())["c"]
            except Exception:
                stare = None
            if stare:
                nowe = ex.fetch_ohlcv(symbol, tf, limit=5)
                if nowe and nowe[0][0] <= stare[-1][0]:        # zakladka = brak dziury
                    d = {c[0]: c for c in stare}
                    for c in nowe:
                        d[c[0]] = c                            # swieca w toku nadpisana nowsza
                    zapisz(symbol, tf, LIMIT, [d[k] for k in sorted(d)][-LIMIT:], gielda)
                    return True, False
        c = ex.fetch_ohlcv(symbol, tf, limit=LIMIT)
        if c:
            zapisz(symbol, tf, LIMIT, c, gielda)
            return True, False
        return False, False
    except Exception as e:
        if "429" in str(e) or "Too Many" in str(e) or "rate limit" in str(e).lower():
            time.sleep(2)
            return False, True
        logger.debug(f"{gielda} {symbol} {tf}: {e}")
        return False, False


def _coiny_z_pliku():
    try:
        p = ARCHIWUM / "_lista_coinow.json"
        return json.loads(p.read_text())["coiny"], p.stat().st_mtime
    except Exception:
        from hai_common.symbols import TRADING_SYMBOLS
        return [s.split("/")[0] for s in TRADING_SYMBOLS], 0.0


def petla_gieldy(nazwa: str, tryb: str):
    """tryb 'priorytet' (gielda PRIORYTET: symbole instancji, pelne 300) albo 'tlo'."""
    from concurrent.futures import ThreadPoolExecutor, wait
    from hai_common.symbols import TRADING_SYMBOLS
    if tryb == "priorytet":
        tempo = float(os.environ.get("HAI_POBIERACZ_TEMPO_BITGET", "6"))
    else:
        tempo = float(os.environ.get("HAI_POBIERACZ_TEMPO_TLO", "2"))
    krok = 1.0 / tempo
    przyrost = tryb == "tlo"
    instancje = set(TRADING_SYMBOLS)
    ex, zadania, wersja, obieg = None, [], None, 0
    # Zapytania wypuszczamy rowno co `krok` do puli watkow (tempo stale, bez serii).
    # Obieg nie czeka na maruderow dluzej niz 5 s; klucz w locie nie jest zlecany drugi raz.
    w_locie = {}
    with ThreadPoolExecutor(8) as pula:
        while True:
            try:
                coiny, mt = _coiny_z_pliku()
                if ex is None or wersja != mt:
                    ex = _gielda(nazwa)
                    wszystkie = zadania_gieldy(nazwa, ex, coiny)
                    if nazwa == PRIORYTET:
                        zadania = [z for z in wszystkie if (z[1] in instancje) == (tryb == "priorytet")]
                    else:
                        zadania = wszystkie
                    wersja = mt
                    logger.info(f"{nazwa}/{tryb}: {len(zadania) // len(INTERWALY)} symboli, tempo {tempo}/s, "
                                f"obieg ~{len(zadania) / tempo:.0f} s, {'przyrostowo' if przyrost else 'pelne 300'}")
                t0 = time.time(); fut = {}
                for i, (c, s, tf) in enumerate(zadania):
                    stary = w_locie.get((s, tf))
                    if stary is not None and not stary.done():
                        continue
                    zwloka = t0 + i * krok - time.time()   # jeden odczyt zegara (dwa dawaly ujemny sleep)
                    if zwloka > 0:
                        time.sleep(zwloka)
                    f = pula.submit(_jedno, ex, nazwa, s, tf, przyrost)
                    w_locie[(s, tf)] = f; fut[i] = f
                wait(list(fut.values()), timeout=5)
                wyn = {i: f.result() for i, f in fut.items() if f.done()}
                maruderzy = len(fut) - len(wyn)
                b429 = sum(1 for _, b in wyn.values() if b)
                # Dogrywka nieudanych w tym samym obiegu, zeby plik nie przekroczyl MAX_WIEK_S
                for i in [i for i, (ok, _) in wyn.items() if not ok]:
                    time.sleep(krok)
                    wyn[i] = _jedno(ex, nazwa, zadania[i][1], zadania[i][2], przyrost)
                bledy = sum(1 for ok, _ in wyn.values() if not ok)
                obieg += 1
                stan = {"t": time.time(), "gielda": nazwa, "tryb": tryb, "obieg": obieg,
                        "symboli": len(zadania) // 3, "czas_obiegu_s": round(time.time() - t0, 1),
                        "zapytan": len(zadania), "bledy": bledy, "b429": b429, "maruderzy": maruderzy}
                _zapisz_json(KATALOG / f"_stan_{nazwa}_{tryb}.json", stan)
                if obieg % 50 == 1 or bledy > len(zadania) * 0.05:
                    logger.info(f"{nazwa}/{tryb} obieg {obieg}: {stan['czas_obiegu_s']} s, bledy {bledy} "
                                f"(429: {b429}), maruderzy {maruderzy}")
            except Exception as e:
                logger.error(f"{nazwa}/{tryb}: petla — {type(e).__name__}: {e}; ponowie za 60 s")
                ex = None; time.sleep(60)


_ost_arch: dict = {}   # (gielda, coin, tf) -> ms ostatniej zarchiwizowanej swiecy


def archiwizuj():
    """Zamkniete swiece z plikow RAM -> parquet w magazynie (dopisanie + deduplikacja).
    Plik ruszamy tylko, gdy w RAM jest zamknieta swieca nowsza niz ostatnio zapisana —
    bez tego kazdy przebieg przepisywal ~1300 plikow (ok. minuty CPU co godzine)."""
    import pandas as pd
    n_plik = n_nowe = 0
    for g in GIELDY:
        try:
            mapa = json.loads((ARCHIWUM / g / "_symbole.json").read_text())["mapa"]
        except Exception:
            continue
        for coin, v in mapa.items():
            for tf in INTERWALY:
                try:
                    d = json.loads(_plik(v["symbol"], tf, g).read_text())
                except Exception:
                    continue
                zam = [c for c in d["c"] if c[0] + TF_MS[tf] <= d["t"] * 1000]   # bez swiecy w toku
                klucz = (g, coin, tf)
                if not zam or zam[-1][0] <= _ost_arch.get(klucz, -1):
                    continue
                df = pd.DataFrame(zam, columns=["ts", "open", "high", "low", "close", "volume"])
                df["timestamp"] = pd.to_datetime(df.pop("ts"), unit="ms")      # UTC bez strefy, jak magazyn
                p = ARCHIWUM / g / tf / f"{coin}.parquet"
                if p.exists():
                    stary = pd.read_parquet(p)
                    przed = len(stary)
                    df = pd.concat([stary, df]).drop_duplicates("timestamp", keep="last")
                else:
                    przed = 0
                df = df.sort_values("timestamp")[["timestamp", "open", "high", "low", "close", "volume"]]
                p.parent.mkdir(parents=True, exist_ok=True)
                tmp = p.with_name(p.name + ".tmp")
                df.to_parquet(tmp, index=False); os.replace(tmp, p)
                _ost_arch[klucz] = zam[-1][0]
                n_plik += 1; n_nowe += len(df) - przed
    logger.info(f"archiwum: {n_plik} plikow, {n_nowe} nowych swiec")


def main():
    # Wlasny handler: import hai_common (config/logger_filter) moze przestawic logowanie
    # na pliki instancji — pobieracz pisze na stdout uslugi.
    import multiprocessing as mp
    h = logging.StreamHandler()
    h.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] pobieracz: %(message)s"))
    logger.handlers[:] = [h]; logger.setLevel(logging.INFO); logger.propagate = False
    tylko = [g for g in os.environ.get("HAI_POBIERACZ_GIELDY", ",".join(GIELDY)).split(",") if g in GIELDY]
    coiny = lista_coinow(_perpy(_gielda("bitget")))          # zapisuje _lista_coinow.json dla procesow
    logger.info(f"start: gieldy {tylko}, {len(coiny)} coinow, katalog {KATALOG}, archiwum {ARCHIWUM}")
    plan = ([(PRIORYTET, "priorytet")] if PRIORYTET in tylko else []) + [(g, "tlo") for g in tylko]
    ctx = mp.get_context("fork")        # przed forkiem main nie ma watkow — fork bezpieczny
    procesy = {}
    def uruchom(g, tryb):
        p = ctx.Process(target=petla_gieldy, args=(g, tryb), name=f"pob-{g}-{tryb}", daemon=True)
        p.start(); procesy[(g, tryb)] = p
    for g, tryb in plan:
        uruchom(g, tryb)
    ost_lista, ost_arch = time.time(), 0.0
    while True:
        time.sleep(30)
        for (g, tryb), p in list(procesy.items()):
            if not p.is_alive():
                logger.error(f"proces {g}/{tryb} padl (exit {p.exitcode}) — uruchamiam ponownie")
                uruchom(g, tryb)
        teraz = time.time()
        if teraz - ost_lista > 86400:           # lista coinow raz na dobe (procesy wykryja zmiane pliku)
            try:
                lista_coinow(_perpy(_gielda("bitget")))
            except Exception as e:
                logger.error(f"odswiezenie listy: {e}")
            ost_lista = teraz
        if time.gmtime(teraz).tm_min >= 5 and teraz - ost_arch > 3000:   # archiwum ~co godzine, po :05
            try:
                archiwizuj()
            except Exception as e:
                logger.error(f"archiwum: {type(e).__name__}: {e}")
            ost_arch = teraz


if __name__ == "__main__":
    main()
