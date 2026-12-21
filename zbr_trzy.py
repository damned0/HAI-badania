#!/usr/bin/env python3
"""ZBR — TRZY NOWE POMYSLY (2026-12-21, "Licz wszystko"). Baza = PRODUKCJA od 20.12: 25/25/30/20, DEV pozycza wolne SNP+SHR,
noga 2 wazna 24 h (jak zlecenie), koszyk krachu KRH 20% (24h -12% >=50% monet, 10 najmocniej spadlych, 72 h), DEV z KRH NIE pozycza.
Nowy koszyk = 'NW2' (stawka udz x baza / NW2_K, pulap udz x saldo, suma ekspozycji <= saldo, x1), dodany na wierzch.
1) FUNDING CARRY: codziennie 00:00 UTC; moneta z top N obrotu; suma fundingu z 72 h >= PROG -> kupno spot + short perp na te sama
   kwote (cena sie znosi). Kapital = 2 x kwota (x1: spot w calosci, short z pelnym depozytem). Wynik na kapital =
   (funding zebrany przez shorta - 2 x KOSZT) / 2. Wyjscie: suma 72 h < PROG_WYJ albo moneta znika. Max K naraz (najwyzszy funding).
   UPROSZCZENIA: brak danych spot -> zakladamy cena spot = perp (rozjazd bazy pominiety); wymaga osobnego konta spot.
2) KALENDARZ: wynik transakcji DEV/SNP/KRH/SHR wg dnia tygodnia i pory dnia (UTC) po latach; filtr wybrany na 2023-24,
   sprawdzony na 2025-26.
3) KAPITULACJA JEDNEJ MONETY: moneta spadla >= Y w X h przy obrocie z X h >= V x jej sredni obrot (30 d), a indeks altow
   w tym czasie > -3% (rynek stoi). Kupno na otwarciu t+1 (+0,1%), trzymanie H, opcja cel +10%. Przerwa H na monete.
   Sprawdzenie dublowania z DEV."""
import os, time
src_d = open("zbr_dokladka.py").read()
exec(src_d.split("\nGEN = {}")[0])
T7 = time.time()
TRYB = "24H"; TX["DEV"] = longi("DEV"); TX["SNP"] = snp_wierny()
print(f"DEV {len(TX['DEV'])}, SNP {len(TX['SNP'])} ({time.time()-T7:.0f}s)", flush=True)
KR, _zd = krach(24, 0.12, 0.5, 10, 72, None, "spadle"); TX["NOW"] = KR; NOW_K = 10
print(f"krach: zdarzen {_zd}, tx {len(KR)}", flush=True)

# --- drugi nowy koszyk NW2 w portfelu ---
KOL = ("DEV", "SNP", "SHR", "TRD", "NOW", "NW2")
_c = _b.replace('        elif zr == "NOW":', '        elif zr == "NW2":\n            u1 = udz["NW2"] * baza / NW2_K * hm; lim = udz["NW2"] * saldo + 1e-6\n        elif zr == "NOW":', 1)
_c = _c.replace('("DEV", "SNP", "NOW")', '("DEV", "SNP", "NOW", "NW2")', 1)
_c = _c.replace('            kier = -1 if zr == "SHR" else 1\n            for u, e, od',
                '            if zr == "NW2" and NW2_NEUTR: continue\n            kier = -1 if zr == "SHR" else 1\n            for u, e, od', 1)
assert 'zr == "NW2"' in _c and '"NOW", "NW2")' in _c and "NW2_NEUTR" in _c
exec("def portfel3" + _c)
NW2_K, NW2_NEUTR = 10, False
PUSTE2 = TX["TRD"].iloc[:0].assign(zr="NW2"); TX["NW2"] = PUSTE2
UB = dict(U0, NOW=0.2)                                         # produkcja
mm0, W0 = licz3("PRODUKCJA (z KRH)", UB, **POZ0)
print(f"odtworzenie produkcji: {mm0['rocznie_proc']}% / {mm0['spadek_z_otwartymi']}% (oczekiwane ~79,5% / -19,1%)", flush=True)


