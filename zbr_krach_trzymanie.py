#!/usr/bin/env python3
"""DLUZSZE TRZYMANIE POZYCJI KUPIONYCH W PANICE (2026-10-23, "Zmierz od punktu 2").

Swiat i portfel: swiat_u100 (wdrozony ZBR 21.10). Panika w chwili wypelnienia nogi 1 = indeks rynku 24 h (zamkniete swiece,
S["sp24"]) <= -P. Takie pozycje trzymamy dluzej o +E godzin; wyjscie po zamknieciu swiecy 1h (c[h-1] dla wyjscia o h),
wynik obu nog przeliczony z tej ceny, funding za caly czas. Reszta pozycji bez zmian.
Siatka ustalona przed pomiarem: P 4% / 8%, E +12 / +24 / +36 h, zrodla: wszystkie | FNL+ONE | DEV+SNP.
KONTROLA (5 losowan): tyle samo pozycji z kazdego zrodla przedluzonych o E, ale wybranych LOSOWO spoza paniki —
czy liczy sie panika, czy samo dluzsze trzymanie (wyjscie 48 h dla wszystkich juz przegralo 20.10).
"""
import os, sys, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import swiat_u100 as U
z = U.z; SYS4 = U.SYS4; KOSZT = z.KOSZT


def main():
    Wd = U.zbuduj(); P, S, idx, n, fund = Wd["P"], Wd["S"], Wd["idx"], Wd["n"], Wd["fund"]
    c, sp24 = S["c"], S["sp24"]
    def przedluz(e, E):
        h = int(np.ceil(e["wyj"] + E))
        if h > n - 1: return e
        cn = c[h - 1, e["j"]]
        if not np.isfinite(cn): return e
        f = dict(e, wyj=float(h))
        f["r1"] = (cn / e["ce1"] - 1) * 100 - KOSZT - fund(e["j"], e["t1"], h)
        if e.get("t2") is not None and e.get("ce2"):
            f["r2"] = (cn / e["ce2"] - 1) * 100 - KOSZT - fund(e["j"], e["t2"], h)
        return f
    w0 = U.graj(Wd, P, SYS4)
    print(f"\n  wariant | {U.NAGL} | vs dzis: rok / WR / TxPD / spadek / najg. 45 d | przedluzonych | KONTROLA 5x: rok, lepszy x/5")
    print(f"  {'dzis':<36} | {U.linia(w0)}", flush=True)
    rr = np.random.default_rng(5)
    pan = lambda e, Pp: sp24[min(max(int(e["t1"]), 0), n - 1)] <= -Pp
    for Pp in (0.04, 0.08):
        for nzr, zr in (("wszystkie", set(SYS4) | {"HYB"}), ("FNL+ONE", {"FNL", "ONE"}), ("DEV+SNP", {"DEV", "SNP"})):
            cel = [e["i"] for e in P if e["sys"] in zr and pan(e, Pp)]
            ile = {}
            for i in cel: ile[P[i]["sys"]] = ile.get(P[i]["sys"], 0) + 1
            pula = {s: [e["i"] for e in P if e["sys"] == s and not pan(e, Pp)] for s in ile}
            for E in (12, 24, 36):
                cs = set(cel)
                Q = [przedluz(e, E) if e["i"] in cs else e for e in P]; w = U.graj(Wd, Q, SYS4)
                kon = []
                for _ in range(5):
                    ls = set()
                    for s, k in ile.items(): ls |= set(rr.choice(pula[s], size=min(k, len(pula[s])), replace=False).tolist())
                    kon.append(U.graj(Wd, [przedluz(e, E) if e["i"] in ls else e for e in P], SYS4))
                nz = f"panika 24 h <= -{Pp:.0%}, {nzr}, +{E} h"
                print(f"  {nz:<36} | {U.linia(w)} | {w['cagr'] - w0['cagr']:+5.1f} / {(w['tr'] - w0['tr']) * 100:+4.1f} / {w['txpd'] - w0['txpd']:+5.2f} / "
                      f"{w['dd_ch'] - w0['dd_ch']:+5.1f} / {w['najg'] - w0['najg']:+5.1f} | {ile} | "
                      f"{np.mean([k['cagr'] for k in kon]):+6.1f}, {sum(w['cagr'] > k['cagr'] for k in kon)}/5", flush=True)
                tx, t0_ = w["txdf"], w0["txdf"]
                print("      lata (USDT vs dzis): " + ", ".join(f"{y} {v:+.0f}" for y, v in
                      (tx.groupby(idx[np.clip(tx.pl.astype(int), 0, n - 1)].year).pnl.sum() -
                       t0_.groupby(idx[np.clip(t0_.pl.astype(int), 0, n - 1)].year).pnl.sum()).items()), flush=True)
    print(f"(czas {time.time() - Wd['t_']:.0f} s)")


if __name__ == "__main__":
    main()
