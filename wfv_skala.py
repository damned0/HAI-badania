#!/usr/bin/env python3
"""SKALOWANIE JEDNOSTKAMI (2026-10-20, "gdyby to skalować już od początku? Saldo 500$ i co 50$ albo do slotu albo dokładki").

Pomysl: zamiast sztywnych 20 miejsc x 50 USDT i pulapu 1000 — saldo dzielone na jednostki po 50 USDT; kazda jednostka idzie
na nowa pozycje (1 jednostka) albo dokladke (2 jednostki). Pulap = biezace saldo zrealizowane: zarobek = wiecej jednostek,
strata = mniej. Stawka stala (50), wiec rosnie liczba pozycji, nie ich wielkosc.
Uniwersum i wejscia jak wdrozone na ZBR (wfv_dokladka.swiat: wiek >= 24 m., top 150, DEV/SNP/FNL/ONE, funding, bezpieczniki).
Warianty: dzis (1000, 20 miejsc, pulap staly) | 1000 jednostki | 500 x 10 miejsc staly | 500 jednostki |
          dla porownania: 500, stawka 10% salda rosnaca (wieksze pozycje zamiast wiecej pozycji).
Wynik w USDT i w % salda startowego. POSREDNIE=1: wersje posrednie (pulap 80/90% salda, limit pozycji, rezerwa na dokladki).
"""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wfv_dokladka as WD
z = WD.z
SS = ["DEV", "SNP", "FNL", "ONE"]


