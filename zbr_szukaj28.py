#!/usr/bin/env python3
"""SZUKANIE 28.12: 1) jak daleko awaryjny stop na gieldzie (zeby nie psul DEV/SNP); 2) short zalezny od sily bessy; 3) funding i obrot przed wejsciem DEV:
mniejsza stawka w kubelku najgorszym w 2023-24, sprawdzenie 2025-26, kontrola losowa."""
exec(open("zbr_wsp29.py").read())
def stop(P_, X):
    r1, r2, ex = P_.r1.to_numpy(float).copy(), P_.r2.to_numpy(float).copy(), P_.ex.to_numpy().copy(); n_ = 0
    for i, (j, f, f2, e_, a, b) in enumerate(zip(P_.j, P_.f, P_.f2, P_.ex, P_.e1, P_.e2)):
        s_ = a * (1 - X); t_ = np.flatnonzero(l[f:e_ + 1, j] <= s_)
        if not len(t_): continue
        n_ += 1; g = f + int(t_[0]); w_ = s_ * 0.98; ex[i] = g; r1[i] = (w_ / a - 1) * 100 - KOSZT                 # 2% poslizgu przy stopie
        if f2 >= 0: r2[i] = (w_ / b - 1) * 100 - KOSZT
    return P_.assign(r1=r1, r2=r2, ex=ex, f2=np.where((P_.f2 >= 0) & (P_.f2 > ex), -1, P_.f2)), n_
with np.errstate(all="ignore"):
    sma = pd.DataFrame(c).rolling(720, min_periods=500).mean().to_numpy(); dol = pd.DataFrame(l).rolling(168, min_periods=100).min().shift(1).to_numpy()
    U_ = UNI0 & np.isfinite(c); POD = np.nansum((c < sma) & U_, 1) / np.maximum(U_.sum(1), 1); PDOL = np.nansum((c <= dol * 1.02) & U_, 1) / np.maximum(U_.sum(1), 1)
    assert np.shape(v) == np.shape(c), np.shape(v); ob24 = pd.DataFrame(v).rolling(24, min_periods=20).sum().to_numpy(); ob30 = pd.DataFrame(v).rolling(720, min_periods=500).sum().to_numpy() / 30; OBW = ob24 / ob30
SH0 = TX["NOWY"].copy(); SH0["sx"] = SH0["sx"] if "sx" in SH0 else 1.0; rng = np.random.default_rng(3); gs = np.maximum(SH0.f.to_numpy() - 1, 0)
print("short: wynik wg sily bessy (przed wejsciem)")
for nm, S_ in (("udzial monet pod srednia 30 dni", POD), ("udzial monet przy dolku 7 dni", PDOL)):
    x_ = S_[gs]; q_ = np.quantile(x_[pd.DatetimeIndex(idx)[gs].year <= 2024], [.33, .67]); b_ = np.digitize(x_, q_)
    print(nm, q_.round(3)); print(pd.DataFrame(dict(b=b_, rok=pd.DatetimeIndex(idx)[gs].year, r=SH0.r1.to_numpy())).groupby(["b", "rok"]).r.agg(["mean", "size"]).unstack().round(2).to_string())
for nm, u in UNIW.items():
    A = zrob(u); R = []; w0 = f"{nm} baza"; dodaj(R, w0, A); snp = TX["SNP"].copy()
    for X in (0.2, 0.3, 0.4, 0.5, 0.6, 0.7):
        Q, a_ = stop(A, X); TX["SNP"], b_ = stop(snp, X); dodaj(R, f"{nm} stop awaryjny -{X:.0%} (DEV {a_}, SNP {b_})", Q); TX["SNP"] = snp
    print(f"\n=== {nm}: AWARYJNY STOP ==="); tab28(R, w0)
    R = []; dodaj(R, w0, A)
    for sn, S_ in (("pod sr. 30d", POD), ("przy dolku 7d", PDOL)):
        x_ = S_[gs]; ex_ = pd.Series(S_).expanding(2000).median().to_numpy()[gs]; w_ = np.clip(x_ / np.maximum(ex_, 1e-6), 0.5, 1.5)
        for on, y_ in (("wiecej w silnej bessie", w_), ("mniej w silnej bessie", 2.0 - w_)):
            TX["NOWY"] = SH0.assign(sx=y_ / y_.mean()); d = dodaj(R, f"{nm} short {on} ({sn})", A); K = []
            for i in range(10): TX["NOWY"] = SH0.assign(sx=rng.permutation(y_) / y_.mean()); k_ = dodaj([], "k", A, pelny=False); K.append((k_["rocznie"], k_["spadek"]))
            K = np.array(K); print(f"     kontrola: lepiej niz losowe zysk {(d['rocznie'] > K[:, 0]).sum()}/10, spadek {(d['spadek'] > K[:, 1]).sum()}/10")
    TX["NOWY"] = SH0; print(f"\n=== {nm}: SHORT DYNAMICZNY ==="); tab28(R, w0)
    g_, j_ = np.maximum(A.f.to_numpy() - 1, 0), A.j.to_numpy(); rok = pd.DatetimeIndex(idx)[A.f.to_numpy()].year; R = []; dodaj(R, w0, A)
    for fn, F_ in (("funding 24h", (FRc[g_, j_] - FRc[np.maximum(g_ - 24, 0), j_]) * 100), ("funding 7d", (FRc[g_, j_] - FRc[np.maximum(g_ - 168, 0), j_]) * 100), ("obrot 24h/30d", OBW[g_, j_])):
        q_ = np.nanquantile(F_[rok <= 2024], [.2, .4, .6, .8]); b_ = np.digitize(F_, q_); T_ = pd.DataFrame(dict(b=b_, o=np.where(rok <= 2024, "ucz", "spr"), r=A.r1.to_numpy()))
        print(f"{nm} DEV wg {fn}, progi {q_.round(4)}"); print(T_.groupby(["b", "o"]).r.agg(["mean", "median", "min", "size"]).unstack().round(2).to_string())
        zl = T_[T_.o == "ucz"].groupby("b").r.mean().idxmin(); x_ = np.where(b_ == zl, 0.5, 1.0); d = dodaj(R, f"{nm} polowa stawki, {fn} kubelek {zl}", A.assign(sx=A.sx * x_)); K = [dodaj([], "k", A.assign(sx=A.sx * rng.permutation(x_)), pelny=False)["rocznie"] for _ in range(10)]; print(f"     lepiej niz losowe {sum(d['rocznie'] > k_ for k_ in K)}/10")
    print(f"\n=== {nm}: FUNDING I OBROT ==="); tab28(R, w0)
print(f"czas {time.time()-T28:.0f}s")
