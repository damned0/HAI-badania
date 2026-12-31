#!/usr/bin/env python3
"""DZWIGNIA NA HISTORII (31.12): 100 USDT depozytu na pozycje, x1/x5/x10/x15 (nie wiecej, niz daje Gate), likwidacja = utrata calego depozytu przy progu Gate (depozyt utrzymania z dzis), prowizja 0,05% na strone, funding, 1h 2023-01..2026-12-26.
A) 20 monet z testu typow, wejscie co 12 h, obie strony; B) uproszczone zakupy DEV: limit max(14%, 1,5 x rozstep 14 h) pod cena, wazny 24 h, do 60 h, cel +30% ceny; 60 najwiekszych krypto.  python dzwignia31.py KATALOG"""
import sys, os, json
K = sys.argv[1]; s = open(os.path.dirname(os.path.abspath(__file__)) + "/ruch412.py").read(); s = s[:s.index("ch = np.flatnonzero")]; assert s.count("<= 100") == 1; exec(compile(s.replace("<= 100", "<= 60"), "x", "exec"))
if 1:                                                                                  # monety z testu dobieramy osobno (moga byc poza 60)
    T20 = "ALGO Q HYPE XRP SHIB AAVE LINK VVV SOL AVAX PIEVERSE BTC CAP PEPE WLD JST BTW NES BR FARTCOIN".split(); MM = json.load(open("mmr.json")); HN, LN, CN, UN = (a.to_numpy(float) for a in (H, L, C, U.astype(float))); kol = list(kol); N = len(ix); od = np.flatnonzero(ix >= "2023-01-01")[0]; rng = np.random.default_rng(1); rok = ix.year.to_numpy()
