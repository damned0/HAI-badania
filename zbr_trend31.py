#!/usr/bin/env python3
"""TREND BTC/ETH: UDZIAL I SREDNIA + BLIZSZA 2. NOGA DEV, oba na 12 przesunieciach czasu (31.12). Caly wierny ZBR.
Przesuniecie k = poziomy DEV liczone k x 5 min po pelnej godzinie, a w trendzie doba konczy sie k x 2 h po polnocy UTC; k=0 to produkcja. Rozrzut miedzy k = miara przypadku.
Udzial trendu: "wierzch" = z wolnych pieniedzy, inne koszyki bez zmian; "z GL" = tyle samo mniej dla DEV. Jedna lista i jedna czesc (CZESC=trend|noga2) na zadanie."""
import os
exec(open("zbr_noga2blizej30.py").read().split("\nPOD = []")[0].split('"""', 2)[2])
nm, CZ = os.environ["LISTA"], os.environ["CZESC"]; u = {"L61": UNIW["L61"], "top60": UNIW["top60"], "top150": UNI0 & (rank <= 150)}[nm]
print("udzialy bazy:", UBP, "POZ0:", POZ0, "REZ:", REZ)
def gen_(x=1.0): ML["DEV"] = x; Z_, t_ = zrobt(u, dev_z); ML["DEV"] = 1.0; return utnij(Z_, t_).reset_index(drop=True)
def ostr(q): w_ = (q.f2 >= 0) & (q.f2 == q.ex); return q.assign(f2=np.where(w_, -1, q.f2), r2=np.where(w_, np.nan, q.r2))      # 2. noga w godzinie wyjscia = nie weszla
def trend31(sma, przes):
    """jak trend() w zbr_calosc.py, ale srednia sma dni i doba konczaca sie o godz. przes UTC"""
    R_ = []; dni_ = np.flatnonzero(pd.DatetimeIndex(idx).hour.to_numpy() == przes)
    for coin in ("BTCUSDT", "ETHUSDT"):
        j = kol.index(coin); z_ = c[dni_[1:] - 1, j]; s_ = pd.Series(z_).rolling(sma).mean().to_numpy(); tr = None      # z_[i] = zamkniecie doby konczacej sie w dni_[i+1]
        def zap(f, ex):
            e, wy = o[f, j], o[ex, j] if np.isfinite(o[ex, j]) else c[ex - 1, j]; R_.append(("TRD", j, f, -1, ex, e, np.nan, 0.0, wy, (wy / e - 1) * 100 - KOSZT - float(FRc[ex, j] - FRc[f, j]) * 100, np.nan))
        for g, a, b in zip(dni_[1:], z_, s_):
            if g < start: continue
            if a > b and tr is None: tr = g
            elif not a > b and tr is not None: zap(tr, g); tr = None
        if tr is not None: zap(tr, n - 1)
    return pd.DataFrame(R_, columns=["zr", "j", "f", "f2", "ex", "e1", "e2", "w2", "wyj", "r1", "r2"])
def bieg1(D_, T_=None, ub=None):
    global ZE, ZF, REG
    TX["SNP"], TX["DEV"] = SZ, D_; ZE = ZF = True; REG = dict(prz=0.10); reset()
    if T_ is not None: TX["TRD"] = T_
    try: W_, _, ro_, _ = portfel3(ub or UBP, **POZ0)
    finally:
        ZE = ZF = False
        for k_, v_ in TX0.items(): TX[k_] = v_
    E = pd.Series(ro_, index=pd.DatetimeIndex(idx)).iloc[start:]; lt = (E.index[-1] - E.index[0]).days / 365.25; y = E.groupby(E.index.year).last(); y = (y / y.shift().fillna(START) - 1) * 100; t_ = W_[W_.zr == "TRD"]
    return dict(rok=((E.iloc[-1] / START) ** (1 / lt) - 1) * 100, sp=(E / E.cummax() - 1).min() * 100, TRD=t_.usd.sum(), ile=len(t_), nDEV=(W_.zr == "DEV").sum(), **{f"r{a}": y.get(a, np.nan) for a in (2023, 2024, 2025, 2026)})
Z0 = gen_(); T0_ = trend31(50, 0); W0_ = TX0["TRD"]
print(f"trend: moj {len(T0_)}, wzor {len(W0_)}"); assert len(T0_) == len(W0_) and (T0_.f.to_numpy() == W0_.f.to_numpy()).all() and (T0_.ex.to_numpy() == W0_.ex.to_numpy()).all() and np.allclose(T0_.r1.to_numpy(float), W0_.r1.to_numpy(float), atol=1e-6), "trend nie odtwarza produkcji"
b0 = bieg1(Z0); WZ = {"L61": 64.4, "top60": 64.5, "top150": 73.3}[nm]; print(f"\n##### {nm} {CZ}: baza {b0['rok']:.1f} / {b0['sp']:.1f} (wzor {WZ})", flush=True); assert abs(b0["rok"] - WZ) < .15, "baza nie odtworzona"
if CZ == "trend":
    WAR = {"TERAZ 20% sr. 50": (50, UBP), "bez trendu": (50, dict(UBP, TRD=0.0))}
    for s in (30, 40, 50, 60):
        for x in (.2, .3, .4):
            if (s, x) != (50, .2): WAR[f"{x:.0%} sr. {s} wierzch"] = (s, dict(UBP, TRD=x))
            if x > .2 and s in (40, 50): WAR[f"{x:.0%} sr. {s} z GL"] = (s, dict(UBP, TRD=x, DEV=UBP["DEV"] - (x - .2)))
    print("\nSAM TREND (wynik % na wejscie, przesuniecie 0):"); rt = lambda q: pd.DatetimeIndex(np.asarray(idx)[q.f.to_numpy(int)]).year.to_numpy()
    for s in (30, 40, 50, 60): q = trend31(s, 0); print(f"  srednia {s}: {len(q)} wejsc, na plusie {(q.r1 > 0).mean():.0%}, suma {q.r1.sum():+.0f}", {int(a): round(q.r1[rt(q) == a].sum()) for a in np.unique(rt(q))}, f"w pozycji {(q.ex - q.f).sum() / (2 * (n - start)):.0%} czasu")
