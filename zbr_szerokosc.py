#!/usr/bin/env python3
"""BEZPIECZNIK Z SZEROKOSCI SPADKOW (2026-10-22, krok 4 "leć całość": "czy gwałtowne zsynchronizowane spadki wielu monet
ostrzegają wcześniej ... musi wygrać z obecną regułą i kontrolą losową").

Swiat i portfel: swiat_u100 (wdrozony ZBR 21.10 na U100 na tamten dzien). Obecna regula (A): indeks rynku (rowna waga) 12 h <= -8%
na zamknietych swiecach 1h -> 24 h bez nowych FNL/ONE. Szerokosc = ODSETEK monet uniwersum spelniajacych warunek, liczony na
ZAMKNIETYCH swiecach 5m (decyzja dziala od nastepnej swiecy — wejscie w tej samej 5 min nie jest blokowane):
  s1h X q   moneta >= X ponizej swojego najwyzszego zamkniecia z ostatniej godziny (X 3% / 5%), odsetek >= q (30% / 50%)
  s15 X q   zmiana zamkniecia z 15 min <= -X (X 2% / 3%), odsetek >= q (30% / 50%)
  s12h      (na 1h) zmiana 12 h <= -10% u >= 40% monet
Pauza 12 h / 24 h, te same zrodla (FNL, ONE). Kazdy wariant SAM i RAZEM z A (blokuje, gdy ktorakolwiek).
Progi ustalone przed pomiarem (wielokrotne testowanie: liczy sie zgodny wzor na obu gieldach i obu polowach).
KONTROLA: ten sam szereg wyzwolen szerokosci przesuniety cyklicznie o losowe 30-300 dni (10 przesuniec) — czy pomaga
TRAFIENIE w chwile, czy samo wylaczanie FNL/ONE przez tyle samo czasu.
"""
import os, sys, time
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import swiat_u100 as U
m5 = U.m5
SYS4 = U.SYS4
NKON = int(os.environ.get("NKON", "10"))


