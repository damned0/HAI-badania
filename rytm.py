#!/usr/bin/env python3
"""RYTM DOBOWY KIERUNKU (2026-10-23, "Tak" po cykle.py: rynek altow nizej ~13 UTC, wyzej ~22 UTC).

Kosz U100 na tamten dzien (rowna waga), codziennie: kupno po zamknieciu swiecy 1h godziny E-1 (czyli o E:00 UTC), sprzedaz o X:00 UTC.
Koszt KOSZT na monete + funding za czas trzymania. Ustalone przed pomiarem:
 1) wariant z cykle.py: 13 -> 22 UTC (na calosci, lata, polowy) — UWAGA: wybrany na tych samych danych.
 2) UCZCIWIE: najlepsze okno (start 0-23, dlugosc 4-12 h) wybrane na 1. polowie (do 2024-11-15), sprawdzone na 2. polowie;
    i odwrotnie (wybor na 2., test na 1.).
 3) KONTROLA: rozklad wyniku wszystkich 24 startow o tej samej dlugosci (czy 13->22 to tylko najlepszy z 24).
 4) OSOBNE SALDO obok ZBR: dzienny wynik kosza (stawka = 20% salda w koszu) z ZBR dzis 80% vs gotowka 20%.
"""
import os, sys, time
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import swiat_u100 as U
z = U.z; KOSZT = z.KOSZT


def main():
    Wd = U.zbuduj(); S, idx, n, od, fund, M = Wd["S"], Wd["idx"], Wd["n"], Wd["od"], Wd["fund"], Wd["M"]
    c = S["c"]; J = c.shape[1]; pol = Wd["pol"]
    hrs = idx.hour.to_numpy(); d_of = (np.arange(n) // 24)
    print(f"  pierwsza godzina indeksu: {idx[0]} (godziny w UTC: {idx.tz})", flush=True)
    FR = {}
    def dzienne(E, L):
        """dla kazdego dnia: t_e = indeks swiecy E-1 (zamkniecie o E:00), t_x = t_e + L; sr. zwrot kosza po kosztach (%)"""
        key = (E, L)
        if key in FR: return FR[key]
        te = np.flatnonzero(hrs == (E - 1) % 24); te = te[(te >= od) & (te + L < n)]
        out = np.full(len(te), np.nan)
        for k, t in enumerate(te):
            ok = M[t] & np.isfinite(c[t]) & np.isfinite(c[t + L])
            if ok.sum() < 20: continue
            js = np.flatnonzero(ok)
            r = (c[t + L, js] / c[t, js] - 1) * 100 - KOSZT
            f = np.array([fund(j, t + 1, t + 1 + L) for j in js])
            out[k] = np.mean(r - f)
        FR[key] = (te, out); return FR[key]
    def opis(te, r, nz):
        ok = np.isfinite(r); te, r = te[ok], r[ok]
        y = idx[te].year
        lata = ", ".join(f"{yy} {r[y == yy].sum():+.1f}" for yy in np.unique(y))
        p1, p2 = r[te < pol].sum(), r[te >= pol].sum()
        print(f"  {nz:<34} dni {len(r)}, sr. {r.mean():+.3f}%/dzien, WR {(r > 0).mean():.0%}, suma rocznie {r.mean() * 365:+.1f}% | polowy {p1:+.1f} / {p2:+.1f} | lata: {lata}", flush=True)
        return r.mean()
    print("\n### 1. WARIANT Z CYKLI: 13 -> 22 UTC (wybrany na tych samych danych)")
    opis(*dzienne(13, 9), "13 -> 22 UTC")
    print("\n### 3. KONTROLA: wszystkie 24 starty, dlugosc 9 h (sr. %/dzien)")
    wsz = {E: np.nanmean(dzienne(E, 9)[1]) for E in range(24)}
    s = sorted(wsz.items(), key=lambda x: -x[1])
    print("  " + ", ".join(f"{E:02d}->{(E + 9) % 24:02d}: {v:+.3f}" for E, v in s))
    print(f"  13->22 na miejscu {[E for E, _ in s].index(13) + 1}/24; ile startow na plus: {sum(v > 0 for v in wsz.values())}/24")
    print("\n### 2. UCZCIWIE: wybor okna na jednej polowie, test na drugiej")
    siatka = [(E, L) for E in range(24) for L in range(4, 13)]
    for nz, wyb, test in (("wybor na 1. polowie -> test na 2.", lambda te: te < pol, lambda te: te >= pol),
                          ("wybor na 2. polowie -> test na 1.", lambda te: te >= pol, lambda te: te < pol)):
        best, bv = None, -1e9
        for E, L in siatka:
            te, r = dzienne(E, L); m_ = wyb(te) & np.isfinite(r)
            v = r[m_].mean() if m_.any() else -1e9
            if v > bv: best, bv = (E, L), v
        te, r = dzienne(*best); m_ = test(te) & np.isfinite(r)
        rnk = sorted([(np.nanmean(dzienne(E, L)[1][test(dzienne(E, L)[0])]), (E, L)) for E, L in siatka], reverse=True)
        poz = [x[1] for x in rnk].index(best) + 1
        print(f"  {nz}: okno {best[0]:02d}->{(best[0] + best[1]) % 24:02d} ({best[1]} h), w wyborze {bv:+.3f}%/dzien -> w tescie {r[m_].mean():+.3f}%/dzien "
              f"(WR {(r[m_] > 0).mean():.0%}), miejsce w tescie {poz}/{len(siatka)}; okien na plus w tescie: "
              f"{sum(x[0] > 0 for x in rnk)}/{len(siatka)}", flush=True)
    print("\n### 4. OSOBNE SALDO OBOK ZBR (20% kapitalu w koszu 13->22, ZBR dzis 80%)")
    w0 = U.graj(Wd, Wd["P"], U.SYS4); d0, d1 = od // 24, n // 24
    rz = w0["txdf"].groupby((w0["txdf"].pl.astype(float) // 24).astype(int)).pnl.sum().reindex(range(d0, d1), fill_value=0.0).to_numpy() / 1000
    te, r = dzienne(13, 9); rk = pd.Series(r / 100, index=te // 24).reindex(range(d0, d1)).fillna(0.0).to_numpy()
    def miary(x):
        eq = np.cumsum(x); sz = np.maximum.accumulate(np.concatenate([[0], eq]))[1:]
        return x.mean() * 365 * 100, (eq - sz).min() * 100, x.mean() / x.std() * np.sqrt(365)
    for nz, x in (("ZBR 100%", rz), ("ZBR 80% + gotowka 20%", 0.8 * rz), ("ZBR 80% + kosz 13->22 20%", 0.8 * rz + 0.2 * rk), ("kosz sam 100%", rk)):
        a, b_, s_ = miary(x); print(f"  {nz:<28} rocznie {a:+7.1f}% | spadek {b_:6.1f}% | zysk/zmienn. {s_:5.2f}")
    print(f"  korelacja dzienna kosz vs ZBR {np.corrcoef(rz, rk)[0, 1]:+.2f}")
    print(f"(czas {time.time() - Wd['t_']:.0f} s)")


if __name__ == "__main__":
    main()
