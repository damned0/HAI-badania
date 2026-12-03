#!/usr/bin/env python3
"""SYSTEM 75 — PORTFEL x1 (2026-12-01). Wybrane ustawienia z system75 (dobor 2023-24) jako osobny system: saldo 1000, bez dzwigni,
stawka = STAWKA% salda na transakcje, najwyzej MAXP pozycji naraz (nowy sygnal bez miejsca przepada). Wynik rok po roku, spadek salda,
najgorsze transakcje, monety. Plus pelna lista transakcji do CSV (do sygnalow TG)."""
import os, sys, time
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import swiat_u100 as U
cd, KOSZT = U.cd, U.KOSZT
Wd = U.zbuduj(); S, idx, n, M, fund, kol = Wd["S"], Wd["idx"], Wd["n"], Wd["M"], Wd["fund"], Wd["kol"]
c, l, h, atr = S["c"], S["l"], S["h"], S["atr"]

PRZEDL = int(os.environ.get("PRZEDL", "0"))
RNG_H = int(os.environ.get("RNG_H", "0"))       # 03.12: glebokosc limitu liczona od rozpietosci ostatnich RNG_H godzin (0 = rozstep 14 h)
if RNG_H:
    _hh = pd.DataFrame(h).rolling(RNG_H, min_periods=RNG_H).max().values; _ll = pd.DataFrame(l).rolling(RNG_H, min_periods=RNG_H).min().values
    atr = _hh - _ll
DZIEL = os.environ.get("DRAB_DZIEL") == "1"   # 03.12: drabinka z limitem na monete — stawka dzielona na nogi, moneta = jedno miejsce
PONOW = os.environ.get("PONOW") == "1"     # 01.12: po wyjsciu z zyskiem w oknie 24 h zlecenie staje ponownie (ta sama cena)
def nogi(Z, k, H, tp):
    out = []
    for t, j, typ, anul in Z:
        if typ == 0 or t >= n - 26 - H - PRZEDL - 24 or not (np.isfinite(c[t, j]) and np.isfinite(atr[t, j]) and atr[t, j] > 0) or not M[t, j]: continue
        l1 = c[t, j] - k * atr[t, j]
        if not l1 > 0: continue
        kon = min(24, anul - 1 - t); start = 1
        while True:
            tw = next((t + q for q in range(start, kon + 1) if l[t + q, j] <= l1 * 0.99), 0)
            if not tw: break
            ex, r = tw + H, None
            if tp:
                for q in range(1, H + 1):
                    if h[tw + q, j] >= l1 * (1 + tp / 100): ex, r = tw + q, tp; break
            if r is None: r = (c[ex, j] / l1 - 1) * 100
            if PRZEDL and r - KOSZT < 0:          # strata po H -> czekaj do PRZEDL h na powrot do wejscia + koszt + 0,2%
                be = KOSZT + 0.2; ex2 = ex + PRZEDL
                for q in range(ex + 1, ex + PRZEDL + 1):
                    if h[q, j] >= l1 * (1 + be / 100): ex2, r = q, be; break
                else: r = (c[ex2, j] / l1 - 1) * 100
                ex = ex2
            if not np.isfinite(r): break
            lo = l[tw:ex + 1, j]; lo = lo[np.isfinite(lo)]
            rn = r - KOSZT - fund(j, tw + 0.5, ex + 1.0)
            dd = dict(t0=t, tw=tw, ex=ex, sym=kol[j], limit=l1, cena_syg=c[t, j], r=rn, k=k,
                      m1=(lo.min() / l1 - 1) * 100 if len(lo) else 0.0)
            if os.environ.get("ZASIEG") == "1":     # 03.12: ile sygnalow dochodzi do +X% (niezaleznie od wyjscia) i jak gleboko przed tym
                hh_ = h[tw + 1:tw + 49, j]; ll_ = l[tw:tw + 49, j]
                for X in (1, 2, 3, 5, 10):
                    q_ = np.flatnonzero(hh_ >= l1 * (1 + X / 100))
                    dd[f"h{X}"] = int(q_[0]) + 1 if len(q_) else 0
                    dd[f"dno{X}"] = (np.nanmin(ll_[:int(q_[0]) + 2]) / l1 - 1) * 100 if len(q_) else (np.nanmin(ll_) / l1 - 1) * 100
            out.append(dd)
            if not (PONOW and rn > 0 and ex - t < kon): break
            start = ex - t + 1
    return pd.DataFrame(out)

def portfel(T, stawka, maxp):
    T = T.sort_values("tw"); saldo, otw, wyn, krzywa = 1000.0, [], [], []
    for _, e in T.iterrows():
        for o in [o for o in otw if o[0] <= e.tw]:
            saldo += o[1]; otw.remove(o); krzywa.append((o[0], saldo))
        zaj = {o[2] for o in otw}
        if e.sym not in zaj and len(zaj) >= maxp: continue
        if not DZIEL and len(otw) >= maxp: continue
        u = saldo * stawka / 100 * float(e.get("w", 1.0)); pnl = u * e.r / 100
        otw.append((e.ex, pnl, e.sym)); wyn.append((idx[int(e.tw)].year, pnl, e.r))
    for o in sorted(otw, key=lambda x: x[0]): saldo += o[1]; krzywa.append((o[0], saldo))
    k = pd.Series([s for _, s in sorted(krzywa)]); dd = (k / k.cummax() - 1).min() * 100 if len(k) else 0
    w = pd.DataFrame(wyn, columns=["rok", "pnl", "r"]); return saldo, dd, w

