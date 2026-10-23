#!/usr/bin/env python3
"""DOSTROJENIE ZBR PO ZMIANACH 23.10 (2026-10-23, "szukamy dalej czegoś").

Odniesienie C = ZBR jak dzis na zywo: 40 x 4% + 40 dodatkowych x 0,25 (pulap = saldo), krach, dokladka FNL 18% x2.
Ustalone przed pomiarem:
 K  KRACH: zamiast pauzy FNL/ONE (rynek 12 h <= -8% -> 24 h) — w czasie pauzy graja GLEBIEJ: FNL 20% / ONE 10%, albo FNL 15% / ONE 8%
    ("glebiej, nie wiecej"); odniesienia: dzis (pauza) i bez bezpiecznika.
 F  FNL glebiej na stale: 12% (z dokladka 18% i 20%).
 O  ONE glebiej na stale w ZBR: 8% zamiast 6% (dane gb_m1 maja nogi 6/8/10%).
Kazdy wariant: wynik, spadek, najg. 45 d, lata (USDT vs C), obie gieldy.
"""
import os, sys, time
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import swiat_u100 as U
m5, z, W = U.m5, U.z, U.W
SYS4 = U.SYS4; KOSZT, HMS, B = z.KOSZT, z.HMS, m5.B
EK = dict(ekstra=dict(E=40, m=0.25, usd=0.0))


def main():
    Wd = U.zbuduj(); P, S, idx, n, fund, od, M, kol = Wd["P"], Wd["S"], Wd["idx"], Wd["n"], Wd["fund"], Wd["od"], Wd["M"], Wd["kol"]
    t0 = idx[0].value // 10 ** 6; g5 = lambda h: int((h * HMS + t0) // B); bl = Wd["blok"]
    hh = lambda x: min(max(int(x), 0), n - 1)
    D5 = {}
    for j in range(len(kol)):
        if os.path.exists(f"{m5.SP}/m5/{kol[j]}.parquet"):
            r = m5.wczytaj(kol[j])
            if r is not None: D5[j] = r
    def dok(e, gleb_fnl, g2):
        """dokladka FNL: limit2 = cena zlecenia x (1 - g2), wazna do wyjscia, x2"""
        if e["j"] not in D5: return e
        b0, lo, cl = D5[e["j"]]; a = g5(e["t1"]) - b0; b = g5(e["wyj"]) - b0 - 1
        if not (0 <= a <= b < len(lo)): return e
        wy = e["ce1"] * (1 + (e["r1"] + fund(e["j"], e["t1"], e["wyj"]) + KOSZT) / 100)
        lim2 = e["ce1"] / (1 - gleb_fnl) * (1 - g2); ok = lo[a:b + 1] <= lim2 * (1 - 0.0075)
        if not ok.any(): return e
        k = int(np.argmax(ok)); t2 = min(((b0 + a + k + 1) * B - t0) / HMS, e["wyj"] - 1e-6)
        return dict(e, t2=t2, r2=(wy / lim2 - 1) * 100 - KOSZT - fund(e["j"], t2, e["wyj"]), w2=100.0, ce2=lim2, m2=e["m1"])
    def fnl(gleb):
        L = [e for e in W.nogi_fnl(S, kol, idx, 0.0075, gleb, 144) if 0 <= int(e["tz"]) < n and M[int(e["tz"]), e["j"]]]
        for e in L: e["r1"] -= fund(e["j"], e["t1"], e["wyj"])
        return [e for e in L if e["t1"] >= od]
    J = {s: j for j, s in enumerate(kol)}
    N1 = pd.read_parquet(os.path.join(U.TU, f"gb_m1_{U.GIELDA}.parquet")); N1 = N1[N1.sym.isin(kol)]
    def one(d):
        out = []
        for s_, mw, mx, lim_, r_, m1_ in zip(*[N1[N1.d == d][k] for k in ("sym", "ms_wej", "ms_wyj", "lim", "r", "m1")]):
            t1 = (mw - t0) / HMS; wy = (mx - t0) / HMS
            if od <= t1 and int(t1) < n - 13 and M[int(t1), J[s_]]:
                out.append(dict(sys="ONE", j=J[s_], t1=t1, wyj=wy, r1=r_ - fund(J[s_], t1, wy), w1=50.0, t2=None, ce1=lim_, m1=m1_))
        return out
    re = lambda Q: [dict(e, i=i) for i, e in enumerate(sorted(Q, key=lambda e: e["t1"]))]
    inne = [dict(e) for e in P if e["sys"] not in ("FNL", "ONE")]
    F10 = [dok(e, 0.10, 0.18) for e in P if e["sys"] == "FNL"]; O6 = [dict(e) for e in P if e["sys"] == "ONE"]
    QC = re(inne + F10 + O6)
    wC = U.graj(Wd, QC, SYS4, **EK)
    yy = lambda w: w["txdf"].groupby(idx[np.clip(w["txdf"].pl.astype(int), 0, n - 1)].year).pnl.sum()
    def wiersz(nz, w):
        print(f"  {nz:<44} | {U.linia(w)} | vs C: rok {w['cagr'] - wC['cagr']:+5.1f} / WR {(w['tr'] - wC['tr']) * 100:+4.1f} / TxPD {w['txpd'] - wC['txpd']:+5.2f} / "
              f"spadek {w['dd_ch'] - wC['dd_ch']:+5.1f} / najg. 45 d {w['najg'] - wC['najg']:+5.1f}\n      lata USDT vs C: "
              + ", ".join(f"{y} {v:+.0f}" for y, v in (yy(w) - yy(wC)).items()), flush=True)
    print(f"\n  wariant | {U.NAGL}\n  {'C = ZBR dzis (40+40, dokladka FNL 18%)':<44} | {U.linia(wC)}", flush=True)
    print("\n################ K. KRACH: GLEBIEJ ZAMIAST PAUZY")
    wiersz("bez bezpiecznika krachu", U.graj(Wd, QC, SYS4, mnoz_t=lambda e, czas: 1.0, **EK))
    for gf, go in ((0.20, 0.10), (0.15, 0.08)):
        Fd = [dok(e, gf, gf + 0.08) for e in fnl(gf) if bl[hh(e["t1"])]]; Od = [e for e in one(go) if bl[hh(e["t1"])]]
        Fn = [e for e in F10 if not bl[hh(e["t1"])]]; On = [e for e in O6 if not bl[hh(e["t1"])]]
        wiersz(f"w krachu FNL {gf:.0%} (dok. {gf + 0.08:.0%}) / ONE {go:.0%}", U.graj(Wd, re(inne + Fn + On + Fd + Od), SYS4, mnoz_t=lambda e, czas: 1.0, **EK))
        print(f"      nog w krachu: FNL {len(Fd)} (sr. {np.mean([e['r1'] for e in Fd]) if Fd else 0:+.2f}%), ONE {len(Od)} (sr. {np.mean([e['r1'] for e in Od]) if Od else 0:+.2f}%)")
    print("\n################ F. FNL GLEBIEJ NA STALE")
    F12 = fnl(0.12)
    for g2 in (0.18, 0.20):
        wiersz(f"FNL 12% + dokladka {g2:.0%}", U.graj(Wd, re(inne + [dok(e, 0.12, g2) for e in F12] + O6), SYS4, **EK))
    print("\n################ O. ONE GLEBIEJ")
    for d in (0.08, 0.10):
        wiersz(f"ONE {d:.0%} (dzis 6%)", U.graj(Wd, re(inne + F10 + one(d)), SYS4, **EK))
    print(f"(czas {time.time() - Wd['t_']:.0f} s)")


if __name__ == "__main__":
    main()
