#!/usr/bin/env python3
"""SKALA — kapitał x sloty x wielkość x dźwignia. Symulacja pozycji doktryny.

Zbiera wypełnienia doktryny (F+S, 98 granych, limit 2x rozstęp, 24h), potem
symuluje zarządzanie kapitałem: kapitał, rozmiar pozycji, limit slotów, dźwignia.
PnL pozycji = rozmiar x dźwignia x (zwrot% - koszt 0,0885%) / 100.

WAŻNE: dźwignia NIE zmienia liczby slotów (marża = rozmiar), zmienia PnL i
ryzyko per pozycja. Sloty = kapitał // rozmiar. Bez fundingu (doktryna trzyma
24h, jedna płatność — zaniedbywalna, ale nie liczona).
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
    LO = W.pivot(index="timestamp", columns="sym", values="low").reindex(ts)
    AT = W.pivot(index="timestamp", columns="sym", values="atr").reindex(ts)
    AP = W.pivot(index="timestamp", columns="sym", values="atrp").reindex(ts)
    BZ = W.pivot(index="timestamp", columns="sym", values="baz").reindex(ts).fillna(False)
    ZM = W.pivot(index="timestamp", columns="sym", values="zm").reindex(ts).fillna(False)
    syms = CE.columns.to_list(); nt = len(ts)
    C = CE.to_numpy(); Lm = LO.to_numpy(); At = AT.to_numpy(); Ap = AP.to_numpy()
    Bz = BZ.to_numpy(); Zm = ZM.to_numpy()
    years = np.array([t.year for t in ts])
    is_grana = np.array([bool(grana.get(s, False)) for s in syms])
    print(f"monet {len(syms)} | {nt:,} godzin", flush=True)

    rA = pd.DataFrame(Ap).rank(axis=1, pct=True).to_numpy()
    sel = (Bz & Zm) & (rA >= PROG_ATR) & is_grana[None, :]
    we, ret = [], []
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
        for i in range(len(fi)):
            we.append(fi[i]); ret.append((C[wy[i], order[filled][i]] / lim[filled][i] - 1) * 100)
    we = np.array(we); ret = np.array(ret)
    order = np.argsort(we); we = we[order]; ret = ret[order]
    print(f"wypełnień: {len(we)}", flush=True)

    def sim(cap, size, lev, max_slots):
        eq = float(cap)
        slots = min(int(max_slots), int(cap // size))
        open_exit = []          # godziny wyjścia otwartych pozycji
        pnls = []; eq_curve = [eq]
        for i in range(len(we)):
            h = we[i]
            # zamknij pozycje, których czas minął
            open_exit = [e for e in open_exit if e > h]
            if len(open_exit) < slots and eq > size:
                pnl = size * lev * (ret[i] - KOSZT) / 100.0
                eq += pnl
                pnls.append(pnl)
                open_exit.append(h + HZ)
                eq_curve.append(eq)
        eq_curve = np.array(eq_curve)
        dd = (eq_curve - np.maximum.accumulate(eq_curve)).min()
        n = len(pnls)
        total = eq - cap
        yrs = (ts[-1] - ts[0]).days / 365.25
        pct_rok = (total / cap) / yrs * 100
        wr = (np.array(pnls) > 0).mean() * 100 if n else 0
        return n, total, pct_rok, dd, wr

    print("\n=== GRID: kapitał x dźwignia x rozmiar (sloty = kapitał//rozmiar) ===")
    print(f"  {'kapitał':>8} {'dźwignia':>8} {'rozmiar':>8} {'sloty':>6} {'tx':>5} "
          f"{'PnL USD':>9} {'%/rok':>8} {'maxDD':>8} {'WR':>6}")
    for cap in (500, 1000):
        for lev in (1, 2, 3, 5):
            for size in (25, 50, 100):
                n, tot, pr, dd, wr = sim(cap, size, lev, cap // size)
                if n == 0: continue
                print(f"  {cap:>8} {lev:>8}x {size:>8} {cap//size:>6} {n:>5} "
                      f"{tot:>+9.1f} {pr:>+8.1f} {dd:>+8.1f} {wr:>5.0f}%")
        print()

    print("\n=== SLOTY (kapitał 1000, rozmiar 25, dźwignia 1 — naturalny sufit 40) ===")
    print(f"  {'max slotów':>10} {'tx':>5} {'PnL USD':>9} {'%/rok':>8} {'maxDD':>8}")
    for ms in (5, 10, 20, 30, 40, 60, 100000):
        n, tot, pr, dd, wr = sim(1000, 25, 1, ms)
        print(f"  {str(ms):>10} {n:>5} {tot:>+9.1f} {pr:>+8.1f} {dd:>+8.1f}")

if __name__ == "__main__":
    main()
