#!/usr/bin/env python3
"""Hybryda LIVE (2026-09-15) — hybrydy 6 modeli SHORT i LONG (6 h, cel/stop 1,5/1,5 ATR), sygnaly co godzine.

Zrodlo: WFV 12x45 (hybryda LXC+ERH|srednia), finalne modele przetrenowane 15.09 na podzie (zbior z naprawionym
fundingiem). Oczekiwanie z WFV i tygodnia poza proba: ~20-25 tx/dzien na 99 coinach, WR 45-52%, wynik ujemny —
to TEST NA PAPERZE (LAB), czy hybryda na zywo (cechy liczone kodem treningu) zachowuje sie jak w WFV.
Opcjonalnie regula "slaby coin po podskoku" dla shortow (HAI_HYBRYDA_REGULA=1; domyslnie wylaczona).

Co godzine (cron HH:10, po zadaniu cech cechy_godzinowe.py):
  1. wiersze cech z zadania (/dev/shm/hai_cechy/cechy.parquet) — ten sam kod co trening; tylko coiny z uniwersum modelu,
  2. dla kazdej strony 6 modeli z paczki (model_registry/hybryda_6h_20260915/{S,L}) -> p; percentyl przyczynowy kazdego modelu wzgledem
     wynikow z poprzednich 168 h wszystkich coinow (min. 500), srednia 6 percentyli = hybryda, jej percentyl 168 h,
     IDENTYCZNIE jak tools/wfv_hybrydy.przyczynowy_pct (historia startowa: tydzien referencyjny paczki, poza proba),
  3. sygnal: percentyl hybrydy >= prog z paczki (0,9913); coin z sygnalem w obie strony -> wyzszy percentyl,
  4. zapis: /dev/shm/hai_cechy/hybryda_sygnaly.json (dla silnika) + historia i dziennik (meta/hybryda_live/).
Silnik (HAI_HYBRYDA_LIVE=1) bierze sygnal tylko dla ostatniej zamknietej swiecy i do 25 min po jej zamknieciu.
"""
import json, logging, os, sys, time
from pathlib import Path
from typing import Dict, Optional, Tuple

import numpy as np
import pandas as pd

ROOT = Path(os.environ.get("HAI_ROOT", "/root/ProjektHAI"))
PACZKI = Path(os.environ.get("HAI_HYBRYDA_PACZKI", str(ROOT / "model_registry" / "hybryda_6h_20260915")))
STAN = Path(os.environ.get("HAI_HYBRYDA_STAN", str(ROOT / "data_warehouse" / "meta" / "hybryda_live")))
KAT = Path(os.environ.get("HAI_CECHY_DIR", "/dev/shm/hai_cechy"))
PLIK_SYG = KAT / "hybryda_sygnaly.json"
STRONY = {"SHORT": "S", "LONG": "L"}
OKNO_H = 168
MIN_REF = 500
MAX_WIEK_MIN = float(os.environ.get("HAI_CECHY_MAX_WIEK_MIN", "25"))
TYPY = ("lgb", "xgb", "cat", "et", "rf", "hgb")
log = logging.getLogger("hybryda_live")


def _pct(hist: pd.DataFrame, t: pd.Timestamp, v: np.ndarray) -> np.ndarray:
    """percentyl wartosci v wzgledem historii z (t-168h, t) — jak wfv_hybrydy.przyczynowy_pct"""
    ref = np.sort(hist.v.values[(hist.t.values > np.datetime64(t - pd.Timedelta(hours=OKNO_H))) & (hist.t.values < np.datetime64(t))])
    if len(ref) < MIN_REF:
        return np.full(len(v), np.nan)
    return np.searchsorted(ref, v, side="right") / len(ref)


def _Xp(d: pd.DataFrame, c, t):
    x = d[c].astype(np.float32).replace([np.inf, -np.inf], np.nan)
    return x.fillna(0) if t in ("et", "rf") else x


def _strona(strona, t, C, pacz_dir, stan_dir):
    import joblib
    stan_dir.mkdir(parents=True, exist_ok=True)
    fm, fh = stan_dir / "historia_modeli.parquet", stan_dir / "historia_hybrydy.parquet"
    if not fm.exists():                                   # start: tydzien referencyjny paczki (poza proba)
        r = pd.read_parquet(pacz_dir / "referencja_168h.parquet").rename(columns={"_t": "t", "p": "v"})
        r[["t", "symbol", "model", "v"]].to_parquet(fm, index=False)
        h = pd.read_parquet(pacz_dir / "referencja_hybryda.parquet")[["_t", "symbol", "hybryda"]].rename(columns={"_t": "t", "hybryda": "v"})
        h.to_parquet(fh, index=False)
    HM, HH = pd.read_parquet(fm), pd.read_parquet(fh)
    for H in (HM, HH):
        H["t"] = pd.to_datetime(H.t).astype("datetime64[ns]")
    if (HH.t == t).any():
        return None
    pacz = json.loads((pacz_dir / "paczka.json").read_text())
    C = C[C.symbol.isin(set(HM.symbol.unique()))].reset_index(drop=True)
    P = pd.DataFrame({"symbol": C.symbol})
    for m in TYPY:
        b = joblib.load(pacz_dir / f"model_{m}.pkl")
        p = b["model"].predict_proba(_Xp(C, b["cechy"], m))[:, 1]
        P[m] = _pct(HM[HM.model == m], t, p)
        HM = pd.concat([HM, pd.DataFrame({"t": t, "symbol": C.symbol, "model": m, "v": p})], ignore_index=True)
    P["hybryda"] = P[list(TYPY)].mean(axis=1)
    P["hyb_pct"] = _pct(HH, t, P.hybryda.values)
    HH = pd.concat([HH, pd.DataFrame({"t": t, "symbol": C.symbol, "v": P.hybryda})], ignore_index=True)
    granica = t - pd.Timedelta(days=30)
    HM[HM.t > granica].to_parquet(fm, index=False); HH[HH.t > granica].to_parquet(fh, index=False)
    P = P.join(C[["resid_ret_24h", "rsi", "vwap_dev", "momentum", "atr_pct"]])
    P["sygnal"] = P.hyb_pct >= pacz["prog_hybrydy_pct"]
    if strona == "SHORT" and os.environ.get("HAI_HYBRYDA_REGULA") == "1" and (pacz_dir / "regula_progi.json").exists():
        reg = json.loads((pacz_dir / "regula_progi.json").read_text())["progi_tercyle_okna_1_6"]
        P["sygnal"] &= (P.resid_ret_24h <= reg["resid_ret_24h"][0]) & ((P.rsi >= reg["rsi"][1]) | (P.vwap_dev >= reg["vwap_dev"][1]) | (P.momentum >= reg["momentum"][1]))
    P["strona"] = strona
    return P, pacz["prog_hybrydy_pct"]


