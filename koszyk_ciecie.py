#!/usr/bin/env python3
"""KOSZYK SNP W JEDNYM SALDZIE + CIECIE SLABYCH NOG (2026-10-24, "Przelicz to co mamy do przeliczenia").
 1 KOSZYK: jedno saldo 1000; koszyk glowny (DEV/FNL/ONE) = (1-k) salda: stawka 4% x (1-k), pulap (1-k) x saldo, 40+40 miejsc;
   koszyk SNP = k salda: stawka 4% x k, pulap k x saldo; SNP moze stac OBOK nogi z koszyka glownego na tej samej monecie (na gieldzie jedna,
   wieksza pozycja; czesc SNP zamykana czesciowo o swoim czasie). Liczone jako dwa portfele na wspolnym saldzie poczatkowym, wynik zsumowany.
   Odniesienia: C (dzis), koszyk glowny sam + gotowka.
 2 CIECIE: noga DEV/SNP/FNL/ONE, na zamknieciu H = 3 / 6 h po godzinie wypelnienia cena <= limit x (1 - X), X = 5 / 7% -> wyjscie po tym zamknieciu
   (koszt jak zawsze, noga 2 wypelniona wczesniej wychodzi razem, pozniejsza przepada). Kontrola: tyle samo losowych nog (zrodlo, miesiac) zamknietych po H h.
"""

