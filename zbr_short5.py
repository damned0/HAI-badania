#!/usr/bin/env python3
"""ZBR — SHORT: NOWE POMYSLY (2026-12-21, "poszukaj jeszcze czegos na tego shorta"). Baza = produkcja z KRH (79,5%/r, -19,1%).
Kazdy pomysl jako ZAMIANA obecnego shorta (30% salda, 5 miejsc) i jako DODATEK (suma sygnalow obecny + nowy w tym samym koszyku).
A) POWROT DO PRZEBITEGO DOLKA: po zalamaniu (zamkniecie < dolek 7 d, bramka obecna) limit sprzedazy NA poziomie przebitego dolka,
   wazny 24/48 h (cena wraca od spodu do starego wsparcia).
B) GASZENIE POMPY: moneta +P% w 24 h, a indeks altow w tym czasie |zmiana| < 3% (pompa samej monety); bez bramki / tylko w bessie.
C) TLOK LONGOW: zalamanie (bramka obecna) i funding 72 h >= 0,1% (longi placa) — shortujemy tam, gdzie longi sa przeladowane.
D) ZALAMANIE INDEKSU: indeks altow < swoj dolek 7 d -> short K najwiekszych altow (obrot), przerwa 72 h.
E) MLODE MONETY: zalamanie (bramka obecna) tylko dla monet 30-180 dni od startu notowan.
F) MARTWY KOT: moneta -30% w 7 d i +15% w ostatnich 24 h (odbicie ulgi), bramka obecna -> short odbicia.
Wyjscia: W1 obecne (cel 10, stop 15, odb 12, 168 h) | W2 cel 20 stop 15 odb 8 | W3 cel 15 stop 25 odb 12 | W4 bez celu stop 15 72 h.
Wybor na 2023-24, sprawdzenie 2025-26, odpornosc 100 losowan dla 4 najlepszych."""
import os, time
src = open("zbr_short3.py").read()
exec(src.split('\nP0 = short3(')[0])
T9 = time.time()
BIG = 10 ** 9
WYJ = {"W1": (10, 15, 0.12, 168), "W2": (20, 15, 0.08, 168), "W3": (15, 25, 0.12, 168), "W4": (0, 15, 0, 72)}


def wyjscie(j, t, f, e, s0, tp, sl, odb, HMAX):
    ex = min(f + HMAX - 1, n - 1); ll, hh, cc = l[f:ex + 1, j], h[f:ex + 1, j], c[f:ex + 1, j]; ok = np.isfinite(cc)
    if not ok.all():
        q = int(np.argmin(ok)); ll, hh, cc = ll[:q], hh[:q], cc[:q]
    if len(cc) <= s0: return None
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
    return ("SHR", j, f, -1, exx, e, np.nan, 0.0, wyj, r, np.nan, pw)


def gen(S, w, poziom=None, waz=24):
    """S: maska sygnalu (n x m). poziom: None = wejscie na otwarciu t+1; macierz = limit sprzedazy na tym poziomie (z t), wazny waz h."""
    tp, sl, odb, H = WYJ[w]; out = []
    for j in range(m):
        if j == jb: continue
        last = -1
        for t in np.flatnonzero(S[:, j]):
            if t <= last or t < start or t >= n - 80 or not np.isfinite(o[t + 1, j]): continue
            if poziom is None:
                e, f, s0 = o[t + 1, j] * 0.999, t + 1, 0
            else:
                L = poziom[t, j]
                if not np.isfinite(L) or L <= c[t, j]: continue
                x = np.flatnonzero(h[t + 1:t + 1 + waz, j] >= L * 1.005)
                if not len(x): continue
                e, f, s0 = L, t + 1 + int(x[0]), 1
            rw = wyjscie(j, t, f, e, s0, tp, sl, odb, H)
            if rw: out.append(rw); last = rw[4]
    return pd.DataFrame(out, columns=COLS + ["powod"])


GB = BRAMKI["obecna"][:, None]
ZAL = (c < LO7) & U2 & GB
with np.errstate(invalid="ignore", divide="ignore"):
    r24 = np.vstack([np.full((24, m), np.nan), c[24:] / c[:-24] - 1])
    r168 = np.vstack([np.full((168, m), np.nan), c[168:] / c[:-168] - 1])
    i24 = np.concatenate([np.full(24, np.nan), ind[24:] / ind[:-24] - 1])
    ilo7 = pd.Series(ind).rolling(168, min_periods=168).min().shift(1).to_numpy()
