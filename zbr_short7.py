#!/usr/bin/env python3
"""ZBR — ZALAMANIE INDEKSU JAK NA PRODUKCJI (2026-12-21, "Tak i zrob pomiar od razu"). Wierna wersja do wdrozenia:
sygnal = pierwsza godzina, gdy indeks altow < swoj dolek z 168 h (bez biezacej), przerwa 72 h; short K najwiekszych (obrot 30 d)
W KOLEJNOSCI OD NAJWIEKSZEJ, w tym samym koszyku SHR (30%, 5 miejsc, stawka jak obecny short), wyjscia: cel 15%, stop 25%,
odbicie altow 12%, 168 h. Moneta z otwartym shortem pomijana (na produkcji jedna pozycja na monete). Bez/ z blokada duplikatu."""
import os, time
src = open("zbr_short5.py").read()
exec(src.split("\nV = {}; R = [ocen(")[0])
STARY = 'if zr == "SHR":\n            if sum('
assert _c.count(STARY) == 1
exec("def portfel3" + _c.replace(STARY, 'if zr == "SHR":\n            if DUP and any(q["zr"] == "SHR" and q["j"] == rw.j for q in otw.values()): continue\n            if sum(', 1))
DUP = False


def zal_ind(K, w):
    tp, sl, odb, H = WYJ[w]; out = []; nast = 0
    for t in np.flatnonzero(pierwsza):
        if t < nast or t < start or t >= n - 80: continue
        kand = np.flatnonzero(U2[t] & np.isfinite(o[t + 1]))
        for j in kand[np.argsort(rank[t, kand])][:K]:
            if j == jb: continue
            rw = wyjscie(j, t, t + 1, o[t + 1, j] * 0.999, 0, tp, sl, odb, H)
            if rw: out.append(rw)
        nast = t + 72
    return pd.DataFrame(out, columns=COLS + ["powod"])


def U(*ps): return pd.concat(list(ps)).sort_values("f", kind="stable").reset_index(drop=True)
print(f"zdarzen zalamania indeksu 2023-26: {sum(1 for t in np.flatnonzero(pierwsza) if t >= start)} (przed przerwa 72 h)", flush=True)
WAR = {}
for K in (10, 20):
    for w in ("W3", "W1"):
        P = zal_ind(K, w); WAR[f"+ zalamanie top{K} {w}"] = U(NOWY0, P)
        r = P.r1.to_numpy(); print(f"  top{K} {w}: tx {len(P)}, WR {100*(r>0).mean():.1f}%, sr {r.mean():.2f}%, powody {P.powod.value_counts().to_dict()}", flush=True)
for DUP in (False, True):
    R = [ocen(f"PRODUKCJA (blokada duplikatu={DUP})", NOWY0)] + [ocen(f"{k} (blokada={DUP})", P) for k, P in WAR.items()]
    print(pd.DataFrame(R).to_string(index=False), flush=True)
DUP = True
R = []
for nm, P in [("PRODUKCJA", NOWY0)] + list(WAR.items()):
    TX["NOWY"] = P; rng = np.random.default_rng(19); L = []
    for i in range(100):
        mk = {k_: rng.random(len(v_)) >= 0.30 for k_, v_ in TX.items()}
        mm, _ = licz3(nm, UB, maska=mk, wycena=(i < 20), **POZ0); L.append(mm)
    TX["NOWY"] = NOWY0; L = pd.DataFrame(L)
    R.append(dict(wariant=nm, los_p5=round(np.percentile(L.rocznie_proc, 5), 1), los_med=round(L.rocznie_proc.median(), 1),
                  spadek_med=round(L.spadek_z_otwartymi.iloc[:20].median(), 1), spadek_najg=round(L.spadek_z_otwartymi.iloc[:20].min(), 1),
                  **{f"med{y}": round(L[f"r{y}"].median(), 1) for y in LATA}))
print("\nodpornosc (z blokada duplikatu, jak produkcja):"); print(pd.DataFrame(R).to_string(index=False))
