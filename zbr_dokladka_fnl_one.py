#!/usr/bin/env python3
"""DOKLADKA DLA FNL I ONE (2026-10-22, DeepSeek runda 2 "catcher kontynuacji", "Puść").

Swiat i portfel: swiat_u100 (wdrozony ZBR 21.10, +59,0 / +59,4 %/rok). Dzis dokladke maja tylko DEV i SNP.
Noga 2 po wypelnieniu nogi 1 FNL/ONE: limit glebiej, wazny do wyjscia nogi 1, wyjscie razem z noga 1 (ta sama cena).
  FNL: limit 2 = zamkniecie 5m z chwili zlecenia x (1 - g2), g2 14% / 18% (noga 1 = 10%); dolek 5m od swiecy wypelnienia.
  ONE: limit 2 = limit 1 x (1 - x), x 4% / 8%; brak historycznych 1m -> dolki 5m od NASTEPNEJ swiecy 5m po wejsciu (ostrozniej).
  stawka nogi 2: x1 (50) / x2 (100) wzgledem nogi 1 (DEV ma x2). Model C: dolek <= limit x (1 - ost), koszt KOSZT, funding.
Warianty ustalone przed pomiarem + 2 polaczenia: (FNL 14% x1 + ONE 4% x1), (FNL 14% x2 + ONE 4% x2).
KONTROLA: ta sama liczba nog 2 na tych samych pozycjach, ale kupione po zamknieciu LOSOWEJ swiecy 5m w czasie trzymania
(cena rynkowa) — czy liczy sie glebokosc, czy tylko dolozenie pieniedzy w trakcie. 5 losowan.
"""
import os, sys, time
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import swiat_u100 as U
m5, z = U.m5, U.z
SYS4 = U.SYS4; KOSZT, HMS, B = z.KOSZT, z.HMS, m5.B
OST = {"FNL": 0.0075, "ONE": 0.00375}


def main():
    Wd = U.zbuduj(); P, idx, n, fund = Wd["P"], Wd["idx"], Wd["n"], Wd["fund"]; kol = Wd["kol"]
    t0 = idx[0].value // 10 ** 6
    D5 = {}
    for j in sorted({e["j"] for e in P if e["sys"] in ("FNL", "ONE")}):
        if os.path.exists(f"{m5.SP}/m5/{kol[j]}.parquet"):
            r = m5.wczytaj(kol[j])
            if r is not None: D5[j] = r
    g5 = lambda h: int((h * HMS + t0) // B)                    # globalny indeks swiecy 5m zawierajacej chwile h
    # dla kazdej nogi FNL/ONE: zakres swiec 5m do szukania nogi 2 i cena wyjscia (bez fundingu)
    INF = {}
    for e in P:
        if e["sys"] not in ("FNL", "ONE") or e["j"] not in D5: continue
        b0, lo, cl = D5[e["j"]]
        a = g5(e["t1"]) - b0 + (1 if e["sys"] == "ONE" else 0)
        b = g5(e["wyj"]) - b0 - (1 if e["sys"] == "FNL" else 0)    # FNL: wyj = koniec swiecy wyjscia
        if a < 0 or b >= len(lo) or b < a: continue
        r_raw = e["r1"] + fund(e["j"], e["t1"], e["wyj"])
        INF[e["i"]] = (a, b, e["ce1"] * (1 + (r_raw + KOSZT) / 100))
    print(f"  nogi z danymi 5m: FNL {sum(1 for e in P if e['i'] in INF and e['sys'] == 'FNL')}, ONE {sum(1 for e in P if e['i'] in INF and e['sys'] == 'ONE')}", flush=True)

    def z_dokladka(par, kontrola=None):
        """par: {sys: (glebokosc, w2)}; kontrola: rng -> noga 2 po cenie losowej swiecy (tylko tam, gdzie prawdziwa by weszla)"""
        Q, ile = [], {}
        for e in P:
            if e["sys"] in par and e["i"] in INF:
                g, w2 = par[e["sys"]]; a, b, wy = INF[e["i"]]; b0, lo, cl = D5[e["j"]]
                lim2 = e["ce1"] / 0.90 * (1 - g) if e["sys"] == "FNL" else e["ce1"] * (1 - g)
                ok = lo[a:b + 1] <= lim2 * (1 - OST[e["sys"]]); k = int(np.argmax(ok)) if len(ok) else 0
                if len(ok) and ok[k]:
                    if kontrola is not None:
                        k = int(kontrola.integers(0, b - a + 1)); lim2 = float(cl[a + k])
                        if not np.isfinite(lim2): Q.append(e); continue
                    t2 = ((b0 + a + k + 1) * B - t0) / HMS            # koniec swiecy, w ktorej noga 2 weszla
                    t2 = min(t2, e["wyj"] - 1e-6)
                    r2 = (wy / lim2 - 1) * 100 - KOSZT - fund(e["j"], t2, e["wyj"])
                    e = dict(e, t2=t2, r2=r2, w2=float(w2), ce2=lim2, m2=e["m1"]); ile[e["sys"]] = ile.get(e["sys"], 0) + 1
            Q.append(e)
        return Q, ile
    w0 = U.graj(Wd, P, SYS4)
    print(f"\n  wariant | {U.NAGL} | vs dzis: rok / WR / TxPD / spadek / najg. 45 d | nog 2 | KONTROLA losowa swieca (5x): rok, lepszy x/5")
    print(f"  {'dzis':<34} | {U.linia(w0)}", flush=True)
    rr = np.random.default_rng(7)
    WAR = [(f"FNL {g:.0%} x{w // 50}", {"FNL": (g, w)}) for g in (0.14, 0.18) for w in (50, 100)]
    WAR += [(f"ONE {g:.0%} x{w // 50}", {"ONE": (g, w)}) for g in (0.04, 0.08) for w in (50, 100)]
    WAR += [("FNL 14% x1 + ONE 4% x1", {"FNL": (0.14, 50), "ONE": (0.04, 50)}),
            ("FNL 14% x2 + ONE 4% x2", {"FNL": (0.14, 100), "ONE": (0.04, 100)})]
    for nz, par in WAR:
        Q, ile = z_dokladka(par); w = U.graj(Wd, Q, SYS4)
        kon = [U.graj(Wd, z_dokladka(par, rr)[0], SYS4) for _ in range(5)]
        print(f"  {nz:<34} | {U.linia(w)} | {w['cagr'] - w0['cagr']:+5.1f} / {(w['tr'] - w0['tr']) * 100:+4.1f} / {w['txpd'] - w0['txpd']:+5.2f} / "
              f"{w['dd_ch'] - w0['dd_ch']:+5.1f} / {w['najg'] - w0['najg']:+5.1f} | {ile} | "
              f"{np.mean([k['cagr'] for k in kon]):+6.1f}, {sum(w['cagr'] > k['cagr'] for k in kon)}/5", flush=True)
        tx = w["txdf"]; t0_ = w0["txdf"]
        print(f"      lata (USDT vs dzis): " + ", ".join(f"{y} {v:+.0f}" for y, v in
              (tx.groupby(idx[np.clip(tx.pl.astype(int), 0, n - 1)].year).pnl.sum() -
               t0_.groupby(idx[np.clip(t0_.pl.astype(int), 0, n - 1)].year).pnl.sum()).items()), flush=True)
    print(f"(czas {time.time() - Wd['t_']:.0f} s)")


if __name__ == "__main__":
    main()
