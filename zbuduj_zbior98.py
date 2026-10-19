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


def main():
    t0 = time.time()
    import poszukiwania as PZ
    PZ.GEOMETRIE = [(1.5, 1.5)]; PZ.HORYZONTY = [6]
    surowy = os.path.join(TU, "_surowy98.parquet")
    Z = PZ.przygotuj(surowy, [])
    print(f"zbudowane: {Z.shape}, {Z.symbol.nunique()} monet ({time.time() - t0:.0f} s)", flush=True)
    Z = Z.drop(columns=[c for c in PRZECIEK if c in Z.columns])
    Z = Z[pd.to_datetime(Z._t) >= pd.Timestamp("2023-01-01")].reset_index(drop=True)
    for c in Z.columns:
        if pd.api.types.is_float_dtype(Z[c]): Z[c] = Z[c].astype(np.float32)
    Z.to_parquet(WYJ, index=False)
    g = set(open(os.path.join(TU, "lista98.txt")).read().split())
    print(f"zapisane {WYJ}: {len(Z)} wierszy, {Z.shape[1]} kolumn, {Z.symbol.nunique()} monet, {Z._t.min()}..{Z._t.max()}; "
          f"brak z 98: {sorted(g - set(Z.symbol.unique()))} ({time.time() - t0:.0f} s)", flush=True)


if __name__ == "__main__":
    main()
