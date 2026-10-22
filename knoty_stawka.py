#!/usr/bin/env python3
"""STAWKA WG PRZEBIEGU ZJAZDU + PORA WYPELNIENIA (2026-10-22, "Tak" po knoty_trzy.py).

Swiat i portfel: swiat_u100 (wdrozony ZBR 21.10 na U100 na tamten dzien, +59,0 / +59,4 %/rok). Swiece 5m tej samej gieldy.
A. knoty_trzy: DEV — "czesc zjazdu na sama swiece wypelnienia" (zrzut knotem lepszy niz pelzanie, T3-T1 +2..3 pkt/wej.),
   SNP — "impulsy" (5m <= -1% w 4 h przed, T3-T1 +8..11). Cechy z zamknietych swiec 5m PRZED swieca wypelnienia.
   Tercyle KROCZACO: progi z nog tego zrodla wypelnionych wczesniej (min. 100), wczesniej x1.
   Warianty ustalone przed pomiarem (stawka nogi 1 i dokladki):
     a  T1 x0,5 / T2 x1 / T3 x1,5  (srednio ~x1)
     b  T1 x1 / T2 x1 / T3 x1,5    ODNIESIENIE b: wszystkie nogi zrodla x (srednia mnoznikow b) — rowna podwyzka
     c  T1 x0 (odrzuc)             — pokazuje wymiane WR na TxPD
   KONTROLA dla a i b: te same mnozniki przetasowane miedzy nogami zrodla w tym samym miesiacu (20 losowan).
B. DIAGNOZA PORY: wynik na wejscie wg godziny UTC (4 przedzialy po 6 h) i weekend/dzien roboczy, kazde zrodlo, obie polowy.
"""
import os, sys, time
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import swiat_u100 as U
import knoty_trzy as K
B, HMS = K.B, K.HMS
SYS4 = U.SYS4
NLOS = int(os.environ.get("NLOS", "20"))


