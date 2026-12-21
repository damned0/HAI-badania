#!/usr/bin/env python3
"""ZBR — WKLAD KOSZYKOW (2026-12-21, "No policz"). Produkcja z KRH: zysk $ kazdego koszyka po latach (start 1000, procent skladany
jak w portfelu) + ZBR bez danego koszyka (jego czesc salda zostaje gotowka; DEV dalej pozycza wolne SNP+SHR)."""
import os, time
src = open("zbr_trzy.py").read()
exec(src.split("\nV = {}")[0])
NAZ = {"DEV": "DEV (odkup paniki)", "SNP": "SNP (odkup paniki)", "NOW": "KRH krach (odkup paniki)", "SHR": "SHR short", "TRD": "TRD trend BTC/ETH"}
W = W0.copy(); W["rok"] = idx[W.ex.to_numpy()].year; W["kosz"] = W.zr.map(NAZ)
t_ = W.pivot_table(index="kosz", columns="rok", values="usd", aggfunc="sum").round(0)
t_["RAZEM"] = t_.sum(1); t_.loc["RAZEM"] = t_.sum(0)
print("=== zysk $ po latach (produkcja, start 1000 $ w 2023) ==="); print(t_.to_string())
s_ = W.groupby("kosz").agg(tx=("usd", "size"), WR=("usd", lambda x: round(100 * (x > 0).mean(), 1)), zysk=("usd", "sum"))
s_["udzial_w_zysku_proc"] = (100 * s_.zysk / s_.zysk.sum()).round(1); print(s_.round(0).to_string())
rok_saldo = pd.Series(mm0)  # info
print("\n=== ZBR bez jednego koszyka ===")
R = [mm0]
for zr in ("DEV", "SNP", "NOW", "SHR", "TRD"):
    ud = dict(UB); ud[zr] = 0.0
    mm, _ = licz3(f"bez {NAZ[zr]}", ud, **POZ0); R.append(mm)
for nm, zs in (("tylko odkup paniki (DEV+SNP+KRH)", ("SHR", "TRD")), ("tylko SHR", ("DEV", "SNP", "NOW", "TRD")), ("tylko TRD", ("DEV", "SNP", "NOW", "SHR"))):
    ud = dict(UB)
    for z in zs: ud[z] = 0.0
    mm, _ = licz3(nm, ud, **POZ0); R.append(mm)
print(pd.DataFrame(R).drop(columns=["najg_mies"]).to_string(index=False))
