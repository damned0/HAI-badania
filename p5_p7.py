#!/usr/bin/env python3
"""P5-P7 Z NOTATKI "CO JESZCZE" (2026-10-14), z PRAWDZIWA kolejnoscia wypelnien (minuty 1m Binance, kto pierwszy).

  P5  prog rangi rozstepu SYGNALU (dzis 0,40, nigdy nie sprawdzany przy obecnym ukladzie): 0,0 / 0,2 / 0,4 / 0,6 / 0,8
  P6  spadek RYNKOWY czy WLASNY monety w chwili wypelnienia: rynek (srednia zmian wszystkich monet) w 24 h do konca
      godziny PRZED wypelnieniem <= -2% -> "rynkowy", inaczej "wlasny". Bez przecieku: znane przed godzina wypelnienia.
      Filtr "tylko rynkowe" / "tylko wlasne" wobec losowego odrzucenia tej samej liczby wypelnien (8 losowan).
  P7  dokladka drabiny 3,0: x1 / x2 (dzis) / x3 / x4 stawki nogi 1.
Dwa uklady bazowe: SNP (24 h) i SNP+siatka+48 h (najlepszy z 14.10). Saldo/pulap 1000, 20 miejsc, surowo, 98 granych.
"""
import inspect, os
import numpy as np, pandas as pd
import kolejnosc_minutowa as km
p = km.p

src = inspect.getsource(km.ORYG_GRAJ)
for a_, b_ in (("heapq.heappush(kol, (e[0], sek, 0, e))", "heapq.heappush(kol, (e[0] + MIN.get((e[0], e[2], 1), 30) / 60.0, sek, 0, e))"),
               ("heapq.heappush(kol, (e[1], sek - 1, 1, e))", "heapq.heappush(kol, (e[1] + MIN.get((e[1], e[2], 2), 30) / 60.0, sek - 1, 1, e))")):
    assert a_ in src; src = src.replace(a_, b_)
a = "            if len(otw) >= SLOTY or zajete + b1 > min(pulap, SALDO + sum(x[1] for x in wyn)): continue"
assert a in src
src = src.replace(a, "            if FILTR(tw1, j): continue\n" + a)
p.FILTR = lambda tw1, j: False
exec(src, p.__dict__)
GRAJ = p.graj
M1 = {}
CACHE = {}           # (h, j, noga, ost, limit) -> minuta albo None


