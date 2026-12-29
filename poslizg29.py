#!/usr/bin/env python3
"""POSLIZG ZLECEN WARUNKOWYCH (29.12): prawdziwe transakcje Gate wokol kazdego wypelnienia DEV/SNP z zbr_strefa29 (zl.parquet + w_MIES.parquet, strefa 'od razu').
A) uruchomienie na poziomie L i kupno po rynku po 0,3/1/3/10 s: o ile drozej (+) od L (cena pierwszej transakcji kupujacego po tym czasie); B) uruchomienie wyzej (L+0,5/1/2%) i zwykle zlecenie na L: ile sekund mamy.
python poslizg29.py MIES | python poslizg29.py suma"""
import sys, io, gzip, glob, time, numpy as np, pandas as pd
if sys.argv[1] != "suma":
    import requests
    M = sys.argv[1]; Z = pd.read_parquet(glob.glob("zl/**/zl.parquet", recursive=True)[0]); W = pd.read_parquet(glob.glob(f"tab/**/w_{M}.parquet", recursive=True)[0]); W = W[(W.X == 9.0) & (W.i == 0) & (W.k >= 0)]; Z = Z[Z.mies == M].merge(W[["zr", "j", "t", "k"]], on=["zr", "j", "t"]).drop_duplicates(["zr", "j", "t"]); Z["tf"] = Z.t0 + Z.k * 60; print(M, "wypelnien", len(Z), "monet", Z.coin.nunique(), flush=True); S = requests.Session(); R = []
    def gate(s, m):
        for p in range(4):
            try:
                r = S.get(f"https://download.gatedata.org/futures_usdt/trades/{m}/{s}_USDT-{m}.csv.gz", timeout=180)
                if r.status_code == 404: return None
                r.raise_for_status(); d = pd.read_csv(io.BytesIO(gzip.decompress(r.content)), header=None, usecols=[0, 2, 3], names=["t", "id", "p", "s"], dtype={"t": "float64", "p": "float64", "s": "float64"}); return d.sort_values("t", kind="stable")
            except Exception as e: print(s, type(e).__name__); time.sleep(3 * (p + 1))
        return None
    for co, g in Z.groupby("coin"):
        d = None
        for q in dict.fromkeys((co, co.removeprefix("1000000"), co.removeprefix("1000"), co.removeprefix("1M"))):
            d = gate(q, M)
            if d is not None: break
        if d is None: continue
        t, p, s = (d[x].to_numpy() for x in "tps"); del d
        for r in g.itertuples(index=False):
            a = np.searchsorted(t, r.t0) - 1                                                        # skala jak w strefa29_gate: cena Gate tuz przed wystawieniem / cena Binance
            if a < 0 or r.t0 - t[a] > 600: continue
            sk = p[a] / r.c0; L = r.l1 * (sk if abs(np.log10(sk) - round(np.log10(sk))) > .02 or abs(sk - 1) < .03 else sk); b, e = np.searchsorted(t, r.t0), np.searchsorted(t, r.tf + 180); f = np.flatnonzero(p[b:e] <= L)
            if not len(f): continue
            i = b + int(f[0]); o = dict(zr=r.zr, coin=co, mies=M, t=t[i], gl=p[i] / L - 1, dol60=p[i:np.searchsorted(t, t[i] + 60)].min() / L - 1, n10=np.searchsorted(t, t[i] + 10) - i)
            for w in (.3, 1, 3, 10):
                k = np.searchsorted(t, t[i] + w); x = np.flatnonzero(s[k:k + 3000] > 0); o[f"kup{w}"] = p[k + x[0]] / L - 1 if len(x) and t[k + x[0]] - t[i] < 60 else np.nan
            for u in (.005, .01, .02, .03): x = np.flatnonzero(p[b:i + 1] <= L * (1 + u)); o[f"czas{u}"] = t[i] - t[b + int(x[0])]
            R.append(o)
    R = pd.DataFrame(R); R.to_parquet(f"p_{M}.parquet"); print(R.describe().T.to_string() if len(R) else "pusto"); sys.exit()
D = pd.concat([pd.read_parquet(f) for f in glob.glob("p/**/p_*.parquet", recursive=True)], ignore_index=True); D["rok"] = pd.to_datetime(D.t, unit="s").dt.year; print("wypelnien", len(D), D.groupby(["zr", "rok"]).size().to_dict()); pc = lambda x: f"{100 * x:+.2f}%"
for zr, g in D.groupby("zr"):
    print(f"\n=== {zr}: {len(g)}, momentow (rozne 10-minutowki) {(g.t // 600).nunique()}"); print("  pierwsza transakcja na poziomie juz ponizej L: srednio", pc(g.gl.mean()), "| najnizej w 60 s", pc(g.dol60.mean()), "mediana", pc(g.dol60.median()))
    for w in ("kup0.3", "kup1", "kup3", "kup10"): x = g[w].dropna(); print(f"  kupno po rynku po {w[3:]} s: srednio {pc(x.mean())}, mediana {pc(x.median())}, 75% {pc(x.quantile(.75))}, 90% {pc(x.quantile(.9))}, 99% {pc(x.quantile(.99))}, brak {g[w].isna().mean():.1%} | lata { {int(a): pc(b) for a, b in g.groupby('rok')[w].mean().items()} }")
    for u in (.005, .01, .02, .03): x = g[f"czas{u}"]; print(f"  uruchomienie {u:.1%} wyzej: mamy sekund 5/10/25/50%: {[round(float(v), 1) for v in x.quantile([.05, .1, .25, .5])]}, mniej niz 0,5 s {(x < .5).mean():.1%}, 1 s {(x < 1).mean():.1%}, 3 s {(x < 3).mean():.1%}")
