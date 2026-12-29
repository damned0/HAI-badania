#!/usr/bin/env python3
"""Krok 2 do ruch412.py: python ruch412_wynik.py KATALOG"""
import sys, warnings, numpy as np, pandas as pd, lightgbm as lgb; warnings.filterwarnings("ignore"); pd.set_option("display.width", 250); pd.set_option("display.max_columns", 40)
D = pd.read_parquet(sys.argv[1] + "/ruch412.parquet"); KO = .002; HS = (4, 8, 12)
CE = [c for c in D if c not in ("t", "m", "rok") and not (c[0] in "yrbgd" and c[1:].isdigit())]; print(len(CE), CE)
a, b = D[(D.rok < 2025) & (D.t < "2024-12-30")], D[D.rok >= 2025]; b = b.reset_index(drop=True); tyg = b.t.dt.to_period("W").astype(str); rng = np.random.default_rng(1)
def prz(x, g, n=1000):
    q = pd.DataFrame({"x": np.asarray(x), "g": np.asarray(g)}).groupby("g").x.agg(["sum", "size"]).to_numpy(); i = rng.integers(0, len(q), (n, len(q))); s = q[i].sum(1); return np.quantile(s[:, 0] / s[:, 1], [.05, .95])
P = dict(objective="binary", num_leaves=31, learning_rate=.03, min_child_samples=2000, feature_fraction=.6, bagging_fraction=.6, bagging_freq=1, lambda_l2=10, verbose=-1, num_threads=3, seed=1)
print("\n=== 1) KIERUNEK: uczone 2023-24, sprawdzone 2025-26")
for h in HS:
    y = a[f"y{h}"]; m = lgb.train(P, lgb.Dataset(a[CE], (y > 0).astype(int)), 300); p = m.predict(b[CE]); yb = b[f"y{h}"].to_numpy(); g = yb > 0; st = np.where(p > .5, 1, -1)
    print(f"{h} h: w gore {g.mean():.1%} (zawsze 'w dol' trafia {1 - g.mean():.1%}), trafnosc kierunku {((p > .5) == g).mean():.1%}")
    for f in (.2, .1, .05, .01):
        n = np.argsort(-np.abs(p - np.median(p)))[:int(len(p) * f)]; s = np.where(p[n] > np.median(p), 1, -1); w = s * yb[n] - KO; q = prz(w, tyg.to_numpy()[n]); r = pd.Series(w).groupby(b.rok.to_numpy()[n]).mean()
        o = [f"{nz} n={k.sum()} traf {(s[k] * yb[n][k] > 0).mean():.1%} sr {w[k].mean():+.2%}" for nz, k in (("long", s > 0), ("short", s < 0))]
        print(f"   najpewniejsze {f:.0%}: trafnosc {(s * yb[n] > 0).mean():.1%}, wynik po koszcie {w.mean():+.3%} (90%: {q[0]:+.2%}..{q[1]:+.2%}), lata {r.round(4).to_dict()} | {o}")
    imp = pd.Series(m.feature_importance("gain"), CE).sort_values(ascending=False); print("   najwazniejsze:", (imp / imp.sum()).head(6).round(2).to_dict())
print("\n=== 2) WIELKOSC RUCHU (najdalszy ruch w ktorakolwiek strone)")
for h in HS:
    za, zb = np.maximum(a[f"g{h}"], a[f"d{h}"]).clip(1e-4, 1), np.maximum(b[f"g{h}"], b[f"d{h}"]).clip(1e-4, 1).to_numpy(); m = lgb.train(P | {"objective": "l2"}, lgb.Dataset(a[CE], np.log(za)), 300); p = np.exp(m.predict(b[CE])); pa = np.exp(m.predict(a[CE])); pr = np.log(a.zmien168.clip(1e-4)); 
    q = pd.qcut(p, 5, labels=False); s = pd.Series(zb).groupby(q).median(); r5 = [(zb[q == i] >= .05).mean() for i in range(5)]
    print(f"{h} h: zgodnosc kolejnosci {pd.Series(p).corr(pd.Series(zb), 'spearman'):.2f} (sama zmiennosc 7 d {b.zmien168.corr(pd.Series(zb), 'spearman'):.2f}); mediana najdalszego ruchu wg piatych czesci {[f'{x:.1%}' for x in s]}; szansa ruchu >=5%: {[f'{x:.0%}' for x in r5]}")
    # widelki: mnoznik z 2023-24, zeby cena zostala w srodku 80% / 90%
    for c in (.8, .9): k = np.quantile(za / pa, c); ok = zb <= k * p; print(f"   widelki {c:.0%}: w srodku {ok.mean():.1%} (lata {pd.Series(ok).groupby(b.rok).mean().round(3).to_dict()}; najspokojniejsza/najdziksza piata czesc {ok[q == 0].mean():.1%}/{ok[q == 4].mean():.1%}); mediana szerokosci +-{np.median(k * p):.1%}; BTC {ok[(b.m == 'BTCUSDT').to_numpy()].mean():.1%} przy +-{np.median(k * p[(b.m == 'BTCUSDT').to_numpy()]):.1%}")
