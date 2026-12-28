#!/usr/bin/env python3
"""PREDKOSC SPADKU TAKZE DLA SNP (28.12): wagi 1.5/1/1 (DEV, najrowniejsza) i to samo na SNP, osobno i razem. Regula ustalona PRZED przebiegiem, po egzaminie 2020-22: minut od ceny +8% nad limitem do dotkniecia:
<=10 szybkie, 10-40 srednie, >40 wolne. Wagi szybkie/srednie/wolne. Kontrola: te same wagi losowo (30x). Takze druga noga i SNP. Bez normalizacji = tak jak na zywo."""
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

def minuty(P_): return cechy(P_)["minut od +8% do limitu"]
def ogon(d, w, P_):
    TX["DEV"] = P_; reset(); W_, z_, ro_, _ = portfel3(UBP, **POZ0); E = pd.Series(ro_, index=pd.DatetimeIndex(idx)).iloc[start:]; d["najg_tydz"] = round(E.resample("W").last().pct_change().min() * 100, 1); d["calmar"] = round(d["rocznie"] / abs(d["spadek"]), 2); return d
KO28 += ["calmar", "najg_tydz", "zysk", "dd"]; rng = np.random.default_rng(6); KL = lambda x: np.where(x <= 10.01, 0, np.where(x <= 40.01, 1, 2))
SNP0 = TX["SNP"].copy(); SNP0["sx"] = SNP0["sx"] if "sx" in SNP0 else 1.0; ks = KL(minuty(SNP0))
for nm, u in UNIW.items():
    A = zrob(u); kl = KL(minuty(A)); R = []; w0 = f"{nm} baza"; TX["SNP"] = SNP0; ogon(dodaj(R, w0, A), w0, A)
    for wd, ws in (((1.5, 1, 1), (1, 1, 1)), ((1, 1, 1), (1.5, 1, 1)), ((1, 1, 1), (2, 1, 1)), ((1, 1, 1), (3, 1, 1)), ((1, 1, 1), (1, 1, 0.5)), ((1, 1, 1), (1, 1, 0)), ((1, 1, 1), (2, 1, 0.5)), ((1.5, 1, 1), (1.5, 1, 1)), ((1.5, 1, 1), (2, 1, 1)), ((1.5, 1, 1), (2, 1, 0.5))):
        xd, xs = np.array(wd, float)[kl], np.array(ws, float)[ks]; f_ = lambda P_, x_: P_.assign(sx=P_.sx * x_)[x_ > 0].reset_index(drop=True)
        TX["SNP"] = f_(SNP0, xs); Q = f_(A, xd); w = f"{nm} DEV {'/'.join(map(str, wd))} SNP {'/'.join(map(str, ws))}"; d = ogon(dodaj(R, w, Q), w, Q); K = []
        for _ in range(20): TX["SNP"] = f_(SNP0, rng.permutation(xs)); k_ = bieg2("k", f_(A, rng.permutation(xd)), pelny=False); K.append((k_["rocznie"], k_["spadek"]))
        K = np.array(K); d["zysk"] = f"{(d['rocznie'] > K[:, 0]).sum()}/20 (los {np.median(K[:, 0]):.0f})"; d["dd"] = f"{(d['spadek'] > K[:, 1]).sum()}/20 (los {np.median(K[:, 1]):.0f})"; TX["SNP"] = SNP0
    print(f"\n=== {nm} ==="); tab28(R, w0)
print(f"czas {time.time()-T28:.0f}s")