SYG = {}
SYG["A dolek 24h"] = (ZAL, LO7, 24); SYG["A dolek 48h"] = (ZAL, LO7, 48)
for P_ in (0.3, 0.5):
    SYG[f"B pompa +{P_:.0%}"] = (U2 & (r24 >= P_) & (np.abs(i24) < 0.03)[:, None], None, 0)
    SYG[f"B pompa +{P_:.0%} w bessie"] = (U2 & (r24 >= P_) & (np.abs(i24) < 0.03)[:, None] & GB, None, 0)
SYG["C tlok longow FR>=0,1%"] = (ZAL & (F72 >= 0.001), None, 0)
SYG["C tlok longow FR>=0,05%"] = (ZAL & (F72 >= 0.0005), None, 0)
pierwsza = (ind < ilo7) & np.concatenate([[False], ~(ind[:-1] < ilo7[:-1])])          # pierwsza godzina zalamania indeksu
for K in (10, 20):
    S_ = np.zeros((n, m), bool); nast = 0
    for t in np.flatnonzero(pierwsza):
        if t < nast: continue
        rk = np.where(U2[t], rank[t], np.inf); S_[t, np.argsort(rk)[:K]] = True; nast = t + 72
    SYG[f"D zalamanie indeksu top{K}"] = (S_ & U2, None, 0)
SYG["E mlode 30-180 d"] = (ZAL & (wiek >= 720) & (wiek <= 4320), None, 0)
SYG["F martwy kot"] = (U2 & GB & (r168 <= -0.30) & (r24 >= 0.15), None, 0)
print(f"sygnaly gotowe ({time.time()-T9:.0f}s): " + ", ".join(f"{k}={int(v[0][start:].sum())}" for k, v in SYG.items()), flush=True)

V = {}; R = [ocen("PRODUKCJA (obecny short)", NOWY0)]
for nm, (S_, pz, wz) in SYG.items():
    for w in WYJ:
        P = gen(S_, w, pz, wz); k = f"{nm} | {w}"; V[k] = P
        if len(P) < 30: continue
        R.append(ocen("ZAMIANA " + k, P))
        U = pd.concat([NOWY0, P]).sort_values("f", kind="stable").reset_index(drop=True); V["DODATEK " + k] = U
        R.append(ocen("DODATEK " + k, U))
    print(f"  {nm} ({time.time()-T9:.0f}s)", flush=True)
D = pd.DataFrame(R)
pd.set_option("display.max_rows", 300)
print("\n=== wszystkie (sort wg 2023-24) ===")
print(D.sort_values("ucz", ascending=False).to_string(index=False), flush=True)
print("\n=== sam short (WR, srednia na tx) wg pomyslu, wyjscie W1 ===")
print(D[D.wariant.str.startswith("ZAMIANA") & D.wariant.str.endswith("W1")][["wariant", "tx", "WR", "sr_proc", "najg", "SHR_usd"]].to_string(index=False))

print("\n=== ODPORNOSC: produkcja vs 4 najlepsze (wg 2023-24, musza tez bic produkcje w 2025-26) ===", flush=True)
p0 = D.iloc[0]
kand = D[(D.wariant != p0.wariant) & (D.spr > p0.spr)].sort_values("ucz", ascending=False).wariant[:4].tolist()
print("kandydaci:", kand)
R = []
for lab in [p0.wariant] + kand:
    if lab == p0.wariant: P = NOWY0
    elif lab.startswith("DODATEK"): P = V[lab]
    else: P = V[lab[len("ZAMIANA "):]]
    TX["NOWY"] = P; rng = np.random.default_rng(19); L = []
    for i in range(100):
        mk = {k_: rng.random(len(v_)) >= 0.30 for k_, v_ in TX.items()}
        mm, _ = licz3(lab, UB, maska=mk, wycena=(i < 20), **POZ0); L.append(mm)
    TX["NOWY"] = NOWY0; L = pd.DataFrame(L)
    R.append(dict(wariant=lab, los_p5=round(np.percentile(L.rocznie_proc, 5), 1), los_med=round(L.rocznie_proc.median(), 1),
                  spadek_med=round(L.spadek_z_otwartymi.iloc[:20].median(), 1), spadek_najg=round(L.spadek_z_otwartymi.iloc[:20].min(), 1),
                  **{f"med{y}": round(L[f"r{y}"].median(), 1) for y in LATA}))
    print(f"  {lab} ({time.time()-T9:.0f}s)", flush=True)
print(pd.DataFrame(R).to_string(index=False))
print(f"\nkoniec ({time.time()-T9:.0f}s)")
