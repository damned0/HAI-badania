#!/usr/bin/env python3
"""ZBR — SHORT: WARTOSC I WYJSCIA (2026-12-22, "Przelicz"). Baza = PRODUKCJA 22.12 (DEV 60 h + rotacja, 101,1%/r, -20,4%).
1) WARTOSC: udzial shorta 0/15/30/40% (reszta gotowka, DEV pozycza wolne jak dzis) oraz 0/15% z przesunieciem do DEV.
2) WYJSCIA (obecne: cel 10%, stop 15%, odbicie altow 12%, 168 h) + NOWE: stop na zero (+0,3%) po zysku BE%,
   stop kroczacy (po zysku ON% stop = najnizsza cena od wejscia x (1 + DIST%)), zamkniecie po H h gdy zysk < MIN%.
   Te same wyjscia dla obu sygnalow shorta (dolek 7 d w bessie + zalamanie indeksu top10).
Wybor 2023-24, sprawdzenie 2025-26, odpornosc 100 losowan dla 4 najlepszych + produkcji."""
import os, time
src = open("zbr_sila.py").read()
exec(src.split("\ndef ranga(L):")[0])
TX["DEV"] = DEV0.assign(sx=1.0)
T16 = time.time()
mm0, W0 = licz3("PRODUKCJA", UB, **POZ0)
print(f"produkcja: {mm0['rocznie_proc']}% / {mm0['spadek_z_otwartymi']}% (oczekiwane ~101,1 / -20,4)", flush=True)
pd.set_option("display.width", 300); pd.set_option("display.max_columns", 40)
PROD_SHR = TX["NOWY"]

def wiersz(w, udz, los=0):
    mm, W = licz3(w, udz, **POZ0)
    P = TX["NOWY"]; r = P.r1.to_numpy()
    d = dict(wariant=w, sh_tx=len(P), sh_WR=round(100 * (r > 0).mean(), 1) if len(r) else np.nan, sh_sr=round(r.mean(), 2) if len(r) else np.nan,
             sh_najg=round(r.min(), 1) if len(r) else np.nan, sh_usd=round(W[W.zr == "SHR"].usd.sum()),
             rocznie=mm["rocznie_proc"], spadek=mm["spadek_z_otwartymi"], ocena=mm["ocena"], **{f"r{y}": mm[f"r{y}"] for y in LATA},
             ucz=round((mm["r2023"] + mm["r2024"]) / 2, 1), spr=round((mm["r2025"] + mm["r2026"]) / 2, 1))
    if los:
        rng = np.random.default_rng(19); L_ = []
        for i in range(los):
            mk = {k_: rng.random(len(v_)) >= 0.30 for k_, v_ in TX.items()}
            L_.append(licz3(w, udz, maska=mk, wycena=(i < 20), **POZ0)[0])
        L_ = pd.DataFrame(L_)
        d.update(los_p5=round(np.percentile(L_.rocznie_proc, 5), 1), los_med=round(L_.rocznie_proc.median(), 1),
                 spadek_med=round(L_.spadek_z_otwartymi.iloc[:20].median(), 1), spadek_najg=round(L_.spadek_z_otwartymi.iloc[:20].min(), 1))
    return d

print("\n=== 1) WARTOSC SHORTA ===", flush=True)
A = [("PRODUKCJA SHR 30%", UB)]
for s_, dv in ((0.0, 0.0), (0.15, 0.0), (0.40, 0.0), (0.0, 0.30), (0.15, 0.15)):
    u = dict(UB); u["SHR"] = s_; u["DEV"] = UB["DEV"] + dv
    A.append((f"SHR {s_:.0%}" + (f", DEV +{dv:.0%}" if dv else ", reszta gotowka/pozyczka"), u))
RA = []
for w, u in A:
    RA.append(wiersz(w, u, los=100)); print(f"  {w}: {RA[-1]['rocznie']}% / {RA[-1]['spadek']}% ({time.time()-T16:.0f}s)", flush=True)
print(pd.DataFrame(RA).to_string(index=False), flush=True)

