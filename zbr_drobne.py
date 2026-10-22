#!/usr/bin/env python3
"""DROBNE USPRAWNIENIA ZBR (2026-10-22, "pomysl z DeepSeek" — wybrane z 11 propozycji, bez juz zmierzonych).

Swiat i portfel: swiat_u100 (wdrozony ZBR 21.10 na U100 na tamten dzien, +59,0 / +59,4 %/rok).
A. WEEKEND (knoty_stawka: DEV i SNP w weekend wyraznie slabsze, FNL lepszy) — dzien wypelnienia UTC, stawka nogi 1 i dokladki:
   DEV x0,5 | DEV x0 | DEV+SNP x0 | DEV+SNP x0 i FNL x1,5.
   KONTROLA: ta sama regula w 2 dni robocze zamiast sob/ndz (wszystkie 10 par pon-pt).
B. PRZERWA po zamknieciu pozycji na monecie (DeepSeek "cooldown"): 4 / 12 / 24 h bez ponownego wejscia na te monete.
C. STAWKA ROSNACA Z SALDEM (co 50 USDT): caly przyrost / polowa przyrostu (DeepSeek "tiered stake").
D. DEV BEZ DOKLADKI (DeepSeek "siatka dokladki" — 14/21 i 16/24, 18/27 juz mierzone 14.10).
"""
import os, sys, time, itertools
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import swiat_u100 as U
SYS4 = U.SYS4


def main():
    Wd = U.zbuduj(); P, idx, n = Wd["P"], Wd["idx"], Wd["n"]
    dow = idx.dayofweek.to_numpy(); kr = Wd["krach"]
    hh = lambda c: min(max(int(c), 0), n - 1)
    w0 = U.graj(Wd, P, SYS4)
    print(f"\n  wariant | {U.NAGL} | vs dzis: rok / WR / TxPD / spadek / najg. 45 d\n  {'dzis':<44} | {U.linia(w0)}", flush=True)

    def wiersz(nz, w, dod=""):
        print(f"  {nz:<44} | {U.linia(w)} | {w['cagr'] - w0['cagr']:+5.1f} / {(w['tr'] - w0['tr']) * 100:+4.1f} / {w['txpd'] - w0['txpd']:+5.2f} / "
              f"{w['dd_ch'] - w0['dd_ch']:+5.1f} / {w['najg'] - w0['najg']:+5.1f}{dod}", flush=True)

    def dni(mnoz, dd):
        return lambda e, czas: kr(e, czas) * (mnoz.get(e["sys"], 1.0) if dow[hh(czas)] in dd else 1.0)

    print("\n################ A. WEEKEND (dzien wypelnienia UTC)")
    for nz, mnoz in (("DEV x0,5", {"DEV": 0.5}), ("DEV x0", {"DEV": 0.0}), ("DEV+SNP x0", {"DEV": 0.0, "SNP": 0.0}),
                     ("DEV+SNP x0, FNL x1,5", {"DEV": 0.0, "SNP": 0.0, "FNL": 1.5})):
        w = U.graj(Wd, P, SYS4, mnoz_t=dni(mnoz, (5, 6)))
        kon = [U.graj(Wd, P, SYS4, mnoz_t=dni(mnoz, pr)) for pr in itertools.combinations(range(5), 2)]
        wiersz(f"weekend: {nz}", w, f" | KONTROLA 2 dni robocze (10 par): rok {np.mean([k['cagr'] for k in kon]):+6.1f} "
               f"(weekend lepszy od {sum(w['cagr'] > k['cagr'] for k in kon)}/10), WR {np.mean([k['tr'] for k in kon]):5.1%}, "
               f"spadek {np.mean([k['dd_ch'] for k in kon]):6.1f}")
    print("\n################ B. PRZERWA PO ZAMKNIECIU POZYCJI NA MONECIE")
    for h in (4, 12, 24):
        wiersz(f"przerwa {h} h", U.graj(Wd, P, SYS4, przerwa=h))
    print("\n################ C. STAWKA ROSNACA Z SALDEM (co 50 USDT)")
    for nz, sk in (("caly przyrost", 1.0), ("polowa przyrostu", 0.5)):
        wiersz(f"rosnie: {nz}", U.graj(Wd, P, SYS4, rosnie=True, skala=sk))
    print("\n################ D. DEV BEZ DOKLADKI")
    Q = [dict(e) for e in P]
    for e in Q:
        if e["sys"] == "DEV": e["t2"] = None
    wiersz("DEV bez dokladki", U.graj(Wd, Q, SYS4))
    print(f"(czas {time.time() - Wd['t_']:.0f} s)")


if __name__ == "__main__":
    main()
