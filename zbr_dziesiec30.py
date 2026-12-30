#!/usr/bin/env python3
"""DZIESIEC HIPOTEZ (30.12), punkty 2-8 i 10. Cechy tylko z danych sprzed decyzji (5m), kierunek i prog z 2023-24, egzamin 2025-26, kontrola losowa. 1. zakup: faza spadku, fale, aktywnosc przed ruchem, historia monety. 2. zakup: co dzialo sie miedzy nogami. Potem: slabe odbicie po zakupie, paczki wejsc."""
exec(open("zbr_ranking30.py").read().split("\nCE = [")[0].split('"""', 2)[2])
w_ = ((Z.f2 >= 0) & (Z.f2 == Z.ex)).to_numpy(); Z["r2"] = Z.r2.astype(float); Z.loc[w_, "f2"] = -1; Z.loc[w_, "r2"] = np.nan; Z["zysk"] = (Z.r1 + 2 * Z.r2.fillna(0)) / 3; b = run("BAZA", Z); wyp("BAZA OSTROZNA", b)
zy, r2, f2, ex = Z.zysk.to_numpy(float), Z.r2.to_numpy(float), Z.f2.to_numpy(int), Z.ex.to_numpy(int); e1, e2, wyj = Z.e1.to_numpy(float), Z.e2.to_numpy(float), Z.wyj.to_numpy(float); bl = f // 72; N_ = len(Z); X = {k: np.full(N_, np.nan) for k in ("min od szczytu 24h", "liczba fal (odbicia 3%)", "min od poprzedniego dolka", "obrot dobe przed szczytem / 7 dni", "obrot 1h przed zakupem / doba", "udzial odrobionych spadkow", "liczba dawnych spadkow")}
X2 = {k: np.full(N_, np.nan) for k in ("min miedzy zakupami", "najwieksze odbicie miedzy %", "udzial czasu pod 1. zakupem %", "spadek ostatnie 30 min %", "BTC miedzy zakupami %", "alty miedzy zakupami %")}
TS = (3, 6, 12, 24); OB = {T: np.full(N_, np.nan) for T in TS}; CT = {T: np.full(N_, np.nan) for T in TS}
def wczytaj(jj):
    s = kol[jj]; p_ = pliki.get(s[:-4] if s.endswith("USDT") else s); q = pd.read_parquet(p_, columns=["ms", "high", "low", "close", "qvol"]); return q.ms.to_numpy().astype(np.int64), *(q[k].to_numpy(float) for k in ("high", "low", "close", "qvol"))
def spadki(jj):
    """dawne spadki >=14% od szczytu 24 h (co najmniej 72 h odstepu): godzina i czy w 168 h wrocila cena sprzed spadku"""
    x = c[:, jj].astype(float); mx = pd.Series(h[:, jj].astype(float)).rolling(24, min_periods=12).max().to_numpy(); g = np.flatnonzero(x <= .86 * mx); W_, nast = [], -1
    for a in g:
        if a < nast: continue
        W_.append((a, bool(np.nanmax(np.r_[h[a + 1:a + 169, jj], -1.]) >= mx[a]))); nast = a + 72
    return W_
mb = wczytaj(jb)
def btc(ms): k = np.searchsorted(mb[0], ms, "right") - 1; return mb[3][k]
def fale(cl):
    """ile razy cena odbila >=3% od biezacego dolka, a potem zeszla nizej"""
    mn, w, od = np.inf, 0, False
    for x in cl:
        if x < mn: w += od; od = False; mn = x
        elif x >= mn * 1.03: od = True
    return w + od
