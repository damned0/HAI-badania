#!/usr/bin/env python3
"""MACD + DYWERGENCJE + BTC STOI / DOMINACJA (2026-12-12) — pomysly tradera. Baza danych wspolna z knyfy.py / short_rynek.py:
Baza wspolna z short_rynek.py:
SYSTEM NA RYNEK SPADKOWY — SHORT WLACZANY STANEM RYNKU (2026-12-04). Pomiar 8 (short_pelne): short bez warunku zarabia
tylko w bessie altow 2025-26, w 2023-24 traci. Tu short gra TYLKO gdy rynek spada (bramka stanu rynku liczona z zamknietych
swiec), na pelnych danych z martwymi (906 perp Binance 2023-01..2026-10), x1, koszt 0,2%, funding wliczony.
Wejscia:  odb1/odb2 = sprzedaz podbicia: limit zamkniecie + 1,0/2,0 rozstepu 14 h, wazny 24 h, cena musi przebic o 1%;
          wybicie7d = zamkniecie ponizej najnizszej ceny 7 dni -> wejscie po otwarciu nastepnej godziny (+0,1% poslizgu).
Bramki rynku: brak | indeks altow < srednia 720 h | indeks 30 d <= -10% | >= 70% monet pod wlasna srednia 720 h |
          indeks < sr. 168 h i < sr. 720 h.  Moneta: wszystkie | najslabsze 30% (30 d wzgledem uniwersum).
Wyjscia: po 24/72/168 h, cel brak / -10% (bez stopow — pomiar 8: kazda ochrona pogarsza). Uniwersum top 200 obrotu 30 d.
Portfel: stala stawka 200 USDT (20% z 1000), max 5 naraz, bez procentu skladanego (czytelne % rocznie); kolejnosc wg czasu."""
import glob, json, os, sys
import numpy as np, pandas as pd

