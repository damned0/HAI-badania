#!/usr/bin/env python3
"""ZBR — ROTACJA KAPITALU BTC -> ALTY JAKO PRZELACZNIK (2026-12-21, kierunek 2). Baza = PRODUKCJA od 21.12 (25/25/30/20 + KRH 20%,
DEV pozycza wolne SNP+SHR, short = obecny + zalamanie indeksu top10, blokada duplikatu).
Sygnaly (stan z zamknietej godziny przed wejsciem, jak kafelek rotacji w panelu):
  PRZ = udzial altow (uniwersum 200, bez BTC) z lepsza zmiana 7 dni niz BTC. WLACZ >= a, WYLACZ <= b.
  OBR = udzial obrotu altow (bez BTC i ETH) w obrocie z 7 dni / ten sam udzial z poprzednich 30 dni (7..37 d). WLACZ >= a, WYLACZ <= b.
  OBA = oba naraz.
Dzialania na nowych wejsciach DEV i SNP (stawka i pulap koszyka razem; nadal suma <= saldo, x1):
  x1,5 gdy WLACZ | x0,5 gdy WYLACZ | x1,5/x0,5 | pauza gdy WYLACZ | short x1,5 gdy WYLACZ | long x0,5 + short x1,5 gdy WYLACZ.
Wybor na 2023-24, sprawdzenie 2025-26, odpornosc 100 losowan dla 4 najlepszych + produkcji."""
import os, time
src7 = open("zbr_short7.py").read()
exec(src7.split("\nWAR = {}")[0])
T10 = time.time()
DUP = True
SHR_PROD = U(NOWY0, zal_ind(10, "W1")); TX["NOWY"] = SHR_PROD
print(f"short produkcji: {len(SHR_PROD)} tx", flush=True)

_d = _c.replace(STARY, 'if zr == "SHR":\n            if DUP and any(q["zr"] == "SHR" and q["j"] == rw.j for q in otw.values()): continue\n            if sum(', 1)
ZM_ = [("        nx = 1.0\n", "        nx = float(MNZ[zr][g - 1]) if zr in MNZ else 1.0\n"),
       ("lim = udz[zr] * saldo * (1 - REZ)", "lim = udz[zr] * max(nx, 1.0) * saldo * (1 - REZ)"),
       ('u1 = udz["SHR"] * baza / MAKS_S * hm; lim = udz["SHR"] * saldo', 'u1 = udz["SHR"] * baza / MAKS_S * hm * nx; lim = udz["SHR"] * max(nx, 1.0) * saldo'),
       ("ekspo[zr] + u2 <= udz[zr] * saldo + b * wolne_inne", 'ekspo[zr] + u2 <= udz[zr] * max(p["nx"], 1.0) * saldo + b * wolne_inne')]
for a_, b_ in ZM_:
    assert _d.count(a_) == 1, a_
    _d = _d.replace(a_, b_)
exec("def portfel3" + _d)
MNZ = {}
mm0, _ = licz3("kontrola", UB, **POZ0); print(f"produkcja: {mm0['rocznie_proc']}% / {mm0['spadek_z_otwartymi']}% (oczekiwane ~85,4% / -17,1%)", flush=True)

je = kol.index("ETHUSDT")
with np.errstate(invalid="ignore", divide="ignore"):
    r168 = np.vstack([np.full((168, m), np.nan), c[168:] / c[:-168] - 1])
    lep = np.where(U2 & np.isfinite(r168), (r168 > r168[:, [jb]]).astype(float), np.nan)
    PRZ = np.nanmean(lep, axis=1)
    UA = U2.copy(); UA[:, je] = False
    va = np.nansum(np.where(UA, v, 0), axis=1); vb = np.nan_to_num(v[:, jb]) + np.nan_to_num(v[:, je])
    VA, VB = pd.Series(va), pd.Series(vb)
    s7 = VA.rolling(168).sum() / (VA.rolling(168).sum() + VB.rolling(168).sum())
    s30 = VA.shift(168).rolling(720).sum() / (VA.shift(168).rolling(720).sum() + VB.shift(168).rolling(720).sum())
    OBR = (s7 / s30).to_numpy()
PRZ = np.nan_to_num(PRZ, nan=0.5); OBR = np.nan_to_num(OBR, nan=1.0)
print("PRZ (udzial altow lepszych od BTC, 7 d) percentyle 10/50/90:", np.round(np.percentile(PRZ[start:], [10, 50, 90]), 2),
      "| OBR percentyle:", np.round(np.percentile(OBR[start:], [10, 50, 90]), 2), flush=True)

SYGN = {}
for a, b in ((0.55, 0.45), (0.60, 0.40), (0.65, 0.35)):
    SYGN[f"PRZ {a}/{b}"] = (PRZ >= a, PRZ <= b)
for a, b in ((1.10, 0.90), (1.20, 0.83)):
    SYGN[f"OBR {a}/{b}"] = (OBR >= a, OBR <= b)
