#!/usr/bin/env python3
"""Doklejenie cechy_nowe.parquet do zbioru hybrydy (kolejnosc wierszy bez zmian, jak w wfv z 18.10) i listy cech wariantow:
baza / +K / +P / +H / +KPH. Uzycie: hyb_cechy_wfv.py zbior.parquet cechy_nowe.parquet wyjscie.parquet"""
import sys, pandas as pd
z, n, w = sys.argv[1:4]
Z = pd.read_parquet(z); baza = list(Z.columns); C = pd.read_parquet(n)
Z["_t"] = pd.to_datetime(Z._t); C["_t"] = pd.to_datetime(C._t)
M = Z.merge(C, on=["symbol", "_t"], how="left", validate="one_to_one"); assert len(M) == len(Z)
M.to_parquet(w, index=False); nowe = [c for c in C.columns if c not in ("symbol", "_t")]
for nz, pre in (("baza", ()), ("K", ("nk_",)), ("P", ("np_",)), ("H", ("nh_",)), ("KPH", ("nk_", "np_", "nh_"))):
    open(f"cechy_{nz}.txt", "w").write("\n".join(baza + [c for c in nowe if c.startswith(pre)]) if pre else "\n".join(baza))
print(M.shape, len(nowe))
