#!/usr/bin/env python3
"""FLASH (2026-12-26): z KNOTY 5m — wypelnienia z NAGLEGO zjazdu (cena tuz przed swieca 5m wypelnienia >= ~11% nad limitem, DYST Q5)
zarabiaja +13% na wejsciu w obu okresach (WR 75-88%), wolne podejscie (DYST Q1) +2..3%. Pytanie: czy DOKUPIC przy naglym zjezdzie.
Dokupienie realistycznie: po ZAMKNIECIU swiecy 5m wypelnienia (cena CK, nie limit), wyjscie razem z pozycja, bez drugiej nogi.
Prog DYST z 2023-24 (p80 i p90), stawka dokupienia x1/x2 udzialu; kontrola: tyle samo dokupien na losowych wejsciach (30x)."""

import os, time, glob
s1 = open("zbr_wyjscie.py").read()
exec(s1.split("R = []; T0 = None")[0].split("import os, time\n", 1)[1])
T5 = time.time()
d0, P = wariant("BAZA", TP=0.30); TX["DEV"] = P; UBP = dict(UB); UBP["DEV"] = UB["DEV"] + 0.20
mm0, W0 = licz3("BAZA", UBP, **POZ0); B0 = metryki("BAZA", mm0, W0, P)
print(f"baza produkcja 26.12: {B0['rocznie']}%/r spadek {B0['spadek']} (oczekiwane ~176 / -24,7), wejsc DEV {len(P)}", flush=True)
jj = P.j.to_numpy().astype(int); ff = P.f.to_numpy().astype(int); l1 = P.e1.to_numpy(); r = P.r1.to_numpy()
ms_h = pd.DatetimeIndex(idx).as_unit("ms").asi8   # idx bywa w ms (pandas 2) — nie dzielic asi8 na slepo
NM = ["CK", "LW1h", "LW3h", "UW1h", "LW15_3h", "SP30m", "SP2h", "WOL1h", "DYST", "SW_PRZED", "LW_OST"]
C = {k: np.full(len(P), np.nan) for k in NM}; brak = 0; nie_znal = 0
pliki = {os.path.basename(p)[:-8]: p for p in glob.glob("m5b/*.parquet")}
for s in sorted(set(kol[j] for j in jj)):
    b = s[:-4] if s.endswith("USDT") else s
    if b not in pliki: brak += 1; continue
    d = pd.read_parquet(pliki[b]); M = d.ms.to_numpy().astype(np.int64); H = d.high.to_numpy(float); L = d.low.to_numpy(float)
    Cc = d.close.to_numpy(float); V = d.qvol.to_numpy(float); O = np.concatenate([[np.nan], Cc[:-1]])
    for i in np.flatnonzero(np.array([kol[j] == s for j in jj])):
        a = np.searchsorted(M, ms_h[ff[i]]); e = np.searchsorted(M, ms_h[ff[i]] + 3600_000)
        k = next((q for q in range(a, e) if L[q] <= l1[i]), None)
        if k is None or k < 300: nie_znal += 1; continue
        rng = H[k - 48:k] - L[k - 48:k]; atr = np.nanmean(rng)
        if not atr > 0: continue
        lw = (np.fmin(O, Cc) - L)[k - 36:k] / atr; uw = (H - np.fmax(O, Cc))[k - 12:k] / atr
        C["LW1h"][i] = np.nanmax(lw[-12:]); C["LW3h"][i] = np.nanmax(lw); C["UW1h"][i] = np.nanmax(uw); C["LW_OST"][i] = lw[-1]
        q15 = [(np.nanmax(H[x:x + 3]), np.nanmin(L[x:x + 3]), O[x], Cc[x + 2]) for x in range(k - 36, k, 3)]
        C["LW15_3h"][i] = np.nanmax([(min(o_, c_) - l_) for h_, l_, o_, c_ in q15]) / (3 * atr)
        C["SP30m"][i] = Cc[k - 1] / Cc[k - 7] - 1; C["SP2h"][i] = Cc[k - 1] / Cc[k - 25] - 1
        hs = [np.nansum(V[x:x + 12]) for x in range(k - 300, k - 12, 12)]; md = np.nanmedian(hs)
        C["WOL1h"][i] = np.nansum(V[k - 12:k]) / md if md > 0 else np.nan
        C["DYST"][i] = Cc[k - 1] / l1[i] - 1; C["CK"][i] = Cc[k]; C["SW_PRZED"][i] = (H[k - 1] - L[k - 1]) / atr
