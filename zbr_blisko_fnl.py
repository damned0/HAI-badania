#!/usr/bin/env python3
""""PRAWIE TRAFIONE" ZLECENIE FNL PRZESTAWIONE GLEBIEJ (2026-10-23, DeepSeek runda 2 "near-miss", "Tak zrób pomiar drugiej opcji").

Swiat i portfel: swiat_u100 (wdrozony ZBR 21.10). Zmieniamy TYLKO generator nog FNL (jak zbr_wfv_doktryn.nogi_fnl: limit 10%
pod zamknieciem 5m, wazny 48 swiec, trzymanie 144 swiece, model C ost 0,75%).
Regula: pierwsza swieca 5m w waznosci, ktorej dolek zszedl na <= limit x (1 + X), ale zlecenie sie NIE wypelnilo
(dolek > limit x (1 - ost)) i wczesniej tez nie -> zlecenie przestawione na limit x (1 - Y), od NASTEPNEJ swiecy,
wazne do konca pierwotnej waznosci ("reszta") albo 48 swiec od przestawienia ("nowe 4 h"). Pierwotny limit przepada
(jesli cena wroci i go przebije, ale nie dojdzie do glebszego — tracimy to wejscie: to jest koszt reguly).
Siatka ustalona przed pomiarem: X 1% / 2%, Y 3% / 5%, waznosc reszta / nowe 4 h.
KONTROLA (5 losowan): tyle samo przestawien, ale na LOSOWYCH zleceniach w losowej swiecy waznosci (przed wypelnieniem),
ta sama glebokosc i waznosc — czy liczy sie sygnal "prawie trafione", czy samo poglebienie czesci zlecen.
"""
import os, sys, time
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import swiat_u100 as U
m5, z = U.m5, U.z
SYS4 = U.SYS4; KOSZT, HMS, B = z.KOSZT, z.HMS, m5.B
OST, GLEB, H5, WA = 0.0075, 0.10, 144, 48


