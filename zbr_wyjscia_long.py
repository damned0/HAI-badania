#!/usr/bin/env python3
"""ZBR — WYJSCIE Z LONGA DEV/SNP (2026-12-21, kierunek 4). Baza = PRODUKCJA od 21.12 (KRH + zalamanie indeksu, blokada duplikatu).
Dzis: DEV trzyma 48 h, SNP 24 h (+ do 24 h czekania na powrot do zera), bez celu i stopu.
Warianty (osobno dla DEV i SNP):
  czas trzymania: DEV 24/48/72/96 h, SNP 12/24/48 h
  cel (zamkniecie, gdy szczyt siegnie poziomu; liczony od nastepnej godziny po wypelnieniu):
     brak | c0 = cena z chwili wystawienia zlecenia | pol = polowa drogi limit -> c0 | +5% od limitu | +10% od limitu
  bessa altow (bramka shorta: indeks < sr 168 h i < sr 30 d i 30 d <= -10%): czas x2 albo x0,5.
Etap A: DEV (SNP jak produkcja); etap B: SNP (DEV jak produkcja); etap C: 3 najlepsze DEV x 3 najlepsze SNP (wg 2023-24);
odpornosc 100 losowan dla 4 najlepszych + produkcji."""
import os, time
src7 = open("zbr_short7.py").read()
exec(src7.split("\nWAR = {}")[0])
T10 = time.time()
DUP = True
SHR_PROD = U(NOWY0, zal_ind(10, "W1")); TX["NOWY"] = SHR_PROD

HZ = {"DEV": 48, "SNP": 24}; BX = {"DEV": 1.0, "SNP": 1.0}; TPS = {"DEV": None, "SNP": None}
GB1 = BRAMKI["obecna"]
def tp_wyj(sys_, c0, l1, f, ex, j):
    tp = TPS[sys_]
    if tp is None: return None
    lv = {"c0": c0, "pol": (c0 + l1) / 2, "p5": l1 * 1.05, "p10": l1 * 1.10}[tp]
    k = np.flatnonzero(h[f + 1:ex + 1, j] >= lv * 1.002)
    return (f + 1 + int(k[0]), lv) if len(k) else None

A_H1 = 'Hz = 48 if sys_ == "DEV" else 24'
B_H1 = 'Hz = int(HZ[sys_] * (BX[sys_] if GB1[f] else 1))'
A_H2 = "ex = min(f + 24, n - 1); ll"
B_H2 = 'ex = min(f + int(HZ["SNP"] * (BX["SNP"] if GB1[f] else 1)), n - 1); ll'
A_E = "ex = f + len(cc) - 1; wyj = cc[-1]"
B_E = A_E + "\n            _tp = tp_wyj(%s, c0, l1, f, ex, j)\n            if _tp: ex, wyj = _tp\n            if f2 > ex: f2 = -1"
s_l = open("zbr_calosc.py").read(); s_l = "def longi" + s_l.split("\ndef longi")[1].split("\n\nSIG_S")[0]
s_s = open("zbr_snp.py").read(); s_s = "def snp_wierny" + s_s.split("\ndef snp_wierny")[1].split('\npd.set_option("display.width", 260)')[0]
assert s_l.count(LINIA) == 1 and s_l.count(A_H1) == 1 and s_l.count(A_E) == 1
assert s_s.count(LINIA) == 1 and s_s.count(A_H2) == 1 and s_s.count(A_E) == 1
exec(s_l.replace(LINIA, NOWA).replace(A_H1, B_H1).replace(A_E, B_E % "sys_"))
exec(s_s.replace(LINIA, NOWA).replace(A_H2, B_H2).replace(A_E, B_E % '"SNP"'))
TRYB = "24H"
DEV0, SNP0 = TX["DEV"], TX["SNP"]
k0 = longi("DEV"); k1 = snp_wierny()
print(f"kontrola: DEV {len(k0)} vs {len(DEV0)} (sr {k0.r1.mean():.3f} vs {DEV0.r1.mean():.3f}), SNP {len(k1)} vs {len(SNP0)} (sr {k1.r1.mean():.3f} vs {SNP0.r1.mean():.3f})", flush=True)

GEN = {"DEV": {}, "SNP": {}}
for zr, Hs in (("DEV", (24, 48, 72, 96)), ("SNP", (12, 24, 48))):
    war = [(H_, tp, 1.0) for H_ in Hs for tp in (None, "c0", "pol", "p5", "p10")] + [(HZ[zr], None, 2.0), (HZ[zr], None, 0.5)]
    for H_, tp, bx in war:
        HZ[zr], TPS[zr], BX[zr] = H_, tp, bx
        nm = f"{zr} {H_}h cel {tp or 'brak'}" + (f" bessa x{bx}" if bx != 1.0 else "")
        GEN[zr][nm] = longi("DEV") if zr == "DEV" else snp_wierny()
    HZ[zr], TPS[zr], BX[zr] = (48 if zr == "DEV" else 24), None, 1.0
    print(f"  {zr}: {len(GEN[zr])} wariantow ({time.time()-T10:.0f}s)", flush=True)
