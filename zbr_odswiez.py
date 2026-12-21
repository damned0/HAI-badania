#!/usr/bin/env python3
"""ZBR — ODSWIEZANIE WISZACYCH ZLECEN DEV/SNP (2026-12-21, "Wrocmy do innowacji", kierunek 1). Baza = PRODUKCJA od 21.12:
25/25/30/20 + KRH 20%, DEV pozycza wolne SNP+SHR, noga 2 wazna 24 h, short = obecny + zalamanie indeksu top10 (blokada duplikatu).
Dzis zlecenie stoi 24 h na limicie policzonym od ceny z chwili wystawienia (np. ZRO 21.12: wystawione przy 0,662 -> 0,602,
a od biezacej ceny 0,648 wypadloby 0,562). Warianty (co godzine k=1..23 nowy limit z zamkniecia poprzedniej godziny, ta sama
glebokosc co przy wystawieniu: DEV max(14%, 1,5 x rozstep), SNP 2 rozstepy; dokladka odpowiednio):
  STALY   = produkcja (limit sie nie rusza)
  W_DOL   = limit tylko w dol (min dotychczasowego i nowego) — cena spadla, zlecenie schodzi za nia
  OBIE    = limit zawsze od biezacej ceny (w gore i w dol)
  W_GORE  = limit tylko w gore (goni rosnaca cene)
  DOL_12  = jedno odswiezenie w dol po 12 h
  DOL_3P  = w dol, ale tylko gdy nowy limit nizszy o >= 3% (mniej przestawien)
Waznosc zlecenia bez zmian (24 h od wystawienia). Dokladka (noga 2) liczona od limitu z godziny wypelnienia.
Wybor na 2023-24, sprawdzenie 2025-26, odpornosc 100 losowan bez 30% sygnalow."""
import os, time
src7 = open("zbr_short7.py").read()
exec(src7.split("\nWAR = {}")[0])
T10 = time.time()
DUP = True
SHR_PROD = U(NOWY0, zal_ind(10, "W1"))
print(f"short produkcji (obecny + zalamanie top10): {len(SHR_PROD)} tx", flush=True)

TRYB_L = "STALY"
def sciezka(sys_, t, j, l1, l2):
    b = np.arange(t, t + 24)
    cb = c[b, j]
    if sys_ == "DEV":
        D = np.clip(np.maximum(0.14, 1.5 * rp[b, j]), 0, 0.9); c1, c2 = cb * (1 - D), cb * (1 - 1.5 * D)
    else:
        c1, c2 = cb - 2 * roz[b, j], cb - 3 * roz[b, j]
    c1 = np.array(pd.Series(c1).ffill().fillna(l1), float); c2 = np.array(pd.Series(c2).ffill().fillna(l2), float)
    c1[0], c2[0] = l1, l2
    if TRYB_L == "STALY":
        return np.full(24, l1), np.full(24, l2)
    if TRYB_L == "W_DOL":
        return np.minimum.accumulate(c1), np.minimum.accumulate(c2)
    if TRYB_L == "OBIE":
        return np.where(c1 > 0, c1, l1), np.where(c2 > 0, c2, l2)
    if TRYB_L == "W_GORE":
        return np.maximum.accumulate(c1), np.maximum.accumulate(c2)
    if TRYB_L == "DOL_12":
        L1, L2 = np.full(24, l1), np.full(24, l2)
        L1[12:] = min(l1, c1[12]); L2[12:] = min(l2, c2[12]); return L1, L2
    if TRYB_L == "DOL_3P":
        L1, L2 = np.full(24, l1), np.full(24, l2); a1, a2 = l1, l2
        for k in range(1, 24):
            if c1[k] <= a1 * 0.97: a1, a2 = c1[k], c2[k]
            L1[k], L2[k] = a1, a2
        return L1, L2
    raise ValueError(TRYB_L)

A1 = "traf = l[t + 1:t + 25, j] <= l1 * (1 - PENL / 100)"
B1 = "L1_, L2_ = sciezka(%s, t, j, l1, l2); traf = l[t + 1:t + 25, j] <= L1_ * (1 - PENL / 100)"
A2 = "f = t + 1 + int(np.argmax(traf))"
B2 = "f = t + 1 + int(np.argmax(traf)); l1, l2 = float(L1_[f - t - 1]), float(L2_[f - t - 1])"
s_l = open("zbr_calosc.py").read(); s_l = "def longi" + s_l.split("\ndef longi")[1].split("\n\nSIG_S")[0]
s_s = open("zbr_snp.py").read(); s_s = "def snp_wierny" + s_s.split("\ndef snp_wierny")[1].split('\npd.set_option("display.width", 260)')[0]
for s_ in (s_l, s_s):
    assert s_.count(LINIA) == 1 and s_.count(A1) == 1 and s_.count(A2) == 1
