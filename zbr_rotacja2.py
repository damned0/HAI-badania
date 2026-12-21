#!/usr/bin/env python3
"""ZBR — ROTACJA, DOGRYWKA Z KONTROLA (2026-12-21). Czy zysk daje SYGNAL, czy samo czestsze granie wieksza stawka?
Kontrola: te same dzialania (x1,5 / x0,5) w LOSOWYCH tygodniach o tym samym udziale czasu (30 losowan, tasowanie blokow 7 dni).
Plus odpornosc dla wariantow OBR 1.1/0.9 i OBA (lepsze w obu polowach, nie weszly do pierwszej czworki) i stale x1,5 / x1,25."""
import os, time
src = open("zbr_rotacja.py").read()
exec(src.split('\nprint("\\n=== 2) CALY ZBR')[0])
T11 = time.time()
def odp(w, mnz):
    global MNZ
    MNZ = mnz; rng = np.random.default_rng(19); L = []
    for i in range(100):
        mk = {k_: rng.random(len(v_)) >= 0.30 for k_, v_ in TX.items()}
        mm, _ = licz3(w, UB, maska=mk, wycena=(i < 20), **POZ0); L.append(mm)
    MNZ = {}; L = pd.DataFrame(L)
    return dict(wariant=w, los_p5=round(np.percentile(L.rocznie_proc, 5), 1), los_med=round(L.rocznie_proc.median(), 1),
                spadek_med=round(L.spadek_z_otwartymi.iloc[:20].median(), 1), **{f"med{y}": round(L[f"r{y}"].median(), 1) for y in LATA})
def tasuj(M, rng):
    B = 168; nb = (n + B - 1) // B; p = rng.permutation(nb)
    return np.concatenate([M[k * B:(k + 1) * B] for k in p])[:n]
KAND = [("PRZ 0.65/0.35", "long x1,5/x0,5"), ("OBR 1.1/0.9", "long x1,5/x0,5"), ("OBA 0.60/0.40 + 1.10/0.90", "long x1,5/x0,5"),
        ("OBR 1.1/0.9", "long x1,5 WLACZ"), ("OBA 0.60/0.40 + 1.10/0.90", "long x1,5 WLACZ"), ("PRZ 0.65/0.35", "long x0,5 WYLACZ")]
print("\n=== 1) KONTROLA: ten sam udzial czasu, losowe tygodnie (30 losowan) ===", flush=True)
R = []
for sg, kto in KAND:
    ON, OFF = SYGN[sg]; MNZ = dzial(ON, OFF, kto); mm, _ = licz3("x", UB, **POZ0); MNZ = {}
    rng = np.random.default_rng(7); L = []
    for i in range(30):
        st = np.where(ON, 1, np.where(OFF, -1, 0)); st = tasuj(st, rng)
        MNZ = dzial(st == 1, st == -1, kto); L.append(licz3("k", UB, wycena=False, **POZ0)[0]); MNZ = {}
    L = pd.DataFrame(L)
    R.append(dict(wariant=f"{sg} | {kto}", sygnal_rocznie=mm["rocznie_proc"], sygnal_spadek=mm["spadek_z_otwartymi"],
                  los_tyg_med=round(L.rocznie_proc.median(), 1), los_tyg_p95=round(np.percentile(L.rocznie_proc, 95), 1),
                  ile_losowych_lepszych=int((L.rocznie_proc >= mm["rocznie_proc"]).sum()),
                  **{f"syg{y}": mm[f"r{y}"] for y in LATA}, **{f"los{y}": round(L[f"r{y}"].median(), 1) for y in LATA}))
    print(f"  {sg} | {kto} ({time.time()-T11:.0f}s)", flush=True)
pd.set_option("display.width", 300); pd.set_option("display.max_columns", 40)
print(pd.DataFrame(R).to_string(index=False), flush=True)
print("\n=== 2) STALE MNOZNIKI LONGOW (bez sygnalu) ===")
R = []
for x in (1.0, 1.1, 1.25, 1.5):
    MNZ = {"DEV": np.full(n, x), "SNP": np.full(n, x)} if x != 1.0 else {}
    mm, _ = licz3("s", UB, **POZ0); MNZ = {}
    R.append(dict(wariant=f"longi stale x{x}", rocznie=mm["rocznie_proc"], spadek=mm["spadek_z_otwartymi"], ocena=mm["ocena"], **{f"r{y}": mm[f"r{y}"] for y in LATA}))
print(pd.DataFrame(R).to_string(index=False), flush=True)
print("\n=== 3) ODPORNOSC ===")
R = [odp("PRODUKCJA", {})]
for sg, kto in KAND[1:5]:
    ON, OFF = SYGN[sg]; R.append(odp(f"{sg} | {kto}", dzial(ON, OFF, kto)))
R.append(odp("longi stale x1,25", {"DEV": np.full(n, 1.25), "SNP": np.full(n, 1.25)}))
print(pd.DataFrame(R).to_string(index=False))
print(f"czas {time.time()-T11:.0f}s")