def opis2(nm, P, kk, neutr, extra=None):
    global NW2_K, NW2_NEUTR
    NW2_K, NW2_NEUTR = kk, neutr; TX["NW2"] = P
    r = P.r1.to_numpy(); rok = idx[P.f.to_numpy()].year
    m1, _ = licz3(nm, {"NW2": 1.0}, wycena=not neutr)
    TX["NW2"] = PUSTE2
    d = dict(wariant=nm, tx=len(P), WR=round(100 * (r > 0).mean(), 1), sr_proc=round(r.mean(), 2) if len(r) else np.nan,
             najg=round(r.min(), 1) if len(r) else np.nan, sr_h=round((P.ex - P.f + 1).mean(), 0) if len(P) else np.nan,
             **{f"sr{y}": round(r[rok == y].mean(), 2) if (rok == y).any() else np.nan for y in LATA},
             lat_plus=int(sum((rok == y).any() and r[rok == y].mean() > 0 for y in LATA)),
             sam_rocznie=m1["rocznie_proc"], sam_spadek=m1["spadek_z_otwartymi"])
    if extra: d.update(extra)
    return d


V = {}
# ======================================================= 1) FUNDING CARRY ====================================================
print("\n=== 1) FUNDING CARRY (spot + short perp) — sam koszyk 100% salda ===", flush=True)
F72 = np.vstack([np.full((72, m), np.nan, np.float32), (FRc[72:n] - FRc[:n - 72])])   # suma fundingu z ostatnich 72 h (do t)
print(f"  funding 72 h: mediana {np.nanmedian(np.where(U2, F72, np.nan))*100:.3f}%, p90 {np.nanpercentile(np.where(U2, F72, np.nan)[start:], 90)*100:.3f}%", flush=True)
DOB = np.flatnonzero((idx.hour == 0) & (np.arange(n) >= start) & (np.arange(n) < n - 2))


def carry(N, prog, prog_wyj, K):
    otw = {}; out = []
    for g in DOB:
        t = g - 1
        for j in list(otw):
            if not np.isfinite(c[t, j]) or not np.isfinite(F72[t, j]) or F72[t, j] < prog_wyj:
                f = otw.pop(j); ex = t if np.isfinite(c[t, j]) else f + int(np.flatnonzero(np.isfinite(c[f:t + 1, j]))[-1])
                zb = float(FRc[ex + 1, j] - FRc[f, j]) * 100
                out.append(("NW2", m + j, f, -1, ex, c[f, j], np.nan, 0.0, c[ex, j], (zb - 2 * KOSZT) / 2, np.nan))
        wolne = K - len(otw)
        if wolne <= 0: continue
        ok = U2[t] & (rank[t] <= N) & np.isfinite(F72[t]) & (F72[t] >= prog) & np.isfinite(o[g])
        ok[list(otw)] = False
        kand = np.flatnonzero(ok)
        for j in kand[np.argsort(-F72[t, kand])][:wolne]: otw[j] = g
    for j, f in otw.items():
        ex = f + int(np.flatnonzero(np.isfinite(c[f:n, j]))[-1]); zb = float(FRc[ex + 1, j] - FRc[f, j]) * 100
        out.append(("NW2", m + j, f, -1, ex, c[f, j], np.nan, 0.0, c[ex, j], (zb - 2 * KOSZT) / 2, np.nan))
    return pd.DataFrame(out, columns=COLS)


R = []
for N in (30, 100):
    for prog in (0.002, 0.004, 0.008):
        for wy in ("pol", "zero"):
            pw = prog / 2 if wy == "pol" else 0.0
            for K in (5, 10):
                nm = f"carry top{N} wej>={prog*100:.1f}%/3d wyj<{pw*100:.2f}% K{K}"
                P = carry(N, prog, pw, K); V[nm] = (P, K, True); R.append(opis2(nm, P, K, True))
    print(f"  top{N} gotowe ({time.time()-T7:.0f}s)", flush=True)
D1 = pd.DataFrame(R).sort_values("sam_rocznie", ascending=False); print(D1.to_string(index=False), flush=True)

# ======================================================= 2) KALENDARZ ========================================================
print("\n=== 2) KALENDARZ — sredni wynik transakcji (% na noge 1) wg wejscia, po latach ===", flush=True)
POR = {"00-06": (0, 6), "06-12": (6, 12), "12-18": (12, 18), "18-24": (18, 24)}
for zr, P in (("DEV", TX["DEV"]), ("SNP", TX["SNP"]), ("KRH", TX["NOW"]), ("SHR", TX["NOWY"])):
    P = P[P.f >= start]; ts = idx[P.f.to_numpy()]
    usd = (P.r1 + np.where(P.f2 >= 0, P.w2 * P.r2.fillna(0), 0)).to_numpy()
    df = pd.DataFrame(dict(r=usd, rok=ts.year, wk=np.where(ts.dayofweek >= 5, "weekend", "tydzien"),
                           pora=pd.cut(ts.hour, [0, 6, 12, 18, 24], right=False, labels=list(POR)).astype(str), dzien=ts.dayofweek))
    print(f"\n-- {zr}: tx {len(df)}, srednio {df.r.mean():.2f}%")
    for kol_ in ("wk", "pora", "dzien"):
        t_ = df.pivot_table(index=kol_, columns="rok", values="r", aggfunc="mean").round(2)
        t_["calosc"] = df.groupby(kol_).r.mean().round(2); t_["tx"] = df.groupby(kol_).r.size()
        print(t_.to_string())
