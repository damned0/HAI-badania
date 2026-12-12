#!/usr/bin/env python3
"""SHORT PO POMPIE JAKO SYSTEM (2026-12-12): portfel, limit pozycji, spadek salda, odpornosc, polaczenie z shortem ZBR. Baza danych wspolna z knyfy.py:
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
import time
T0 = time.time(); rng = np.random.default_rng(5)
r7 = np.vstack([np.full((168, m), np.nan, np.float32), c[168:] / c[:-168] - 1])
with np.errstate(invalid="ignore", divide="ignore"):
    rp = roz / c
    hi7 = pd.DataFrame(h).rolling(168, min_periods=168).max().to_numpy(); pod_sz = (1 - c / hi7) * 100
WSZ = (wiek >= 720) & np.isfinite(c)
dni = (idx[-1] - idx[start]).days

def sim(SIG, tp, stop=None, HMAX=168, odstep=168):
    """Short: wejscie otwarcie t+1 (-0,1%), cel -tp%, opcjonalny stop +stop% (w tej samej swiecy co cel = stop, ostroznie), max HMAX h."""
    out = []
    for j in range(m):
        if j == jb: continue
        kand = np.flatnonzero(SIG[:, j]); kand = kand[(kand >= start) & (kand < n - 30)]
        nast = -1; ostatnie = -10**9
        for t in kand:
            if t <= nast or t - ostatnie < odstep or not np.isfinite(o[t + 1, j]): continue
            ostatnie = t; e = o[t + 1, j] * 0.999; f = t + 1
            hh_, ll, cc = h[f:f + HMAX, j], l[f:f + HMAX, j], c[f:f + HMAX, j]; ok_ = np.isfinite(cc)
            if not ok_.all():
                q = int(np.argmin(ok_)); hh_, ll, cc = hh_[:q], ll[:q], cc[:q]
            if len(cc) == 0: continue
            cel = ll <= e * (1 - tp / 100); st = hh_ >= e * (1 + stop / 100) if stop else np.zeros(len(cc), bool)
            ic = int(np.argmax(cel)) if cel.any() else 10**9; is_ = int(np.argmax(st)) if st.any() else 10**9
            if is_ <= ic and is_ < 10**9: q = is_; r = -stop - KOSZT; typ = "stop"
            elif ic < 10**9: q = ic; r = tp - KOSZT; typ = "cel"
            else: q = len(cc) - 1; r = (e / cc[-1] - 1) * 100 - KOSZT; typ = "czas"
            ex = f + q; r += float(FRc[ex + 1, j] - FRc[f, j]) * 100
            out.append((t, f, ex, j, r, typ)); nast = ex
    P = pd.DataFrame(out, columns=["t", "f", "ex", "j", "r", "typ"])
    return P.assign(_l=np.random.default_rng(7).random(len(P))).sort_values(["f", "_l"]).reset_index(drop=True)

def port(P, stawka=100.0, maks=5):
    otw, wz, lata, ev = [], np.zeros(len(P), bool), {}, []
    for i, (f, ex, r) in enumerate(zip(P.f.to_numpy(), P.ex.to_numpy(), P.r.to_numpy())):
        otw = [x for x in otw if x > f]
        if len(otw) < maks:
            otw.append(ex); wz[i] = True; usd = stawka * r / 100; lata[idx[ex].year] = lata.get(idx[ex].year, 0) + usd; ev.append((ex, usd))
    ev.sort(); e0 = np.concatenate([[1000], 1000 + np.cumsum([x for _, x in ev])])
    Q = P[wz]; r = Q.r.to_numpy()
    return dict(tx=len(Q), TxPD=round(len(Q) / dni, 2), WR=round(100 * (r > 0).mean(), 1), do_celu=round(100 * (Q.typ == "cel").mean(), 1),
                stopy=round(100 * (Q.typ == "stop").mean(), 1), sr=round(r.mean(), 2), najg_usd=round(stawka * r.min() / 100),
                PF=round(r[r > 0].sum() / max(-r[r < 0].sum(), 1e-9), 2), zysk_rok=round((e0[-1] - 1000) / lat),
                spadek=round((e0 / np.maximum.accumulate(e0) - 1).min() * 100, 1),
                **{f"p{y}": round(lata.get(y, 0)) for y in (2023, 2024, 2025, 2026)}), Q, ev

with np.errstate(invalid="ignore"):
    WAR = {"pompa30 wszystkie": (r7 >= 0.30), "pompa50 wszystkie": (r7 >= 0.50), "pompa100 wszystkie": (r7 >= 1.00),
           "pompa50 jak PIEVERSE": (r7 >= 0.50) & (rp >= 0.10) & (pod_sz >= 3) & (pod_sz <= 12),
           "pompa50 duze wah>=20%": (r7 >= 0.50) & (rp >= 0.20),
           "pompa30 duze wah>=15%": (r7 >= 0.30) & (rp >= 0.15)}
pd.set_option("display.width", 320); pd.set_option("display.max_columns", 40)
WYN = []
def dodaj(uni, war, tp, stop, stawka, maks, d):
    WYN.append(dict(uni=uni, wariant=war, cel=tp, stop=stop or "-", stawka=stawka, maks=maks, **d))
    print(f"  {uni:8s} {war:24s} cel-{tp:2d} stop {str(stop or '-'):4s} {stawka:.0f}$x{maks}: tx {d['tx']} TxPD {d['TxPD']} WR {d['WR']} celu {d['do_celu']} sr {d['sr']} "
          f"najg {d['najg_usd']}$ zysk/rok {d['zysk_rok']} spadek {d['spadek']} lata {d['p2023']}/{d['p2024']}/{d['p2025']}/{d['p2026']} ({time.time()-T0:.0f}s)", flush=True)
P_CACHE = {}
print("\n=== 1) WARIANTY (stawka 100 $ = 10% salda, max 5 naraz) ===", flush=True)
for uni, U in (("top200", UNI), ("wszystkie", WSZ)):
    for war, M in WAR.items():
        for tp in (5, 10, 20):
            for stop in (None, 50, 100):
                P = sim(M & U, tp, stop)
                if len(P) < 20: continue
                d, _, _ = port(P); dodaj(uni, war, tp, stop, 100, 5, d); P_CACHE[(uni, war, tp, stop)] = P
R = pd.DataFrame(WYN); R["min_rok"] = R[["p2023", "p2024", "p2025", "p2026"]].min(axis=1); R.to_csv("pompy_system.csv", index=False)
print("\n=== top 15 wg zysku (top200) ===\n" + R[R.uni == "top200"].nlargest(15, "zysk_rok").to_string(index=False))
print("\n=== top 15 wg najgorszego roku (top200) ===\n" + R[R.uni == "top200"].nlargest(15, "min_rok").to_string(index=False))
# 2) najlepszy wariant top200 wg (zysk / |spadek|) -> stawki, odpornosc, polaczenie z ZBR
Rt = R[(R.uni == "top200") & (R.min_rok > 0)].copy(); Rt["jakosc"] = Rt.zysk_rok / Rt.spadek.abs().clip(lower=5)
naj = Rt.nlargest(3, "jakosc"); print("\n=== 3 najlepsze wg zysk/spadek (kazdy rok na plus) ===\n" + naj.to_string(index=False), flush=True)
for _, w in naj.iterrows():
    k = ("top200", w.wariant, int(w.cel), None if w.stop == "-" else int(w.stop)); P = P_CACHE[k]
    print(f"\n##### {k} #####", flush=True)
    for st_, mk in ((50, 5), (100, 3), (100, 10), (200, 5)):
        d, _, _ = port(P, st_, mk); dodaj("top200", w.wariant, k[2], k[3], st_, mk, d)
    for dk in (0.0, 0.1, 0.3):
        z = []; mr = []; sp = []
        for _ in range(200):
            kp = rng.random(len(P)) > 0.3; d, _, _ = port(P[kp].assign(r=P.r[kp] - dk)); z.append(d["zysk_rok"]); sp.append(d["spadek"])
            mr.append(min(d[f"p{y}"] for y in (2023, 2024, 2025, 2026)))
        print(f"  odpornosc koszt +{dk}%: 200 losowan bez 30% sygnalow: zysk/rok mediana {np.median(z):.0f} (5%: {np.percentile(z,5):.0f}), "
              f"spadek mediana {np.median(sp):.1f} (najgorszy {min(sp):.1f}), rok na minusie w {100*np.mean(np.array(mr)<0):.0f}% losowan", flush=True)
    # najgorsze transakcje
    _, Q, _ = port(P); W = Q.nsmallest(8, "r")
    print("  8 najgorszych:", [(kol[j], idx[t].strftime("%Y-%m-%d"), round(r, 1)) for j, t, r in zip(W.j, W.t, W.r)], flush=True)
    # polaczenie z shortem ZBR (wybicie 7 d, bramka, cel -5%, 200 $ x5): korelacja dzienna i wspolne saldo
    BAZA_S = (c < lo7) & U2 & BR["ind<sr168&720"][:, None]
    if "ZBR" not in P_CACHE: P_CACHE["ZBR"] = sim(BAZA_S, 5, None, 168, 0)
    dz, _, evz = port(P_CACHE["ZBR"], 200, 5); dp, _, evp = port(P, 100, 5)
    def dzien(ev):
        s = pd.Series(0.0, index=pd.date_range(idx[start].normalize(), idx[-1].normalize(), freq="D"))
        for ex, usd in ev: s[idx[ex].normalize()] += usd
        return s
    a, b = dzien(evz), dzien(evp); kor = a.corr(b); e = 1000 + (a + b).cumsum(); dd = (e / e.cummax() - 1).min() * 100
    print(f"  short ZBR sam: zysk/rok {dz['zysk_rok']} spadek {dz['spadek']} | pompa sama: {dp['zysk_rok']} spadek {dp['spadek']} | "
          f"korelacja dzienna {kor:.2f} | RAZEM zysk/rok {round((e.iloc[-1]-1000)/lat)} spadek {dd:.1f}% | "
          f"dni z oboma na minusie: {int(((a<0)&(b<0)).sum())}", flush=True)
R = pd.DataFrame(WYN); R.to_csv("pompy_system.csv", index=False)
print(f"\nczas {time.time()-T0:.0f}s")
