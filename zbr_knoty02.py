#!/usr/bin/env python3
"""KNOTY-02 (2026-12-25, plan uzytkowniczki cd.): hipotezy K1-K4 w kwantylach 0-20/20-40/40-60/60-80/80-95/95-100 (granice z 2023-24),
prog wybierany TYLKO na 2023-24 i sprawdzany na 2025-26. Na regulach (baza = produkcja testowa jak w KNOTY-01), swieca f-1 (zamknieta).
K1 dlugi dolny knot -> lepszy LONG (DEV, SNP)          cechy LWA, LR, LWA24
K2 duzy gorny knot -> lepszy SHORT (NOWY)              cechy UWA, UR, UWA24
K3 dwa duze knoty (min(UWA,LWA)) -> odrzucenie obu stron, wieksza zmiennosc wyniku (wszystkie koszyki)
K4 knot przeciw trendowi monety (cena vs srednia 168 h): LONG w trendzie wzrostowym z dolnym knotem; SHORT w spadkowym z gornym knotem
Regula progu: odrzuc wejscia ponizej (albo powyzej) jednej z granic 20/40/60/80/95 -> 10 regul na ceche; najlepsza wg 2023-24,
dla niej wynik 2025-26 + kontrola (tyle samo wejsc usunietych losowo, 30x)."""
import os, time
s1 = open("zbr_knoty01.py").read()
exec(s1.split("# ---------- 0. diagnostyka ----------")[0].split('import os, time\n', 1)[1])
exec("# ---------- portfel" + s1.split("# ---------- portfel")[1].split("def mB(")[0])
Q = [20, 40, 60, 80, 95]
# dodatkowe cechy: dwa knoty i trend monety
for k in KOSZ:
    P = TX[k]; jj = P.j.to_numpy().astype(int); ff = np.maximum(P.f.to_numpy().astype(int) - 1, 0)
    F[k]["MINW"] = np.fmin(F[k]["UWA"], F[k]["LWA"])
    tr = np.full(len(jj), np.nan)
    for i, (j, f) in enumerate(zip(jj, ff)):
        if f >= 168:
            sm = np.nanmean(c[f - 167:f + 1, j])
            if sm > 0: tr[i] = c[f, j] / sm - 1
    F[k]["_tr"] = tr
    F[k]["LWA_UP"] = np.where(tr > 0, F[k]["LWA"], np.nan); F[k]["UWA_DN"] = np.where(tr < 0, F[k]["UWA"], np.nan)
HIP = [("K1", k, nm) for k in ("DEV", "SNP") for nm in ("LWA", "LR", "LWA24")] + [("K2", "NOWY", nm) for nm in ("UWA", "UR", "UWA24")] \
    + [("K3", k, "MINW") for k in KOSZ] + [("K4", k, "LWA_UP") for k in ("DEV", "SNP")] + [("K4", "NOWY", "UWA_DN")]
def granice(k, nm):
    x = F[k][nm][F[k]["_rok"] <= 2024]; x = x[np.isfinite(x)]
    return np.percentile(x, Q) if len(x) > 50 else None

print("\n=== KWANTYLE: n / sredni wynik wejscia % (noga 1, po kosztach) / trafnosc % / rozrzut (odch. std) — 2023-24 || 2025-26 ===")
ET = ["0-20", "20-40", "40-60", "60-80", "80-95", "95-100"]
for hp, k, nm in HIP:
    g = granice(k, nm)
    if g is None: print(f"{hp} {k} {nm}: za malo danych"); continue
    x = F[k][nm]; r = TX[k].r1.to_numpy(); b = np.where(np.isfinite(x), np.searchsorted(g, x, side="right"), -1)
    print(f"\n{hp} {k} {nm}  (granice {np.round(g, 3).tolist()}, bez danych / poza warunkiem: {(b < 0).sum()})")
    for e in range(6):
        cz = []
        for okr, mk in (("23-24", F[k]["_rok"] <= 2024), ("25-26", F[k]["_rok"] >= 2025)):
            v = r[mk & (b == e)]
            cz.append(f"{len(v):4d} {np.nanmean(v) if len(v) else np.nan:+6.2f} {(v > 0).mean()*100 if len(v) else np.nan:4.0f}% sd {np.nanstd(v) if len(v) else np.nan:5.1f}")
        print(f"  {ET[e]:>6s} | {cz[0]} || {cz[1]}")
    v = r[b < 0]
    if len(v): print(f"  {'reszta':>6s} | {len(v):4d} {np.nanmean(v):+6.2f} {(v > 0).mean()*100:4.0f}%")

print("\n=== PROG WYBRANY NA 2023-24, SPRAWDZONY NA 2025-26 (portfel ZBR) ===", flush=True)
R = [dict(wariant="A PRODUKCJA", usun=0, **B0)]
for hp, k, nm in HIP:
    g = granice(k, nm)
    if g is None: continue
    x = F[k][nm]; best = None
    for qi, gr in zip(Q, g):
        for kier in ("<", ">"):
            mk = dict(PELNA); mk[k] = ~(np.isfinite(x) & ((x < gr) if kier == "<" else (x > gr)))
            if (~mk[k]).sum() < 10: continue
            mm, W = licz3("p", UB, maska=mk, **POZ0); d = metryki(mm, W)
            if best is None or d["ucz"] > best[0]["ucz"]: best = (d, qi, kier, mk)
    d, qi, kier, mk = best
    w = f"{hp} {k} odrzuc {nm} {'ponizej' if kier == '<' else 'powyzej'} p{qi}"
    R.append(wiersz(w, mk, kontr=30)); print(f"  {w} ({time.time()-T20:.0f}s)", flush=True)
D_ = pd.DataFrame(R)
print(D_[["wariant", "usun", "rocznie", "spadek", "TxPD", "WR", "PF", "ucz", "spr", "r2025", "r2026", "kontr_med", "bije_los"]].to_string(index=False))
print(f"\nbaza: ucz {B0['ucz']} spr {B0['spr']} | czas {time.time()-T20:.0f}s")
