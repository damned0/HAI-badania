#!/usr/bin/env python3
"""PREDKOSC SPADKU NA SZEROKIEJ LISCIE (28.12): czy z regula predkosci DEV moze grac na 197 monetach; takze 61 wszystko + reszta tylko szybkie. Regula ustalona PRZED przebiegiem, po egzaminie 2020-22: minut od ceny +8% nad limitem do dotkniecia:
<=10 szybkie, 10-40 srednie, >40 wolne. Wagi szybkie/srednie/wolne. Kontrola: te same wagi losowo (30x). Takze druga noga i SNP. Bez normalizacji = tak jak na zywo."""
exec(open("zbr_wsp29.py").read())
UNIW = {"L197": ZYWE & M197[None], "top150": UNI0 & (rank <= 150)}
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
for nm, u in UNIW.items():
    A = zrob(u); kl = KL(minuty(A)); rok = pd.DatetimeIndex(idx)[A.f.to_numpy()].year; R = []; w0 = f"{nm} baza"; ogon(dodaj(R, w0, A), w0, A)
    print(f"{nm}: udzial szybkie/srednie/wolne", np.bincount(kl, minlength=3) / len(kl)); print(pd.DataFrame(dict(k=kl, rok=rok, r=A.r1.to_numpy())).groupby(["k", "rok"]).r.agg(["mean", "size"]).unstack().round(2).to_string())
    for wg in ((1.5, 1, 0.5), (2, 1, 0.5), (1.5, 1, 1), (1, 1, 0.5), (1, 1, 0.25), (1, 1, 0), (2, 1, 0), (2, 2, 1), (3, 1.5, 0.5), (0.5, 1, 1.5)):
        x_ = np.array(wg, float)[kl]; Q = A.assign(sx=A.sx * x_); Q = Q[Q.sx > 0].reset_index(drop=True); w = f"{nm} wagi {'/'.join(map(str, wg))}"; d = ogon(dodaj(R, w, Q), w, Q); K = []
        for _ in range(30): y_ = rng.permutation(x_); q_ = A.assign(sx=A.sx * y_); q_ = q_[q_.sx > 0].reset_index(drop=True); k_ = bieg2("k", q_, pelny=False); K.append((k_["rocznie"], k_["spadek"]))
        K = np.array(K); d["zysk"] = f"{(d['rocznie'] > K[:, 0]).sum()}/30 (los {np.median(K[:, 0]):.0f})"; d["dd"] = f"{(d['spadek'] > K[:, 1]).sum()}/30 (los {np.median(K[:, 1]):.0f})"
    print(f"\n=== {nm} ==="); tab28(R, w0)
    snp = TX["SNP"].copy(); ks = KL(minuty(snp)); print("SNP wg predkosci:"); print(pd.DataFrame(dict(k=ks, okres=np.where(pd.DatetimeIndex(idx)[snp.f.to_numpy()].year <= 2024, "23-24", "25-26"), r=snp.r1.to_numpy())).groupby(["k", "okres"]).r.agg(["mean", "size"]).unstack().round(2).to_string(), flush=True)
print("\n=== MIESZANE: 61 duzych + male tylko szybkie ===")
P61, P197 = zrob(ZYWE & M61[None]), zrob(ZYWE & M197[None]); R = []; ogon(dodaj(R, "L61", P61), "L61", P61); ogon(dodaj(R, "L197", P197), "L197", P197)
k6, k9 = KL(minuty(P61)), KL(minuty(P197)); ma = ~M61[P197.j.to_numpy()]
for nz, w6, w9 in (("61 bez zmian + male szybkie x1", (1, 1, 1), (1, 0, 0)), ("61 bez zmian + male szybkie x0.5", (1, 1, 1), (.5, 0, 0)), ("61 bez zmian + male szybkie i srednie x1/0.5", (1, 1, 1), (1, .5, 0)), ("61 wagi 1.5/1/0.5 + male szybkie x1", (1.5, 1, .5), (1, 0, 0)), ("61 wagi 1.5/1/0.5 + male szybkie x1.5", (1.5, 1, .5), (1.5, 0, 0))):
    Q = pd.concat([P61.assign(sx=P61.sx * np.array(w6, float)[k6]), P197[ma].assign(sx=(P197.sx * np.array(w9, float)[k9])[ma])], ignore_index=True); Q = Q[Q.sx > 0].reset_index(drop=True); ogon(dodaj(R, nz, Q), nz, Q)
    Q2 = Q.assign(r1=Q.r1 - np.where(~M61[Q.j.to_numpy()], 1.0, 0), r2=Q.r2 - np.where(~M61[Q.j.to_numpy()], 1.0, 0)); ogon(dodaj(R, nz + ", male +1% kosztu", Q2), nz, Q2)
tab28(R, "L61")
OD_ = pd.Timestamp("2026-11-28 04:00"); I_ = pd.DatetimeIndex(idx); f0 = int(np.searchsorted(I_.asi8, pd.DatetimeIndex([OD_]).as_unit(I_.unit).asi8[0])); Q = pd.concat([P61, P197[ma & (k9 == 0)]], ignore_index=True); X = Q[Q.f >= f0]; print("grudzien, male szybkie:", len(X[~M61[X.j.to_numpy()]]), "sr", round(X[~M61[X.j.to_numpy()]].r1.mean(), 2)); Y = P197[ma & (k9 == 2)]; Y = Y[Y.f >= f0]; print("grudzien, male wolne:", len(Y), "sr", round(Y.r1.mean(), 2))
print(f"czas {time.time()-T28:.0f}s")
