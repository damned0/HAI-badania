#!/usr/bin/env python3
"""WYJŚCIE LIMITEM — lustro wejścia. Sell limit NAD ceną zamiast zegara 24h."""
import sys
import numpy as np
import pandas as pd

HZ = 24; WAZNE = 24; GLEBOKOSC = 2.0; K = 3; PROG_ATR = 0.40
KOSZT_ZEGAR = 0.0885; KOSZT_LIMIT = 0.0400

def wskazniki(g):
    g = g.sort_values("timestamp")
    H, L, C, V = g.high, g.low, g.close, g.volume
    atr = (H.rolling(14).max() - L.rolling(14).min())
    sr = C.rolling(20).mean(); od = C.rolling(20).std()
    bbw = (4 * od) / sr * 100
    bmed = bbw.rolling(720, min_periods=240).median()
    tk = (H.rolling(9).max() + L.rolling(9).min()) / 2
    kj = (H.rolling(26).max() + L.rolling(26).min()) / 2
    sa = ((tk + kj) / 2).shift(26); sb = ((H.rolling(52).max() + L.rolling(52).min()) / 2).shift(26)
    kud = pd.concat([sa, sb], axis=1).min(axis=1)
    d = C.diff(); zy = d.clip(lower=0).rolling(14).mean(); stl = (-d.clip(upper=0)).rolling(14).mean()
    rsi = 100 - 100 / (1 + zy / stl.replace(0, np.nan))
    vz = (V - V.rolling(168).mean()) / V.rolling(168).std()
    mn24 = L.rolling(24).min().shift(1)
    swd = ((L < mn24) & (C > mn24)).rolling(3, min_periods=1).max().shift(1).fillna(0) > 0
    poz4 = ((rsi < 40).astype(int) + (C < kud).astype(int) + (tk <= kj).astype(int) + (vz > 1.0).astype(int))
    return pd.DataFrame({"timestamp": g.timestamp.values, "close": C.values,
                         "high": H.values, "low": L.values, "atr": atr.values,
                         "atrp": (atr / C * 100).values, "baz": (bbw > bmed) & (poz4 >= 2),
                         "zm": swd.values})

def main():
    plik = sys.argv[1] if len(sys.argv) > 1 else "swiece_pelne.parquet"
    D = pd.read_parquet(plik); D["timestamp"] = pd.to_datetime(D.timestamp)
    grana = D.groupby("sym")["grana"].first()
    W = [wskazniki(g).assign(sym=s) for s, g in D.groupby("sym", sort=True)]
    W = pd.concat(W, ignore_index=True)
    ts = sorted(W.timestamp.unique())
    CE = W.pivot(index="timestamp", columns="sym", values="close").reindex(ts)
    HI = W.pivot(index="timestamp", columns="sym", values="high").reindex(ts)
    LO = W.pivot(index="timestamp", columns="sym", values="low").reindex(ts)
    AT = W.pivot(index="timestamp", columns="sym", values="atr").reindex(ts)
    AP = W.pivot(index="timestamp", columns="sym", values="atrp").reindex(ts)
    BZ = W.pivot(index="timestamp", columns="sym", values="baz").reindex(ts).fillna(False)
    ZM = W.pivot(index="timestamp", columns="sym", values="zm").reindex(ts).fillna(False)
    syms = CE.columns.to_list(); nt = len(ts)
    C = CE.to_numpy(); H = HI.to_numpy(); Lm = LO.to_numpy(); At = AT.to_numpy(); Ap = AP.to_numpy()
    Bz = BZ.to_numpy(); Zm = ZM.to_numpy()
    years = np.array([t.year for t in ts])
    is_grana = np.array([bool(grana.get(s, False)) for s in syms])
    print(f"monet {len(syms)} | {nt:,} godzin | {ts[0]:%Y-%m-%d}..{ts[-1]:%Y-%m-%d}", flush=True)

    rA = pd.DataFrame(Ap).rank(axis=1, pct=True).to_numpy()
    sel = (Bz & Zm) & (rA >= PROG_ATR) & is_grana[None, :]
    we, L, A, sc = [], [], [], []
    for t in range(nt - WAZNE - HZ - 1):
        cols = np.where(sel[t])[0]
        if len(cols) == 0: continue
        order = cols[np.argsort(-Ap[t, cols])][:K]
        lim = C[t, order] - GLEBOKOSC * At[t, order]
        wa = np.isfinite(lim) & (lim > 0); order, lim = order[wa], lim[wa]
        if len(order) == 0: continue
        fk = np.full(len(order), -1); filled = np.zeros(len(order), bool)
        for k in range(1, WAZNE + 1):
            m = ~filled & (Lm[t + k, order] <= lim); fk[m] = k; filled[m] = True
        if not filled.any(): continue
        fi = t + fk[filled]
        oc, lc = order[filled], lim[filled]
        for i in range(len(fi)):
            we.append(fi[i]); L.append(lc[i]); A.append(At[t, oc[i]]); sc.append(oc[i])
    we = np.array(we); L = np.array(L); A = np.array(A); sc = np.array(sc)
    wy = we + HZ
    print(f"wypełnień (F+S, 98 granych): {len(we)}", flush=True)

    base = (C[wy, sc] / L - 1) * 100 - KOSZT_ZEGAR
    print("\n" + "="*90)
    print("WYJŚCIE LIMITEM vs ZEGAR 24h (F+S, 98 granych)")
    print("="*90)
    def lata(x): return "  ".join(f"{y}:{x[years[we]==y].mean():+.2f}" for y in sorted(set(years[we])))
    print(f"  {'wyjście':<22} {'sr/tx':>9} {'med':>9} {'WR':>6} {'wyp. limitu':>12} {'po latach':>40}")
    print(f"  {'zegar 24h (dziś)':<22} {base.mean():>+8.3f}% {np.median(base):>+8.3f}% "
          f"{(base>0).mean()*100:>5.1f}% {'—':>12} {lata(base)}")
    for X in [0.5, 1.0, 1.5, 2.0, 3.0]:
        sell = L + X * A
        hit = np.zeros(len(we), bool)
        for k in range(1, HZ + 1):
            hit |= (H[np.minimum(we + k, nt - 1), sc] >= sell)
        ret = np.where(hit, X * A / L * 100, (C[wy, sc] / L - 1) * 100)
        net = ret - np.where(hit, KOSZT_LIMIT, KOSZT_ZEGAR)
        print(f"  {'sell limit '+str(X)+'x':<22} {net.mean():>+8.3f}% {np.median(net):>+8.3f}% "
              f"{(net>0).mean()*100:>5.1f}% {hit.mean()*100:>11.1f}% {lata(net)}")
    print("\n  koszt: zegar maker+taker 0,0885% | limit maker+maker 0,04%")

if __name__ == "__main__":
    main()