for jj in np.unique(j):
    q = wczytaj(jj); sp = spadki(jj)
    for i in np.flatnonzero(j == jj):
        a, z = np.searchsorted(q[0], ms_h[f[i]]), np.searchsorted(q[0], ms_h[f[i]] + 3600_000); t_ = np.flatnonzero(q[2][a:z] <= e1[i])
        if not len(t_): continue
        k = a + int(t_[0])
        if k < 2400: continue
        p0 = k - 288 + int(np.argmax(q[1][k - 288:k])); X["min od szczytu 24h"][i] = 5 * (k - p0); X["liczba fal (odbicia 3%)"][i] = fale(q[3][p0:k]) if k > p0 else 0; X["min od poprzedniego dolka"][i] = 5 * (k - (p0 + int(np.argmin(q[2][p0:k]))))
        X["obrot dobe przed szczytem / 7 dni"][i] = q[4][max(p0 - 288, 0):p0].mean() / max(q[4][max(p0 - 2016, 0):p0].mean(), 1e-9); X["obrot 1h przed zakupem / doba"][i] = q[4][k - 12:k].mean() / max(q[4][k - 288:k].mean(), 1e-9)
        s_ = [w for a_, w in sp if a_ + 169 < f[i]]; X["liczba dawnych spadkow"][i] = len(s_)
        if len(s_) >= 3: X["udzial odrobionych spadkow"][i] = np.mean(s_)
        for T in TS:
            kk = min(k + 12 * T, len(q[0]) - 1)
            if kk > k + 1 and ms_h[f[i]] + T * 3600_000 < ms_h[min(ex[i], n - 1)]: OB[T][i] = (q[1][k + 1:kk + 1].max() / e1[i] - 1) * 100; CT[T][i] = q[3][kk]
        if f2[i] >= 0:
            a, z = max(np.searchsorted(q[0], ms_h[f2[i]]), k), np.searchsorted(q[0], ms_h[f2[i]] + 3600_000); t_ = np.flatnonzero(q[2][a:z] <= e2[i])
            if len(t_):
                k2 = a + int(t_[0]); X2["min miedzy zakupami"][i] = 5 * (k2 - k); X2["najwieksze odbicie miedzy %"][i] = (q[1][k + 1:k2].max() / e1[i] - 1) * 100 if k2 > k + 1 else 0; X2["udzial czasu pod 1. zakupem %"][i] = (q[3][k:k2] < e1[i]).mean() * 100 if k2 > k else 100
                X2["spadek ostatnie 30 min %"][i] = (e2[i] / q[3][k2 - 6] - 1) * 100; X2["BTC miedzy zakupami %"][i] = (btc(q[0][k2 - 1]) / btc(q[0][k - 1]) - 1) * 100; X2["alty miedzy zakupami %"][i] = (ind[max(f2[i] - 1, 0)] / ind[f[i] - 1] - 1) * 100
print(f"cechy gotowe ({time.time()-T28:.0f}s)", flush=True); f_cala = lambda x: Z.assign(sx=Z.sx * x); f_2 = lambda x: Z.assign(w2=2.0 * x)
def rk(x, y): return pd.Series(x).rank().corr(pd.Series(y).rank())
def tab(D_, y, M0, op):
    print(f"\n=== {op}: sr wynik w dolnych / srodkowych / gornych (terc. z 2023-24) i zwiazek [90% wg blokow 72 h] ==="); dob = {}
    for k, x in D_.items():
        O_ = []
        for et, M in (("23-24", U_), ("25-26", ~U_)):
            M = M & M0 & np.isfinite(x) & np.isfinite(y)
            if et == "23-24": pr = np.quantile(x[M], [1 / 3, 2 / 3])
            g = np.where(x[M] <= pr[0], 0, np.where(x[M] <= pr[1], 1, 2)); ub = np.unique(bl[M]); gd = {q: np.flatnonzero(M & (bl == q)) for q in ub}; B_ = [(lambda i: rk(x[i], y[i]))(np.concatenate([gd[q] for q in rb.choice(ub, len(ub))])) for _ in range(300)]; lo, hi = np.nanquantile(B_, [.05, .95]); R_ = rk(x[M], y[M]); O_.append((R_, lo, hi))
            print(f"  {k if et == '23-24' else '':36s} {et}: " + " / ".join(f"{y[M][g == q].mean() if (g == q).any() else np.nan:+5.1f} (n{(g == q).sum()})" for q in range(3)) + f" | {R_:+.2f} [{lo:+.2f}..{hi:+.2f}]" + (f" progi {pr[0]:.1f}, {pr[1]:.1f}" if et == "23-24" else ""))
        dob[k] = O_
    return dob
def por(w, fn, mz, ile=30):
    d = run("k", fn(mz)); wyp(w, d); L_ = np.array([(lambda q: (q["rocznie"], q["ucz"], q["spr"]))(run("k", fn(rb.permutation(mz)))) for _ in range(ile)]); print(f"      losowo: mediana {np.median(L_[:,0]):.1f}; lepszy od {np.mean(d['rocznie'] > L_[:,0]):.0%} (23-24 {np.mean(d['ucz'] > L_[:,1]):.0%}, 25-26 {np.mean(d['spr'] > L_[:,2]):.0%})", flush=True)
