#!/usr/bin/env python3
"""DRUGA NOGA: ZASADA ZYWA kontra 6 h (28.12). Zywy HAI kasuje druga noge po 24 h od WYSTAWIENIA zlecenia (nie od wypelnienia), testy trzymaly ja do 60 h. Baza = zasada zywa.
Warianty: test60 (stary test), 1/3/4/6/8/12 h od wypelnienia ale nie dluzej niz zywa. Kontrola: tyle samo losowo skasowanych nog z zywej bazy, 30x. Koszt +0,5%."""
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
TPD = {}
Z_ = "wolna[j] = rozlicz(j, f, l1, l2, sk) + 1"; assert KOD3.count(Z_) == 1; exec(KOD3.replace(Z_, "TPD[(int(j), int(f))] = ex_ - 25; " + Z_))
for nm, u in {"L61": UNIW["L61"], "top60": UNIW["top60"], "top150": UNI0 & (rank <= 150), "top200": UNI0}.items():
    TPD.clear(); A = zrob(u); _M5.clear(); gc.collect(); R = []; w0 = f"{nm} ZYWA"; tp = np.array([TPD[(int(a), int(b))] for a, b in zip(A.j, A.f)]); f2 = A.f2.to_numpy(); f_ = A.f.to_numpy(); dw = f2 >= 0; zy = dw & (f2 <= tp + 24)
    assert ((f_ - tp >= 1) & (f_ - tp <= 24)).all(); print(f"\n{nm}: wejsc {len(A)}, 2. noga w tescie {dw.sum()}, w zasadzie zywej {zy.sum()}, do 6 h i zywa {(zy & (f2 - f_ <= 6)).sum()}; godzin od wystawienia do 1. nogi mediana {np.median(f_ - tp):.0f}")
    r2 = A.r2.to_numpy(); y = pd.DatetimeIndex(idx)[f_].year; g = np.where(~zy, "c po 24 h od wystawienia (zywy kasuje)", np.where(f2 - f_ <= 6, "a do 6 h", "b 6-24 h, zywa")); print(pd.DataFrame(dict(g=g, y=y, r=r2))[dw].groupby(["g", "y"]).r.agg(["mean", "median", "size"]).unstack().round(2).to_string(), flush=True)
    def d_(w, P_): d = dodaj(R, f"{nm} {w}", P_); d["calmar"] = round(d["rocznie"] / abs(d["spadek"]), 2); return d
    ZB = A.assign(f2=np.where(zy, f2, -1)); d_("ZYWA", ZB); d_("stary test (do 60 h)", A); zl = lambda P_, k_: P_.assign(r1=P_.r1 - k_, r2=P_.r2 - k_)
    for Hh in (0, 1, 3, 4, 6, 8, 12):
        zo = zy & (f2 - f_ <= Hh); d = d_(f"do {Hh} h", A.assign(f2=np.where(zo, f2, -1)))
        if Hh in (3, 6, 12):
            K = []
            for _ in range(30): q = zy.copy(); q[rng.choice(np.flatnonzero(zy), int(zy.sum() - zo.sum()), replace=False)] = False; K.append(bieg2("k", A.assign(f2=np.where(q, f2, -1)), pelny=False))
            d["zysk"] = f"{sum(d['rocznie'] > k['rocznie'] for k in K)}/30 (los {np.median([k['rocznie'] for k in K]):.0f})"; d["dd"] = f"{sum(d['spadek'] > k['spadek'] for k in K)}/30 (los {np.median([k['spadek'] for k in K]):.0f})"
    d_("ZYWA, koszt +0.5%", zl(ZB, .5)); d_("do 6 h, koszt +0.5%", zl(A.assign(f2=np.where(zy & (f2 - f_ <= 6), f2, -1)), .5))
    print(f"\n=== {nm} ==="); tab28(R, w0)
print(f"czas {time.time()-T28:.0f}s")
