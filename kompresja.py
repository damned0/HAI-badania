#!/usr/bin/env python3
"""KNOT PO KOMPRESJI ZMIENNOSCI (2026-10-23, "Sprawdz"; na bazie smc_filtr.py). K1: sr. zakres 24 h <= 0,6 x poprzednie 144 h; K2: zakres 24 h w dolnych 20% wlasnych 30 dni (zamkniete swiece przed wypelnieniem). Filtr / odwrotny filtr / stawka x1,25-1,5 vs rowna podwyzka, kontrola losowa.\n\nPOPRZEDNIO: SMC JAKO DODATEK DO ZBR: SFP-FILTR i FVG-TRZYMANIE (2026-10-23, koncepty 1 i 2 przyslane przez uzytkownika).

Odniesienie: ZBR jak dzis (C: 40+40 x 0,25, krach, dokladka FNL 18%). Cechy liczone WYLACZNIE z swiec TF zamknietych przed godzina
wypelnienia nogi 1 (swieca, w ktorej limit sie wypelnia, jeszcze trwa — inaczej przeciek chwili).
 SFP bycze: fraktal N=2 na TF (4h / 1d, z swiec 1h od 00 UTC); pierwsze zejscie pod niezlamany dolek o >= 0,3 x sr. zakres 14 swiec TF,
   otwarcie i zamkniecie swiecy z powrotem nad poziomem. "Swieze" = SFP w ostatnich W zamknietych swiecach (4h: W 3 / 6; 1d: W 1 / 2).
 FVG bycze 4h: high[i-2] < low[i]; strefa [high[i-2], low[i]], wiek <= 30 swiec; wypelnienie w strefie albo do 1% nad nia.
Warianty (ustalone przed pomiarem):
 1A twardy filtr: tylko nogi ze swiezym SFP (wszystkie zrodla) | 1D twardy tylko dla DEV+FNL
 1B miekki: noga ze swiezym SFP x1,25 / x1,5 (obie nogi); ODNIESIENIE: rowna podwyzka stawki o ten sam dodatkowy kapital
 2  FVG: noga z FVG trzymana dluzej +12 / +24 h (wyjscie po zamknieciu 1h)
KONTROLA (5x): ten sam odsetek nog z kazdego zrodla w kazdym miesiacu oznaczony losowo (filtr / mnoznik / przedluzenie).
"""
import os, sys, time
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import swiat_u100 as U
m5, z = U.m5, U.z
SYS4 = U.SYS4; KOSZT, HMS, B = z.KOSZT, z.HMS, m5.B
EK = dict(ekstra=dict(E=40, m=0.25, usd=0.0))