KG = int(os.environ.get("KG", "3")); K3 = np.full(n, KG)
LUZ = os.environ.get("LUZNE") == "1"          # 01.12: poluzowane reguly (wiecej transakcji) — zapis transakcji do testu filtra modelem
Z = {(p, f): cd.zlecenia(S, K3, prog=p, fs=f) for p in ((0.0, 0.4, 0.6, 0.8) if LUZ else (0.0, 0.4)) for f in ((True, False) if LUZ else (True,))}
UST_LUZ = [("L1 F+S, 2,5, cel +5%", 0.0, True, 2.5, 24, 5), ("L2 F+S, 2,0, cel +5%", 0.0, True, 2.0, 24, 5),
           ("L3 bez F+S r>=0,6, 3,0, cel +5%", 0.6, False, 3.0, 24, 5), ("L4 bez F+S r>=0,4, 3,0, cel +5%", 0.4, False, 3.0, 24, 5),
           ("L5 bez F+S r>=0,8, 2,5, cel +5%", 0.8, False, 2.5, 24, 5), ("L6 bez F+S r>=0, 3,0, cel +5%", 0.0, False, 3.0, 24, 5),
           ("L7 F+S, 3,0, cel +5% (=B)", 0.0, True, 3.0, 24, 5), ("L8 SNP dzis", 0.4, True, 2.0, 24, 0)]
UST = [("A  F+S, 3,0 rozst., cel +3%, 24 h", 0.0, 3.0, 24, 3), ("B  F+S, 3,0 rozst., cel +5%, 24 h", 0.0, 3.0, 24, 5),
       ("C  F+S r>=0,4, 2,5 rozst., cel +5%, 24 h", 0.4, 2.5, 24, 5), ("D  F+S, 2,5 rozst., cel +3%, 24 h", 0.0, 2.5, 24, 3),
       ("E  F+S, 4,0 rozst., cel +5%, 24 h", 0.0, 4.0, 24, 5), ("SNP dzis (r>=0,4, 2,0, 24 h, bez celu)", 0.4, 2.0, 24, 0)]
G = os.environ.get("GIELDA", "gate")
WYB = os.environ.get("WYBOR", "").split()
if WYB: UST_LUZ = [u for u in UST_LUZ if u[0][:2].strip() in WYB]
if os.environ.get("K_LISTA"):     # 03.12: kilka glebokosci dla wybranych wariantow
    UST_LUZ = [(f"{u[0]} | k={kk}",) + u[1:3] + (float(kk),) + u[4:] for u in UST_LUZ for kk in os.environ["K_LISTA"].split()]
for nz, pr, fs_, k, H, tp in (UST_LUZ if LUZ else [(a, b, True, c, d, e) for a, b, c, d, e in UST]):
    T = nogi(Z[(pr, fs_)], k, H, tp); T["w"] = 1.0
    _dr = os.environ.get("DRABINA", "").split()
    if DZIEL and _dr: T["w"] = 1.0 / (1 + len(_dr))
    for d in os.environ.get("DRABINA", "").split():     # 01.12: dodatkowe glebsze zlecenia "k:cel" z tego samego sygnalu jako osobne transakcje
        k2, tp2 = map(float, d.split(":")); T2 = nogi(Z[(pr, fs_)], k2, H, int(tp2)); T2["w"] = T["w"].iloc[0] if len(T) else 1.0
        T = pd.concat([T, T2], ignore_index=True)
    T["rok"] = idx[T.tw.astype(int)].year
    T.assign(czas_syg=idx[T.t0.astype(int)], czas_wej=idx[T.tw.astype(int)], czas_wyj=idx[T.ex.astype(int)]).to_csv(f"s75_tx_{G}_{nz[:2].strip()}_k{k}_kg{KG}_p{PRZEDL}_r{RNG_H}.csv", index=False)
    print(f"\n======== {nz}: {len(T)} transakcji, WR {100*(T.r>0).mean():.1f}%, sr {T.r.mean():+.2f}%, najgorsze: "
          + ", ".join(f"{s} {r:+.1f}%" for s, r in T.nsmallest(5, "r")[["sym", "r"]].values))
    print("   najczestsze monety:", T.sym.value_counts().head(12).to_dict())
    print("   miesiecy na minusie (suma r):", int((T.groupby(idx[T.tw.astype(int)].strftime('%Y-%m')).r.sum() < 0).sum()), "z", T.groupby(idx[T.tw.astype(int)].strftime('%Y-%m')).ngroups)
    for st, mp in ((10, 10), (20, 5), (33, 3)):
        sal, dd, w = portfel(T, st, mp)
        lata = " | ".join(f"{y}: {g.pnl.sum():+.0f} USDT ({len(g)} tx, WR {100*(g.r>0).mean():.0f}%)" for y, g in w.groupby("rok"))
        print(f"   stawka {st}% salda, max {mp} naraz: saldo {sal:.0f}, spadek {dd:.1f}% | {lata}")
