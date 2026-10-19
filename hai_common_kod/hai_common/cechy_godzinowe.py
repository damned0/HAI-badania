#!/usr/bin/env python3
"""Cechy godzinowe — JEDNA implementacja cech dla treningu i handlu na zywo (2026-09-15).

DLACZEGO. Pomiar tools/parytet_100.py (99 coinow x 30 chwil, te same zamkniete swiece i dane "as-of"):
live liczyl cechy druga, reczna implementacja (features.build_features_live), ktora rozjechala sie z treningiem
(ml_trainer) w ~30 cechach: inne algorytmy S/R i Fibonacciego, wolumen przesuniety o swiece, inny trend_1h,
dywergencja na innym RSI, okna BB z/bez biezacej swiecy, stoch-RSI, DI, CCI, OBV; sciezka decyzji
(score_symbol) nie dostawala derywatow (funding/OI/taker/LS = stale); funding x100; rodziny offline
(CVD, przekrojowe, korelacje) co 6 h + bramka 8 h -> wartosci neutralne. Kazda poprawka pojedynczej cechy
w drugiej implementacji tylko odklada kolejny rozjazd.

JAK. Co godzine, po zamknieciu swiecy 1h, TEN SAM kod co trening (ml_trainer._build_one_symbol w trybie
tylko_ostatnie) liczy wiersz cech dla kazdego symbolu. Silnik czyta gotowy wiersz (features_snapshot.py).
Zmierzone na podzie: tryb tylko_ostatnie + ogon 3000-6000 swiec 1h = 0 roznic na 97 cechach wzgledem pelnego
treningu (rtol 1e-9), 1.3-2.5 s na symbol zamiast 12-26 s.

KOLEJNOSC (cron HH:02; wszystko pod jednym zamkiem magazynu, ten sam zamek bierze auto_pipeline):
  1. Binance fapi: zamkniete swiece 1h (od ostatniej w magazynie - 3 h) -> ohlcv/binance/1h + taker_ratio
     (ta sama swieca, ten sam wzor co fetch_taker_data.rows_to_df), orderflow (collect_orderflow.collect_symbol).
  2. LS ratio (Coinalyze, ls_ratio_collector.process_symbol) — rownolegle, limit 40 zapytan/min.
  3. Rodziny offline: licz_cechy_cvd, licz_cechy_przekrojowe, licz_korelacje_btc (~40 s).
  4. Wiersz cech dla kazdego symbolu (ml_trainer, tylko_ostatnie=1). Swiece czytane przez hak
     ml_trainer._czytaj_swiece: tylko zamkniete, 1h obciete do OGON_1H, dla 4h/1d dopisana swieca "w toku"
     (tf_w_toku uzywa z niej tylko znacznika czasu — wartosc liczona z ceny 1h, jak w treningu).
  5. Zapis atomowy: {WYJ}/cechy.parquet + meta.json (swieca, utworzono, symbole, braki, czasy krokow).
Brak wiersza symbolu = silnik NIE handluje tym symbolem w tej godzinie (zadnych wartosci neutralnych).
"""
import argparse, fcntl, json, logging, os, sys, threading, time
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor, TimeoutError as FutureTimeout, as_completed
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(os.environ.get("HAI_ROOT", "/root/ProjektHAI"))
WH = Path(os.environ.get("HAI_WH", str(ROOT / "data_warehouse")))
WYJ = Path(os.environ.get("HAI_CECHY_DIR", "/dev/shm/hai_cechy"))
ZAMEK = Path(os.environ.get("HAI_MAGAZYN_ZAMEK", "/run/lock/hai_magazyn.lock"))
OGON_1H = int(os.environ.get("HAI_CECHY_OGON_1H", "4000"))
H_MS = 3_600_000
TF_H = {"1h": 1, "4h": 4, "1d": 24}
MARTWE = {"WAVES", "OCEAN", "FTM", "OMG", "MKR", "TON", "ICX", "STORJ"}
log = logging.getLogger("cechy_godzinowe")
if str(ROOT / "hai_common") not in sys.path:          # na poziomie modulu: procesy "spawn" tez musza to miec
    sys.path.insert(0, str(ROOT / "hai_common"))


def teraz_utc() -> pd.Timestamp:
    return pd.Timestamp.now("UTC").tz_localize(None)


