#!/usr/bin/env python3
"""RUNDA 29 (28.12, z trzech analiz): A) plynna stawka zamiast skokow co 200; B) druga noga: proporcje przy tym samym budzecie, warunkowa, statystyka;
C) szybkosc w drobnych przedzialach + wzgledem wlasnej historii monety; D) trzymanie zalezne od szybkosci i od tempa odbicia; E) SHR/KRH w najgorszych
dniach DEV; F) dodatkowa ostroznosc: szybkosc przy gorszym wykonaniu. Progi z gory."""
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
def zegar(P_, m_, H):
    """pozycje z maska m_ zamykane po H godzinach (zamkniecie godziny), jesli dotad trwaly"""
    r1, r2, ex, f2 = P_.r1.to_numpy(float).copy(), P_.r2.to_numpy(float).copy(), P_.ex.to_numpy().copy(), P_.f2.to_numpy().copy()
    for i in np.flatnonzero(m_ & (ex - P_.f.to_numpy() > H)):
        j, g = int(P_.j.iat[i]), int(P_.f.iat[i] + H); w = c[g, j]
        if not np.isfinite(w): continue
        ex[i] = g; r1[i] = (w / P_.e1.iat[i] - 1) * 100 - KOSZT
        if f2[i] > g: f2[i] = -1
        if f2[i] >= 0: r2[i] = (w / P_.e2.iat[i] - 1) * 100 - KOSZT
    return P_.assign(r1=r1, r2=r2, ex=ex, f2=f2)
