#!/usr/bin/env python3
"""ZBR — ULEPSZENIE SHORTA (2026-12-21, "Licz ulepszenie shorta"). Baza = produkcja z KRH (79,5%/r, -19,1%).
Obecny short: zamkniecie < dolek 7 d, bramka indeks altow < sr168 i < sr720 ORAZ indeks 30 d <= -10%, wejscie na otwarciu t+1,
cel 10%, stop 15%, wyjscie gdy indeks odbije 12% od dolka, max 168 h, 5 miejsc (MAKS_S). PnL dokladny 1 - w/e.
Juz sprawdzone 19.12 (zbr_alokacja): bramki x stop x cel 5/10 x 72/168 h. TU NOWE:
 ETAP 1 — wejscie i wybor monety (wyjscia jak obecnie): rynek (zalamanie) | limit +3% / +6% nad zamknieciem (sprzedaz podbicia,
   wazny 24 h, cena musi przebic o 1%) x moneta: wszystkie | najslabsze 30% (30 d) | po pompie (max z 14 d >= +40% nad cena sprzed 30 d)
   | ujemny funding 72 h odrzucony (shorty juz tlocza) x bramka: obecna | luzniejsza (ind30 <= -5%) | ostrzejsza (ind30 <= -20%).
 ETAP 2 — wyjscia dla 4 najlepszych wejsc (wybor na latach 2023-24, sprawdzenie 2025-26): cel 10/15/20/brak x stop 15/25/brak
   x odbicie 8/12/brak x 168/336 h.
 ETAP 3 — miejsca 3/5/10. ODPORNOSC 100 losowan dla 4 najlepszych (wg 2023-24)."""
import os, time
src = open("zbr_trzy.py").read()
exec(src.split("\nV = {}")[0])
T8 = time.time()
F72 = np.vstack([np.full((72, m), np.nan, np.float32), (FRc[72:n] - FRc[:n - 72])])
LO7 = lo7; C30 = np.vstack([np.full((720, m), np.nan, np.float32), c[:-720]])
with np.errstate(invalid="ignore", divide="ignore"):
    POMPA = (pd.DataFrame(h).rolling(336, min_periods=200).max().to_numpy() / C30 - 1) >= 0.40
I30 = i30; G168 = BR["ind<sr168&720"]
BRAMKI = {"obecna": G168 & (I30 <= -0.10), "luzna": G168 & (I30 <= -0.05), "ostra": G168 & (I30 <= -0.20)}
MON = {"wszystkie": np.ones((n, m), bool), "slabe30": SLABA, "po_pompie": POMPA, "bez_ujemnego_FR": ~(F72 < 0)}