def main():
    Wd = U.zbuduj(); P, S, idx, n, fund, od, kol = Wd["P"], Wd["S"], Wd["idx"], Wd["n"], Wd["fund"], Wd["od"], Wd["kol"]
    c, h, l = S["c"], S["h"], S["l"]; J = c.shape[1]; kr = Wd["krach"]; rr = np.random.default_rng(23)
    t0 = idx[0].value // 10 ** 6; g5 = lambda x: int((x * HMS + t0) // B)
    # dokladka FNL 18% jak na zywo (zbr_pelny)
    Q = []
    for e in P:
        if e["sys"] == "FNL" and os.path.exists(f"{m5.SP}/m5/{kol[e['j']]}.parquet"):
            r = m5.wczytaj(kol[e["j"]])
            if r is not None:
                b0, lo, cl = r; a = g5(e["t1"]) - b0; b = g5(e["wyj"]) - b0 - 1
                if 0 <= a <= b < len(lo):
                    wy = e["ce1"] * (1 + (e["r1"] + fund(e["j"], e["t1"], e["wyj"]) + KOSZT) / 100)
                    lim2 = e["ce1"] / 0.90 * 0.82; ok = lo[a:b + 1] <= lim2 * (1 - 0.0075)
                    if ok.any():
                        k = int(np.argmax(ok)); t2 = min(((b0 + a + k + 1) * B - t0) / HMS, e["wyj"] - 1e-6)
                        e = dict(e, t2=t2, r2=(wy / lim2 - 1) * 100 - KOSZT - fund(e["j"], t2, e["wyj"]), w2=100.0, ce2=lim2, m2=e["m1"])
        Q.append(e)
    P = [dict(e, i=i) for i, e in enumerate(Q)]
    rg = pd.DataFrame((h - l) / c)
    r24 = rg.rolling(24, min_periods=20).mean(); r144 = rg.shift(24).rolling(144, min_periods=100).mean()
    pct = r24.rolling(720, min_periods=500).rank(pct=True)
    r24, r144, pct = r24.to_numpy(), r144.to_numpy(), pct.to_numpy()
    def kompr(e, typ):
        t = int(np.floor(e["t1"])) - 1                                   # ostatnia ZAMKNIETA swieca przed godzina wypelnienia
        if t < 0: return False
        if typ == "K1": return np.isfinite(r24[t, e["j"]]) and r24[t, e["j"]] <= 0.6 * r144[t, e["j"]]
        return np.isfinite(pct[t, e["j"]]) and pct[t, e["j"]] <= 0.20
    oznacz = {k: {e["i"] for e in P if kompr(e, k)} for k in ("K1", "K2")}
    for k, s_ in oznacz.items():
        print(f"  {k}: {len(s_)} nog z {len(P)} ({len(s_) / len(P):.1%}); wg zrodla " + ", ".join(f"{z_} {sum(1 for i in s_ if P[i]['sys'] == z_)}" for z_ in SYS4 + ['HYB']), flush=True)
        for z_ in ("DEV", "FNL", "ONE"):
            a_ = [e["r1"] for e in P if e["sys"] == z_ and e["i"] in s_]; b_ = [e["r1"] for e in P if e["sys"] == z_ and e["i"] not in s_]
            if a_: print(f"      {z_}: po kompresji sr. {np.mean(a_):+.2f}% (n {len(a_)}) vs reszta {np.mean(b_):+.2f}% (n {len(b_)})")
    mies = {e["i"]: (e["sys"], idx[min(int(e["t1"]), n - 1)].strftime("%Y-%m")) for e in P}
    def losowo(zb):
        """ten sam odsetek w kazdym (zrodlo, miesiac)"""
        grp = {}
        for i, g in mies.items(): grp.setdefault(g, []).append(i)
        out = set()
        for g, ii in grp.items():
            k = sum(1 for i in ii if i in zb)
            if k: out |= set(rr.choice(ii, size=k, replace=False).tolist())
        return out
    w0 = U.graj(Wd, P, SYS4, **EK)
    yy = lambda w: w["txdf"].groupby(idx[np.clip(w["txdf"].pl.astype(int), 0, n - 1)].year).pnl.sum()
    def wiersz(nz, w, kon=None):
        d = f" | KONTROLA losowa: rok {np.mean([k['cagr'] for k in kon]):+.1f} (lepszy {sum(w['cagr'] > k['cagr'] for k in kon)}/{len(kon)})" if kon else ""
        print(f"  {nz:<40} | {U.linia(w)} | vs C: rok {w['cagr'] - w0['cagr']:+5.1f} / WR {(w['tr'] - w0['tr']) * 100:+4.1f} / TxPD {w['txpd'] - w0['txpd']:+5.2f} / "
              f"spadek {w['dd_ch'] - w0['dd_ch']:+5.1f} / najg. 45 d {w['najg'] - w0['najg']:+5.1f}{d}\n      lata USDT vs C: "
              + ", ".join(f"{y} {v:+.0f}" for y, v in (yy(w) - yy(w0)).items()), flush=True)
    print(f"\n  wariant | {U.NAGL}\n  {'C = ZBR dzis':<40} | {U.linia(w0)}", flush=True)
    mn = lambda zb, m, zr=None: (lambda e, czas: kr(e, czas) * ((m if e["i"] in zb else 1.0) if (zr is None or e["sys"] in zr) else 1.0))
    print("\n################ FILTR: tylko knoty po kompresji")
    for k, s_ in oznacz.items():
        nie = {e["i"] for e in P} - s_
        w = U.graj(Wd, P, SYS4, mnoz_t=mn(nie, 0.0), **EK)
        wiersz(f"tylko po kompresji {k}", w, [U.graj(Wd, P, SYS4, mnoz_t=mn({e["i"] for e in P} - losowo(s_), 0.0), **EK) for _ in range(3)])
        w = U.graj(Wd, P, SYS4, mnoz_t=mn(s_, 0.0), **EK)
        wiersz(f"BEZ knotow po kompresji {k}", w, [U.graj(Wd, P, SYS4, mnoz_t=mn(losowo(s_), 0.0), **EK) for _ in range(3)])
    print("\n################ STAWKA: knot po kompresji x1,25 / x1,5")
    for k, s_ in oznacz.items():
        for m in (1.25, 1.5):
            wiersz(f"{k} x{m}", U.graj(Wd, P, SYS4, mnoz_t=mn(s_, m), **EK), [U.graj(Wd, P, SYS4, mnoz_t=mn(losowo(s_), m), **EK) for _ in range(5)])
    for pr in (4.1, 4.2, 4.4):
        wiersz(f"ODNIESIENIE: stawka {pr}% wszystkim", U.graj(Wd, P, SYS4, proc=pr, **EK))
    print(f"(czas {time.time() - Wd['t_']:.0f} s)")


if __name__ == "__main__":
    main()