exec(s_l.replace(LINIA, NOWA).replace(A1, B1 % "sys_").replace(A2, B2))
exec(s_s.replace(LINIA, NOWA).replace(A1, B1 % '"SNP"').replace(A2, B2))
TRYB = "24H"

TX0 = {k: v for k, v in TX.items()}
GL = {}
for TRYB_L in ("STALY", "W_DOL", "OBIE", "W_GORE", "DOL_12", "DOL_3P"):
    GL[TRYB_L] = {"DEV": longi("DEV"), "SNP": snp_wierny()}
    print(f"  {TRYB_L}: DEV {len(GL[TRYB_L]['DEV'])}, SNP {len(GL[TRYB_L]['SNP'])} ({time.time()-T10:.0f}s)", flush=True)
print(f"kontrola STALY = dotychczasowe: DEV {len(GL['STALY']['DEV'])} vs {len(TX0['DEV'])}, SNP {len(GL['STALY']['SNP'])} vs {len(TX0['SNP'])}", flush=True)

pd.set_option("display.width", 300); pd.set_option("display.max_columns", 40)
print("\n=== 1) TRANSAKCJE (noga 1 po kosztach, %) ===")
R = []
for tr, G in GL.items():
    for zr in ("DEV", "SNP"):
        P = G[zr]; r = P.r1.to_numpy(); rok = idx[P.f.to_numpy()].year
        R.append(dict(wariant=tr, zr=zr, tx=len(P), WR=round(100 * (r > 0).mean(), 1), sr=round(r.mean(), 3), mediana=round(np.median(r), 2),
                      najg=round(r.min(), 1), dokladek=round(100 * (P.f2 >= 0).mean(), 1),
                      **{f"sr{y}": round(r[rok == y].mean(), 2) for y in LATA}, suma=round(r.sum())))
print(pd.DataFrame(R).to_string(index=False), flush=True)


def ust(G):
    TX["DEV"], TX["SNP"], TX["NOWY"] = G["DEV"], G["SNP"], SHR_PROD

print("\n=== 2) CALY ZBR (produkcja z KRH i zalamaniem indeksu) ===")
R = []
for tr, G in GL.items():
    ust(G); mm, W = licz3(tr, UB, **POZ0)
    R.append(dict(wariant=tr, rocznie=mm["rocznie_proc"], spadek=mm["spadek_z_otwartymi"], ocena=mm["ocena"],
                  **{f"r{y}": mm[f"r{y}"] for y in LATA}, ucz=round((mm["r2023"] + mm["r2024"]) / 2, 1),
                  spr=round((mm["r2025"] + mm["r2026"]) / 2, 1),
                  DEV_usd=round(W[W.zr == "DEV"].usd.sum()), SNP_usd=round(W[W.zr == "SNP"].usd.sum())))
print(pd.DataFrame(R).to_string(index=False), flush=True)

print("\n=== 3) ODPORNOSC (100 losowan bez 30% sygnalow kazdego zrodla) ===")
R = []
for tr, G in GL.items():
    ust(G); rng = np.random.default_rng(19); L = []
    for i in range(100):
        mk = {k_: rng.random(len(v_)) >= 0.30 for k_, v_ in TX.items()}
        mm, _ = licz3(tr, UB, maska=mk, wycena=(i < 20), **POZ0); L.append(mm)
    L = pd.DataFrame(L)
    R.append(dict(wariant=tr, los_p5=round(np.percentile(L.rocznie_proc, 5), 1), los_med=round(L.rocznie_proc.median(), 1),
                  spadek_med=round(L.spadek_z_otwartymi.iloc[:20].median(), 1), spadek_najg=round(L.spadek_z_otwartymi.iloc[:20].min(), 1),
                  **{f"med{y}": round(L[f"r{y}"].median(), 1) for y in LATA}))
    print(f"  {tr} ({time.time()-T10:.0f}s)", flush=True)
print(pd.DataFrame(R).to_string(index=False))
print(f"\nczas calosci {time.time()-T10:.0f}s")
