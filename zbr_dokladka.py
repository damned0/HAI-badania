#!/usr/bin/env python3
"""ZBR — WAZNOSC DOKLADKI + KRACH (2026-12-20, "Policz wszystko"). Baza: zbr_osobne.py (pozyczanie jak produkcja, koszyk NOW).
Rozjazd znaleziony na BTW 19/20.12: w produkcji noga 2 (dokladka x2) DEV i SNP jest wazna tylko do konca waznosci ZLECENIA
(24 h od wystawienia; doktryna_atr._sprzataj, ZBR noga2.wazne_do = wazne_do kopii). Zlecenie wypelnione w 23. godzinie ma na
dokladke 1 h. Dotychczasowe testy (longi / snp_wierny) liczyly noge 2 przez CALE trzymanie pozycji.
Warianty nogi 2: CALE = jak dotad w tescie; 24H = jak produkcja (tylko swiece t+1..t+24 od wystawienia); BRAK = bez dokladki.
Dla kazdego: sam DEV i SNP (transakcje), caly ZBR z pozyczaniem, ZBR + koszyk krachu (4 najlepsze warianty z zbr_osobne,
+20%/+30%), odpornosc."""
import os, time
src_o = open("zbr_osobne.py").read()
exec(src_o.split("\nV = {}")[0])
T6 = time.time()
LINIA = "d2 = np.flatnonzero(ll <= l2 * (1 - PENL / 100)) if l2 > 0 else []"
NOWA = "d2 = np.flatnonzero(ll[:okno2(t, f)] <= l2 * (1 - PENL / 100)) if l2 > 0 else []"
TRYB = "CALE"
def okno2(t, f):
    return None if TRYB == "CALE" else (max(0, t + 25 - f) if TRYB == "24H" else 0)
s_l = open("zbr_calosc.py").read(); s_l = "def longi" + s_l.split("\ndef longi")[1].split("\n\nSIG_S")[0]
s_s = open("zbr_snp.py").read(); s_s = "def snp_wierny" + s_s.split("\ndef snp_wierny")[1].split('\npd.set_option("display.width", 260)')[0]
assert s_l.count(LINIA) == 1 and s_s.count(LINIA) == 1
exec(s_l.replace(LINIA, NOWA)); exec(s_s.replace(LINIA, NOWA))

GEN = {}
for TRYB in ("CALE", "24H", "BRAK"):
    GEN[TRYB] = {"DEV": longi("DEV"), "SNP": snp_wierny()}
    print(f"  noga 2 {TRYB}: DEV {len(GEN[TRYB]['DEV'])}, SNP {len(GEN[TRYB]['SNP'])} ({time.time()-T6:.0f}s)", flush=True)

print("\n=== 1) SAM DEV / SNP — transakcje (wynik na transakcje = noga 1 + noga 2 wazone stawka, %) ===")
R = []
for tr, G in GEN.items():
    for zr, P in G.items():
        n2 = P.f2 >= 0
        usd = P.r1 + np.where(n2, P.w2 * P.r2.fillna(0), 0)          # na 1 $ nogi 1
        wk = 1 + np.where(n2, P.w2, 0)
        rok = idx[P.f.to_numpy()].year
        R.append(dict(noga2=tr, zrodlo=zr, tx=len(P), z_dokladka=f"{100 * n2.mean():.0f}%", WR=round(100 * (usd > 0).mean(), 1),
                      sr_na_tx_proc_nogi1=round(usd.mean(), 2), sr_na_wklad=round((usd / wk).mean(), 2),
                      sr_noga2=round(P.r2[n2].mean(), 2) if n2.any() else np.nan, najg=round((usd / wk).min(), 1),
                      **{f"r{y}": round(usd[rok == y].mean(), 2) for y in LATA}))
print(pd.DataFrame(R).to_string(index=False))

