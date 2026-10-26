#!/usr/bin/env python3
"""ZBR PRZED I PO ZMIANACH 25-26.10 ("policz to wszystko po wdrozeniu ile zyskujemy").
Portfel KH+T10 jak live (glowny DEV/FNL/ONE/HYB 70 + SNP 20 + trend 10, stawka co 200). Kolejno dokladane:
  0 PRZED      hybryda prog 0,9913 / limit 1,0 rozst., wyjscie po czasie zrodla, bez stopu, bez rezerwy
  1 +TRZYMAJ   stratne SNP/FNL/ONE do zera, max 48 h (wyjscia_be wariant A48) + stop awaryjny -80%
  2 +REZERWA   rezerwa 30% pulapu na dokladki
  3 +HYBRYDA   hybryda prog 0,995 / limit 1,5 rozst. (zmiana czeka na zgode)
  oraz kazda zmiana osobno wzgledem PRZED. Hybryda tylko w okresie sygnalow 2025-02..2026-08."""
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
    od = Wd["od"]
    H0 = [e for e in HS.nogi_hyb(Wd, 0.9913, 1.0) if e["t1"] >= od]; H1 = [e for e in HS.nogi_hyb(Wd, 0.995, 1.5) if e["t1"] >= od]
    tr = WB.wariant("A", 0.0, 48, None, 80)

    def hak(hyb, trzymaj):
        def h(Q, Wd_):
            Q = [e for e in Q if e["sys"] != "HYB"] + hyb
            return tr(Q, Wd_) if trzymaj else Q
        return h
    W = [("0 PRZED", H0, False, 0.0), ("1 +TRZYMAJ48 +STOP80", H0, True, 0.0), ("2 +REZERWA30 (wdrazane)", H0, True, 0.3),
         ("3 +HYBRYDA 0,995/1,5", H1, True, 0.3), ("tylko REZERWA30", H0, False, 0.3), ("tylko HYBRYDA 0,995/1,5", H1, False, 0.0)]
    for nz, hyb, trz, rez in W:
        print(f"\n================ {nz}", flush=True)
        ZK.PRZED_GRA = hak(hyb, trz); ZK.GRAJ_EXTRA = dict(rezerwa_dok=rez) if rez else {}
        ZK.main()


if __name__ == "__main__":
    main()
