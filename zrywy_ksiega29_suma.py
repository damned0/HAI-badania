import glob, numpy as np, pandas as pd
from sklearn.linear_model import LogisticRegression
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 40)
D = pd.concat([pd.read_parquet(f) for f in glob.glob("z/**/zr_*.parquet", recursive=True)], ignore_index=True); D["rok"] = pd.to_datetime(D.t, unit="ms").dt.year; print("zdarzen", len(D), "monet", D.m.nunique(), "z ksiega", int(D.imb3.notna().sum()))
NZ = {-1: "ZJAZD", 1: "ZRYW W GORE"}
print("\n=== 1) ILE TRWA (minuty od poczatku do skrajnego punktu) i jak daleko zajdzie")
for (X, k), g in D.groupby(["X", "kier"]): q = g.trwa.quantile([.25, .5, .75, .9]).astype(int).tolist(); print(f"{NZ[k]} {X:.0%}: n={len(g)} | do progu mediana {g.min_do.median():.0f} min | caly ruch 25/50/75/90%: {q} min | po zauwazeniu jeszcze med {g.po.median():.0f} min | caly rozmiar med {g.caly.median():.1%}, 90% {g.caly.quantile(.9):.1%} | juz przeszlo {(g.ruch / g.caly).median():.0%} ruchu")
print("\n=== 2) CO PIERWSZE: jeszcze k% dalej czy k% z powrotem (24 h)")
def wyn(g, k): d, w = g[f"d{k}"], g[f"w{k}"]; return (w < d).mean(), (d < w).mean(), (d == w).mean(), np.minimum(d, w)[np.minimum(d, w) < 9e4].median()
for (X, kk), g in D.groupby(["X", "kier"]):
    for k in (2, 3, 4):
        z, d, o, mn = wyn(g, k); ev = lambda p, r: (p * k - (1 - p) * k) - .2
        print(f"{NZ[kk]} {X:.0%}, {k}%: odbije {z:.1%}, pojdzie dalej {d:.1%}, naraz/nic {o:.1%}, mediana {mn:.0f} min | wynik gry na odbicie {(z - d) * k - .2 - 0:+.2f}%, na kontynuacje {(d - z) * k - .2:+.2f}% | odbicie wg lat {g.groupby('rok').apply(lambda q: round(wyn(q, k)[0], 3), include_groups=False).to_dict()}")
C = ["imb1", "imb3", "imb5", "pod1", "pod3", "pod5", "nad1", "nad3", "nad5", "sciana_dol", "sciana_gora", "usd3", "dimb3", "kup5", "kup15", "obrot", "zm24", "zm5", "min_do"]; KS = C[:13]
print("\n=== 3) KSIEGA: odsetek odbic 3% przed dalszymi 3% wg piatych czesci cechy (od najmniejszej), progi z 2023-24")
for (X, kk), g in D.groupby(["X", "kier"]):
    if X == .05 and len(g) < 500: continue
    g = g.assign(y=(g.w3 < g.d3).astype(int)); print(f"\n{NZ[kk]} {X:.0%}, baza 23-24 {g[g.rok < 2025].y.mean():.1%}, 25-26 {g[g.rok >= 2025].y.mean():.1%}")
    for c in C:
        u = g[g[c].notna()]; a, b = u[u.rok < 2025], u[u.rok >= 2025]
        if len(a) < 200 or len(b) < 200: continue
        e = np.unique(a[c].quantile([.2, .4, .6, .8])); f = lambda q: [round(100 * x, 1) for x in q.y.groupby(np.searchsorted(e, q[c])).mean().reindex(range(len(e) + 1))]; fa, fb = f(a), f(b); print(f"  {c:12} {fa} | {fb} | skrajne {fa[-1] - fa[0]:+.1f} / {fb[-1] - fb[0]:+.1f}")
print("\n=== 4) WSZYSTKO RAZEM: uczone na 2023-24, sprawdzone na 2025-26; najpewniejsze 10% i 5%")
for (X, kk), g in D.groupby(["X", "kier"]):
    for nm, cc in (("sama ksiega", KS), ("ksiega + reszta", C)):
        u = g.dropna(subset=cc); a, b = u[u.rok < 2025], u[u.rok >= 2025]
        if len(a) < 400 or len(b) < 300: continue
        lo, hi = a[cc].quantile(.01), a[cc].quantile(.99); Z = lambda q: (q[cc].clip(lo, hi, axis=1) - a[cc].mean()) / a[cc].std()
        for k in (3, 4):
            y = lambda q: (q[f"w{k}"] < q[f"d{k}"]).astype(int); m = LogisticRegression(C=.05, max_iter=2000).fit(Z(a), y(a)); p = m.predict_proba(Z(b))[:, 1]; yb = y(b).to_numpy(); yd = (b[f"d{k}"] < b[f"w{k}"]).to_numpy(); o = np.argsort(p)
            r = [f"{int(f*100)}%: odbicie {yb[o[-max(1, int(len(o)*f)):]].mean():.1%} / dalej {yd[o[:max(1, int(len(o)*f))]].mean():.1%}" for f in (.2, .1, .05)]; auc = (pd.Series(p).rank()[yb == 1].sum() - yb.sum() * (yb.sum() + 1) / 2) / (yb.sum() * (1 - yb).sum())
            print(f"{NZ[kk]} {X:.0%}, {k}%, {nm}: n {len(a)}/{len(b)}, trafnosc rankingu {auc:.3f} (0,5 = rzut moneta), baza odbicie {yb.mean():.1%} dalej {yd.mean():.1%} | najpewniejsze {' | '.join(r)}")
print("\n=== 5) ILE TRZEBA PRZECIERPIEC przed odbiciem o k% (gra na odbicie od progu)")
for (X, kk), g in D.groupby(["X", "kier"]):
    for k in (3, 4):
        b = g[f"bol{k}"]; print(f"{NZ[kk]} {X:.0%}, odbicie {k}% w 24 h: {b.notna().mean():.1%} zdarzen; po drodze przeciwko: mediana {b.median():.1%}, 75% {b.quantile(.75):.1%}, 90% {b.quantile(.9):.1%} | najpierw odbicie {k}%, a dopiero potem ruch o: " + ", ".join(f"{int(round(x*1000))/10}%: {(b < x).sum() / len(g):.0%}" for x in (.045, .0185, .0095)) + f" | w 24 h poszlo przeciwko o >= 4,5%: {(g.maxbol >= .045).mean():.0%}, >= 9,5%: {(g.maxbol >= .095).mean():.0%}")
