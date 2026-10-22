#!/usr/bin/env python3
"""ZBR: SNP OBOK DEV + DODATKOWE MIEJSCA W KRACHU (2026-10-22, "Tak sprawdźmy to" po zbr_alokacja.py).

Swiat i portfel: swiat_u100 (wdrozony ZBR 21.10 na U100 na tamten dzien, +59,0 / +59,4 %/rok).
A. SNP a DEV — w ZBR 71% nog SNP trafia w monete zajeta przez DEV (wklad SNP ~0, choc SNP sam ma najwyzsza trafnosc):
   dzis | bez SNP (odniesienie) | SNP obok: SNP moze otworzyc pozycje na monecie zajetej przez inne zrodlo i odwrotnie |
   wszyscy obok: kazde zrodlo moze miec wlasna pozycje na tej samej monecie |
   DEV ustepuje: DEV nie wchodzi na monete, na ktorej stoi aktywne zlecenie SNP (wiadome w chwili wejscia — ksiega SNP).
B. Dodatkowe miejsca: gdy brak miejsca (40) albo pieniedzy (pulap = saldo), noga 1 wchodzi jako jedna z E dodatkowych pozycji ze
   stawka x m, pulap dla nich wyzej o E x 40 x m USDT. E 20 / 40, m 0,5 / 0,25, zawsze gdy pelno albo tylko w panice (rynek
   24 h <= -4%, zamkniete swiece). Ustalone przed pomiarem.
   ODNIESIENIE PRZY TYM SAMYM RYZYKU: dzis ze stawka 4,5% i 5% — dodatkowe miejsca maja sens tylko, jesli bija wieksza stawke
   przy podobnym spadku i najgorszych 45 dniach.
C. Polaczenie ustalone z gory: SNP obok + E 40 x 0,5 zawsze.
"""
import os, sys, time
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import swiat_u100 as U
SYS4 = U.SYS4


def main():
    Wd = U.zbuduj(); P, S, n = Wd["P"], Wd["S"], Wd["n"]
    # aktywne zlecenia SNP: (t, j, typ, anul) -> stoi od t+1 do t+min(24, anul-1-t) wlacznie (nogi_dok)
    akt = {}
    for t, j, typ, anul in Wd["Z_snp"]:
        akt.setdefault(j, []).append((t + 1, t + min(24, anul - 1 - t) + 1))
    for j in akt: akt[j].sort()
    def snp_stoi(j, czas):
        for a, b in akt.get(j, ()):
            if a > czas: break
            if a <= czas < b: return True
        return False
    ud = lambda w: ", ".join(f"{k} {v:+.0f}" for k, v in w["udz"].items())
    def poz(w, s):
        tx = w["txdf"]; x = tx[tx.sys == s]
        return f"{s} {len(x)} poz. WR {(x.pnl > 0).mean():.0%}" if len(x) else f"{s} 0"
    def wiersz(nz, w, w0, dod=""):
        d = (f" | vs dzis: rok {w['cagr'] - w0['cagr']:+5.1f} / WR {(w['tr'] - w0['tr']) * 100:+4.1f} / TxPD {w['txpd'] - w0['txpd']:+5.2f} / "
             f"spadek {w['dd_ch'] - w0['dd_ch']:+5.1f} / najg. 45 d {w['najg'] - w0['najg']:+5.1f}") if w0 is not None else ""
        print(f"  {nz:<44} | {U.linia(w)}{d}{dod}", flush=True)
    print("\n################ A. SNP A DEV")
    print("wariant | " + U.NAGL + " | porownanie | udzial zrodel USDT | pozycje SNP/DEV")
    w0 = U.graj(Wd, P, SYS4)
    wiersz("dzis", w0, None, f" | {ud(w0)} | {poz(w0, 'SNP')}, {poz(w0, 'DEV')}")
    for nz, ss, kw in [("bez SNP (odniesienie)", [s for s in SYS4 if s != "SNP"], {}),
                       ("SNP obok", SYS4, dict(obok={"SNP"})),
                       ("wszyscy obok", SYS4, dict(obok=set(SYS4))),
                       ("DEV ustepuje aktywnemu zleceniu SNP", SYS4,
                        dict(dozwol=lambda e, czas, no: not (e["sys"] == "DEV" and snp_stoi(e["j"], czas))))]:
        w = U.graj(Wd, P, ss, **kw)
        wiersz(nz, w, w0, f" | {ud(w)} | {poz(w, 'SNP')}, {poz(w, 'DEV')}")
    print("\n################ B. DODATKOWE MIEJSCA, GDY PORTFEL PELNY")
    print("wariant | " + U.NAGL + " | porownanie z dzis")
    for pr in (4.5, 5.0):
        wiersz(f"ODNIESIENIE: dzis, stawka {pr}% (wiecej ryzyka)", U.graj(Wd, P, SYS4, proc=pr), w0)
    sp24 = S["sp24"]
    panika = lambda e, czas: sp24[min(max(int(czas), 0), n - 1)] <= -0.04
    for E in (20, 40):
        for m in (0.5, 0.25):
            for nzw, war in (("zawsze gdy pelno", None), ("tylko w panice", panika)):
                odrz = []
                w = U.graj(Wd, P, SYS4, ekstra=dict(E=E, m=m, usd=E * 40.0 * m, war=war), odrz=odrz)
                zost = sum(1 for o in odrz if o[2] == 0 and o[3] in ("miejsca", "pulap"))
                wiersz(f"+{E} miejsc x{m} ({nzw})", w, w0, f" | wciaz odrzucone przez miejsca/pulap: {zost}")
    print("\n################ C. POLACZENIE (ustalone z gory): SNP obok + 40 miejsc x 0,5 zawsze")
    w = U.graj(Wd, P, SYS4, obok={"SNP"}, ekstra=dict(E=40, m=0.5, usd=800.0))
    wiersz("SNP obok + 40 x 0,5", w, w0, f" | {ud(w)}")
    print(f"(czas {time.time() - Wd['t_']:.0f} s)")


if __name__ == "__main__":
    main()
