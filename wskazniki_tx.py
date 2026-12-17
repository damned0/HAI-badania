#!/usr/bin/env python3
"""LISTY TRANSAKCJI do pomiaru wskaznikow rynku (2026-12-17): SNP, DEV (jak w macd.py, bez filtrow) i SHORT (jak w ZBR).
Plus stan rynku z pelnych danych: indeks altow, sredni funding rynku 24 h, odsetek monet pod dolkiem 7 d."""
import numpy as np, pandas as pd
src = open("macd.py").read()
A_ = src.split('print("\\n=== 1) LONG z filtrem ===", flush=True)')[0]
B_ = src.split("# ---------------- 2) SHORT")[1].split('print("\\n=== 2) SHORT z filtrem')[0]
exec(A_); exec("# " + B_)
T = []
for s in ("SNP", "DEV"):
    P = long_sys(s); P = P if isinstance(P, pd.DataFrame) else pd.DataFrame(P)
    P["sys"] = s; T.append(P); print(s, len(P), flush=True)
SIG = (c < lo7) & U2 & BR["ind<sr168&720"][:, None]
S = short_sim(SIG); S = S if isinstance(S, pd.DataFrame) else pd.DataFrame(S); S["sys"] = "SHORT"; T.append(S); print("SHORT", len(S), flush=True)
T = pd.concat(T, ignore_index=True)
T["czas"] = idx[T.f.to_numpy().astype(int)]; T["coin"] = [kol[int(j)] for j in T.j]
T.to_csv("wsk_tx.csv", index=False)
with np.errstate(invalid="ignore"):
    fr24 = np.vstack([np.full((24, m), np.nan, np.float32), FRc[25:n + 1] - FRc[1:n - 23]]); fr24[~U2] = np.nan
    podd = np.where(U2, c < lo7, np.nan)
pd.DataFrame({"czas": idx, "ind": ind, "btc": c[:, jb], "fund_rynek24": np.nanmean(fr24, axis=1) * 100,
              "pod_dolkiem7d": np.nanmean(podd, axis=1) * 100}).to_csv("wsk_rynek.csv", index=False)
print(T.groupby("sys").r.describe())