print("\n=== 2) WYJSCIA SHORTA ===", flush=True)
_WYJ0 = wyjscie
BE, TR, STG = None, None, None
def wyjscie(j, t, f, e, s0, tp, sl, odb, HMAX):
    base = _WYJ0(j, t, f, e, s0, tp, sl, odb, HMAX)
    if base is None or not (BE or TR or STG): return base
    ex = min(f + HMAX - 1, n - 1); ll, hh, cc = l[f:ex + 1, j], h[f:ex + 1, j], c[f:ex + 1, j]; ok = np.isfinite(cc)
    if not ok.all():
        q = int(np.argmin(ok)); ll, hh, cc = ll[:q], hh[:q], cc[:q]
    ll2, hh2 = ll.astype(float).copy(), hh.astype(float).copy()
    if s0: ll2[0], hh2[0] = np.inf, -np.inf
    kb = base[4] - f; K = []
    def nad(k, st):                     # wyjscie stopem w godzinie k (luka na otwarciu -> gorsza cena)
        oo = o[f + k, j]; return max(st, oo) * 1.001 if k > 0 and np.isfinite(oo) else st * 1.001
    if BE:
        x = np.flatnonzero(ll2 <= e * (1 - BE / 100))
        if len(x):
            k1 = int(x[0]); st = e * 1.003; y = np.flatnonzero(hh2[k1 + 1:] >= st)
            if len(y): k = k1 + 1 + int(y[0]); K.append((k, nad(k, st), "zero"))
    if TR:
        on, dist = TR; rm = np.minimum.accumulate(ll2)
        x = np.flatnonzero(rm <= e * (1 - on / 100))
        if len(x):
            k1 = int(x[0])
            stp = rm[k1:-1] * (1 + dist / 100); y = np.flatnonzero(hh2[k1 + 1:] >= stp)
            if len(y): k = k1 + 1 + int(y[0]); K.append((k, nad(k, float(stp[int(y[0])])), "kroczacy"))
    if STG:
        H_, mn = STG
        if H_ - 1 < len(cc) and (1 - cc[H_ - 1] / e) * 100 < mn: K.append((H_ - 1, float(cc[H_ - 1]), "stoi"))
    K = [x for x in K if x[0] < kb]
    if not K: return base
    k, wyj, pw = min(K)
    exx = f + k
    r = (1 - wyj / e) * 100 - KOSZT + float(FRc[exx + 1, j] - FRc[f, j]) * 100
    return ("SHR", j, f, -1, exx, e, np.nan, 0.0, wyj, r, np.nan, pw)

S_SH = (c < LO7) & U2 & BRAMKI["obecna"][:, None]
def shr():
    return U(gen(S_SH, "W1"), zal_ind(10, "W1"))
kontrola = shr()
print(f"odtworzenie shorta produkcji: {len(kontrola)} tx vs {len(PROD_SHR)}; sr {kontrola.r1.mean():.2f}% vs {PROD_SHR.r1.mean():.2f}%", flush=True)
TX["NOWY"] = kontrola
RB = [wiersz("WYJSCIA OBECNE", UB)]
SIATKA = []
for be in (None, 5, 8):
    for tr in (None, (5, 5), (5, 8), (8, 5)):
        if be and tr: continue
        for stg in (None, (48, 0), (48, 3), (72, 0)):
            if not (be or tr or stg): continue
            SIATKA.append((be, tr, stg))
WARS = {}
for be, tr, stg in SIATKA:
    BE, TR, STG = be, tr, stg
    P = shr(); TX["NOWY"] = P
    w = " + ".join(x for x in (f"zero po {be}%" if be else "", f"kroczacy {tr[0]}/{tr[1]}%" if tr else "",
                               f"po {stg[0]} h gdy zysk < {stg[1]}%" if stg else "") if x)
    WARS[w] = P; RB.append(wiersz(w, UB)); print(f"  {w}: short {RB[-1]['sh_sr']}%/tx WR {RB[-1]['sh_WR']}, ZBR {RB[-1]['rocznie']}% / {RB[-1]['spadek']}% ({time.time()-T16:.0f}s)", flush=True)
BE, TR, STG = None, None, None
D = pd.DataFrame(RB); print(D.to_string(index=False), flush=True)
top = D.iloc[1:].sort_values("ucz", ascending=False).wariant.head(4).tolist()
print("\nnajlepsze na 2023-24:", top, flush=True)
TX["NOWY"] = kontrola; R2 = [wiersz("WYJSCIA OBECNE", UB, los=100)]
for w in top:
    TX["NOWY"] = WARS[w]; R2.append(wiersz(w, UB, los=100))
TX["NOWY"] = kontrola
print("\n=== NAJLEPSZE 4 WYJSCIA Z ODPORNOSCIA ==="); print(pd.DataFrame(R2).to_string(index=False), flush=True)
for w in top[:2]:
    print(f"\npowody wyjscia ({w}):", WARS[w].powod.value_counts().to_dict())
print("powody wyjscia (obecne):", kontrola.powod.value_counts().to_dict())
print(f"czas {time.time()-T16:.0f}s")
