#!/usr/bin/env python3
"""KNYFY NA SHORT (2026-12-09) — poprawki do wdrozonego shorta (wybicie7d, bramka ind<sr168&720, max 168 h).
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


def portfel(P, stawka=200.0, maks=5):
    otw, wz, sal, szczyt, mdd, lata = [], np.zeros(len(P), bool), 1000.0, 1000.0, 0.0, {}
    for i, (f, ex, r) in enumerate(zip(P.f.to_numpy(), P.ex.to_numpy(), P.r.to_numpy())):
        zost = []
        for (e2, r2, y2) in otw:
            if e2 <= f: sal += stawka * r2 / 100; lata[y2] = lata.get(y2, 0) + stawka * r2 / 100
            else: zost.append((e2, r2, y2))
        otw = zost; szczyt = max(szczyt, sal); mdd = min(mdd, sal - szczyt)
        if len(otw) < maks: otw.append((ex, r, idx[f].year)); wz[i] = True
    for (e2, r2, y2) in otw: sal += stawka * r2 / 100; lata[y2] = lata.get(y2, 0) + stawka * r2 / 100
    return sal, mdd, wz, lata


# ---------- 09.12: knyfy ----------
r7 = np.vstack([np.full((168, m), np.nan, np.float32), (c[168:] / c[:-168] - 1)])
r24 = np.vstack([np.full((24, m), np.nan, np.float32), (c[24:] / c[:-24] - 1)])
f24 = np.vstack([np.full((24, m), 0, np.float32), FRc[25:n + 1] - FRc[1:n - 23]])      # suma fundingu z ostatnich 24 h (ulamek)
pod = c / lo7 - 1                                                                       # jak gleboko pod dolkiem 7 dni
btc_pod = c[:, jb] < sma168[:, jb]
BAZA = (c < lo7) & U2 & BR["ind<sr168&720"][:, None]
with np.errstate(invalid="ignore"):
    FILTRY = {
        "brak": np.ones((n, m), bool),
        "spad7d>-20%": r7 > -0.20, "spad7d>-30%": r7 > -0.30, "spad7d>-40%": r7 > -0.40,
        "spad24h>-10%": r24 > -0.10, "spad24h>-20%": r24 > -0.20,
        "pod_dolkiem<3%": pod > -0.03, "pod_dolkiem<6%": pod > -0.06,
        "funding24h>=-0,05%": f24 >= -0.0005, "funding24h>=0": f24 >= 0,
        "BTC<sr168": np.repeat(btc_pod[:, None], m, axis=1),
        "slabe30%": SLABA,
    }
WEJ = {"od_razu": None, "odbicie+0,5rozst": 0.5, "odbicie+1rozst": 1.0}
CELE = (5, 7, 10, 15)
HMAX = 168

def sim(SIG, tp, k):
    out = []
    for j in range(m):
        if j == jb: continue
        last = -1
        for t in np.flatnonzero(SIG[:, j]):
            if t <= last or t < start or t >= n - 30: continue
            if k is None:
                if not np.isfinite(o[t + 1, j]): continue
                e, f, s = o[t + 1, j] * 0.999, t + 1, t + 1
            else:
                lim = c[t, j] + k * roz[t, j]; okno = h[t + 1:t + 25, j]; traf = okno >= lim * (1 + PEN / 100)
                if not traf.any(): continue
                f = t + 1 + int(np.argmax(traf)); e, s = lim, f + 1      # wynik od nastepnej godziny (ostroznie)
            ex = min(f + HMAX - 1, n - 1); ll, cc = l[s:ex + 1, j], c[s:ex + 1, j]; ok = np.isfinite(cc)
            if not ok.all():
                q = int(np.argmin(ok)); ll, cc = ll[:q], cc[:q]
            if len(cc) == 0: continue
            hit = ll <= e * (1 - tp / 100)
            if hit.any():
                q = int(np.argmax(hit)); exx = s + q; r = tp - KOSZT + float(FRc[exx + 1, j] - FRc[f, j]) * 100; tr = True
            else:
                exx = s + len(cc) - 1; r = (e / cc[-1] - 1) * 100 - KOSZT + float(FRc[exx + 1, j] - FRc[f, j]) * 100; tr = False
            out.append((t, f, exx, j, r, tr)); last = exx
    return pd.DataFrame(out, columns=["t", "f", "ex", "j", "r", "traf"]).sort_values("f").reset_index(drop=True)

dni = (idx[-1] - idx[start]).days
wiersze = []
def ocen(nazwa, P, tp, wej, fil):
    if len(P) < 30: return
    sal, mdd, wz, lata = portfel(P); W = P[wz]; r = W.r.to_numpy(); rk = idx[W.f.to_numpy()].year
    ev = sorted(zip(W.ex, 200 * r / 100)); eq = 1000 + np.cumsum([x for _, x in ev])
    e0 = np.concatenate([[1000], eq]); dd = (e0 / np.maximum.accumulate(e0) - 1).min() * 100
    wiersze.append(dict(wej=wej, cel=tp, filtr=fil, syg=len(P), wziete=len(W), TxPD=round(len(W) / dni, 2),
        WR=round(100 * (r > 0).mean(), 1), do_celu=round(100 * W.traf.mean(), 1), sr=round(r.mean(), 2), med=round(np.median(r), 2),
        PF=round(r[r > 0].sum() / max(-r[r < 0].sum(), 1e-9), 2), najg=round(r.min(), 1),
        gorsze20=round(100 * (r < -20).mean(), 1), rocznie=round((sal / 1000 - 1) * 100 / lat, 1), spadek=round(dd, 1),
        **{f"p{y}": round(lata.get(y, 0) / 10, 1) for y in (2023, 2024, 2025, 2026)},
        **{f"WR{y}": round(100 * (r[rk == y] > 0).mean(), 0) if (rk == y).any() else np.nan for y in (2023, 2024, 2025, 2026)}))

# 1) pojedyncze knyfy: kazdy filtr x kazdy cel x kazde wejscie
for wn, k in WEJ.items():
    for tp in CELE:
        for fn, F in FILTRY.items():
            P = sim(BAZA & F, tp, k); ocen(None, P, tp, wn, fn)
        print(f"{wn} cel{tp} gotowe", flush=True)
R = pd.DataFrame(wiersze)
# 2) polaczenia: najlepsze 4 filtry (wg rocznie przy celu 10, od razu) parami, przy wszystkich celach
rodz = lambda s: s.split(">")[0].split("<")[0]                   # jedna rodzina filtra w parze (np. nie spad7d -30 z -40)
b = []
for s in R[(R.wej == "od_razu") & (R.cel == 10) & (R.filtr != "brak")].sort_values("rocznie", ascending=False).filtr:
    if rodz(s) not in [rodz(x) for x in b]: b.append(s)
    if len(b) == 4: break
print("do polaczen:", b, flush=True)
for i in range(len(b)):
    for jx in range(i + 1, len(b)):
        for tp in CELE:
            P = sim(BAZA & FILTRY[b[i]] & FILTRY[b[jx]], tp, None); ocen(None, P, tp, "od_razu", b[i] + " + " + b[jx])
R = pd.DataFrame(wiersze); R["min_rok"] = R[["p2023", "p2024", "p2025", "p2026"]].min(axis=1)
R.to_csv("knyfy.csv", index=False)
pd.set_option("display.width", 300); pd.set_option("display.max_rows", 900); pd.set_option("display.max_columns", 40)
print("\n=== BAZA (wdrozony: od razu, cel 10, bez filtra) ===\n" + R[(R.wej == "od_razu") & (R.cel == 10) & (R.filtr == "brak")].to_string(index=False))
print("\n=== wszystkie ===\n" + R.to_string(index=False))
print("\n=== top 25 wg zysku rocznie ===\n" + R.nlargest(25, "rocznie").to_string(index=False))
print("\n=== top 25 wg WR (min 0,3 tx/dzien) ===\n" + R[R.TxPD >= 0.3].nlargest(25, "WR").to_string(index=False))
print("\n=== top 25 wg najgorszego roku ===\n" + R.nlargest(25, "min_rok").to_string(index=False))
