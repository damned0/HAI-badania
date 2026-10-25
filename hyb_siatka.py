#!/usr/bin/env python3
"""SIATKA HYBRYDY: PROG PEWNOSCI x GLEBOKOSC LIMITU (2026-10-25, "zmniejszmy progi hybrydzie, i zrob pomiary roznych prog
pewnosci hybrydy i rozstepow, zrob siatke").

Pewnosc = percentyl przyczynowy hybrydy LXC+ERH|srednia (168 h, wszystkie monety), odtworzony z okien WFV 2025-02..2026-08
(hyb_pct_LXCpERH.parquet; przy progu 0,9913 = 12 996/12 996 sygnalow jak live). Wejscie jak ZBR live: limit GLEB rozstepu
(14 h) pod zamknieciem swiecy sygnalu, wazny 1 h, 0,5 jednostki, wyjscie cel/stop 1,5 rozstepu albo 6 h, funding.
Portfel KH+T10 (glowny DEV/FNL/ONE/HYB 70 + SNP 20 + trend 10, stawka co 200), blokada hybrydy 30 USDT / x2, ocena
tylko w okresie sygnalow. Odniesienie: K+T10 bez hybrydy. Na kazde ustawienie: nogi HYB (ile, trafnosc, sredni wynik) + portfel."""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import swiat_u100 as U
import zbr_konfig as ZK
KOSZT = U.KOSZT
_W = {}; _ZB = U.zbuduj
PROGI = [float(x) for x in os.environ.get("HYB_PROGI", "0.90,0.95,0.97,0.98,0.99,0.9913,0.995").split(",")]
GLEB = [float(x) for x in os.environ.get("HYB_GLEBOKOSCI", "0,0.5,1.0,1.5,2.0").split(",")]
H = pd.read_parquet(os.path.join(U.TU, "hyb_pct_LXCpERH.parquet"))


def zb():
    if "w" not in _W: _W["w"] = _ZB()
    return _W["w"]


def nogi_hyb(Wd, prog, gleb):
    S, idx, n, M, fund = Wd["S"], Wd["idx"], Wd["n"], Wd["M"], Wd["fund"]
    c, h, l = S["c"], S["h"], S["l"]; J = {s: j for j, s in enumerate(Wd["kol"])}
    ro_ = pd.DataFrame(h - l).rolling(14, min_periods=10).mean().to_numpy()
    B = H[H.hyb_pct >= prog]; ti = idx.get_indexer(pd.to_datetime(B._t)); R = []
    for s, t in zip(B.symbol, ti):
        j = J.get(s)
        if j is None or t < 15 or t + 26 >= n or not M[t, j]: continue
        e_, ro = c[t, j], ro_[t, j]
        if not (np.isfinite(e_) and np.isfinite(ro) and ro > 0): continue
        lim = e_ - gleb * ro; o_ = max(0.0005, 0.01 * (ro / e_) / 0.16) if gleb > 0 else 0.0
        if gleb > 0 and not (l[t + 1, j] <= lim * (1 - o_)): continue
        if gleb == 0: lim = c[t, j] * 1.0005                       # rynkowo: zamkniecie swiecy sygnalu + poslizg
        f = t + 1; tp, sl = lim + 1.5 * ro, lim - 1.5 * ro; wy, kk = None, 0
        if gleb > 0 and l[f, j] <= sl: wy = sl
        else:
            for kk in range(1, 7):
                if l[f + kk, j] <= sl: wy = sl; break
                if h[f + kk, j] >= tp: wy = tp; break
        if wy is None: wy = c[f + 6, j]; kk = 6
        if not np.isfinite(wy): continue
        e = dict(sys="HYB", j=j, t1=f + 0.5, wyj=f + kk + 1.0, r1=(wy / lim - 1) * 100 - KOSZT, ce1=lim, w1=25.0, t2=None, m1=(sl / lim - 1) * 100)
        e["r1"] -= fund(j, e["t1"], e["wyj"]); R.append(e)
    return R


def main():
    U.zbuduj = zb
    hy = pd.to_datetime(H._t); os.environ["OCENA_OD"] = str(hy.min().date())
    Wd = zb(); idx = Wd["idx"]
    os.environ.setdefault("KROKI", "200"); os.environ.setdefault("MIES_EXTRA", "2025-10")
    print(f"ocena od {os.environ['OCENA_OD']} (okres sygnalow hybrydy do {hy.max():%Y-%m-%d})", flush=True)
    os.environ["KONFIGI"] = "K+T10"; ZK.PRZED_GRA = None
    print("\n================ ODNIESIENIE: bez hybrydy", flush=True); ZK.main()
    os.environ["KONFIGI"] = "KH+T10"
    od = int(idx.searchsorted(pd.Timestamp(os.environ["OCENA_OD"])))
    for prog in PROGI:
        for g in GLEB:
            N = [e for e in nogi_hyb(Wd, prog, g) if e["t1"] >= od]
            r = np.array([e["r1"] for e in N]) if N else np.array([0.0])
            dni = max((idx[-1] - idx[od]).days, 1)
            print(f"\n================ HYB prog {prog:.4f} glebokosc {g:.1f} rozst. | nog {len(N)} ({len(N) / dni:.2f}/dzien) | "
                  f"trafnosc {(r > 0).mean():.1%} | sr. wynik {r.mean():+.2f}% | ogon 1% {np.percentile(r, 1):+.2f}%", flush=True)
            ZK.PRZED_GRA = lambda Q, Wd_, N=N: [e for e in Q if e["sys"] != "HYB"] + N
            ZK.main()


if __name__ == "__main__":
    main()
