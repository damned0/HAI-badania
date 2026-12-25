#!/usr/bin/env python3
"""KNOTY K1 sprawdzenie (2026-12-25, "Tak policz"): regula z KNOTY-02 'DEV nie wchodzi, gdy w 24 h przed wypelnieniem zaden dolny knot
nie siegnal progu (p20 z 2023-24, ~0,74 ATR)'. Wykonalnosc: swieca f-1 zamknieta -> ZBR zdejmuje lezace zlecenie przed godzina f.
Sprawdzane na: A test DEV (siatka x1 jak dotad) i D1 wierny DEV 'tylko siatka x1' (proponowana zmiana ustawien).
Odpornosc: progi p10/p20/p30, 100 losowan bez 30% wejsc, kontrola (tyle samo wejsc DEV usunietych losowo, 50x),
bez N najwiekszych transakcji DEV (N=10/30/100), lata i polrocza."""
import os, time
s0 = open("zbr_dev_wierny.py").read()
exec(s0.split("uni_sr = ")[0].split("import os, time\n", 1)[1])
s1 = open("zbr_knoty01.py").read()
exec(s1.split("# ---------- cechy knotow")[1].split("jb = ")[0].split("\n", 1)[1])
T40 = time.time()

def lwa24(P):
    return cechy_w(P.j.to_numpy().astype(int), np.maximum(P.f.to_numpy().astype(int) - 1, 0))["LWA24"]
def rok(P): return pd.to_datetime(np.asarray(idx)[P.f.to_numpy().astype(int)]).year.to_numpy()
def pol(P):
    t = pd.to_datetime(np.asarray(idx)[P.f.to_numpy().astype(int)]); return np.array([f"{y}H{1 if mo <= 6 else 2}" for y, mo in zip(t.year, t.month)])
def portfel(w, mk_dev, los=0, kontr=0, seed=19):
    mk = {k_: np.ones(len(v_), bool) for k_, v_ in TX.items()}; mk["DEV"] = mk_dev
    mm, W = licz3(w, UB, maska=mk, **POZ0); d = metryki(w, mm, W, TX["DEV"][mk_dev]); d["usun"] = int((~mk_dev).sum())
    Wd = W[W.zr == "DEV"]
    if len(Wd):
        hp = pd.to_datetime(np.asarray(idx)[np.minimum(Wd.ex.to_numpy().astype(int), n - 1)])
        s = pd.Series(Wd.usd.to_numpy(), index=[f"{y}H{1 if mo <= 6 else 2}" for y, mo in zip(hp.year, hp.month)]).groupby(level=0).sum()
        d["DEV_usd_polrocza"] = " ".join(f"{k}:{v:+.0f}" for k, v in s.items())
    if los:
        rng = np.random.default_rng(seed); L_ = []
        for i in range(los):
            m2 = {k_: (rng.random(len(v_)) >= 0.30) & mk[k_] for k_, v_ in TX.items()}
            L_.append(licz3(w, UB, maska=m2, wycena=(i < 20), **POZ0)[0])
        L_ = pd.DataFrame(L_); d.update(los_p5=round(np.percentile(L_.rocznie_proc, 5), 1), los_med=round(L_.rocznie_proc.median(), 1))
    if kontr:
        rng = np.random.default_rng(7); K = []
        for i in range(kontr):
            m2 = dict(mk); m2["DEV"] = rng.permutation(mk_dev); K.append(licz3("k", UB, maska=m2, **POZ0)[0]["rocznie_proc"])
        d.update(kontr_med=round(float(np.median(K)), 1), kontr_p95=round(float(np.percentile(K, 95)), 1), bije_los=f"{sum(d['rocznie'] > x for x in K)}/{kontr}")
    return d

TX0 = TX["DEV"]; OUT = []
for nazwa, P in (("A test DEV", TX0), ("D1 wierny siatka x1", dev_wierny(sygnal=False, sk=1.0))):
    TX["DEV"] = P; x = lwa24(P); rk = rok(P); r = P.r1.to_numpy(); ucz = rk <= 2024
    g = {q: float(np.percentile(x[ucz & np.isfinite(x)], q)) for q in (10, 20, 30)}
    print(f"\n##### {nazwa}: {len(P)} wejsc DEV, progi LWA24 {({k: round(v, 3) for k, v in g.items()})} ({time.time()-T40:.0f}s)", flush=True)
    print("srednie wejscie % (noga 1) i trafnosc, ponizej / powyzej progu p20, po latach:")
    for y in sorted(set(rk)):
        a = r[(rk == y) & (x < g[20])]; b = r[(rk == y) & ~(x < g[20])]
        print(f"  {y}: ponizej {len(a):4d} {a.mean():+6.2f}% WR {(a>0).mean()*100:3.0f}% med {np.median(a):+5.2f} | powyzej {len(b):4d} {b.mean():+6.2f}% WR {(b>0).mean()*100:3.0f}% med {np.median(b):+5.2f}")
    PEL = np.ones(len(P), bool); R = [portfel(f"{nazwa} | baza", PEL, los=100)]
    for q in (10, 20, 30):
        mk = ~(np.isfinite(x) & (x < g[q]))
        R.append(portfel(f"{nazwa} | K1 p{q}", mk, los=(100 if q == 20 else 0), kontr=(50 if q == 20 else 0)))
        print(f"  p{q} ({time.time()-T40:.0f}s)", flush=True)
    rr = np.where(np.isfinite(r), r, -1e9); kol_ = np.argsort(-rr)
    for N in (10, 30, 100):
        top = np.zeros(len(P), bool); top[kol_[:N]] = True
        R.append(portfel(f"{nazwa} | baza bez {N} najwiekszych", ~top))
        R.append(portfel(f"{nazwa} | K1 p20 bez {N} najwiekszych", ~top & ~(np.isfinite(x) & (x < g[20]))))
        print(f"  top{N}: z nich ponizej progu {int((top & (x < g[20])).sum())}", flush=True)
    D_ = pd.DataFrame(R); OUT.append(D_)
    print(D_[[c_ for c_ in ["wariant", "usun", "rocznie", "spadek", "TxPD", "WR", "PF", "DEV_WR", "DEV_sr", "r2023", "r2024", "r2025", "r2026",
                            "los_p5", "los_med", "kontr_med", "kontr_p95", "bije_los"] if c_ in D_]].to_string(index=False))
    print(D_[["wariant", "DEV_usd_polrocza"]].to_string(index=False), flush=True)
TX["DEV"] = TX0
pd.concat(OUT).to_csv("zbr_knoty_k1.csv", index=False); print(f"czas {time.time()-T40:.0f}s")