def short3(bram, mon, wej, tp, sl, odb, HMAX):
    S = (c < LO7) & U2 & BRAMKI[bram][:, None] & MON[mon]
    out = []; BIG = 10 ** 9
    for j in range(m):
        if j == jb: continue
        last = -1
        for t in np.flatnonzero(S[:, j]):
            if t <= last or t < start or t >= n - 60 or not np.isfinite(o[t + 1, j]): continue
            if wej == 0:
                e, f, s0 = o[t + 1, j] * 0.999, t + 1, 0
            else:
                L = c[t, j] * (1 + wej / 100); hh24 = h[t + 1:t + 25, j]
                x = np.flatnonzero(hh24 >= L * 1.01)
                if not len(x): continue
                e, f, s0 = L, t + 1 + int(x[0]), 1                   # godzina wypelnienia: wyjscia liczone od nastepnej
            ex = min(f + HMAX - 1, n - 1); ll, hh, cc = l[f:ex + 1, j], h[f:ex + 1, j], c[f:ex + 1, j]; ok = np.isfinite(cc)
            if not ok.all():
                q = int(np.argmin(ok)); ll, hh, cc = ll[:q], hh[:q], cc[:q]
            if len(cc) <= s0: continue
            ll2, hh2 = ll.copy(), hh.copy()
            if s0: ll2[0], hh2[0] = np.inf, -np.inf
            hit = np.flatnonzero(ll2 <= e * (1 - tp / 100)) if tp else []; k_tp = int(hit[0]) if len(hit) else BIG
            hs = np.flatnonzero(hh2 >= e * (1 + sl / 100)) if sl else []; k_sl = int(hs[0]) if len(hs) else BIG
            k_od = BIG
            if odb:
                seg = ind[f:f + len(cc)]; lo_ = np.minimum.accumulate(np.concatenate([[ind[t]], seg]))[1:]
                s_ = np.flatnonzero(seg >= lo_ * (1 + odb))
                if len(s_) and f + int(s_[0]) + 1 < n and np.isfinite(o[f + int(s_[0]) + 1, j]): k_od = int(s_[0]) + 1
            if k_sl < BIG and k_sl <= k_tp and k_sl <= k_od - 1:
                exx = f + k_sl; st = e * (1 + sl / 100)
                wyj = max(st, o[exx, j]) * 1.001 if k_sl > 0 and np.isfinite(o[exx, j]) else st * 1.001; pw = "stop"
            elif k_tp < BIG and k_tp < k_od:
                exx = f + k_tp; wyj = e * (1 - tp / 100); pw = "cel"
            elif k_od < len(cc):
                exx = f + k_od; wyj = o[exx, j]; pw = "odbicie"
            else:
                exx = f + len(cc) - 1; wyj = cc[-1]; pw = "czas"
            r = (1 - wyj / e) * 100 - KOSZT + float(FRc[exx + 1, j] - FRc[f, j]) * 100
            out.append(("SHR", j, f, -1, exx, e, np.nan, 0.0, wyj, r, np.nan, pw)); last = exx
    return pd.DataFrame(out, columns=COLS + ["powod"])


NOWY0 = TX["NOWY"]
def ocen(nm, P, maks=5):
    global MAKS_S
    TX["NOWY"] = P; MAKS_S = maks
    mm, W = licz3(nm, UB, **POZ0)
    TX["NOWY"] = NOWY0; MAKS_S = 5
    r = P.r1.to_numpy(); rok = idx[P.f.to_numpy()].year
    us = W[W.zr == "SHR"].usd.sum()
    d = dict(wariant=nm, tx=len(P), WR=round(100 * (r > 0).mean(), 1) if len(r) else np.nan, sr_proc=round(r.mean(), 2) if len(r) else np.nan,
             najg=round(r.min(), 1) if len(r) else np.nan, SHR_usd=round(us), ZBR_rocznie=mm["rocznie_proc"], spadek=mm["spadek_z_otwartymi"],
             ocena=mm["ocena"], r2023=mm["r2023"], r2024=mm["r2024"], r2025=mm["r2025"], r2026=mm["r2026"],
             ucz=round((mm["r2023"] + mm["r2024"]) / 2, 1), spr=round((mm["r2025"] + mm["r2026"]) / 2, 1))
    return d


pd.set_option("display.width", 300); pd.set_option("display.max_columns", 40)
P0 = short3("obecna", "wszystkie", 0, 10, 15, 0.12, 168)
print(f"odtworzenie obecnego shorta: {len(P0)} tx vs {len(NOWY0)}; sr {P0.r1.mean():.2f}% vs {NOWY0.r1.mean():.2f}%", flush=True)
V = {}
print("\n=== ETAP 1: wejscie x moneta x bramka (wyjscia obecne: cel 10, stop 15, odbicie 12, 168 h) ===", flush=True)
R = [ocen("PRODUKCJA (obecny short)", NOWY0)]
d_ = ocen("bez shorta (30% gotowka dla DEV)", NOWY0.iloc[:0]); R.append(d_)
for bram in BRAMKI:
    for mon in MON:
        for wej in (0, 3, 6):
            nm = f"{bram} | {mon} | {'rynek' if wej == 0 else f'limit +{wej}%'}"
            P = short3(bram, mon, wej, 10, 15, 0.12, 168); V[nm] = P; R.append(ocen(nm, P))
    print(f"  bramka {bram} gotowa ({time.time()-T8:.0f}s)", flush=True)
