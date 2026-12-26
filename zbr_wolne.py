#!/usr/bin/env python3
"""WOLNE PIENIADZE (2026-12-26, kierunek 3 "Po kolei"): ile salda ZBR lezy bezczynnie i czy da sie je uzyc BEZ dzwigni (suma pozycji <= saldo).
Baza = produkcja od 26.12: wierny DEV siatka x1 + cel +30%, reszta ZBR = produkcja (DEV pozycza wolne SNP+SHR).
Warianty: DEV pozycza takze z pozostalych koszykow; wiekszy udzial DEV (wieksza stawka i limit); wiekszy udzial SNP/KRH/TRD;
REZ (rezerwa) 0. Wybor na 2023-24, sprawdzenie 2025-26, odpornosc 100 losowan dla 3 najlepszych."""
import os, time
s1 = open("zbr_wyjscie.py").read()
exec(s1.split("R = []; T0 = None")[0].split("import os, time\n", 1)[1])
T95 = time.time()
d0, P = wariant("BAZA", TP=0.30); TX["DEV"] = P
print(f"baza: {d0['rocznie']}%/r spadek {d0['spadek']} (oczekiwane ~129,2 / -19,3); UB {UB}; POZ0 {POZ0}; REZ {REZ}", flush=True)
UB0 = dict(UB); POZ00 = dict(POZ0)

def bezczynnosc(W):
    ek = np.zeros(n + 2); np.add.at(ek, W.f.to_numpy().astype(int), W.wklad.to_numpy()); np.add.at(ek, W.ex.to_numpy().astype(int) + 1, -W.wklad.to_numpy())
    ek = np.cumsum(ek)[:n]
    zr_h = np.zeros(n + 2); np.add.at(zr_h, W.ex.to_numpy().astype(int) + 1, W.usd.to_numpy()); sal = START + np.cumsum(zr_h)[:n]
    u = np.clip(ek / np.maximum(sal, 1), 0, 2)[start:]; rk = pd.DatetimeIndex(idx[start:n]).year
    return {f"wolne_{y}": round(float(100 - 100 * u[rk == y].mean()), 1) for y in LATA} | {"wolne_sr": round(float(100 - 100 * u.mean()), 1),
            "czas_ponad_50proc_wolne": round(float((u < 0.5).mean() * 100), 1)}
def licz(w, ub=None, poz=None, rez=None, los=False):
    global REZ
    ub_ = dict(UB0); ub_.update(ub or {}); poz_ = dict(POZ00); poz_.update(poz or {}); r0 = REZ
    if rez is not None: REZ = rez
    mm, W = licz3(w, ub_, **poz_); d = metryki(w, mm, W, P); d.update(bezczynnosc(W))
    if los:
        rng = np.random.default_rng(19); L_ = []
        for i in range(100):
            mk = {k_: rng.random(len(v_)) >= 0.30 for k_, v_ in TX.items()}
            L_.append(licz3(w, ub_, maska=mk, wycena=(i < 20), **poz_)[0])
        L_ = pd.DataFrame(L_); d.update(los_p5=round(np.percentile(L_.rocznie_proc, 5), 1), los_med=round(L_.rocznie_proc.median(), 1),
                                        spadek_med=round(L_.spadek_z_otwartymi.iloc[:20].median(), 1))
    REZ = r0; return d
KOSZ = [k for k, v in UB0.items() if v > 0]
WAR = [("BAZA", {})]
WAR += [(f"DEV pozycza ze wszystkich ({'+'.join(k for k in KOSZ if k != 'DEV')})", dict(poz=dict(pozycz=tuple(k for k in KOSZ if k != "DEV"))))]
for x in (0.10, 0.20, 0.35, 0.50): WAR.append((f"DEV udzial +{x:.2f}", dict(ub={"DEV": UB0["DEV"] + x})))
for k in [k for k in ("SNP", "NOW", "KRH", "TRD") if k in UB0]:
    for x in (0.10, 0.20): WAR.append((f"{k} udzial +{x:.2f}", dict(ub={k: UB0[k] + x})))
WAR.append(("rezerwa 0", dict(rez=0.0)))
WAR.append(("DEV +0.20 i pozycza ze wszystkich", dict(ub={"DEV": UB0["DEV"] + 0.20}, poz=dict(pozycz=tuple(k for k in KOSZ if k != "DEV")))))
R = []
for w, kw in WAR:
    d = licz(w, **kw); R.append(d); print(f"  {w}: {d['rocznie']}%/r spadek {d['spadek']} wolne {d['wolne_sr']}% ({time.time()-T95:.0f}s)", flush=True)
D_ = pd.DataFrame(R)
kol_ = ["wariant", "rocznie", "spadek", "WR", "PF", "r2023", "r2024", "r2025", "r2026", "ucz", "spr", "wolne_sr", "wolne_2023", "wolne_2024", "wolne_2025", "wolne_2026", "czas_ponad_50proc_wolne"]
print("\n=== WOLNE PIENIADZE — warianty, posortowane wg 2023-24 ==="); print(D_.sort_values("ucz", ascending=False)[kol_].to_string(index=False), flush=True)
top = D_[D_.wariant != "BAZA"].sort_values("ucz", ascending=False).head(3).wariant.tolist()
R2 = [licz("BAZA", los=True)] + [licz(w, los=True, **dict(WAR)[w]) for w in top]
print("\n=== ODPORNOSC (100 losowan bez 30% wejsc) ==="); print(pd.DataFrame(R2)[["wariant", "rocznie", "spadek", "r2025", "r2026", "ucz", "spr", "los_p5", "los_med", "spadek_med"]].to_string(index=False))
print(f"czas {time.time()-T95:.0f}s")