print(f"cechy: monet bez 5m {brak}, wejsc bez znalezionego wypelnienia w 5m {nie_znal}, z cechami {np.isfinite(C['LW1h']).sum()} z {len(P)} ({time.time()-T5:.0f}s)", flush=True)

rk = pd.to_datetime(np.asarray(idx)[ff]).year.to_numpy(); ucz = rk <= 2024
x = C["DYST"]; CK = C["CK"]; ok = np.isfinite(x) & np.isfinite(CK)
re = np.where(ok, ((1 + (r + KOSZT) / 100) * l1 / np.where(ok, CK, 1) - 1) * 100 - KOSZT, np.nan)   # wynik dokupienia po CK, to samo wyjscie
print(f"dokupienie po zamknieciu swiecy wypelnienia: sredni wynik {np.nanmean(re):+.2f}% (wejscie limitem {np.nanmean(r):+.2f}%)")
def dodaj(mk, mn):
    """dokupienie = czesc TEJ SAMEJ pozycji (portfel odrzuca druga pozycje DEV na tej samej monecie): stawka 1. nogi x (1+mn),
    wynik 1. nogi = srednia wazona (limit, dokupienie po CK); druga noga bez zmian (w2 / (1+mn), bo portfel mnozy ja przez sx)."""
    Q = P.copy(); sx = np.where(mk, 1.0 + mn, 1.0)
    Q["r1"] = np.where(mk, (r + mn * np.nan_to_num(re)) / (1.0 + mn), r); Q["sx"] = sx; Q["w2"] = Q["w2"] / sx
    return Q
def port(w, Pn):
    TX["DEV"] = Pn; mm, W = licz3(w, UBP, **POZ0); d = metryki(w, mm, W, Pn); TX["DEV"] = P; return d
R = [B0]
for q in (80, 90):
    g = np.percentile(x[ok & ucz], q); mk = ok & (x >= g)
    for y in (2023, 2024, 2025, 2026):
        v = re[mk & (rk == y)]; print(f"  p{q} (DYST >= {g:.3f}) {y}: n {len(v)} sredni dokupienia {np.nanmean(v):+.2f}% WR {(v > 0).mean()*100:.0f}%")
    for mn in (1.0, 2.0):
        d = port(f"dokup x{mn:.0f} gdy DYST >= p{q}", dodaj(mk, mn)); d["dokup"] = int(mk.sum())
        rng = np.random.default_rng(7); K = []
        for i in range(30):
            mr = np.zeros(len(P), bool); mr[rng.choice(np.flatnonzero(ok), mk.sum(), replace=False)] = True
            K.append(port("k", dodaj(mr, mn))["rocznie"])
        d.update(kontr_med=round(float(np.median(K)), 1), kontr_p95=round(float(np.percentile(K, 95)), 1), bije_los=f"{sum(d['rocznie'] > k_ for k_ in K)}/30")
        R.append(d); print(f"  {d['wariant']} ({time.time()-T5:.0f}s)", flush=True)
D_ = pd.DataFrame(R)
print(D_[[c_ for c_ in ["wariant", "dokup", "rocznie", "spadek", "WR", "PF", "r2023", "r2024", "r2025", "r2026", "ucz", "spr", "kontr_med", "kontr_p95", "bije_los"] if c_ in D_]].to_string(index=False))
print(f"czas {time.time()-T5:.0f}s")