# filtry wybrane na 2023-24 -> sprawdzenie na 2025-26 w portfelu
print("\n-- filtry kalendarza w calym ZBR (wybor najgorszej pory/dnia na 2023-24, ocena na 2025-26) --", flush=True)
FILTRY = []
for zr in ("DEV", "SNP"):
    P = TX[zr]; ts = idx[P.f.to_numpy()]
    usd = (P.r1 + np.where(P.f2 >= 0, P.w2 * P.r2.fillna(0), 0)).to_numpy(); ucz = ts.year <= 2024
    for nm_k, klucz in (("pora", ts.hour // 6), ("dzien", ts.dayofweek), ("weekend", (ts.dayofweek >= 5).astype(int))):
        s_ = pd.Series(usd[ucz]).groupby(np.asarray(klucz)[ucz]).mean(); zly = s_.idxmin()
        FILTRY.append((f"{zr} bez {nm_k}={zly} (sr 23-24 {s_.min():.2f}% vs {pd.Series(usd[ucz]).mean():.2f}%)", zr, np.asarray(klucz) != zly))
R = [mm0]
for nm, zr, msk in FILTRY:
    mk = {k_: np.ones(len(v_), bool) for k_, v_ in TX.items()}; mk[zr] = msk
    mm, _ = licz3(nm, UB, maska=mk, **POZ0); R.append(mm)
D2 = pd.DataFrame(R).drop(columns=["najg_mies"]); print(D2.to_string(index=False), flush=True)

# ======================================================= 3) KAPITULACJA JEDNEJ MONETY =========================================
print("\n=== 3) KAPITULACJA JEDNEJ MONETY — sam koszyk 100% salda (stawka saldo/10) ===", flush=True)
sr_v = pd.DataFrame(v).rolling(720, min_periods=500).mean().to_numpy(np.float32)
Vc = np.vstack([np.zeros((1, m), np.float32), np.nancumsum(v, axis=0, dtype=np.float64).astype(np.float32)])
DEVj = {}
for rw in TX["DEV"].itertuples(index=False): DEVj.setdefault(rw.j, []).append(rw.f)
DEVj = {j: np.sort(np.array(x)) for j, x in DEVj.items()}


def kapit(X, Y, Vm, H, tp):
    with np.errstate(invalid="ignore", divide="ignore"):
        rX = np.vstack([np.full((X, m), np.nan), c[X:] / c[:-X] - 1])
        vX = Vc[1:] - np.vstack([np.zeros((X, m)), Vc[1:n + 1 - X]])
        iX = np.concatenate([np.full(X, np.nan), ind[X:] / ind[:-X] - 1])
        sr_przed = np.vstack([np.full((X, m), np.nan), sr_v[:-X]])
        S = U2 & (rX <= -Y) & (vX >= Vm * X * sr_przed) & (iX > -0.03)[:, None]
    out = []; dub = 0
    for j in range(m):
        T = np.flatnonzero(S[:, j]); T = T[(T >= start) & (T < n - H - 2)]; nast = -1
        for t in T:
            if t < nast or not np.isfinite(o[t + 1, j]): continue
            e, f = o[t + 1, j] * 1.001, t + 1
            ex = min(f + H - 1, n - 1); hh, cc = h[f:ex + 1, j], c[f:ex + 1, j]; okc = np.isfinite(cc)
            if not okc.all():
                q = int(np.argmin(okc)); hh, cc = hh[:q], cc[:q]
            if len(cc) == 0: continue
            x = np.flatnonzero(hh >= e * (1 + tp / 100)) if tp else []
            if len(x): exx, wyj = f + int(x[0]), e * (1 + tp / 100)
            else: exx, wyj = f + len(cc) - 1, cc[-1]
            r = (wyj / e - 1) * 100 - KOSZT - float(FRc[exx + 1, j] - FRc[f, j]) * 100
            out.append(("NW2", j, f, -1, exx, e, np.nan, 0.0, wyj, r, np.nan)); nast = t + H
            d_ = DEVj.get(j)
            if d_ is not None and ((d_ >= t - 24) & (d_ <= t + 24)).any(): dub += 1
    P = pd.DataFrame(out, columns=COLS)
    return P, (100 * dub / max(len(P), 1))


R = []
for X in (4, 12, 24):
    for Y in (0.15, 0.25):
        for Vm in (3, 5):
            for H in (24, 72):
                for tp in (None, 10.0):
                    nm = f"kapit {X}h -{Y:.0%} obrot x{Vm} {H}h cel{tp or 0:.0f}"
                    P, dub = kapit(X, Y, Vm, H, tp)
                    if len(P) < 30: continue
                    V[nm] = (P, 10, False); R.append(opis2(nm, P, 10, False, {"wspolne_z_DEV": f"{dub:.0f}%"}))
    print(f"  okno {X}h gotowe ({time.time()-T7:.0f}s)", flush=True)
D3 = pd.DataFrame(R).sort_values("sam_rocznie", ascending=False); print(D3.head(30).to_string(index=False), flush=True)
print("\nmediana sr_proc wg parametru:")
for i_, kol_ in ((1, "okno"), (5, "H"), (6, "cel")):
    print(D3.assign(p=D3.wariant.str.split().str[i_]).groupby("p")[["sr_proc", "sam_rocznie"]].median().round(2).to_string())

# ======================================================= W CALYM ZBR ===========================================================
print("\n=== W CALYM ZBR: produkcja + nowy koszyk na wierzch (DEV z niego NIE pozycza) ===", flush=True)
k1 = [x for x in D1[(D1.lat_plus >= 3) & (D1.sr_proc > 0)].wariant][:3]
k3 = [x for x in D3[(D3.lat_plus >= 3) & (D3.sr_proc > 0)].wariant][:4]
R = [mm0]; WYN = {}
for nm in k1 + k3:
    for ud in (0.1, 0.2):
        P, kk, neu = V[nm]; NW2_K, NW2_NEUTR = kk, neu; TX["NW2"] = P
        lab = f"+{ud:.0%} {nm}"; mm, _ = licz3(lab, dict(UB, NW2=ud), **POZ0); R.append(mm); WYN[lab] = (nm, ud)
        print(f"  {lab}: {mm['rocznie_proc']}% / {mm['spadek_z_otwartymi']}% ({time.time()-T7:.0f}s)", flush=True)
TX["NW2"] = PUSTE2
D4 = pd.DataFrame(R).drop(columns=["najg_mies"]); print(D4.to_string(index=False), flush=True)

print("\n=== ODPORNOSC: produkcja vs 4 najlepsze (wg ocena) — 100 losowan bez 30% sygnalow kazdego koszyka ===", flush=True)
top = [x for x in D4[D4.wariant != mm0["wariant"]].sort_values("ocena", ascending=False).wariant][:4]
R = []
for lab in [mm0["wariant"]] + top:
    if lab in WYN:
        nm, ud = WYN[lab]; P, kk, neu = V[nm]; NW2_K, NW2_NEUTR = kk, neu; TX["NW2"] = P; udz = dict(UB, NW2=ud)
    else:
        TX["NW2"] = PUSTE2; udz = UB
    rng = np.random.default_rng(19); L = []
    for i in range(100):
        mk = {k_: rng.random(len(v_)) >= 0.30 for k_, v_ in TX.items()}
        mm, _ = licz3(lab, udz, maska=mk, wycena=(i < 20), **POZ0); L.append(mm)
    L = pd.DataFrame(L); ly = L[["r2023", "r2024", "r2025", "r2026"]].to_numpy()
    R.append(dict(wariant=lab, los_p5=round(np.percentile(L.rocznie_proc, 5), 1), los_med=round(L.rocznie_proc.median(), 1),
                  spadek_med=round(L.spadek_z_otwartymi.iloc[:20].median(), 1), spadek_najg=round(L.spadek_z_otwartymi.iloc[:20].min(), 1),
                  lat_minus=f"{100 * (ly < 0).mean():.1f}%"))
    print(f"  {lab} ({time.time()-T7:.0f}s)", flush=True)
print(pd.DataFrame(R).to_string(index=False))
print(f"\nkoniec ({time.time()-T7:.0f}s)")
