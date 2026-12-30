#!/usr/bin/env python3
"""PKT 9 (30.12): o ktorej minucie po pelnej godzinie wyznaczac poziomy DEV. Swiece godzinowe skladane z 5m z przesunieciem 0,5..55 min; reszta ZBR bez zmian. 12 przesuniec = zarazem miara przypadku. Jedna lista na zadanie (LISTA)."""
import os
exec(open("zbr_noga2blizej30.py").read().split("\nPOD = []")[0].split('"""', 2)[2])
nm = os.environ["LISTA"]; u = {"L61": UNIW["L61"], "top60": UNIW["top60"], "top150": UNI0 & (rank <= 150)}[nm]
def run(w, D_):
    global ZE, ZF
    TX["SNP"] = SZ; ZE = ZF = True
    try: d = bieg2(w, D_, pelny=False)
    finally:
        ZE = ZF = False
        for k_, v_ in TX0.items(): TX[k_] = v_
    r_ = MIES[w]; d["ucz"] = round((np.exp(r_[r_.index.year <= 2024].mean() * 12) - 1) * 100, 1); d["spr"] = round((np.exp(r_[r_.index.year >= 2025].mean() * 12) - 1) * 100, 1); return d
def gen_(): Z_, t_ = zrobt(u, dev_z); Z_ = utnij(Z_, t_).reset_index(drop=True); _M5.clear(); gc.collect(); return Z_
def wyp(w, d, Z_): p = (Z_.r1 + 2 * Z_.r2.fillna(0)) / 3; print(f"  {w:26s} {d['rocznie']:6.1f} / {d['spadek']:6.1f} | 23-24 {d['ucz']:6.1f} | 25-26 {d['spr']:6.1f} | wejsc {len(Z_)}, sr {p.mean():+.2f}, na plusie {(p > 0).mean():.0%}, suma {p.sum():.0f}, zajete srednio {(Z_.ex - Z_.f + 1).mean():.0f} h ({time.time()-T28:.0f}s)", flush=True)
print(f"\n##### {nm}"); Z0 = gen_(); wyp("dane 1h (baza)", run("b", Z0), Z0)
gr = np.flatnonzero(u.any(0)); K12 = range(12); HH = {k: np.full((n, len(gr)), np.nan, np.float32) for k in K12}; LL = {k: np.full((n, len(gr)), np.nan, np.float32) for k in K12}; CC = {k: np.full((n, len(gr)), np.nan, np.float32) for k in K12}
for a, jj in enumerate(gr):
    s = kol[jj]; p_ = pliki.get(s[:-4] if s.endswith("USDT") else s)
    if p_ is None: continue
    q = pd.read_parquet(p_, columns=["ms", "high", "low", "close"]); i = ((q.ms.to_numpy().astype(np.int64) - ms_h[0]) // 300_000); ok = (i >= 0) & (i < n * 12 + 12); G5 = np.full((3, n * 12 + 12), np.nan, np.float32)
    for z, k in enumerate(("high", "low", "close")): G5[z, i[ok]] = q[k].to_numpy(np.float32)[ok]
    for k in K12: b_ = G5[:, k:k + n * 12].reshape(3, n, 12); HH[k][:, a] = np.fmax.reduce(b_[0], 1); LL[k][:, a] = np.fmin.reduce(b_[1], 1); CC[k][:, a] = b_[2][:, -1]
print(f"swiece przesuniete gotowe, monet {len(gr)} ({time.time()-T28:.0f}s)", flush=True); ORG = (o, h, l, c, roz, rp, RP, ms_h); W = []
def pelna(x, wz): q = np.full_like(wz, np.nan); q[:, gr] = x; return q
for k in K12:
    o, h, l, c, roz, rp, RP, ms_h = ORG; h, l, c = pelna(HH[k], ORG[1]), pelna(LL[k], ORG[2]), pelna(CC[k], ORG[3]); o = np.vstack([c[:1] * np.nan, c[:-1]]); roz = (pd.DataFrame(h).rolling(14, min_periods=14).max() - pd.DataFrame(l).rolling(14, min_periods=14).min()).to_numpy(); rp = roz / c; RP = rp * 100; ms_h = ORG[7] + k * 300_000; _G0.clear(); Z_ = gen_(); o, h, l, c, roz, rp, RP, ms_h = ORG; d = run("k", Z_); wyp(f"minuta :{k * 5:02d}", d, Z_); p = (Z_.r1 + 2 * Z_.r2.fillna(0)) / 3; y = pd.DatetimeIndex(np.asarray(idx)[Z_.f.to_numpy(int)]).year; W.append((k * 5, d["rocznie"], d["ucz"], d["spr"], p[y <= 2024].sum(), p[y >= 2025].sum())); gc.collect()
W = pd.DataFrame(W, columns=["min", "rok", "ucz", "spr", "s1", "s2"]); print(f"zgodnosc kolejnosci minut 23-24 i 25-26: portfel {W.ucz.rank().corr(W.spr.rank()):+.2f}, suma wejsc {W.s1.rank().corr(W.s2.rank()):+.2f}; najlepsza w 23-24: :{int(W['min'][W.ucz.idxmax()]):02d}, w 25-26: :{int(W['min'][W.spr.idxmax()]):02d}; rozrzut {W.rok.min()}..{W.rok.max()}, mediana {W.rok.median():.1f}\nczas {time.time()-T28:.0f}s")