D = os.environ.get("PELNE", "pelne")
KOSZT, POSL, GLEB, WAZ, H = 0.2, 0.3, 2.0, 24, 24
PEN = float(os.environ.get("PEN", "1.0"))   # 04.12: cena musi przebic limit o PEN% (samo dotkniecie szczytem = falszywe wypelnienia)
sy = json.load(open(f"{D}/symbole.json")); MARTWE = set(sy["martwe"])
pliki = sorted(glob.glob(f"{D}/1h/*.parquet"))
idx = pd.date_range("2022-11-01", "2026-11-01", freq="h"); n = len(idx); t0 = idx[0].value // 10 ** 6
kol = [os.path.basename(f)[:-8] for f in pliki]; m = len(kol)
A = {k: np.full((n, m), np.nan, np.float32) for k in ("o", "h", "l", "c", "v")}
FR = np.zeros((n + 1, m), np.float32)
for j, f in enumerate(pliki):
    d = pd.read_parquet(f).drop_duplicates("timestamp").set_index("timestamp").reindex(idx)
    for k, s in (("o", "open"), ("h", "high"), ("l", "low"), ("c", "close")): A[k][:, j] = d[s].to_numpy()
    A["v"][:, j] = (d.volume * d.close).to_numpy()
    ff = f"{D}/funding/{kol[j]}.parquet"
    if os.path.exists(ff):
        F = pd.read_parquet(ff); hh = ((F.ms.to_numpy() - t0) // 3_600_000).astype(np.int64); ok = (hh >= 0) & (hh < n)
        np.add.at(FR[:, j], hh[ok], F.rate.to_numpy()[ok].astype(np.float32))
FRc = np.vstack([np.zeros((1, m), np.float32), np.cumsum(FR[:n], axis=0)])
o, h, l, c, v = A["o"], A["h"], A["l"], A["c"], A["v"]
print(f"monet {m} (martwych w danych {len(MARTWE & set(kol))}), godzin {n}", flush=True)

# cechy (wszystko z zamknietych swiec <= t)
C = pd.DataFrame(c); Hh = pd.DataFrame(h); Ll = pd.DataFrame(l)
roz = (Hh.rolling(14, min_periods=14).max() - Ll.rolling(14, min_periods=14).min()).to_numpy()
sma720 = C.rolling(720, min_periods=500).mean().to_numpy()
r30 = (C / C.shift(720) - 1).to_numpy()
obr = pd.DataFrame(v).rolling(720, min_periods=500).sum()
wiek = pd.DataFrame(np.isfinite(c)).cumsum().to_numpy()
rank = obr.rank(axis=1, ascending=False).to_numpy()
UNI = (rank <= 200) & (wiek >= 720) & np.isfinite(roz) & (roz > 0)
jb = kol.index("BTCUSDT")
del obr
lo7 = Ll.rolling(168, min_periods=168).min().shift(1).to_numpy()
sma168 = C.rolling(168, min_periods=150).mean().to_numpy()
del C, Hh, Ll
# indeks altow: rowna waga, zwrot godzinowy po monetach z uniwersum (bez BTC)
U2 = UNI.copy(); U2[:, jb] = False
ch = np.vstack([np.full((1, m), np.nan), c[1:] / c[:-1] - 1]); ch[~U2] = np.nan; ch = np.clip(ch, -0.5, 1.0)
ind = np.cumprod(1 + np.nan_to_num(np.nanmean(ch, axis=1)))
I = pd.Series(ind); i720 = I.rolling(720).mean().to_numpy(); i168 = I.rolling(168).mean().to_numpy(); i30 = (I / I.shift(720) - 1).to_numpy()
pod = np.where(U2, c < sma720, np.nan); szer = np.nanmean(pod, axis=1)
BR = {"brak": np.ones(n, bool), "ind<sr720": ind < i720, "ind30d<=-10%": i30 <= -0.10, "70%monet_pod720": szer >= 0.70,
      "ind<sr168&720": (ind < i168) & (ind < i720)}
rs = np.where(U2, r30, np.nan); rsr = pd.DataFrame(rs).rank(axis=1, pct=True).to_numpy()
SLABA = rsr <= 0.30
start = idx.get_loc(pd.Timestamp("2023-01-01")); KOSZT, PEN = 0.2, 1.0
lat = (idx[-1] - idx[start]).days / 365.25
for nm_, b in BR.items(): print(f"bramka {nm_}: wlaczona {100*b[start:].mean():.0f}% czasu", flush=True)
print("indeks altow po latach:", {y: round((ind[idx.year == y][-1] / ind[idx.year == y][0] - 1) * 100) for y in (2023, 2024, 2025, 2026)}, flush=True)


# =====================================================================================================================
# 12.12: MACD + DYWERGENCJE + "BTC STOI, ALTY STRZELAJA" (pomysl tradera od uzytkowniczki). Same reguly, bez modeli.
# MACD 12/26/9 liczony na 1 h, a dla 4 h i 1 d przyblizony okresami x4 / x24 na swiecach 1 h (przyczynowo, zamkniete swiece).
# Dywergencja wzrostowa (skala s): okno biezace N=12*s godzin vs poprzednie 3N przed nim:
#   cena: dolek biezacy < poprzedni (nizszy dolek), MACD: dolek biezacy > poprzedni (wyzszy) i ponizej zera.
#   "potw" = do tego MACD nad linia sygnalu (zawrocil w gore).  Spadkowa lustrzanie (wyzszy szczyt ceny, nizszy MACD, nad zerem).
# Rezim: BTC stoi = |zmiana 7 d| < 3% i rozstep 7 d < 10%; dominacja (przyblizenie) = BTC / indeks altow (rowna waga, top 200).
# =====================================================================================================================
import time
T0 = time.time()
del sma720, r30, pod, szer
DYW = {}
Cd = pd.DataFrame(c); Ld = pd.DataFrame(l); Hd = pd.DataFrame(h)
for s in (1, 4, 24):
    N = 12 * s
    M = Cd.ewm(span=12 * s, adjust=False).mean() - Cd.ewm(span=26 * s, adjust=False).mean()
    S = M.ewm(span=9 * s, adjust=False).mean()
    lr = Ld.rolling(N, min_periods=N).min(); lp = Ld.rolling(3 * N, min_periods=3 * N).min().shift(N)
    mr = M.rolling(N, min_periods=N).min(); mp = M.rolling(3 * N, min_periods=3 * N).min().shift(N)
    bull = ((lr < lp) & (mr > mp) & (mr < 0)).to_numpy(); del lr, lp, mr, mp
    hr = Hd.rolling(N, min_periods=N).max(); hp = Hd.rolling(3 * N, min_periods=3 * N).max().shift(N)
    xr = M.rolling(N, min_periods=N).max(); xp = M.rolling(3 * N, min_periods=3 * N).max().shift(N)
    bear = ((hr > hp) & (xr < xp) & (xr > 0)).to_numpy(); del hr, hp, xr, xp
    plus = (M > S).to_numpy(); del M, S
    DYW[s] = dict(bull=bull, potw=bull & plus, bear=bear, plus=plus)
    print(f"MACD skala {s}h: dyw. wzrostowa {100*np.nanmean(bull[start:][UNI[start:]]):.1f}% godzin-monet, "
          f"z potw. {100*np.nanmean((bull & plus)[start:][UNI[start:]]):.1f}%, spadkowa {100*np.nanmean(bear[start:][UNI[start:]]):.1f}%  "
          f"({time.time()-T0:.0f}s)", flush=True)
del Cd, Ld, Hd
NAZ = {1: "1h", 4: "4h", 24: "1d"}

# --- rezim rynku ---
cb = pd.Series(c[:, jb]); hb = pd.Series(h[:, jb]); lb = pd.Series(l[:, jb])
b7 = (cb / cb.shift(168) - 1).to_numpy(); br7 = ((hb.rolling(168).max() - lb.rolling(168).min()) / cb).to_numpy()
# 12.12 v2: dominacja z prawdziwych kapitalizacji: BTC (podaz z harmonogramu), ETH (~120,5 mln), stablecoiny i USDT (DefiLlama, dziennie,
# brane z POPRZEDNIEGO dnia = bez zagladania w przyszlosc). Mianownik = BTC + ETH + stablecoiny (~80-85% rynku; brak drobnych altow).
DOM_ZR = os.environ.get("DOM", "prawdziwa")
if DOM_ZR == "prawdziwa":
    S_ = pd.read_csv("dominacja_stable.csv", parse_dates=["dzien"]).set_index("dzien")
    S_.index = S_.index + pd.Timedelta(days=1)                       # wartosc z dnia D dostepna od D+1 00:00
    S_ = S_.reindex(idx, method="ffill")
    dni_ = ((idx - pd.Timestamp("2023-01-01")) / pd.Timedelta(days=1)).to_numpy()
    pol = pd.Timestamp("2024-04-20"); dpol = (pol - pd.Timestamp("2023-01-01")).days
    btc_pod = 19_247_000 + np.where(dni_ < dpol, 900 * dni_, 900 * dpol + 450 * (dni_ - dpol))
    je = kol.index("ETHUSDT")
    capB = c[:, jb] * btc_pod; capE = c[:, je] * 120.5e6; stb = S_.stable_usd.to_numpy(); usd_t = S_.usdt_usd.to_numpy()
    mian = capB + capE + stb
    dom = capB / mian; usdtD = usd_t / mian
    for y in (2023, 2024, 2025, 2026):
        mm = idx.year == y
        print(f"  {y}: dominacja BTC* {100*np.nanmean(dom[mm]):.1f}%, USDT* {100*np.nanmean(usdtD[mm]):.1f}%", flush=True)
else:
    dom = cb.to_numpy() / ind; usdtD = None
Dm = pd.Series(dom)
d_sma = Dm.rolling(168).mean().to_numpy(); d7 = (Dm / Dm.shift(168) - 1).to_numpy()
with np.errstate(invalid="ignore"):
    BTC_STOI = (np.abs(b7) < 0.03) & (br7 < 0.10)
    REZ = {"BTC_stoi": BTC_STOI,
           "dom_spada(<sr7d)": dom < d_sma, "dom_spada7d<=-2%": d7 <= -0.02,
           "ALT_A: BTC_stoi+dom<sr7d": BTC_STOI & (dom < d_sma), "ALT_B: BTC_stoi+dom7d<=-2%": BTC_STOI & (d7 <= -0.02),
           "dom_rosnie7d>=+2%": d7 >= 0.02}
    if usdtD is not None:
        Ut = pd.Series(usdtD); u_sma = Ut.rolling(168).mean().to_numpy(); u7 = (Ut / Ut.shift(168) - 1).to_numpy()
        REZ.update({"USDT.D_spada(<sr7d)": usdtD < u_sma, "USDT.D_spada7d<=-3%": u7 <= -0.03,
                    "USDT.D_rosnie7d>=+3%": u7 >= 0.03,
                    "ALT_C: BTC_stoi+dom<sr7d+USDT.D<sr7d": BTC_STOI & (dom < d_sma) & (usdtD < u_sma)})
# sprawdzenie tezy: co robia alty w nastepnych 7 dniach w kazdym stanie (przyszlosc TYLKO do raportu)
iF = pd.Series(ind).shift(-168).to_numpy() / ind - 1
cF = np.vstack([c[168:] / c[:-168] - 1, np.full((168, m), np.nan, np.float32)])
with np.errstate(invalid="ignore"):
    strz = np.where(U2, cF >= 0.20, np.nan)                    # moneta +20% w 7 dni
    strz_ud = np.nanmean(strz, axis=1); del strz
    alt_v_btc = iF - (pd.Series(c[:, jb]).shift(-168).to_numpy() / c[:, jb] - 1)
del cF
print("\n=== TEZA: co robia alty w kolejnych 7 dniach (2023-01..2026-10) ===", flush=True)
ok = np.arange(n) >= start; ok &= np.isfinite(iF)
def opis(mask, nm):
    mm = ok & mask
    print(f"  {nm:30s} czasu {100*mm.sum()/ok.sum():5.1f}% | indeks altow 7d: srednio {100*np.nanmean(iF[mm]):+5.1f}% mediana {100*np.nanmedian(iF[mm]):+5.1f}% "
          f"| alty-BTC {100*np.nanmean(alt_v_btc[mm]):+5.1f}% | monet +20%/7d: {100*np.nanmean(strz_ud[mm]):4.1f}%", flush=True)
opis(np.ones(n, bool), "zawsze")
for k_, v_ in REZ.items(): opis(v_, k_)
opis(~BTC_STOI, "BTC sie rusza")

dni = (idx[-1] - idx[start]).days
def portfel_st(P, baza, maks):
    otw, wz, lata, ev = [], np.zeros(len(P), bool), {}, []
    for i, (f, ex, r, st) in enumerate(zip(P.f.to_numpy(), P.ex.to_numpy(), P.r.to_numpy(), P.st.to_numpy())):
        otw = [x for x in otw if x > f]
        if len(otw) < maks:
            otw.append(ex); wz[i] = True; usd = baza * st * r / 100; y = idx[f].year
            lata[y] = lata.get(y, 0) + usd; ev.append((ex, usd))
    ev.sort(); e0 = np.concatenate([[1000], 1000 + np.cumsum([x for _, x in ev])])
    return wz, lata, (e0 / np.maximum.accumulate(e0) - 1).min() * 100, e0[-1]
WYN = []
def ocen(grupa, nazwa, P, baza, maks):
    if len(P) < 20: print(f"  {grupa} | {nazwa}: za malo ({len(P)})", flush=True); return
    P = P.assign(_los=np.random.default_rng(7).random(len(P))).sort_values(["f", "_los"]).reset_index(drop=True)
    wz, lata, dd, kon = portfel_st(P, baza, maks); Q = P[wz]; r = Q.r.to_numpy(); rk = idx[Q.f.to_numpy()].year
    usd = baza * Q.st.to_numpy() * r / 100
    WYN.append(dict(grupa=grupa, wariant=nazwa, syg=len(P), tx=len(Q), TxPD=round(len(Q) / dni, 2), WR=round(100 * (r > 0).mean(), 1),
        sr=round(r.mean(), 2), med=round(np.median(r), 2), PF=round(usd[usd > 0].sum() / max(-usd[usd < 0].sum(), 1e-9), 2),
        najg=round(r.min(), 1), zysk_usd_rok=round((kon - 1000) / lat), spadek=round(dd, 1),
        **{f"p{y}": round(lata.get(y, 0)) for y in (2023, 2024, 2025, 2026)},
        **{f"WR{y}": round(100 * (r[rk == y] > 0).mean()) if (rk == y).any() else np.nan for y in (2023, 2024, 2025, 2026)}))
    w = WYN[-1]; print(f"  {grupa} | {nazwa}: tx {w['tx']} TxPD {w['TxPD']} WR {w['WR']} sr {w['sr']} zysk/rok {w['zysk_usd_rok']} spadek {w['spadek']} "
                       f"lata {w['p2023']}/{w['p2024']}/{w['p2025']}/{w['p2026']} ({time.time()-T0:.0f}s)", flush=True)

# ---------------- 1) LONG: DEV i SNP z filtrem MACD / rezimu ----------------
with np.errstate(invalid="ignore", divide="ignore"):
    rp = roz / c
    rank_r = pd.DataFrame(np.where(UNI, rp, np.nan)).rank(axis=1, pct=True).to_numpy()
PENL = 0.2
EL = {"DEV": UNI & np.isfinite(rank_r) & (rank_r >= 0.7) & np.isfinite(c), "SNP": UNI & np.isfinite(c)}
def long_sys(sys_, filtr=None, potw=None, potw_h=24):
    """filtr: maska [n,m] — zlecenie aktywne w godzinie g tylko gdy filtr[g-1] (stan z zamknietej swiecy).
       potw: maska — po dotknieciu limitu czekaj do potw_h godzin na potw[g]; wejscie po otwarciu g+1 (1 noga)."""
    out = []; EM = EL[sys_]
    for j in range(m):
        E = np.flatnonzero(EM[:, j]); E = E[(E >= start) & (E < n - 130)]
        if len(E) == 0: continue
        t = E[0]
        while True:
            q = np.searchsorted(E, t)
            if q >= len(E): break
            t = int(E[q]); cc0 = c[t, j]
            if sys_ == "DEV":
                D = min(max(0.14, 1.5 * rp[t, j]), 0.9); l1, l2, w2 = cc0 * (1 - D), cc0 * (1 - 1.5 * D), 2.0
            else:
                l1, l2, w2 = cc0 - 2 * roz[t, j], cc0 - 3 * roz[t, j], 1.0
            if l1 <= 0 or (sys_ == "DEV" and D >= 0.9): t += 24; continue
            traf = l[t + 1:t + 25, j] <= l1 * (1 - PENL / 100)
            if filtr is not None: traf &= filtr[t:t + 24, j]
            if not traf.any(): t += 24; continue
            f = t + 1 + int(np.argmax(traf))
            if potw is not None:
                pp = np.flatnonzero(potw[f:f + potw_h, j])
                if len(pp) == 0: t = f + 1; continue
                g = f + int(pp[0])
                if not np.isfinite(o[g + 1, j]): t = g + 1; continue
                nogi = [(o[g + 1, j] * 1.001, 1.0)]; f = g + 1
            else:
                nogi = [(l1, 1.0)]
            Hz = 48 if sys_ == "DEV" else 24
            ex = min(f + Hz, n - 1); ll = l[f:ex + 1, j]; cc = c[f:ex + 1, j]; okk = np.isfinite(cc)
            if not okk.all():
                q2 = int(np.argmin(okk)); ll, cc = ll[:q2], cc[:q2]
            if len(cc) == 0: t = f + 1; continue
            if potw is None and (ll <= l2 * (1 - PENL / 100)).any(): nogi.append((l2, w2))
            st = sum(w for _, w in nogi); sr_e = sum(e * w for e, w in nogi) / st
            ex = f + len(cc) - 1; wyj = cc[-1]
            if sys_ == "SNP" and wyj < sr_e:                       # czeka do 24 h na powrot do zera
                hh2 = h[ex + 1:ex + 25, j]; bk = np.flatnonzero(hh2 >= sr_e)
                if len(bk): ex = ex + 1 + int(bk[0]); wyj = sr_e
                else:
                    cz = c[ex + 1:ex + 25, j]; cz = cz[np.isfinite(cz)]
                    if len(cz): ex = ex + len(cz); wyj = cz[-1]
            fund = float(FRc[min(ex + 1, n), j] - FRc[f, j]) * 100
            r = sum(w * ((wyj / e - 1) * 100 - KOSZT - fund) for e, w in nogi) / st
            out.append((t, f, ex, j, r, st)); t = ex + 1
    return pd.DataFrame(out, columns=["t", "f", "ex", "j", "r", "st"])

print("\n=== 1) LONG z filtrem ===", flush=True)
for sys_, baza, maks in (("DEV", 50.0, 10), ("SNP", 100.0, 5)):
    ocen(sys_, "BAZA (jak dzis)", long_sys(sys_), baza, maks)
    for s in (1, 4, 24):
        ocen(sys_, f"tylko przy dyw. wzrostowej {NAZ[s]}", long_sys(sys_, filtr=DYW[s]["bull"]), baza, maks)
        ocen(sys_, f"tylko przy dyw. {NAZ[s]} + MACD w gore", long_sys(sys_, filtr=DYW[s]["potw"]), baza, maks)
        ocen(sys_, f"pomin przy dyw. spadkowej {NAZ[s]}", long_sys(sys_, filtr=~DYW[s]["bear"]), baza, maks)
    for s in (1, 4):
        ocen(sys_, f"po dotknieciu czekaj na dyw.+MACD w gore {NAZ[s]}", long_sys(sys_, potw=DYW[s]["potw"], potw_h=24 * (1 if s == 1 else 2)), baza, maks)
        ocen(sys_, f"po dotknieciu czekaj na MACD w gore {NAZ[s]}", long_sys(sys_, potw=DYW[s]["plus"], potw_h=24 * (1 if s == 1 else 2)), baza, maks)
    for k_, v_ in REZ.items():
        ocen(sys_, f"tylko gdy {k_}", long_sys(sys_, filtr=np.repeat(v_[:, None], m, axis=1)), baza, maks)
        ocen(sys_, f"pomin gdy {k_}", long_sys(sys_, filtr=np.repeat(~v_[:, None], m, axis=1)), baza, maks)

# ---------------- 2) SHORT (jak w ZBR: wybicie 7 d, bramka, cel -5%, max 168 h) z filtrem ----------------
BAZA_S = (c < lo7) & U2 & BR["ind<sr168&720"][:, None]
def short_sim(SIG, tp=5, HMAX=168):
    out = []
    for j in range(m):
        if j == jb: continue
        last = -1
        for t in np.flatnonzero(SIG[:, j]):
            if t <= last or t < start or t >= n - 30 or not np.isfinite(o[t + 1, j]): continue
            e, f = o[t + 1, j] * 0.999, t + 1
            ex = min(f + HMAX - 1, n - 1); ll, cc = l[f:ex + 1, j], c[f:ex + 1, j]; okk = np.isfinite(cc)
            if not okk.all():
                q = int(np.argmin(okk)); ll, cc = ll[:q], cc[:q]
            if len(cc) == 0: continue
            hit = ll <= e * (1 - tp / 100)
            if hit.any(): exx = f + int(np.argmax(hit)); r = tp - KOSZT
            else: exx = f + len(cc) - 1; r = (e / cc[-1] - 1) * 100 - KOSZT
            r += float(FRc[exx + 1, j] - FRc[f, j]) * 100
            out.append((t, f, exx, j, r, 1.0)); last = exx
    return pd.DataFrame(out, columns=["t", "f", "ex", "j", "r", "st"])
print("\n=== 2) SHORT z filtrem (stawka 200 $, max 5) ===", flush=True)
ocen("SHORT", "BAZA (jak dzis)", short_sim(BAZA_S), 200.0, 5)
for s in (1, 4, 24):
    ocen("SHORT", f"pomin przy dyw. wzrostowej {NAZ[s]}", short_sim(BAZA_S & ~DYW[s]["bull"]), 200.0, 5)
    ocen("SHORT", f"tylko gdy MACD pod sygnalem {NAZ[s]}", short_sim(BAZA_S & ~DYW[s]["plus"]), 200.0, 5)
    ocen("SHORT", f"tylko po dyw. spadkowej {NAZ[s]} (ost. 3 dni)", short_sim(BAZA_S & (pd.DataFrame(DYW[s]["bear"]).rolling(72, min_periods=1).max().to_numpy() > 0)), 200.0, 5)
for k_, v_ in REZ.items():
    ocen("SHORT", f"pomin gdy {k_}", short_sim(BAZA_S & ~v_[:, None]), 200.0, 5)
    ocen("SHORT", f"tylko gdy {k_}", short_sim(BAZA_S & v_[:, None]), 200.0, 5)

# ---------------- 3) NOWY LONG: BTC stoi + dominacja spada + dywergencja na alcie ----------------
def long_sim(SIG, tp, HMAX):
    out = []
    for j in range(m):
        if j == jb: continue
        last = -1
        for t in np.flatnonzero(SIG[:, j]):
            if t <= last or t < start or t >= n - HMAX - 2 or not np.isfinite(o[t + 1, j]): continue
            e, f = o[t + 1, j] * 1.001, t + 1
            ex = min(f + HMAX - 1, n - 1); hh_, cc = h[f:ex + 1, j], c[f:ex + 1, j]; okk = np.isfinite(cc)
            if not okk.all():
                q = int(np.argmin(okk)); hh_, cc = hh_[:q], cc[:q]
            if len(cc) == 0: continue
            hit = hh_ >= e * (1 + tp / 100) if tp else np.zeros(len(cc), bool)
            if hit.any(): exx = f + int(np.argmax(hit)); r = tp - KOSZT
            else: exx = f + len(cc) - 1; r = (cc[-1] / e - 1) * 100 - KOSZT
            r -= float(FRc[exx + 1, j] - FRc[f, j]) * 100
            out.append((t, f, exx, j, r, 1.0)); last = exx
    return pd.DataFrame(out, columns=["t", "f", "ex", "j", "r", "st"])
print("\n=== 3) NOWY LONG na altach (stawka 100 $, max 10) ===", flush=True)
WYJ = [("cel +5% / max 72 h", 5, 72), ("cel +10% / max 72 h", 10, 72), ("cel +10% / max 168 h", 10, 168),
       ("trzymaj 48 h", None, 48), ("trzymaj 168 h", None, 168)]
BRAMKI = {"bez bramki": np.ones(n, bool), "ALT_A": REZ["ALT_A: BTC_stoi+dom<sr7d"], "ALT_B": REZ["ALT_B: BTC_stoi+dom7d<=-2%"]}
if "ALT_C: BTC_stoi+dom<sr7d+USDT.D<sr7d" in REZ: BRAMKI["ALT_C"] = REZ["ALT_C: BTC_stoi+dom<sr7d+USDT.D<sr7d"]
for s in (1, 4, 24):
    # sygnal = PIERWSZA godzina, w ktorej pojawia sie dyw.+MACD w gore (nie kazda godzina trwania)
    pw = DYW[s]["potw"]; nowy = pw & ~np.vstack([np.zeros((1, m), bool), pw[:-1]])
    for bn, bm in BRAMKI.items():
        for wn, tp, HM in WYJ:
            ocen(f"NOWY dyw.{NAZ[s]}", f"{bn} | {wn}", long_sim(nowy & U2 & bm[:, None], tp, HM), 100.0, 10)
# sama bramka bez dywergencji: kup 10 najsilniejszych altow z 7 d w chwili wejscia w stan (kontrola "czy rezim sam niesie")
for bn in [b for b in BRAMKI if b != "bez bramki"]:
    bm = BRAMKI[bn]; wej = bm & ~np.concatenate([[False], bm[:-1]])
    with np.errstate(invalid="ignore"):
        r7c = np.vstack([np.full((168, m), np.nan, np.float32), c[168:] / c[:-168] - 1]); r7c[~U2] = np.nan
        rk7 = pd.DataFrame(r7c).rank(axis=1, ascending=False).to_numpy()
    for nm_, sel in (("10 najsilniejszych 7 d", rk7 <= 10), ("10 najslabszych 7 d", pd.DataFrame(r7c).rank(axis=1).to_numpy() <= 10)):
        for wn, tp, HM in WYJ:
            ocen("KONTROLA bramki", f"{bn} start stanu, {nm_} | {wn}", long_sim(sel & wej[:, None] & U2, tp, HM), 100.0, 10)
    del r7c, rk7

R = pd.DataFrame(WYN); R["min_rok"] = R[["p2023", "p2024", "p2025", "p2026"]].min(axis=1); R.to_csv("macd.csv", index=False)
pd.set_option("display.width", 320); pd.set_option("display.max_rows", 900); pd.set_option("display.max_columns", 40)
for g in R.grupa.unique():
    print(f"\n=== {g} ===\n" + R[R.grupa == g].to_string(index=False))
print(f"\nczas {time.time()-T0:.0f}s")
