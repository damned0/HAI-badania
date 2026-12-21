#!/usr/bin/env python3
"""ZBR — NOWY PODZIAL SALDA (2026-12-21, kierunek 3). Baza = PRODUKCJA od 21.12 (KRH + zalamanie indeksu, blokada duplikatu,
DEV pozycza wolne SNP+SHR). Dzis DEV 25 / SNP 25 / SHORT 30 / TREND 20 (= 100) + KRACH 20 na wierzch.
Siatka co 5 pkt: DEV 15..50, SNP 0..35, SHORT 0..40, TREND = 100 - reszta (0..35); KRACH 10/20/30.
Etap 1 bez wyceny otwartych (szybko), wybor na 2023-24; etap 2: 25 najlepszych + produkcja z wycena; etap 3 odpornosc 6 najlepszych."""
import os, time, itertools
src7 = open("zbr_short7.py").read()
exec(src7.split("\nWAR = {}")[0])
T10 = time.time()
DUP = True
SHR_PROD = U(NOWY0, zal_ind(10, "W1")); TX["NOWY"] = SHR_PROD


def wiersz(nm, mm):
    return dict(wariant=nm, rocznie=mm["rocznie_proc"], spadek=mm["spadek_z_otwartymi"], ocena=mm["ocena"],
                **{f"r{y}": mm[f"r{y}"] for y in LATA}, ucz=round((mm["r2023"] + mm["r2024"]) / 2, 1), spr=round((mm["r2025"] + mm["r2026"]) / 2, 1))

def nazwa(u): return f"DEV {u['DEV']*100:.0f} / SNP {u['SNP']*100:.0f} / SHR {u['SHR']*100:.0f} / TRD {u['TRD']*100:.0f} + KRH {u['NOW']*100:.0f}"

SIATKA = []
for dv, sn, sh in itertools.product(range(15, 55, 5), range(0, 40, 5), range(0, 45, 5)):
    tr = 100 - dv - sn - sh
    if 0 <= tr <= 35:
        for kr in (10, 20, 30):
            SIATKA.append({"DEV": dv / 100, "SNP": sn / 100, "SHR": sh / 100, "TRD": tr / 100, "NOW": kr / 100})
print(f"siatka: {len(SIATKA)} podzialow", flush=True)
pd.set_option("display.width", 300); pd.set_option("display.max_columns", 40)

R = []; UD = {}
for i, u in enumerate(SIATKA):
    u_ = {k: v_ for k, v_ in u.items() if v_ > 0}
    if "SHR" not in u_: u_["SHR"] = 0.0
    mm, _ = licz3(nazwa(u), u_, wycena=False, **POZ0); R.append(wiersz(nazwa(u), mm)); UD[nazwa(u)] = u_
    if i % 50 == 0: print(f"  {i}/{len(SIATKA)} ({time.time()-T10:.0f}s)", flush=True)
D1 = pd.DataFrame(R)
D1["ocena_ucz"] = D1.ucz / D1.spadek.abs()
print("\n=== 1) 30 najlepszych wg zysku 2023-24 (spadek po zamknieciach) ===")
print(D1.sort_values("ucz", ascending=False).head(30).to_string(index=False), flush=True)
print("\n=== 1b) 30 najlepszych wg zysk/spadek 2023-24 ===")
print(D1.sort_values("ocena_ucz", ascending=False).head(30).to_string(index=False), flush=True)

PN = nazwa({"DEV": .25, "SNP": .25, "SHR": .30, "TRD": .20, "NOW": .20})
kand = list(dict.fromkeys([PN] + list(D1.sort_values("ucz", ascending=False).wariant[:15]) + list(D1.sort_values("ocena_ucz", ascending=False).wariant[:10])))
print("\n=== 2) z wycena otwartych ===", flush=True)
R = []
for w in kand:
    mm, _ = licz3(w, UD[w], **POZ0); R.append(wiersz(w, mm))
D2 = pd.DataFrame(R); D2["ocena_ucz"] = (D2.ucz / D2.spadek.abs()).round(2)
print(D2.sort_values("ucz", ascending=False).to_string(index=False), flush=True)

print("\n=== 3) ODPORNOSC ===")
naj = list(dict.fromkeys([PN] + list(D2.sort_values("ucz", ascending=False).wariant[:3]) + list(D2.sort_values("ocena_ucz", ascending=False).wariant[:3])))
R = []
for w in naj:
    rng = np.random.default_rng(19); L = []
    for i in range(100):
        mk = {k_: rng.random(len(v_)) >= 0.30 for k_, v_ in TX.items()}
        mm, _ = licz3(w, UD[w], maska=mk, wycena=(i < 20), **POZ0); L.append(mm)
    L = pd.DataFrame(L)
    R.append(dict(wariant=w, los_p5=round(np.percentile(L.rocznie_proc, 5), 1), los_med=round(L.rocznie_proc.median(), 1),
                  spadek_med=round(L.spadek_z_otwartymi.iloc[:20].median(), 1), spadek_najg=round(L.spadek_z_otwartymi.iloc[:20].min(), 1),
                  **{f"med{y}": round(L[f"r{y}"].median(), 1) for y in LATA}))
    print(f"  {w} ({time.time()-T10:.0f}s)", flush=True)
print(pd.DataFrame(R).to_string(index=False))
print(f"\nczas calosci {time.time()-T10:.0f}s")
