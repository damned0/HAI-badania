#!/usr/bin/env python3
"""OPTYMALNE USTAWIENIA HYBRYDY NA MLODYCH W ZBR (2026-10-28, "przelicz to dokladnie i znajdzmy optymalne ustawienia").
Dokladnie = JEDEN portfel: swiat "U100 + mlode" na tamten dzien; zrodla ZBR (DEV/SNP/FNL/ONE/HYB) tylko na monetach U100 danego
miesiaca, nowe zrodlo HYM (hybryda na mlodych, bez blokady HYB) tylko na mlodych (<24 mies., top 150) — wspolne saldo, pulap,
miejsca, bezpieczniki; portfel KHM+T10 (glowny DEV/FNL/ONE/HYB/HYM 70 + SNP 20 + trend 10, stawka co 200, rezerwa 30% dokladek).
Odniesienie: KH+T10 w tym samym swiecie (bez HYM). Ocena od startu sygnalow hybrydy (2025-02-20).
ETAP 1 (nogi, szybko): siatka prog x cel/stop (rozst.) x czas trzymania x wejscie (rynkowo / limit 0,25 / 0,5 rozst., 1 h) x
  minimalny wiek (0 / 6 mies.); na kazde: nogi, trafnosc, sr. wynik, PF, osobno 2025 i 2026.
ETAP 2 (portfel): odniesienie + ustawienie live LAB/LIV + TOP N z etapu 1 (dodatnie w OBU latach, ranking po min(sr. 2025, sr. 2026)
  x liczba nog) x stawka HYM (env HYM_STAWKI, jednostki) x pauza w krachu (HYM jak FNL/ONE: tak/nie)."""
import os, sys, itertools
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
if not os.environ.get("OCENA_OD"): os.environ["OCENA_OD"] = "2025-02-20"   # workflow podaje pusty
import swiat_u100 as U
import wfv_reguly as R_
import zbr_konfig as ZK
KOSZT = U.KOSZT
H = pd.read_parquet(os.path.join(U.TU, "hyb_pct_LXCpERH.parquet"))
L_ = pd.read_csv(os.path.join(U.TU, "gb_lista.csv")); PIERWSZY = dict(zip(L_.sym, L_.pierwszy))
STAWKI = [float(x) for x in os.environ.get("HYM_STAWKI", "0.5,1,1.5,2").split(",")]
TOPN = int(os.environ.get("HYM_TOP", "5"))
_l = lambda k, d, f=float: [f(x) for x in os.environ.get(k, d).split(",")]   # 29.10 siatka z env (dociagniecie za krawedz 2,0 / 12 h)
SIATKA = (_l("HYM_PROGI", "0.98,0.99,0.9913,0.995"), _l("HYM_K", "1,1.5,2"), _l("HYM_CZASY", "3,6,12", int), _l("HYM_GLEB", "0,0.25,0.5"), _l("HYM_WIEK", "0,6", int))
KRACH = [bool(int(x)) for x in os.environ.get("HYM_KRACH", "0,1").split(",")]
_ORIG = R_.reguly; ZB = {}; _ZB = U.zbuduj


def reguly_um(D):
    r = _ORIG(D); st = os.environ.get("PROGI"); os.environ["PROGI"] = "3"
    try: r3 = _ORIG(D)
    finally: os.environ["PROGI"] = st or ""
    u, y = r["wiek >= 24 m., top 100"], r3["_mlode"]
    r["_mlode"] = y; r["_u+m"] = {m: u.get(m, set()) | y.get(m, set()) for m in set(u) | set(y)}
    ZB["u100"], ZB["mlode"] = u, y
    return r


def zb():
    if "w" not in ZB: ZB["w"] = _ZB(regula="_u+m")
    return ZB["w"]


def nogi_hym(Wd, prog, k, czas, gleb, wiek_min, w1=50.0):
    S, idx, n, fund = Wd["S"], Wd["idx"], Wd["n"], Wd["fund"]; c, h, l = S["c"], S["h"], S["l"]
    J = {s: j for j, s in enumerate(Wd["kol"])}; ro_ = ZB.get("ro")
    if ro_ is None: ro_ = ZB["ro"] = pd.DataFrame(h - l).rolling(14, min_periods=10).mean().to_numpy()
    B = H[H.hyb_pct >= prog]; ti = idx.get_indexer(pd.to_datetime(B._t)); mies = idx.strftime("%Y-%m"); R = []
    for s, t in zip(B.symbol, ti):
        j = J.get(s)
        if j is None or t < 15 or t + czas + 3 >= n or s not in ZB["mlode"].get(mies[t], ()): continue
        if (pd.Period(mies[t], "M") - pd.Period(PIERWSZY.get(s, mies[t]), "M")).n < wiek_min: continue
        e_, ro = c[t, j], ro_[t, j]
        if not (np.isfinite(e_) and np.isfinite(ro) and ro > 0): continue
        if gleb > 0:
            lim = e_ - gleb * ro; o_ = max(0.0005, 0.01 * (ro / e_) / 0.16)
            if not (l[t + 1, j] <= lim * (1 - o_)): continue
            t1 = t + 1.5
        else: lim = e_ * 1.0005; t1 = t + 1.0
        f = t + 1; tp, sl = lim + k * ro, lim - k * ro; wy, kk = None, 0
        if gleb > 0 and l[f, j] <= sl: wy = sl
        else:
            for kk in range(1, czas + 1):
                if l[f + kk, j] <= sl: wy = sl; break
                if h[f + kk, j] >= tp: wy = tp; break
        if wy is None: wy = c[f + czas, j]; kk = czas
        if not np.isfinite(wy): continue
        r = (wy / lim - 1) * 100 - KOSZT - fund(j, t1, f + kk + 1.0)
        R.append(dict(sys="HYM", j=j, t1=t1, wyj=f + kk + 1.0, r1=r, ce1=lim, w1=w1, t2=None, m1=(sl / lim - 1) * 100))
    return R


