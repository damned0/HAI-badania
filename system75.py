#!/usr/bin/env python3
"""SYSTEM 75 (2026-11-30, "stworz zajebisty system, minimum 75% WR"). Przeszukanie wokol regul SNP (najlepsze na zywo: 41 tx, WR 90%).
Kazda transakcja osobno (bez portfela): wejscie limitem k x rozstep 1h pod cena po sygnale (F+S + ranga zmiennosci), waznosc 24 h,
wyjscie: cel +TP% (dotkniecie high) albo po H godzinach; koszt i funding wliczone; m1 = najglebszy spadek w trakcie (do dzwigni).
DOBOR na 2023-24, SPRAWDZENIE 2025-26. PROG (ustalony przed pomiarem): WR >= 75% w KAZDYM roku 2025 i 2026, sredni wynik > 0 w obu,
>= 50 transakcji rocznie. Swiat: ZBR_REGULA (lista stala = 55 monet z gate100 / U100 na tamten dzien), gielda GIELDA."""
import os, sys, time, itertools
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import swiat_u100 as U
cd, KOSZT = U.cd, U.KOSZT
t_ = time.time()
Wd = U.zbuduj(); S, idx, n, M, fund = Wd["S"], Wd["idx"], Wd["n"], Wd["M"], Wd["fund"]
c, l, h, atr = S["c"], S["l"], S["h"], S["atr"]; rok = idx.year.to_numpy()
print(f"(swiat gotowy {time.time() - t_:.0f} s)", flush=True)

def nogi(Z, k, H, tp):
    out = []
    for t, j, typ, anul in Z:
        if typ == 0 or t >= n - 26 - H or not (np.isfinite(c[t, j]) and np.isfinite(atr[t, j]) and atr[t, j] > 0) or not M[t, j]: continue
        l1 = c[t, j] - k * atr[t, j]
        if not l1 > 0: continue
        kon = min(24, anul - 1 - t)
        tw = next((t + q for q in range(1, kon + 1) if l[t + q, j] <= l1 * 0.99), 0)   # model C: cena musi zejsc 1% pod limit
        if not tw: continue
        ex, r = tw + H, None
        if tp:
            for q in range(1, H + 1):
                if h[tw + q, j] >= l1 * (1 + tp / 100): ex, r = tw + q, tp; break
        if r is None: r = (c[ex, j] / l1 - 1) * 100
        if not np.isfinite(r): continue
        lo = l[tw:ex + 1, j]; lo = lo[np.isfinite(lo)]
        m1 = (lo.min() / l1 - 1) * 100 if len(lo) else 0.0
        out.append((rok[tw], r - KOSZT - fund(j, tw + 0.5, ex + 1.0), m1))
    return pd.DataFrame(out, columns=["rok", "r", "m1"])

K3 = np.full(n, 3); wyn = []; ZC = {}
for prog, fs in itertools.product((0.0, 0.4, 0.6, 0.8), (True, False)):
    ZC[(prog, fs)] = cd.zlecenia(S, K3, prog=prog, fs=fs)
for (prog, fs), k, H, tp in itertools.product(ZC, (1.5, 2.0, 2.5, 3.0, 4.0), (6, 12, 24, 48), (0, 2, 3, 5)):
    d = nogi(ZC[(prog, fs)], k, H, tp)
    if len(d) < 20: continue
    R = dict(prog=prog, fs=fs, k=k, H=H, tp=tp)
    for y in (2023, 2024, 2025, 2026):
        g = d[d.rok == y]
        R[f"n{y}"] = len(g); R[f"wr{y}"] = 100 * (g.r > 0).mean() if len(g) else np.nan; R[f"sr{y}"] = g.r.mean() if len(g) else np.nan
        R[f"lik{y}"] = 100 * (g.m1 <= -9).mean() if len(g) else np.nan                 # likwidacja przy 10x
        R[f"x10_{y}"] = np.where(g.m1 <= -9, -100, g.r * 10).mean() if len(g) else np.nan
    wyn.append(R)
W = pd.DataFrame(wyn)
W.to_csv(f"system75_{os.environ.get('GIELDA','gate')}_{'lista' if 'stala' in os.environ.get('ZBR_REGULA','') else 'u100'}.csv", index=False)
fmt = lambda r: (f"F+S {'tak' if r.fs else 'nie'}, ranga>={r.prog:.1f}, {r.k:.1f} rozst., trzymaj {r.H:2d} h, cel {('+' + str(r.tp) + '%') if r.tp else 'brak'} | " +
                 " | ".join(f"{y}: {int(r[f'n{y}'])} tx WR {r[f'wr{y}']:.0f}% sr {r[f'sr{y}']:+.2f}% lik10x {r[f'lik{y}']:.0f}% x10 {r[f'x10_{y}']:+.0f}%" for y in (2023, 2024, 2025, 2026)))
dob = W[(W.wr2023 >= 75) & (W.wr2024 >= 75) & (W.sr2023 > 0) & (W.sr2024 > 0) & (W.n2023 >= 50) & (W.n2024 >= 50)].copy()
dob["zysk_dob"] = dob.sr2023 * dob.n2023 + dob.sr2024 * dob.n2024
print(f"\n=== {len(W)} ustawien, {len(dob)} przechodzi warunek na 2023-24. TOP 15 wg zysku 2023-24 (wybor BEZ patrzenia na 2025-26):")
for _, r in dob.sort_values("zysk_dob", ascending=False).head(15).iterrows():
    ok = r.wr2025 >= 75 and r.wr2026 >= 75 and r.sr2025 > 0 and r.sr2026 > 0 and r.n2025 >= 50 and r.n2026 >= 40
    print(("  PRZECHODZI " if ok else "  nie        ") + fmt(r))
print("\n=== dla porownania SNP jak dzis (F+S, ranga>=0.4, 2,0 rozst., 24 h, bez celu):")
for _, r in W[(W.fs) & (W.prog == 0.4) & (W.k == 2.0) & (W.H == 24) & (W.tp == 0)].iterrows(): print("  " + fmt(r))
print(f"(czas {time.time() - t_:.0f} s)")