else: WAR = {"TERAZ x1": (1.0, 0), "blizej x0,75": (.75, 0), "blizej x0,5": (.5, 0), "TERAZ ostroznie": (1.0, 1), "x0,75 ostroznie": (.75, 1), "x0,5 ostroznie": (.5, 1)}
def zestaw(k, dv):
    if CZ == "trend": Z_ = dv[1.0]; return {w: bieg1(Z_, trend31(s, 2 * k), ub) for w, (s, ub) in WAR.items()}
    return {w: bieg1(ostr(dv[x]) if o_ else dv[x]) for w, (x, o_) in WAR.items()}
gr = np.flatnonzero(u.any(0)); ORG = (o, h, l, c, roz, rp, RP, ms_h); WY_ = {}
def pelna(x, wz): q = np.full_like(wz, np.nan); q[:, gr] = x; return q
ms_0 = ms_h.copy(); XS = (1.0,) if CZ == "trend" else (1.0, .75, .5)
for GRP in ((0, 1, 2), (3, 4, 5), (6, 7, 8), (9, 10, 11)):
    HH, LL, CC = ({k: np.full((n, len(gr)), np.nan, np.float32) for k in GRP} for _ in range(3))
    for a, jj in enumerate(gr):
        s = kol[jj]; p_ = pliki.get(s[:-4] if s.endswith("USDT") else s)
        if p_ is None: continue
        q = pd.read_parquet(p_, columns=["ms", "high", "low", "close"]); i = ((q.ms.to_numpy().astype(np.int64) - ms_0[0]) // 300_000); ok = (i >= 0) & (i < n * 12 + 12); G5 = np.full((3, n * 12 + 12), np.nan, np.float32)
        for z, k in enumerate(("high", "low", "close")): G5[z, i[ok]] = q[k].to_numpy(np.float32)[ok]
        for k in GRP: b_ = G5[:, k:k + n * 12].reshape(3, n, 12); HH[k][:, a] = np.fmax.reduce(b_[0], 1); LL[k][:, a] = np.fmin.reduce(b_[1], 1); CC[k][:, a] = b_[2][:, -1]
    for k in GRP:
        h, l, c = pelna(HH[k], ORG[1]), pelna(LL[k], ORG[2]), pelna(CC[k], ORG[3]); o = np.vstack([c[:1] * np.nan, c[:-1]]); roz = (pd.DataFrame(h).rolling(14, min_periods=14).max() - pd.DataFrame(l).rolling(14, min_periods=14).min()).to_numpy(); rp = roz / c; RP = rp * 100; ms_h = ORG[7] + k * 300_000; _G0.clear()
        dv = {x: gen_(x) for x in XS}; _M5.clear(); gc.collect()
        o, h, l, c, roz, rp, RP, ms_h = ORG; WY_[k] = zestaw(k, dv); print(f"  k={k}: baza {list(WY_[k].values())[0]['rok']:.1f} ({time.time()-T28:.0f}s)", flush=True)
    del HH, LL, CC; gc.collect()
print(f"\n{nm} {CZ}: MEDIANA 12 PRZESUNIEC (rozrzut) | wobec obecnego: mediana roznic, ile z 12 lepszych, ile z 12 z mniejszym spadkiem | lata 23 24 25 26"); K_ = sorted(WY_); T_ = {w: pd.DataFrame([WY_[k][w] for k in K_]) for w in WAR}
for w, D_ in T_.items():
    B_ = T_["TERAZ ostroznie" if "ostro" in w else next(iter(WAR))]; q = D_.median(); y_ = [(D_[f"r{a}"] - B_[f"r{a}"]).median() for a in (2023, 2024, 2025, 2026)]
    print(f"  {w:24s} {q.rok:6.1f} ({D_.rok.min():.0f}..{D_.rok.max():.0f}) / {q.sp:6.1f} (najg {D_.sp.min():.1f}) | {(D_.rok - B_.rok).median():+5.1f}, {(D_.rok > B_.rok).sum()}/12, {(D_.sp > B_.sp).sum()}/12 | {q.r2023:.0f} {q.r2024:.0f} {q.r2025:.0f} {q.r2026:.0f} | roznice {' '.join(f'{v:+.0f}' for v in y_)} | trend {q.TRD:.0f} USDT w {q.ile:.0f}, DEV wejsc {q.nDEV:.0f}")
pd.concat([D_.assign(wariant=w, k=K_) for w, D_ in T_.items()]).to_csv(f"zbr_trend31_{nm}_{CZ}.csv", index=False)
print(f"czas {time.time()-T28:.0f}s")
