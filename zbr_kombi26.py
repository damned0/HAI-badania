#!/usr/bin/env python3
"""KOMBI26 (2026-12-26; zbr_kombi.py to INNY, starszy plik z lancucha zbr_sila — nie nadpisywac): sprawdzenie POLACZONEJ produkcji od 26.12 — wierny DEV siatka x1 + cel +30% + koszyk DEV 0,55 (ZBR_GL_PLUS=0,20).
Sasiedzi (GL +0,10/+0,15/+0,25/+0,35, cel 25/35/50%), odpornosc 100 losowan, bez tych samych 10/30 najwiekszych wejsc, polrocza."""
import os, time
s1 = open("zbr_wyjscie.py").read()
exec(s1.split("R = []; T0 = None")[0].split("import os, time\n", 1)[1])
T99 = time.time(); UB0 = dict(UB)
def licz(w, gl, tp):
    d, P = wariant(w, TP=tp); TX["DEV"] = P; ub = dict(UB0); ub["DEV"] = UB0["DEV"] + gl
    mm, W = licz3(w, ub, **POZ0); d = metryki(w, mm, W, P)
    r0 = P.r1.to_numpy(); top = np.argsort(-np.where(np.isfinite(r0), r0, -1e9))
    for N in (10, 30):
        S = set(zip(P.j.to_numpy()[top[:N]], P.f.to_numpy()[top[:N]]))
        mk = {k_: np.ones(len(v_), bool) for k_, v_ in TX.items()}; mk["DEV"] = np.array([(a, b) not in S for a, b in zip(P.j, P.f)])
        m2, _ = licz3(w, ub, maska=mk, **POZ0); d[f"bez{N}"] = m2["rocznie_proc"]; d[f"bez{N}_sp"] = m2["spadek_z_otwartymi"]
    rng = np.random.default_rng(19); L_ = []
    for i in range(100):
        mk = {k_: rng.random(len(v_)) >= 0.30 for k_, v_ in TX.items()}
        L_.append(licz3(w, ub, maska=mk, wycena=(i < 20), **POZ0)[0])
    L_ = pd.DataFrame(L_); d.update(los_p5=round(np.percentile(L_.rocznie_proc, 5), 1), los_med=round(L_.rocznie_proc.median(), 1),
                                    los_spadek_med=round(L_.spadek_z_otwartymi.iloc[:20].median(), 1), los_lat_minus=int((L_[[f"r{y}" for y in LATA]] < 0).to_numpy().sum()))
    Wd = W[W.zr == "DEV"]; hp = pd.to_datetime(np.asarray(idx)[np.minimum(Wd.ex.to_numpy().astype(int), n - 1)])
    s = pd.Series(Wd.usd.to_numpy(), index=[f"{y}H{1 if mo <= 6 else 2}" for y, mo in zip(hp.year, hp.month)]).groupby(level=0).sum()
    d["DEV_usd_polrocza"] = " ".join(f"{k}:{v:+.0f}" for k, v in s.items())
    zr_h = np.zeros(n + 2); np.add.at(zr_h, W.ex.to_numpy().astype(int) + 1, W.usd.to_numpy()); sal = START + np.cumsum(zr_h)[:n]
    ms = pd.Series(sal[start:], index=pd.DatetimeIndex(idx[start:n])).resample("ME").last(); mz = ms.pct_change().dropna() * 100
    d["mies_najgorszy"] = round(float(mz.min()), 1); d["mies_minus"] = int((mz < 0).sum()); d["mies"] = len(mz)
    print(f"  {w} ({time.time()-T99:.0f}s)", flush=True); return d
R = [licz("stara (cel 30, GL +0)", 0.0, 0.30), licz("PRODUKCJA 26.12 (cel 30, GL +0,20)", 0.20, 0.30)]
for gl in (0.10, 0.15, 0.25, 0.35): R.append(licz(f"cel 30, GL +{gl:.2f}", gl, 0.30))
for tp in (0.25, 0.35, 0.50): R.append(licz(f"cel {int(tp*100)}, GL +0,20", 0.20, tp))
D_ = pd.DataFrame(R)
print(D_[["wariant", "rocznie", "spadek", "WR", "PF", "r2023", "r2024", "r2025", "r2026", "los_p5", "los_med", "los_spadek_med", "los_lat_minus", "bez10", "bez30", "bez30_sp", "mies_najgorszy", "mies_minus", "mies"]].to_string(index=False))
print(D_[["wariant", "DEV_usd_polrocza"]].to_string(index=False)); print(f"czas {time.time()-T99:.0f}s")
