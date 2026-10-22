#!/usr/bin/env python3
"""WEEKEND BEZ DEV I DODATKOWE MIEJSCA — ROZBICIE NA LATA (2026-10-22, "Tak koduj po pomiarze").

Swiat i portfel: swiat_u100 (wdrozony ZBR 21.10). Warianty: dzis | weekend DEV x0 (dzien UTC sob/ndz) |
+40 miejsc x 0,25 przy pulapie = saldo | oba razem. Zysk USDT (start 1000) na rok kalendarzowy i polrocze.
KONTROLA weekendu per rok: ta sama regula w 10 parach dni roboczych — w ilu parach weekend lepszy w danym roku.
Warunek wdrozenia weekendu ustalony przed pomiarem: plus w wiekszosci lat na obu gieldach i weekend lepszy od kontroli w wiekszosci lat.
"""
import os, sys, time, itertools
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import swiat_u100 as U
SYS4 = U.SYS4


def main():
    Wd = U.zbuduj(); P, idx, n = Wd["P"], Wd["idx"], Wd["n"]
    dow = idx.dayofweek.to_numpy(); kr = Wd["krach"]
    hh = lambda c: min(max(int(c), 0), n - 1)
    rok = lambda tx: tx.groupby(idx[np.clip(tx.pl.astype(int), 0, n - 1)].year).pnl.sum()
    pol = lambda tx: tx.groupby(idx[np.clip(tx.pl.astype(int), 0, n - 1)].strftime("%Y") + np.where(idx[np.clip(tx.pl.astype(int), 0, n - 1)].month <= 6, "a", "b")).pnl.sum()
    dni = lambda dd: (lambda e, czas: kr(e, czas) * (0.0 if (e["sys"] == "DEV" and dow[hh(czas)] in dd) else 1.0))
    EK = dict(ekstra=dict(E=40, m=0.25, usd=0.0))
    W = {"dzis": U.graj(Wd, P, SYS4),
         "weekend DEV x0": U.graj(Wd, P, SYS4, mnoz_t=dni((5, 6))),
         "+40 x 0,25 pulap=saldo": U.graj(Wd, P, SYS4, **EK),
         "oba": U.graj(Wd, P, SYS4, mnoz_t=dni((5, 6)), **EK)}
    kon = [U.graj(Wd, P, SYS4, mnoz_t=dni(pr)) for pr in itertools.combinations(range(5), 2)]
    print(f"\n  wariant | {U.NAGL}")
    for k, w in W.items(): print(f"  {k:<26} | {U.linia(w)}", flush=True)
    R = {k: rok(w["txdf"]) for k, w in W.items()}; RK = [rok(k["txdf"]) for k in kon]
    print("\nZYSK USDT NA ROK (start 1000; rok wg zamkniecia transakcji) i roznica vs dzis | kontrola weekendu: lepszy od x/10 par")
    for y in R["dzis"].index:
        b = R["dzis"][y]
        print(f"  {y}: dzis {b:+7.0f} | " + " | ".join(f"{k} {R[k].get(y, 0) - b:+6.0f}" for k in list(W)[1:]) +
              f" | kontrola {sum(R['weekend DEV x0'].get(y, 0) > r.get(y, 0) for r in RK)}/10", flush=True)
    Pd = {k: pol(w["txdf"]) for k, w in W.items()}
    print("\nPOLROCZA (a = I-VI, b = VII-XII): roznica vs dzis")
    for y in Pd["dzis"].index:
        print(f"  {y}: dzis {Pd['dzis'][y]:+7.0f} | " + " | ".join(f"{k} {Pd[k].get(y, 0) - Pd['dzis'][y]:+6.0f}" for k in list(W)[1:]))
    tx = W["dzis"]["txdf"]; dev = tx[tx.sys == "DEV"]
    we = dow[np.clip(dev.pl.astype(int), 0, n - 1)] >= 5
    print(f"\nDEV w dzis wg dnia zamkniecia: weekend {we.sum()} tx sr. {dev.pnl[we].mean():+.2f} USDT, robocze {(~we).sum()} tx sr. {dev.pnl[~we].mean():+.2f}")
    print(f"(czas {time.time() - Wd['t_']:.0f} s)")


if __name__ == "__main__":
    main()