def main():
    R_.reguly = reguly_um; U.zbuduj = zb; Wd = zb(); idx = Wd["idx"]; od = Wd["od"]
    U.z.PRI.setdefault("HYM", max(U.z.PRI.values()) + 1)
    rok = np.array(idx.year)
    print(f"\n######## ETAP 1: nogi HYM (mlode, okres sygnalow {H._t.min()}..{H._t.max()}) [{U.GIELDA}]", flush=True)
    print("  prog | cel/stop | czas h | wejscie | wiek min | nog | trafnosc | sr. % | PF | 2025: nog / sr. % | 2026: nog / sr. %", flush=True)
    W = []
    for prog, k, czas, gleb, wm in itertools.product(*SIATKA):
        N = [e for e in nogi_hym(Wd, prog, k, czas, gleb, wm) if e["t1"] >= od]
        if len(N) < 100: continue
        r = np.array([e["r1"] for e in N]); y = rok[np.array([int(e["t1"]) for e in N])]
        a, b = r[y == 2025], r[y == 2026]; pf = r[r > 0].sum() / max(-r[r < 0].sum(), 1e-9)
        W.append(dict(prog=prog, k=k, czas=czas, gleb=gleb, wm=wm, n=len(r), sr=r.mean(), a=a.mean() if len(a) else np.nan, b=b.mean() if len(b) else np.nan))
        print(f"  {prog:.4f} | {k:.1f} | {czas:2d} | {'rynek' if gleb == 0 else f'lim {gleb:.2f}'} | {wm:2d} | {len(r):5d} | {(r > 0).mean():5.1%} | {r.mean():+5.2f} | {pf:4.2f} | "
              f"{len(a):5d} / {a.mean() if len(a) else 0:+5.2f} | {len(b):5d} / {b.mean() if len(b) else 0:+5.2f}", flush=True)
    T = pd.DataFrame(W); T["ocena"] = np.minimum(T.a, T.b) * T.n
    top = T[(T.a > 0) & (T.b > 0)].sort_values("ocena", ascending=False).head(TOPN)
    print("\n  TOP (dodatnie w 2025 i 2026, ranking min(sr. 2025, sr. 2026) x nog):\n" + top.to_string(index=False), flush=True)
    ust = [("LIVE LAB/LIV", dict(prog=0.9913, k=1.5, czas=6, gleb=0.0, wm=0)), ("NAJLEPSZE 28.10", dict(prog=0.9913, k=2.0, czas=12, gleb=0.0, wm=0))] + [(f"TOP{i + 1}", dict(prog=v.prog, k=v.k, czas=int(v.czas), gleb=v.gleb, wm=int(v.wm))) for i, v in enumerate(top.itertuples())]
    print(f"\n######## ETAP 2: portfel jednego konta [{U.GIELDA}]", flush=True)
    os.environ.setdefault("KROKI", "200"); os.environ.setdefault("MIES_EXTRA", "2025-10"); ZK.GRAJ_EXTRA = dict(rezerwa_dok=0.3)
    u100 = ZB["u100"]; mies = idx.strftime("%Y-%m"); kol = Wd["kol"]
    tylko_u = lambda Q: [e for e in Q if e["sys"] == "HYM" or kol[e["j"]] in u100.get(mies[min(int(e["t1"]), Wd["n"] - 1)], ())]
    os.environ["KONFIGI"] = "KH+T10"; ZK.PRZED_GRA = lambda Q, Wd_: tylko_u(Q)
    print("\n================ ODNIESIENIE: ZBR jak live (bez HYM)", flush=True); ZK.main()
    os.environ["KONFIGI"] = "KHM+T10"; kr0 = U.KRACH_ZR
    for nz, p in ust:
        for st in STAWKI:
            N = [e for e in nogi_hym(Wd, p["prog"], p["k"], p["czas"], p["gleb"], p["wm"], 50.0 * st) if e["t1"] >= od]
            for krach in KRACH:
                U.KRACH_ZR = kr0 + ("HYM",) if krach else kr0
                print(f"\n================ HYM {nz} {p} | stawka {st} jedn. | pauza w krachu {'tak' if krach else 'nie'} | nog {len(N)}", flush=True)
                ZK.PRZED_GRA = lambda Q, Wd_, N=N: tylko_u(Q) + N
                ZK.main()
    U.KRACH_ZR = kr0


if __name__ == "__main__":
    main()
