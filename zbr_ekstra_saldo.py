#!/usr/bin/env python3
"""ZBR: DODATKOWE MIEJSCA BEZ GRY PONAD SALDO (2026-10-22, "Ok puść ten test" po zbr_snp_ekstra.py).

Swiat i portfel: swiat_u100 (wdrozony ZBR 21.10 na U100 na tamten dzien, +59,0 / +59,4 %/rok).
zbr_snp_ekstra: +40 miejsc x 0,25 gdy pelno -> rok +4,0/+3,9, WR +2,9/+2,5, ale pulap podniesiony o 400 USDT (do 1,4x salda).
Pytania: (1) jak CZESTO i jak WYSOKO zaangazowanie (suma wartosci otwartych pozycji) przekracza saldo zrealizowane,
(2) czy zysk zostaje przy twardym pulapie = saldo (usd 0 — dodatkowe miejsca tylko, gdy brak MIEJSC, pieniadze jak dzis).
Warianty ustalone przed pomiarem: dzis | stawka 4,5% (odniesienie) | +40 x 0,25 usd 400 (odtworzenie) | usd 200 |
usd 0: +40 x 0,25, +40 x 0,5, +80 x 0,25.
"""
import os, sys, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import swiat_u100 as U
SYS4 = U.SYS4


def ekspozycja(sl, od, koniec):
    """czas w godzinach z zaangazowaniem / saldem powyzej progow (stala miedzy zdarzeniami), maksimum, dni z przekroczeniem"""
    sl = sorted(sl); t = np.array([x[0] for x in sl] + [koniec]); r = np.array([x[1] / max(x[2], 1e-9) for x in sl])
    dt = np.clip(np.minimum(t[1:], koniec) - np.maximum(t[:-1], od), 0, None); cal = dt.sum()
    pr = {q: dt[r > q].sum() for q in (0.8, 1.0, 1.1, 1.2)}
    dni = len({int(x // 24) for x, y in zip(t[:-1], r) if y > 1.0 + 1e-9 and x >= od})
    return r.max() if len(r) else 0.0, pr, cal, dni


def main():
    Wd = U.zbuduj(); P, n, od = Wd["P"], Wd["n"], Wd["od"]
    print("wariant | " + U.NAGL + " | vs dzis: rok / WR / TxPD / spadek / najg. 45 d | zaangazowanie/saldo: max, godzin > 0,8 / 1,0 / 1,1 / 1,2, dni > 1,0")
    w0 = None
    for nz, kw in [("dzis", {}), ("ODNIESIENIE: stawka 4,5%", dict(proc=4.5)),
                   ("+40 x 0,25, pulap +400 (jak poprzednio)", dict(ekstra=dict(E=40, m=0.25, usd=400.0))),
                   ("+40 x 0,25, pulap +200", dict(ekstra=dict(E=40, m=0.25, usd=200.0))),
                   ("+40 x 0,25, PULAP = SALDO", dict(ekstra=dict(E=40, m=0.25, usd=0.0))),
                   ("+40 x 0,5, PULAP = SALDO", dict(ekstra=dict(E=40, m=0.5, usd=0.0))),
                   ("+80 x 0,25, PULAP = SALDO", dict(ekstra=dict(E=80, m=0.25, usd=0.0)))]:
        sl = []; w = U.graj(Wd, P, SYS4, slad=sl, **kw)
        mx, pr, cal, dni = ekspozycja(sl, od, n)
        d = "" if w0 is None else (f" | {w['cagr'] - w0['cagr']:+5.1f} / {(w['tr'] - w0['tr']) * 100:+4.1f} / {w['txpd'] - w0['txpd']:+5.2f} / "
                                   f"{w['dd_ch'] - w0['dd_ch']:+5.1f} / {w['najg'] - w0['najg']:+5.1f}")
        if w0 is None: w0 = w; d = " | -"
        print(f"  {nz:<40} | {U.linia(w)}{d} | {mx:4.2f}, " + " / ".join(f"{pr[q]:6.0f} h" for q in (0.8, 1.0, 1.1, 1.2)) +
              f" (z {cal:.0f} h), {dni} dni", flush=True)
    print(f"(czas {time.time() - Wd['t_']:.0f} s)")


if __name__ == "__main__":
    main()
