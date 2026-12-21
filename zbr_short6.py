#!/usr/bin/env python3
"""ZBR — SHORT: DOGRYWKA (2026-12-21). Z zbr_short5: zalamanie indeksu (D) jako dodatek z wyjsciem W3 i tlok longow (C, FR>=0,1%)
— ten drugi mial najlepszy wynik na transakcje (+1,4%), ale nie wszedl do odpornosci. Tu: odpornosc wszystkich + polaczenie."""
import os, time
src = open("zbr_short5.py").read()
exec(src.split("\nV = {}; R = [ocen(")[0])
def U(*ps): return pd.concat(list(ps)).sort_values("f", kind="stable").reset_index(drop=True)
C1 = gen(*SYG["C tlok longow FR>=0,1%"][:1], "W1"); C3 = gen(*SYG["C tlok longow FR>=0,1%"][:1], "W3")
D3 = gen(*SYG["D zalamanie indeksu top20"][:1], "W3"); D1 = gen(*SYG["D zalamanie indeksu top20"][:1], "W1")
D10 = gen(*SYG["D zalamanie indeksu top10"][:1], "W3")
WAR = {"PRODUKCJA": NOWY0, "ZAMIANA C FR0,1 W1": C1, "DODATEK C FR0,1 W1": U(NOWY0, C1), "DODATEK C FR0,1 W3": U(NOWY0, C3),
       "DODATEK D top20 W3": U(NOWY0, D3), "DODATEK D top10 W3": U(NOWY0, D10), "DODATEK D top20 W1": U(NOWY0, D1),
       "DODATEK C FR0,1 W1 + D top20 W3": U(NOWY0, C1, D3)}
R = [ocen(k, P) for k, P in WAR.items()]
print(pd.DataFrame(R).to_string(index=False), flush=True)
R = []
for nm, P in WAR.items():
    TX["NOWY"] = P; rng = np.random.default_rng(19); L = []
    for i in range(100):
        mk = {k_: rng.random(len(v_)) >= 0.30 for k_, v_ in TX.items()}
        mm, _ = licz3(nm, UB, maska=mk, wycena=(i < 20), **POZ0); L.append(mm)
    TX["NOWY"] = NOWY0; L = pd.DataFrame(L); ly = L[[f"r{y}" for y in LATA]].to_numpy()
    R.append(dict(wariant=nm, los_p5=round(np.percentile(L.rocznie_proc, 5), 1), los_med=round(L.rocznie_proc.median(), 1),
                  spadek_med=round(L.spadek_z_otwartymi.iloc[:20].median(), 1), spadek_najg=round(L.spadek_z_otwartymi.iloc[:20].min(), 1),
                  **{f"med{y}": round(L[f"r{y}"].median(), 1) for y in LATA}))
print(pd.DataFrame(R).to_string(index=False))
