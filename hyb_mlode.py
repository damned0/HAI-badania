#!/usr/bin/env python3
"""HYBRYDA NA MLODYCH MONETACH (2026-10-27, "hybrydy z dupy maja najlepsze wyniki" -> "No sprawdzmy to").
LAB/LIV na zywo: +681/+311, z czego BTW +382/+216 (moneta mloda, spoza U100). Pytanie: czy hybryda na mlodych monetach
lapie cos powtarzalnie, czy BTW to jednorazowy strzal.
Sygnaly: percentyl przyczynowy hybrydy LXC+ERH (hyb_pct_LXCpERH.parquet, okna WFV 2025-02..2026-08, 99 monet z listy
uczonej 15.09), prog 0,9913 jak live. Nogi w dwoch swiatach "na tamten dzien": U100 (stare, >= 24 mies.) i _mlode
(top 150 obrotu, kontrakt < 24 mies.). Wejscie: rynkowo na zamknieciu swiecy sygnalu (jak LAB/LIV) albo limit 1,0 rozst.
(jak ZBR); wyjscie cel/stop 1,5 rozst. albo 6 h, koszt i funding.
Wydruk na kazdy swiat x wejscie: nogi, trafnosc, sredni wynik, PF nog, ogon; top monety i wynik bez top 1 / top 3;
kwartaly; KONTROLA: te same monety, losowa godzina w uniwersum, ta sama geometria (5 losowan)."""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import swiat_u100 as U
import wfv_reguly as R_
import mlode as ML
KOSZT = U.KOSZT
PROG = float(os.environ.get("HYB_PROG", "0.9913"))
H = pd.read_parquet(os.path.join(U.TU, "hyb_pct_LXCpERH.parquet"))


def noga(Wd, j, t, gleb, ro_, pelna=False):
    S, n, fund = Wd["S"], Wd["n"], Wd["fund"]; c, h, l = S["c"], S["h"], S["l"]
    if t < 15 or t + 26 >= n: return None
    e_, ro = c[t, j], ro_[t, j]
    if not (np.isfinite(e_) and np.isfinite(ro) and ro > 0): return None
    if gleb > 0:
        lim = e_ - gleb * ro; o_ = max(0.0005, 0.01 * (ro / e_) / 0.16)
        if not (l[t + 1, j] <= lim * (1 - o_)): return None
    else: lim = e_ * 1.0005
    f = t + 1; tp, sl = lim + 1.5 * ro, lim - 1.5 * ro; wy, kk = None, 0
    if gleb > 0 and l[f, j] <= sl: wy = sl
    else:
        for kk in range(1, 7):
            if l[f + kk, j] <= sl: wy = sl; break
            if h[f + kk, j] >= tp: wy = tp; break
    if wy is None: wy = c[f + 6, j]; kk = 6
    if not np.isfinite(wy): return None
    r = (wy / lim - 1) * 100 - KOSZT - fund(j, f + 0.5, f + kk + 1.0)
    return (r, f + kk + 1.0, lim, (sl / lim - 1) * 100) if pelna else r


def opis(nz, R):
    r = np.array([x[2] for x in R])
    if len(r) < 5: print(f"  {nz:<34} | za malo nog ({len(r)})", flush=True); return
    pf = r[r > 0].sum() / max(-r[r < 0].sum(), 1e-9)
    print(f"  {nz:<34} | nog {len(r):5d} | trafnosc {(r > 0).mean():5.1%} | sr. {r.mean():+6.2f}% | mediana {np.median(r):+6.2f}% | "
          f"PF {pf:5.2f} | suma {r.sum():+8.1f}% | ogon 1% {np.percentile(r, 1):+6.1f}%", flush=True)


def main():
    for reg, nz_sw in (("wiek >= 24 m., top 100", "STARE (U100)"), ("_mlode", "MLODE (<24 mies.)")):
        if reg == "_mlode": R_.reguly = ML.reguly_mlode
        Wd = U.zbuduj(regula=reg); S, idx, n, M, kol = Wd["S"], Wd["idx"], Wd["n"], Wd["M"], Wd["kol"]
        J = {s: j for j, s in enumerate(kol)}
        ro_ = pd.DataFrame(S["h"] - S["l"]).rolling(14, min_periods=10).mean().to_numpy()
        B = H[H.hyb_pct >= PROG]; ti = idx.get_indexer(pd.to_datetime(B._t))
        sy = [(s, J[s], t) for s, t in zip(B.symbol, ti) if s in J and t >= 0 and M[t, J[s]]]
        okres = idx.get_indexer(pd.to_datetime([H._t.min(), H._t.max()]))
        w_un = sorted({s for s in H.symbol.unique() if s in J and M[okres[0]:okres[1], J[s]].any()})
        print(f"\n######## SWIAT {nz_sw} [{U.GIELDA}]: sygnalow w uniwersum {len(sy)}, monet z listy hybrydy w uniwersum {len(w_un)}: {', '.join(w_un)}", flush=True)
        rng = np.random.default_rng(5)
        for gleb, nz_w in ((0.0, "rynkowo (jak LAB/LIV)"), (1.0, "limit 1,0 rozst. (jak ZBR)")):
            R = [(s, t, x) for s, j, t in sy if (x := noga(Wd, j, t, gleb, ro_)) is not None]
            print(f"\n  ==== {nz_sw} | wejscie {nz_w}", flush=True)
            opis("hybryda", R)
            if not R: continue
            D = pd.DataFrame(R, columns=["s", "t", "r"]); po = D.groupby("s").r.agg(["count", "sum", "mean"]).sort_values("sum", ascending=False)
            print("     top monety (suma %, nog, sr.): " + ", ".join(f"{s} {v['sum']:+.0f} ({v['count']:.0f}, {v['mean']:+.1f})" for s, v in po.head(6).iterrows()), flush=True)
            print("     najgorsze: " + ", ".join(f"{s} {v['sum']:+.0f} ({v['count']:.0f})" for s, v in po.tail(4).iterrows()), flush=True)
            opis("bez top 1 monety", [x for x in R if x[0] != po.index[0]])
            opis("bez top 3 monet", [x for x in R if x[0] not in set(po.index[:3])])
            print(f"     monet na plus {(po['sum'] > 0).sum()} / {len(po)}", flush=True)
            kw = idx[D.t.to_numpy()].to_period("Q")
            print("     kwartaly (nog / sr. %): " + " | ".join(f"{q}: {len(g)} / {g.r.mean():+.2f}" for q, g in D.groupby(kw)), flush=True)
            for st_, nz_s in ((D.s.isin(["BTW"]), "tylko BTW"),):
                if st_.any(): opis(nz_s, [x for x, m in zip(R, st_) if m])
            # kontrola: ta sama moneta, losowa godzina w uniwersum w okresie sygnalow
            for z_ in range(5):
                L = []
                for s, t, _ in R:
                    j = J[s]; ok = np.flatnonzero(M[okres[0]:okres[1], j]) + okres[0]
                    for _ in range(20):
                        tt = int(rng.choice(ok)); x = noga(Wd, j, tt, gleb, ro_)
                        if x is not None: L.append((s, tt, x)); break
                opis(f"KONTROLA losowa godzina {z_}", L)


if __name__ == "__main__":
    main()
