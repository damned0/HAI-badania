#!/usr/bin/env python3
"""STOP, DZWIGNIA I BLOKADA PO STRACIE NA LAB/LIV (2026-11-01, "Policz policz" po AKE 31.10).

Odtworzenie LAB/LIV na historii: sygnaly hybrydy LONG (hyb_pct_LXCpERH.parquet, percentyl przyczynowy z okien WFV,
2025-02..2026-08, 99 monet z listy modelu), prog 0,9913, wejscie po zamknieciu swiecy sygnalu (+0,05% poslizgu),
cel 1,5 rozst. (rozstep = srednia h-l z 14 swiec, jak ro w hyb_optym), wyjscie po 6 h, do 10 pozycji naraz,
jedna na monete, w godzinie najpierw najwyzszy percentyl. Pozycja = stala kwota 268 USDT (53,6 depozytu x 5).
Warianty:
  stop       1,5 rozst. (jak dzis) / 3 rozst. / brak (tylko likwidacja przy danej dzwigni)
  dzwignia   5 / 3 / 2 — przy tej samej kwocie pozycji; wplywa tylko na poziom likwidacji (-(1/dzw - 0,5%))
  blokada    2 h po stopie (jak dzis) / 2 h po kazdej stracie / 12 h po kazdej stracie / brak
Swiece godzinowe: gdy w jednej godzinie cena dotyka celu i stopu/likwidacji — przyjmujemy GORSZE (stop), a swieca
wejscia nie jest sprawdzana (wejscie po jej zamknieciu). Koszt 0,0885% na transakcje, bez fundingu.
Wydruk: wynik USDT, transakcje, trafnosc, PF, najgorsza transakcja, likwidacje, najwiekszy spadek salda (od 500),
polowy okresu i lata, wynik bez 2 najlepszych monet."""
import os, sys
import numpy as np, pandas as pd

TU = os.path.dirname(os.path.abspath(__file__))
PROG, K_TP, K_SL0, CZAS, MAKS = 0.9913, 1.5, 1.5, 6, 10
KWOTA, KOSZT, MM = 268.0, 0.000885, 0.005


def dane():
    H = pd.read_parquet(os.path.join(TU, "hyb_pct_LXCpERH.parquet")); H["_t"] = pd.to_datetime(H._t)
    S = sorted(H.symbol.unique())
    import pyarrow.parquet as pq
    C = pq.read_table(os.path.join(TU, "gb_1h_binance.parquet"), columns=["timestamp", "high", "low", "close", "sym"],
                      filters=[("sym", "in", S), ("timestamp", ">=", pd.Timestamp("2025-01-25"))]).to_pandas()
    C = C.drop_duplicates(["timestamp", "sym"])
    idx = pd.date_range(C.timestamp.min(), C.timestamp.max(), freq="h")
    P = {k: C.pivot(index="timestamp", columns="sym", values=k).reindex(idx) for k in ("high", "low", "close")}
    kol = list(P["close"].columns)
    h, l, c = (P[k][kol].to_numpy() for k in ("high", "low", "close"))
    ro = pd.DataFrame(h - l).rolling(14, min_periods=10).mean().to_numpy()
    B = H[H.hyb_pct >= PROG].copy()
    B["t"] = idx.get_indexer(B._t); B["j"] = [kol.index(s) if s in kol else -1 for s in B.symbol]
    B = B[(B.t >= 15) & (B.j >= 0)].sort_values(["t", "hyb_pct"], ascending=[True, False])
    return idx, kol, h, l, c, ro, B


