#!/usr/bin/env python3
"""DOKTRYNA ATR — WALK-FORWARD. F (EPV) i F+S (DEV), limit 2x rozstęp, 24 h,
ranking top-K=3 ATR%, koszt 0,0885%. Wektorowo, 133 i 98 granych. Bez treningu
=> brak lookahead; okna 45d i lata = sprawdzenie stabilności, nie OOS treningu."""
import sys
import numpy as np
import pandas as pd

HZ = 24; WAZNE = 24; GLEBOKOSC = 2.0; K = 3; PROG_ATR = 0.40; KOSZT = 0.0885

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
    ts = sorted(W.timestamp.unique()); ti = {t: i for i, t in enumerate(ts)}
    CE = W.pivot(index="timestamp", columns="sym", values="close").reindex(ts)
    LO = W.pivot(index="timestamp", columns="sym", values="low").reindex(ts)
    AT = W.pivot(index="timestamp", columns="sym", values="atr").reindex(ts)
    AP = W.pivot(index="timestamp", columns="sym", values="atrp").reindex(ts)
    BZ = W.pivot(index="timestamp", columns="sym", values="baz").reindex(ts).fillna(False)
    ZM = W.pivot(index="timestamp", columns="sym", values="zm").reindex(ts).fillna(False)
    syms = CE.columns.to_list(); ns = len(syms); nt = len(ts)
    C = CE.to_numpy(); Lm = LO.to_numpy(); At = AT.to_numpy(); Ap = AP.to_numpy()
    Bz = BZ.to_numpy(); Zm = ZM.to_numpy()
    years = np.array([t.year for t in ts])
    is_grana = np.array([bool(grana.get(s, False)) for s in syms])
    print(f"monet {ns} | {nt:,} godzin | {ts[0]:%Y-%m-%d}..{ts[-1]:%Y-%m-%d}", flush=True)

    def przebieg(nazwa, syg, universe, umask):
        rA = pd.DataFrame(Ap).rank(axis=1, pct=True).to_numpy()
        sel = syg & (rA >= PROG_ATR) & umask[None, :]
        fills = []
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
            we = t + fk[filled]; wy = we + HZ
            ret = (C[wy, order[filled]] / lim[filled] - 1) * 100
            fills.extend((we[i], ret[i]) for i in range(len(we)))
        if not fills: return
        F = pd.DataFrame(fills, columns=["t", "ret"]); F["net"] = F.ret - KOSZT
        F["y"] = [years[i] for i in F.t]
        net = F.net; n = len(F)
        ok45 = F.assign(o=F.t // 45).groupby("o").net.sum()
        print(f"\n=== {nazwa} [{universe}] | wypełnień {n} ===", flush=True)
        print(f"  NETTO (suma %) {net.sum():+.1f} | sr/tx {net.mean():+.3f}% | "
              f"WR {(net>0).mean()*100:.1f}% | med {net.median():+.3f}%", flush=True)
        print("  po latach: " + "  ".join(
            f"{y}: {net[F.y==y].sum():+.0f}% (n={(F.y==y).sum()})" for y in sorted(F.y.unique())), flush=True)
        print(f"  okna 45d: {int((ok45>0).sum())}/{len(ok45)} dodatnich, najgorsze {ok45.min():+.1f}%", flush=True)

    przebieg("F+S (DEV)", (Bz & Zm).astype(bool), "133", np.ones(ns, bool))
    przebieg("F   (EPV)", Bz.astype(bool), "133", np.ones(ns, bool))
    przebieg("F+S (DEV)", (Bz & Zm).astype(bool), "98 GRANYCH", is_grana)
    przebieg("F   (EPV)", Bz.astype(bool), "98 GRANYCH", is_grana)

if __name__ == "__main__":
    main()
