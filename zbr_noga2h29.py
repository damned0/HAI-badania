#!/usr/bin/env python3
"""DRUGA NOGA DEV WAZNA TYLKO H GODZIN od pierwszej (28.12, dogrywka po rundzie 29). Sasiedztwo 1-48 h (nie jeden punkt), 4 listy, kontrola: tyle samo LOSOWO skasowanych drugich nog (20x),
gorsze koszty, wynik drugiej nogi wg opoznienia i lat. Glowny wariant z gory: 6 h. Dodatkowo: 6 h + pierwsza noga wieksza tak, by budzet DEV byl ten sam."""
exec(open("zbr_wsp29.py").read())
import gc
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
KO28 += ["calmar", "zysk", "dd"]; rng = np.random.default_rng(29); print("KROK teraz:", KROK); KROK0 = KROK
for nm, u in {"L61": UNIW["L61"], "top60": UNIW["top60"], "top150": UNI0 & (rank <= 150), "top200": UNI0}.items():
    A = zrob(u); _M5.clear(); gc.collect(); R = []; w0 = f"{nm} baza"; dl = (A.f2 - A.f).to_numpy(); dw = A.f2.to_numpy() >= 0; y = pd.DatetimeIndex(idx)[A.f.to_numpy()].year
    print(f"\n{nm}: wynik 2. nogi wg godzin od pierwszej"); print(pd.DataFrame(dict(g=pd.cut(dl, [-1, 0, 1, 3, 6, 12, 24, 36, 60]), y=y, r=A.r2.to_numpy()))[dw].groupby(["g", "y"], observed=True).r.agg(["mean", "median", "size"]).unstack().round(2).to_string(), flush=True)
    def d_(w, P_): d = dodaj(R, f"{nm} {w}", P_); d["calmar"] = round(d["rocznie"] / abs(d["spadek"]), 2); return d
    d_("baza", A); zl = lambda P_, k_: P_.assign(r1=P_.r1 - k_, r2=P_.r2 - k_)
    for Hh in (1, 3, 4, 6, 8, 12, 18, 24, 36, 48):
        z = dw & (dl > Hh); d = d_(f"2. noga do {Hh} h", A.assign(f2=np.where(z, -1, A.f2)))
        if Hh in (3, 6, 12, 24):
            K = []
            for _ in range(20): q = np.zeros(len(A), bool); q[rng.choice(np.flatnonzero(dw), int(z.sum()), replace=False)] = True; K.append(bieg2("k", A.assign(f2=np.where(q, -1, A.f2)), pelny=False))
            d["zysk"] = f"{sum(d['rocznie'] > k['rocznie'] for k in K)}/20 (los {np.median([k['rocznie'] for k in K]):.0f})"; d["dd"] = f"{sum(d['spadek'] > k['spadek'] for k in K)}/20 (los {np.median([k['spadek'] for k in K]):.0f})"
    A6 = A.assign(f2=np.where(dw & (dl > 6), -1, A.f2)); d_("baza, koszt +0.5%", zl(A, .5)); d_("do 6 h, koszt +0.5%", zl(A6, .5))
    for x in (1.15, 1.3, 1.5): d_(f"do 6 h, stawka x{x}", A6.assign(sx=A6.sx * x))
    for x in (1.15, 1.3, 1.5): d_(f"baza, stawka x{x}", A.assign(sx=A.sx * x))
    print(f"\n=== {nm} ==="); tab28(R, w0)
print(f"czas {time.time()-T28:.0f}s")
