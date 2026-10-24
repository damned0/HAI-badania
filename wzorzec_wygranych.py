#!/usr/bin/env python3
"""WZORZEC W ZWYCIESKICH POZYCJACH ZBR (2026-10-24, "czy nie ma wzorca w zwycieskich pozycjach?"; na bazie lokalna_panika.py).
 Nogi 1 DEV/SNP/FNL/ONE. Cechy PRZED wypelnieniem (ostatnia zamknieta swieca 1h) i SCIEZKA po wypelnieniu (zamkniecia +1/+3/+6/+12 h).
 1) roznica srednich (w odch. standardowych) wygrane vs przegrane, per zrodlo, per rok (zgodnosc znaku w 4 latach)
 2) sciezka: jak wynik koncowy zalezy od stanu po 1/3/6 h (kubelki)
 3) drzewo glebokosc 3 na cechach PRZED (uczone 2023-24, test 2025-26): lisc najlepszy/najgorszy vs baza; kontrola: etykiety przetasowane w (zrodlo, miesiac)
 4) cechy WZGLEDNE: ile innych nog ZBR wypelnilo sie w tej samej godzinie / 6 h (klaster) i ranga glebokosci zjazdu wsrod nich
"""


import os, sys, time
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import swiat_u100 as U
m5, z = U.m5, U.z
SYS4 = U.SYS4; KOSZT, HMS, B = z.KOSZT, z.HMS, m5.B
EK = dict(ekstra=dict(E=40, m=0.25, usd=0.0))


