#!/usr/bin/env python3
"""ZBR — DLUZSZE TRZYMANIE DEV, DOGRYWKA (2026-12-21). W zbr_wyjscia_long: cele obcinaja zysk (wszystkie gorsze), a dluzszy zegar DEV
lepszy (96 h lepszy w obu polowach, 48 h x2 w bessie altow lepsze w obu polowach). Tu: DEV zegar 48..144 h x mnoznik w bessie
(1 / 1,5 / 2 / 3), SNP bez zmian; odpornosc wszystkich; kontrola: mnoznik w LOSOWYCH tygodniach o tym samym udziale czasu co bessa."""
import os, time
src = open("zbr_wyjscia_long.py").read()
exec(src.split('\nGEN = {"DEV": {}, "SNP": {}}')[0])
T13 = time.time()
print(f"bessa altow (bramka shorta) wlaczona {100*GB1[start:].mean():.0f}% czasu", flush=True)
pd.set_option("display.width", 300); pd.set_option("display.max_columns", 40)
def wiersz(nm, mm):
    return dict(wariant=nm, rocznie=mm["rocznie_proc"], spadek=mm["spadek_z_otwartymi"], ocena=mm["ocena"],
                **{f"r{y}": mm[f"r{y}"] for y in LATA}, ucz=round((mm["r2023"] + mm["r2024"]) / 2, 1), spr=round((mm["r2025"] + mm["r2026"]) / 2, 1))
def odp(w):
    rng = np.random.default_rng(19); L = []
    for i in range(100):
        mk = {k_: rng.random(len(v_)) >= 0.30 for k_, v_ in TX.items()}
        mm, _ = licz3(w, UB, maska=mk, wycena=(i < 20), **POZ0); L.append(mm)
    L = pd.DataFrame(L)
    return dict(los_p5=round(np.percentile(L.rocznie_proc, 5), 1), los_med=round(L.rocznie_proc.median(), 1),
                spadek_med=round(L.spadek_z_otwartymi.iloc[:20].median(), 1), spadek_najg=round(L.spadek_z_otwartymi.iloc[:20].min(), 1),
                **{f"med{y}": round(L[f"r{y}"].median(), 1) for y in LATA})
TX["SNP"] = SNP0; R = []; G = {}
for H_ in (48, 60, 72, 84, 96, 120, 144):
    for bx in (1.0, 1.5, 2.0, 3.0):
        if H_ * bx > 300: continue
        HZ["DEV"], BX["DEV"] = H_, bx; P = longi("DEV"); TX["DEV"] = P; G[(H_, bx)] = P
        nm = f"DEV {H_}h, w bessie x{bx}"; mm, _ = licz3(nm, UB, **POZ0)
        r = P.r1.to_numpy(); R.append(dict(wiersz(nm, mm), tx=len(P), sr_tx=round(r.mean(), 2), WR=round(100 * (r > 0).mean(), 1), **odp(nm)))
    print(f"  {H_} h ({time.time()-T13:.0f}s)", flush=True)
HZ["DEV"], BX["DEV"] = 48, 1.0; TX["DEV"] = DEV0
print(pd.DataFrame(R).to_string(index=False), flush=True)

print("\n=== KONTROLA: dluzszy zegar w LOSOWYCH tygodniach (ten sam udzial czasu co bessa, 20 losowan) ===")
GB_ORYG = GB1.copy(); R = []
def tasuj(M, rng):
    B = 168; nb = (n + B - 1) // B; p = rng.permutation(nb)
    return np.concatenate([M[k * B:(k + 1) * B] for k in p])[:n]
for H_, bx in ((48, 2.0), (48, 3.0), (72, 1.5), (72, 2.0)):
    GB1 = GB_ORYG; HZ["DEV"], BX["DEV"] = H_, bx; TX["DEV"] = longi("DEV"); m0, _ = licz3("s", UB, wycena=False, **POZ0)
    rng = np.random.default_rng(5); L = []
    for i in range(20):
        GB1 = tasuj(GB_ORYG, rng); TX["DEV"] = longi("DEV"); L.append(licz3("k", UB, wycena=False, **POZ0)[0])
    L = pd.DataFrame(L)
    R.append(dict(wariant=f"DEV {H_}h, x{bx}", bessa_rocznie=m0["rocznie_proc"], los_med=round(L.rocznie_proc.median(), 1),
                  los_p95=round(np.percentile(L.rocznie_proc, 95), 1), ile_losowych_lepszych=int((L.rocznie_proc >= m0["rocznie_proc"]).sum())))
    print(f"  {H_}h x{bx} ({time.time()-T13:.0f}s)", flush=True)
GB1 = GB_ORYG; HZ["DEV"], BX["DEV"] = 48, 1.0; TX["DEV"] = DEV0
print(pd.DataFrame(R).to_string(index=False)); print(f"czas {time.time()-T13:.0f}s")
