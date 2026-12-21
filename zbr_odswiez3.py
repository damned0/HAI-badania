#!/usr/bin/env python3
"""ZBR — ODSWIEZANIE: KONTROLA STAWKI (2026-12-21). STALY z ta sama wieksza stawka (czy zysk daje odswiezanie, czy sama stawka?) +
odpornosc wariantow o malym spadku. Na bazie zbr_odswiez2. W zbr_odswiez limit schodzacy za cena dawal
~4,5x mniej wypelnien, ale +16% zamiast +4,3% na transakcje — pieniadze lezaly. Tu: te same warianty ze stawka noga x2/x3/x4,
pulap koszyka BEZ zmian (25% salda) albo x1,5. Odpornosc dla najlepszych."""
import os, time
src = open("zbr_rotacja.py").read()
exec(src.split('\nje = kol.index("ETHUSDT")')[0])
s_o = open("zbr_odswiez.py").read()
exec('TRYB_L = "STALY"' + s_o.split('\nTRYB_L = "STALY"')[1].split("\nTX0 = ")[0])
_e = _d
for a_, b_ in ZM_: _e = _e.replace(a_, b_)
_e = _e.replace("max(nx, 1.0)", "PUL").replace('max(p["nx"], 1.0)', "PUL")
exec("def portfel3" + _e); PUL = 1.0
T12 = time.time()
GL = {}
for TRYB_L in ("STALY", "W_DOL", "DOL_3P"):
    GL[TRYB_L] = {"DEV": longi("DEV"), "SNP": snp_wierny()}
pd.set_option("display.width", 300); pd.set_option("display.max_columns", 40)
def wiersz(nm, mm):
    return dict(wariant=nm, rocznie=mm["rocznie_proc"], spadek=mm["spadek_z_otwartymi"], ocena=mm["ocena"],
                **{f"r{y}": mm[f"r{y}"] for y in LATA}, ucz=round((mm["r2023"] + mm["r2024"]) / 2, 1), spr=round((mm["r2025"] + mm["r2026"]) / 2, 1))
R = []; KON = {}
for tr, G in GL.items():
    TX["DEV"], TX["SNP"] = G["DEV"], G["SNP"]
    for x in (1.0, 2.0, 3.0, 4.0):
        for pul in ((1.0,) if x == 1.0 else (1.0, 1.5)):
            MNZ = {"DEV": np.full(n, x), "SNP": np.full(n, x)}; PUL = pul
            w = f"{tr} stawka x{x} pulap x{pul}"; KON[w] = (tr, x, pul)
            mm, _ = licz3(w, UB, **POZ0); R.append(wiersz(w, mm))
MNZ = {}; PUL = 1.0
D = pd.DataFrame(R).sort_values("ucz", ascending=False); print(D.to_string(index=False), flush=True)
print("\n=== ODPORNOSC ===")
naj = [f"{t} stawka x{x} pulap x{p}" for t, x, p in (("STALY",1.0,1.0),("STALY",2.0,1.0),("STALY",3.0,1.0),("STALY",3.0,1.5),("W_DOL",3.0,1.0),("W_DOL",3.0,1.5),("DOL_3P",2.0,1.0),("DOL_3P",2.0,1.5),("DOL_3P",3.0,1.5))]
R = []
for w in naj:
    tr, x, pul = KON[w]; TX["DEV"], TX["SNP"] = GL[tr]["DEV"], GL[tr]["SNP"]
    MNZ = {"DEV": np.full(n, x), "SNP": np.full(n, x)}; PUL = pul
    rng = np.random.default_rng(19); L = []
    for i in range(100):
        mk = {k_: rng.random(len(v_)) >= 0.30 for k_, v_ in TX.items()}
        mm, _ = licz3(w, UB, maska=mk, wycena=(i < 20), **POZ0); L.append(mm)
    L = pd.DataFrame(L)
    R.append(dict(wariant=w, los_p5=round(np.percentile(L.rocznie_proc, 5), 1), los_med=round(L.rocznie_proc.median(), 1),
                  spadek_med=round(L.spadek_z_otwartymi.iloc[:20].median(), 1), spadek_najg=round(L.spadek_z_otwartymi.iloc[:20].min(), 1),
                  **{f"med{y}": round(L[f"r{y}"].median(), 1) for y in LATA}))
MNZ = {}; PUL = 1.0
print(pd.DataFrame(R).to_string(index=False)); print(f"czas {time.time()-T12:.0f}s")
