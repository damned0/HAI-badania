#!/usr/bin/env python3
"""KNOTY 5m/15m (2026-12-26, kierunek 4 "Po kolei" = KNOTY-01 krok 2): cechy ze swiec 5m (Binance, zestaw-gb m5b, 2023-01..2026-09)
tuz PRZED wypelnieniem zlecenia DEV — do wykorzystania tak: ZBR zdejmuje zlecenie / nie bierze wypelnienia. Swieca wypelnienia = pierwsza 5m
w godzinie f z low <= limit 1. nogi; cechy z 5m PRZED nia (otwarcie 5m ~ zamkniecie poprzedniej, w danych brak open).
Baza = produkcja od 26.12: wierny DEV siatka x1 + cel +30% + koszyk DEV 0,55. Kwintyle z 2023-24, sprawdzenie 2025-26,
regula 'pomin Q1 albo Q5' wybrana na 2023-24 + kontrola losowa 30x dla 3 najlepszych."""
import os, time, glob
s1 = open("zbr_wyjscie.py").read()
exec(s1.split("R = []; T0 = None")[0].split("import os, time\n", 1)[1])
T5 = time.time()
d0, P = wariant("BAZA", TP=0.30); TX["DEV"] = P; UBP = dict(UB); UBP["DEV"] = UB["DEV"] + 0.20
mm0, W0 = licz3("BAZA", UBP, **POZ0); B0 = metryki("BAZA", mm0, W0, P)
print(f"baza produkcja 26.12: {B0['rocznie']}%/r spadek {B0['spadek']} (oczekiwane ~176 / -24,7), wejsc DEV {len(P)}", flush=True)
jj = P.j.to_numpy().astype(int); ff = P.f.to_numpy().astype(int); l1 = P.e1.to_numpy(); r = P.r1.to_numpy()
ms_h = pd.DatetimeIndex(idx).as_unit("ms").asi8   # idx bywa w ms (pandas 2) — nie dzielic asi8 na slepo
NM = ["LW1h", "LW3h", "UW1h", "LW15_3h", "SP30m", "SP2h", "WOL1h", "DYST", "SW_PRZED", "LW_OST"]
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
        C["DYST"][i] = Cc[k - 1] / l1[i] - 1; C["SW_PRZED"][i] = (H[k - 1] - L[k - 1]) / atr
print(f"cechy: monet bez 5m {brak}, wejsc bez znalezionego wypelnienia w 5m {nie_znal}, z cechami {np.isfinite(C['LW1h']).sum()} z {len(P)} ({time.time()-T5:.0f}s)", flush=True)
rk = pd.to_datetime(np.asarray(idx)[ff]).year.to_numpy(); ucz = rk <= 2024

print("\n=== KWINTYLE (granice z 2023-24): n / sredni % / mediana % / trafnosc % / udzial r1>=30% — 2023-24 || 2025-26 ===")
GR = {}
for k, x in C.items():
    ok = np.isfinite(x) & ucz
    if ok.sum() < 100: print(f"{k}: za malo"); continue
    g = np.percentile(x[ok], [20, 40, 60, 80]); GR[k] = g; b = np.where(np.isfinite(x), np.searchsorted(g, x, side="right"), -1)
    print(f"\n{k} granice {[float(f'{q:.3g}') for q in g]}")
    for e in range(5):
        cz = []
        for mk in (ucz, ~ucz):
            vv = r[mk & (b == e)]
            cz.append(f"{len(vv):4d} {np.nanmean(vv) if len(vv) else np.nan:+6.2f} {np.nanmedian(vv) if len(vv) else np.nan:+6.2f} {(vv > 0).mean()*100 if len(vv) else np.nan:3.0f}% {(vv >= 30).mean()*100 if len(vv) else np.nan:4.1f}%")
        print(f"  Q{e+1} | {cz[0]} || {cz[1]}")

def port(w, mk_dev, kontr=0):
    mk = {k_: np.ones(len(v_), bool) for k_, v_ in TX.items()}; mk["DEV"] = mk_dev
    mm, W = licz3(w, UBP, maska=mk, **POZ0); d = metryki(w, mm, W, P[mk_dev]); d["usun"] = int((~mk_dev).sum())
    if kontr:
        rng = np.random.default_rng(7); Kk = []
        for i in range(kontr):
            m2 = dict(mk); m2["DEV"] = rng.permutation(mk_dev); Kk.append(licz3("k", UBP, maska=m2, **POZ0)[0]["rocznie_proc"])
        d.update(kontr_med=round(float(np.median(Kk)), 1), kontr_p95=round(float(np.percentile(Kk, 95)), 1), bije_los=f"{sum(d['rocznie'] > x_ for x_ in Kk)}/{kontr}")
    return d
print("\n=== REGULA: pomin wejscia DEV z Q1 albo Q5 (wybor na 2023-24) ===", flush=True)
R = [B0]; KAND = []
for k, g in GR.items():
    x = C[k]
    for q, m_ in (("Q1", np.isfinite(x) & (x < g[0])), ("Q5", np.isfinite(x) & (x >= g[3]))):
        d = port(f"bez {k} {q}", ~m_); R.append(d); KAND.append((d["ucz"], f"bez {k} {q}", ~m_))
D_ = pd.DataFrame(R).sort_values("ucz", ascending=False)
print(D_[["wariant", "usun", "rocznie", "spadek", "WR", "PF", "r2023", "r2024", "r2025", "r2026", "ucz", "spr"]].to_string(index=False))
print("\n=== 3 NAJLEPSZE NA 2023-24: kontrola losowa ===")
R2 = [B0] + [port(w, m_, kontr=30) for _, w, m_ in sorted(KAND, key=lambda z: -z[0])[:3]]
print(pd.DataFrame(R2)[[c_ for c_ in ["wariant", "usun", "rocznie", "spadek", "r2025", "r2026", "ucz", "spr", "kontr_med", "kontr_p95", "bije_los"] if c_ in pd.DataFrame(R2)]].to_string(index=False))
print(f"czas {time.time()-T5:.0f}s")
