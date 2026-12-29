#!/usr/bin/env python3
"""BTC W PUDLE, kazda godzina (29.12): wybicia z waskiego pudla, odbicia od dna; widelki 4/8/12 h prosta regula z kroczaca kalibracja.  python btc_pudlo29.py KATALOG"""
import sys; K = sys.argv[1]; s = open("ruch412.py").read(); exec(compile(s[:s.index("ch = np.flatnonzero")] + s[s.index("r1 = C.pct_change"):s.index("u = U.to_numpy()")], "x", "exec")); z = lambda a, n: a / a.shift(n) - 1; rng = np.random.default_rng(2)
Hb, Lb = H["BTCUSDT"], L["BTCUSDT"]; od = ix >= "2023-01-01"
def opis(M, nm):
    i = np.flatnonzero(M.to_numpy() & od); w = []; o = -99
    for x in i:
        if x - o >= 12 and x < len(ix) - 25: w.append(x); o = x
    w = np.array(w); r = f"{nm}: n={len(w)}"
    for h in (4, 8, 12, 24):
        b, a = (B.to_numpy()[w + h] / B.to_numpy()[w] - 1) * 100, (I.to_numpy()[w + h] / I.to_numpy()[w] - 1) * 100; bs = np.quantile(a[rng.integers(0, len(a), (2000, len(a)))].mean(1), [.05, .95]); r += f"\n    {h} h: BTC {b.mean():+.2f}% (w gore {(b > 0).mean():.0%}) | alty {a.mean():+.2f}% [{bs[0]:+.2f}..{bs[1]:+.2f}] mediana {np.median(a):+.2f} w gore {(a > 0).mean():.0%} | alty wg lat " + str({int(j): (round(float(a[ix.year[w] == j].mean()), 2), int((ix.year[w] == j).sum())) for j in (2023, 2024, 2025, 2026)})
    print(r, flush=True)
for n in (24, 48, 96):
    mx, mn = Hb.rolling(n).max(), Lb.rolling(n).min(); sz = (mx / mn - 1).shift(1); pr = sz.rolling(24 * 180, min_periods=1400).quantile(.25); g, d = B > mx.shift(1), B < mn.shift(1); poz = (B - mn) / (mx - mn)
    for nm, w in (("waskie", sz < pr), ("zwykle", sz >= pr)): opis(g & w, f"\npudlo {n} h {nm}, wybicie GORA"); opis(d & w, f"pudlo {n} h {nm}, wybicie DOL")
    opis((poz < .1) & ~d, f"pudlo {n} h, BTC przy DNIE bez wybicia"); opis((poz > .9) & ~g, f"pudlo {n} h, BTC przy SUFICIE bez wybicia")
opis(pd.Series(ix.hour % 12 == 0, ix), "\nKAZDA CHWILA (odniesienie)")
print("=== WIDELKI PROSTA REGULA (zmiennosc 24 h i 7 d po polowie, osobno pora dnia, szerokosc z wszystkich monet ostatnich 60 dni, odswiezana co dobe)")
v = (.5 * r1.rolling(24).std() + .5 * r1.rolling(168).std()).where(U)
for h in (4, 8, 12):
    X = (np.maximum(H.rolling(h).max().shift(-h) / C - 1, 1 - L.rolling(h).min().shift(-h) / C) / v).iloc[3::4]; A = X.to_numpy(float); G = X.index.hour.to_numpy(); V_ = v.iloc[3::4].to_numpy(float); Y = X.index.year.to_numpy()
    for c in (.5, .8, .9):
        kk = np.full(len(A), np.nan)
        for j in np.unique(G):
            p = np.flatnonzero(G == j)
            for n in range(31, len(p)): kk[p[n]] = np.nanquantile(A[p[max(0, n - 61):n - 1]], c) if np.isfinite(A[p[max(0, n - 61):n - 1]]).sum() > 1000 else np.nan
        ok = np.where(np.isfinite(A) & np.isfinite(kk)[:, None], A <= kk[:, None], np.nan); sr = V_ * kk[:, None]; pi = lambda s_: (np.nanmean(ok[Y >= 2025][:, X.columns.get_loc(s_)]), np.nanmedian(sr[Y >= 2025][:, X.columns.get_loc(s_)])); w25 = Y >= 2025; q = np.nanquantile(sr[w25], [.2, .8])
        print(f"{h} h, {c:.0%}: w srodku 2023-24 {np.nanmean(ok[Y < 2025]):.1%}, 2025 {np.nanmean(ok[Y == 2025]):.1%}, 2026 {np.nanmean(ok[Y == 2026]):.1%}; mediana +-{np.nanmedian(sr[w25]):.1%} (spokojne +-{q[0]:.1%}, dzikie +-{q[1]:.1%}; w srodku {np.nanmean(ok[w25][sr[w25] < q[0]]):.0%}/{np.nanmean(ok[w25][sr[w25] > q[1]]):.0%})" + "".join(f"; {m_[:3]} {pi(m_)[0]:.0%} przy +-{pi(m_)[1]:.1%}" for m_ in ("BTCUSDT", "ETHUSDT", "SOLUSDT")), flush=True)
