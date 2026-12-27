#!/usr/bin/env python3
"""WOLNE PIENIADZE OD NOWA (2026-12-27): udzial DEV 0,35 + 0..0,35 na poprawionym celu (5m po wypelnieniu); z celem 30% i bez, bez dokupienia i przerwy oraz z nimi."""
s9 = open("zbr_diagnoza.py").read()
exec(s9.split('\nprint(f"\\ndane 1h do')[0].split('"""', 2)[2])
UB0 = dict(UB); print("udzialy bazowe", UB0)
for tp in (0.30, 0):
    baza("5m", tp); R = []; Qf = zflash()
    for g_ in (0, .10, .20, .35):
        UBP = dict(UB0); UBP["DEV"] = UB0["DEV"] + g_
        for nm_, Q_, z_ in (("czysty", P, {}), ("dokup+przerwa", Qf, dict(prz=.10))): R.append(odpor(bieg(f"DEV {UBP['DEV']:.2f} {nm_}", Q_, **z_), Q_, **z_))
    print(f"\n=== cel {tp:.0%} ==="); tab(R)
print("czas koniec")
