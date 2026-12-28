#!/usr/bin/env python3
"""MALE MONETY TYLKO NA SZYBKICH SPADKACH, BEZ BLEDU PRZETRWANIA (28.12). Baza = top60 wg obrotu z tamtej chwili (i L61). Dokladamy wejscia z miejsc 61-150 / 61-200
(w tamtej chwili) tylko gdy spadek od +8% do limitu trwal <=10 min (glowna regula, z gory) lub <=5 min; stawka x0,5 (glowna) i x1. Koszt malych +0/+1/+2%.
Kontrola: tyle samo LOSOWYCH wejsc z malych (dowolna szybkosc), 20x. Osobno: 2. noga do 6 h."""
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
T60 = zrob(UNIW["top60"]); _M5.clear(); gc.collect()
rok = lambda P_: pd.DatetimeIndex(idx)[P_.f.to_numpy()].year
for nm, (u0, BA, Nm) in {"top60 + 61-150": (UNIW["top60"], T60, 150), "top60 + 61-200": (UNIW["top60"], T60, 200)}.items():
    S_ = zrob(UNI0 & (rank <= Nm)); _M5.clear(); gc.collect(); ma = ~u0[np.maximum(S_.f.to_numpy() - 1, 0), S_.j.to_numpy()]; S_ = S_[ma].reset_index(drop=True)
    m8 = cechy6(S_).m8.to_numpy(); _CL.clear(); gc.collect(); print(f"\n{nm}: malych wejsc {len(S_)}, szybkich {np.sum(m8 <= 10.01)}, do 5 min {np.sum(m8 <= 5.01)}")
    print(pd.DataFrame(dict(g=np.where(m8 <= 5.01, "a <=5", np.where(m8 <= 10.01, "b 5-10", np.where(m8 <= 40.01, "c 10-40", "d >40"))), y=rok(S_), r=S_.r1.to_numpy())).groupby(["g", "y"]).r.agg(["mean", "median", "size"]).unstack().round(2).to_string(), flush=True)
    R = []; w0 = f"{nm} baza"
    def d_(w, P_, peln=True): d = dodaj(R, f"{nm} {w}", P_); d["calmar"] = round(d["rocznie"] / abs(d["spadek"]), 2); return d
    d_("baza", BA); zl = lambda P_, k_: P_.assign(r1=P_.r1 - k_, r2=P_.r2 - k_)
    laj = lambda Q, x, k_: pd.concat([BA, zl(Q, k_).assign(sx=Q.sx * x)], ignore_index=True)
    for pr in (10.01, 5.01):
        Q = S_[m8 <= pr].reset_index(drop=True)
        for x in (.5, 1.0):
            for k_ in (0, 1, 2):
                d = d_(f"male <= {pr:.0f} min x{x} koszt +{k_}%", laj(Q, x, k_))
                if k_ == 1:
                    K = [bieg2("k", laj(S_.iloc[np.sort(rng.choice(len(S_), len(Q), replace=False))].reset_index(drop=True), x, k_), pelny=False) for _ in range(20)]
                    d["zysk"] = f"{sum(d['rocznie'] > k['rocznie'] for k in K)}/20 (los {np.median([k['rocznie'] for k in K]):.0f})"; d["dd"] = f"{sum(d['spadek'] > k['spadek'] for k in K)}/20 (los {np.median([k['spadek'] for k in K]):.0f})"
    d_("wszystkie male x0.5 koszt +1%", laj(S_, .5, 1)); Q = S_[m8 <= 10.01].reset_index(drop=True)
    n6 = lambda P_: P_.assign(f2=np.where(P_.f2 - P_.f <= 6, P_.f2, -1)); d_("2. noga do 6 h", n6(BA)); d_("2. noga do 6 h + male <= 10 min x0.5 koszt +1%", n6(laj(Q, .5, 1)))
    print(f"\n=== {nm} ==="); tab28(R, w0)
print(f"czas {time.time()-T28:.0f}s")
