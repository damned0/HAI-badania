#!/usr/bin/env python3
"""ZBR — SHORT: POJEDYNCZE ZMIANY (2026-12-21). Kontrola do zbr_short3: najlepszy wariant (luzna bramka + slabe30 + cel20 + odbicie 8%)
wygrywa 2023-25, ale przegrywa 2026. Tu kazda zmiana osobno i parami, po latach + odpornosc — co naprawde pomaga."""
import os, time
src = open("zbr_short3.py").read()
exec(src.split('\nP0 = short3(')[0])
WAR = [("PRODUKCJA", None),
       ("tylko odbicie 8%", ("obecna", "wszystkie", 0, 10, 15, 0.08, 168)),
       ("tylko slabe30", ("obecna", "slabe30", 0, 10, 15, 0.12, 168)),
       ("tylko luzna bramka", ("luzna", "wszystkie", 0, 10, 15, 0.12, 168)),
       ("tylko cel 20%", ("obecna", "wszystkie", 0, 20, 15, 0.12, 168)),
       ("tylko cel 15%", ("obecna", "wszystkie", 0, 15, 15, 0.12, 168)),
       ("odbicie 8% + cel 15%", ("obecna", "wszystkie", 0, 15, 15, 0.08, 168)),
       ("odbicie 8% + cel 20%", ("obecna", "wszystkie", 0, 20, 15, 0.08, 168)),
       ("odbicie 8% + slabe30", ("obecna", "slabe30", 0, 10, 15, 0.08, 168)),
       ("odbicie 8% + luzna", ("luzna", "wszystkie", 0, 10, 15, 0.08, 168)),
       ("odbicie 8% + cel 15% + luzna", ("luzna", "wszystkie", 0, 15, 15, 0.08, 168)),
       ("odbicie 10%", ("obecna", "wszystkie", 0, 10, 15, 0.10, 168)),
       ("odbicie 6%", ("obecna", "wszystkie", 0, 10, 15, 0.06, 168)),
       ("NAJLEPSZY z short3 (luzna+slabe30+cel20+odb8)", ("luzna", "slabe30", 0, 20, 15, 0.08, 168))]
V = {}; R = []
for nm, a in WAR:
    P = NOWY0 if a is None else short3(*a); V[nm] = P; R.append(ocen(nm, P))
    print(f"  {nm} ({time.time()-T8:.0f}s)", flush=True)
print(pd.DataFrame(R).to_string(index=False), flush=True)
R = []
for nm, _ in WAR:
    TX["NOWY"] = V[nm]; rng = np.random.default_rng(19); L = []
    for i in range(100):
        mk = {k_: rng.random(len(v_)) >= 0.30 for k_, v_ in TX.items()}
        mm, _ = licz3(nm, UB, maska=mk, wycena=(i < 20), **POZ0); L.append(mm)
    TX["NOWY"] = NOWY0; L = pd.DataFrame(L)
    R.append(dict(wariant=nm, los_p5=round(np.percentile(L.rocznie_proc, 5), 1), los_med=round(L.rocznie_proc.median(), 1),
                  spadek_med=round(L.spadek_z_otwartymi.iloc[:20].median(), 1), spadek_najg=round(L.spadek_z_otwartymi.iloc[:20].min(), 1),
                  **{f"med{y}": round(L[f"r{y}"].median(), 1) for y in LATA}))
print(pd.DataFrame(R).to_string(index=False))
