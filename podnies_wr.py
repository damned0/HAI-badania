#!/usr/bin/env python3
"""PODNIESIENIE WR — trzy propozycje: częściowe zamknięcie, bramki, kapitulacja.

A. CZĘŚCIOWE ZAMKNIĘCIE: połowa pozycji przy +X rozstępu (sell limit), połowa na
   zegar 24h. Blokuje wygraną (WR+), zachowuje ogon na drugiej połowie.
B. BRAMKI WYSOKIEJ PEWNOŚCI (zmierzone 09.10, tu z WR): ATR top 20% (próg 0,80)
   i cena <= 10,2% poniżej średniej 168h.
C. KAPITULACJA: liczy się tylko wypełnienie na świecy o podwyższonym wolumenie
   (z-score > 0,5 wobec 168h).

Wszystko F+S, 98 granych, limit 2x rozstęp, 24h, koszt 0,0885%.
"""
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
    sma168 = C.rolling(168).mean()
    nad168 = (C / sma168 - 1) * 100
    return pd.DataFrame({"timestamp": g.timestamp.values, "close": C.values,
                         "high": H.values, "low": L.values, "atr": atr.values,
                         "atrp": (atr / C * 100).values, "baz": (bbw > bmed) & (poz4 >= 2),
                         "zm": swd.values, "vol": V.values, "nad168": nad168.values})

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
    VO = W.pivot(index="timestamp", columns="sym", values="vol").reindex(ts)
    ND = W.pivot(index="timestamp", columns="sym", values="nad168").reindex(ts)
    BZ = W.pivot(index="timestamp", columns="sym", values="baz").reindex(ts).fillna(False)
    ZM = W.pivot(index="timestamp", columns="sym", values="zm").reindex(ts).fillna(False)
    syms = CE.columns.to_list(); nt = len(ts)
    C = CE.to_numpy(); H = HI.to_numpy(); Lm = LO.to_numpy(); At = AT.to_numpy()
    Ap = AP.to_numpy(); Vo = VO.to_numpy(); Nd = ND.to_numpy()
    Bz = BZ.to_numpy(); Zm = ZM.to_numpy()
    is_grana = np.array([bool(grana.get(s, False)) for s in syms])
    print(f"monet {len(syms)} | {nt:,} godzin", flush=True)

    rA = pd.DataFrame(Ap).rank(axis=1, pct=True).to_numpy()

    def zbierz(sel):
        we, L, A, sc, ret, vfill = [], [], [], [], [], []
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
                we.append(fi[i]); L.append(lc[i]); A.append(At[t, oc[i]]); sc.append(oc[i])
                ret.append((C[wy[i], oc[i]] / lc[i] - 1) * 100)
                vfill.append(Vo[fi[i], oc[i]])
        return (np.array(we), np.array(L), np.array(A), np.array(sc),
                np.array(ret), np.array(vfill))

    baza_sel = (Bz & Zm) & (rA >= PROG_ATR) & is_grana[None, :]
    we, L, A, sc, ret, vfill = zbierz(baza_sel)
    print(f"\nBAZA F+S (98 granych): {len(we)} wypełnień, WR {(ret-KOSZT>0).mean()*100:.1f}%, "
          f"sr {np.mean(ret-KOSZT):+.3f}%", flush=True)

    # --- A. częściowe zamknięcie ---
    print("\n=== A. CZĘŚCIOWE ZAMKNIĘCIE (połowa przy +X rozstępu, połowa na zegar) ===")
    print(f"  {'wariant':<28} {'sr/tx':>9} {'med':>9} {'WR':>6}")
    print(f"  {'pełny zegar 24h (dziś)':<28} {np.mean(ret-KOSZT):>+8.3f}% "
          f"{np.median(ret-KOSZT):>+8.3f}% {(ret-KOSZT>0).mean()*100:>5.1f}%")
    for X in (0.5, 1.0, 1.5, 2.0):
        sell = L + X * A
        hit = np.zeros(len(we), bool)
        for k in range(1, HZ + 1):
            hit |= (H[np.minimum(we + k, nt - 1), sc] >= sell)
        half_tp = np.where(hit, X * A / L * 100, ret)
        pol = 0.5 * half_tp + 0.5 * ret - KOSZT
        print(f"  {'½ przy +'+str(X)+' rozstępu':<28} {pol.mean():>+8.3f}% "
              f"{np.median(pol):>+8.3f}% {(pol>0).mean()*100:>5.1f}%")

    # --- B. bramki ---
    print("\n=== B. BRAMKI WYSOKIEJ PEWNOŚCI (WR) ===")
    print(f"  {'bramka':<34} {'wypełnień':>9} {'sr/tx':>9} {'WR':>6} {'na dobe (sr*tx/rok)':>20}")
    def raport(sel, etyk):
        w2, L2, A2, sc2, r2, _ = zbierz(sel)
        if len(w2) == 0:
            print(f"  {etyk:<34} 0"); return
        r = r2 - KOSZT
        print(f"  {etyk:<34} {len(w2):>9} {r.mean():>+8.3f}% {(r>0).mean()*100:>5.1f}% "
              f"{r.mean()*len(w2)/3.76:>+20.1f}")
    raport(baza_sel, "baza F+S (próg ATR 0,40)")
    raport((Bz & Zm) & (rA >= 0.80) & is_grana[None, :], "bramka: ATR top 20% (próg 0,80)")
    raport((Bz & Zm) & (Nd <= -10.2) & is_grana[None, :], "bramka: cena <= -10,2% pod SMA168")
    raport((Bz & Zm) & (rA >= 0.80) & (Nd <= -10.2) & is_grana[None, :], "obie bramki")

    # --- C. kapitulacja ---
    print("\n=== C. KAPITULACJA (wolumen świecy wypełnienia) ===")
    # z-score wolumenu wypełnienia wobec własnej historii 168h
    vz_fill = []
    for i in range(len(we)):
        h = we[i]; ccol = sc[i]
        seg = Vo[max(0, h - 168):h, ccol]
        mu = seg.mean(); sd = seg.std()
        vz_fill.append((Vo[h, ccol] - mu) / sd if sd > 0 else 0.0)
    vz_fill = np.array(vz_fill)
    for prog, etyk in ((0.0, "wypełnienie przy wolumenie > średniej"),
                       (0.5, "wypełnienie przy z-score > 0,5"),
                       (1.0, "wypełnienie przy z-score > 1,0")):
        m = vz_fill >= prog
        r = ret[m] - KOSZT
        if len(r) < 30: continue
        print(f"  {etyk:<38} n={len(r):>5} sr={r.mean():>+7.3f}% WR={(r>0).mean()*100:>5.1f}% "
              f"med={np.median(r):>+6.3f}%")

if __name__ == "__main__":
    main()