def graj(D, k_sl, dzw, blok, gleb=0.0, czas=CZAS, k_tp=K_TP):
    idx, kol, h, l, c, ro, B = D
    n = len(idx); otw = {}; zakaz = {}; T = []
    gr = {t: g for t, g in B.groupby("t")}
    for t in range(n):
        for j in list(otw):                                   # rozliczenie swiecy t (wejscia sprzed t)
            p = otw[j]
            if t <= p["t0"]: continue
            hi, lo = h[t, j], l[t, j]
            if not np.isfinite(lo): continue
            wy = None
            if lo <= p["dol"]: wy = (p["dol"], "LIK" if p["lik"] else "SL")
            elif hi >= p["tp"]: wy = (p["tp"], "TP")
            elif t >= p["t0"] + czas: wy = (c[t, j], "CZAS")
            if wy is None: continue
            r = wy[0] / p["e"] - 1 - KOSZT
            if wy[1] == "LIK": r = -1.0 / dzw
            T.append((idx[p["t0"]], kol[j], r * KWOTA, wy[1])); del otw[j]
            if blok == "sl" and wy[1] in ("SL", "LIK"): zakaz[j] = t + 2
            elif blok in ("2h", "12h") and r < 0: zakaz[j] = t + (2 if blok == "2h" else 12)
        g = gr.get(t)
        if g is None: continue
        for j in g.j:
            if len(otw) >= MAKS: break
            if j in otw or zakaz.get(j, -1) > t: continue
            e, r_ = c[t, j] * 1.0005, ro[t, j]
            if not (np.isfinite(e) and np.isfinite(r_) and r_ > 0): continue
            t0 = t
            if gleb > 0:                                      # limit gleb x rozst. pod zamknieciem, wazny 1 swiece
                if t + 1 >= n: continue
                e = c[t, j] - gleb * r_; o_ = max(0.0005, 0.01 * (r_ / c[t, j]) / 0.16)
                if not (l[t + 1, j] <= e * (1 - o_)): continue
                t0 = t + 1
            liq = e * (1 - (1.0 / dzw - MM))
            sl = e - k_sl * r_ if k_sl else -np.inf
            otw[j] = dict(t0=t0, e=e, tp=e + k_tp * r_, dol=max(sl, liq), lik=liq >= sl)
    return pd.DataFrame(T, columns=["t", "sym", "pnl", "wyj"])


def opis(nz, T):
    p = T.pnl.to_numpy(); s = 500 + np.cumsum(p); dd = ((s - np.maximum.accumulate(np.r_[500, s])[1:]) / np.maximum.accumulate(np.r_[500, s])[1:]).min()
    pf = p[p > 0].sum() / max(-p[p < 0].sum(), 1e-9); pol = T.t < T.t.min() + (T.t.max() - T.t.min()) / 2
    na_m = T.groupby("sym").pnl.sum().sort_values(); bez2 = p.sum() - na_m.iloc[-2:].sum()
    lata = T.groupby(T.t.dt.year).pnl.sum()
    print(f"  {nz:<38} wynik {p.sum():+7.0f} | tx {len(p):5d} WR {(p > 0).mean():5.1%} PF {pf:4.2f} | najg. tx {p.min():+6.1f} "
          f"lik. {(T.wyj == 'LIK').sum():3d} stop {(T.wyj == 'SL').sum():4d} | spadek {dd:6.1%} | polowy {T.pnl[pol].sum():+5.0f}/{T.pnl[~pol].sum():+5.0f} "
          f"| lata " + " ".join(f"{y}:{v:+.0f}" for y, v in lata.items()) + f" | bez 2 najl. monet ({', '.join(na_m.index[-2:])}) {bez2:+.0f}", flush=True)


def main():
    D = dane(); print(f"sygnalow >= {PROG}: {len(D[6])}, monet {D[6].j.nunique()}, od {D[0][D[6].t.min()]:%Y-%m-%d} do {D[0][D[6].t.max()]:%Y-%m-%d}", flush=True)
    print("\n=== STOP x DZWIGNIA (blokada jak dzis: 2 h po stopie)")
    for k_sl, nz in ((K_SL0, "stop 1,5 rozst. (dzis)"), (3.0, "stop 3 rozst."), (None, "bez stopu")):
        for dzw in (5, 3, 2):
            if k_sl and dzw != 5: continue
            opis(f"{nz}, dzw. {dzw}", graj(D, k_sl, dzw, "sl"))
    print("\n=== BLOKADA PO STRACIE")
    for k_sl, dzw, nz in ((K_SL0, 5, "stop 1,5, dzw. 5"), (None, 5, "bez stopu, dzw. 5"), (None, 3, "bez stopu, dzw. 3"), (None, 2, "bez stopu, dzw. 2")):
        for blok in ("brak", "sl", "2h", "12h"):
            opis(f"{nz}, blokada {blok}", graj(D, k_sl, dzw, blok))


def ulepsz():
    D = dane()
    print("\n=== ULEPSZENIA: wejscie (rynkowo / limit 0,5 / 1,0 rozst.) x cel x czas, bez stopu dzw. 5 i ze stopem 1,5 (blokada jak dzis)")
    for gleb in (0.0, 0.5, 1.0):
        for k_tp in (1.5, 2.0, 3.0):
            for czas in (6, 12, 24):
                for k_sl in (K_SL0, None):
                    opis(f"wej {gleb:.1f} cel {k_tp} {czas:2d}h {'stop 1,5' if k_sl else 'bez stopu'}", graj(D, k_sl, 5, "sl", gleb, czas, k_tp))


if __name__ == "__main__":
    ulepsz() if os.environ.get("LAB_ULEPSZ") else main()
