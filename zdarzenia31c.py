#!/usr/bin/env python3
"""SHORT PO SKRAJNIE UJEMNYM FUNDINGU, NETTO (31.12): zwrot shorta minus funding faktycznie zaplacony w trakcie minus 0,2% kosztow. Kontrola: losowe chwile tych samych monet w tym samym miesiacu.  python zdarzenia31c.py KATALOG"""
import os; _s = open(os.path.dirname(os.path.abspath(__file__)) + "/zdarzenia31b.py").read(); exec(compile(_s[:_s.index('print("=== B. SPADEK')].replace("/met5/", "/brak/"), "x", "exec"))
SF = np.zeros(CN.shape, "float64")
for j, m in enumerate(kol):
    p = f"{K}/funding/{m}.parquet"
    if os.path.exists(p):
        x = pd.read_parquet(p); q = np.searchsorted(ik, x.ms.to_numpy(), "left"); ok = q < N; np.add.at(SF[:, j], q[ok], x.rate.to_numpy()[ok])
SF = np.cumsum(SF, 0); HM = H.to_numpy(float); f0 = np.vstack([np.full((1, len(kol)), np.nan), FU[:-1]]); rng = np.random.default_rng(1); mies = np.asarray(ix.year * 12 + ix.month)
for x in (1., 3., 6.):
    w = zdarz((FU <= -x) & (f0 > -x)); print(f"\nfunding przebija -{x:.0%}: zdarzen {len(w)}")
    o = {}; ls = np.array([(rng.choice(np.flatnonzero((mies == mies[i]) & np.isfinite(CN[:, j]))), j) for i, j in w])
    for h in (12, 24, 72, 168):
        for nn, v in (("short", w), ("losowo", ls)):
            v = v[v[:, 0] + h < N]; c = -Z[h][v[:, 0], v[:, 1]]; f = SF[v[:, 0] + h, v[:, 1]] - SF[v[:, 0], v[:, 1]]; n = c + f - .002; ok = np.isfinite(n); n, c, f, q = n[ok], c[ok], f[ok], v[ok, 0]
            print(f"  {h:3d} h {nn:7s}: cena {100 * c.mean():+6.2f}% funding {100 * f.mean():+6.2f}% -> netto {100 * n.mean():+6.2f}% (t {tst(n, tyg[q]):+4.1f}) med {100 * np.median(n):+6.2f}% trafnosc {100 * (n > 0).mean():.0f}% najgorszy 1% {100 * np.quantile(n, .01):+.0f}% lata", [round(100 * float(n[lata[q] == y].mean()), 2) for y in (2024, 2025, 2026)])