def ostatnia_zamknieta(t: pd.Timestamp = None) -> pd.Timestamp:
    """otwarcie ostatniej ZAMKNIETEJ swiecy 1h"""
    return (t or teraz_utc()).floor("h") - pd.Timedelta(hours=1)


def zapis_atomowy(df: pd.DataFrame, path: Path):
    tmp = path.with_suffix(path.suffix + f".tmp{os.getpid()}")
    df.to_parquet(tmp, compression="snappy", index=False)
    os.replace(tmp, path)


# ── 1. swiece 1h + taker z Binance (zamkniete) ───────────────────────────────
def _klines_zamkniete(sym: str, od_ms: int, do_ms: int) -> list:
    import requests
    r = requests.get("https://fapi.binance.com/fapi/v1/klines", timeout=20,
                     params={"symbol": f"{sym}USDT", "interval": "1h", "startTime": od_ms, "endTime": do_ms - 1, "limit": 1000})
    if r.status_code == 400:
        return []
    r.raise_for_status()
    j = r.json()
    if not isinstance(j, list):
        raise RuntimeError(str(j)[:160])
    return [k for k in j if int(k[0]) + H_MS <= do_ms]          # tylko zamkniete


def odswiez_swiece_taker(sym: str, do: pd.Timestamp) -> str:
    """do = otwarcie biezacej (niezamknietej) swiecy; dociaga zamkniete < do."""
    sys.path.insert(0, str(WH))
    from fetch_taker_data import rows_to_df          # ten sam wzor taker_buy_ratio co historia
    p1 = WH / "ohlcv" / "binance" / "1h" / f"{sym}.parquet"
    pt = WH / "derivatives" / "taker_ratio" / f"{sym}.parquet"
    if not p1.exists():
        return "brak pliku 1h"
    stare = pd.read_parquet(p1)
    stare["timestamp"] = pd.to_datetime(stare["timestamp"]).dt.tz_localize(None)
    ost = stare["timestamp"].max()
    od = min(ost - pd.Timedelta(hours=3), do - pd.Timedelta(hours=3))
    do_ms = int(do.tz_localize("UTC").timestamp() * 1000)
    k = _klines_zamkniete(sym, int(od.tz_localize("UTC").timestamp() * 1000), do_ms)
    if not k:
        return "brak swiec"
    nowe = pd.DataFrame({"timestamp": pd.to_datetime([int(x[0]) for x in k], unit="ms"),
                         "open": [float(x[1]) for x in k], "high": [float(x[2]) for x in k],
                         "low": [float(x[3]) for x in k], "close": [float(x[4]) for x in k],
                         "volume": [float(x[5]) for x in k]})
    m = (pd.concat([stare, nowe], ignore_index=True).drop_duplicates("timestamp", keep="last")
         .sort_values("timestamp").reset_index(drop=True))
    m["timestamp"] = m["timestamp"].astype(stare["timestamp"].dtype)
    zapis_atomowy(m, p1)
    t = rows_to_df(k)
    if pt.exists():
        st = pd.read_parquet(pt); st["timestamp"] = pd.to_datetime(st["timestamp"]).dt.tz_localize(None)
        t = (pd.concat([st, t], ignore_index=True).drop_duplicates("timestamp", keep="last")
             .sort_values("timestamp").reset_index(drop=True))
        t["timestamp"] = t["timestamp"].astype(st["timestamp"].dtype)
    zapis_atomowy(t, pt)
    return f"+{int((nowe.timestamp > ost).sum())} swiec"


def krok_swiece(symbole, do, watki=4):
    sys.path.insert(0, str(WH / "orderflow"))
    import collect_orderflow as CO
    prov = CO.get_provider(None)                        # jak cron kolektora (ORDERFLOW_PROVIDER, domyslnie binance)
    z_of = {p.stem for p in (CO.OUT_ROOT / prov.name).glob("*.parquet")}   # tylko symbole juz w rotacji kolektora
    wyn = {}

    def jeden(s):
        try:
            r = odswiez_swiece_taker(s, do)
        except Exception as e:
            r = f"BLAD swiece: {e}"
        try:
            if s in z_of:
                CO.collect_symbol(prov, s)
        except Exception as e:
            r += f" | BLAD orderflow: {e}"
        return s, r

    with ThreadPoolExecutor(watki) as ex:
        for s, r in ex.map(jeden, symbole):
            wyn[s] = r
    return wyn


