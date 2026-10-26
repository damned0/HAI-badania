#!/usr/bin/env python3
"""ZBR W OBECNYM USTAWIENIU (2026-10-26, "TxPD WR i PF plus policz przy spadku -90% sl jeszcze").
Portfel KH+T10 jak live (glowny DEV/FNL/ONE/HYB 70 + SNP 20 + trend 10, stawka co 200), hybryda 0,9913 / limit 1,0,
wyjscie po czasie zrodla (bez trzymania), rezerwa 30% na dokladki. Warianty stopu awaryjnego DEV/SNP/FNL/ONE: brak / -80% / -90%."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import swiat_u100 as U
import zbr_konfig as ZK
import wyjscia_be as WB
import hyb_siatka as HS
_W = {}; _ZB = U.zbuduj


def zb():
    if "w" not in _W: _W["w"] = _ZB()
    return _W["w"]


def main():
    U.zbuduj = zb; Wd = zb()
    os.environ.setdefault("KROKI", "200"); os.environ["KONFIGI"] = "KH+T10"; os.environ.setdefault("MIES_EXTRA", "2025-10")
    H0 = [e for e in HS.nogi_hyb(Wd, 0.9913, 1.0) if e["t1"] >= Wd["od"]]
    for stop in [None if s_ == "0" else int(s_) for s_ in os.environ.get("STOPY", "0,80,90").split(",")]:
        st = WB.wariant("baza", 0.0, 0, None, stop)
        print(f"\n================ OBECNY ZBR, stop {('-' + str(stop) + '%') if stop else 'brak'}", flush=True)
        ZK.PRZED_GRA = lambda Q, Wd_, st=st: st([e for e in Q if e["sys"] != "HYB"] + H0, Wd_)
        ZK.GRAJ_EXTRA = dict(rezerwa_dok=0.3); ZK.main()


if __name__ == "__main__":
    main()