def main():
    Wd = U.zbuduj(); P, idx, n, pol = Wd["P"], Wd["idx"], Wd["n"], Wd["pol"]
    kol = Wd["kol"]; t0 = idx[0].value // 10 ** 6
    D5 = {j: A for j, s in enumerate(kol) if (A := K.wczytaj5(s)) is not None}
    CE = {}
    for e in P:
        if e["sys"] not in ("DEV", "SNP"): continue
        A = D5.get(e["j"])
        if A is None: continue
        b = int((t0 + np.floor(e["t1"]) * HMS) // B) - A["b0"]; lim = e["ce1"]
        if b < 60 or b + 13 >= len(A["c"]): continue
        hh, ll, cc = A["h"], A["l"], A["c"]
        f = next((b + k for k in range(13) if ll[b + k] <= lim * 1.0005), None)
        if f is None: continue
        hi = hh[f - 48:f]
        if not np.isfinite(hi).any(): continue
        P0 = np.nanmax(hi); rz = cc[f - 48:f] / cc[f - 49:f - 1] - 1
        CE[e["i"]] = (cc[f - 1] - lim) / (P0 - lim) if (e["sys"] == "DEV" and P0 > lim) else (
            float(np.nansum(rz <= -0.01)) if e["sys"] == "SNP" else np.nan)
    w0 = U.graj(Wd, P, SYS4)
    print(f"\n  wariant | {U.NAGL} | vs dzis: rok / WR / TxPD / spadek / najg. 45 d\n  {'dzis':<40} | {U.linia(w0)}", flush=True)
    rr = np.random.default_rng(11)

    def gra(mn):
        Q = [dict(e) for e in P]
        for e in Q:
            m = mn.get(e["i"], 1.0); e["w1"] *= m
            if e.get("t2") is not None: e["w2"] *= m
        return U.graj(Wd, Q, SYS4)

    def wiersz(nz, w, dod=""):
        print(f"  {nz:<40} | {U.linia(w)} | {w['cagr'] - w0['cagr']:+5.1f} / {(w['tr'] - w0['tr']) * 100:+4.1f} / {w['txpd'] - w0['txpd']:+5.2f} / "
              f"{w['dd_ch'] - w0['dd_ch']:+5.1f} / {w['najg'] - w0['najg']:+5.1f}{dod}", flush=True)

    for src, nzc in (("DEV", "czesc zjazdu na swiece"), ("SNP", "impulsy")):
        L = sorted([e for e in P if e["sys"] == src and e["i"] in CE and np.isfinite(CE[e["i"]])], key=lambda e: e["t1"])
        ter = {}; hist = []
        for e in L:
            if len(hist) >= 100:
                q1, q2 = np.quantile(hist, [1 / 3, 2 / 3]); x = CE[e["i"]]
                ter[e["i"]] = 0 if x <= q1 else (1 if x <= q2 else 2)
            hist.append(CE[e["i"]])
        mies = {e["i"]: idx[min(int(e["t1"]), n - 1)].strftime("%Y-%m") for e in L}
        print(f"\n  === {src}: cecha '{nzc}', nog {len(L)}, z tercylem {len(ter)} (T1/T2/T3 {sum(v == 0 for v in ter.values())}/"
              f"{sum(v == 1 for v in ter.values())}/{sum(v == 2 for v in ter.values())})", flush=True)
        for nz, mt in (("a  T1 x0,5 / T3 x1,5", (0.5, 1.0, 1.5)), ("b  T3 x1,5", (1.0, 1.0, 1.5)), ("c  T1 odrzuc", (0.0, 1.0, 1.0))):
            mn = {i: mt[t] for i, t in ter.items()}
            w = gra(mn); dod = ""
            if nz[0] in "ab":
                kon = []
                po_m = {}
                for i in mn: po_m.setdefault(mies[i], []).append(i)
                for _ in range(NLOS):
                    mp = {}
                    for ii in po_m.values():
                        v = rr.permutation([mn[i] for i in ii]); mp.update(dict(zip(ii, v)))
                    kon.append(gra(mp))
                dod = (f" | KONTROLA {NLOS}x: rok {np.mean([k['cagr'] for k in kon]):+6.1f} (lepszy {sum(w['cagr'] > k['cagr'] for k in kon)}/{NLOS}), "
                       f"WR {np.mean([k['tr'] for k in kon]):5.1%}, spadek {np.mean([k['dd_ch'] for k in kon]):6.1f} "
                       f"(plytszy {sum(w['dd_ch'] > k['dd_ch'] for k in kon)}/{NLOS}), najg. 45 d {np.mean([k['najg'] for k in kon]):+5.1f}")
            wiersz(f"{src} {nz}", w, dod)
            if nz[0] == "b":
                sr = np.mean([mn.get(e["i"], 1.0) for e in L])
                wiersz(f"{src} ODNIESIENIE: wszystkie x{sr:.2f}", gra({e["i"]: sr for e in P if e["sys"] == src}))

    print("\n################ B. PORA WYPELNIENIA (UTC) — n / WR / sr. % na wejscie, 1. polowa | 2. polowa")
    R = pd.DataFrame([dict(sys=e["sys"], t=e["t1"], r=e["r1"]) for e in P if e["sys"] in SYS4])
    ts = idx[0] + pd.to_timedelta(R.t, unit="h")
    R["godz"] = (ts.dt.hour // 6) * 6; R["wkd"] = np.where(ts.dt.dayofweek >= 5, "weekend", "roboczy"); R["p2"] = R.t >= pol
    st = lambda r: f"{len(r):5d} {(r > 0).mean():5.1%} {r.mean():+5.2f}" if len(r) else "    0"
    for s in SYS4:
        X = R[R.sys == s]
        print(f"  --- {s}")
        for kol_, wart in (("godz", (0, 6, 12, 18)), ("wkd", ("roboczy", "weekend"))):
            for v in wart:
                Y = X[X[kol_] == v]
                print(f"    {str(v) + (':00-' + str(v + 6) + ':00' if kol_ == 'godz' else ''):<14} {st(Y[~Y.p2].r)} | {st(Y[Y.p2].r)}")
    print(f"(czas {time.time() - Wd['t_']:.0f} s)")


if __name__ == "__main__":
    main()