LS_LIMIT_S = float(os.environ.get("HAI_CECHY_LS_LIMIT_S", "300"))


def krok_ls(symbole, stop=None):
    sys.path.insert(0, str(WH))
    import ls_ratio_collector as LS                     # Coinalyze, klucz z .env.secrets (tylko VPS)
    wyn = {}
    for s in symbole:
        if stop is not None and stop.is_set():
            wyn[s] = "POMINIETE (limit czasu)"          # dociagnie nastepna godzina (append-delta)
            continue
        try:
            wyn[s] = LS.process_symbol(s)
        except Exception as e:
            wyn[s] = f"BLAD {e}"
        time.sleep(LS.SLEEP)
    return wyn


def krok_offline():
    import subprocess
    czasy = {}
    for skrypt in ("licz_cechy_cvd.py", "licz_cechy_przekrojowe.py", "licz_korelacje_btc.py"):
        t0 = time.time()
        r = subprocess.run([sys.executable, str(WH / skrypt)], capture_output=True, text=True, timeout=900)
        czasy[skrypt] = (round(time.time() - t0, 1), r.returncode)
        if r.returncode:
            log.error(f"{skrypt}: kod {r.returncode}: {r.stderr[-400:]}")
    return czasy


# ── 4. wiersz cech: ten sam kod co trening ───────────────────────────────────
def _hak_swiec(do: pd.Timestamp):
    """ml_trainer._czytaj_swiece dla chwili `do` (otwarcie biezacej swiecy): tylko zamkniete swiece,
    1h obciete do OGON_1H, 4h/1d z dopisana swieca w toku (jej close = ostatnie zamkniecie 1h)."""
    import hai_common.ml_trainer as mt

    def czytaj(symbol, tf):
        d = pd.read_parquet(mt.WH_BASE / tf / f"{symbol}.parquet")
        d["timestamp"] = pd.to_datetime(d["timestamp"]).dt.tz_localize(None)
        d = d.drop_duplicates("timestamp", keep="last").sort_values("timestamp")
        d = d[d["timestamp"] + pd.Timedelta(hours=TF_H[tf]) <= do]          # tylko zamkniete
        if tf == "1h":
            return d.tail(OGON_1H).reset_index(drop=True)
        ost1h = do - pd.Timedelta(hours=1)
        okres = ost1h.floor("4h") if tf == "4h" else ost1h.floor("D")
        if d.empty or d["timestamp"].iloc[-1] < okres:
            h = pd.read_parquet(mt.WH_BASE / "1h" / f"{symbol}.parquet")
            h["timestamp"] = pd.to_datetime(h["timestamp"]).dt.tz_localize(None)
            h = h[(h["timestamp"] >= okres) & (h["timestamp"] <= ost1h)]
            if len(h):
                w = {"timestamp": okres, "open": h["open"].iloc[0], "high": h["high"].max(), "low": h["low"].min(),
                     "close": h["close"].iloc[-1], "volume": h["volume"].sum()}
                d = pd.concat([d, pd.DataFrame([w])], ignore_index=True)
        return d.reset_index(drop=True)
    return czytaj


def _wiersz(args):
    sym, do_iso = args
    import hai_common.ml_trainer as mt
    do = pd.Timestamp(do_iso)
    mt._czytaj_swiece = _hak_swiec(do)
    try:
        df = mt._build_one_symbol(sym, tylko_ostatnie=1)
    except Exception as e:
        return sym, None, f"BLAD {type(e).__name__}: {e}"
    if df is None or df.empty:
        return sym, None, "pusty"
    r = df.iloc[[-1]].copy()
    r["timestamp"] = pd.to_datetime(r["timestamp"]).dt.tz_localize(None)
    oczek = do - pd.Timedelta(hours=1)
    if r["timestamp"].iloc[0] != oczek:
        return sym, None, f"ostatnia swieca {r['timestamp'].iloc[0]} != {oczek} (dziura w danych)"
    return sym, r, "ok"


def krok_cechy(symbole, do, procesy=3):
    import multiprocessing as mp
    wiersze, braki = [], {}
    with ProcessPoolExecutor(procesy, mp_context=mp.get_context("spawn")) as ex:
        for sym, r, info in ex.map(_wiersz, [(s, str(do)) for s in symbole]):
            if r is None:
                braki[sym] = info
            else:
                wiersze.append(r)
    return (pd.concat(wiersze, ignore_index=True) if wiersze else pd.DataFrame()), braki


