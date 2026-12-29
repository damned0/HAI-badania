#!/usr/bin/env python3
"""WZORCE (29.12): co sie dzialo z moneta wczesniej -> co dalej za 4 / 12 / 24 h. Zbior z ruch412.py (100 najwiekszych krypto, co 4 h).
A) wszystkie pary stanow (19 cech x 5 poziomow, ~4 tys. wzorcow): wybor na 2023-24, sprawdzian na 2025-26, porownanie z LOSOWYM (wyniki przesuniete w czasie o cale tygodnie).
B) podobne wykresy: ksztalt ostatnich 24 h i 72 h, 200 najblizszych z innych tygodni 2023-24 -> prognoza dla 2025-26.   python wzorce29.py KATALOG"""
import sys, itertools, warnings, numpy as np, pandas as pd; warnings.filterwarnings("ignore"); K = sys.argv[1]; KO = .002; rng = np.random.default_rng(5)
D = pd.read_parquet(K + "/ruch412.parquet"); D["tyg"] = (D.t - pd.Timestamp("2023-01-02")).dt.days // 7
D["zm24z"] = D.zm24 / (D.zmien168 * 24 ** .5); D["zm4z"] = D.zm4 / (D.zmien168 * 2); D["zm168z"] = D.zm168 / (D.zmien168 * 168 ** .5); D["zmZ"] = D.zmien24 / D.zmien168
CE = ["zm1", "zm4z", "zm24z", "zm72", "zm168z", "w_pudle", "pudlo_szer", "od_szczytu7", "od_dolka7", "zmZ", "zmien168", "obrot4", "obrot24", "zaleglosc4", "zaleglosc24", "funding", "btc_pudlo", "btc24", "rynek24", "btc_szer", "rynek168"]
a, b = (D.rok < 2025).to_numpy(), (D.rok >= 2025).to_numpy(); S = {}
for c in CE: S[c] = np.where(D[c].notna(), np.searchsorted(np.nanquantile(D.loc[a, c], [.05, .25, .75, .95]), D[c].fillna(0)), 9)          # 5 poziomow, skrajne = 5%
tyg = D.tyg.to_numpy(); nt = tyg.max() + 1
def szukaj(y, opis, pisz=True):
    """srednia tygodniowa roznica od rynku calosci; t liczone po tygodniach (monety w tym samym tygodniu nie sa niezalezne)"""
    R = []
    for c1, c2 in itertools.combinations(CE, 2):
        k = S[c1] * 5 + S[c2]; ok = (S[c1] < 9) & (S[c2] < 9) & np.isfinite(y)
        for nm, w in (("a", ok & a), ("b", ok & b)):
            su = np.bincount(k[w] * nt + tyg[w], y[w], 25 * nt).reshape(25, nt); li = np.bincount(k[w] * nt + tyg[w], minlength=25 * nt).reshape(25, nt); n = li.sum(1); m = su.sum(1) / np.maximum(n, 1); e = su - m[:, None] * li; se = np.sqrt((e ** 2).sum(1)) / np.maximum(n, 1)
            if nm == "a": A = (m, se, n, (li > 0).sum(1))
            else: R += [(c1, i // 5, c2, i % 5, A[0][i], A[0][i] / A[1][i] if A[1][i] else 0, A[2][i], A[3][i], m[i], m[i] / se[i] if se[i] else 0, n[i], (li[i] > 0).sum()) for i in range(25)]
    R = pd.DataFrame(R, columns="c1 p1 c2 p2 sr_a t_a n_a tyg_a sr_b t_b n_b tyg_b".split()); R = R[(R.n_a >= 500) & (R.tyg_a >= 40)]; s = np.sign(R.sr_a); R["zysk_a"], R["zysk_b"] = s * R.sr_a - KO, s * R.sr_b - KO
    W = R[(R.t_a.abs() >= 2.5) & (R.zysk_a > 0) & (R.n_b >= 200)]; top = W.reindex(W.t_a.abs().sort_values(ascending=False).index)
    if pisz: print(f"\n{opis}: wzorcow {len(R)}, przeszlo 2023-24: {len(W)}; z nich na plusie po koszcie 2025-26: {(W.zysk_b > 0).sum()} ({(W.zysk_b > 0).mean():.0%}), sredni wynik po koszcie {W.zysk_b.mean():+.2%}; pewne takze w 2025-26 (t>=2 ta sama strona): {((W.t_b * np.sign(W.sr_a)) >= 2).sum()}")
    return len(W), ((W.t_b * np.sign(W.sr_a) >= 2) & (W.zysk_b > 0)).sum(), W.zysk_b.mean(), W, top
D = D.sort_index(); Y = {4: D.y4.to_numpy(float), 12: D.y12.to_numpy(float)}
for h, y0 in Y.items():
    for nm, y in ((f"RUCH {h} h", y0), (f"RUCH {h} h PONAD RYNEK", y0 - D[f"r{h}"].to_numpy(float))):
        n, d, z, W, top = szukaj(y, nm); G = W[(W.t_b * np.sign(W.sr_a) >= 2) & (W.zysk_b > 0)].sort_values("zysk_b", ascending=False)
        L = []
        for _ in range(8):                                                             # losowe: przesuwamy przyszlosc o losowa liczbe tygodni w ramach tej samej polowy
            q = pd.DataFrame({"m": D.m, "t": D.t}); ty = pd.Series(y, index=pd.MultiIndex.from_arrays([D.m, D.t])); p = int(rng.integers(5, 95)); od = np.where(a, pd.Timestamp("2023-01-01").value, pd.Timestamp("2025-01-01").value); dl = 104 * 7 * 86400 * 10 ** 9 * np.ones(len(D)); tt = od + (D.t.astype("datetime64[ns]").astype("int64").to_numpy() - od + p * 7 * 86400 * 10 ** 9) % dl.astype("int64")
            u = pd.Series(y).groupby(D.t.to_numpy()).mean(); ys = ty[~ty.index.duplicated()].reindex(pd.MultiIndex.from_arrays([D.m, pd.to_datetime(tt)])).to_numpy(); L.append(szukaj(ys, "", False)[:3])
        L = np.array(L, float); print(f"   dla porownania na przemieszanych danych: przeszlo {L[:, 0].mean():.0f} (do {L[:, 0].max():.0f}), potwierdzone {L[:, 1].mean():.1f} (do {L[:, 1].max():.0f}), sredni wynik {np.nanmean(L[:, 2]):+.2%}")
        print("   potwierdzone:", len(G)); PO = ["skrajnie nisko", "nisko", "srednio", "wysoko", "skrajnie wysoko"]
        for r in G.head(14).itertuples(): w = (S[r.c1] == r.p1) & (S[r.c2] == r.p2); lat = pd.Series(np.sign(r.sr_a) * y[w] - KO).groupby(D.rok.to_numpy()[w]).mean().mul(100).round(2).to_dict(); print(f"     {'KUP ' if r.sr_a > 0 else 'SPRZEDAJ'} {r.c1} {PO[r.p1]} + {r.c2} {PO[r.p2]}: 23-24 {r.zysk_a:+.2%} (n {r.n_a}, tyg {r.tyg_a}), 25-26 {r.zysk_b:+.2%} (n {r.n_b}, tyg {r.tyg_b}, t {abs(r.t_b):.1f}) lata {lat}")
print("\n=== B) PODOBNE WYKRESY")
from sklearn.neighbors import NearestNeighbors
C = {}
for m in D.m.unique(): x = pd.read_parquet(f"{K}/1h/{m}.parquet", columns=["timestamp", "close"]); x["timestamp"] = pd.to_datetime(x.timestamp).astype("datetime64[ns]"); C[m] = x.drop_duplicates("timestamp").set_index("timestamp").close
for dl, kr in ((24, 1), (72, 3)):
    X = np.full((len(D), dl // kr + 1), np.nan, "float32")
    for m, w in D.groupby("m").indices.items():
        s = C[m]; i = s.index.get_indexer(D.t.to_numpy()[w]); v = np.log(s.to_numpy(float)); j = i[:, None] - np.arange(dl, -1, -kr)[None]; ok = (i >= dl); X[w[ok]] = v[j[ok]]
    X = X - X[:, :1]; sd = np.nanstd(X, axis=1, keepdims=True); X = X / np.maximum(sd, 1e-6); ok = np.isfinite(X).all(1); ia = np.flatnonzero(a & ok); ib = np.flatnonzero(b & ok); ib = ib[rng.permutation(len(ib))[:40000]]; nn = NearestNeighbors(n_neighbors=200, algorithm="brute", n_jobs=3).fit(X[ia]); P = {4: [], 12: []}
    for q in np.array_split(ib, 40):
        I = nn.kneighbors(X[q], return_distance=False)
        for h in P: P[h].append((Y[h][ia[I]] > 0).mean(1))
    for h in P:
        p = np.concatenate(P[h]); p0 = np.median(p); y = Y[h][ib]; s = np.where(p > p0, 1, -1); o = np.argsort(-np.abs(p - p0)); print(f"ksztalt {dl} h -> {h} h: trafnosc {((s * y) > 0).mean():.1%}; 10% najwyrazniejszych {((s * y) > 0)[o[:4000]].mean():.1%}, wynik po koszcie {(s * y - KO)[o[:4000]].mean():+.2%}; 2% {((s * y) > 0)[o[:800]].mean():.1%}, {(s * y - KO)[o[:800]].mean():+.2%}", flush=True)
