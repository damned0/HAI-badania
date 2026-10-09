#!/usr/bin/env python3
"""DOKTRYNA + KAPITULACJA — WFV. F+S vs F+S z filtrem wolumenu swiecy wypelnienia.

Kapitalacja (z > 1,0 wobec 168h na swiecy PIERWSZEGO dotkniecia) — zmierzone
09.10 jako jedyna zmiana podnoszaca i WR i sr/tx bez scinania ogona. Tu pelny
walk-forward: sr/tx, WR, mediana, po latach i okna 45d, dla bazowej i z filtrem.
"""
import sys
import numpy as np
import pandas as pd

HZ = 24; WAZNE = 24; GLEBOKOSC = 2.0; K = 3; PROG_ATR = 0.40; KOSZT = 0.0885
KAP_Z = 1.0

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
                         "zm": swd.values, "vol": V.values})

def main():
    plik = sys.argv[1] if len(sys.argv) > 1 else "swiece_pelne.parquet"
    D = pd.read_parquet(plik); D["timestamp"] = pd.to_datetime(D.timestamp)
    grana = D.groupby("sym")["grana"].first()
    W = [wskazniki(g).assign(sym=s) for s, g in D.groupby("sym", sort=True)]
    W = pd.concat(W, ignore_index=True)
    ts = sorted(W.timestamp.unique())
    CE = W.pivot(index="timestamp", columns="sym", values="close").reindex(ts)
    LO = W.pivot(index="timestamp", columns="sym", values="low").reindex(ts)
    AT = W.pivot(index="timestamp", columns="sym", values="atr").reindex(ts)
    AP = W.pivot(index="timestamp", columns="sym", values="atrp").reindex(ts)
    VO = W.pivot(index="timestamp", columns="sym", values="vol").reindex(ts)
    BZ = W.pivot(index="timestamp", columns="sym", values="baz").reindex(ts).fillna(False)
    ZM = W.pivot(index="timestamp", columns="sym", values="zm").reindex(ts).fillna(False)
    syms = CE.columns.to_list(); nt = len(ts)
    C = CE.to_numpy(); Lm = LO.to_numpy(); At = AT.to_numpy(); Ap = AP.to_numpy()
    Vo = VO.to_numpy(); Bz = BZ.to_numpy(); Zm = ZM.to_numpy()
    years = np.array([t.year for t in ts])
    is_grana = np.array([bool(grana.get(s, False)) for s in syms])
    print(f"monet {len(syms)} | {nt:,} godzin | {ts[0]:%Y-%m-%d}..{ts[-1]:%Y-%m-%d}", flush=True)

    rA = pd.DataFrame(Ap).rank(axis=1, pct=True).to_numpy()
    sel = (Bz & Zm) & (rA >= PROG_ATR) & is_grana[None, :]
    we, L, sc, ret, vzf = [], [], [], [], []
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
        fi = t + fk[filled]; wy = fi + HZ
        oc, lc = order[filled], lim[filled]
        for i in range(len(fi)):
            h = fi[i]; ccol = oc[i]
            seg = Vo[max(0, h - 168):h, ccol]
            mu = seg.mean(); sd = seg.std()
            z = (Vo[h, ccol] - mu) / sd if sd > 0 else 0.0
            we.append(h); L.append(lc[i]); sc.append(ccol)
            ret.append((C[wy[i], ccol] / lc[i] - 1) * 100); vzf.append(z)
    we = np.array(we); L = np.array(L); sc = np.array(sc)
    ret = np.array(ret); vzf = np.array(vzf)
    net = ret - KOSZT
    print(f"wypełnień bazowych: {len(we)}", flush=True)

    def wfv(mask, etyk):
        r = net[mask]; y = years[we[mask]]; w = we[mask]
        pos45 = (w // 45)
        okn = pd.Series(r).groupby(pos45).sum()
        print(f"\n=== {etyk} | n={len(r)} ===", flush=True)
        print(f"  sr/tx {r.mean():+.3f}% | med {np.median(r):+.3f}% | WR {(r>0).mean()*100:.1f}%", flush=True)
        print("  po latach: " + "  ".join(
            f"{yy}: {r[y==yy].mean():+.2f} (n={(y==yy).sum()})" for yy in sorted(set(y))), flush=True)
        print(f"  okna 45d: {int((okn>0).sum())}/{len(okn)} dodatnich, najgorsze {okn.min():+.1f}%", flush=True)

    wfv(np.ones(len(we), bool), "F+S (baza)")
    wfv(vzf >= KAP_Z, f"F+S + kapitalacja (z-vol >= {KAP_Z})")
    wfv(vzf >= 0.5, "F+S + kapitalacja (z-vol >= 0,5)")
    print(f"\nodrzucone przez kapitalację (z<{KAP_Z}): {(vzf<KAP_Z).sum()} z {len(we)} "
          f"({(vzf<KAP_Z).mean()*100:.0f}%)", flush=True)

if __name__ == "__main__":
    main()
