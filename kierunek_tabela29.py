#!/usr/bin/env python3
"""Tabela 'szansa wzrostu' z backtestu dla panelu (29.12): python kierunek_tabela29.py KATALOG WYJSCIE. Trafnosc = tabela z 2023-24 sprawdzona na 2025-26; tabela koncowa z 2023-26."""
import sys, json, numpy as np, pandas as pd
D = pd.read_parquet(sys.argv[1] + "/ruch412.parquet"); D["a"] = np.where(D.btc_wyb_gora > 0, 5, np.where(D.btc_wyb_dol > 0, 0, 1 + np.digitize(D.btc_pudlo, [.25, .5, .75]))); D["b"] = np.digitize(D.zm24 / (D.zmien168 * 24 ** .5), [-1.5, -.5, .5, 1.5]); D["c"] = np.digitize(D.w_pudle, [.25, .5, .75]); K = ["a", "b", "c"]; O = {"test": {}}
def tab(d, h): g = (d[f"y{h}"] > 0).groupby([d[k] for k in K]).agg(["mean", "size"]); s = (d[f"y{h}"] > 0).mean(); return ((g["mean"] * g["size"] + s * 3000) / (g["size"] + 3000)).rename("p")
Z = {4: .798, 8: .798, 12: .798}
for h in (4, 8, 12):
    b = D[D.rok >= 2025].merge(tab(D[D.rok < 2025], h).reset_index(), on=K); m = (b.p - .5).abs() >= .03; O["test"][str(h)] = dict(zakres=Z[h], kier=round(float(((b[f"y{h}"] > 0) == (b.p > .5))[m].mean()), 4), kn=int(m.sum())); O[str(h)] = {"|".join(map(str, k)): round(float(v), 4) for k, v in tab(D, h).items()}
json.dump(O, open(sys.argv[2], "w")); print(O["test"], {h: (min(O[h].values()), max(O[h].values()), len(O[h])) for h in ("4", "8", "12")})
