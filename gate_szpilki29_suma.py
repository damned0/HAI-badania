import glob, numpy as np, pandas as pd
D = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob("zd/**/zd_*.parquet", recursive=True))], ignore_index=True); D["m"] = pd.to_datetime(D.t, unit="s").dt.strftime("%Y-%m"); D["rok"] = D.m.str[:4]; D["d"] = D.t // 86400; H = ["r0", "r1", "r5", "r15", "r60"]; pd.set_option("display.width", 250)
print("zdarzen", len(D), "miesiecy", D.m.nunique(), "monet", D.coin.nunique(), "| wyniki BRUTTO w %, koszt w obie strony to 0,1-0,2%")
D["typ"] = np.where(D.bin_ruch < D.x * 100 * .5, "tylko Gate", "obie gieldy")
for op in (0, 1):
    for st in (1, -1):
        X = D[(D.op == op) & (D.st == st)]; print(f"\n===== {'LONG' if st == 1 else 'SHORT'}, opoznienie {op} min =====")
        a = X.groupby(["x", "rok"])[H].mean().round(2); a["med5"] = X.groupby(["x", "rok"]).r5.median().round(2); a["med60"] = X.groupby(["x", "rok"]).r60.median().round(2); a["WR5"] = X.groupby(["x", "rok"]).r5.apply(lambda v: (v > .2).mean()).round(2); a["p1_r5"] = X.groupby(["x", "rok"]).r5.quantile(.01).round(1); a["n"] = X.groupby(["x", "rok"]).size(); a["dni"] = X.groupby(["x", "rok"]).d.nunique()
        a["sr_dnia_r5"] = X.groupby(["x", "rok", "d"]).r5.mean().groupby(["x", "rok"]).mean().round(2); a["mies_plus_r5"] = X.groupby(["x", "rok", "m"]).r5.mean().groupby(["x", "rok"]).apply(lambda v: f"{(v > .2).sum()}/{len(v)}"); print(a.to_string())
        b = X.groupby(["x", "typ", "rok"])[H].mean().round(2); b["n"] = X.groupby(["x", "typ", "rok"]).size(); print("\nwg tego, czy Binance tez sie ruszyl (>= polowa x)"); print(b.to_string())
        X = X.assign(ob=pd.cut(X.obrot / 1e6, [-1, 10, 50, 200, 1e9], labels=["<10 mln", "10-50", "50-200", ">200"])); b = X[X.x.isin([.02, .03, .05])].groupby(["x", "ob"], observed=True)[H].mean().round(2); b["n"] = X.groupby(["x", "ob"], observed=True).size(); print("\nwg obrotu dziennego na Binance"); print(b.to_string())
X = D[(D.op == 0) & (D.st == 1) & (D.x == .03)]; print("\nLONG 3%: udzial 10 dni z najwieksza liczba wejsc", round(X.groupby("d").size().nlargest(10).sum() / len(X), 2)); print(X.groupby("coin").size().nlargest(15).to_dict())
