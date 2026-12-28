#!/usr/bin/env python3
"""WYMUSZONA SPRZEDAZ przy wejsciach DEV (28.12): zmiana otwartych pozycji (OI, w monetach) 15 min / 1 h / 4 h i przewaga sprzedajacych (taker) tuz przed
dotknieciem limitu; dane Binance 5 min, ostatni odczyt co najmniej 5 min przed swieca dotkniecia. Reguly Z GORY: OI 1h <= -5% -> x1,5; OI 1h > 0 -> x0,5;
obie; taker 15 min < 0,8 -> x1,5; szybki i OI <= -5% -> x1,5; bez wejsc przy OI > 0. Brak danych = stawka zwykla. Kontrola: te same wagi rozdane losowo WSROD wejsc z danymi, 20x."""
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
MET = {}
def met(j):
    if j not in MET:
        s = kol[j][:-4]; p_ = f"met5/{s}.parquet"; q = pd.read_parquet(p_) if os.path.exists(p_) else None; MET[j] = None if q is None else tuple(q[x].to_numpy() for x in ("ms", "oi", "tk"))
    return MET[j]
import os
for nm, u in {"L61": UNIW["L61"], "top60": UNIW["top60"], "top150": UNI0 & (rank <= 150)}.items():
    A = zrob(u); _M5.clear(); gc.collect(); C_ = cechy6(A); m8 = C_.m8.to_numpy(); F = np.full((len(A), 4), np.nan)
    for i, (j, k_) in enumerate(zip(A.j.to_numpy(), C_.k.to_numpy())):
        q = met(int(j))
        if q is None or k_ < 0: continue
        t = zamk5(int(j))[0][int(k_)]; a = np.searchsorted(q[0], t - 300_000, side="right") - 1
        if a < 50 or t - q[0][a] > 900_000: continue
        for z, w in enumerate((3, 12, 48)):
            b = np.searchsorted(q[0], q[0][a] - w * 300_000, side="right") - 1
            if q[1][b] > 0 and q[1][a] > 0 and q[0][a] - q[0][b] <= (w + 3) * 300_000: F[i, z] = q[1][a] / q[1][b] - 1
        g = q[2][a - 2:a + 1]; g = g[g > 0]; F[i, 3] = np.exp(np.log(g).mean()) if len(g) else np.nan
    _CL.clear(); gc.collect(); r = A.r1.to_numpy(); y = pd.DatetimeIndex(idx)[A.f.to_numpy()].year; ma_ = np.isfinite(F[:, 1]); kl = np.where(m8 <= 10.01, "szybki", np.where(m8 <= 40.01, "sredni", "wolny"))
    print(f"\n##### {nm}: wejsc {len(A)}, z danymi {ma_.mean():.0%}; z danymi sr {r[ma_].mean():+.2f}%, bez {r[~ma_].mean():+.2f}%")
    def tb(t_, g_, m_): print(f"\n{nm} {t_}"); print(pd.DataFrame(dict(g=g_, y=y, r=r))[m_].groupby(["g", "y"], observed=True).r.agg(["mean", "median", "size"]).unstack().round(2).to_string(), flush=True)
    for z, w in enumerate(("OI 15 min", "OI 1 h", "OI 4 h")): tb(w, pd.cut(F[:, z], [-9, -.1, -.05, -.02, 0, .03, 99]), np.isfinite(F[:, z]))
    tb("taker kupno/sprzedaz 15 min", pd.cut(F[:, 3], [0, .6, .8, 1, 1.25, 99]), np.isfinite(F[:, 3]))
    ok = np.where(y <= 2024, "23-24", "25-26"); og = np.where(F[:, 1] <= -.05, "OI -5%", np.where(F[:, 1] > 0, "OI rosnie", "posrodku")); print(f"\n{nm} szybkosc x OI 1 h"); print(pd.DataFrame(dict(k=kl, g=og, o=ok, r=r))[ma_].groupby(["k", "g", "o"]).r.agg(["mean", "median", "size"]).unstack().round(2).to_string(), flush=True)
    R = []; w0 = f"{nm} baza"
    def d_(w, P_): d = dodaj(R, w, P_); d["calmar"] = round(d["rocznie"] / abs(d["spadek"]), 2); return d
    d_(w0, A); sp, ro_ = F[:, 1] <= -.05, F[:, 1] > 0
    for w, x_ in {"OI -5% x1.5": np.where(sp, 1.5, 1.), "OI rosnie x0.5": np.where(ro_, .5, 1.), "x1.5 / x0.5": np.where(sp, 1.5, np.where(ro_, .5, 1.)), "taker <0.8 x1.5": np.where(F[:, 3] < .8, 1.5, 1.), "szybki i OI -5% x1.5": np.where(sp & (m8 <= 10.01), 1.5, 1.), "bez wejsc gdy OI rosnie": np.where(ro_, 0., 1.)}.items():
        g_ = lambda x: A.assign(sx=A.sx * x)[x > 0].reset_index(drop=True)
        d = d_(f"{nm} {w}", g_(x_)); K = []
        for _ in range(20): v = x_.copy(); v[ma_] = rng.permutation(x_[ma_]); K.append(bieg2("k", g_(v), pelny=False))
        d["zysk"] = f"{sum(d['rocznie'] > k['rocznie'] for k in K)}/20 (los {np.median([k['rocznie'] for k in K]):.0f})"; d["dd"] = f"{sum(d['spadek'] > k['spadek'] for k in K)}/20 (los {np.median([k['spadek'] for k in K]):.0f})"
    print(f"\n=== {nm} ==="); tab28(R, w0)
print(f"czas {time.time()-T28:.0f}s")