D1 = pd.DataFrame(R).sort_values("ucz", ascending=False); print(D1.to_string(index=False), flush=True)

print("\n=== ETAP 2: wyjscia dla 4 najlepszych wejsc (wg lat 2023-24) ===", flush=True)
best = [x for x in D1.wariant if x in V][:4]
if "obecna | wszystkie | rynek" not in best: best.append("obecna | wszystkie | rynek")
R = []
for nm0 in best:
    bram, mon, wj = [s.strip() for s in nm0.split("|")]; wej = 0 if wj == "rynek" else int(wj.split("+")[1][:-1])
    for tp in (10, 15, 20, 0):
        for sl in (15, 25, 0):
            for odb in (0.08, 0.12, 0):
                for H in (168, 336):
                    nm = f"{nm0} | cel{tp} stop{sl} odb{int(odb*100)} {H}h"
                    P = short3(bram, mon, wej, tp, sl, odb, H); V[nm] = P; R.append(ocen(nm, P))
    print(f"  {nm0} gotowe ({time.time()-T8:.0f}s)", flush=True)
D2 = pd.DataFrame(R).sort_values("ucz", ascending=False)
print(D2.head(40).to_string(index=False), flush=True)
print("\nmediana wg parametru (ZBR rocznie / 2025-26):")
for i_, kol_ in ((3, "cel"), (4, "stop"), (5, "odb"), (6, "H")):
    print(D2.assign(p=D2.wariant.str.split().str[-4 + i_ - 3]).groupby("p")[["ZBR_rocznie", "spr", "spadek"]].median().round(1).to_string())

print("\n=== ETAP 3: liczba miejsc (3 / 5 / 10) dla 4 najlepszych z etapu 2 (wg 2023-24) ===", flush=True)
top = list(D2.wariant[:4])
R = []
for nm in top + ["obecna | wszystkie | rynek | cel10 stop15 odb12 168h"]:
    for mk_ in (3, 5, 10): R.append(ocen(f"{nm} | {mk_} miejsc", V[nm], mk_))
D3 = pd.DataFrame(R); print(D3.to_string(index=False), flush=True)

print("\n=== ODPORNOSC: produkcja vs 4 najlepsze z etapu 3 (wg 2023-24) — 100 losowan bez 30% sygnalow ===", flush=True)
kand = list(D3.sort_values("ucz", ascending=False).wariant[:4])
R = []
for lab in ["PRODUKCJA (obecny short)"] + kand:
    if lab == "PRODUKCJA (obecny short)": P, mk_ = NOWY0, 5
    else:
        nm, mk_ = lab.rsplit(" | ", 1); P = V[nm]; mk_ = int(mk_.split()[0])
    TX["NOWY"] = P; MAKS_S = mk_
    rng = np.random.default_rng(19); L = []
    for i in range(100):
        mk = {k_: rng.random(len(v_)) >= 0.30 for k_, v_ in TX.items()}
        mm, _ = licz3(lab, UB, maska=mk, wycena=(i < 20), **POZ0); L.append(mm)
    TX["NOWY"] = NOWY0; MAKS_S = 5
    L = pd.DataFrame(L)
    R.append(dict(wariant=lab, los_p5=round(np.percentile(L.rocznie_proc, 5), 1), los_med=round(L.rocznie_proc.median(), 1),
                  spadek_med=round(L.spadek_z_otwartymi.iloc[:20].median(), 1), spadek_najg=round(L.spadek_z_otwartymi.iloc[:20].min(), 1),
                  **{f"med{y}": round(L[f"r{y}"].median(), 1) for y in LATA}))
    print(f"  {lab} ({time.time()-T8:.0f}s)", flush=True)
print(pd.DataFrame(R).to_string(index=False))
print(f"\nkoniec ({time.time()-T8:.0f}s)")
