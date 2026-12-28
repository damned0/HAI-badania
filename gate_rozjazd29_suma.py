import glob, numpy as np, pandas as pd
D = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob("zd/**/zd_*.parquet", recursive=True))], ignore_index=True); D["m"] = pd.to_datetime(D.t, unit="s").dt.strftime("%Y-%m"); D["rok"] = D.m.str[:4]; D["d"] = D.t // 86400; H = ["r1", "r5", "r15", "r60", "r240", "rz"]; pd.set_option("display.width", 250); K = .2
D[H] -= K; print("zdarzen", len(D), "monet", D.coin.nunique(), f"| wyniki PO KOSZCIE {K}%"); rng = np.random.default_rng(0)
def ci(g):
    q = g.groupby("d").rz.agg(["sum", "size"]).to_numpy(); w = [(lambda z: z[:, 0].sum() / z[:, 1].sum())(q[rng.integers(0, len(q), len(q))]) for _ in range(400)]; return f"[{np.percentile(w, 5):+.2f};{np.percentile(w, 95):+.2f}]"
def tb(X, k):
    G = X.groupby(k, observed=True); a = G[H].mean().round(2); a["med_rz"] = G.rz.median().round(2); a["WR_rz"] = G.rz.apply(lambda v: (v > 0).mean()).round(2); a["p1"] = G.rz.quantile(.01).round(1); a["min_z"] = G.min_z.median(); a["bin_po"] = G.bin_po.mean().round(2); a["n"] = G.size(); a["dni"] = G.d.nunique(); a["90%"] = G.apply(ci); a["mies+"] = G.apply(lambda g: f"{(g.groupby('m').rz.mean() > 0).sum()}/{g.m.nunique()}"); print(a.to_string())
for op in (0, 1):
    for st in (1, -1): X = D[(D.op == op) & (D.st == st)]; print(f"\n===== {'LONG' if st == 1 else 'SHORT'}, opoznienie {op} min ====="); tb(X, ["x", "rok"])
for st in (1, -1):
    X = D[(D.op == 0) & (D.st == st) & D.x.isin([.01, .02, .03])]; print(f"\n--- {'LONG' if st == 1 else 'SHORT'} wg obrotu"); tb(X.assign(ob=pd.cut(X.obrot / 1e6, [-1, 10, 50, 200, 1e9], labels=["<10 mln", "10-50", "50-200", ">200"])), ["x", "ob"])
    print("--- wg ruchu Binance w 15 min przed"); tb(X.assign(b=pd.cut(X.bin15, [-999, -5, -1, 1, 5, 999])), ["x", "b"])
    Y = X[X.x == .02]; g = Y.groupby("coin").rz.agg(["sum", "size"]).sort_values("sum"); print("monety: najlepsze", g.tail(8).round(1).T.to_dict("list"), "| suma bez 5 najlepszych", round(g["sum"][:-5].sum(), 1), "z", round(g["sum"].sum(), 1)); dd = Y.groupby("d").rz.sum().sort_values(); print("suma bez 5 najlepszych dni", round(dd[:-5].sum(), 1))