def main():
    Wd = U.zbuduj(); P, S, idx, n, fund, od, kol = Wd["P"], Wd["S"], Wd["idx"], Wd["n"], Wd["fund"], Wd["od"], Wd["kol"]
    c, h, l = S["c"], S["h"], S["l"]; J = c.shape[1]; kr = Wd["krach"]; rr = np.random.default_rng(23)
    t0 = idx[0].value // 10 ** 6; g5 = lambda x: int((x * HMS + t0) // B)
    # dokladka FNL 18% jak na zywo (zbr_pelny)
    Q = []
    for e in P:
        if e["sys"] == "FNL" and os.path.exists(f"{m5.SP}/m5/{kol[e['j']]}.parquet"):
            r = m5.wczytaj(kol[e["j"]])
            if r is not None:
                b0, lo, cl = r; a = g5(e["t1"]) - b0; b = g5(e["wyj"]) - b0 - 1
                if 0 <= a <= b < len(lo):
                    wy = e["ce1"] * (1 + (e["r1"] + fund(e["j"], e["t1"], e["wyj"]) + KOSZT) / 100)
                    lim2 = e["ce1"] / 0.90 * 0.82; ok = lo[a:b + 1] <= lim2 * (1 - 0.0075)
                    if ok.any():
                        k = int(np.argmax(ok)); t2 = min(((b0 + a + k + 1) * B - t0) / HMS, e["wyj"] - 1e-6)
                        e = dict(e, t2=t2, r2=(wy / lim2 - 1) * 100 - KOSZT - fund(e["j"], t2, e["wyj"]), w2=100.0, ce2=lim2, m2=e["m1"])
        Q.append(e)
    P = [dict(e, i=i) for i, e in enumerate(Q)]
    mies = {e["i"]: (e["sys"], idx[min(int(e["t1"]), n - 1)].strftime("%Y-%m")) for e in P}
    def losowo(zb):
        """ten sam odsetek w kazdym (zrodlo, miesiac)"""
        grp = {}
        for i, g in mies.items(): grp.setdefault(g, []).append(i)
        out = set()
        for g, ii in grp.items():
            k = sum(1 for i in ii if i in zb)
            if k: out |= set(rr.choice(ii, size=k, replace=False).tolist())
        return out

    v = S.get("v", S.get("vol")); print("  wolumen w danych:", v is not None, flush=True)
    C = pd.DataFrame(c); r1 = np.log(C).diff().to_numpy()
    jb, je = list(kol).index("BTC"), list(kol).index("ETH")
    rb, re_ = r1[:, jb], r1[:, je]
    # bety kroczace 30 d (720 h) z dwiema zmiennymi: przez momenty
    W_ = 720
    def roll(x): return pd.DataFrame(x).rolling(W_, min_periods=500).mean().to_numpy()
    Rb = np.repeat(rb[:, None], J, 1); Re = np.repeat(re_[:, None], J, 1)
    mbb, mee, mbe = roll(rb * rb)[:, 0] - roll(rb)[:, 0] ** 2, roll(re_ * re_)[:, 0] - roll(re_)[:, 0] ** 2, roll(rb * re_)[:, 0] - roll(rb)[:, 0] * roll(re_)[:, 0]
    my = roll(r1); myb = roll(r1 * Rb) - my * roll(rb)[:, [0]]; mye = roll(r1 * Re) - my * roll(re_)[:, [0]]
    det = (mbb * mee - mbe ** 2)[:, None]
    bB = (myb * mee[:, None] - mye * mbe[:, None]) / det; bE = (mye * mbb[:, None] - myb * mbe[:, None]) / det
    res = r1 - bB * Rb - bE * Re
    sd = pd.DataFrame(res).shift(1).rolling(W_, min_periods=500).std().to_numpy()
    cum = lambda x, k: pd.DataFrame(x).rolling(k).sum().to_numpy()
    z6, z24 = cum(res, 6) / (sd * np.sqrt(6)), cum(res, 24) / (sd * np.sqrt(24))
    sp24 = S["sp24"]
    ll = pd.DataFrame(l); nowe_min = (ll < ll.shift(1).rolling(3).min()).to_numpy()
    if v is not None:
        vv = pd.DataFrame(v); v_spada = (vv < vv.shift(1).rolling(3).mean()).to_numpy()
    else: v_spada = np.ones_like(nowe_min, dtype=bool)
    def cechy(e):
        t = int(np.floor(e["t1"])) - 1; j = e["j"]
        if t < 800: return None
        return dict(z6=z6[t, j], z24=z24[t, j], rynek=sp24[t + 1] if t + 1 < n else np.nan, wyczerp=(not nowe_min[t, j]) and bool(v_spada[t, j]))
    CE = {e["i"]: cechy(e) for e in P if e["sys"] != "HYB"}
    def zb(f): return {i for i, x in CE.items() if x is not None and all(np.isfinite([x["z6"], x["z24"], x["rynek"]])) and f(x)}

    from sklearn.tree import DecisionTreeRegressor
    rd = lambda x: pd.DataFrame(x)
    r24c = np.full_like(c, np.nan); r24c[24:] = c[24:] / c[:-24] - 1
    r7d = np.full_like(c, np.nan); r7d[168:] = c[168:] / c[:-168] - 1
    rg = (h - l) / c; atr14 = rd(rg).rolling(14, min_periods=10).mean().to_numpy(); atr30 = rd(rg).rolling(720, min_periods=500).mean().to_numpy()
    min7 = rd(l).rolling(168, min_periods=150).min().to_numpy()
    vr = (rd(v) / rd(v).rolling(168, min_periods=100).mean()).to_numpy() if v is not None else np.ones_like(c)
    btc4 = np.full(n, np.nan); btc4[4:] = c[4:, jb] / c[:-4, jb] - 1
    tt = np.array([e["t1"] for e in P]); okno = {}
    rows = []
    for e in P:
        if e["sys"] not in ("DEV", "SNP", "FNL", "ONE"): continue
        t = int(np.floor(e["t1"])) - 1; j = e["j"]; k0 = int(np.floor(e["t1"]))
        if t < 800 or k0 + 13 >= n: continue
        klaster1 = int(np.sum(np.abs(tt - e["t1"]) <= 1)) - 1; klaster6 = int(np.sum(np.abs(tt - e["t1"]) <= 6)) - 1
        sc = [c[k0 + q, j] / e["ce1"] - 1 for q in (1, 3, 6, 12)]
        rows.append(dict(i=e["i"], sys=e["sys"], rok=idx[k0].year, mies=idx[k0].strftime("%Y-%m"), r=e["r1"], wyg=e["r1"] > 0,
            rynek24=sp24[t + 1], moneta24=r24c[t, j], moneta7d=r7d[t, j], z6=z6[t, j], z24=z24[t, j], atr_wzgl=atr14[t, j] / atr30[t, j],
            ranga=S["pc"][t, j], wolumen=vr[t, j], btc4=btc4[t], do_min7=c[t, j] / min7[t, j] - 1, godz=idx[k0].hour, dzien=idx[k0].dayofweek,
            wyczerp=float((not nowe_min[t, j]) and bool(v_spada[t, j])), klaster1=klaster1, klaster6=klaster6, glebokosc=e["ce1"] / c[t, j] - 1,
            po1=sc[0], po3=sc[1], po6=sc[2], po12=sc[3]))
    D = pd.DataFrame(rows).replace([np.inf, -np.inf], np.nan)
    PRZED = ["rynek24", "moneta24", "moneta7d", "z6", "z24", "atr_wzgl", "ranga", "wolumen", "btc4", "do_min7", "godz", "dzien", "wyczerp", "klaster1", "klaster6", "glebokosc"]
    print(f"\nnog: {len(D)}; wygrane {D.wyg.mean():.0%}")
    print("\n################ 1) WYGRANE vs PRZEGRANE: roznica srednich w odch. std (zgodnosc znaku w latach 2023-26)")
    for z_ in ("DEV", "SNP", "FNL", "ONE"):
        d = D[D.sys == z_]; lin = []
        for f in PRZED:
            x = d[f]; sd = x.std()
            if not sd > 0: continue
            dd = (x[d.wyg].mean() - x[~d.wyg].mean()) / sd
            lata = [np.sign((g[f][g.wyg].mean() - g[f][~g.wyg].mean())) for _, g in d.groupby("rok") if g.wyg.sum() > 5 and (~g.wyg).sum() > 5]
            lin.append((abs(dd), f, dd, int(sum(np.array(lata) == np.sign(dd))), len(lata)))
        lin.sort(reverse=True)
        print(f"  {z_} (n {len(d)}, WR {d.wyg.mean():.0%}): " + "; ".join(f"{f} {dd:+.2f} ({a}/{b} lat)" for _, f, dd, a, b in lin[:6]))
    print("\n################ 2) SCIEZKA: wynik koncowy wg stanu po 1 / 3 / 6 h od wypelnienia (zamkniecie vs cena limitu)")
    for z_ in ("DEV", "SNP", "FNL", "ONE"):
        d = D[D.sys == z_]
        for po in ("po1", "po3", "po6"):
            q = pd.cut(d[po], [-1, -0.05, -0.02, 0, 0.02, 0.05, 10], labels=["<-5%", "-5..-2", "-2..0", "0..2", "2..5", ">5%"])
            g = d.groupby(q, observed=True).r.agg(["count", "mean", lambda x: np.mean(x > 0)])
            print(f"  {z_} {po}: " + " | ".join(f"{i}: n {int(rw['count'])} sr {rw['mean']:+.1f}% WR {rw['<lambda_0>']:.0%}" for i, rw in g.iterrows()))
    print("\n################ 3) DRZEWO (gl. 3, min. 3% nog w lisciu) na cechach PRZED: uczone 2023-24, test 2025-26")
    for z_ in ("DEV", "FNL", "ONE", "WSZYSTKIE"):
        d = D if z_ == "WSZYSTKIE" else D[D.sys == z_]
        d = d.dropna(subset=PRZED); tr, te = d[d.rok <= 2024], d[d.rok >= 2025]
        if len(tr) < 200 or len(te) < 200: continue
        X = PRZED + (["zr"] if z_ == "WSZYSTKIE" else [])
        if z_ == "WSZYSTKIE": d = d.assign(zr=d.sys.map({"DEV": 0, "SNP": 1, "FNL": 2, "ONE": 3})); tr, te = d[d.rok <= 2024], d[d.rok >= 2025]
        def ocen(ytr):
            m = DecisionTreeRegressor(max_depth=3, min_samples_leaf=max(30, int(0.03 * len(tr))), random_state=0).fit(tr[X], ytr)
            pt, pe = m.predict(tr[X]), m.predict(te[X])
            gora = te.r[pe >= np.quantile(pt, 0.8)]; dol = te.r[pe <= np.quantile(pt, 0.2)]
            return gora.mean(), dol.mean(), len(gora), len(dol), m
        g_, d_, ng, nd, m = ocen(tr.r.clip(-30, 30))
        kon = []
        for s_ in range(20):
            yp = tr.groupby(["sys", "mies"]).r.transform(lambda x: x.sample(frac=1, random_state=s_).to_numpy()).clip(-30, 30)
            kon.append(ocen(yp)[0] - ocen(yp)[1])
        print(f"  {z_}: test 2025-26 baza {te.r.mean():+.2f}% | gorne 20% wg drzewa {g_:+.2f}% (n {ng}) | dolne 20% {d_:+.2f}% (n {nd}) | "
              f"roznica {g_ - d_:+.2f} pkt, kontrola przetasowana {np.mean(kon):+.2f} (lepsza w {np.mean(np.array(kon) >= g_ - d_):.0%})")
        from sklearn.tree import export_text
        print("      " + export_text(m, feature_names=X, decimals=3).replace("\n", "\n      ")[:1500])
    print("\n################ 4) KLASTER: ile innych nog ZBR w +-1 h / +-6 h")
    for z_ in ("DEV", "SNP", "FNL", "ONE"):
        d = D[D.sys == z_]; q = pd.cut(d.klaster6, [-1, 0, 3, 10, 30, 1000])
        g = d.groupby(q, observed=True).r.agg(["count", "mean", lambda x: np.mean(x > 0)])
        print(f"  {z_} klaster6: " + " | ".join(f"{i}: n {int(rw['count'])} sr {rw['mean']:+.1f}% WR {rw['<lambda_0>']:.0%}" for i, rw in g.iterrows()))
    print(f"(czas {time.time() - Wd['t_']:.0f} s)")


if __name__ == "__main__":
    main()
