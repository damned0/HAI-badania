#!/usr/bin/env python3
"""SYSTEM NA RYNEK SPADKOWY — SHORT WLACZANY STANEM RYNKU (2026-12-04). Pomiar 8 (short_pelne): short bez warunku zarabia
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

def wynik(e, f, j, Hh_, tp):
    ex = min(f + Hh_, n - 1); sl = slice(f + 1, ex + 1)
    ll, cc = l[sl, j], c[sl, j]; ok = np.isfinite(cc)
    if not ok.all():
        k = int(np.argmin(ok)); ll, cc = ll[:k], cc[:k]
        if len(cc) == 0: return None
    fund = float(FRc[min(f + len(cc) + 1, n), j] - FRc[f + 1, j]) * 100
    if tp:
        hit = ll <= e * (1 - tp / 100)
        if hit.any(): k = int(np.argmax(hit)); return tp - KOSZT + float(FRc[f + k + 2, j] - FRc[f + 1, j]) * 100, f + k + 1
    return (e / cc[-1] - 1) * 100 - KOSZT + fund, f + len(cc)

def generuj(wej, Hh_, tp):
    out = []
    for j in range(m):
        if j == jb: continue
        t = start
        while t < n - 30:
            if not U2[t, j] or not np.isfinite(c[t, j]): t += 1; continue
            if wej == "wybicie7d":
                if not (c[t, j] < lo7[t, j]) or not np.isfinite(o[t + 1, j]): t += 1; continue
                e, f = o[t + 1, j] * 0.999, t + 1          # wejscie po otwarciu (short: sprzedaz troche nizej)
                ex = min(f + Hh_ - 1, n - 1); sl = slice(f, ex + 1)
                ll, cc = l[sl, j], c[sl, j]; ok = np.isfinite(cc)
                if not ok.all():
                    k = int(np.argmin(ok)); ll, cc = ll[:k], cc[:k]
                if len(cc) == 0: t += 1; continue
                fund = float(FRc[min(f + len(cc), n), j] - FRc[f, j]) * 100
                r, exx = None, f + len(cc) - 1
                if tp:
                    hit = ll <= e * (1 - tp / 100)
                    if hit.any(): k = int(np.argmax(hit)); r, exx = tp - KOSZT + float(FRc[f + k + 1, j] - FRc[f, j]) * 100, f + k
                if r is None: r = (e / cc[-1] - 1) * 100 - KOSZT + fund
                out.append((t, f, exx, j, r)); t = exx + 1; continue
            k_ = 1.0 if wej == "odb1" else 2.0
            lim = c[t, j] + k_ * roz[t, j]
            okno = h[t + 1:t + 25, j]; traf = okno >= lim * (1 + PEN / 100)
            if not traf.any(): t += 24; continue
            f = t + 1 + int(np.argmax(traf)); w = wynik(lim, f, j, Hh_, tp)
            if w is None: t = f + 1; continue
            out.append((t, f, w[1], j, w[0])); t = w[1] + 1
    return pd.DataFrame(out, columns=["t", "f", "ex", "j", "r"]).sort_values("f").reset_index(drop=True)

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

WYBOR = os.environ.get("WYBOR", "")
if WYBOR:      # 04.12 sprawdzenie wybranych wariantow: "wej:H:cel:bramka:moneta" oddzielone spacja
    wiek_d = wiek / 24
    for w in WYBOR.split():
        wej, Hh_, tp, bn, mn = w.split(":"); Hh_, tp = int(Hh_), int(tp)
        G = generuj(wej, Hh_, tp); tt, jj = G.t.to_numpy(), G.j.to_numpy()
        sel = BR[bn][tt] & (SLABA[tt, jj] if mn == "slabe30%" else True)
        P = G[sel].reset_index(drop=True); sal, mdd, wz, lata = portfel(P)
        P["wziete"] = wz; P["sym"] = [kol[j] for j in P.j]; P["martwa"] = P.sym.isin(MARTWE); P["czas"] = idx[P.f.to_numpy()]
        P["wiek_d"] = wiek_d[P.t.to_numpy(), P.j.to_numpy()]
        # indeks altow w tym samym oknie (short: zysk gdy indeks spada)
        P["rynek"] = (1 - ind[P.ex.to_numpy()] / ind[P.f.to_numpy()]) * 100
        P.to_csv("spr_" + "".join(ch_ if ch_.isalnum() else "_" for ch_ in w) + ".csv", index=False)
        W_ = P[P.wziete]; r = W_.r.to_numpy()
        # saldo krok po kroku (stala stawka 200) i spadek % od szczytu
        ev = sorted([(e, 200 * x / 100) for e, x in zip(W_.ex, W_.r)]); eq = 1000 + np.cumsum([x for _, x in ev])
        szc = np.maximum.accumulate(np.concatenate([[1000], eq])); dd = ((np.concatenate([[1000], eq]) / szc) - 1).min() * 100
        mies = W_.groupby(W_.czas.dt.to_period("M")).r.sum() * 0.2      # % startowego 1000 w miesiacu (stawka 200)
        so = np.sort(r)[::-1]; k1 = max(1, len(r) // 100)
        print(f"\n######## {w}: wziete {len(W_)} (z {len(P)}), WR {100*(r>0).mean():.1f}%, sr {r.mean():+.2f}%, PF {r[r>0].sum()/-r[r<0].sum():.2f}")
        print(f"  spadek salda od szczytu {dd:.1f}% | miesiecy na plusie {100*(mies>0).mean():.0f}% z {len(mies)} | najgorszy miesiac {mies.min():+.1f}% | najlepszy {mies.max():+.1f}%")
        print(f"  zysk bez najlepszego 1% transakcji: sr {so[k1:].mean():+.2f}% | najgorsza tx {r.min():+.1f}% | najlepsza {r.max():+.1f}%")
        print(f"  martwe monety: {W_.martwa.mean()*100:.0f}% tx, sr {W_.r[W_.martwa].mean():+.2f}% | zywe sr {W_.r[~W_.martwa].mean():+.2f}%")
        for a_, b_ in ((0, 90), (90, 365), (365, 99999)):
            q = W_[(W_.wiek_d >= a_) & (W_.wiek_d < b_)]
            print(f"  wiek monety {a_}-{b_} d: {len(q)} tx, sr {q.r.mean():+.2f}%, WR {100*(q.r>0).mean():.0f}%")
        print(f"  ruch indeksu altow w tym samym czasie: sr {W_.rynek.mean():+.2f}% | wynik ponad rynek: {(W_.r - W_.rynek).mean():+.2f}%")
        print("  kwartaly (% startowego 1000):", {str(k): round(v * 0.2, 0) for k, v in W_.groupby(W_.czas.dt.to_period("Q")).r.sum().items()})
        # odpornosc: 100 razy losowo pomin 30% sygnalow (np. nie zdazysz / brak monety na gieldzie) i dolicz +0,2% kosztu
        rng = np.random.default_rng(7); wyn = []
        for _ in range(100):
            Q = P[rng.random(len(P)) > 0.30].reset_index(drop=True).copy(); Q["r"] = Q.r - 0.2
            s2, _m, _w, l2 = portfel(Q); wyn.append([l2.get(y, 0) / 10 for y in (2023, 2024, 2025, 2026)] + [(s2 / 1000 - 1) * 100 / lat])
        wyn = np.array(wyn)
        print("  ODPORNOSC (100x bez 30% sygnalow, koszt +0,2%): rocznie mediana %+.0f%%, najgorsze 5%% %+.0f%% | lata (mediana): %s | najgorszy rok w najgorszym losowaniu %+.0f%% | losowan z rokiem na minusie %d%%" % (
            np.median(wyn[:, 4]), np.quantile(wyn[:, 4], .05), dict(zip((2023, 2024, 2025, 2026), np.median(wyn[:, :4], axis=0).round(0))),
            wyn[:, :4].min(), 100 * (wyn[:, :4].min(axis=1) < 0).mean()))
        print("  najwiecej zysku z monet:", W_.groupby("sym").r.sum().nlargest(8).round(0).to_dict())
        print("  najwiecej straty z monet:", W_.groupby("sym").r.sum().nsmallest(8).round(0).to_dict())
    sys.exit(0)

wiersze = []
for wej in ("odb1", "odb2", "wybicie7d"):
    for Hh_ in (24, 72, 168):
        for tp in (0, 10):
            G = generuj(wej, Hh_, tp)
            print(f"{wej} H{Hh_} cel{tp}: {len(G)} syg.", flush=True)
            for bn, b in BR.items():
                for mn, msk in (("wszystkie", None), ("slabe30%", SLABA)):
                    sel = b[G.t.to_numpy()]
                    if msk is not None: sel &= msk[G.t.to_numpy(), G.j.to_numpy()]
                    P = G[sel].reset_index(drop=True)
                    if len(P) < 30: continue
                    sal, mdd, wz, lata = portfel(P); Pw = P[wz]; r = Pw.r.to_numpy()
                    rk = idx[Pw.f.to_numpy()].year
                    zy, st_ = r[r > 0].sum(), -r[r < 0].sum()
                    wiersze.append(dict(wej=wej, H=Hh_, cel=tp, bramka=bn, moneta=mn, syg=len(P), wziete=len(Pw),
                        tyg=round(len(Pw) / lat / 52.18, 1), WR=round(100 * (r > 0).mean(), 1), sr=round(r.mean(), 2),
                        PF=round(zy / st_, 2) if st_ else np.nan, rocznie=round((sal / 1000 - 1) * 100 / lat, 1),
                        spadek_usd=round(mdd), **{f"p{y}": round(lata.get(y, 0) / 10, 1) for y in (2023, 2024, 2025, 2026)},
                        **{f"WR{y}": round(100 * (r[rk == y] > 0).mean(), 0) if (rk == y).any() else np.nan for y in (2023, 2024, 2025, 2026)}))
R = pd.DataFrame(wiersze); R.to_csv("short_rynek.csv", index=False)
R["min_rok"] = R[["p2023", "p2024", "p2025", "p2026"]].min(axis=1)
pd.set_option("display.width", 260); pd.set_option("display.max_rows", 600)
print("\n=== wszystkie ===\n" + R.to_string(index=False))
print("\n=== najlepsze 30 wg zysku rocznie (p = % startowego 1000 w danym roku, stala stawka 200) ===\n" + R.nlargest(30, "rocznie").to_string(index=False))
print("\n=== najlepsze 30 wg najgorszego roku (stabilnosc) ===\n" + R.nlargest(30, "min_rok").to_string(index=False))