import os, sys, time
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import swiat_u100 as U
m5, z = U.m5, U.z
SYS4 = U.SYS4; KOSZT, HMS, B = z.KOSZT, z.HMS, m5.B
EK = dict(ekstra=dict(E=40, m=0.25, usd=0.0))
TU = os.path.dirname(os.path.abspath(__file__))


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
    w0 = U.graj(Wd, P, SYS4, **EK)
    yy = lambda w: w["txdf"].groupby(idx[np.clip(w["txdf"].pl.astype(int), 0, n - 1)].year).pnl.sum()
    def wiersz(nz, w, kon=None):
        d = f" | KONTROLA losowa: rok {np.mean([k['cagr'] for k in kon]):+.1f} (lepszy {sum(w['cagr'] > k['cagr'] for k in kon)}/{len(kon)})" if kon else ""
        print(f"  {nz:<44} | {U.linia(w)} | vs C: rok {w['cagr'] - w0['cagr']:+5.1f} / WR {(w['tr'] - w0['tr']) * 100:+4.1f} / TxPD {w['txpd'] - w0['txpd']:+5.2f} / "
              f"spadek {w['dd_ch'] - w0['dd_ch']:+5.1f} / najg. 45 d {w['najg'] - w0['najg']:+5.1f}{d}\n      lata USDT vs C: "
              + ", ".join(f"{y} {v:+.0f}" for y, v in (yy(w) - yy(w0)).items()), flush=True)
    print(f"\n  wariant | {U.NAGL}\n  {'C = ZBR dzis':<44} | {U.linia(w0)}", flush=True)
    mies = {e["i"]: (e["sys"], idx[min(int(e["t1"]), n - 1)].strftime("%Y-%m")) for e in P}
    grp = {}
    for i, g in mies.items(): grp.setdefault(g, []).append(i)
    def losowo(zb):
        out = set()
        for g, ii in grp.items():
            k = sum(1 for i in ii if i in zb)
            if k: out |= set(rr.choice(ii, size=k, replace=False).tolist())
        return out
    mn = lambda zb, m: (lambda e, czas: kr(e, czas) * (m if e["i"] in zb else 1.0))


    SYS3 = ["DEV", "FNL", "ONE"]; dzien = idx.normalize(); lat = (n - od) / 24 / 365
    def metryki(txs):
        tx = pd.concat(txs); tx = tx.sort_values("pl"); cum = tx.pnl.cumsum().to_numpy(); eq = 1000 + cum
        dd = (eq / np.maximum.accumulate(np.r_[1000, eq])[1:] - 1).min() * 100
        m = tx.groupby(idx[np.clip(tx.pl.astype(int), 0, n - 1)].to_period("M")).pnl.sum() / 10
        o45 = [tx[(tx.pl >= a) & (tx.pl < b)].pnl.sum() / 10 for a, b in Wd["okna"]]
        y = tx.groupby(idx[np.clip(tx.pl.astype(int), 0, n - 1)].year).pnl.sum() / 10
        d_ = tx.groupby(dzien[np.clip(tx.pl.astype(int), 0, n - 1)]).pnl.sum().reindex(pd.date_range(dzien[od], dzien[-1]), fill_value=0) / 1000
        return dict(rok=tx.pnl.sum() / 10 / lat, wr=(tx.pnl > 0).mean() * 100, txpd=len(tx) / ((n - od) / 24), dd=dd, m_min=m.min(), o45=min(o45),
                    sh=d_.mean() / d_.std() * np.sqrt(365), lata=y)
    def lin(nz, M_):
        print(f"  {nz:<42} | rocznie {M_['rok']:+6.1f}% | WR {M_['wr']:4.1f}% | TxPD {M_['txpd']:4.2f} | spadek {M_['dd']:6.1f}% | najg. 45 d {M_['o45']:+6.1f}% | "
              f"najg. miesiac {M_['m_min']:+6.1f}% | Sharpe dzienny {M_['sh']:.2f} | lata: " + ", ".join(f"{y_} {v_:+.0f}" for y_, v_ in M_["lata"].items()), flush=True)
    print("\n################ 1: KOSZYK SNP W JEDNYM SALDZIE")
    lin("C = ZBR dzis (DEV+SNP+FNL+ONE razem)", metryki([w0["txdf"]]))
    for k in (0.15, 0.20, 0.25, 0.30):
        wa = U.graj(Wd, P, SYS3, proc=4.0 * (1 - k), pulap_mn=1 - k, **EK)
        wb = U.graj(Wd, P, ["SNP"], proc=4.0 * k, pulap_mn=k, **EK)
        lin(f"koszyk SNP {k:.0%} (glowny {1 - k:.0%})", metryki([wa["txdf"], wb["txdf"]]))
        lin(f"   odniesienie: glowny {1 - k:.0%} + {k:.0%} gotowki", metryki([wa["txdf"]]))
    wsn = U.graj(Wd, P, ["SNP"], **EK); lin("   SNP sam na calym saldzie", metryki([wsn["txdf"]]))

    print("\n################ 2: CIECIE SLABYCH NOG po H h, gdy <= limit x (1 - X)")
    def przepisz(e, t_wyj):
        px = c[t_wyj, e["j"]]; tw = t_wyj + 1.0
        if not np.isfinite(px) or tw >= e["wyj"]: return e
        q = dict(e, wyj=tw, r1=(px / e["ce1"] - 1) * 100 - KOSZT - fund(e["j"], e["t1"], tw))
        if e.get("t2") is not None:
            if e["t2"] < tw: q["r2"] = (px / e["ce2"] - 1) * 100 - KOSZT - fund(e["j"], e["t2"], tw)
            else: q["t2"] = None
        return q
    for zr in (("FNL", "ONE"), ("DEV", "SNP", "FNL", "ONE")):
        for H_ in (3, 6):
            for X in (0.05, 0.07):
                Pn = list(P); zm = set(); prz = []; po = []
                for e in P:
                    if e["sys"] not in zr: continue
                    t = int(np.floor(e["t1"])) + H_
                    if t + 1.0 < e["wyj"] and np.isfinite(c[t, e["j"]]) and c[t, e["j"]] <= e["ce1"] * (1 - X):
                        q = przepisz(e, t)
                        if q is not e: Pn[e["i"]] = q; zm.add(e["i"]); prz.append(e["r1"]); po.append(q["r1"])
                kon = []
                for _ in range(3):
                    Pk = list(P)
                    for g, ii in grp.items():
                        kk = sum(1 for i in ii if i in zm)
                        if kk:
                            for i in rr.choice(ii, size=kk, replace=False):
                                e = P[i]; t = int(np.floor(e["t1"])) + H_
                                if t + 1.0 < e["wyj"]: Pk[i] = przepisz(e, t)
                    kon.append(U.graj(Wd, Pk, SYS4, **EK))
                print(f"  {'+'.join(zr)} H {H_} h X {X:.0%}: ciete {len(zm)} nog; ich wynik bez ciecia sr. {np.mean(prz):+.2f}% -> po cieciu {np.mean(po):+.2f}% "
                      f"(z nich wrocilo na plus bez ciecia {np.mean(np.array(prz) > 0):.0%})", flush=True)
                wiersz(f"ciecie {'+'.join(zr)} H{H_} X{X:.0%}", U.graj(Wd, Pn, SYS4, **EK), kon)
    print(f"(czas {time.time() - Wd['t_']:.0f} s)")


if __name__ == "__main__":
    main()
