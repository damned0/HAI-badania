# Czysty test modeli (30.11): czy z OHLCV da sie przewidziec ruch monety WZGLEDEM RYNKU (nie bezwzgledny kierunek)?
# Dane: 906 USDT perp Binance 2023-01..2026-10, z 155 zdjetymi. Decyzja co 4 h, cechy tylko z zamknietych swiec do chwili decyzji.
# Cele: wzgledny zwrot 24 h i 72 h (moneta minus srednia rynku), bezwzgledny kierunek 24 h (porownanie).
# Model: LightGBM, walk-forward miesiecznie (trening: wszystko do miesiaca M-1 minus 3 dni przerwy), ocena: IC rangowy + portfel
# "kup 5 najlepszych co 24 h" vs rynek, z kosztem 0,2% za obrot, rok po roku.
import glob, os, sys, numpy as np, pandas as pd, lightgbm as lgb
D = os.environ.get("DANE", os.path.dirname(os.path.abspath(__file__)))
KROK = 4
def cechy(f):
    d = pd.read_parquet(f).set_index("timestamp")
    if len(d) < 24 * 60: return None
    d = d[~d.index.duplicated()].asfreq("1h")
    c, h, l, v = d.close, d.high, d.low, d.volume * d.close
    lc = np.log(c); o = pd.DataFrame(index=d.index)
    for k in (1, 4, 12, 24, 72, 168, 720): o[f"r{k}"] = lc - lc.shift(k)
    ret1 = lc.diff()
    o["vol24"] = ret1.rolling(24).std(); o["vol168"] = ret1.rolling(168).std(); o["vol_ratio"] = o.vol24 / o.vol168
    o["v_24_168"] = np.log(v.rolling(24).sum() / (v.rolling(168).sum() / 7)); o["v_4_24"] = np.log(v.rolling(4).sum() / (v.rolling(24).sum() / 6))
    o["obrot_log"] = np.log1p(v.rolling(168).sum())
    o["od_max168"] = c / h.rolling(168).max() - 1; o["od_min168"] = c / l.rolling(168).min() - 1
    o["od_max720"] = c / h.rolling(720).max() - 1; o["od_min720"] = c / l.rolling(720).min() - 1
    o["knot_dol24"] = ((pd.concat([d.open, c], axis=1).min(axis=1) - l) / c).rolling(24).mean()
    o["zakres24"] = (h.rolling(24).max() - l.rolling(24).min()) / c
    o["wiek_d"] = np.arange(len(d)) / 24.0
    o["y24"] = lc.shift(-24) - lc; o["y72"] = lc.shift(-72) - lc
    o = o[o.index.hour % KROK == 0].dropna(subset=["r168", "y24"])
    o["s"] = os.path.basename(f)[:-8]
    o = o.replace([np.inf, -np.inf], np.nan)
    return o.astype({k: np.float32 for k in o.columns if k != "s"})
cz = [x for x in (cechy(f) for f in sorted(glob.glob(D + "/1h/*.parquet"))) if x is not None]
X = pd.concat(cz); X.index.name = "t"; X = X.reset_index(); del cz
print("wierszy", len(X), "monet", X.s.nunique(), flush=True)
g = X.groupby("t")
for k in ("r1","r4","r12","r24","r72","r168","r720"):
    X[f"m_{k}"] = g[k].transform("mean")                      # rynek (srednia rowna waga)
    X[f"x_{k}"] = X[k] - X[f"m_{k}"]                           # wzgledem rynku
    X[f"rk_{k}"] = g[k].rank(pct=True)                        # ranga
