#!/usr/bin/env python3
"""ZBR dzis (C, bez dokladki FNL) -> dzienny wynik USDT na saldzie 1000 (do laczenia z silnikiem trendu, 2026-10-24)."""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import swiat_u100 as U
Wd = U.zbuduj(); idx, n = Wd["idx"], Wd["n"]
w = U.graj(Wd, Wd["P"], U.SYS4, ekstra=dict(E=40, m=0.25, usd=0.0)); tx = w["txdf"]
print(U.NAGL); print(U.linia(w))
d = tx.groupby(idx[np.clip(tx.pl.astype(int), 0, n - 1)].normalize()).pnl.sum()
d.to_csv(f"zbr_dzienny_{os.environ.get('GIELDA', 'binance')}.csv")
