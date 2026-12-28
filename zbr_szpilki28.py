#!/usr/bin/env python3
"""SZPILKI I FALSZYWE ODBICIE (28.12, pomysly uzytkowniczki). 1) glebokosc/szybkosc spadku przed wypelnieniem DEV (5m, tylko dane do chwili
dotkniecia) jako waga stawki: progi i kierunek z 2023-24, sprawdzenie 2025-26, kontrola losowa. 2) wyjscie po falszywym odbiciu: cena byla >= +a%,
a potem zamkniecie godziny <= +b% od wejscia -> wyjscie."""
exec(open("zbr_wsp29.py").read())
_CL = {}
def zamk5(j):
    if j not in _CL:
        s = kol[j]; p_ = pliki.get(s[:-4] if s.endswith("USDT") else s); q = None if p_ is None else pd.read_parquet(p_, columns=["ms", "high", "low", "close"])
        _CL[j] = None if q is None else tuple([q.ms.to_numpy().astype(np.int64)] + [q[x].to_numpy(float) for x in ("high", "low", "close")])
    return _CL[j]
def cechy(P_):
    N_ = ("spadek 15 min / rozstep", "spadek 1 h / rozstep", "spadek 4 h / rozstep", "minut od +8% do limitu", "udzial ostatnich 15 min w spadku 4 h", "glebokosc limitu / rozstep"); F_ = {x: np.full(len(P_), np.nan) for x in N_}
    for i, (j, f, l1_) in enumerate(zip(P_.j.to_numpy(), P_.f.to_numpy(), P_.e1.to_numpy())):
        q = zamk5(int(j)); ro_ = roz[max(f - 1, 0), j] / c[max(f - 1, 0), j]
        if q is None or not ro_ > 0: continue
        a, e = np.searchsorted(q[0], ms_h[f]), np.searchsorted(q[0], ms_h[f] + 3600_000); t_ = np.flatnonzero(q[2][a:e] <= l1_)
        if not len(t_) or a + t_[0] < 60: continue
        k = a + int(t_[0]); s_ = lambda w: 1 - l1_ / q[3][k - w]              # spadek od zamkniecia w swiec 5m wczesniej do limitu
        mx = q[1][k - 48:k].max(); d4 = 1 - l1_ / mx; d15 = s_(3); w8 = np.flatnonzero(q[3][max(k - 288, 0):k] >= l1_ * 1.08)
        for x, y in zip(N_, (d15 / ro_, s_(12) / ro_, d4 / ro_, 5.0 * (min(k, 288) - w8[-1]) if len(w8) else 1440.0, d15 / d4 if d4 > 0.01 else np.nan, max(0.14, 1.5 * ro_) / ro_)): F_[x][i] = y
    return F_
def falszywe(P_, a_, b_, od=0):
    r1, r2, ex, f2 = P_.r1.to_numpy(float).copy(), P_.r2.to_numpy(float).copy(), P_.ex.to_numpy().copy(), P_.f2.to_numpy().copy(); ile = 0
    for i, (j, f, e_, l1_, l2_) in enumerate(zip(P_.j.to_numpy(), P_.f.to_numpy(), P_.ex.to_numpy(), P_.e1.to_numpy(), P_.e2.to_numpy())):
        if e_ <= f + 1: continue
        hi = h[f:e_ + 1, j].astype(float).copy(); hi[0] = g0max(j, f, l1_); cc = c[f:e_ + 1, j]; mx = np.fmax.accumulate(hi)
        t_ = np.flatnonzero((np.r_[0, mx[:-1]] >= l1_ * (1 + a_)) & (cc <= l1_ * (1 + b_)) & (np.arange(len(cc)) >= od))
        if not len(t_) or f + t_[0] >= e_: continue
        g = f + int(t_[0]); w_ = c[g, j]; ile += 1; ex[i] = g; r1[i] = (w_ / l1_ - 1) * 100 - KOSZT
        if f2[i] >= 0: r2[i] = (w_ / l2_ - 1) * 100 - KOSZT
        if f2[i] > g: f2[i] = -1
    return P_.assign(r1=r1, r2=r2, ex=ex, f2=f2), ile
rng = np.random.default_rng(4)
for nm, u in UNIW.items():
    A = zrob(u); w0 = f"{nm} baza"; rok = pd.DatetimeIndex(idx)[A.f.to_numpy()].year; R = []; dodaj(R, w0, A); F_ = cechy(A); KON = []
    for fn, x in F_.items():
        ok = np.isfinite(x); q_ = np.unique(np.nanquantile(x[(rok <= 2024) & ok], [.2, .4, .6, .8])); b_ = np.where(ok, np.digitize(x, q_), -1); T_ = pd.DataFrame(dict(b=b_, o=np.where(rok <= 2024, "ucz", "spr"), r=A.r1.to_numpy()))
        print(f"{nm} | {fn}: progi {q_.round(3)}, zgodnosc rang ucz {T_[(T_.o == 'ucz') & ok].b.corr(T_[(T_.o == 'ucz') & ok].r):+.3f} spr {T_[(T_.o == 'spr') & ok].b.corr(T_[(T_.o == 'spr') & ok].r):+.3f}"); print(T_.groupby(["b", "o"]).r.agg(["mean", "median", "min", "size"]).unstack().round(2).to_string())
        sr = T_[(T_.o == "ucz") & (T_.b >= 0)].groupby("b").r.mean().sort_values(); w_ = np.where(b_ == sr.index[0], 0.5, np.where(b_ == sr.index[-1], 1.5, 1.0)); w_ = w_ / w_.mean()
        d = dodaj(R, f"{nm} waga: {fn}", A.assign(sx=A.sx * w_)); K = np.array([[k_["rocznie"], k_["spadek"]] for k_ in (dodaj([], "k", A.assign(sx=A.sx * rng.permutation(w_)), pelny=False) for _ in range(12))])
        KON.append(f"{fn}: zysk lepszy niz losowe {(d['rocznie'] > K[:, 0]).sum()}/12, spadek {(d['spadek'] > K[:, 1]).sum()}/12")
    print(f"\\n=== {nm}: SZPILKA JAKO WAGA ==="); tab28(R, w0); print("\\n".join(KON), flush=True)
    R = []; dodaj(R, w0, A)
    for a_ in (0.05, 0.08, 0.12, 0.20):
        for b_ in (0.04, 0.0, -0.05):
            if b_ < a_: Q, n_ = falszywe(A, a_, b_); dodaj(R, f"{nm} bylo +{a_:.0%}, wyjscie przy {b_:+.0%} ({n_})", Q)
    print(f"\\n=== {nm}: FALSZYWE ODBICIE ==="); tab28(R, w0)
print(f"czas {time.time()-T28:.0f}s")
