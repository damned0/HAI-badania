#!/usr/bin/env python3
"""ZDARZENIA (31.12): B spadek OI, C/I skrajny funding, D czerwone dni, E spadek od szczytu, F panika z obrotem, G obrot bez ruchu, H cena kontra OI, J BTC kontra alty, L scisk.
200 najwiekszych krypto z danej chwili (z martwymi), 1h 2023-01..2026-12-26; wejscie na zamknieciu swiecy, tylko dane sprzed. Pierwsze zdarzenie na monecie od 24 h (D,E: 168 h).
Wynik = zwrot * kierunek; 'nad rynek' = minus SREDNIA wszystkich monet (poprawka wzgledem zdarzenia31.py, gdzie byla mediana) w tej samej chwili; t liczone po tygodniach (skupiska). Koszt 0,2% NIE odjety.  python zdarzenia31b.py KATALOG(1h,funding,met5)"""
import sys, glob, os
K = sys.argv[1]; s = open(os.path.dirname(os.path.abspath(__file__)) + "/ruch412.py").read(); exec(compile(s[:s.index("ch = np.flatnonzero")].replace("<= 100", "<= 200"), "x", "exec"))
N = len(ix); od = np.flatnonzero(ix >= "2023-01-01")[0]; ik = (ix + pd.Timedelta(hours=1)).as_unit("ms").asi8; HZ = (4, 12, 24, 72, 168); lata = ix.year.to_numpy(); tyg = (np.arange(N) // 168)
CN = C.to_numpy(float); UN = U.to_numpy(); Z, RM = {}, {}
for h in HZ:
    z = np.full(CN.shape, np.nan, "float32"); z[:-h] = CN[h:] / CN[:-h] - 1; Z[h] = z; RM[h] = np.nanmean(np.where(UN, z, np.nan), axis=1)
OI, TK, FU = (np.full(CN.shape, np.nan, "float32") for _ in range(3))
for j, m in enumerate(kol):
    p = f"{K}/met5/{m[:-4]}.parquet"
    if os.path.exists(p):
        x = pd.read_parquet(p).sort_values("ms"); q = np.searchsorted(x.ms.to_numpy(), ik - 300000, "right") - 1; ok = (q >= 0) & (ik - x.ms.to_numpy()[np.maximum(q, 0)] <= 1500000)
        OI[ok, j] = x.oi.to_numpy()[q[ok]]; tk = x.tk.rolling(12, min_periods=6).median().to_numpy(); TK[ok, j] = tk[q[ok]]
    p = f"{K}/funding/{m}.parquet"
    if os.path.exists(p):
        x = pd.read_parquet(p).sort_values("ms"); g = x.ms.diff().bfill().clip(3600e3, 28800e3); a = (x.rate * 8760 * 3600e3 / g).to_numpy(); q = np.searchsorted(x.ms.to_numpy(), ik, "right") - 1; ok = (q >= 0) & (ik - x.ms.to_numpy()[np.maximum(q, 0)] <= 9 * 3600e3); FU[ok, j] = a[q[ok]]
OI[OI <= 0] = np.nan; print("monet z OI", int(np.isfinite(OI).any(0).sum()), "z fundingiem", int(np.isfinite(FU).any(0).sum()), flush=True)
def zm(a, h): r = np.full(a.shape, np.nan, "float32"); r[h:] = a[h:] / a[:-h] - 1; return r
r1, r4, o1, o4 = zm(CN, 1), zm(CN, 4), zm(OI, 1), zm(OI, 4); mO = np.isfinite(o1); vs = (O / O.rolling(168, min_periods=100).mean().shift(1)).to_numpy()
def zdarz(M, prz=24):
    M = np.asarray(M) & UN & np.isfinite(CN); M[:od] = False; w = []
    for j in np.flatnonzero(M.any(0)):
        o = -10 ** 9
        for i in np.flatnonzero(M[:, j]):
            if i - o >= prz: w.append((i, j)); o = i
    return np.array(w, int).reshape(-1, 2)
def tst(x, g):
    if len(x) < 20: return np.nan
    m = x.mean(); d = pd.Series(x - m).groupby(g).sum(); return m / (np.sqrt((d ** 2).sum()) / len(x) + 1e-12)
def pokaz(n, M, k, prz=24, hz=HZ):
    w = zdarz(M, prz); print(f"\n{n} [{'LONG' if k > 0 else 'SHORT'}]: zdarzen {len(w)}", {int(y): int((lata[w[:, 0]] == y).sum()) for y in range(2023, 2027)}, flush=True)
    for h in hz:
        a = Z[h][w[:, 0], w[:, 1]] * k; b = a - RM[h][w[:, 0]] * k; ok = np.isfinite(a) & np.isfinite(b); a, b, q = a[ok], b[ok], w[ok, 0]
        if len(a) < 20: continue
        L_ = " ".join(f"{100 * b[lata[q] == y].mean():+6.2f}" if (lata[q] == y).sum() >= 10 else "   --  " for y in range(2023, 2027))
        print(f"  {h:3d} h: srednio {100 * a.mean():+6.2f}% med {100 * np.median(a):+6.2f}% trafnosc {100 * (a > 0).mean():3.0f}% | nad rynek {100 * b.mean():+6.2f}% (t {tst(b, tyg[q]):+5.1f}) med {100 * np.median(b):+6.2f}% {100 * (b > 0).mean():3.0f}% | lata {L_}")
print("=== B. SPADEK OI W 1 H")
for x in (.05, .10): pokaz(f"B OI 1h <= -{x:.0%}", o1 <= -x, 1)
for lo, hi in ((-.05, -.02), (-.10, -.05), (-.9, -.10)):
    c = (r1 > lo) & (r1 <= hi); c = (r1 >= lo) & (r1 < hi); pokaz(f"B cena 1h {lo:.0%}..{hi:.0%} i OI <= -5%", c & (o1 <= -.05), 1); pokaz(f"   kontrola: ta sama cena, OI > -2%", c & (o1 > -.02), 1)
print("\n=== C/I. FUNDING PRZEKRACZA PROG (roczny; dane od 2024)"); f0 = np.vstack([np.full((1, len(kol)), np.nan), FU[:-1]])
for x in (1.0, 3.0): pokaz(f"C funding przebija -{x:.0%}", (FU <= -x) & (f0 > -x), 1); pokaz(f"I funding przebija +{x:.0%}", (FU >= x) & (f0 < x), -1)
print("\n=== F. PANIKA Z OBROTEM"); pokaz("F obrot > 3x i cena 1h < -5%", (vs > 3) & (r1 < -.05), 1); pokaz("   kontrola: cena 1h < -5%, obrot < 3x", (vs <= 3) & (r1 < -.05), 1); pokaz("F mocno: obrot > 6x i cena < -8%", (vs > 6) & (r1 < -.08), 1)
print("\n=== D. CZERWONE DNI Z RZEDU"); dz = np.flatnonzero(ix.hour == 23); czer = np.zeros(CN.shape, int); s_ = np.zeros(len(kol), int)
for a_, b_ in zip(dz[:-1], dz[1:]): s_ = np.where(CN[b_] < CN[a_], s_ + 1, 0); czer[b_] = s_
for x in (3, 5, 7): pokaz(f"D {x} czerwonych dni", czer == x, 1, 168)
print("\n=== E. SPADEK OD SZCZYTU (szczyt z danych od 11.2022)"); dd = (C / H.cummax() - 1).to_numpy()
for x in (.7, .8, .9): pokaz(f"E pierwszy raz -{x:.0%}", dd <= -x, 1, 10 ** 6)
print("\n=== H. CENA KONTRA OI W 4 H"); pokaz("H cena +3%, OI -3%", (r4 > .03) & (o4 < -.03), 1); pokaz("   kontrola: cena +3%, OI -1..+1%", (r4 > .03) & (abs(o4) < .01), 1); pokaz("H cena -3%, OI +3%", (r4 < -.03) & (o4 > .03), -1); pokaz("   kontrola: cena -3%, OI -1..+1%", (r4 < -.03) & (abs(o4) < .01), -1)
print("\n=== G. DUZY OBROT BEZ RUCHU"); g = (vs > 3) & (abs(r1) < .01); pokaz("G przewaga kupna po rynku (>1,2)", g & (TK > 1.2), 1); pokaz("G przewaga sprzedazy (<0,83)", g & (TK < .83), -1)
print("\n=== J. BTC KONTRA ALTY W 7 DNI (zamiast dominacji; caly rynek)"); alt = np.nancumsum(np.nan_to_num(np.nanmean(np.where(UN, np.clip(r1, -.5, .5), np.nan), axis=1))); jb = list(kol).index("BTCUSDT"); rel = np.full(N, np.nan); lb = np.log(CN[:, jb]); rel[168:] = (lb[168:] - lb[:-168]) - (alt[168:] - alt[:-168])
for zn, x in ((1, .05), (1, .10), (-1, .05), (-1, .10)):
    w = []; o = -999
    for i in np.flatnonzero(rel * zn >= x):
        if i >= od and i - o >= 168: w.append(i); o = i
    w = np.array(w); print(f"BTC {'lepszy' if zn > 0 else 'slabszy'} od altow o {x:.0%}: zdarzen {len(w)}")
    for h in (24, 72, 168):
        a = RM[h][w]; b = a - Z[h][w, jb]; q = np.isfinite(b); print(f"  {h:3d} h: alty {100 * a[q].mean():+.2f}% (zwykle {100 * np.nanmean(RM[h][od:]):+.2f}%), na plus {100 * (a[q] > 0).mean():.0f}%, alty minus BTC {100 * b[q].mean():+.2f}% (zwykle {100 * np.nanmean(RM[h][od:] - Z[h][od:, jb]):+.2f}%) lata {[round(100 * float(np.nanmean(a[lata[w] == y])), 1) if (lata[w] == y).any() else None for y in range(2023, 2027)]}")
print("\n=== L. SCISK: czy po nim ruch jest wiekszy"); bb = (C.rolling(20).std() / C.rolling(20).mean()); pr = bb.rolling(720, min_periods=400).rank(pct=True).to_numpy(); w = zdarz(pr < .2); sr = {h: np.nanmedian(np.where(UN, abs(Z[h]), np.nan), axis=0) for h in HZ}
for h in HZ: q = abs(Z[h][w[:, 0], w[:, 1]]) / sr[h][w[:, 1]]; q = q[np.isfinite(q)]; print(f"  {h:3d} h: wielkosc ruchu wobec zwyklej dla monety: mediana {np.median(q):.2f}x, zdarzen {len(q)}")
