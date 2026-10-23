#!/usr/bin/env python3
"""ZGODA Z SNP = WIEKSZA STAWKA (2026-10-23, "jezeli ZBR by widzial kryteria SNP to ZBR otwiera wieksza kwota").

Swiat i portfel: swiat_u100 (wdrozony ZBR 21.10). "SNP stoi" = na monecie stoi aktywne zlecenie SNP (2,0 rozstepu, 24 h)
w chwili wypelnienia — wiadome w chwili wejscia (ksiega SNP), jak w zbr_snp_ekstra.py.
Warianty ustalone przed pomiarem (mnoznik obu nog):
  A  DEV wypelniony, gdy SNP stoi: x1,5 / x2
  B  kazde zrodlo (DEV/FNL/ONE/HYB) wypelnione, gdy SNP stoi: x1,5 / x2
  C  SNP tylko jako potwierdzenie (bez wlasnych pozycji) + A x1,5 / x2
KONTROLA (5 losowan): ten sam mnoznik dla tej samej liczby LOSOWYCH wypelnien z tych samych zrodel (bez warunku SNP).
ODNIESIENIE: wszystkie stawki x (1 + udzial dodatkowych pieniedzy) — czy to cos wiecej niz wieksza stawka.
"""
import os, sys, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import swiat_u100 as U
SYS4 = U.SYS4


def main():
    Wd = U.zbuduj(); P, n = Wd["P"], Wd["n"]; kr = Wd["krach"]; idx = Wd["idx"]
    akt = {}
    for t, j, typ, anul in Wd["Z_snp"]:
        akt.setdefault(j, []).append((t + 1, t + min(24, anul - 1 - t) + 1))
    for j in akt: akt[j].sort()
    def stoi(j, czas):
        for a, b in akt.get(j, ()):
            if a > czas: break
            if a <= czas < b: return True
        return False
    S_ = {e["i"] for e in P if e["sys"] != "SNP" and stoi(e["j"], e["t1"])}
    w0 = U.graj(Wd, P, SYS4)
    tx = w0["txdf"]
    print("\n  TRAFNOSC W DZIS (pozycje wg zrodla, czy SNP stal przy wejsciu):")
    for s in ("DEV", "FNL", "ONE"):
        e_ = [e for e in P if e["sys"] == s]
        tak = [e["r1"] for e in e_ if e["i"] in S_]; nie = [e["r1"] for e in e_ if e["i"] not in S_]
        if tak:
            print(f"    {s}: SNP stoi {len(tak)} nog, sr. {np.mean(tak):+.2f}%, WR {np.mean(np.array(tak) > 0):.0%} | "
                  f"bez {len(nie)} nog, sr. {np.mean(nie):+.2f}%, WR {np.mean(np.array(nie) > 0):.0%}")
    print(f"\n  wariant | {U.NAGL} | vs dzis: rok / WR / TxPD / spadek / najg. 45 d | wzmocnionych | KONTROLA 5x: rok, lepszy x/5")
    print(f"  {'dzis':<34} | {U.linia(w0)}", flush=True)
    rr = np.random.default_rng(3)
    def mn(zbior, m):
        return lambda e, czas: kr(e, czas) * (m if e["i"] in zbior else 1.0)
    def wiersz(nz, w, dod=""):
        print(f"  {nz:<34} | {U.linia(w)} | {w['cagr'] - w0['cagr']:+5.1f} / {(w['tr'] - w0['tr']) * 100:+4.1f} / {w['txpd'] - w0['txpd']:+5.2f} / "
              f"{w['dd_ch'] - w0['dd_ch']:+5.1f} / {w['najg'] - w0['najg']:+5.1f}{dod}", flush=True)
        t_, t0_ = w["txdf"], w0["txdf"]
        print("      lata (USDT vs dzis): " + ", ".join(f"{y} {v:+.0f}" for y, v in
              (t_.groupby(idx[np.clip(t_.pl.astype(int), 0, n - 1)].year).pnl.sum() -
               t0_.groupby(idx[np.clip(t0_.pl.astype(int), 0, n - 1)].year).pnl.sum()).items()), flush=True)
    for nzw, zr, ss in (("A DEV", {"DEV"}, SYS4), ("B wszystkie", {"DEV", "FNL", "ONE", "HYB"}, SYS4),
                        ("C bez SNP + DEV", {"DEV"}, [s for s in SYS4 if s != "SNP"])):
        cel = {i for i in S_ if P[i]["sys"] in zr}
        ile = {}
        for i in cel: ile[P[i]["sys"]] = ile.get(P[i]["sys"], 0) + 1
        pula = {s: [e["i"] for e in P if e["sys"] == s] for s in ile}
        if nzw.startswith("C"):
            wiersz("C odniesienie: bez SNP, x1", U.graj(Wd, P, ss))
        for m in (1.5, 2.0):
            w = U.graj(Wd, P, ss, mnoz_t=mn(cel, m))
            kon = []
            for _ in range(5):
                ls = set()
                for s, k in ile.items(): ls |= set(rr.choice(pula[s], size=k, replace=False).tolist())
                kon.append(U.graj(Wd, P, ss, mnoz_t=mn(ls, m)))
            wiersz(f"{nzw} x{m}", w, f" | {ile} | {np.mean([k['cagr'] for k in kon]):+6.1f}, {sum(w['cagr'] > k['cagr'] for k in kon)}/5")
    for pr in (4.4, 4.8):
        wiersz(f"ODNIESIENIE: stawka {pr}% wszystkim", U.graj(Wd, P, SYS4, proc=pr))
    print(f"(czas {time.time() - Wd['t_']:.0f} s)")


if __name__ == "__main__":
    main()
