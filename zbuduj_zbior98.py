#!/usr/bin/env python3
"""PRZEBUDOWA ZBIORU HYBRYDY NA 98 GRANYCH MONET (2026-10-19, "przebuduj zbior na GH i tyle").

Stary zbior (wydanie zbior-hybryda-12102026, 61 monet) nie mial 37 z 98 granych monet: 30 notowanych po 2023 i 7 starych
(m.in. pulapka prefiksu 1000). Tu ten sam przepis co 12.10, ale na dzisiejszym magazynie (wydanie dane-magazyn-98-20261019):
  hai_common.ml_trainer.build_dataset (HAI_SYMBOLS = 98 granych) -> poszukiwania.przygotuj (etykieta sciezki 1,5/1,5/6 h
  L i S, _koszt_atr) -> wyrzucone 9 cech widzacych przyszlosc (przeciek 13.09) -> od 2023-01-01 -> float32.
Wynik: hybryda98_1.5_1.5_6_od2023.parquet. Uzycie: HAI_WH=.../data_warehouse HAI_ROOT=... python zbuduj_zbior98.py
"""
import os, sys, time
import numpy as np, pandas as pd
TU = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(TU, "hai_common_kod")); sys.path.insert(0, TU)
os.environ.setdefault("HAI_SYMBOLS", ",".join(open(os.path.join(TU, "lista98.txt")).read().split()))
PRZECIEK = ["rsi_4h", "rsi_1d", "trend_4h", "trend_1d", "r_htf_trend_4h", "resid_ret_4h", "btc_trend_4h", "btc_trend_1d", "btc_rsi_4h"]
WYJ = os.path.join(TU, "hybryda98_1.5_1.5_6_od2023.parquet")


def jedna(sym):
    """jedna moneta: cechy (ml_trainer) -> higiena adx -> etykieta sciezki 1,5/1,5/6 L+S i _koszt_atr (jak
    poszukiwania.przygotuj) -> bez 9 cech z przeciekiem -> od 2023 -> float32. Strumieniowo, bo calosc naraz (4 monety
    rownolegle, od 2021) przekroczyla 16 GB maszyny GitHub (kod 143, 19.10)."""
    import hai_common.ml_trainer as mt
    import poszukiwania as PZ
    g = mt._build_one_symbol(sym, None)
    if g is None or g.empty:
        return None
    if "adx_14" in g.columns:
        g = g[g["adx_14"] > 0]
    g = g.copy(); g["symbol"] = sym; g["_t"] = pd.to_datetime(g["timestamp"])
    o = pd.read_parquet(f"{PZ.ROOT}/data_warehouse/ohlcv/binance/1h/{sym}.parquet")
    o["timestamp"] = pd.to_datetime(o["timestamp"]); o = o.drop_duplicates("timestamp").sort_values("timestamp").reset_index(drop=True)
    c, h, l = (o[k].values.astype(float) for k in ("close", "high", "low"))
    atr = mt.calc_atr(h, l, c, mt.ATR_PERIOD)
    pos = pd.Series(np.arange(len(o)), index=o["timestamp"])
    idx = pos.reindex(g["_t"]).values
    g = g[~np.isnan(idx)].copy(); idx = idx[~np.isnan(idx)].astype(int)
    g["_koszt_atr"] = PZ.KOSZT_CENY / np.maximum(g["atr_pct"].values if "atr_pct" in g else 1.0, 0.05)
    for st, nm in ((1, "L"), (-1, "S")):
        g[f"r_1.5_1.5_6_{nm}"] = PZ.wyniki_sciezki(c, h, l, atr, 1.5, 1.5, 6, st)[idx]
    g = g.drop(columns=[k for k in PRZECIEK if k in g.columns])
    g = g[g["_t"] >= pd.Timestamp("2023-01-01")].reset_index(drop=True)
    for k in g.columns:
        if pd.api.types.is_float_dtype(g[k]): g[k] = g[k].astype(np.float32)
    return g


def main():
    t0 = time.time()
    from joblib import Parallel, delayed
    mon = os.environ["HAI_SYMBOLS"].split(",")
    czesci = []
    for i in range(0, len(mon), 8):                       # porcje po 8 monet, 2 procesy — pamiec pod kontrola
        wyn = Parallel(n_jobs=int(os.environ.get("HAI_N_PARALLEL", "2")), backend="loky")(delayed(jedna)(s) for s in mon[i:i + 8])
        czesci += [w for w in wyn if w is not None and len(w)]
        print(f"  {min(i + 8, len(mon))}/{len(mon)} monet, wierszy {sum(len(x) for x in czesci):,} ({time.time() - t0:.0f} s)", flush=True)
    kol = sorted(set().union(*[set(x.columns) for x in czesci]))
    Z = pd.concat([x.reindex(columns=kol) for x in czesci], ignore_index=True)
    Z["_r"] = Z.groupby("symbol")["_t"].rank(pct=True).astype(np.float32)
    Z.to_parquet(WYJ, index=False)
    g = set(open(os.path.join(TU, "lista98.txt")).read().split())
    print(f"zapisane {WYJ}: {len(Z)} wierszy, {Z.shape[1]} kolumn, {Z.symbol.nunique()} monet, {Z._t.min()}..{Z._t.max()}; "
          f"brak z 98: {sorted(g - set(Z.symbol.unique()))} ({time.time() - t0:.0f} s)", flush=True)


if __name__ == "__main__":
    main()
