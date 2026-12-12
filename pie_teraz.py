#!/usr/bin/env python3
"""PIEVERSE TERAZ (2026-12-12): sytuacje jak dzis (7 d +45..65%, wahania 14 h 10..20%, 10..15% pod szczytem 7 d) i co dalej w 7 dni. Baza danych wspolna z knyfy.py:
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
r7 = np.vstack([np.full((168, m), np.nan, np.float32), c[168:] / c[:-168] - 1])
with np.errstate(invalid="ignore", divide="ignore"):
    rp = roz / c; hi7 = pd.DataFrame(h).rolling(168, min_periods=168).max().to_numpy(); ps = 1 - c / hi7
    M = (wiek >= 720) & (r7 >= 0.45) & (r7 <= 0.65) & (rp >= 0.10) & (rp <= 0.20) & (ps >= 0.10) & (ps <= 0.15)
WE, TERAZ = 4.46, 4.2849
up_we = WE / TERAZ - 1; up_sz = 4.9012 / TERAZ - 1
rows = []
for j in range(m):
    if j == jb: continue
    last = -10**9
    for t in np.flatnonzero(M[:, j]):
        if t < start or t >= n - 170 or t - last < 168: continue
        last = t; e = c[t, j]; H_ = h[t + 1:t + 169, j]; L_ = l[t + 1:t + 169, j]; C_ = c[t + 1:t + 169, j]
        if not np.isfinite(C_).all(): continue
        d = dict(rok=idx[t].year)
        for p in (5, 10, 15, 20, 30):
            q = np.flatnonzero(L_ <= e * (1 - p / 100)); d[f"d{p}"] = q[0] if len(q) else 999
        for nm, u in (("we", up_we), ("sz", up_sz), ("u10", 0.10), ("u20", 0.20)):
            q = np.flatnonzero(H_ >= e * (1 + u)); d[nm] = q[0] if len(q) else 999
        for hh in (24, 72, 168): d[f"c{hh}"] = (C_[hh - 1] / e - 1) * 100
        rows.append(d)
D = pd.DataFrame(rows); N = len(D)
print(f"\nSYTUACJI JAK DZIS: {N} (monet {D.shape[0]}), lata: {D.rok.value_counts().sort_index().to_dict()}")
print(f"Od ceny teraz {TERAZ}: Twoje wejscie {WE} = +{100*up_we:.1f}%, szczyt 4,9012 = +{100*up_sz:.1f}%")
for p in (5, 10, 15, 20, 30): print(f"  w 7 dni zejdzie o {p}% (do {TERAZ*(1-p/100):.3f}): {100*(D[f'd{p}']<999).mean():.0f}%")
for nm, op in (("we", f"wroci do Twojego wejscia {WE}"), ("u10", f"+10% ({TERAZ*1.1:.3f})"), ("sz", "przebije szczyt 4,901"), ("u20", f"+20% ({TERAZ*1.2:.3f})")):
    print(f"  w 7 dni {op}: {100*(D[nm]<999).mean():.0f}%")
for p in (5, 10, 20):
    print(f"  CO PIERWSZE: -{p}% zanim {WE}: {100*((D[f'd{p}']<D.we)).mean():.0f}% | {WE} zanim -{p}%: {100*((D.we<D[f'd{p}'])).mean():.0f}% | zadne: {100*((D.we==999)&(D[f'd{p}']==999)).mean():.0f}%")
for hh in (24, 72, 168):
    x = D[f"c{hh}"]; print(f"  cena po {hh} h: mediana {x.median():+.1f}% ({TERAZ*(1+x.median()/100):.3f}), nizej niz teraz {100*(x<0).mean():.0f}%, nizej niz {WE}: {100*(x < 100*up_we).mean():.0f}%, 1/4 najgorszych {x.quantile(0.75):+.1f}%, 1/4 najlepszych {x.quantile(0.25):+.1f}%")