SYGN["OBA 0.60/0.40 + 1.10/0.90"] = ((PRZ >= 0.6) & (OBR >= 1.1), (PRZ <= 0.4) & (OBR <= 0.9))
SYGN["OBA 0.55/0.45 + 1.10/0.90"] = ((PRZ >= 0.55) & (OBR >= 1.1), (PRZ <= 0.45) & (OBR <= 0.9))

pd.set_option("display.width", 300); pd.set_option("display.max_columns", 40)
print("\n=== 1) CZY TRANSAKCJE LONG SA LEPSZE W ROTACJI DO ALTOW? (sredni wynik nogi 1, %, wg stanu godzine przed wypelnieniem) ===")
R = []
for nm, (ON, OFF) in SYGN.items():
    for zr in ("DEV", "SNP", "NOWY"):
        P = TX[zr]; g = P.f.to_numpy() - 1; r = P.r1.to_numpy(); yy = idx[P.f.to_numpy()].year
        d = dict(sygnal=nm, zr=("SHR" if zr == "NOWY" else zr), czas_wlacz=round(100 * ON[start:].mean()), czas_wylacz=round(100 * OFF[start:].mean()))
        for st, M in (("wlacz", ON[g]), ("neutr", ~ON[g] & ~OFF[g]), ("wylacz", OFF[g])):
            d[f"tx_{st}"] = int(M.sum()); d[f"sr_{st}"] = round(r[M].mean(), 2) if M.any() else np.nan
            d[f"sr_{st}_23-24"] = round(r[M & (yy <= 2024)].mean(), 2) if (M & (yy <= 2024)).any() else np.nan
            d[f"sr_{st}_25-26"] = round(r[M & (yy >= 2025)].mean(), 2) if (M & (yy >= 2025)).any() else np.nan
        R.append(d)
print(pd.DataFrame(R).to_string(index=False), flush=True)

ONE = np.ones(n)
def dzial(ON, OFF, kto):
    lg = ONE.copy(); sh = ONE.copy()
    if kto == "long x1,5 WLACZ": lg[ON] = 1.5
    elif kto == "long x0,5 WYLACZ": lg[OFF] = 0.5
    elif kto == "long x1,5/x0,5": lg[ON] = 1.5; lg[OFF] = 0.5
    elif kto == "long pauza WYLACZ": lg[OFF] = 0.0
    elif kto == "short x1,5 WYLACZ": sh[OFF] = 1.5
    elif kto == "long x0,5 + short x1,5 WYLACZ": lg[OFF] = 0.5; sh[OFF] = 1.5
    return {"DEV": lg, "SNP": lg, "SHR": sh}

DZ = ("long x1,5 WLACZ", "long x0,5 WYLACZ", "long x1,5/x0,5", "long pauza WYLACZ", "short x1,5 WYLACZ", "long x0,5 + short x1,5 WYLACZ")
def wiersz(nm, mm):
    return dict(wariant=nm, rocznie=mm["rocznie_proc"], spadek=mm["spadek_z_otwartymi"], ocena=mm["ocena"],
                **{f"r{y}": mm[f"r{y}"] for y in LATA}, ucz=round((mm["r2023"] + mm["r2024"]) / 2, 1), spr=round((mm["r2025"] + mm["r2026"]) / 2, 1))

print("\n=== 2) CALY ZBR ===", flush=True)
MNZ = {}; R = [wiersz("PRODUKCJA", mm0)]; KON = {"PRODUKCJA": {}}
for nm, (ON, OFF) in SYGN.items():
    for kto in DZ:
        MNZ = dzial(ON, OFF, kto); w = f"{nm} | {kto}"; KON[w] = MNZ
        mm, _ = licz3(w, UB, **POZ0); R.append(wiersz(w, mm))
    print(f"  {nm} ({time.time()-T10:.0f}s)", flush=True)
MNZ = {}
D2 = pd.DataFrame(R).sort_values("ucz", ascending=False); print(D2.to_string(index=False), flush=True)

print("\n=== 3) ODPORNOSC: 4 najlepsze wg 2023-24 + produkcja ===")
naj = ["PRODUKCJA"] + [x for x in D2.wariant if x != "PRODUKCJA"][:4]
R = []
for w in naj:
    MNZ = KON[w]; rng = np.random.default_rng(19); L = []
    for i in range(100):
        mk = {k_: rng.random(len(v_)) >= 0.30 for k_, v_ in TX.items()}
        mm, _ = licz3(w, UB, maska=mk, wycena=(i < 20), **POZ0); L.append(mm)
    L = pd.DataFrame(L)
    R.append(dict(wariant=w, los_p5=round(np.percentile(L.rocznie_proc, 5), 1), los_med=round(L.rocznie_proc.median(), 1),
                  spadek_med=round(L.spadek_z_otwartymi.iloc[:20].median(), 1), spadek_najg=round(L.spadek_z_otwartymi.iloc[:20].min(), 1),
                  **{f"med{y}": round(L[f"r{y}"].median(), 1) for y in LATA}))
    print(f"  {w} ({time.time()-T10:.0f}s)", flush=True)
MNZ = {}
print(pd.DataFrame(R).to_string(index=False))
print(f"\nczas calosci {time.time()-T10:.0f}s")