def policz() -> int:
    meta = json.loads((KAT / "meta.json").read_text())
    t = pd.Timestamp(meta["swieca"])
    oczek = pd.Timestamp.now("UTC").tz_localize(None).floor("h") - pd.Timedelta(hours=1)
    if t != oczek:
        log.error(f"zadanie cech nieaktualne: swieca {t}, oczekiwana {oczek} — bez sygnalow"); return 2
    C = pd.read_parquet(KAT / "cechy.parquet")
    wyniki, progi = [], {}
    for strona, sk in STRONY.items():
        w = _strona(strona, t, C, PACZKI / sk, STAN / sk)
        if w is None:
            log.info(f"swieca {t} ({strona}) juz policzona"); return 0
        wyniki.append(w[0]); progi[strona] = w[1]
    P = pd.concat(wyniki, ignore_index=True)
    S = P[P.sygnal].sort_values("hyb_pct", ascending=False).drop_duplicates("symbol")   # oba kierunki -> wyzszy percentyl
    wynik = {"swieca": str(t), "utworzono": str(pd.Timestamp.now("UTC").tz_localize(None)), "progi": progi,
             "uniwersum": int(P.symbol.nunique()),
             "sygnaly": [{"symbol": r.symbol, "strona": r.strona, "hyb_pct": round(float(r.hyb_pct), 5), "atr_pct": float(r.atr_pct)}
                         for r in S.itertuples()]}
    tmp = KAT / f"hybryda_sygnaly.json.tmp{os.getpid()}"; tmp.write_text(json.dumps(wynik, indent=1)); os.replace(tmp, PLIK_SYG)
    dz = STAN / "dziennik.parquet"
    zapis = P.assign(t=t)[["t", "symbol", "strona", "hyb_pct", "sygnal", "resid_ret_24h", "rsi", "vwap_dev", "momentum", "atr_pct"]]
    zapis = zapis[zapis.hyb_pct >= 0.95]
    (pd.concat([pd.read_parquet(dz), zapis], ignore_index=True) if dz.exists() else zapis).to_parquet(dz, index=False)
    log.info(f"swieca {t}: SHORT {int((S.strona == 'SHORT').sum())}, LONG {int((S.strona == 'LONG').sum())} sygnalow: "
             f"{[(x['symbol'], x['strona'][0]) for x in wynik['sygnaly']]}")
    return 0


# ── odczyt w silniku ─────────────────────────────────────────────────────────
_ST = {"mtime": None, "dane": None}


def wlaczony() -> bool:
    return os.environ.get("HAI_HYBRYDA_LIVE", "").strip() == "1"


def sygnal(symbol: str) -> Tuple[Optional[Dict], str]:
    """(sygnal, 'ok') dla ostatniej zamknietej swiecy w oknie wejscia albo (None, powod)."""
    try:
        mt = PLIK_SYG.stat().st_mtime
    except FileNotFoundError:
        return None, "brak pliku sygnalow"
    if mt != _ST["mtime"]:
        _ST.update(mtime=mt, dane=json.loads(PLIK_SYG.read_text()))
    d = _ST["dane"]; teraz = pd.Timestamp.now("UTC").tz_localize(None)
    sw = pd.Timestamp(d["swieca"])
    if sw != teraz.floor("h") - pd.Timedelta(hours=1):
        return None, "sygnaly nieaktualne"
    if (teraz - (sw + pd.Timedelta(hours=1))).total_seconds() / 60 > MAX_WIEK_MIN:
        return None, "po oknie wejscia"
    s = symbol.split("/")[0].split(":")[0]
    for x in d["sygnaly"]:
        if x["symbol"] in (s, "1000" + s) or (s.startswith("1000") and x["symbol"] == s[4:]):
            return x, "ok"
    return None, "brak sygnalu"


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    # zadanie cech moze konczyc po HH:15 (pipeline 00/06/12/18 spowalnia pobieranie swiec 3-5x);
    # silnik i tak odrzuca sygnaly starsze niz HAI_CECHY_MAX_WIEK_MIN (25) od zamkniecia swiecy,
    # wiec czekamy do ok. HH:25 (start HH:10 + 15 prob), nie dluzej
    for proba in range(15):
        try:
            k = policz()
        except FileNotFoundError as e:
            log.error(f"brak pliku: {e}"); k = 2
        if k != 2:
            sys.exit(k)
        time.sleep(60)
    sys.exit(2)