def main():
    P, S, idx, n, od, okna, pol, t_ = WD.swiat()
    dni = (idx[-1] - idx[od]).days
    print(f"=== SKALOWANIE JEDNOSTKAMI: gielda {WD.GIELDA.upper()}, wiek >= 24 m. top 150, {idx[od]:%Y-%m-%d}..{idx[-1]:%Y-%m-%d} ({dni} dni)", flush=True)
    WAR = [("dzis: 1000, 20 miejsc x 50, pulap 1000", dict(saldo0=1000, proc=5.0, max_poz=20)),
           ("1000, jednostki 50, pulap = saldo", dict(saldo0=1000, proc=5.0, max_poz=None, pulap_saldo=True)),
           ("500, 10 miejsc x 50, pulap 500", dict(saldo0=500, proc=10.0, max_poz=10)),
           ("500, jednostki 50, pulap = saldo", dict(saldo0=500, proc=10.0, max_poz=None, pulap_saldo=True)),
           ("500, stawka 10% salda rosnaca", dict(saldo0=500, proc=10.0, max_poz=10, rosnie=True))]
    if os.environ.get("POSREDNIE") == "1":          # 20.10 "Policz": wersje posrednie miedzy dzis a jednostkami
        WAR = [WAR[0], WAR[1],
               ("1000, jednostki, pulap = 80% salda", dict(saldo0=1000, proc=5.0, max_poz=None, pulap_saldo=True, L=0.8)),
               ("1000, jednostki, pulap = 90% salda", dict(saldo0=1000, proc=5.0, max_poz=None, pulap_saldo=True, L=0.9)),
               ("1000, jednostki, max 25 pozycji", dict(saldo0=1000, proc=5.0, max_poz=25, pulap_saldo=True)),
               ("1000, jednostki, max 30 pozycji", dict(saldo0=1000, proc=5.0, max_poz=30, pulap_saldo=True)),
               ("1000, jednostki, 20% salda tylko na dokladki", dict(saldo0=1000, proc=5.0, max_poz=None, pulap_saldo=True, rez=0.2)),
               ("dzis + pulap 1200 (dokladki sie mieszcza)", dict(saldo0=1000, proc=5.0, max_poz=20, L=1.2)),
               ("dzis, 16 miejsc + 200 na dokladki", dict(saldo0=1000, proc=5.0, max_poz=20, rez=0.2))]
    if os.environ.get("POSREDNIE") == "3":          # 20.10 "dostroic wielkosci i dokladki plus ilosc slotow" (start 200-500 -> proporcje)
        print("  jednostka % startu | dokladka | max poz. | rocznie | WR | TxPD | PF | spadek | najg. okno 45 d (% startu) | okna+ | polowy (% startu)", flush=True)
        for u in (2.5, 5.0, 7.5, 10.0):
            for dm in (0.0, 1.0, 2.0):
                Pd = [dict(e, w2=e["w2"] * dm / 2.0) if e.get("t2") is not None and dm > 0 else (dict(e, t2=None) if e.get("t2") is not None else e) for e in P]
                for mp in (15, 20, 30, 40, None):
                    w = z.graj(Pd, S, idx, SS, 1000, u, 1, False, od, None, max_poz=mp, bezp=WD.BZ, pulap_saldo=True)
                    tx = pd.DataFrame(w["tx"], columns=["pl", "sys", "pnl"])
                    o = [tx[(tx.pl >= x) & (tx.pl < y)].pnl.sum() for x, y in okna]
                    print(f"  {u:5.1f}% | {dm:.0f}x | {str(mp):>4} | {w['cagr']:+5.0f}% | {w['tr']:5.1%} | {w['txpd']:4.2f} | {w['pf']:4.2f} | {w['dd_ch']:6.1f}% | "
                          f"{min(o) / 10:+6.1f}% | {sum(x > 0 for x in o)}/{len(o)} | {tx[tx.pl < pol].pnl.sum() / 10:+6.0f}% / {tx[tx.pl >= pol].pnl.sum() / 10:+6.0f}%", flush=True)
        return
    if os.environ.get("POSREDNIE") == "2":          # 20.10 "25 slotow i saldo 500"
        WAR = [WAR[0], ("500, 10 miejsc x 50, pulap 500 (bez jednostek)", dict(saldo0=500, proc=10.0, max_poz=10)),
               ("500, jednostki, bez limitu pozycji", dict(saldo0=500, proc=10.0, max_poz=None, pulap_saldo=True))]
        for mp in (15, 20, 25, 30):
            WAR.append((f"500, jednostki, max {mp} pozycji", dict(saldo0=500, proc=10.0, max_poz=mp, pulap_saldo=True)))
        WAR.append(("1000, jednostki, max 25 pozycji", dict(saldo0=1000, proc=5.0, max_poz=25, pulap_saldo=True)))
    for nz, a in WAR:
        s0 = a["saldo0"]
        w = z.graj(P, S, idx, SS, s0, a["proc"], a.get("L", 1), a.get("rosnie", False), od, None, max_poz=a["max_poz"], bezp=WD.BZ,
                   pulap_saldo=a.get("pulap_saldo", False), rezerwa_dok=a.get("rez", 0.0))
        tx = pd.DataFrame(w["tx"], columns=["pl", "sys", "pnl"])
        o = [tx[(tx.pl >= x) & (tx.pl < y)].pnl.sum() for x, y in okna]
        lata = " ".join(f"{k}:{v / s0 * 100:+.0f}%" for k, v in w["lata"].items())
        print(f"  {nz:<40} | koniec {w['kon']:8.0f} USDT ({(w['kon'] / s0 - 1) * 100:+6.0f}%), rocznie {w['cagr']:+5.0f}% | WR {w['tr']:5.1%} | "
              f"TxPD {w['txpd']:4.2f} | PF {w['pf']:4.2f} | spadek {w['dd_ch']:6.1f}% | najg. okno {min(o):+7.0f} USDT ({min(o) / s0 * 100:+5.1f}% startu) | "
              f"okna+ {sum(x > 0 for x in o)}/{len(o)} | polowy {tx[tx.pl < pol].pnl.sum():+7.0f} / {tx[tx.pl >= pol].pnl.sum():+7.0f} | lata {lata}", flush=True)


if __name__ == "__main__":
    main()
