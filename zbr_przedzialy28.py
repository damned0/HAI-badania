#!/usr/bin/env python3
"""PRZEDZIALY I HISTORIA MONETY (28.12). 1) przedzial 90% rocznego zysku i spadku (bootstrap blokow 1 mies. i 3 mies.) dla bazy; 2) czy poprzednie wyniki
monety w DEV mowia cos o nastepnym wejsciu; 3) tryb krachu wg BTC: spadek >=5% w 1 h -> bez DEV i SNP przez 2 h / 24 h."""
exec(open("zbr_wsp29.py").read())
_wej0 = _wej; BL = {}
def _wej(zr, j, u1, saldo, otw, g):
    if BL and zr in ("DEV", "SNP") and BL["m"][max(g - 1, 0)]: return 0.0
    return _wej0(zr, j, u1, saldo, otw, g)
b1 = np.r_[np.nan, c[1:, jb] / c[:-1, jb] - 1]; KB = b1 <= -0.05; print("godzin BTC <= -5%/h:", int(KB[start:].sum())); rng = np.random.default_rng(12)
for nm, u in UNIW.items():
    A = zrob(u); R = []; w0 = f"{nm} baza"; dodaj(R, w0, A); TX["DEV"] = A; W_, z_, ro_ = rowno(); E = pd.Series(ro_, index=pd.DatetimeIndex(idx)).iloc[start:]; dz = np.log(E.resample("D").last()).diff().dropna().to_numpy()
    for bl in (30, 90):
        nb = int(np.ceil(len(dz) / bl)); Y = []; D_ = []
        for _ in range(5000): s_ = rng.integers(0, len(dz) - bl, nb); q = np.concatenate([dz[a:a + bl] for a in s_])[:len(dz)]; k_ = np.cumsum(q); Y.append(np.exp(q.mean() * 365.25) - 1); D_.append((np.exp(k_ - np.maximum.accumulate(k_)) - 1).min())
        print(f"{nm} bloki {bl} dni: zysk roczny 5/50/95%: {np.percentile(Y, [5, 50, 95]).round(3) * 100}; spadek 5/50/95%: {np.percentile(D_, [5, 50, 95]).round(3) * 100}")
    rok = [E[E.index[0] + pd.Timedelta(days=x):E.index[0] + pd.Timedelta(days=x + 365)] for x in range(0, (E.index[-1] - E.index[0]).days - 365, 30)]; q = [x.iloc[-1] / x.iloc[0] - 1 for x in rok]; print(f"{nm} dowolne 12 miesiecy z rzedu: najgorsze {min(q):.0%}, srodkowe {np.median(q):.0%}, najlepsze {max(q):.0%}")
    m1 = [E[E.index[0] + pd.Timedelta(days=x):E.index[0] + pd.Timedelta(days=x + 30)] for x in range(0, (E.index[-1] - E.index[0]).days - 30, 5)]; q = np.array([x.iloc[-1] / x.iloc[0] - 1 for x in m1]); print(f"{nm} dowolne 30 dni: {(q < 0.016).mean():.0%} okresow gorszych niz +1,6%, {(q < 0).mean():.0%} na minusie")
    X = A.sort_values("f").reset_index(drop=True); hi, su, dn = {}, [], []
    for j, f, e_, r_ in zip(X.j, X.f, X.ex, X.r1):
        L_ = [r for e, r, _ in hi.get(j, []) if e < f]; su.append(np.mean(L_[-5:]) if len(L_) >= 2 else np.nan); dn.append((f - hi[j][0][2]) / 24 if j in hi else np.nan); hi.setdefault(j, []).append((e_, r_, f))
    X["okres"] = np.where(pd.DatetimeIndex(idx)[X.f.to_numpy()].year <= 2024, "23-24", "25-26"); X["hist"] = pd.cut(pd.Series(su), [-999, 0, 6, 999], labels=["poprzednie na minus", "0-6%", ">6%"]).astype(str); X["dni"] = pd.cut(pd.Series(dn), [-1, 30, 180, 9999], labels=["<30 dni", "30-180", ">180"]).astype(str)
    for k_ in ("hist", "dni"): print(f"{nm} wg {k_}"); print(X.groupby([k_, "okres"]).r1.agg(["mean", "min", "size"]).unstack().round(2).to_string())
    for h_ in (2, 24): BL["m"] = pd.Series(KB.astype(float)).rolling(h_, min_periods=1).max().to_numpy() > 0; dodaj(R, f"{nm} BTC -5%/h -> {h_} h bez DEV i SNP", A); BL.clear()
    print(f"=== {nm} ==="); tab28(R, w0)
print(f"czas {time.time()-T28:.0f}s")