assert os.path.exists(f"{K}/funding/BTCUSDT.parquet"), "brak fundingu"
def fund(s):
    f = f"{K}/funding/{s}.parquet"; z = np.zeros(N)
    if os.path.exists(f):
        y = pd.read_parquet(f); c = [q for q in y if q != "ms"][0]; i = ((pd.to_datetime(y.ms, unit="ms").dt.round("h") - ix[0]) // pd.Timedelta("1h")).to_numpy(); ok = (i >= 0) & (i < N); np.add.at(z, i[ok], np.nan_to_num(y[c].to_numpy(float)[ok]))
    return z
def graj(j, i, w, k, lev, mmr, F, TM, cel=None, teraz=False):
    """i: swieca wejscia (cena w); pozycja od i+1, a przy teraz=True dno swiecy wejscia tez liczy sie do likwidacji; cel = ulamek depozytu. Zwraca wynik USDT i likwidacje"""
    P = 100. * lev; prog = (1 / lev - mmr) / (1 - k * mmr) if lev > 1 or k < 0 else 1.; W = np.full(len(i), np.nan); zyje = np.ones(len(i), bool); f = np.zeros(len(i)); lk = np.zeros(len(i), bool)
    if teraz: x = k * (LN[i, j] / w - 1) <= -prog; W[x] = -100 - P * .0005; lk |= x; zyje &= ~x
    for h in range(1, TM + 1):
        t = i + h; hi, lo, cl = HN[t, j], LN[t, j], CN[t, j]; f = f + np.where(zyje, -k * F[t - 1] * P, 0); zla = k * ((lo if k > 0 else hi) / w - 1); x = zyje & (zla <= -prog); W[x] = -100 - P * .0005 + f[x]; lk |= x; zyje &= ~x
        if cel is not None: d = k * ((hi if k > 0 else lo) / w - 1) * lev; x = zyje & (d >= cel); W[x] = 100 * cel - P * .001 + f[x]; zyje &= ~x
        if h == TM: W[zyje] = P * k * (cl[zyje] / w[zyje] - 1) - P * .001 + f[zyje]
    return W, lk
print("== A) POZYCJE JAK W TESCIE"); R = []
for m in T20:
    s_ = next((q for q in (m + "USDT", "1000" + m + "USDT") if q in kol), None)
    if s_ is None or m not in MM: continue
    j = kol.index(s_); F = fund(s_); mmr, mx = MM[m]; i = np.arange(od, N - 50, 12); i = i[np.array([np.isfinite(CN[q:q + 50, j]).all() and np.isfinite(HN[q:q + 50, j]).all() for q in i])]; w = CN[i, j]
    for k in (1, -1):
        kier48 = k * (CN[i + 48, j] / w - 1) > 0
        for lev in (1, 5, 10, 15):
            for nz, TM, cel in (("12 h", 12, None), ("24 h", 24, None), ("48 h", 48, None), ("48 h cel +50%", 48, .5)): W, lk = graj(j, i, w, k, min(lev, mx), mmr, F, TM, cel); R.append(pd.DataFrame(dict(m=m, i=i, k=k, lev=lev, war=nz, W=W, lk=lk, dobry=k * (CN[i + TM, j] / w - 1) > 0)))
R = pd.concat(R); print("monet", R.m.nunique(), "brak:", sorted(set(T20) - set(R.m)), "chwil", R.i.nunique(), "pozycji na wariant", len(R) // 16, "braki", int(R.W.isna().sum()))
for (nz, lev), g in R.groupby(["war", "lev"]):
    a, b = g.W[g.dobry].mean(), g.W[~g.dobry].mean(); kk = []; q = g.set_index(["i", "m"]).sort_index(); P_ = g.pivot_table(index=["i", "m"], columns="k", values="W").dropna(); n_ = P_.groupby(level=0).size(); P_ = P_[P_.index.get_level_values(0).isin(n_[n_ >= 8].index)]; ST = []
    for _ in range(20): kk = np.where(rng.random(len(P_)) < .5, P_[1], P_[-1]); ST.append(pd.Series(kk, index=P_.index.get_level_values(0)).groupby(level=0).mean() * 20)
    ST = pd.concat(ST); print(f"{nz:14s} x{lev:<2d}: sr {g.W.mean():+6.2f} USDT (long {g.W[g.k > 0].mean():+.2f}, short {g.W[g.k < 0].mean():+.2f}), likwidacji {100 * g.lk.mean():4.1f}%, na plus {100 * (g.W > 0).mean():.0f}%, kierunek trafiony {a:+.1f} / nietrafiony {b:+.1f} -> potrzebna trafnosc {100 * -b / (a - b):.1f}% | zestaw 20: sr {ST.mean():+.0f}, zly dzien (1 na 20) {ST.quantile(.05):+.0f}, dobry (1 na 20) {ST.quantile(.95):+.0f}", flush=True)
print("== B) UPROSZCZONE ZAKUPY DEV"); roz = ((H.rolling(14).max() - L.rolling(14).min()) / C).to_numpy(float); B = []
for j, s_ in enumerate(kol):
    m = s_[:-4]; m = m[4:] if m.startswith("1000") else m; mmr, mx = MM.get(m, (.02, 20)); F = fund(s_); I, WE, wolne = [], [], 0
    for t in range(od, N - 90, 24):
        if t < wolne or not UN[t, j] or not np.isfinite(roz[t, j]): continue
        we = CN[t, j] * (1 - min(max(.14, 1.5 * roz[t, j]), .6)); q = np.flatnonzero(LN[t + 1:t + 25, j] <= we)
        if len(q): i = t + 1 + q[0]; I.append(i); WE.append(we); wolne = i + 60
    if not I: continue
    i, w = np.array(I), np.array(WE); ok = np.array([np.isfinite(CN[a:a + 61, j]).all() for a in i]); i, w = i[ok], w[ok]
    for lev in (1, 5, 10, 15): L_ = min(lev, mx); W, lk = graj(j, i, w, 1, L_, mmr, F, 60, .3 * L_, True); B.append(pd.DataFrame(dict(m=m, i=i, lev=lev, W=W, lk=lk, dno=1 - np.array([np.nanmin(LN[a:a + 61, j]) for a in i]) / w)))
B = pd.concat(B); B["rok"] = rok[B.i]
for lev, g in B.groupby("lev"): cum = g.sort_values("i").W.cumsum(); print(f"x{lev:<2d}: wejsc {len(g)}, sr {g.W.mean():+.1f} USDT, mediana {g.W.median():+.1f}, likwidacji {100 * g.lk.mean():.0f}%, na plus {100 * (g.W > 0).mean():.0f}%, suma {g.W.sum():+.0f}, najwiekszy zjazd {(cum - cum.cummax()).min():.0f}, lata {g.groupby('rok').W.mean().round(1).to_dict()}")
g = B[B.lev == 1]; print("po zakupie cena schodzi jeszcze o (mediana, 75%, 90%):", [f"{100 * g.dno.quantile(q):.1f}%" for q in (.5, .75, .9)])
