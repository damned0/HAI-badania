#!/usr/bin/env python3
"""SNP NA OSOBNYM SALDZIE — LATA, WAGI, KONTROLA (2026-10-23, "Ok tak zrób" po audyt5 B).

ZBR bez SNP (DEV/FNL/ONE, 40 miejsc x 4%, pulap = saldo) + SNP sam na osobnym saldzie (40 x 4%), wagi 90/10, 80/20, 70/30
przy tym samym kapitale lacznym; odniesienia: ZBR dzis 100% i ZBR bez SNP + gotowka. Ustalone przed pomiarem:
warunek = zysk/zmiennosc i spadek lepsze od "ZBR bez SNP + gotowka" przy 80/20 na obu gieldach, a zysk w >= 3 z 4 lat
nie gorszy od wariantu z gotowka. KONTROLA: ksiega "losowe SNP" — te same monety i liczba wejsc, losowe godziny
(wejscie rynkowe po zamknieciu, ten sam czas 24 h) x5 — czy pomaga sygnal SNP, czy samo osobne saldo z longami.
"""
import os, sys, time
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import swiat_u100 as U
z = U.z; KOSZT = z.KOSZT


def main():
    Wd = U.zbuduj(); P, S, idx, n, fund, M, od = Wd["P"], Wd["S"], Wd["idx"], Wd["n"], Wd["fund"], Wd["M"], Wd["od"]
    c = S["c"]; rr = np.random.default_rng(41)
    re = lambda Q: [dict(e, i=i) for i, e in enumerate(sorted(Q, key=lambda e: e["t1"]))]
    w0 = U.graj(Wd, P, U.SYS4); wb = U.graj(Wd, P, ["DEV", "FNL", "ONE"])
    SNP = re([dict(e) for e in P if e["sys"] == "SNP"]); ws = U.graj(Wd, SNP, ["SNP"])
    d0, d1 = od // 24, n // 24
    dz = lambda w: w["txdf"].groupby((w["txdf"].pl.astype(float) // 24).astype(int)).pnl.sum().reindex(range(d0, d1), fill_value=0.0).to_numpy() / 1000
    lata = idx[np.clip(np.arange(d0, d1) * 24, 0, n - 1)].year
    def miary(r):
        eq = np.cumsum(r); sz = np.maximum.accumulate(np.concatenate([[0], eq]))[1:]
        return r.mean() * 365 * 100, (eq - sz).min() * 100, min(r[i:i + 45].sum() for i in range(0, len(r) - 44, 45)) * 100, r.mean() / r.std() * np.sqrt(365)
    def rok(r):
        out = {}
        for y in np.unique(lata):
            x = r[lata == y]; eq = np.cumsum(x); sz = np.maximum.accumulate(np.concatenate([[0], eq]))[1:]
            out[y] = (x.sum() * 100, (eq - sz).min() * 100)
        return out
    r0, rb, rs = dz(w0), dz(wb), dz(ws)
    print(f"\n  SNP sam: {U.linia(ws)}\n  ZBR bez SNP: {U.linia(wb)}\n  korelacja dzienna {np.corrcoef(rb, rs)[0, 1]:+.2f}")
    # kontrola: losowe SNP
    def losowe():
        ile = {}
        for e in SNP: ile[e["j"]] = ile.get(e["j"], 0) + 1
        out = []
        for j, k in ile.items():
            ok = np.flatnonzero(M[:, j] & np.isfinite(c[:, j])); ok = ok[(ok >= od) & (ok < n - 26)]
            nast = -1; cnt = 0
            for t in np.sort(rr.choice(ok, size=min(3 * k, len(ok)), replace=False)):
                if cnt >= k or t < nast: continue
                e0, e1 = c[t, j], c[t + 24, j]
                if not (np.isfinite(e0) and np.isfinite(e1)): continue
                out.append(dict(sys="SNP", j=j, t1=t + 1.0, wyj=t + 25.0, r1=(e1 / e0 - 1) * 100 - KOSZT - fund(j, t + 1, t + 25), w1=50.0, t2=None, ce1=e0, m1=0.0))
                nast = t + 25; cnt += 1
        return dz(U.graj(Wd, re(out), ["SNP"]))
    RL = [losowe() for _ in range(5)]
    print("\n  uklad | rocznie % (bez skladania) | spadek % | najg. 45 d % | zysk/zmienn. | KONTROLA losowe SNP: zysk/zmienn. (sygnal lepszy x/5)")
    uk = [("ZBR dzis 100%", r0, None), ("ZBR bez SNP 100%", rb, None)]
    for wg in (0.9, 0.8, 0.7):
        uk += [(f"bez SNP {wg:.0%} + gotowka {1 - wg:.0%}", wg * rb, None), (f"bez SNP {wg:.0%} + SNP osobno {1 - wg:.0%}", wg * rb + (1 - wg) * rs, wg)]
    for nz, r, wg in uk:
        a, b_, cc, d = miary(r); dod = ""
        if wg is not None:
            kk = [miary(wg * rb + (1 - wg) * x)[3] for x in RL]
            dod = f" | {np.mean(kk):5.2f} ({sum(d > k for k in kk)}/5)"
        print(f"    {nz:<30} | {a:+7.1f} | {b_:6.1f} | {cc:+6.1f} | {d:5.2f}{dod}", flush=True)
    print("\n  LATA (zysk % / spadek % w roku): ZBR dzis | bez SNP 80% + gotowka | bez SNP 80% + SNP 20%")
    A, Bg, Bs = rok(r0), rok(0.8 * rb), rok(0.8 * rb + 0.2 * rs)
    for y in A:
        print(f"    {y}: {A[y][0]:+6.1f} / {A[y][1]:6.1f} | {Bg[y][0]:+6.1f} / {Bg[y][1]:6.1f} | {Bs[y][0]:+6.1f} / {Bs[y][1]:6.1f}"
              f"  -> SNP osobno vs gotowka: zysk {Bs[y][0] - Bg[y][0]:+5.1f}, spadek {Bs[y][1] - Bg[y][1]:+5.1f}", flush=True)
    print(f"(czas {time.time() - Wd['t_']:.0f} s)")


if __name__ == "__main__":
    main()
