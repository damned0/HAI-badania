#!/usr/bin/env python3
"""Ocena kronos31: szanse (blad kwadratowy x100, 25 = rzut moneta) i kierunek. Statystyka prosta: czestosci z PIERWSZEJ polowy chwil, ocena wszystkich na DRUGIEJ. Niepewnosc: losowanie calych chwil.  python kronos31_ocena.py KATALOG"""
import sys, glob, numpy as np, pandas as pd
d = pd.concat(map(pd.read_csv, glob.glob(sys.argv[1] + "/**/kronos31_*.csv", recursive=True))).sort_values("n"); ch = np.sort(d.i.unique()); print("prognoz", len(d), "powtorek", d.n.duplicated().sum(), "chwil", len(ch), "braki", int(d.isna().sum().sum())); rng = np.random.default_rng(1)
U, T = d[d.i < ch[len(ch) // 2]], d[d.i >= ch[len(ch) // 2]].copy()
def ci(s): v = s.groupby(level=0).mean().to_numpy(); b = v[rng.integers(0, len(v), (4000, len(v)))].mean(1); return f"{v.mean():+.3f} [{np.quantile(b, .025):+.3f}, {np.quantile(b, .975):+.3f}]"
print("== SZANSE (druga polowa)")
def kub(u, t, c, y):                                                                  # Kronos poprawiony: czestosc w kubelku jego prognozy, z pierwszej polowy
    e = np.unique(np.quantile(u[c], np.linspace(0, 1, 11))); a, b = np.digitize(u[c], e[1:-1]), np.digitize(t[c], e[1:-1]); m = u[y].groupby(a).mean(); return pd.Series(b).map(m).fillna(u[y].mean()).to_numpy()
def sciana(q): return np.minimum(q.bg, q.bd)
for y, c in (("y_long", "k_long"), ("y_short", "k_short"), ("y_pud", "k_pud")):
    B = lambda p: 100 * (p - T[y]) ** 2; k, s, p = B(T[c]), B(U[y].mean()), B(kub(U, T, c, y)); r = (p - s); r.index = T.i; print(f"{y}: zdarza sie {100 * T[y].mean():.0f}%, Kronos mowi srednio {100 * T[c].mean():.0f}% | blad: Kronos {k.mean():.1f}, stala czestosc {s.mean():.1f}, Kronos poprawiony {p.mean():.1f} (roznica od stalej {ci(r)}) | gdy Kronos >=90%: zdarza sie {100 * T[y][T[c] >= .9].mean():.0f}% (n {int((T[c] >= .9).sum())}), gdy <=10%: {100 * T[y][T[c] <= .1].mean():.0f}% (n {int((T[c] <= .1).sum())})")
print("wielkosc ruchu, korelacja rang z prawdziwym zakresem 12 h: Kronos", round(d.k_zak.corr(d.y_zak, method="spearman"), 3), "zwykla zmiennosc x", round(d.x.corr(d.y_zak, method="spearman"), 3), "| zakres mediana Kronos", round(d.k_zak.median(), 2), "prawdziwy", round(d.y_zak.median(), 2))
print("== KIERUNEK (wszystkie chwile), zwrot 12 h w %"); d["m"] = d.y - d.groupby("i").y.transform("mean"); d["kier"] = d.k_long - d.k_short; d["odw48"] = -d.r48; d["odw_zl"] = -d.zl
def poz(x, nz):
    x = x.set_index("i"); print(f"{nz}: n {len(x)}, trafiony kierunek {100 * (np.sign(x.k_med) == np.sign(x.y)).mean():.1f}%, zysk na transakcje przed kosztem {ci(np.sign(x.k_med) * x.y)}, bez ruchu rynku {ci(np.sign(x.k_med) * x.m)}")
poz(d, "zawsze za Kronosem"); poz(d[d.k_med > 0], "tylko jego LONG"); poz(d[d.k_med < 0], "tylko jego SHORT"); a = d.k_med.abs() / d.x; poz(d[a >= a.quantile(.8)], "20% najmocniejszych"); poz(d[(d.k_plus >= .95) | (d.k_plus <= .05)], "pewny >=95%")
q = d.i.rank(method="dense"); [poz(d[(q - 1) // 60 == z], f"  cwiartka czasu {z + 1}") for z in range(4)]
for c in ("k_med", "kier", "odw48", "odw_zl"):
    r = d.groupby("i").apply(lambda g: g[c].rank().corr(g.y.rank()), include_groups=False); w = d.groupby("i").apply(lambda g: g.y[g[c].rank(pct=True, method="first") > .8].mean() - g.y[g[c].rank(pct=True, method="first") <= .2].mean(), include_groups=False); print(f"kolejnosc monet wg {c}: zgodnosc {ci(r)}, najlepsze 20% minus najgorsze 20%: {ci(w)}")
print("zgodnosc Kronosa z odbiciem do sredniej: ", round(d.k_med.corr(d.odw_zl, method="spearman"), 2), " LONG w", round(100 * (d.k_med > 0).mean()), "%"); print("koszt wejscia i wyjscia: 0,10% (rynek 0,05% x 2)")