kr = ["krach 12h -12% 50%monet spadle K5 72h cel0", "krach 24h -12% 50%monet spadle K5 72h cel0",
      "krach 12h -12% 50%monet spadle K10 72h cel0", "krach 24h -12% 50%monet spadle K10 72h cel0"]
V = {}
for nm in kr:
    p_ = nm.split(); X = int(p_[1][:-1]); K = int(p_[5][1:])
    V[nm] = (krach(X, 0.12, 0.5, K, 72, None, "spadle")[0], K)

print("\n=== 2) CALY ZBR (pozyczanie jak produkcja, z wycena otwartych) ===", flush=True)
PUSTE = TX["TRD"].iloc[:0].assign(zr="NOW")
R = []; WYN = {}
for tr in ("CALE", "24H", "BRAK"):
    TX["DEV"], TX["SNP"] = GEN[tr]["DEV"], GEN[tr]["SNP"]
    PL = [(f"[{tr}] ZBR obecny", None, U0, POZ0)]
    if tr != "BRAK":
        for nm in kr:
            for ud in (0.2, 0.3):
                PL.append((f"[{tr}] +{ud:.0%} {nm}", nm, dict(U0, NOW=ud), dict(pozycz=("SNP", "SHR", "NOW"), b=1.0)))
    for lab, nm, ud, kw in PL:
        if nm: TX["NOW"], NOW_K = V[nm]
        else: TX["NOW"] = PUSTE
        mm, W = licz3(lab, ud, **kw); R.append(mm); WYN[lab] = (tr, nm, ud, kw)
        if nm is None:
            W["rok"] = idx[W.ex.to_numpy()].year
            print(f"\n{lab} — wynik $ koszykow po latach:"); print(W.pivot_table(index="zr", columns="rok", values="usd", aggfunc="sum").round(0).to_string())
        print(f"  {lab}: {mm['rocznie_proc']}% / {mm['spadek_z_otwartymi']}% ({time.time()-T6:.0f}s)", flush=True)
D = pd.DataFrame(R).drop(columns=["najg_mies"]); print(D.to_string(index=False))

print("\n=== 3) ODPORNOSC (100 losowan bez 30% sygnalow kazdego koszyka) ===", flush=True)
TST = ["[CALE] ZBR obecny", "[24H] ZBR obecny", "[BRAK] ZBR obecny"]
for tr in ("CALE", "24H"):
    TST += [x for x in D[D.wariant.str.startswith(f"[{tr}] +")].sort_values("ocena", ascending=False).wariant][:2]
    TST += [x for x in D[D.wariant.str.startswith(f"[{tr}] +")].sort_values("rocznie_proc", ascending=False).wariant][:1]
TST = list(dict.fromkeys(TST))
R = []
for lab in TST:
    tr, nm, ud, kw = WYN[lab]
    TX["DEV"], TX["SNP"] = GEN[tr]["DEV"], GEN[tr]["SNP"]
    if nm: TX["NOW"], NOW_K = V[nm]
    else: TX["NOW"] = PUSTE
    rng = np.random.default_rng(19); L = []
    for i in range(100):
        mk = {k_: rng.random(len(v_)) >= 0.30 for k_, v_ in TX.items()}
        mm, _ = licz3(lab, ud, maska=mk, wycena=(i < 20), **kw); L.append(mm)
    L = pd.DataFrame(L); ly = L[["r2023", "r2024", "r2025", "r2026"]].to_numpy()
    R.append(dict(wariant=lab, los_p5=round(np.percentile(L.rocznie_proc, 5), 1), los_med=round(L.rocznie_proc.median(), 1),
                  spadek_med=round(L.spadek_z_otwartymi.iloc[:20].median(), 1), spadek_najg=round(L.spadek_z_otwartymi.iloc[:20].min(), 1),
                  lat_minus=f"{100 * (ly < 0).mean():.1f}%"))
    print(f"  {lab} ({time.time()-T6:.0f}s)", flush=True)
print(pd.DataFrame(R).to_string(index=False))
print(f"\nkoniec ({time.time()-T6:.0f}s)")
