#!/usr/bin/env python3
"""ODBICIA PO SPADKU (2026-10-25, "ile monet faktycznie odbija po spadkach i ile srednio wynosi spadek i odbicie oraz
moment w ktorym juz nie odbija").

Nogi ZBR z swiat_u100 (DEV/SNP/FNL/ONE, 1. noga, U100 na tamten dzien) — sciezka ceny 168 h od wejscia, niezaleznie od
naszego wyjscia. "Wrocila" = zamkniecie godziny >= cena wejscia x (1 + koszt 0,0885%) (funding pominiety, maly).
Kontrola: te same monety, losowa godzina (cena = zamkniecie), 3 losowania na noge.
  1. glebokosc: ile nog zjechalo ponizej -X% (dolek z low), z tych: ile wrocilo w 24/48/72/168 h OD CHWILI zjazdu, mediana
     czasu powrotu, sredni dolek, srednie odbicie od dolka (najwyzsze zamkniecie po dolku / dolek)
  2. czas pod woda: noga na minusie w godzinie T (6..72) i glebokosc wtedy -> ile wraca do 168 h, sredni wynik za 24 h i
     na koniec 72/168 h WZGLEDEM stanu w T (dodatni = trzymac sie oplaca, ujemny = ciac)
  3. to samo w krachu (rynek 12 h <= -8% w ostatnich 24 h przy wejsciu) i bez krachu"""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import swiat_u100 as U
KOSZT = U.KOSZT
H = 168
PROGI = (2, 5, 10, 15, 20, 30, 40)
CZASY = (6, 12, 24, 48, 72)
KUB = ((0, 2), (2, 5), (5, 10), (10, 20), (20, 100))


def sciezki(lista, l, c, n):
    """lista [(j, g0, cena)] -> (LO, CL) [k, H] wzgledem ceny wejscia w %, NaN za koncem danych"""
    LO = np.full((len(lista), H), np.nan); CL = np.full((len(lista), H), np.nan)
    for k, (j, g0, ce) in enumerate(lista):
        b = min(g0 + H, n)
        if b <= g0: continue
        LO[k, :b - g0] = (l[g0:b, j] / ce - 1) * 100; CL[k, :b - g0] = (c[g0:b, j] / ce - 1) * 100
    return LO, CL


def tabela_glebokosc(LO, CL, nz):
    be = KOSZT
    print(f"  [{nz}] n={len(LO)} | prog | ile zjechalo | wrocilo w 24 / 48 / 72 / 168 h od zjazdu | mediana powrotu h | sr. dolek % | sr. odbicie od dolka % | koniec 168 h % (sr / mediana)")
    for x in PROGI:
        pod = LO <= -x; ma = pod.any(axis=1); idx = np.flatnonzero(ma)
        if len(idx) < 20: print(f"     -{x:>2}% | {ma.mean():6.1%} | za malo"); continue
        tz = pod[idx].argmax(axis=1)
        wr = {w: 0 for w in (24, 48, 72, 168)}; czas = []; dol = []; odb = []; kon = []
        for k, t in zip(idx, tz):
            cl = CL[k, t:]; lo = LO[k, t:]
            ok = np.flatnonzero(cl >= be)
            if len(ok):
                czas.append(ok[0])
                for w in wr:
                    if ok[0] < w: wr[w] += 1
            # dolek i odbicie w oknie 72 h od zjazdu
            lw = lo[:72]; cw = cl[:72]
            if np.isfinite(lw).any():
                b = int(np.nanargmin(lw)); dol.append(lw[b])
                po = cw[b:]
                if np.isfinite(po).any(): odb.append(((1 + np.nanmax(po) / 100) / (1 + lw[b] / 100) - 1) * 100)
            f = CL[k][np.isfinite(CL[k])]
            if len(f): kon.append(f[-1])
        m = len(idx)
        print(f"     -{x:>2}% | {ma.mean():6.1%} ({m:5d}) | " + " / ".join(f"{wr[w] / m:5.1%}" for w in wr) +
              f" | {np.median(czas) if czas else float('nan'):5.0f} | {np.mean(dol):+6.1f} | {np.mean(odb):+6.1f} | {np.mean(kon):+6.1f} / {np.median(kon):+6.1f}", flush=True)


def tabela_czas(CL, nz):
    print(f"  [{nz}] pod woda w godzinie T | glebokosc w T | n | wraca do zera do 168 h | zmiana za 24 h (sr / mediana) | koniec 72 h wzgl. T | koniec 168 h wzgl. T")
    for T in CZASY:
        v = CL[:, T]
        for a, b in KUB:
            s = np.flatnonzero((v <= -a) & (v > -b) & (v < KOSZT))
            if len(s) < 20: continue
            wr = np.mean([(CL[k, T:] >= KOSZT).any() for k in s])
            d24 = CL[s, min(T + 24, H - 1)] - v[s]
            k72 = CL[s, 71] - v[s] if T < 71 else np.full(len(s), np.nan)
            k168 = CL[s, H - 1] - v[s]
            print(f"     T={T:>2} h | -{a:>2}..-{b:<3}% | {len(s):5d} | {wr:6.1%} | {np.nanmean(d24):+6.2f} / {np.nanmedian(d24):+6.2f} | "
                  f"{np.nanmean(k72):+6.2f} | {np.nanmean(k168):+6.2f}", flush=True)


def main():
    Wd = U.zbuduj(); P, S, n, od, M = Wd["P"], Wd["S"], Wd["n"], Wd["od"], Wd["M"]
    l, c = S["l"], S["cz"]; blok = Wd["blok"]
    rng = np.random.default_rng(7)
    for zr in ("DEV", "SNP", "FNL", "ONE", "RAZEM"):
        E = [e for e in P if (e["sys"] == zr or (zr == "RAZEM" and e["sys"] in U.SYS4))]
        if not E: continue
        lista = [(e["j"], int(np.ceil(e["t1"])), e["ce1"]) for e in E]
        kr = np.array([bool(blok[min(int(e["t1"]), n - 1)]) for e in E])
        LO, CL = sciezki(lista, l, c, n)
        print(f"\n######## {zr}: {len(E)} nog (w krachu {kr.sum()})", flush=True)
        tabela_glebokosc(LO, CL, "nasze wejscia")
        if zr == "RAZEM":
            if kr.sum() >= 50: tabela_glebokosc(LO[kr], CL[kr], "wejscia w krachu")
            tabela_glebokosc(LO[~kr], CL[~kr], "wejscia bez krachu")
        tabela_czas(CL, "nasze wejscia")
        if zr == "RAZEM" and kr.sum() >= 50: tabela_czas(CL[kr], "wejscia w krachu")
        # kontrola: te same monety, losowa godzina w uniwersum
        L2 = []
        for (j, g0, _) in lista:
            for _ in range(3):
                for _ in range(20):
                    t = int(rng.integers(max(od, 1), n - 1))
                    if M[t, j] and np.isfinite(c[t - 1, j]): L2.append((j, t, c[t - 1, j])); break
        LO2, CL2 = sciezki(L2, l, c, n)
        tabela_glebokosc(LO2, CL2, "KONTROLA losowa godzina")
        if zr == "RAZEM": tabela_czas(CL2, "KONTROLA losowa godzina")


if __name__ == "__main__":
    main()
