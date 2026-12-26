#!/usr/bin/env python3
"""WYJSCIE TP — sprawdzenie (2026-12-26): realizacja zysku przy +X% od 1. nogi (reszta: 60 h jak dzis). Kandydat z zbr_wyjscie (TP +30%:
129%/r -19,3% vs baza 117 -21,9; ale 2025 61 vs 148). TP 20/25/30/40/50/75 + TP30 z czasem 48/96 h. Odpornosc 100 losowan,
bez tych samych 10 / 30 najwiekszych wejsc bazy (te same monety i godziny), lata i polrocza."""
import os, time
s1 = open("zbr_wyjscie.py").read()
exec(s1.split("R = []; T0 = None")[0].split("import os, time\n", 1)[1])
T70 = time.time()
d0, P0 = wariant("BAZA 60 h"); r0 = P0.r1.to_numpy()
top = np.argsort(-np.where(np.isfinite(r0), r0, -1e9))
TOP = {N: set(zip(P0.j.to_numpy()[top[:N]], P0.f.to_numpy()[top[:N]])) for N in (10, 30)}
R = []
for w, kw in [("BAZA 60 h", {})] + [(f"TP +{x}%", dict(TP=x / 100)) for x in (20, 25, 30, 40, 50, 75)] + \
             [("TP +30%, 48 h", dict(TP=0.30, H=48)), ("TP +30%, 96 h", dict(TP=0.30, H=96))]:
    d, P = wariant(w, **kw); d.update(odp(w))
    for N, S in TOP.items():
        mk = {k_: np.ones(len(v_), bool) for k_, v_ in TX.items()}
        mk["DEV"] = np.array([(a, b) not in S for a, b in zip(P.j.to_numpy(), P.f.to_numpy())])
        mm, W = licz3(w, UB, maska=mk, **POZ0); d[f"bez{N}"] = mm["rocznie_proc"]; d[f"bez{N}_sp"] = mm["spadek_z_otwartymi"]
    mm, W = licz3(w, UB, **POZ0); Wd = W[W.zr == "DEV"]
    hp = pd.to_datetime(np.asarray(idx)[np.minimum(Wd.ex.to_numpy().astype(int), n - 1)])
    s = pd.Series(Wd.usd.to_numpy(), index=[f"{y}H{1 if mo <= 6 else 2}" for y, mo in zip(hp.year, hp.month)]).groupby(level=0).sum()
    d["DEV_usd_polrocza"] = " ".join(f"{k}:{v:+.0f}" for k, v in s.items())
    R.append(d); print(f"  {w} ({time.time()-T70:.0f}s)", flush=True)
D_ = pd.DataFrame(R)
print(D_[["wariant", "rocznie", "spadek", "WR", "PF", "DEV_r1_sr", "r2023", "r2024", "r2025", "r2026", "ucz", "spr", "los_p5", "los_med", "spadek_med",
          "bez10", "bez10_sp", "bez30", "bez30_sp"]].to_string(index=False))
print(D_[["wariant", "DEV_usd_polrocza"]].to_string(index=False))
print(f"czas {time.time()-T70:.0f}s")
