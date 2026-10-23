#!/usr/bin/env python3
"""SMC KONCEPT 3: PULA PLYNNOSCI -> DODATKOWE MIEJSCE (2026-10-23, "A ta trojka czemu nie?").

Odniesienie: C = ZBR dzis (40 + 40 dodatkowych x 0,25, krach, dokladka FNL 18%) i B0 = bez dodatkowych miejsc.
Wariant: dodatkowe miejsce TYLKO dla wejscia, ktore "bierze pule" — limit (ce1) ponizej:
  P1 dolka poprzedniego dnia UTC (PDL), P2 ostatniego niezlamanego dolka fraktala 4h (N=2, znany przed godzina wypelnienia), P3 P1 lub P2.
Pozostale wejscia przy braku miejsca/pieniedzy -> jak bez dodatkowych miejsc. KONTROLA (5x): tyle samo dodatkowych miejsc
dopuszczonych losowo (ten sam odsetek nog w kazdym (zrodlo, miesiac)). Ile dodatkowych wejsc wzieto.
"""
import os, sys, time
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import swiat_u100 as U
m5, z = U.m5, U.z
SYS4 = U.SYS4; KOSZT, HMS, B = z.KOSZT, z.HMS, m5.B


def main():
    Wd = U.zbuduj(); P, S, idx, n, fund, kol = Wd["P"], Wd["S"], Wd["idx"], Wd["n"], Wd["fund"], Wd["kol"]
    c, l = S["c"], S["l"]; J = c.shape[1]; rr = np.random.default_rng(29); t0 = idx[0].value // 10 ** 6
    g5 = lambda x: int((x * HMS + t0) // B)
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
    nd = n // 24; PDL = np.full((nd + 1, J), np.nan); PDL[1:nd + 1] = np.nanmin(l[:nd * 24].reshape(nd, 24, J), axis=1)
    nb = n // 4; L4 = np.nanmin(l[:nb * 4].reshape(nb, 4, J), axis=1)
    fr = {}
    for j in range(J):
        ev = []
        for k in range(4, nb):
            i = k - 2; okno = L4[i - 2:i + 3, j]
            if np.isfinite(okno).all() and L4[i, j] == okno.min() and (okno == L4[i, j]).sum() == 1: ev.append(((k + 1) * 4, L4[i, j]))
        fr[j] = ev
    def p1(e):
        d = int(np.floor(e["t1"])) // 24; v = PDL[min(d, nd), e["j"]]
        return np.isfinite(v) and e["ce1"] < v
    def p2(e):
        hh = int(np.floor(e["t1"])); lv = None
        for koniec, poz in fr[e["j"]]:
            if koniec > hh: break
            lv = poz
        if lv is None: return False
        # niezlamany: zadna swieca 1h od potwierdzenia do godziny przed wypelnieniem nie zeszla pod poziom
        return e["ce1"] < lv
    M1 = {e["i"] for e in P if p1(e)}; M2 = {e["i"] for e in P if p2(e)}; M3 = M1 | M2
    for nz, s in (("P1 PDL", M1), ("P2 fraktal 4h", M2), ("P3 P1 lub P2", M3)):
        print(f"  {nz}: {len(s)} nog z {len(P)} ({len(s) / len(P):.0%})")
    mies = {e["i"]: (e["sys"], idx[min(int(e["t1"]), n - 1)].strftime("%Y-%m")) for e in P}
    grp = {}
    for i, g in mies.items(): grp.setdefault(g, []).append(i)
    def losowo(zb):
        out = set()
        for g, ii in grp.items():
            k = sum(1 for i in ii if i in zb)
            if k: out |= set(rr.choice(ii, size=k, replace=False).tolist())
        return out
    def gr(zb=None):
        odrz = []
        war = None if zb is None else (lambda e, czas: e["i"] in zb)
        w = U.graj(Wd, P, SYS4, ekstra=dict(E=40, m=0.25, usd=0.0, war=war), odrz=odrz)
        return w
    w0 = gr(); wb = U.graj(Wd, P, SYS4)
    yy = lambda w: w["txdf"].groupby(idx[np.clip(w["txdf"].pl.astype(int), 0, n - 1)].year).pnl.sum()
    def wiersz(nz, w, kon=None):
        d = f" | KONTROLA losowa: rok {np.mean([k['cagr'] for k in kon]):+.1f} (lepszy {sum(w['cagr'] > k['cagr'] for k in kon)}/{len(kon)})" if kon else ""
        print(f"  {nz:<38} | {U.linia(w)} | vs C: rok {w['cagr'] - w0['cagr']:+5.1f} / WR {(w['tr'] - w0['tr']) * 100:+4.1f} / TxPD {w['txpd'] - w0['txpd']:+5.2f} / "
              f"spadek {w['dd_ch'] - w0['dd_ch']:+5.1f} / najg. 45 d {w['najg'] - w0['najg']:+5.1f}{d}\n      lata USDT vs C: "
              + ", ".join(f"{y} {v:+.0f}" for y, v in (yy(w) - yy(w0)).items()), flush=True)
    print(f"\n  wariant | {U.NAGL}\n  {'C = ZBR dzis (dodatkowe dla wszystkich)':<38} | {U.linia(w0)}")
    wiersz("bez dodatkowych miejsc", wb)
    for nz, s in (("dodatkowe tylko P1 PDL", M1), ("dodatkowe tylko P2 fraktal 4h", M2), ("dodatkowe tylko P3", M3)):
        wiersz(nz, gr(s), [gr(losowo(s)) for _ in range(5)])
    print(f"(czas {time.time() - Wd['t_']:.0f} s)")


if __name__ == "__main__":
    main()
