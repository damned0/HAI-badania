#!/usr/bin/env python3
"""ZBR — SILA MONETY A WEJSCIA DEV (2026-12-22, "Tak policz"). Baza = PRODUKCJA od 22.12: zbr_kombi 'STALY x1 | DEV 60h | rotacja tak'
(oczekiwane ~101,1%/r, spadek -20,4%). Sila = miejsce monety w rankingu zmiany ceny z L godzin wsrod monet uniwersum (0 = najslabsza,
1 = najsilniejsza), liczone na zamknieciu godziny f-25 (przed oknem wystawienia zlecenia — bez zagladania w przyszlosc i bez samego
spadku). L = 168 (7 d) i 720 (30 d). Dzialania na wejsciu DEV: pomin slabe/silne (dolna/gorna 1/3), stawka silne x1,5 slabe x0,5 i
odwrotnie. Wybor 2023-24, sprawdzenie 2025-26, odpornosc 100 losowan, kontrola: te same mnozniki rozdane losowo (30 razy)."""
import os, time
src = open("zbr_kombi.py").read()
exec(src.split("\nT14 = time.time()")[0])
NX_A = "        nx = float(MNZ[zr][g - 1]) if zr in MNZ else 1.0\n"
assert _e.count(NX_A) == 1
exec("def portfel3" + _e.replace(NX_A, NX_A + '        nx *= float(getattr(rw, "sx", 1.0))\n'))
T15 = time.time()
TRYB_L = "STALY"; HZD = 60; DEV0 = longi("DEV"); TX["SNP"] = snp_wierny()
ROT = np.where(OBR >= 1.1, 1.5, np.where(OBR <= 0.9, 0.5, 1.0)); MNZ = {"DEV": ROT, "SNP": ROT}; PUL = 1.0
print(f"DEV 60h {len(DEV0)} tx, SNP {len(TX['SNP'])} ({time.time()-T15:.0f}s)", flush=True)

def ranga(L):
    out = np.full(len(DEV0), np.nan)
    t0 = DEV0.f.to_numpy() - 25
    for t in np.unique(t0):
        if t - L < 0: continue
        with np.errstate(invalid="ignore", divide="ignore"):
            r = c[t] / c[t - L] - 1
        ok = U2[t] & np.isfinite(r)
        if ok.sum() < 20: continue
        v = np.sort(r[ok]); idx = np.flatnonzero(t0 == t)
        js = DEV0.j.to_numpy()[idx]; rr = r[js]
        out[idx] = np.where(np.isfinite(rr), np.searchsorted(v, rr, side="right") / len(v), np.nan)
    return out
RG = {L: ranga(L) for L in (168, 720)}
for L, rg in RG.items():
    print(f"ranga {L}h: brak {np.isnan(rg).mean():.1%}", flush=True)

# diagnostyka: sredni wynik nogi 1 DEV wg tercyla sily, po latach
rok = pd.to_datetime(np.asarray(idx)[DEV0.f.to_numpy()]).year
pd.set_option("display.width", 300); pd.set_option("display.max_columns", 40)
for L, rg in RG.items():
    T = pd.DataFrame({"r1": DEV0.r1, "ter": pd.cut(rg, [-0.01, 1/3, 2/3, 1.01], labels=["slabe", "srednie", "silne"])})
    if rok is not None: T["rok"] = rok
    print(f"\nDEV noga 1 wg sily {L}h: n / sredni wynik % / trafnosc %")
    g = T.groupby("ter", observed=True).r1
    print(pd.DataFrame({"n": g.size(), "sr": g.mean().round(2), "traf": (g.apply(lambda x: (x > 0).mean() * 100)).round(1)}).to_string())
    if rok is not None:
        print(T.pivot_table(index="rok", columns="ter", values="r1", aggfunc="mean", observed=True).round(2).to_string())

def mnoz(rg, sl, sr, si):
    return np.where(np.isnan(rg), 1.0, np.where(rg < 1/3, sl, np.where(rg > 2/3, si, sr)))
DZ = {"pomin slabe": (0.0, 1.0, 1.0), "pomin silne": (1.0, 1.0, 0.0), "silne x1,5 slabe x0,5": (0.5, 1.0, 1.5),
      "slabe x1,5 silne x0,5": (1.5, 1.0, 0.5), "tylko srednie": (0.0, 1.0, 0.0)}
def wiersz(w, sx, los=100):
    TX["DEV"] = DEV0.assign(sx=sx)
    mm, _ = licz3(w, UB, **POZ0)
    d = dict(wariant=w, rocznie=mm["rocznie_proc"], spadek=mm["spadek_z_otwartymi"], ocena=mm["ocena"],
             **{f"r{y}": mm[f"r{y}"] for y in LATA}, ucz=round((mm["r2023"] + mm["r2024"]) / 2, 1), spr=round((mm["r2025"] + mm["r2026"]) / 2, 1))
    if los:
        rng = np.random.default_rng(19); L_ = []
        for i in range(los):
            mk = {k_: rng.random(len(v_)) >= 0.30 for k_, v_ in TX.items()}
            L_.append(licz3(w, UB, maska=mk, wycena=(i < 20), **POZ0)[0])
        L_ = pd.DataFrame(L_)
        d.update(los_p5=round(np.percentile(L_.rocznie_proc, 5), 1), los_med=round(L_.rocznie_proc.median(), 1),
                 spadek_med=round(L_.spadek_z_otwartymi.iloc[:20].median(), 1))
    return d
R = [wiersz("PRODUKCJA (DEV 60h + rotacja)", np.ones(len(DEV0)), los=0)]
print(f"\nprodukcja: {R[0]['rocznie']}% / {R[0]['spadek']}% (oczekiwane ~101,1 / -20,4)", flush=True)
for L, rg in RG.items():
    for nm, (a, b_, c_) in DZ.items():
        R.append(wiersz(f"{L}h | {nm}", mnoz(rg, a, b_, c_), los=0)); print(f"  {R[-1]['wariant']}: {R[-1]['rocznie']}% / {R[-1]['spadek']}%", flush=True)
D = pd.DataFrame(R); print("\n=== WSZYSTKIE (bez losowan) ==="); print(D.to_string(index=False), flush=True)
top = D.iloc[1:].sort_values("ucz", ascending=False).wariant.head(3).tolist()
print("\nnajlepsze na 2023-24:", top, flush=True)
R2 = [wiersz("PRODUKCJA (DEV 60h + rotacja)", np.ones(len(DEV0)))]
for w in top:
    L = int(w.split("h")[0]); a, b_, c_ = DZ[w.split("| ")[1]]
    R2.append(wiersz(w, mnoz(RG[L], a, b_, c_)))
    # kontrola: te same mnozniki rozdane losowo miedzy wejscia DEV
    sx = mnoz(RG[L], a, b_, c_); rng = np.random.default_rng(7); K = []
    for i in range(30):
        TX["DEV"] = DEV0.assign(sx=rng.permutation(sx)); K.append(licz3("k", UB, **POZ0)[0]["rocznie_proc"])
    R2[-1].update(kontr_med=round(float(np.median(K)), 1), bije_los=f"{sum(R2[-1]['rocznie'] > k for k in K)}/30")
    print(f"  {w} gotowe ({time.time()-T15:.0f}s)", flush=True)
print("\n=== NAJLEPSZE 3 Z ODPORNOSCIA I KONTROLA ==="); print(pd.DataFrame(R2).to_string(index=False), flush=True)
print(f"czas {time.time()-T15:.0f}s")