def minuty(S, kol, idx, uruchom, ost):
    """uruchom() wykonuje graj na danym wariancie; zbiera zdarzenia i uzupelnia km.MIN dla progu ost"""
    km.ZD.clear(); uruchom()
    km.MIN.clear()
    brak = sorted({(kol[j], f"{idx[h]:%Y-%m-%d}") for h, j, _, _ in set(km.ZD)
                   if (kol[j], f"{idx[h]:%Y-%m-%d}") not in M1 and not os.path.exists(f"{km.KAT}/{kol[j]}_{idx[h]:%Y-%m-%d}.parquet")})
    if brak:
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(12) as ex: list(ex.map(km.pobierz_dzien, brak))
    for h, j, lim, noga in set(km.ZD):
        k = (h, j, noga, ost, float(lim))            # z poziomem limitu: rozne glebokosci, ta sama godzina (blad do 14.10 wieczor)
        if k not in CACHE:
            s, d = kol[j], f"{idx[h]:%Y-%m-%d}"
            if (s, d) not in M1:
                f = f"{km.KAT}/{s}_{d}.parquet"
                if not os.path.exists(f): km.pobierz_dzien((s, d))
                M1[(s, d)] = pd.read_parquet(f)
            x = M1[(s, d)]; a0 = idx[h].value // 10 ** 6
            x = x[(x.czas >= a0) & (x.czas < a0 + 3600_000)]; hit = x[x.low <= lim * (1 - ost)]
            CACHE[k] = int((hit.czas.iloc[0] - a0) // 60_000) if len(hit) else None
        if CACHE[k] is not None: km.MIN[(h, j, noga)] = CACHE[k]


def main():
    D = pd.read_parquet(p.SWIECE); D["timestamp"] = pd.to_datetime(D.timestamp)
    if os.environ.get("ZBIOR") != "133": D = D[D.grana]
    S = p.przygotuj(D); n = S["c"].shape[0]; idx = S["idx"]; kol = sorted(D.sym.unique()); dni = (idx[-1] - idx[320]).days
    sp = S["sp"]
    UKL = (("SNP", False, 24), ("SNP+siatka+48 h", True, 48))
    print(f"{D.sym.nunique()} monet, {idx[320]:%Y-%m-%d}..{idx[-1]:%Y-%m-%d}, saldo/pulap 1000, surowo, kolejnosc wypelnien z minut 1m\n", flush=True)

    def opis(w):
        a = np.array(w["pnl_lista"])
        dz = pd.Series([x[2] for x in w["pozycje"]], index=idx[np.minimum([x[0] for x in w["pozycje"]], n - 1)].normalize())
        g10 = dz.groupby(level=0).sum().sort_values().iloc[:10].sum()
        rok = w["u"] / dni * 365.25
        return rok, (f"na rok {rok:>+5.0f}, wejsc/d {w['txpd']:.2f}, traf. {w['tr']:.1%}, PF {a[a > 0].sum() / max(1e-9, -a[a < 0].sum()):.2f}, "
                     f"10 najg. dni {g10:+.0f}, spadek {w['ou']:+.0f}, lata {'/'.join(f'{v:+.0f}' for v in w['lata'].values)}")

    def zrob(S_, Z, ost, sia, H, dok=2.0):
        st = {1: (50.0, 50.0 * dok), 0: ((25.0, 25.0 * dok) if sia else (50.0, 50.0 * dok)), 2: (50.0, 50.0 * dok)}
        p.H = H; p.graj = km.ORYG_GRAJ                    # zbieranie zdarzen (kolejnosc bez znaczenia)
        minuty(S_, kol, idx, lambda: p.graj(Z, S_, ost, stawki=st, surowo=True), ost)
        p.graj = GRAJ
        return p.graj(Z, S_, ost, stawki=st, surowo=True)

    # P5
    print("P5 — PROG RANGI ROZSTEPU SYGNALU")
    for nazwa, sia, H in UKL:
        for prog in (0.0, 0.2, 0.4, 0.6, 0.8):
            p.PROG_ATR = prog
            Z = p.zlecenia(S, np.full(n, 3), siatka=sia)
            for mn, ost in (("A", 0.0005), ("C", 0.01)):
                print(f"  {nazwa:<16} prog {prog:.1f} {mn}: {opis(zrob(S, Z, ost, sia, H))[1]}", flush=True)
    p.PROG_ATR = 0.40

    if os.environ.get("TYLKO_P5"): return
    # P6
    print("\nP6 — SPADEK RYNKOWY (rynek <= -2% w 24 h przed godzina wypelnienia) CZY WLASNY MONETY")
    for nazwa, sia, H in UKL:
        Z = p.zlecenia(S, np.full(n, 3), siatka=sia)
        for mn, ost in (("A", 0.0005), ("C", 0.01)):
            p.FILTR = lambda tw1, j: False
            w0 = zrob(S, Z, ost, sia, H)
            ev = {(h, j) for h, j, _, noga in km.ZD if noga == 1}
            R = {k for k in ev if np.isfinite(sp[k[0] - 1]) and sp[k[0] - 1] <= -2.0}
            print(f"  {nazwa:<16} {mn} wszystkie        : {opis(w0)[1]}   (wypelnien rynkowych {len(R)} z {len(ev)})", flush=True)
            for opisk, drop in (("tylko rynkowe", ev - R), ("tylko wlasne", R)):
                p.FILTR = lambda tw1, j, drop=drop: (tw1, j) in drop
                u, txt = opis(p.graj(Z, S, ost, stawki=({1: (50.0, 100.0), 0: ((25.0, 50.0) if sia else (50.0, 100.0)), 2: (50.0, 100.0)}), surowo=True))
                L = []
                if mn == "A":
                    evl = sorted(ev)
                    for s_ in range(8):
                        r = np.random.default_rng(70 + s_); dl = set(map(tuple, np.array(evl)[r.choice(len(evl), len(drop), replace=False)]))
                        p.FILTR = lambda tw1, j, dl=dl: (tw1, j) in dl
                        L.append(opis(p.graj(Z, S, ost, stawki=({1: (50.0, 100.0), 0: ((25.0, 50.0) if sia else (50.0, 100.0)), 2: (50.0, 100.0)}), surowo=True))[0])
                kon = f" | losowe odrzucenie tej samej liczby: sr {np.mean(L):+.0f}, pobite {np.mean([u > x for x in L]):.0%}" if L else ""
                print(f"  {nazwa:<16} {mn} {opisk:<17}: {txt}{kon}", flush=True)
            p.FILTR = lambda tw1, j: False

    # P7
    print("\nP7 — WIELKOSC DOKLADKI 3,0 (krotnosc stawki nogi 1)")
    for nazwa, sia, H in UKL:
        Z = p.zlecenia(S, np.full(n, 3), siatka=sia)
        for dok in (1.0, 2.0, 3.0, 4.0):
            for mn, ost in (("A", 0.0005), ("C", 0.01)):
                print(f"  {nazwa:<16} dokladka x{dok:.0f} {mn}: {opis(zrob(S, Z, ost, sia, H, dok))[1]}", flush=True)


if __name__ == "__main__":
    main()