def symbole_domyslne():
    p = WH / "ohlcv" / "binance" / "1h"
    return sorted(f.stem for f in p.glob("*.parquet") if f.stem not in MARTWE)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--symbole", default="", help="po przecinku; puste = caly magazyn bez martwych coinow")
    ap.add_argument("--bez-pobierania", action="store_true", help="tylko kroki 3-5 (dane juz swieze)")
    ap.add_argument("--bez-ls", action="store_true", help="bez Coinalyze (np. pod bez kluczy)")
    ap.add_argument("--procesy", type=int, default=3)
    ap.add_argument("--do", default="", help="TEST: otwarcie 'biezacej' swiecy (ISO); puste = teraz")
    a = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    t0 = time.time()
    do = pd.Timestamp(a.do) if a.do else teraz_utc().floor("h")
    symbole = [s for s in a.symbole.split(",") if s] or symbole_domyslne()
    meta = {"swieca": str(do - pd.Timedelta(hours=1)), "start": str(teraz_utc()), "kroki": {}}
    WYJ.mkdir(parents=True, exist_ok=True)
    ZAMEK.parent.mkdir(parents=True, exist_ok=True)
    with open(ZAMEK, "w") as zf:
        fcntl.flock(zf, fcntl.LOCK_EX)                   # auto_pipeline bierze ten sam zamek na ingest/licz_*
        meta["kroki"]["zamek_s"] = round(time.time() - t0, 1)
        if not a.bez_pobierania:
            t1 = time.time()
            # Klucz Coinalyze jest wspolny z auto_pipeline (00/06/12/18 CEST): jego 429 wydluzaly ten krok
            # do 20-30 min i zadanie cech spoznialo sie za okno sygnalow hybrydy. ls_ratio dostaje limit czasu.
            stop_ls = threading.Event()
            with ThreadPoolExecutor(1) as ex:
                f_ls = None if a.bez_ls else ex.submit(krok_ls, symbole, stop_ls)
                sw = krok_swiece(symbole, do)
                if f_ls:
                    try:
                        ls = f_ls.result(timeout=max(5.0, LS_LIMIT_S - (time.time() - t1)))
                    except FutureTimeout:
                        stop_ls.set()
                        ls = f_ls.result()               # konczy biezacy symbol (najwyzej ~1 zadanie), reszta pominieta
                else:
                    ls = {}
            bl = {s: r for s, r in sw.items() if "BLAD" in r}
            meta["kroki"]["swiece_s"] = round(time.time() - t1, 1); meta["bledy_swiec"] = bl
            meta["bledy_ls"] = {s: r for s, r in ls.items() if str(r).startswith("BLAD")}
            meta["ls_pominiete"] = sorted(s for s, r in ls.items() if str(r).startswith("POMINIETE"))
            t1 = time.time(); meta["kroki"]["offline"] = krok_offline(); meta["kroki"]["offline_s"] = round(time.time() - t1, 1)
        t1 = time.time()
        C, braki = krok_cechy(symbole, do, a.procesy)
        meta["kroki"]["cechy_s"] = round(time.time() - t1, 1)
    meta.update(utworzono=str(teraz_utc()), symbole=int(len(C)), braki=braki, trwalo_s=round(time.time() - t0, 1))
    if len(C):
        zapis_atomowy(C, WYJ / "cechy.parquet")
        C.to_parquet(WYJ / f"cechy_{(do - pd.Timedelta(hours=1)):%Y%m%d%H}.parquet", index=False)   # historia (do bramki)
        for f in sorted(WYJ.glob("cechy_20*.parquet"))[:-240]:                                    # 10 dni wstecz
            f.unlink(missing_ok=True)
    tmp = WYJ / f"meta.json.tmp{os.getpid()}"
    tmp.write_text(json.dumps(meta, indent=1, ensure_ascii=False)); os.replace(tmp, WYJ / "meta.json")
    log.info(f"swieca {meta['swieca']}: {len(C)} symboli, brakow {len(braki)}, {meta['trwalo_s']} s | {meta['kroki']}")
    if braki:
        log.warning(f"braki: {dict(list(braki.items())[:10])}")
    return 0 if len(C) else 2


if __name__ == "__main__":
    sys.exit(main())
