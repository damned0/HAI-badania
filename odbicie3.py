#!/usr/bin/env python3
"""FILTR WEJSC STANEM RYNKU (2026-12-17): nie otwieraj shorta, gdy alty juz odbijaja od dolka (indeks altow +X% od min 24/72 h),
gdy BTC odbija od dolka 72 h, lub gdy indeks altow wzrosl w 24 h. Osobno i razem z wyjsciem przy odbiciu altow +12%."""
import os, numpy as np, pandas as pd
exec(open("odbicie2.py").read().split("pd.set_option")[0])
pd.set_option("display.width", 250)
I_ = pd.Series(ind)
od24 = (ind / I_.rolling(24).min().to_numpy() - 1) * 100
od72 = (ind / I_.rolling(72).min().to_numpy() - 1) * 100
B_ = pd.Series(c[:, jb].astype(np.float64)); bod72 = (B_ / B_.rolling(72).min() - 1).to_numpy() * 100
P["od24"], P["od72"], P["bod72"] = od24[P.t], od72[P.t], bod72[P.t]
print("\nrozklad przy wejsciu (mediana / 3/4 / 9/10): alty od dolka 24h", P.od24.quantile([.5,.75,.9]).round(1).tolist(),
      " 72h", P.od72.quantile([.5,.75,.9]).round(1).tolist(), " BTC od dolka 72h", P.bod72.quantile([.5,.75,.9]).round(1).tolist())
E12 = wyjscie(P, 12)
def pokaz(nm, M):
    for war, Q in (("", P), (" + wyjscie +12%", E12)):
        mm, _ = miary(Q[M]); print(f"{nm+war:52} tx {mm['tx']:5} WR {mm['WR']:5.1f} PF {mm['PF']:4.2f} rocznie {mm['rocznie']:+6.1f}% spadek {mm['spadek']:6.1f}% lata " +
              " ".join(f"{y}:{mm[f'p{y}']:+.0f}%" for y in (2023, 2024, 2025, 2026)), flush=True)
pokaz("WDROZONY", np.ones(len(P), bool))
for k, opis, progi in (("od24", "alty od dolka 24h", (2, 3, 4, 6)), ("od72", "alty od dolka 72h", (3, 5, 8, 10)), ("bod72", "BTC od dolka 72h", (3, 5, 8))):
    for p in progi: pokaz(f"nie gdy {opis} >= +{p}%", (P[k] < p).to_numpy())
for X in (3, 5):
    pokaz(f"nie gdy alty od dolka 72h >= +{X}% i BTC >= +{X}%", ~((P.od72 >= X) & (P.bod72 >= X)).to_numpy())
print("\nWR i srednia wg piatek 'alty od dolka 72h':")
q = pd.qcut(P.od72.rank(method="first"), 5, labels=False)
print(P.groupby(q).agg(od=("od72", "min"), do=("od72", "max"), n=("r", "size"), WR=("r", lambda s: 100*(s>0).mean()), sr=("r", "mean"), zle=("r", lambda s: 100*(s<-10).mean())).round(1).to_string())
