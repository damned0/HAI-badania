#!/usr/bin/env python3
"""LIMIT 1m — ILE WYCHODZI NA PLUS PO 4 / 6 / 12 / 48 h (2026-10-19, "sprawdź, ile faktycznie wychodzi na plus w ciągu 4h 6h 12h i 48h").

Te same wypelnienia co limit_1m.py (limit d pod najwyzszym zamknieciem 1m z W minut, model C proporcjonalny, jedna pozycja na monete,
nastepna po 12 h), a dla KAZDEGO wypelnienia wynik po kosztach na kilku horyzontach od tej samej ceny wejscia:
  na koncu   wynik, gdyby zamknac dokladnie po H (WR, srednia, mediana)
  po drodze  czy w ciagu H cena choc raz dala zysk > 0 / >= +2% / >= +5% (szczyt), i czy zeszla do -5% / -10% (dolek)
Kontrola: losowa minuta tego samego dnia, wejscie po zamknieciu, te same horyzonty.
"""
import os, sys, time
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import limit_1m as L1

WAR = [(5, 0.10), (5, 0.08), (15, 0.10), (15, 0.08), (5, 0.06), (5, 0.04), (240, 0.10)]
HOR = (1, 4, 6, 12, 24, 48)
ODSTEP_H = 12
TU = os.path.dirname(os.path.abspath(__file__))


def jedna(s):
    r = L1.swiece(s)
    if r is None: return []
    m0, lo, cl = r; N = len(cl)
    clf = pd.Series(cl).ffill().to_numpy()
    hi_ = pd.Series(clf).to_numpy()            # brak high w paczce limit_1m: szczyt po drodze liczony po zamknieciach 1m (ostrozniej)
    out = []
    for W, d in WAR:
        ref = pd.Series(clf).rolling(W, min_periods=1).max().shift(1).to_numpy()
        ost = 0.01 * d / 0.16; lim = ref * (1 - d)
        with np.errstate(invalid="ignore"):
            kand = np.flatnonzero(lo <= lim * (1 - ost))
        i = 0; wolne_od = 0; Hmax = max(HOR) * 60
        while i < len(kand):
            m = kand[i]
            if m < wolne_od: i = np.searchsorted(kand, wolne_od); continue
            if m + Hmax >= N: break
            L_ = lim[m]
            dz0 = m - ((m0 // 60_000 + m) % 1440); rm = int(dz0 + L1.rng.integers(0, 1440))
            rek = [s, W, d, m0 + m * 60_000]
            for H in HOR:
                e = m + H * 60
                rek.append((clf[e] / L_ - 1) * 100 - L1.KOSZT)
                rek.append((np.nanmax(hi_[m + 1:e + 1]) / L_ - 1) * 100 - L1.KOSZT)
                rek.append((min(np.nanmin(lo[m + 1:e + 1]), L_ * (1 - ost)) / L_ - 1) * 100)
                rek.append((clf[min(rm + H * 60, N - 1)] / clf[rm] - 1) * 100 - L1.KOSZT if 0 <= rm < N and np.isfinite(clf[rm]) else np.nan)
            out.append(rek)
            wolne_od = m + ODSTEP_H * 60 + 1; i += 1
    print(f"  {s}: {len(out)}", flush=True)
    return out


def main():
    t_ = time.time()
    kol = open(os.path.join(TU, "lista98.txt")).read().split()
    if L1.SZYBKO: kol = kol[:6]
    rows = []
    for s in kol: rows += jedna(s)
    kols = ["sym", "W", "d", "ms"] + [f"{k}{H}" for H in HOR for k in ("r", "szczyt", "dolek", "los")]
    D = pd.DataFrame(rows, columns=kols)
    D.to_parquet(os.path.join(TU, "horyzonty_1m.parquet"), index=False)
    dni = (pd.Timestamp("2026-10-01") - pd.Timestamp("2026-06-01" if L1.SZYBKO else "2023-01-01")).days
    print(f"\n=== LIMIT 1m: wynik tych samych wejsc po {', '.join(f'{h} h' for h in HOR)} (98 monet, {dni} dni, czas {time.time() - t_:.0f} s)")
    for (W, d), g in D.groupby(["W", "d"], sort=False):
        print(f"\n  --- zjazd {d:.0%} w {W} min: {len(g)} wejsc ({len(g) / dni:.2f}/d)")
        print("   po    | NA KONCU: na plus | srednio | mediana || PO DRODZE: dotknal >0 | >= +2% | >= +5% | dolek <= -5% | <= -10% || LOSOWE: na plus | srednio")
        for H in HOR:
            r, sz, dl, lo_ = g[f"r{H}"], g[f"szczyt{H}"], g[f"dolek{H}"], g[f"los{H}"].dropna()
            print(f"   {H:>2} h  |        {np.mean(r > 0):6.1%}     | {r.mean():+6.2f}% | {r.median():+6.2f}% ||"
                  f"            {np.mean(sz > 0):6.1%}   | {np.mean(sz >= 2):6.1%} | {np.mean(sz >= 5):6.1%} |    {np.mean(dl <= -5):6.1%}   | {np.mean(dl <= -10):6.1%} ||"
                  f"      {np.mean(lo_ > 0):6.1%}   | {lo_.mean():+6.2f}%", flush=True)


if __name__ == "__main__":
    main()
