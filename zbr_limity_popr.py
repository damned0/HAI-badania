#!/usr/bin/env python3
"""LIMITY OD NOWA (2026-12-27) na poprawionym celu: limit na monete, liczba pozycji, laczne zaangazowanie. Baza: cel 30, DEV 0,55, bez przerwy; z dokupieniem i bez."""
s9 = open("zbr_diagnoza.py").read()
exec(s9.split('\nprint(f"\\ndane 1h do')[0].split('"""', 2)[2])
_wej1 = _wej
def na(j, otw): return sum(q["u1"] + q["u2"] for q in otw.values() if q["j"] == j)
def _wej(zr, j, u1, saldo, otw, g):
    z = REG.get("cap") and na(j, otw) + u1 > REG["cap"] * saldo or REG.get("nmax") and len(otw) >= REG["nmax"] or REG.get("tot") and sum(q["u1"] + q["u2"] for q in otw.values()) + u1 > REG["tot"] * saldo
    if z: ST["ile"] += 1; return 0.0
    return _wej1(zr, j, u1, saldo, otw, g)
def _noga(j, u2, saldo, otw): return not REG.get("cap") or na(j, otw) + u2 <= REG["cap"] * saldo
baza("5m", 0.30)
for nm_, Q_ in (("BEZ dokupienia", P), ("Z dokupieniem", zflash())):
    R = []
    for w_, z_ in [("bez limitu", {})] + [(f"moneta <= {k_:.0%}", dict(cap=k_)) for k_ in (.04, .05, .06, .08, .10, .12)] + [(f"max {k_} pozycji", dict(nmax=k_)) for k_ in (12, 15, 20, 30)] + [(f"razem <= {k_:.0%}", dict(tot=k_)) for k_ in (.5, .7)]:
        R.append(odpor(bieg(w_, Q_, **z_), Q_, **z_))
    print(f"\n=== {nm_} ==="); tab(R)
print("czas koniec")