for k in ("vol24","v_24_168","od_max168","od_max720","obrot_log"): X[f"rk_{k}"] = g[k].rank(pct=True)
X["n_monet"] = g.s.transform("size").astype(np.float32)
X["yx24"] = X.y24 - g.y24.transform("mean"); X["yx72"] = X.y72 - g.y72.transform("mean")
CE = [c for c in X.columns if c not in ("t","s","y24","y72","yx24","yx72")]
print("cech", len(CE), flush=True)
X["mies"] = X.t.dt.to_period("M")
mies = sorted(X.mies.unique()); start = [m for m in mies if str(m) >= "2024-01"]
wyn = []
for cel in os.environ.get("CEL", "yx24,yx72,y24").split(","):
    P = []
    for m in start:
        tr = X[(X.t < m.start_time - pd.Timedelta(days=3)) & X[cel].notna()]
        te = X[X.mies == m]
        if len(te) == 0: continue
        tr = tr.sample(min(len(tr), 1_500_000), random_state=0)
        y = tr[cel].clip(tr[cel].quantile(.01), tr[cel].quantile(.99))
        mdl = lgb.LGBMRegressor(n_estimators=300, learning_rate=0.03, num_leaves=31, min_child_samples=500, subsample=0.7, subsample_freq=1,
                                colsample_bytree=0.7, verbose=-1, n_jobs=4).fit(tr[CE], y)
        te = te[["t","s","y24","yx24","y72","yx72","rk_obrot_log"]].assign(p=mdl.predict(te[CE]))
        P.append(te)
        print(f"  {cel} {m}: trening {len(tr)}, test {len(te)}, IC miesiaca {te.p.corr(te[cel], method='spearman'):+.4f}", flush=True)
        if cel == "yx24" and m == start[-1]:
            imp = pd.Series(mdl.feature_importances_, CE).sort_values(ascending=False); print("najwazniejsze cechy:", imp.head(12).to_dict(), flush=True)
    P = pd.concat(P); P["rok"] = P.t.dt.year
    ic = P.groupby("t").apply(lambda q: q.p.corr(q[cel], method="spearman")).rename("ic").to_frame(); ic["rok"] = ic.index.year
    # portfel: co 24 h (godzina 0) kup 5 najwyzej ocenionych, trzymaj 24 h; wynik bezwzgledny i wzgledem rynku
    Q = P[P.t.dt.hour == 0]
    top = Q.sort_values("p", ascending=False).groupby("t").head(5).groupby("t").agg(r=("y24", "mean"), rx=("yx24", "mean"))
    rynek = Q.groupby("t").y24.mean()
    top["netto"] = np.exp(top.r) - 1 - 0.002; top["rynek"] = np.exp(rynek.reindex(top.index)) - 1; top["rok"] = top.index.year
    print(f"\n=== CEL {cel}: IC rangowy sredni {ic.ic.mean():+.4f} (dodatnich okien {100*(ic.ic>0).mean():.0f}%)")
    for y, gq in ic.groupby("rok"): print(f"   {y}: IC {gq.ic.mean():+.4f}")
    for y, gq in top.groupby("rok"):
        print(f"   portfel top5/24h {y}: {len(gq)} dni, srednio dziennie {100*gq.netto.mean():+.3f}% netto (rynek {100*gq.rynek.mean():+.3f}%), "
              f"wzgl. rynku brutto {100*(np.exp(gq.rx)-1).mean():+.3f}%, dni na plus {100*(gq.netto>0).mean():.0f}%, skumulowane {100*(np.prod(1+gq.netto)-1):+.0f}%")
    # trafnosc kierunku dla celu bezwzglednego: najwyzszy decyl
    P["dec"] = P.groupby("t").p.rank(pct=True)
    gora = P[P.dec >= 0.9]
    print(f"   najwyzszy decyl prognozy: trafnosc 'wzrost w 24 h' {100*(gora.y24>0).mean():.1f}% vs wszystkie {100*(P.y24>0).mean():.1f}%; "
          f"'lepiej niz rynek' {100*(gora.yx24>0).mean():.1f}% vs {100*(P.yx24>0).mean():.1f}%", flush=True)
    dec = pd.qcut(P.dec, 10, labels=False)
    print("   decyle prognozy (0 = najgorsza): sr. zwrot 24 h % | wzgl. rynku 24 h % | wzrost % | ile")
    for k, gq in P.groupby(dec):
        print(f"     {k}: {100*(np.exp(gq.y24)-1).mean():+.3f} | {100*(np.exp(gq.yx24)-1).mean():+.3f} | {100*(gq.y24>0).mean():.1f} | {len(gq)}")
    pl = Q[Q.rk_obrot_log >= 0.8]
    for nm, msk in (("plynne top5", None), ("plynne bez dolnych 20% prognozy", 1)):
        if msk is None:
            tp = pl.sort_values("p", ascending=False).groupby("t").head(5).groupby("t").y24.mean()
        else:
            pl2 = pl.assign(rr=pl.groupby("t").p.rank(pct=True)); tp = pl2[pl2.rr > 0.2].groupby("t").y24.mean()
        rk = pl.groupby("t").y24.mean().reindex(tp.index)
        z = pd.DataFrame({"n": np.exp(tp) - 1 - (0.002 if msk is None else 0), "r": np.exp(rk) - 1}); z["rok"] = z.index.year
        for y, gq in z.groupby("rok"):
            print(f"   {nm} {y}: srednio dziennie {100*gq.n.mean():+.3f}% (cale plynne {100*gq.r.mean():+.3f}%)")
    P.to_parquet(f"prognozy_{cel}.parquet")
