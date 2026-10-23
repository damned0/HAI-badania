#!/usr/bin/env python3
"""SMC JAKO DODATEK DO ZBR: SFP-FILTR i FVG-TRZYMANIE (2026-10-23, koncepty 1 i 2 przyslane przez uzytkownika).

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
    def bary(TF):
        nb = n // TF; sl = slice(0, nb * TF)
        H = np.nanmax(h[sl].reshape(nb, TF, J), axis=1); L = np.nanmin(l[sl].reshape(nb, TF, J), axis=1)
        C = c[TF - 1:nb * TF:TF]; O = np.vstack([np.full((1, J), np.nan), C[:-1]]); return H, L, C, O, nb
    def sfp_konce(TF, N=2):
        """dla kazdej monety: posortowane godziny ZAMKNIECIA swiec z bycze SFP"""
        H, L, C, O, nb = bary(TF); rg = pd.DataFrame(H - L).rolling(14, min_periods=10).mean().to_numpy(); out = {}
        for j in range(J):
            lv, zl, ev = None, True, []
            for k in range(2 * N, nb):
                i = k - N; okno = L[i - N:i + N + 1, j]
                if np.isfinite(okno).all() and L[i, j] == okno.min() and (okno == L[i, j]).sum() == 1: lv, zl = L[i, j], False
                if lv is None or zl or not np.isfinite(L[k, j]): continue
                if L[k, j] < lv:
                    zl = True
                    if C[k, j] > lv and O[k, j] > lv and np.isfinite(rg[k - 1, j]) and lv - L[k, j] >= 0.3 * rg[k - 1, j]:
                        ev.append((k + 1) * TF)                                   # godzina, od ktorej SFP jest znane
            out[j] = np.array(ev)
        return out
    def fvg_strefy(TF=4):
        H, L, C, O, nb = bary(TF); out = {}
        for j in range(J):
            k = np.flatnonzero(H[:-2, j] < L[2:, j]) + 2
            out[j] = [((kk + 1) * TF, H[kk - 2, j], L[kk, j]) for kk in k]
        return out
    SF = {("4h", 3): None, ("4h", 6): None, ("1d", 1): None, ("1d", 2): None}
    s4, s1 = sfp_konce(4), sfp_konce(24)
    def swiezy(e, TF, W):
        ev = (s4 if TF == "4h" else s1)[e["j"]]; tf = 4 if TF == "4h" else 24
        if not len(ev): return False
        hh = int(np.floor(e["t1"])); k = np.searchsorted(ev, hh, side="right") - 1      # ostatnie SFP znane przed godzina wypelnienia
        return k >= 0 and hh - ev[k] < W * tf
    FV = fvg_strefy()
    def w_fvg(e):
        hh = int(np.floor(e["t1"])); p = e["ce1"]
        for koniec, a, b in FV[e["j"]]:
            if koniec > hh: break
            if hh - koniec <= 30 * 4 and a <= p <= b * 1.01: return True
        return False
    oznacz = {k: {e["i"] for e in P if swiezy(e, *k)} for k in SF}
    fv = {e["i"] for e in P if w_fvg(e)}
    for k, s in oznacz.items():
        print(f"  swieze SFP {k[0]} W{k[1]}: {len(s)} nog z {len(P)} ({len(s) / len(P):.1%}); wg zrodla " +
              ", ".join(f"{z_} {sum(1 for i in s if P[i]['sys'] == z_)}" for z_ in SYS4 + ['HYB']), flush=True)
    print(f"  FVG 4h przy wypelnieniu: {len(fv)} nog ({len(fv) / len(P):.1%})")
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
    print("\n################ 1A/1D. SFP JAKO TWARDY FILTR (bez swiezego SFP -> nie wchodzimy)")
    for k, s in oznacz.items():
        nie = {e["i"] for e in P} - s
        for nzw, zr in (("1A wszystkie", None), ("1D DEV+FNL", {"DEV", "FNL"})):
            w = U.graj(Wd, P, SYS4, mnoz_t=mn(nie, 0.0, zr), **EK)
            kon = [U.graj(Wd, P, SYS4, mnoz_t=mn({e["i"] for e in P} - losowo(s), 0.0, zr), **EK) for _ in range(3)]
            wiersz(f"{nzw}, SFP {k[0]} W{k[1]}", w, kon)
    print("\n################ 1B. SFP JAKO MIEKKI FILTR (wieksza stawka)")
    for k, s in oznacz.items():
        for m in (1.25, 1.5):
            w = U.graj(Wd, P, SYS4, mnoz_t=mn(s, m), **EK)
            kon = [U.graj(Wd, P, SYS4, mnoz_t=mn(losowo(s), m), **EK) for _ in range(5)]
            wiersz(f"1B SFP {k[0]} W{k[1]} x{m}", w, kon)
    for pr in (4.1, 4.2):
        wiersz(f"ODNIESIENIE: stawka {pr}% wszystkim", U.graj(Wd, P, SYS4, proc=pr, **EK))
    print("\n################ 2. FVG 4H -> DLUZSZE TRZYMANIE")
    def przedluz(e, E):
        hh = int(np.ceil(e["wyj"] + E))
        if hh > n - 1: return e
        cn = c[hh - 1, e["j"]]
        if not np.isfinite(cn): return e
        f = dict(e, wyj=float(hh)); f["r1"] = (cn / e["ce1"] - 1) * 100 - KOSZT - fund(e["j"], e["t1"], hh)
        if e.get("t2") is not None and e.get("ce2"): f["r2"] = (cn / e["ce2"] - 1) * 100 - KOSZT - fund(e["j"], e["t2"], hh)
        return f
    for E in (12, 24):
        w = U.graj(Wd, [przedluz(e, E) if e["i"] in fv else e for e in P], SYS4, **EK)
        kon = []
        for _ in range(5):
            ls = losowo(fv); kon.append(U.graj(Wd, [przedluz(e, E) if e["i"] in ls else e for e in P], SYS4, **EK))
        wiersz(f"2 FVG 4h -> +{E} h", w, kon)
    print(f"(czas {time.time() - Wd['t_']:.0f} s)")


if __name__ == "__main__":
    main()