def main():
    Wd = U.zbuduj(); P, idx, n, fund, M = Wd["P"], Wd["idx"], Wd["n"], Wd["fund"], Wd["M"]; kol = Wd["kol"]
    t0 = idx[0].value // 10 ** 6; od = Wd["od"]
    D5 = {}
    for j, s in enumerate(kol):
        if os.path.exists(f"{m5.SP}/m5/{s}.parquet"):
            r = m5.wczytaj(s)
            if r is not None: D5[j] = r
    reszta = [e for e in P if e["sys"] != "FNL"]

    def nogi(X=None, Y=None, nowe=False, los=None, p=0.0):
        out, st = [], dict(zlec=0, przest=0, wyp_przest=0)
        for j, (b0, lo, cl) in D5.items():
            N = len(cl); t = 0
            while t < N - WA - 1:
                c0 = cl[t]
                if not np.isfinite(c0): t += 1; continue
                tz = ((b0 + t + 1) * B - t0) / HMS
                w_uni = 0 <= int(tz) < n and M[int(tz), j]
                lim = c0 * (1 - GLEB); okno = lo[t + 1:t + 1 + WA]
                f = okno <= lim * (1 - OST); kf = int(np.argmax(f)) if f.any() else None
                kb = None
                if los is None and X is not None:
                    bl = (okno <= lim * (1 + X)) & ~f
                    if bl.any():
                        k_ = int(np.argmax(bl))
                        if kf is None or k_ < kf: kb = k_
                elif los is not None and los.random() < p:
                    kmax = kf if kf is not None else WA
                    if kmax > 0: kb = int(los.integers(0, kmax))
                koniec = t + WA                                      # ostatnia swieca waznosci (indeks)
                if kb is not None:
                    lim = lim * (1 - Y); a = t + 1 + kb + 1
                    b = (t + 1 + kb + WA) if nowe else koniec
                    o2 = lo[a:b + 1] <= lim * (1 - OST)
                    tf = a + int(np.argmax(o2)) if o2.any() else None
                    koniec = b
                    if w_uni: st["przest"] += 1; st["wyp_przest"] += tf is not None
                else:
                    tf = t + 1 + kf if kf is not None else None
                if w_uni: st["zlec"] += 1
                if tf is None: t = koniec; continue
                ex = min(tf + H5, N - 1)
                r_ = (cl[ex] / lim - 1) * 100 - KOSZT; po = lo[tf + 1:ex + 1]; po = po[np.isfinite(po)]
                tfh = ((b0 + tf) * B - t0) / HMS; exh = ((b0 + ex + 1) * B - t0) / HMS
                if np.isfinite(r_) and 0 <= tfh and exh < n and w_uni:
                    e = dict(sys="FNL", j=j, t1=tfh, wyj=exh, r1=r_ - fund(j, tfh, exh), w1=50.0, t2=None, ce1=lim, tz=tz,
                             m1=(min(po.min() if len(po) else lim, lim * (1 - OST)) / lim - 1) * 100)
                    if e["t1"] >= od: out.append(e)
                t = ex
        Q = sorted(reszta + out, key=lambda e: e["t1"])
        for i, e in enumerate(Q): e["i"] = i
        return Q, st, out

    Q0, st0, f0 = nogi()
    w_ref = U.graj(Wd, P, SYS4); w0 = U.graj(Wd, Q0, SYS4)
    print(f"  kontrola generatora: swiat {U.linia(w_ref)} (FNL {sum(e['sys'] == 'FNL' for e in P)})")
    print(f"                       odtw. {U.linia(w0)} (FNL {len(f0)}, zlecen {st0['zlec']})", flush=True)
    sr = lambda f: np.mean([e["r1"] for e in f]) if f else 0.0
    print(f"\n  wariant | {U.NAGL} | vs dzis: rok / WR / TxPD / spadek / najg. 45 d | nog FNL, sr. % | przestawione (wypelnione) | KONTROLA 5x: rok, lepszy x/5")
    rr = np.random.default_rng(11)
    for X in (0.01, 0.02):
        for Y in (0.03, 0.05):
            for nowe in (False, True):
                Q, st, f = nogi(X, Y, nowe); w = U.graj(Wd, Q, SYS4)
                p = st["przest"] / max(st["zlec"], 1)
                kon = [U.graj(Wd, nogi(None, Y, nowe, rr, p)[0], SYS4) for _ in range(5)]
                nz = f"X {X:.0%} Y {Y:.0%} {'nowe 4 h' if nowe else 'reszta'}"
                print(f"  {nz:<26} | {U.linia(w)} | {w['cagr'] - w0['cagr']:+5.1f} / {(w['tr'] - w0['tr']) * 100:+4.1f} / {w['txpd'] - w0['txpd']:+5.2f} / "
                      f"{w['dd_ch'] - w0['dd_ch']:+5.1f} / {w['najg'] - w0['najg']:+5.1f} | {len(f)} vs {len(f0)}, {sr(f):+.2f} vs {sr(f0):+.2f} | "
                      f"{st['przest']} ({st['wyp_przest']}) | {np.mean([k['cagr'] for k in kon]):+6.1f}, {sum(w['cagr'] > k['cagr'] for k in kon)}/5", flush=True)
                tx, t0_ = w["txdf"], w0["txdf"]
                print("      lata (USDT vs dzis): " + ", ".join(f"{y} {v:+.0f}" for y, v in
                      (tx.groupby(idx[np.clip(tx.pl.astype(int), 0, n - 1)].year).pnl.sum() -
                       t0_.groupby(idx[np.clip(t0_.pl.astype(int), 0, n - 1)].year).pnl.sum()).items()), flush=True)
    print(f"(czas {time.time() - Wd['t_']:.0f} s)")


if __name__ == "__main__":
    main()
