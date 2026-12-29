#!/usr/bin/env python3
"""SHORT NA ODBICIU W SPADKU (29.12), z trojki_mieszane29: moneta -10% w 30 dni, a w 7 dni silniejsza od BTC o >5% (i nad srednia 20 dni). Osobne wejscia (jedno na monete naraz), koszt 0,2%, funding, 5 miejsc.
Kontrola: short na losowej monecie z setki w tej samej chwili.  python odbicie_short29.py KATALOG"""
import sys; K = sys.argv[1]; s = open("ruch412.py").read(); exec(compile(s[:s.index("ch = np.flatnonzero")] + s[s.index("r1 = C.pct_change"):s.index("u = U.to_numpy()")], "x", "exec")); z = lambda a, n: a / a.shift(n) - 1; KO = .002; rng = np.random.default_rng(3)
z30, si7 = z(C, 720), z(C, 168).sub(z(B, 168), axis=0); s20 = C / C.rolling(480, min_periods=380).mean() - 1; s50 = C / C.rolling(1200, min_periods=960).mean() - 1; ry = z(I, 168).to_numpy()[:, None]; b50 = (B / B.rolling(1200, min_periods=900).mean() - 1).to_numpy()[:, None]; dol7 = L.rolling(168, min_periods=120).min().shift(1); z30b = z30
fu = pd.DataFrame(0.0, ix, kol)
for m in kol:
    f = f"{K}/funding/{m}.parquet"
    if os.path.exists(f): y = pd.read_parquet(f); c = [q for q in y if q != "ms"][0]; x = y.groupby(pd.to_datetime(y.ms, unit="ms").dt.round("h").astype("datetime64[ns]"))[c].sum().reindex(ix).fillna(0); fu[m] = x
FC = fu.cumsum().to_numpy(); HN, LN, CN = H.to_numpy(float), L.to_numpy(float), C.to_numpy(float); UU = U.to_numpy(); OB = O.rolling(720, min_periods=400).sum().to_numpy(); od = np.flatnonzero(ix >= "2023-02-15")[0]
def gra(n, j, cel, stop, mh):
    """short od zamkniecia n; stop przed celem w tej samej swiecy; zwraca wynik, godziny, najgorszy ruch"""
    p = CN[n, j]; e = min(n + mh, len(ix) - 1); hh, ll = HN[n + 1:e + 1, j], LN[n + 1:e + 1, j]; fa = np.flatnonzero(hh >= p * (1 + stop)); fb = np.flatnonzero(ll <= p * (1 - cel)); a = fa[0] if len(fa) else 10 ** 6; b = fb[0] if len(fb) else 10 ** 6
    if a <= b and a < 10 ** 6: g, w = a + 1, -stop
    elif b < 10 ** 6: g, w = b + 1, cel
    else:
        g = e - n; q = CN[e, j]
        if not np.isfinite(q): v = CN[n + 1:e + 1, j]; v = v[np.isfinite(v)]; q = v[-1] if len(v) else p
        w = 1 - q / p
    return w - KO + FC[n + g, j] - FC[n, j], g, np.nanmax(hh[:g]) / p - 1 if g else 0
def test(M, nm, cel=.10, stop=.10, mh=168, miejsc=5, pisz=True):
    M = M.to_numpy() & UU; T, Lo, wolne = [], [], {}                    # wolne: do kiedy moneta zajeta
    P5, zaj, S5 = [], [], []
    for n in range(od, len(ix) - 2):
        if n % 4 != 3 and True and (ix[n].hour % 4 != 3): continue
        js_ = np.flatnonzero(M[n]); js_ = js_[np.argsort(-OB[n, js_])]; zaj = [x for x in zaj if x > n]
        for j in js_:
            if wolne.get(j, -1) > n: continue
            r, g, mx = gra(n, j, cel, stop, mh); wolne[j] = n + g; T.append((n, j, r, g, mx)); kand = np.flatnonzero(UU[n] & ~M[n] & np.isfinite(CN[n])); 
            if len(kand): Lo.append((n, np.mean([gra(n, q, cel, stop, mh)[0] for q in rng.choice(kand, 3)])))
            if len(zaj) < miejsc: zaj.append(n + g); S5.append((n + g, r, n))
    T = pd.DataFrame(T, columns="n j r g mx".split()); 
    if len(T) < 30: print(nm, "za malo", len(T)); return
    y = ix.year.to_numpy()[T.n]; Lo = pd.DataFrame(Lo, columns=["n", "r"]); yl = ix.year.to_numpy()[Lo.n]; bl = T.n // 336; q = T.groupby(bl).r.agg(["sum", "size"]).to_numpy(); i = rng.integers(0, len(q), (2000, len(q))); bs = q[i].sum(1); bs = np.quantile(bs[:, 0] / bs[:, 1], [.05, .95])
    S = pd.DataFrame(S5, columns=["k", "r", "n"]).sort_values("k"); kap = 1 + (S.r * .2 / miejsc).cumsum(); dd = (kap - np.maximum.accumulate(kap)).min(); ys = ix.year.to_numpy()[S.k.clip(upper=len(ix) - 1)]
    print(f"\n{nm} [cel {cel:.0%}, stop {stop:.0%}, {mh // 24} dni]: wejsc {len(T)}, zyskownych {(T.r > 0).mean():.0%}, sredni wynik {T.r.mean():+.2%} (90%: {bs[0]:+.2%}..{bs[1]:+.2%}), losowa moneta w tej chwili {Lo.r.mean():+.2%}; trwa {T.g.mean():.0f} h")
    print("    lata:", {int(v): f"{T.r[y == v].mean():+.2%} (n {(y == v).sum()}, losowa {Lo.r[yl == v].mean():+.2%})" for v in (2023, 2024, 2025, 2026)}, f"| koszyk 20% salda, {miejsc} miejsc: razem {S.r.sum() * .2 / miejsc:+.1%} salda, najgorszy zjazd {dd:.1%}, lata", {int(v): f"{S.r[ys == v].sum() * .2 / miejsc:+.1%}" for v in (2023, 2024, 2025, 2026)}, flush=True); return T
A = (z30 < -.10) & (si7 > .05); test(A, "A: -10% w 30 dni i silniejsza od BTC w 7 dni"); A2 = A & (s20 > .02); test(A2, "B: A + nad srednia 20 dni"); test(A & (np.abs(s50) <= .03), "C: A + przy sredniej 50 dni"); test(A & (ry > .04), "D: A + caly rynek w gore 7 dni"); test(A & (s50 < -.03), "A i pod srednia 50 dni")
for c_, s_, h_ in ((.10, .15, 168), (.15, .15, 168), (.10, .10, 72), (.20, .15, 336)): test(A2, "B", c_, s_, h_)
for a_, b_ in ((-.05, .05), (-.15, .05), (-.20, .05), (-.10, .03), (-.10, .10)): test((z30 < a_) & (si7 > b_) & (s20 > .02), f"B z progami 30 dni {a_:.0%}, sila {b_:.0%}")
test(A2 & (b50 < -.02), "B, gdy BTC pod srednia 50 dni"); test(A2 & (b50 > .02), "B, gdy BTC nad srednia 50 dni")
D7 = (C < dol7) & (z30 < -.10) & (b50 < 0); test(D7, "OBECNY SHR w przyblizeniu (nowy dolek 7 dni, bessa BTC)", .10, .15, 168)