PROD = {"DEV": "DEV 48h cel brak", "SNP": "SNP 24h cel brak"}

pd.set_option("display.width", 300); pd.set_option("display.max_columns", 40)
print("\n=== 1) TRANSAKCJE (noga 1 po kosztach, %) ===")
R = []
for zr in GEN:
    for nm, P in GEN[zr].items():
        r = P.r1.to_numpy(); rok = idx[P.f.to_numpy()].year; dl = (P.ex - P.f).to_numpy()
        R.append(dict(wariant=nm, tx=len(P), WR=round(100 * (r > 0).mean(), 1), sr=round(r.mean(), 3), mediana=round(np.median(r), 2),
                      najg=round(r.min(), 1), sr_h=round(dl.mean(), 1), **{f"sr{y}": round(r[rok == y].mean(), 2) for y in LATA}))
print(pd.DataFrame(R).to_string(index=False), flush=True)


def wiersz(nm, mm):
    return dict(wariant=nm, rocznie=mm["rocznie_proc"], spadek=mm["spadek_z_otwartymi"], ocena=mm["ocena"],
                **{f"r{y}": mm[f"r{y}"] for y in LATA}, ucz=round((mm["r2023"] + mm["r2024"]) / 2, 1), spr=round((mm["r2025"] + mm["r2026"]) / 2, 1))

def run(d_nm, s_nm, **kw):
    TX["DEV"], TX["SNP"] = GEN["DEV"][d_nm], GEN["SNP"][s_nm]
    return licz3(f"{d_nm} + {s_nm}", UB, **kw, **POZ0)[0]

KOMB = {}
for etap, zr in (("A", "DEV"), ("B", "SNP")):
    print(f"\n=== 2{etap}) CALY ZBR — zmiana tylko {zr} ===", flush=True)
    R = []
    for nm in GEN[zr]:
        d_nm, s_nm = (nm, PROD["SNP"]) if zr == "DEV" else (PROD["DEV"], nm)
        mm = run(d_nm, s_nm); R.append(wiersz(nm, mm)); KOMB[f"{d_nm} + {s_nm}"] = (d_nm, s_nm)
    D = pd.DataFrame(R).sort_values("ucz", ascending=False); print(D.to_string(index=False), flush=True)
    globals()[f"D_{zr}"] = D

print("\n=== 2C) POLACZENIA 3 x 3 najlepszych (wg 2023-24) ===", flush=True)
bd = list(D_DEV.wariant[:3]); bs = list(D_SNP.wariant[:3])
R = []
for d_nm in bd:
    for s_nm in bs:
        mm = run(d_nm, s_nm); w = f"{d_nm} + {s_nm}"; KOMB[w] = (d_nm, s_nm); R.append(wiersz(w, mm))
DC = pd.DataFrame(R).sort_values("ucz", ascending=False); print(DC.to_string(index=False), flush=True)

print("\n=== 3) ODPORNOSC ===")
P0 = f"{PROD['DEV']} + {PROD['SNP']}"
naj = [P0] + [x for x in DC.wariant if x != P0][:2] + [f"{x} + {PROD['SNP']}" for x in D_DEV.wariant[:2] if x != PROD["DEV"]][:1] \
      + [f"{PROD['DEV']} + {x}" for x in D_SNP.wariant[:2] if x != PROD["SNP"]][:1]
R = []
for w in dict.fromkeys(naj):
    d_nm, s_nm = KOMB[w]; TX["DEV"], TX["SNP"] = GEN["DEV"][d_nm], GEN["SNP"][s_nm]
    rng = np.random.default_rng(19); L = []
    for i in range(100):
        mk = {k_: rng.random(len(v_)) >= 0.30 for k_, v_ in TX.items()}
        mm, _ = licz3(w, UB, maska=mk, wycena=(i < 20), **POZ0); L.append(mm)
    L = pd.DataFrame(L)
    R.append(dict(wariant=w, los_p5=round(np.percentile(L.rocznie_proc, 5), 1), los_med=round(L.rocznie_proc.median(), 1),
                  spadek_med=round(L.spadek_z_otwartymi.iloc[:20].median(), 1), spadek_najg=round(L.spadek_z_otwartymi.iloc[:20].min(), 1),
                  **{f"med{y}": round(L[f"r{y}"].median(), 1) for y in LATA}))
    print(f"  {w} ({time.time()-T10:.0f}s)", flush=True)
print(pd.DataFrame(R).to_string(index=False))
print(f"\nczas calosci {time.time()-T10:.0f}s")
