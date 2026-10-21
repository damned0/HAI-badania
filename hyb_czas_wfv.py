#!/usr/bin/env python3
"""HYBRYDA: WYJSCIE PO CZASIE ZAMIAST CELU/STOPU (2026-10-21, "Policz ... WR gdyby je czasowo 6h 12h 24h 48h" + "zaloz wejscia
limitem" -> "Tak zrob znowu warianty 6h 12h 24h").

Sygnaly: obecna hybryda z WFV 12 x 45 d (sygnaly_LXCpERH_srednia.parquet, poza proba, 61 monet, 2025-02..2026-08, tylko LONG).
Swiece 1h (swiece_pelne.parquet). Rozstep = srednia (high-low) z 14 h. Koszt 0,0885% na transakcje, bez fundingu.
Wejscia: RYNKOWO = zamkniecie swiecy sygnalu; LIMIT = 1,0 rozstepu pod nim, wazny 1 h (model C jak wfv_hybryda_limit).
Wyjscia: cel/stop 1,5 rozstepu, max 6 h (dzis; stop pierwszy w tej samej swiecy) | tylko czas 6 / 12 / 24 / 48 h.
KONTROLA: te same godziny, losowe monety z tej godziny, te same zasady (20 losowan).
"""
import os
import numpy as np, pandas as pd
TU = os.path.dirname(os.path.abspath(__file__))
KOSZT = 0.0885
B = pd.read_parquet(os.path.join(TU, "sygnaly_LXCpERH_srednia.parquet")); B["_t"] = pd.to_datetime(B._t)
S = pd.read_parquet(os.path.join(TU, "swiece_pelne.parquet")); S["timestamp"] = pd.to_datetime(S.timestamp)
S = S[S.sym.isin(B.symbol.unique())]
idx = pd.DatetimeIndex(sorted(S.timestamp.unique())); kol = sorted(S.sym.unique()); J = {s: j for j, s in enumerate(kol)}
P = lambda k: S.pivot(index="timestamp", columns="sym", values=k).reindex(index=idx, columns=kol).to_numpy()
h, l, c = P("high"), P("low"), P("close"); n = len(idx)
ro = pd.DataFrame(h - l).rolling(14, min_periods=10).mean().to_numpy()
lim = c - ro
ost = np.maximum(0.0005, 0.01 * (ro / c) / 0.16)
H_ = (6, 12, 24, 48)


def transakcje(t, j):
    """wszystkie warianty dla sygnalu (t = wiersz swiecy sygnalu, j = moneta); None gdy brak danych"""
    if not (np.isfinite(ro[t, j]) and ro[t, j] > 0 and np.isfinite(c[t, j])) or t + 1 + max(H_) >= n: return None
    o = {}
    e = c[t, j]; tp, sl = e + 1.5 * ro[t, j], e - 1.5 * ro[t, j]; wy = None
    for k in range(1, 7):
        if l[t + k, j] <= sl: wy = sl; break
        if h[t + k, j] >= tp: wy = tp; break
    o["R_tpsl"] = ((wy if wy is not None else c[t + 6, j]) / e - 1) * 100 - KOSZT
    for H in H_: o[f"R_{H}"] = (c[t + H, j] / e - 1) * 100 - KOSZT
    f = t + 1
    o["wyp"] = bool(l[f, j] <= lim[t, j] * (1 - ost[t, j]))
    if o["wyp"]:
        L = lim[t, j]; tp, sl = L + 1.5 * ro[t, j], L - 1.5 * ro[t, j]; wy = None
        if l[f, j] <= sl: wy = sl
        else:
            for k in range(1, 7):
                if l[f + k, j] <= sl: wy = sl; break
                if h[f + k, j] >= tp: wy = tp; break
        o["L_tpsl"] = ((wy if wy is not None else c[f + 6, j]) / L - 1) * 100 - KOSZT
        for H in H_: o[f"L_{H}"] = (c[f + H, j] / L - 1) * 100 - KOSZT
    return o


ti = idx.get_indexer(B._t); rows = []
for (t, s, ok) in zip(ti, B.symbol, B.okno):
    if t < 0 or s not in J: continue
    o = transakcje(t, J[s])
    if o: o.update(t=t, okno=ok, rok=idx[t].year); rows.append(o)
X = pd.DataFrame(rows)
# kontrola: te same godziny, losowa moneta z danymi
rng = np.random.default_rng(11); LOS = []
for d in range(20):
    rr = []
    for t in X.t:
        dost = np.flatnonzero(np.isfinite(ro[t]) & np.isfinite(c[t]))
        o = transakcje(t, int(rng.choice(dost)))
        if o: rr.append(o)
    LOS.append(pd.DataFrame(rr))
pol = X.t.median()
print(f"=== HYBRYDA, wyjscie po czasie: sygnalow {len(X)} (z {len(B)}), {idx[X.t.min()]:%Y-%m-%d}..{idx[X.t.max()]:%Y-%m-%d}, "
      f"limit wypelniony {X.wyp.mean():.0%}")
print("wariant | n | WR | sr. % | suma % | 1. polowa sr. | 2. polowa sr. | okna 45 d na plusie | najgorsze okno suma | KONTROLA losowa: WR / sr. % | bije losowe")
for pre, nz in (("R", "RYNKOWO"), ("L", "LIMIT 1,0/1 h")):
    for w in ["tpsl"] + [str(H) for H in H_]:
        k = f"{pre}_{w}"; v = X[k].dropna(); x = X[X[k].notna()]
        ok = x.groupby("okno")[k].sum()
        lw = [lo[k].dropna() for lo in LOS if k in lo]
        lwr = np.mean([(a > 0).mean() for a in lw]); lsr = np.mean([a.mean() for a in lw])
        bije = sum(v.mean() > a.mean() for a in lw)
        print(f"  {nz:<14} {'cel/stop 1,5 / 6 h' if w == 'tpsl' else 'czas ' + w + ' h':<18} | {len(v):5d} | {(v > 0).mean():5.1%} | {v.mean():+5.2f} | "
              f"{v.sum():+7.0f} | {x[x.t < pol][k].mean():+5.2f} | {x[x.t >= pol][k].mean():+5.2f} | {(ok > 0).sum():2d}/{len(ok)} | {ok.min():+6.0f} | "
              f"{lwr:5.1%} / {lsr:+5.2f} | {bije}/20", flush=True)
