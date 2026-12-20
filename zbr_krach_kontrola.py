#!/usr/bin/env python3
"""KONTROLA KRACHU (2026-12-20). W zbr_krach_trend krach z 2 zdarzeniami dawal prawie tyle co krach z 29 — podejrzenie: zysk
bierze sie z tego, ze DEV pozycza dodatkowe 20% salda (pusty koszyk NOW), a nie z transakcji krachu. Kontrola:
 a) obecny; b) pusty NOW 20% (DEV pozycza); c) DEV 45% zamiast 25%; d) krach 20% BEZ pozyczania z NOW; e) krach 20% z pozyczaniem."""
import os, time
src_d = open("zbr_dokladka.py").read()
exec(src_d.split('\nprint("\\n=== 1)')[0])
TX["DEV"], TX["SNP"] = GEN["24H"]["DEV"], GEN["24H"]["SNP"]
PUSTE = TX["TRD"].iloc[:0].assign(zr="NOW")
KR, NOW_K = krach(24, 0.12, 0.5, 10, 72, None, "spadle")[0], 10
PZ = dict(pozycz=("SNP", "SHR", "NOW"), b=1.0)
WAR = [("a) obecny", PUSTE, U0, POZ0), ("b) pusty koszyk 20% (DEV pozycza)", PUSTE, dict(U0, NOW=0.2), PZ),
       ("c) DEV 45% bez krachu", PUSTE, dict(U0, DEV=0.45), POZ0), ("c2) DEV 35% bez krachu", PUSTE, dict(U0, DEV=0.35), POZ0),
       ("d) krach 20%, DEV NIE pozycza z krachu", KR, dict(U0, NOW=0.2), POZ0), ("e) krach 20%, DEV pozycza", KR, dict(U0, NOW=0.2), PZ),
       ("f) krach 10%, DEV NIE pozycza z krachu", KR, dict(U0, NOW=0.1), POZ0)]
R = []; WY = {}
for nm, Q, ud, kw in WAR:
    TX["NOW"] = Q; mm, _ = licz3(nm, ud, **kw); R.append(mm); WY[nm] = (Q, ud, kw)
print(pd.DataFrame(R).drop(columns=["najg_mies"]).to_string(index=False), flush=True)
R = []
for nm, (Q, ud, kw) in WY.items():
    TX["NOW"] = Q; rng = np.random.default_rng(19); L = []
    for i in range(100):
        mk = {k_: rng.random(len(v_)) >= 0.30 for k_, v_ in TX.items()}
        mm, _ = licz3(nm, ud, maska=mk, wycena=(i < 20), **kw); L.append(mm)
    L = pd.DataFrame(L)
    R.append(dict(wariant=nm, los_p5=round(np.percentile(L.rocznie_proc, 5), 1), los_med=round(L.rocznie_proc.median(), 1),
                  spadek_med=round(L.spadek_z_otwartymi.iloc[:20].median(), 1), spadek_najg=round(L.spadek_z_otwartymi.iloc[:20].min(), 1)))
print(pd.DataFrame(R).to_string(index=False))
