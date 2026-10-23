#!/usr/bin/env python3
"""DEV BEZ WEJSC PRZY SKRAJNIE UJEMNYM FUNDINGU (2026-10-23, "Zrob a"; slad z nowe_trzy.py: DEV przy funding <= -0,05% sr. -0,4..-1,1%/wejscie
vs +4,9..5,6% reszta, obie gieldy). Funding = ostatnia stawka ROZLICZONA przed godzina wypelnienia (bez przecieku chwili).
Warianty ustalone przed pomiarem: pomin DEV przy progu -0,03% / -0,05% / -0,10%; dla porownania pomin WSZYSTKIE zrodla przy -0,05%.
KONTROLA (8x): ten sam odsetek nog DEV w kazdym miesiacu pominiety losowo. Odniesienie: ZBR jak dzis (C).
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

    # ================= F: funding
    print("\n################ F: FUNDING SKRAJNIE UJEMNY PRZY WYPELNIENIU", flush=True)
    G = os.environ.get("GIELDA", "binance")
    F = pd.read_parquet(os.path.join(TU, "gb_funding.parquet")); F = F[(F.gielda == G) & F.sym.isin(kol)]
    Jm = {s: i for i, s in enumerate(kol)}
    OST = np.full((n + 1, J), np.nan)                                     # stawka rozliczona w godzinie hh
    hh = ((F.ms.to_numpy() - t0) // HMS).astype(np.int64); ok = (hh >= 0) & (hh < n)
    OST[hh[ok], F.sym[ok].map(Jm).to_numpy()] = F.rate.to_numpy()[ok]
    OST = pd.DataFrame(OST).ffill().to_numpy()
    def fr(e):
        t = int(np.floor(e["t1"])) - 1
        return OST[t, e["j"]] if t >= 0 else np.nan
    fr_ = {e["i"]: fr(e) for e in P}
    for prog, zr in ((-0.0003, ("DEV",)), (-0.0005, ("DEV",)), (-0.001, ("DEV",)), (-0.0005, ("DEV", "SNP", "FNL", "ONE"))):
        s_ = {e["i"] for e in P if e["sys"] in zr and np.isfinite(fr_[e["i"]]) and fr_[e["i"]] <= prog}
        for z_ in zr:
            a_ = [e["r1"] for e in P if e["sys"] == z_ and e["i"] in s_]
            if a_: print(f"  {z_} prog {prog * 100:.2f}%: pominiete {len(a_)} nog, ich sr. {np.mean(a_):+.2f}% med {np.median(a_):+.2f} WR {np.mean(np.array(a_) > 0):.0%}; "
                         "lata: " + ", ".join(f"{y} {np.mean(v):+.1f}% (n {len(v)})" for y, v in pd.Series(a_, index=[idx[min(int(e['t1']), n - 1)].year for e in P if e['sys'] == z_ and e['i'] in s_]).groupby(level=0).apply(list).items()), flush=True)
        wiersz(f"pomin {'+'.join(zr) if len(zr) < 4 else 'WSZYSTKIE'} przy funding <= {prog * 100:.2f}%", U.graj(Wd, P, SYS4, mnoz_t=mn(s_, 0.0), **EK),
               [U.graj(Wd, P, SYS4, mnoz_t=mn(losowo(s_), 0.0), **EK) for _ in range(8)])
    print(f"(czas {time.time() - Wd['t_']:.0f} s)")


if __name__ == "__main__":
    main()