print("\n=== 3) BTC W PUDLE 48 h (jedna obserwacja = jedna chwila)")
T = D.drop_duplicates("t").set_index("t"); rok = T.index.year; T["str"] = np.where(T.btc_wyb_gora > 0, "6 wybicie gora", np.where(T.btc_wyb_dol > 0, "0 wybicie dol", pd.cut(T.btc_pudlo, [-1, .1, .25, .5, .75, .9, 2], labels=["1 dno 0-10%", "2 10-25%", "3 25-50%", "4 50-75%", "5a 75-90%", "5b sufit 90-100%"]).astype(str)))
for h in HS:
    print(f"--- {h} h dalej"); G = T.groupby("str"); print(pd.DataFrame({"n": G.size(), "BTC %": G[f"b{h}"].mean() * 100, "BTC w gore %": G[f"b{h}"].apply(lambda x: (x > 0).mean() * 100), "alty %": G[f"r{h}"].mean() * 100, "alty w gore %": G[f"r{h}"].apply(lambda x: (x > 0).mean() * 100)} | {f"alty {j}": G.apply(lambda x: x.loc[x.index.year == j, f"r{h}"].mean() * 100) for j in (2023, 2024, 2025, 2026)}).round(2).to_string())
print("waskie pudlo (najwezsza cwiartka) i wybicie:"); w = T[T.btc_szer < T.btc_szer[T.index.year < 2025].quantile(.25)]
for s in ("0 wybicie dol", "6 wybicie gora"):
    for h in HS: x = w[w.str == s] if False else w[w["str"] == s]; print("  ", s, h, "h n", len(x), "BTC %.2f%% alty %.2f%%" % (x[f"b{h}"].mean() * 100, x[f"r{h}"].mean() * 100), x.groupby(x.index.year)[f"r{h}"].mean().mul(100).round(2).to_dict())
print("\n=== 4) ILE RUCHU MONET TO BTC (w tej samej chwili) i czy da sie dogonic pozniej")
A = D[D.m != "BTCUSDT"]
for h in HS:
    e = A.beta * A[f"b{h}"]; y = A[f"y{h}"]; d = A[np.abs(A[f"b{h}"]) >= {4: .015, 8: .02, 12: .025}[h]]; print(f"{h} h: zgodnosc kierunku z BTC {(np.sign(y) == np.sign(A[f'b{h}'])).mean():.1%}, przy duzym ruchu BTC {(np.sign(d[f'y{h}']) == np.sign(d[f'b{h}'])).mean():.1%} (n chwil {d.t.nunique()}); wyjasnia {1 - ((y - e) ** 2).sum() / ((y - y.mean()) ** 2).sum():.0%} zmiennosci, mediana per moneta {A.assign(e=e).groupby('m').apply(lambda q: q.e.corr(q[f'y{h}']) ** 2 if len(q) > 500 else np.nan).median():.0%}")
for z in (1, 4, 24):
    q = pd.qcut(A[f"zaleglosc{z}"], 10, labels=False, duplicates="drop"); 
    for h in HS: y = A[f"y{h}"] - A.beta * A[f"b{h}"]; f = lambda k: [round(100 * A[f"y{h}"][k & (A.rok == j)].mean() - 100 * A[f"r{h}"][k & (A.rok == j)].mean(), 2) for j in (2023, 2024, 2025, 2026)]; print(f"zaleglosc {z} h wobec BTC -> {h} h: najbardziej w tyle (ponad rynek, lata) {f(q == 9)}, najbardziej z przodu {f(q == 0)}")
u = A[(np.abs(A.btc1) >= .01)]; s = np.sign(u.btc1); zl = u.zaleglosc1 * s; q = pd.qcut(zl, 3, labels=False)
print("BTC ruszyl >=1% w ostatniej godzinie, chwil", u.t.nunique()); 
for h in HS: print(f"   {h} h: gra w strone BTC przed kosztem: monety ktore zostaly w tyle {(s * u[f'y{h}'])[q == 2].mean():+.2%}, srodek {(s * u[f'y{h}'])[q == 1].mean():+.2%}, ktore juz poszly {(s * u[f'y{h}'])[q == 0].mean():+.2%}; w tyle wg lat {(s * u[f'y{h}'])[q == 2].groupby(u.rok).mean().mul(100).round(2).to_dict()}")