def main():
    Wd = U.zbuduj(); S, idx, n, P = Wd["S"], Wd["idx"], Wd["n"], Wd["P"]
    kol, M = S["kol"], S["M"]
    B = m5.B; k0 = (idx[0].value // 10 ** 6) // B; N5 = n * 12
    cl5 = np.full((N5, len(kol)), np.nan, np.float32)
    for j, s in enumerate(kol):
        if not os.path.exists(f"{m5.SP}/m5/{s}.parquet"): continue
        r = m5.wczytaj(s)
        if r is None: continue
        b0, lo, cl = r; a = b0 - k0
        x0, x1 = max(a, 0), min(a + len(cl), N5)
        if x1 > x0: cl5[x0:x1, j] = cl[x0 - a:x1 - a]
    M5 = np.repeat(M, 12, axis=0)[:N5]
    ok = M5 & np.isfinite(cl5); nmon = ok.sum(axis=1)
    print(f"  swiece 5m: {np.isfinite(cl5).any(axis=0).sum()} monet, srednio {nmon[Wd['od'] * 12:].mean():.0f} w uniwersum na swiece", flush=True)
    mx1h = pd.DataFrame(cl5).rolling(12, min_periods=6).max().to_numpy()
    def odsetek(war):
        w = war & ok
        return np.where(nmon >= 20, w.sum(axis=1) / np.maximum(nmon, 1), 0.0)
    WYZ = {}
    for X in (0.03, 0.05):
        o = odsetek(cl5 / mx1h - 1 <= -X)
        for q in (0.3, 0.5): WYZ[f"s1h {X:.0%} q{q:.0%}"] = o >= q
    c15 = np.full_like(cl5, np.nan); c15[3:] = cl5[3:] / cl5[:-3] - 1
    for X in (0.02, 0.03):
        o = odsetek(c15 <= -X)
        for q in (0.3, 0.5): WYZ[f"s15 {X:.0%} q{q:.0%}"] = o >= q
    del mx1h, c15
    c = S["c"]; c12 = np.full_like(c, np.nan); c12[12:] = c[12:] / c[:-12] - 1
    okh = M & np.isfinite(c12); nh = okh.sum(axis=1)
    oh = np.where(nh >= 20, ((c12 <= -0.10) & okh).sum(axis=1) / np.maximum(nh, 1), 0.0)
    rep = np.repeat(oh >= 0.4, 12)[:N5]                             # oh[h] znane po zamknieciu godziny h = koniec swiecy 5m 12h+11
    WYZ["s12h 10% q40% (1h)"] = np.concatenate([np.zeros(11, bool), rep[:-11]])
    blA = Wd["blok"]
    hh_ = lambda x: min(max(int(x), 0), n - 1)
    def blok5(trig, ph):
        return pd.Series(trig.astype(float)).rolling(ph * 12, min_periods=1).max().to_numpy() > 0
    def mn(bl5, zA):
        def f(e, czas):
            if e["sys"] not in U.KRACH_ZR: return 1.0
            k = int(np.floor(czas * 12)) - 1
            if 0 <= k < N5 and bl5[k]: return 0.0
            if zA and blA[hh_(czas)]: return 0.0
            return 1.0
        return f
    zero = np.zeros(N5, bool)
    print("wariant | " + U.NAGL + " | czas blokady FNL/ONE | vs A: rok / spadek / najg. 45 d | KONTROLA przesunieta: rok (lepszy x/N), spadek (plytszy x/N)")
    w_bez = U.graj(Wd, P, SYS4, mnoz_t=lambda e, czas: 1.0)
    print(f"  {'bez bezpiecznika':<34} | {U.linia(w_bez)}", flush=True)
    wA = U.graj(Wd, P, SYS4)
    czasA = blA[Wd["od"]:].mean()
    print(f"  {'A dzis (rynek 12 h -8% / 24 h)':<34} | {U.linia(wA)} | {czasA:.1%}", flush=True)
    rr = np.random.default_rng(4)
    for nz, trig in WYZ.items():
        epi = int((np.diff(trig.astype(int)) == 1).sum())
        for ph in (12, 24):
            bl5 = blok5(trig, ph)
            for zA in (False, True):
                w = U.graj(Wd, P, SYS4, mnoz_t=mn(bl5, zA))
                kon = []
                for _ in range(NKON):
                    sh = int(rr.integers(30, 300)) * 288
                    kon.append(U.graj(Wd, P, SYS4, mnoz_t=mn(blok5(np.roll(trig, sh), ph), zA)))
                cz = (bl5[Wd["od"] * 12:] | (np.repeat(blA, 12)[Wd["od"] * 12:N5] if zA else False)).mean()
                print(f"  {('A + ' if zA else '') + nz + f' / {ph} h':<34} | {U.linia(w)} | {cz:.1%} ({epi} wyzw.) | "
                      f"{w['cagr'] - wA['cagr']:+5.1f} / {w['dd_ch'] - wA['dd_ch']:+5.1f} / {w['najg'] - wA['najg']:+5.1f} | "
                      f"{np.mean([k['cagr'] for k in kon]):+6.1f} ({sum(w['cagr'] > k['cagr'] for k in kon)}/{NKON}), "
                      f"{np.mean([k['dd_ch'] for k in kon]):6.1f} ({sum(w['dd_ch'] > k['dd_ch'] for k in kon)}/{NKON})", flush=True)
    # krach 10.10.2025: kiedy co sie wlaczylo
    t_k = idx.searchsorted(pd.Timestamp("2025-10-10 18:00"))
    if 0 < t_k < n - 12:
        k_a = t_k * 12
        print("--- 10.10.2025 od 18:00 UTC: pierwsze wyzwolenie (czas zamkniecia swiecy 5m):")
        for nz, trig in WYZ.items():
            kk = np.flatnonzero(trig[k_a:k_a + 12 * 12])
            print(f"  {nz:<22} " + (f"{pd.Timestamp((k0 + k_a + kk[0] + 1) * B, unit='ms'):%H:%M}" if len(kk) else "brak w 12 h"))
        ka = np.flatnonzero(blA[t_k:t_k + 12])
        print(f"  {'A (1h)':<22} " + (f"{idx[t_k + ka[0]]:%H:%M} (dziala od tej godziny)" if len(ka) else "brak w 12 h"))
        st = [e for e in P if e["sys"] in U.KRACH_ZR and t_k <= e["t1"] < t_k + 12 and e["r1"] < 0]
        if st:
            tt = sorted(e["t1"] for e in st)
            print(f"  przegrane nogi FNL/ONE 18:00-06:00: {len(st)}, pierwsza {idx[0] + pd.Timedelta(hours=tt[0]):%H:%M}, "
                  f"80% do {idx[0] + pd.Timedelta(hours=tt[int(0.8 * (len(tt) - 1))]):%H:%M}")
    print(f"(czas {time.time() - Wd['t_']:.0f} s)")


if __name__ == "__main__":
    main()
