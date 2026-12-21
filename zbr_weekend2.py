#!/usr/bin/env python3
"""ZBR — WEEKEND BEZ DEV na produkcji z KRH (2026-12-21). Kontrola do zbr_trzy: odpornosc (100 losowan) i lata."""
import os, time
src = open("zbr_trzy.py").read()
exec(src.split("\nV = {}")[0])
def mw(zr_set):
    mk = {k_: np.ones(len(v_), bool) for k_, v_ in TX.items()}
    for zr in zr_set: mk[zr] = idx[TX[zr].f.to_numpy()].dayofweek < 5
    return mk
WAR = [("PRODUKCJA (z KRH)", ()), ("DEV bez weekendu", ("DEV",)), ("DEV+SNP bez weekendu", ("DEV", "SNP"))]
R = []
for nm, zs in WAR:
    mm, _ = licz3(nm, UB, maska=mw(zs), **POZ0); R.append(mm)
print(pd.DataFrame(R).drop(columns=["najg_mies"]).to_string(index=False), flush=True)
R = []
for nm, zs in WAR:
    base = mw(zs); rng = np.random.default_rng(19); L = []
    for i in range(100):
        mk = {k_: base[k_] & (rng.random(len(v_)) >= 0.30) for k_, v_ in TX.items()}
        mm, _ = licz3(nm, UB, maska=mk, wycena=(i < 20), **POZ0); L.append(mm)
    L = pd.DataFrame(L)
    R.append(dict(wariant=nm, los_p5=round(np.percentile(L.rocznie_proc, 5), 1), los_med=round(L.rocznie_proc.median(), 1),
                  spadek_med=round(L.spadek_z_otwartymi.iloc[:20].median(), 1), spadek_najg=round(L.spadek_z_otwartymi.iloc[:20].min(), 1),
                  **{f"med{y}": round(L[f"r{y}"].median(), 1) for y in LATA}))
print(pd.DataFrame(R).to_string(index=False))
