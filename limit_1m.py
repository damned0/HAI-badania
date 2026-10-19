#!/usr/bin/env python3
"""LIMIT NA SWIECACH 1m (2026-10-19, "szukamy dalej" -> "puść te, co możesz bez danych, których nie mamy").

Pomysl: FNL (limit 12%/10% pod zamknieciem swiecy 5m, wazny 4 h) pobil doktryne 1h, bo lapie szybsze zjazdy. Tu krok dalej:
limit PRZESUWANY co minute = d ponizej NAJWYZSZEGO zamkniecia 1m z ostatnich W minut (na gieldzie: jedno zlecenie na monete,
przestawiane co minute). Wypelnienie = gwaltowny zjazd o d w ciagu W minut. Bez filtrow, bez sygnalu.
Wypelnienie model C proporcjonalny: dolek musi zejsc ost = 1% x d / 16% pod limit (FNL 12% -> 0,75%).
Wyjscie zegarem po H. Jedna pozycja na monete (nastepny limit dopiero po wyjsciu). Koszt 0,0885%.
Kontrola losowa: te same monety i dni, wejscie po zamknieciu losowej minuty TEGO SAMEGO DNIA (bez rabatu limitu), to samo H.
Dane: data.binance.vision 1m, 98 monet, 2023-01..2026-09 (miesieczne paczki, strumieniowo — moneta po monecie).
Wyjscie: wynik na ekran + nogi_1m.parquet (do portfela ZBR: zbr_kierunki.py z L1M=1).
"""
import io, os, sys, time, zipfile, urllib.request
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd

TU = os.path.dirname(os.path.abspath(__file__))
BAZA = "https://data.binance.vision/data/futures/um/monthly/klines"
KOSZT = 0.0885
GLEB = (0.04, 0.06, 0.08, 0.10)
OKNA_MIN = (5, 15, 60, 240)
TRZYMAJ_H = (6, 12)
SZYBKO = os.environ.get("SZYBKO") == "1"
rng = np.random.default_rng(7)


def get(u):
    for proba in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "hai-badania"}), timeout=60) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404: return None
            time.sleep(2 + 3 * proba)
        except Exception:
            time.sleep(2 + 3 * proba)
    return None


def swiece(s):
    mies = [f"{d:%Y-%m}" for d in pd.date_range("2026-06-01" if SZYBKO else "2023-01-01", "2026-09-01", freq="MS")]
    def jeden(m):
        b = get(f"{BAZA}/{s}USDT/1m/{s}USDT-1m-{m}.zip")
        if not b: return None
        z = zipfile.ZipFile(io.BytesIO(b)); x = pd.read_csv(z.open(z.namelist()[0]), header=None, usecols=[0, 3, 4])
        if not str(x.iloc[0, 0]).isdigit(): x = x.iloc[1:]
        return x.astype(float).to_numpy()
    with ThreadPoolExecutor(6) as ex: cz = [c for c in ex.map(jeden, mies) if c is not None]
    if not cz: return None
    a = np.concatenate(cz); a = a[np.argsort(a[:, 0], kind="stable")]
    a = a[np.concatenate([[True], np.diff(a[:, 0]) > 0])]
    # pelna siatka minut (dziury = NaN), zeby indeks = minuta
    m0 = int(a[0, 0]); N = int((a[-1, 0] - m0) // 60_000) + 1
    lo = np.full(N, np.nan); cl = np.full(N, np.nan); k = ((a[:, 0] - m0) // 60_000).astype(int)
    lo[k] = a[:, 1]; cl[k] = a[:, 2]
    return m0, lo, cl


def jedna(s):
    r = swiece(s)
    if r is None: return s, []
    m0, lo, cl = r; N = len(cl)
    clf = pd.Series(cl).ffill().to_numpy()
    out = []
    for W in OKNA_MIN:
        ref = pd.Series(clf).rolling(W, min_periods=1).max().shift(1).to_numpy()   # tylko zamkniete minuty PRZED biezaca
        for d in GLEB:
            ost = 0.01 * d / 0.16
            lim = ref * (1 - d)
            with np.errstate(invalid="ignore"):
                kand = np.flatnonzero(lo <= lim * (1 - ost))
            for H in TRZYMAJ_H:
                Hm = H * 60; i = 0; wolne_od = 0
                while i < len(kand):
                    m = kand[i]
                    if m < wolne_od: i = np.searchsorted(kand, wolne_od); continue
                    ex = m + Hm
                    if ex >= N: break
                    L_ = lim[m]; wy = clf[ex]
                    po = lo[m + 1:ex + 1]; po = po[np.isfinite(po)]
                    # kontrola: losowa minuta tego samego dnia (UTC), wejscie po zamknieciu, to samo H
                    dz0 = m - ((m0 // 60_000 + m) % 1440); rm = int(dz0 + rng.integers(0, 1440))
                    rk = (clf[min(rm + Hm, N - 1)] / clf[rm] - 1) * 100 - KOSZT if 0 <= rm < N and np.isfinite(clf[rm]) else np.nan
                    out.append((s, W, d, H, m0 + m * 60_000, m0 + ex * 60_000 + 60_000, L_,
                                (wy / L_ - 1) * 100 - KOSZT, (min(po.min() if len(po) else L_, L_ * (1 - ost)) / L_ - 1) * 100, rk))
                    wolne_od = ex + 1; i += 1
    print(f"  {s}: {N} minut, nog {len(out)}", flush=True)
    return s, out


def main():
    t_ = time.time()
    kol = open(os.path.join(TU, "lista98.txt")).read().split()
    if SZYBKO: kol = kol[:6]
    wszystkie = []
    for s in kol:                                     # po jednej monecie (pamiec runnera)
        wszystkie += jedna(s)[1]
    N = pd.DataFrame(wszystkie, columns=["sym", "W", "d", "H", "ms_wej", "ms_wyj", "lim", "r", "m1", "r_los"])
    N.to_parquet(os.path.join(TU, "nogi_1m.parquet"), index=False)
    dni = (pd.Timestamp("2026-10-01") - pd.Timestamp("2026-06-01" if SZYBKO else "2023-01-01")).days
    pol = pd.Timestamp("2024-11-15").value // 10 ** 6
    print(f"\n=== LIMIT 1m PRZESUWANY: {len(kol)} monet, {dni} dni, model C proporcjonalny, koszt {KOSZT}% (czas {time.time() - t_:.0f} s)")
    print("  d pod max zamkniecia z W min | wejsc/d | WR    | sr.     | mediana | strata>5% | suma/rok (pkt %) | 1. pol / 2. pol (sr.) | LOSOWE sr. / WR | lata (suma pkt %)")
    for (W, d, H), g in N.groupby(["W", "d", "H"]):
        r = g.r.to_numpy(); rl = g.r_los.dropna().to_numpy()
        a, b = g[g.ms_wej < pol].r, g[g.ms_wej >= pol].r
        lata = g.groupby(pd.to_datetime(g.ms_wej, unit="ms").dt.year).r.sum()
        print(f"  {d:4.0%} / {W:>3} min / {H:>2} h          | {len(g) / dni:6.2f} | {np.mean(r > 0):5.1%} | {r.mean():+6.2f}% | {np.median(r):+6.2f}% | "
              f"{np.mean(r < -5):6.1%}   | {r.sum() / dni * 365.25:+8.0f}       | {a.mean():+5.2f}% / {b.mean():+5.2f}%      | "
              f"{rl.mean():+5.2f}% / {np.mean(rl > 0):4.1%} | " + " ".join(f"{k}:{v:+.0f}" for k, v in lata.items()), flush=True)


if __name__ == "__main__":
    main()
