#!/usr/bin/env python3
"""krok 2: jeden miesiac, swiece 1m Gate -> kiedy zlecenie stoi i kiedy/po ile sie wypelnia (opis w zbr_strefa29.py)"""
import sys, io, gzip, time, numpy as np, pandas as pd, requests
from concurrent.futures import ThreadPoolExecutor
MIES = sys.argv[1]; NAST = (pd.Timestamp(MIES + "01") + pd.DateOffset(months=1)).strftime("%Y%m"); STREFY = (.04, .08, .12, .16, .20, .30, 9.0); PEN = .998
Z = pd.read_parquet("zl.parquet"); Z = Z[Z.mies == MIES]; S = requests.Session()
def gate(s, m):
    for p in range(4):
        try:
            r = S.get(f"https://download.gatedata.org/futures_usdt/candlesticks_1m/{m}/{s}_USDT-{m}.csv.gz", timeout=90)
            if r.status_code == 404: return None
            r.raise_for_status(); d = pd.read_csv(io.BytesIO(gzip.decompress(r.content)), header=None).iloc[:, [0, 2, 4]]; d.columns = ["t", "c", "l"]; return d.astype(float).drop_duplicates("t")
        except Exception: time.sleep(3 * (p + 1))
    return None
def sm(lo, cl, L, X, od, N):
    iv = []; kk = np.flatnonzero(lo[od:N] <= L * (1 + X))
    if not len(kk): return iv, -1, 1.0
    stoi, st, gora = False, -1, L * (1 + 2 * X); wej = L * (1 + X); dol = L * PEN
    for k in range(od + int(kk[0]), N):
        if stoi and lo[k] <= dol: iv.append((st, k)); return iv, k, min(1.0, cl[k - 1] / L)
        if stoi and cl[k] > gora: iv.append((st, k + 1)); stoi = False
        if not stoi and lo[k] <= wej: stoi = True; st = k + 1
    if stoi: iv.append((st, N))
    return iv, -1, 1.0
def moneta(a):
    s, g = a; d = None
    for q in dict.fromkeys((s, s.removeprefix("1000000"), s.removeprefix("1000"), s.removeprefix("1M"))):
        d = gate(q, MIES)
        if d is not None: break
    if d is None: return s, [], [], [], "brak"
    if g.t0.max() + 86400 > d.t.max():
        e = gate(q, NAST); d = d if e is None else pd.concat([d, e])
    t0 = int(d.t.min()); T = np.arange(t0, int(d.t.max()) + 60, 60); d = d.drop_duplicates("t").set_index("t").reindex(T); cl = d.c.ffill().to_numpy(); lo = d.l.fillna(pd.Series(cl, index=T)).to_numpy()
    b = ((g.t0.to_numpy() - t0) // 60).astype(int); ok = (b >= 1) & (b + 1440 <= len(cl)); k = np.where(ok, cl[np.clip(b - 1, 0, len(cl) - 1)] / g.c0.to_numpy(), np.nan)
    if not ok.any(): return s, [], [], [], "krotkie"
    md = np.nanmedian(k); ok &= np.abs(k / md - 1) < .03; O, W, I = [], [], []
    for r, b0, k_, o_ in zip(g.itertuples(index=False), b, k, ok):
        if not o_: continue
        O.append((r.zr, r.j, r.t)); L, L2 = r.l1 * k_, r.l2 * k_; lo_, cl_ = lo[b0:b0 + 1440], cl[b0:b0 + 1440]; mn = lo_[3:].min()
        for X in STREFY:
            if mn > L * (1 + X): continue
            iv, f, p = sm(lo_, cl_, L, X, 3, 1440); I += [(r.zr, r.j, r.t, X, a_, b_) for a_, b_ in iv if a_ < b_]
            if mn > L * PEN: continue
            for i in range(24):
                if i: _, f, p = sm(lo_, cl_, L, X, i * 60, 1440)
                if f < 0: continue
                k2, p2 = -1, 1.0
                if L2 > 0 and lo_[f:].min() <= L2 * PEN: _, k2, p2 = sm(lo_, cl_, L2, X, f, 1440)
                W.append((r.zr, r.j, r.t, X, i, f, p, k2, p2))
    return s, O, W, I, f"{ok.mean():.2f}"
with ThreadPoolExecutor(4) as P: R = list(P.map(moneta, list(Z.groupby("coin"))))
O, W, I = ([q for r in R for q in r[k]] for k in (1, 2, 3)); pd.DataFrame(O, columns=["zr", "j", "t"]).to_parquet(f"o_{MIES}.parquet"); pd.DataFrame(W, columns=["zr", "j", "t", "X", "i", "k", "p", "k2", "p2"]).to_parquet(f"w_{MIES}.parquet"); pd.DataFrame(I, columns=["zr", "j", "t", "X", "a", "b"]).to_parquet(f"i_{MIES}.parquet")
w = pd.DataFrame(W, columns=["zr", "j", "t", "X", "i", "k", "p", "k2", "p2"]); print(MIES, "zlecen", len(Z), "z danymi", len(O), "bez monet", [r[0] for r in R if r[4] == "brak"][:15]); print(w[w.i == 0].groupby(["zr", "X"]).agg(n=("k", "size"), p=("p", "mean"), dwie=("k2", lambda v: (v >= 0).mean())).round(3).to_string())
