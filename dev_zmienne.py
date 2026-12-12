#!/usr/bin/env python3
"""DEV NA ZMIENNYCH MONETACH (2026-12-12) — uzytkowniczka: "BTW bardzo zmienny, niech DEV wchodzi nizej na takich".
DEV stawia kupno STALE 14% pod cena (dokladka 21%, 2x stawka), trzyma 48 h. Na monecie o rozstepie 14 h ~23% (BTW) 14% to zwykle
wahanie. Warianty: glebokosc = max(14%, k x rozstep 14 h) dla k 1,5/2/3 oraz pominiecie najzmienniejszych 5/10/20% monet.
Przyblizenie DEV: zlecenia "siatki" (moneta w gornych 30% zmiennosci godziny), odnawiane co 24 h; sygnaly F+S pominiete.
Poprzednio: KNYFY NA SHORT (2026-12-09) — poprawki do wdrozonego shorta (wybicie7d, bramka ind<sr168&720, max 168 h).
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



# ---------------- DEV: zmienne monety ----------------
with np.errstate(invalid="ignore", divide="ignore"):
    rp = roz / c                                                   # rozstep 14 h jako ulamek ceny
    rank_r = pd.DataFrame(np.where(UNI, rp, np.nan)).rank(axis=1, pct=True).to_numpy()
PENL = 0.2          # long: cena musi zejsc 0,2% pod limit (samo dotkniecie = falszywe wypelnienie)
TRZ = 48
def dev(D0, k, rmin, rmax):
    out = []
    for j in range(m):
        t = start
        while t < n - TRZ - 30:
            if not (UNI[t, j] and np.isfinite(rank_r[t, j]) and rmin <= rank_r[t, j] <= rmax and np.isfinite(c[t, j])): t += 1; continue
            D = max(D0, k * rp[t, j]) if k else D0
            if D >= 0.9: t += 24; continue
            l1 = c[t, j] * (1 - D); l2 = c[t, j] * (1 - 1.5 * D)
            okno = l[t + 1:t + 25, j]; traf = okno <= l1 * (1 - PENL / 100)
            if not traf.any(): t += 24; continue
            f = t + 1 + int(np.argmax(traf)); ex = min(f + TRZ, n - 1)
            ll = l[f:ex + 1, j]; cc = c[f:ex + 1, j]; ok = np.isfinite(cc)
            if not ok.all():
                q = int(np.argmin(ok)); ll, cc = ll[:q], cc[:q]
            if len(cc) == 0: t = f + 1; continue
            ex = f + len(cc) - 1; wyj = cc[-1]
            fund = float(FRc[ex + 1, j] - FRc[f, j]) * 100
            nogi = [(l1, 1.0)]
            if (ll <= l2 * (1 - PENL / 100)).any(): nogi.append((l2, 2.0))
            st = sum(w for _, w in nogi); r = sum(w * ((wyj / e - 1) * 100 - KOSZT - fund) for e, w in nogi) / st
            dno = (ll.min() / l1 - 1) * 100
            out.append((t, f, ex, j, r, st, D * 100, rp[t, j] * 100, dno)); t = ex + 1
    return pd.DataFrame(out, columns=["t", "f", "ex", "j", "r", "st", "D", "roz", "dno"]).sort_values("f").reset_index(drop=True)

def portfel_dev(P, baza=50.0, maks=10):
    otw, wz, sal, lata, ev = [], np.zeros(len(P), bool), 1000.0, {}, []
    for i, (f, ex, r, st) in enumerate(zip(P.f.to_numpy(), P.ex.to_numpy(), P.r.to_numpy(), P.st.to_numpy())):
        otw = [x for x in otw if x > f]
        if len(otw) < maks:
            otw.append(ex); wz[i] = True; usd = baza * st * r / 100; y = idx[f].year
            lata[y] = lata.get(y, 0) + usd; ev.append((ex, usd))
    ev.sort(); e0 = np.concatenate([[1000], 1000 + np.cumsum([x for _, x in ev])])
    return wz, lata, (e0 / np.maximum.accumulate(e0) - 1).min() * 100, e0[-1]

dni = (idx[-1] - idx[start]).days; W = []
WAR = [("BAZA 14% (jak DEV)", 0.14, 0, 0.70, 1.0),
       ("max(14%, 1,5x rozst.)", 0.14, 1.5, 0.70, 1.0), ("max(14%, 2x rozst.)", 0.14, 2.0, 0.70, 1.0), ("max(14%, 3x rozst.)", 0.14, 3.0, 0.70, 1.0),
       ("14%, bez 5% najzmienniejszych", 0.14, 0, 0.70, 0.95), ("14%, bez 10% najzmienniejszych", 0.14, 0, 0.70, 0.90),
       ("14%, bez 20% najzmienniejszych", 0.14, 0, 0.70, 0.80),
       ("max(14%, 2x rozst.), bez 5%", 0.14, 2.0, 0.70, 0.95)]
for nazwa, D0, k_, a, b in WAR:
    P = dev(D0, k_, a, b); wz, lata, dd, kon = portfel_dev(P); Q = P[wz]; r = Q.r.to_numpy(); rk = idx[Q.f.to_numpy()].year
    usd = 50 * Q.st.to_numpy() * r / 100
    zm = Q[Q.roz >= 15]                                   # monety typu BTW (rozstep 14 h >= 15%)
    W.append(dict(wariant=nazwa, tx=len(Q), TxPD=round(len(Q) / dni, 2), WR=round(100 * (r > 0).mean(), 1), sr=round(r.mean(), 2),
        med=round(np.median(r), 2), PF=round(usd[usd > 0].sum() / max(-usd[usd < 0].sum(), 1e-9), 2), najg=round(r.min(), 1),
        gorsze20=round(100 * (r < -20).mean(), 1), dno_med=round(Q.dno.median(), 1), dno_9_10=round(Q.dno.quantile(0.1), 1),
        zysk_usd_rok=round((kon - 1000) / lat), spadek=round(dd, 1),
        **{f"p{y}": round(lata.get(y, 0)) for y in (2023, 2024, 2025, 2026)},
        **{f"WR{y}": round(100 * (r[rk == y] > 0).mean()) if (rk == y).any() else np.nan for y in (2023, 2024, 2025, 2026)},
        zmienne_tx=len(zm), zmienne_WR=round(100 * (zm.r > 0).mean(), 0) if len(zm) else np.nan, zmienne_sr=round(zm.r.mean(), 2) if len(zm) else np.nan))
    print(W[-1], flush=True)
R = pd.DataFrame(W); R.to_csv("dev_zmienne.csv", index=False)
pd.set_option("display.width", 320); pd.set_option("display.max_columns", 40)
print("\n=== DEV: glebokosc na zmiennych monetach (stawka 50 $ + dokladka 100 $, max 10 naraz, x1, koszt 0,2%, funding) ===")
print(R.to_string(index=False))
