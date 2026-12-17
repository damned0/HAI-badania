#!/usr/bin/env python3
"""ODPORNOSC WYJSCIA NA ODBICIU ALTOW (2026-12-17). Short wdrozony (cel -5%, 168 h). Wyjscie gdy indeks altow
wzrosnie o X% od najnizszego punktu od wejscia; wyjscie po otwarciu nastepnej godziny (realnie).
Testy: sasiednie progi, rok po roku, kwartaly, 200 losowan (30% sygnalow pominietych + koszt x1,5), opoznienie 1-3 h."""
import os, numpy as np, pandas as pd
exec(open("odbicie.py").read().split("# ---- 1) mediana ruchu")[0])
dni = (idx[-1] - idx[start]).days
def wyjscie(Q, X, opozn=0):
    if X is None: return Q
    out = []
    for rw in Q.itertuples(index=False):
        d = rw._asdict(); f, ex, j, t = d["f"], d["ex"], d["j"], d["t"]
        seg = ind[f:ex + 1]; lo = np.minimum.accumulate(np.concatenate([[ind[t]], seg]))[1:]
        sig = seg >= lo * (1 + X / 100)
        if sig.any():
            q = int(np.argmax(sig)); e2 = f + q + 1 + opozn          # sygnal na zamknieciu godziny -> wyjscie na otwarciu kolejnej
            if e2 <= ex and np.isfinite(o[e2, j]):
                e = o[f, j] * 0.999
                d["r"] = (e / o[e2, j] - 1) * 100 - KOSZT + float(FRc[e2, j] - FRc[f, j]) * 100; d["ex"] = e2
        out.append(d)
    return pd.DataFrame(out)
def miary(Q, koszt_dod=0.0):
    Q = Q.sort_values("f").reset_index(drop=True); Q = Q.assign(r=Q.r - koszt_dod)
    sal, mdd, wz, lata = portfel(Q); W = Q[wz]; r = W.r.to_numpy()
    ev = sorted(zip(W.ex, 200 * r / 100)); eq = 1000 + np.cumsum([x for _, x in ev]); e0 = np.concatenate([[1000], eq])
    dd = (e0 / np.maximum.accumulate(e0) - 1).min() * 100
    kw = pd.Series(200 * r / 100, index=idx[W.f.to_numpy()]).groupby(pd.Grouper(freq="QE")).sum()
    return dict(tx=len(W), WR=100 * (r > 0).mean(), sr=r.mean(), PF=r[r > 0].sum() / max(-r[r < 0].sum(), 1e-9), najg=r.min(),
                rocznie=(sal / 1000 - 1) * 100 / lat, spadek=dd, **{f"p{y}": lata.get(y, 0) / 10 for y in (2023, 2024, 2025, 2026)}), kw
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 500); pd.set_option("display.max_columns", 40)
PROGI = (None, 4, 5, 6, 7, 8, 9, 10, 11, 12, 14, 16, 20)
WAR = {X: wyjscie(P, X) for X in PROGI}
print("\n=== 1) SASIEDNIE PROGI (wyjscie na otwarciu nastepnej godziny) ===", flush=True)
rows, KW = [], {}
for X, Q in WAR.items():
    mm, kw = miary(Q); rows.append(dict(prog="brak" if X is None else f"+{X}%", **mm)); KW[X] = kw
print(pd.DataFrame(rows).round(1).to_string(index=False))
print("\n=== 2) KWARTALY: wynik $ (stawka 200) — brak vs +8 vs +12; ile kwartalow lepszych ===")
K = pd.DataFrame({"brak": KW[None], "+8%": KW[8], "+12%": KW[12]}).fillna(0).round(0)
print(K.to_string())
for X in (6, 8, 10, 12, 14):
    d = (KW[X].reindex(K.index).fillna(0) - KW[None].reindex(K.index).fillna(0))
    print(f"+{X}%: lepszy w {(d>0).sum()}/{len(d)} kwartalach, gorszy w {(d<0).sum()}, suma roznic {d.sum():+.0f} $")
print("\n=== 3) OPOZNIENIE WYJSCIA (sygnal widac pozniej) ===")
for X in (8, 12):
    for op in (0, 1, 2, 3):
        mm, _ = miary(wyjscie(P, X, op)); print(f"+{X}% opoznienie {op} h: rocznie {mm['rocznie']:+.1f}%  spadek {mm['spadek']:.1f}%  WR {mm['WR']:.1f}")
print("\n=== 4) 200 LOSOWAN: pominiete 30% sygnalow + koszt +0,1% ===", flush=True)
rng = np.random.default_rng(7); wyn = {X: [] for X in (None, 6, 8, 10, 12)}
for it in range(200):
    keep = rng.random(len(P)) >= 0.30
    for X in wyn:
        mm, _ = miary(WAR[X][keep], 0.1); wyn[X].append((mm["rocznie"], mm["spadek"], min(mm[f"p{y}"] for y in (2023, 2024, 2025, 2026))))
B = np.array(wyn[None])
for X in (6, 8, 10, 12):
    A = np.array(wyn[X])
    print(f"+{X}%: zysk lepszy w {100*(A[:,0]>B[:,0]).mean():.0f}% losowan (mediana roznicy {np.median(A[:,0]-B[:,0]):+.1f} pkt), "
          f"spadek mniejszy w {100*(A[:,1]>B[:,1]).mean():.0f}% (mediana {np.median(A[:,1]-B[:,1]):+.1f} pkt), "
          f"najgorszy rok lepszy w {100*(A[:,2]>B[:,2]).mean():.0f}%, rok na minusie: {100*(A[:,2]<0).mean():.0f}% losowan (bez zmian {100*(B[:,2]<0).mean():.0f}%)")
print("\n=== 5) ILE TRANSAKCJI TNIE I CO BY Z NIMI BYLO ===")
for X in (8, 12):
    Q = WAR[X]; zm = Q.r.to_numpy() != P.r.to_numpy()
    print(f"+{X}%: ucietych {zm.sum()} z {len(P)} ({100*zm.mean():.1f}%); bez ciecia srednio {P.r[zm].mean():+.1f}% (doszly do celu {100*P.traf[zm].mean():.0f}%), po cieciu {Q.r[zm].mean():+.1f}%")
