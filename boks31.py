#!/usr/bin/env python3
"""HANDEL W BOKSIE (31.12): boks = najwyzej/najnizej z ostatnich 48 h (sprzed swiecy). Kupno limitem przy dole, sprzedaz przy gorze i odwrotnie (short przy gorze, zamkniecie przy dole). Stop, gdy cena wyjdzie poza boks o czesc jego wysokosci.
60 najwiekszych krypto z danej chwili (z martwymi), 1h 2023-01..2026-12-26. Koszt: 0,02% limit + 0,05% rynek na wyjsciu stop/czas. W jednej swiecy NAJPIERW stop. Zyski tylko od swiecy po wejsciu.
Kontrola 'moneta rzutem': wejscie po cenie zamkniecia w losowej chwili tej samej monety w tym samym miesiacu, ten sam cel i stop w %.  python boks31.py KATALOG(1h)"""
import sys, os
K = sys.argv[1]; s = open(os.path.dirname(os.path.abspath(__file__)) + "/ruch412.py").read(); exec(compile(s[:s.index("ch = np.flatnonzero")].replace("<= 100", "<= 60"), "x", "exec"))
HN, LN, CN, UN = H.to_numpy(float), L.to_numpy(float), C.to_numpy(float), U.to_numpy(); N = len(ix); od = np.flatnonzero(ix >= "2023-01-01")[0]; rok = ix.year.to_numpy(); mies = np.asarray(ix.year * 12 + ix.month); rng = np.random.default_rng(1); TM = 48
def graj(j, i, k, we, cel, stop):
    """od swiecy i+1; zwraca zwrot netto i czas"""
    for t in range(i, min(i + TM, N - 1)):
        if not np.isfinite(CN[t, j]): break
        if (LN[t, j] <= stop if k > 0 else HN[t, j] >= stop): return k * (stop / we - 1) - .0007, t - i
        if t > i and (HN[t, j] >= cel if k > 0 else LN[t, j] <= cel): return k * (cel / we - 1) - .0004, t - i
    t = min(i + TM, N - 1); c = CN[t, j] if np.isfinite(CN[t, j]) else CN[i, j]; return k * (c / we - 1) - .0007, t - i
def test(nazwa, warunek, wej, cel_, st_):
    W = []
    for j in range(len(kol)):
        g, d = G[:, j], D[:, j]; w = g - d; ok = UN[:, j] & warunek[:, j] & np.isfinite(w); ok[:od] = False
        for k in (1, -1):
            we = d + wej * w if k > 0 else g - wej * w; tr = np.flatnonzero(ok & ((LN[:, j] <= we) & (CP[:, j] > we) if k > 0 else (HN[:, j] >= we) & (CP[:, j] < we))); wolne = -1
            for i in tr:
                if i <= wolne or i > N - TM - 2: continue
                e = we[i]; ce = d[i] + cel_ * w[i] if k > 0 else g[i] - cel_ * w[i]; so = d[i] - st_ * w[i] if k > 0 else g[i] + st_ * w[i]; r, cz = graj(j, i, k, e, ce, so); wolne = i + cz
                q = np.flatnonzero((mies == mies[i]) & np.isfinite(CN[:, j])); q = q[q < N - TM - 2]; z = int(rng.choice(q)); p = CN[z, j]; r2, _ = graj(j, z + 1, k, p, p * ce / e, p * so / e); W.append((k, rok[i], r, r2, cz))
    W = pd.DataFrame(W, columns=["k", "rok", "r", "los", "h"])
    for k, x in W.groupby("k"): print(f"{nazwa} {'LONG przy dole ' if k > 0 else 'SHORT przy gorze'}: n {len(x):6d} na plus {100 * (x.r > 0).mean():3.0f}% srednio {100 * x.r.mean():+.3f}% (rzutem {100 * x.los.mean():+.3f}%, na plus {100 * (x.los > 0).mean():3.0f}%) trwa {x.h.mean():.0f} h, lata {[round(100 * float(x.r[x.rok == y].mean()), 2) for y in range(2023, 2027)]}", flush=True)
G, D, CP = H.rolling(48, min_periods=40).max().shift(1).to_numpy(float), L.rolling(48, min_periods=40).min().shift(1).to_numpy(float), C.shift(1).to_numpy(float); sz = pd.DataFrame(G / D - 1); pr = sz.rolling(720, min_periods=400).rank(pct=True).to_numpy()
r24 = abs(C / C.shift(48) - 1).shift(1).to_numpy(float); bok = r24 < .35 * sz.to_numpy(); wsz = np.isfinite(pr)
srodek = (G + D) / 2; pp = pd.DataFrame(CP > srodek).astype(float).diff().abs().rolling(48).sum().to_numpy()              # ile razy cena przeciela srodek boksu
for nz, w in (("kazdy boks", wsz), ("waski boks (1/3)", pr < .33), ("szeroki boks (1/3)", pr > .67), ("bez kierunku 48 h", bok), ("bez kierunku i srodek ciety >=4x", bok & (pp >= 4))):
    print("==", nz)
    for wej, ce, so in ((.1, .9, .15), (.1, .5, .15), (.1, .9, .5)): test(f"  wejscie {wej:.0%} cel {ce:.0%} stop {so:.0%}", w, wej, ce, so)