def por2(w, x, M0, R_, fn, mn):
    M = U_ & M0 & np.isfinite(x); zla = (x <= np.quantile(x[M], .25)) if R_ > 0 else (x >= np.quantile(x[M], .75)); zla &= np.isfinite(x) & M0; mz = np.ones(N_); mz[zla] = mn; d = run("k", fn(mz)); wyp(f"{w} ({zla.sum()} szt.)", d); jd = np.flatnonzero(M0); L_ = []
    for _ in range(30): mz = np.ones(N_); mz[rb.choice(jd, zla.sum(), replace=False)] = mn; q = run("k", fn(mz)); L_.append((q["rocznie"], q["ucz"], q["spr"]))
    L_ = np.array(L_); print(f"      losowo: mediana {np.median(L_[:,0]):.1f}; lepszy od {np.mean(d['rocznie'] > L_[:,0]):.0%} (23-24 {np.mean(d['ucz'] > L_[:,1]):.0%}, 25-26 {np.mean(d['spr'] > L_[:,2]):.0%})", flush=True)
W1 = np.ones(N_, bool); M2 = f2 >= 0
D1 = tab(X, zy, W1, "PKT 2, 4, 8, 10 — cechy znane przy 1. zakupie"); print("--- portfel: polowa stawki w najgorszej cwiartce (kierunek z 2023-24)")
for k, O_ in D1.items(): por2(k, X[k], W1, O_[0][0], f_cala, .5)
D2 = tab(X2, r2, M2, "PKT 3, 5, 6 — cechy znane przy 2. zakupie, wynik 2. zakupu"); print("--- portfel: bez 2. zakupu w najgorszej cwiartce (kierunek z 2023-24)")
for k, O_ in D2.items(): por2(k, X2[k], M2 & np.isfinite(X2[k]), O_[0][0], f_2, 0.0)
print("\n=== PKT 3 — SLABE ODBICIE PO ZAKUPIE: ile jeszcze zarabia od godziny T do zwyklego wyjscia ===")
for T in TS:
    rs_ = (wyj / CT[T] - 1) * 100
    for op, lo, hi in (("odbicie <2%", -99, 2), ("2-5%", 2, 5), (">5%", 5, 999)): print(f"  po {T:2d} h, {op:12s}" + " | ".join(f" {et}: n{(M & (OB[T] >= lo) & (OB[T] < hi)).sum():4d} dalej {np.nanmean(rs_[M & (OB[T] >= lo) & (OB[T] < hi)]) if (M & (OB[T] >= lo) & (OB[T] < hi)).any() else np.nan:+5.1f}%" for et, M in (("23-24", U_), ("25-26", ~U_))))
def wczesniej(T, pg):
    q = Z.copy(); M = (OB[T] < pg) & np.isfinite(CT[T]) & (f + T < ex); nw = np.where(M, CT[T], wyj); q["wyj"] = nw; q["r1"] = Z.r1 + np.where(M, (nw - wyj) / e1 * 100, 0); m2 = M & (f2 > f + T); q["r2"] = np.where(m2, np.nan, r2 + np.where(M, (nw - wyj) / e2 * 100, 0)); q["f2"] = np.where(m2, -1, f2); q["ex"] = np.where(M, f + T, ex); return q
for T in TS: wyp(f"wyjscie po {T} h, gdy odbicie <2%", run("k", wczesniej(T, 2.0)))
print("\n=== PKT 7 — PACZKI WEJSC (DEV): ile wejsc w tej samej dobie ==="); db = f // 24; il = pd.Series(db).map(pd.Series(db).value_counts()).to_numpy()
for et, M in (("23-24", U_), ("25-26", ~U_)):
    for op, a, z in (("1-2", 1, 2), ("3-9", 3, 9), ("10+", 10, 999)): g = M & (il >= a) & (il <= z); print(f"  {et} {op:4s}: wejsc {g.sum():4d}, dni {len(np.unique(db[g])):3d}, udzial w zysku {zy[g].sum() / zy[M].sum():4.0%}, udzial w stratach {np.minimum(zy[g], 0).sum() / np.minimum(zy[M], 0).sum():4.0%}, dni na minusie {np.mean(pd.Series(zy[g]).groupby(db[g]).sum() < 0):.0%}, najgorszy dzien {pd.Series(zy[g]).groupby(db[g]).sum().min():+.0f}")
print(f"czas {time.time()-T28:.0f}s")
