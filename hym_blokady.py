#!/usr/bin/env python3
"""BLOKADY DLA HYM (2026-11-03, "Pusc pomiar" po AKE: -75% w 4 dni, HYM wchodzil 5x, -16,4 USDT).

Nogi HYM jak live w ZBR (hyb_optym.nogi_hym: prog 0,9913, cel/stop 2,0 rozst., 12 h, rynkowo, mlode monety),
odtworzone sekwencyjnie per moneta jak silnik: jedna pozycja na monete, blokada 2 h po stopie (risk.record_sl).
Warianty (ustalone przed pomiarem):
  A  jak live
  B  + nie wchodzi, gdy moneta spadla > 40% w 72 h (zamkniecie swiecy sygnalu vs 72 h wczesniej)
  C  + po 2 stratach na tej monecie w 48 h moneta stoi 48 h
  D  B + C
Kontrola: z A losowo usuwamy tyle samo nog co filtr (500 losowan) — filtr musi bic losowe usuwanie.
Prog sukcesu (przed pomiarem): suma lepsza od A w OBU latach (2025 i 2026) i lepsza od 95% losowych usuniec."""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hyb_optym as HO

STAWKA = 28.0      # USDT na wejscie HYM w ZBR (40 x 0,7 x 1,0)


def sekwencja(N, c, wariant):
    N = sorted(N, key=lambda e: e["t1"]); wolna, zakaz, straty, out = {}, {}, {}, []
    for e in N:
        j, t = e["j"], e["t1"]
        if wolna.get(j, -1) > t or zakaz.get(j, -1) > t: continue
        if wariant in ("B", "D"):
            ti = int(t - 1);
            if ti >= 72 and np.isfinite(c[ti - 72, j]) and c[ti, j] / c[ti - 72, j] - 1 < -0.40: continue
        out.append(e); wolna[j] = e["wyj"]
        stop = e["r1"] <= e["m1"] - HO.KOSZT + 0.3
        if stop: zakaz[j] = max(zakaz.get(j, -1), e["wyj"] + 2)
        if e["r1"] < 0 and wariant in ("C", "D"):
            s = [x for x in straty.get(j, []) if x > e["wyj"] - 48] + [e["wyj"]]; straty[j] = s
            if len(s) >= 2: zakaz[j] = max(zakaz.get(j, -1), e["wyj"] + 48); straty[j] = []
    return out


def main():
    HO.R_.reguly = HO.reguly_um; HO.U.zbuduj = HO.zb; Wd = HO.zb(); idx, od = Wd["idx"], Wd["od"]
    c = Wd["S"]["c"]; kol = Wd["kol"]; rok = np.array(idx.year)
    N0 = [e for e in HO.nogi_hym(Wd, 0.9913, 2.0, 12, 0.0, 0) if e["t1"] >= od]
    print(f"nogi HYM (bez sekwencji): {len(N0)}, od {idx[int(min(e['t1'] for e in N0))]:%Y-%m-%d} do {idx[int(max(e['t1'] for e in N0))]:%Y-%m-%d}", flush=True)
    def opis(nz, T, ref=None):
        r = np.array([e["r1"] for e in T]); y = rok[np.array([int(e["t1"]) for e in T])]; u = r / 100 * STAWKA
        pm = pd.Series(u, index=[kol[e["j"]] for e in T]).groupby(level=0).sum().sort_values()
        s = f"  {nz:<34} nog {len(r):5d} WR {(r > 0).mean():5.1%} sr {r.mean():+5.2f}% | suma {u.sum():+7.0f} USDT | 2025 {u[y == 2025].sum():+6.0f} / 2026 {u[y == 2026].sum():+6.0f} | najg. moneta {pm.index[0]} {pm.iloc[0]:+.0f}"
        print(s, flush=True); return u, y
    A = sekwencja(N0, c, "A"); uA, yA = opis("A jak live", A)
    rng = np.random.default_rng(7)
    for w, nz in (("B", "B spadek >40%/72 h -> nie"), ("C", "C 2 straty/48 h -> 48 h stop"), ("D", "D = B + C")):
        T = sekwencja(N0, c, w); u, y = opis(nz, T)
        k = len(A) - len(T)
        if k <= 0: print("    (filtr nic nie usunal)"); continue
        los = np.array([np.delete(uA, rng.choice(len(uA), k, replace=False)).sum() for _ in range(500)])
        lepszy = (u[y == 2025].sum() > uA[yA == 2025].sum()) and (u[y == 2026].sum() > uA[yA == 2026].sum())
        print(f"    usunieto {k} nog; losowe usuniecie tylu: mediana {np.median(los):+.0f}, 95% {np.percentile(los, 95):+.0f} -> filtr bije {(u.sum() > los).mean():.0%} losowan | lepszy w obu latach: {'TAK' if lepszy else 'nie'}", flush=True)
    ake = [e for e in A if kol[e["j"]] == "AKE"]
    print(f"\n  AKE w historii (A): {len(ake)} nog, suma {sum(e['r1'] for e in ake) / 100 * STAWKA:+.1f} USDT")


if __name__ == "__main__":
    main()
