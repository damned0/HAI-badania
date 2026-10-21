#!/usr/bin/env python3
"""HYBRYDA W PORTFELU ZBR: CEL/STOP vs WYJSCIE PO CZASIE (2026-10-21, "Policz dobrze" po hyb_czas_wfv.py).

Swiat jak wdrozony ZBR (wfv_dokladka.swiat: wiek >= 24 m. top 150, DEV/SNP/FNL/ONE, funding, bezpieczniki) + nogi HYB z
sygnalow hybrydy WFV (sygnaly_LXCpERH_srednia.parquet, 2025-02..2026-08): limit 1,0 rozstepu pod zamknieciem swiecy sygnalu,
wazny 1 h (model C), stawka 0,5 jednostki (ZBR_HYBRYDA_MULT), moneta musi byc w uniwersum (wiek) w chwili sygnalu,
blokada hybrydy 30 USDT / x2 jak live. Funding liczony za czas trzymania. Okres porownania = okres sygnalow hybrydy.
Warianty wyjscia HYB: cel/stop 1,5 rozst. / 6 h (dzis) | czas 6 / 12 / 24 h | bez hybrydy.
Portfele: dzis (1000, 20 x 5%, pulap 1000) | mapa 20.10 (4% salda, dokladka 2x, max 40, pulap = saldo).
"""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wfv_dokladka as WD
z = WD.z
TU = os.path.dirname(os.path.abspath(__file__))
KOSZT = z.KOSZT


def main():
    P, S, idx, n, od, okna, pol, t_ = WD.swiat()
    kol = S["kol"]; J = {s: j for j, s in enumerate(kol)}
    c, h = S["c"], S["h"]; l = S["l"] if "l" in S else None
    assert l is not None and l.shape == c.shape
    ro_ = pd.DataFrame(h - l).rolling(14, min_periods=10).mean().to_numpy()
    F = pd.read_parquet(os.path.join(TU, "gb_funding.parquet")); F = F[(F.gielda == WD.GIELDA) & F.sym.isin(kol)]
    t0 = idx[0].value // 10 ** 6
    FE = np.zeros((n + 1, len(kol))); hh = ((F.ms.to_numpy() - t0) // z.HMS).astype(np.int64); ok = (hh >= 0) & (hh < n)
    np.add.at(FE, (hh[ok], F.sym[ok].map(J).to_numpy()), F.rate.to_numpy()[ok])
    FRc = np.vstack([np.zeros((1, len(kol))), np.cumsum(FE[:n], axis=0)])
    fund = lambda j, a, b: (FRc[min(int(np.ceil(b)), n), j] - FRc[max(int(np.floor(a)), 0), j]) * 100
    B = pd.read_parquet(os.path.join(TU, "sygnaly_LXCpERH_srednia.parquet")); ti = idx.get_indexer(pd.to_datetime(B._t))
    HYB = {k: [] for k in ("tpsl", "6", "12", "24")}; nsyg = nwyp = 0
    for s, t in zip(B.symbol, ti):
        j = J.get(s)
        if j is None or t < 15 or t + 26 >= n or not S["zyje"][t, j]: continue
        nsyg += 1
        e, ro = c[t, j], ro_[t, j]
        if not (np.isfinite(e) and np.isfinite(ro) and ro > 0): continue
        lim = e - ro; o_ = max(0.0005, 0.01 * (ro / e) / 0.16)
        if not (l[t + 1, j] <= lim * (1 - o_)): continue
        nwyp += 1; f = t + 1
        tp, sl = lim + 1.5 * ro, lim - 1.5 * ro; wy, kk = None, 0
        if l[f, j] <= sl: wy = sl
        else:
            for kk in range(1, 7):
                if l[f + kk, j] <= sl: wy = sl; break
                if h[f + kk, j] >= tp: wy = tp; break
        if wy is None: wy = c[f + 6, j]; kk = 6
        war = {"tpsl": (wy, f + kk + 1.0)}
        for H in (6, 12, 24): war[str(H)] = (c[f + H, j], f + H + 1.0)
        for k, (cena, wyj) in war.items():
            if not np.isfinite(cena): continue
            r = (cena / lim - 1) * 100 - KOSZT - fund(j, f + 0.5, wyj)
            HYB[k].append(dict(sys="HYB", j=j, t1=f + 0.5, wyj=wyj, r1=r, ce1=lim, w1=25.0, t2=None, m1=(sl / lim - 1) * 100))
    a = min(e_["t1"] for e_ in HYB["tpsl"]); b = max(e_["t1"] for e_ in HYB["tpsl"]) + 1
    a, b = int(a), int(b)
    print(f"=== HYBRYDA W ZBR: gielda {WD.GIELDA.upper()}, okres {idx[a]:%Y-%m-%d}..{idx[min(b, n - 1)]:%Y-%m-%d}, sygnalow w uniwersum {nsyg}, "
          f"limit wypelniony {nwyp} ({nwyp / max(nsyg, 1):.0%})", flush=True)
    for k, v in HYB.items():
        r = np.array([e_["r1"] for e_ in v]); print(f"  noga HYB {k:>4}: n {len(r)}, WR {(r > 0).mean():.1%}, sr. {r.mean():+.2f}% (po fundingu)")
    ok45 = [(x, y) for x, y in okna if x >= a and y <= b + 24]
    PORT = [("dzis: 1000, 20 x 5%, pulap 1000", dict(proc=5.0, max_poz=20, pulap_saldo=False)),
            ("mapa: 4%, dokladka 2x, max 40, pulap = saldo", dict(proc=4.0, max_poz=40, pulap_saldo=True))]
    print("portfel | wariant HYB | rocznie % | WR | TxPD | PF | spadek % | najg. 45 d % | okna 45 d + | polowy % | z hybrydy USDT | odrzucone przez blokade")
    for nz, kw in PORT:
        for k in ("bez", "tpsl", "6", "12", "24"):
            Pw = list(P) + ([] if k == "bez" else HYB[k])
            ss = ["DEV", "SNP", "FNL", "ONE"] + ([] if k == "bez" else ["HYB"])
            w = z.graj(Pw, S, idx, ss, 1000, kw["proc"], 1, False, a, b, max_poz=kw["max_poz"], bezp=WD.BZ, hyb_blok=(30, 2),
                       pulap_saldo=kw["pulap_saldo"])
            tx = pd.DataFrame(w["tx"], columns=["pl", "sys", "pnl"]); pm = (a + b) // 2
            o = [tx[(tx.pl >= x) & (tx.pl < y)].pnl.sum() for x, y in ok45]
            print(f"  {nz:<45} | {k:>4} | {w['cagr']:+6.1f} | {w['tr']:.1%} | {w['txpd']:.2f} | {w['pf']:.2f} | {w['dd_ch']:6.1f} | "
                  f"{min(o) / 10:+6.1f} | {sum(x > 0 for x in o)}/{len(o)} | {tx[tx.pl < pm].pnl.sum() / 10:+.0f} / {tx[tx.pl >= pm].pnl.sum() / 10:+.0f} | "
                  f"{w['udz'].get('HYB', 0):+.0f} | {w['hb']['odrzut']}", flush=True)


if __name__ == "__main__":
    main()
