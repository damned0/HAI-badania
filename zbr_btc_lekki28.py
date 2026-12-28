#!/usr/bin/env python3
"""DOGRYWKA: spadek wzgledem BTC kontra szybkosc (czy wnosi cos ponad nia) —  (28.12, lista uzytkowniczki): 1) szybki I gleboki wzgledem rozstepu, 2) szeroki zjazd vs izolowana szpilka, 3) wczesne wyjscie po slabym
odbiciu w 90 min, 4) pora dnia, 5) spadek wzgledem BTC w 20 min, 6) mniejsza stawka przy wielu longach. Progi ustalone Z GORY; DEV; kontrola 12 losowan."""
exec(open("zbr_wsp29.py").read())
_CL = {}
def zamk5(j):
    if j not in _CL:
        s = kol[j]; p_ = pliki.get(s[:-4] if s.endswith("USDT") else s); q = None if p_ is None else pd.read_parquet(p_, columns=["ms", "low", "close"])
        _CL[j] = None if q is None else (q.ms.to_numpy().astype(np.int64), None, q["low"].to_numpy(np.float32), q["close"].to_numpy(np.float32), None)
    return _CL[j]
def ogon(d, w, P_):
    TX["DEV"] = P_; reset(); W_, z_, ro_, _ = portfel3(UBP, **POZ0); E = pd.Series(ro_, index=pd.DatetimeIndex(idx)).iloc[start:]; d["najg_tydz"] = round(E.resample("W").last().pct_change().min() * 100, 1); d["calmar"] = round(d["rocznie"] / abs(d["spadek"]), 2); return d
KO28 += ["calmar", "zysk", "dd"]; rng = np.random.default_rng(8)
def zwrot(j, t, w):
    q = zamk5(int(j)); 
    if q is None: return np.nan
    k = np.searchsorted(q[0], t); return q[3][k - 1] / q[3][k - 1 - w] - 1 if k > w + 1 and t - q[0][k - 1] <= 600_000 else np.nan
def cechy6(P_):
    R_ = []
    for j, f, L in zip(P_.j.to_numpy(), P_.f.to_numpy(), P_.e1.to_numpy()):
        q = zamk5(int(j)); a, e = np.searchsorted(q[0], ms_h[f]), np.searchsorted(q[0], ms_h[f] + 3600_000); t_ = np.flatnonzero(q[2][a:e] <= L)
        if not len(t_) or a + t_[0] < 60: R_.append((np.nan,) * 6 + (-1,)); continue
        k_ = a + int(t_[0]); t = q[0][k_]; w8 = np.flatnonzero(q[3][max(k_ - 288, 0):k_] >= L * 1.08); m8 = 5.0 * (min(k_, 288) - w8[-1]) if len(w8) else 1440.0
        g4 = szer = 0.0
        R_.append((m8, g4, szer, zwrot(jb, t, 4), L / q[3][k_ - 4] - 1, pd.Timestamp(t, unit="ms").hour, k_))
    return pd.DataFrame(R_, columns=["m8", "g4", "szer", "btc20", "mon20", "godz", "k"])
_wej0 = _wej; TL = {}
def _wej(zr, j, u1, saldo, otw, g):
    if TL and zr in ("DEV", "SNP"):
        if sum(q["zr"] != "SHR" for q in otw.values()) >= TL["od"]: u1 = u1 * TL["x"]
    return _wej0(zr, j, u1, saldo, otw, g)
UNIW = {"top60": UNIW["top60"], "top150": UNI0 & (rank <= 150), "L61": UNIW["L61"]}
for nm, u in UNIW.items():
    A = zrob(u); _M5.clear(); C_ = cechy6(A); btc_ = _CL.get(jb); _CL.clear(); _CL[jb] = btc_; import gc, resource; gc.collect(); print('pamiec MB', resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024, flush=True); R = []; w0 = f"{nm} baza"; ogon(dodaj(R, w0, A), w0, A); sz = (C_.m8 <= 10.01).to_numpy(); wz = (C_.mon20 - C_.btc20).to_numpy(); mb = wz <= -.06; m12 = wz <= -.12; r = A.r1.to_numpy(); ok = np.where(pd.DatetimeIndex(idx)[A.f.to_numpy()].year <= 2024, "23-24", "25-26")
    print(f"{nm} szybkosc x BTC"); print(pd.DataFrame(dict(g=np.where(sz, np.where(mb, "szybki+mocniej", "szybki, z BTC"), np.where(mb, "wolny, mocniej", "wolny, z BTC")), o=ok, r=r)).groupby(["g", "o"]).r.agg(["mean", "size"]).unstack().round(2).to_string(), flush=True)
    for wn, m_ in {"szybki": sz, "mocniej niz BTC 6%": mb, "mocniej niz BTC 12%": m12, "szybki LUB mocniej": sz | mb, "szybki I mocniej": sz & mb}.items():
        x_ = np.where(m_, 1.5, 1.0); f_ = lambda y: A.assign(sx=A.sx * y); d = ogon(dodaj(R, f"{nm} {wn} x1.5 ({m_.sum()})", f_(x_)), "", f_(x_)); K = np.array([[k["rocznie"], k["spadek"]] for k in (bieg2("k", f_(rng.permutation(x_)), pelny=False) for _ in range(10))]); d["zysk"] = f"{(d['rocznie'] > K[:, 0]).sum()}/10 (los {np.median(K[:, 0]):.0f})"; d["dd"] = f"{(d['spadek'] > K[:, 1]).sum()}/10"
    print(f"=== {nm} ==="); tab28(R, w0)
print(f"czas {time.time()-T28:.0f}s")