def tab(nm, g_, r, ok): print(f"\n{nm}"); print(pd.DataFrame(dict(g=g_, o=ok, r=r)).groupby(["g", "o"], observed=True).r.agg(["mean", "median", lambda v: (v > 0).mean(), "size"]).unstack().round(2).to_string().replace("<lambda_0>", "WR"), flush=True)
for nm, u in {"L61": UNIW["L61"], "top60": UNIW["top60"], "top150": UNI0 & (rank <= 150)}.items():
    A = zrob(u); _M5.clear(); C_ = cechy6(A); _CL.clear(); gc.collect(); r = A.r1.to_numpy(); f_, j_, e_ = A.f.to_numpy(), A.j.to_numpy(), A.ex.to_numpy(); ok = np.where(pd.DatetimeIndex(idx)[f_].year <= 2024, "23-24", "25-26"); m8 = C_.m8.to_numpy(); sz, wo = m8 <= 10.01, m8 > 40.01; R = []; w0 = f"{nm} baza"
    def d_(w, P_): d = dodaj(R, f"{nm} {w}", P_); d["calmar"] = round(d["rocznie"] / abs(d["spadek"]), 2); return d
    d_("baza", A)
    for kr in (100, 50, 10, 1): KROK = kr; d_(f"A stawka co {kr} USDT", A); KROK = KROK0
    dwie = A.f2.to_numpy() >= 0; w12 = np.where(dwie, (r + 2 * np.nan_to_num(A.r2.to_numpy())) / 3, r); print(f"{nm} B druga noga w {dwie.mean():.0%} wejsc; jedna noga sr {r[~dwie].mean():+.2f}%, dwie: 1. noga {r[dwie].mean():+.2f}%, 2. noga {A.r2.to_numpy()[dwie].mean():+.2f}%, razem {w12[dwie].mean():+.2f}%; udzial strat z dwunogich {np.where(w12 < 0, w12 * np.where(dwie, 3, 1), 0)[dwie].sum() / np.where(w12 < 0, w12 * np.where(dwie, 3, 1), 0).sum():.0%}")
    tab(f"{nm} B wynik 2. nogi wg szybkosci", np.where(sz, "szybki", np.where(wo, "wolny", "sredni"))[dwie], A.r2.to_numpy()[dwie], ok[dwie])
    for x1, w2 in ((3, 0), (2, .5), (1.5, 1), (1.2, 1.5), (.75, 3)): d_(f"B nogi 1:{w2} ten sam budzet", A.assign(sx=A.sx * x1, w2=w2) if w2 else A.assign(sx=A.sx * x1, f2=-1))
    d_("B bez 2. nogi", A.assign(f2=-1)); d_("B 2. noga tylko po szybkim", A.assign(f2=np.where(sz, A.f2, -1))); d_("B 2. noga nie po wolnym", A.assign(f2=np.where(wo, -1, A.f2))); d_("B 2. noga do 6 h", A.assign(f2=np.where(A.f2 - A.f <= 6, A.f2, -1)))
    tab(f"{nm} C minut od +8%", pd.cut(m8, [0, 5.01, 10.01, 20.01, 40.01, 120.01, 1439, 9999], labels=["a <=5", "b 5-10", "c 10-20", "d 20-40", "e 40-120", "f 120-1435", "g dluzej"]), r, ok)
    # szybkosc wzgledem wlasnej historii: spadek 1 h do limitu / najwiekszy spadek 1 h tej monety z 14 dni (swiece 1 h, do godziny przed)
    r1 = np.array([1 - A.e1.iat[i] / c[f_[i] - 1, j_[i]] for i in range(len(A))]); hi = np.array([np.nanpercentile(-(c[f_[i] - 336:f_[i] - 1, j_[i]] / c[f_[i] - 337:f_[i] - 2, j_[i]] - 1), 98) if f_[i] > 340 else np.nan for i in range(len(A))]); wz = r1 / hi
    tab(f"{nm} C spadek godziny wzgledem 2% najwiekszych w historii monety (14 dni)", pd.cut(wz, [-99, .5, 1, 2, 4, 999]), r, ok)
    for wn, x_ in {"C szybki x1.5": np.where(sz, 1.5, 1), "C wzgledem historii >2: x1.5": np.where(wz > 2, 1.5, 1), "C plynnie: 1.5 do 5 min, 1.25 do 20, 1": np.where(m8 <= 5.01, 1.5, np.where(m8 <= 20.01, 1.25, 1))}.items():
        x_ = x_.astype(float); d = d_(wn, A.assign(sx=A.sx * x_)); K = [bieg2("k", A.assign(sx=A.sx * rng.permutation(x_)), pelny=False) for _ in range(10)]; d["zysk"] = f"{sum(d['rocznie'] > k['rocznie'] for k in K)}/10 (los {np.median([k['rocznie'] for k in K]):.0f})"; d["dd"] = f"{sum(d['spadek'] > k['spadek'] for k in K)}/10"
    zl = lambda P_, k_: P_.assign(r1=P_.r1 - k_, r2=P_.r2 - k_); d_("F baza, koszt +0.5% na wejsciu", zl(A, .5)); d_("F szybki x1.5, koszt +1% na szybkich, +0.5% reszta", zl(A, np.where(sz, 1.0, .5)).assign(sx=A.sx * np.where(sz, 1.5, 1)))
    for H in (3, 6, 12, 24, 36): d_(f"D szybkie trzymane {H} h", zegar(A, sz, H))
    for H in (12, 24, 36): d_(f"D wolne trzymane {H} h", zegar(A, wo, H))
    mx = {k_: np.array([np.nanmax(np.r_[-1, h[f_[i] + 1:min(f_[i] + k_, e_[i]) + 1, j_[i]] / A.e1.iat[i] - 1]) for i in range(len(A))]) for k_ in (1, 4, 8)}
    for k_, pr in ((1, .04), (4, .03), (4, .06), (8, .05)):
        s_ = mx[k_] < pr; tab(f"{nm} D najwyzej +{pr:.0%} w pierwsze {k_} h", np.where(s_, "wolne odbicie", "szybkie odbicie"), r, ok); d_(f"D slabe odbicie (<{pr:.0%} w {k_} h) -> 24 h", zegar(A, s_, 24)); d_(f"D slabe odbicie (<{pr:.0%} w {k_} h) -> 12 h", zegar(A, s_, 12))
    print(f"\n=== {nm} ==="); tab28(R, w0)
    TX["DEV"] = A; REG = dict(prz=.10); W_, z_, _ = rowno(); dz = W_.assign(d=W_.ex // 24, p=W_.usd / np.maximum(z_[W_.f.to_numpy()], 1) * 100).pivot_table(index="d", columns="zr", values="p", aggfunc="sum").reindex(range(start // 24, n // 24)).fillna(0); rk_ = pd.DatetimeIndex(idx)[np.minimum(dz.index.to_numpy() * 24, n - 1)].year; zl_ = dz.DEV <= dz.DEV[dz.DEV < 0].quantile(.1) if (dz.DEV < 0).any() else dz.DEV < -9
    print(f"{nm} E najgorsze 10% stratnych dni DEV ({int(zl_.sum())}): DEV {dz.DEV[zl_].mean():.2f}% salda, " + ", ".join(f"{z} {dz[z][zl_].mean():+.2f} (zwykle {dz[z].mean():+.2f})" for z in dz if z != "DEV")); print("   korelacja dzienna z DEV:", dz.corr().DEV.round(2).to_dict(), "| wg lat SHR", {int(y): round(dz.SHR[zl_ & (rk_ == y)].mean(), 2) for y in sorted(set(rk_[zl_]))})
print(f"czas {time.time()-T28:.0f}s")
