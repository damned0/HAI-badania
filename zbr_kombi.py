#!/usr/bin/env python3
"""ZBR — POLACZENIE (2026-12-21): odswiezanie zlecen w dol od 3% + stawka x2 (kierunek 1) x zegar DEV 48/60/72/96 h (kierunek 4)
x rotacja obrotu (kierunek 2: longi x1,5 gdy OBR>=1,1, x0,5 gdy <=0,9). Wszystko z odpornoscia."""
import os, time
src = open("zbr_rotacja.py").read()
exec(src.split('\nPRZ = np.nan_to_num(')[0])
PRZ = np.nan_to_num(PRZ, nan=0.5); OBR = np.nan_to_num(OBR, nan=1.0)
s_o = open("zbr_odswiez.py").read()
exec('TRYB_L = "STALY"' + s_o.split('\nTRYB_L = "STALY"')[1].split("\nA1 = ")[0])
A1 = "traf = l[t + 1:t + 25, j] <= l1 * (1 - PENL / 100)"
B1 = "L1_, L2_ = sciezka(%s, t, j, l1, l2); traf = l[t + 1:t + 25, j] <= L1_ * (1 - PENL / 100)"
A2 = "f = t + 1 + int(np.argmax(traf))"
B2 = "f = t + 1 + int(np.argmax(traf)); l1, l2 = float(L1_[f - t - 1]), float(L2_[f - t - 1])"
A_H1 = 'Hz = 48 if sys_ == "DEV" else 24'; B_H1 = 'Hz = HZD if sys_ == "DEV" else 24'
s_l = open("zbr_calosc.py").read(); s_l = "def longi" + s_l.split("\ndef longi")[1].split("\n\nSIG_S")[0]
s_s = open("zbr_snp.py").read(); s_s = "def snp_wierny" + s_s.split("\ndef snp_wierny")[1].split('\npd.set_option("display.width", 260)')[0]
assert all(s_l.count(x) == 1 for x in (LINIA, A1, A2, A_H1)) and all(s_s.count(x) == 1 for x in (LINIA, A1, A2))
exec(s_l.replace(LINIA, NOWA).replace(A1, B1 % "sys_").replace(A2, B2).replace(A_H1, B_H1))
exec(s_s.replace(LINIA, NOWA).replace(A1, B1 % '"SNP"').replace(A2, B2))
TRYB = "24H"; HZD = 48
_e = _d.replace("max(nx, 1.0)", "PUL").replace('max(p["nx"], 1.0)', "PUL"); exec("def portfel3" + _e); PUL = 1.0
T14 = time.time()
SNPG = {}
for TRYB_L in ("STALY", "DOL_3P"): SNPG[TRYB_L] = snp_wierny()
DEVG = {}
for TRYB_L in ("STALY", "DOL_3P"):
    for HZD in (48, 60, 72, 96): DEVG[(TRYB_L, HZD)] = longi("DEV")
HZD = 48; TRYB_L = "STALY"
print(f"generatory gotowe ({time.time()-T14:.0f}s); kontrola DEV STALY 48h {len(DEVG[('STALY',48)])} tx", flush=True)
ROT = np.where(OBR >= 1.1, 1.5, np.where(OBR <= 0.9, 0.5, 1.0))
pd.set_option("display.width", 300); pd.set_option("display.max_columns", 40)
R = []
for tr in ("STALY", "DOL_3P"):
    for x in ((1.0, 2.0) if tr == "STALY" else (2.0, 3.0)):
        for H_ in (48, 60, 72, 96):
            for rot in (False, True):
                TX["DEV"], TX["SNP"] = DEVG[(tr, H_)], SNPG[tr]
                mn = (ROT if rot else np.ones(n)) * x; MNZ = {"DEV": mn, "SNP": mn}; PUL = 1.0
                w = f"{tr} x{x} | DEV {H_}h | rotacja {'tak' if rot else 'nie'}"
                mm, _ = licz3(w, UB, **POZ0)
                rng = np.random.default_rng(19); L = []
                for i in range(100):
                    mk = {k_: rng.random(len(v_)) >= 0.30 for k_, v_ in TX.items()}
                    L.append(licz3(w, UB, maska=mk, wycena=(i < 20), **POZ0)[0])
                L = pd.DataFrame(L)
                R.append(dict(wariant=w, rocznie=mm["rocznie_proc"], spadek=mm["spadek_z_otwartymi"], ocena=mm["ocena"],
                              **{f"r{y}": mm[f"r{y}"] for y in LATA}, ucz=round((mm["r2023"] + mm["r2024"]) / 2, 1), spr=round((mm["r2025"] + mm["r2026"]) / 2, 1),
                              los_p5=round(np.percentile(L.rocznie_proc, 5), 1), los_med=round(L.rocznie_proc.median(), 1),
                              spadek_med=round(L.spadek_z_otwartymi.iloc[:20].median(), 1), spadek_najg=round(L.spadek_z_otwartymi.iloc[:20].min(), 1)))
        print(f"  {tr} x{x} ({time.time()-T14:.0f}s)", flush=True)
MNZ = {}
print(pd.DataFrame(R).to_string(index=False)); print(f"czas {time.time()-T14:.0f}s")
