#!/usr/bin/env python3
"""NEWS PRZED WEJSCIEM NOGI ZBR (2026-10-24, "Tak zrob pomiar"; na bazie lokalna_panika.py).
 Pytanie: zjazd z newsem o tej monecie (kanaly TG, newsy_tg.csv.gz) = spadajacy noz? Noga z newsem w oknie W h przed wypelnieniem
 vs bez newsa, per zrodlo i rok; portfel ZBR: bez nog z newsem vs KONTROLA (ten sam odsetek w (zrodlo, miesiac) losowo) vs C.
 Warianty: okno 1/3/6/24 h, wszystkie kanaly / bez wiadomosci o >= 3 monetach (zbiorcze) / tylko "szybkie" kanaly (wybrane PO FAKCIE).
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

    N = pd.read_csv(os.path.join(os.path.dirname(os.path.abspath(__file__)), "newsy_tg.csv.gz"), parse_dates=["czas"])
    N = N[~N.s.isin(["BTC", "ETH"])]
    print(f"  newsy: {len(N)} wzmianek, {N.s.nunique()} monet, {N.czas.min()} .. {N.czas.max()}", flush=True)
    SZYB = {"WatcherGuru", "TreeNewsFeed", "cointelegraph", "BWEnews"}
    i0 = idx[0].tz_localize(None) if idx[0].tzinfo else idx[0]
    hh = lambda ts: (ts - i0).dt.total_seconds() / 3600.0 if hasattr(ts, "dt") else (ts - i0).total_seconds() / 3600.0   # t1 w godzinach od idx[0]
    T = {}
    for nm, f in (("wszystkie", N), ("bez zbiorczych", N[N.nmon <= 2]), ("szybkie (po fakcie)", N[N.k.isin(SZYB)])):
        T[nm] = {s: np.sort(hh(g.czas).to_numpy()) for s, g in f.groupby("s")}
    def ma_news(e, nm, W):
        a = T[nm].get(kol[e["j"]]);
        if a is None: return False
        k = np.searchsorted(a, e["t1"]); return k > 0 and a[k - 1] >= e["t1"] - W
    nmax = hh(N.czas.max()); nmin = hh(N.czas.min())
    P = [e for e in P if nmin + 24 <= e["t1"] <= nmax]   # tylko okres z newsami
    mies.clear(); mies.update({e["i"]: (e["sys"], idx[min(int(e["t1"]), n - 1)].strftime("%Y-%m")) for e in P})
    print(f"  nog w okresie newsow: {len(P)}", flush=True)
    wszy = {e["i"] for e in P}
    w0 = U.graj(Wd, P, SYS4, **EK)
    yy = lambda w: w["txdf"].groupby(idx[np.clip(w["txdf"].pl.astype(int), 0, n - 1)].year).pnl.sum()
    def wiersz(nz, w, kon=None):
        d = f" | KONTROLA losowa: rok {np.mean([k['cagr'] for k in kon]):+.1f} (lepszy {sum(w['cagr'] > k['cagr'] for k in kon)}/{len(kon)})" if kon else ""
        print(f"  {nz:<46} | {U.linia(w)} | vs C: rok {w['cagr'] - w0['cagr']:+5.1f} / WR {(w['tr'] - w0['tr']) * 100:+4.1f} / TxPD {w['txpd'] - w0['txpd']:+5.2f} / "
              f"spadek {w['dd_ch'] - w0['dd_ch']:+5.1f} / najg. 45 d {w['najg'] - w0['najg']:+5.1f}{d}\n      lata USDT vs C: "
              + ", ".join(f"{y} {v:+.0f}" for y, v in (yy(w) - yy(w0)).items()), flush=True)
    print(f"\n  wariant | {U.NAGL}\n  {'C = ZBR (okres newsow)':<46} | {U.linia(w0)}", flush=True)
    mn = lambda zb_, m: (lambda e, czas: kr(e, czas) * (m if e["i"] in zb_ else 1.0))
    for nm in T:
        for W in (1, 3, 6, 24):
            s_ = {e["i"] for e in P if e["sys"] != "HYB" and ma_news(e, nm, W)}
            print(f"\n################ {nm}, okno {W} h: {len(s_)} nog z newsem ({len(s_) / max(len(P), 1):.1%})", flush=True)
            for z_ in ("DEV", "SNP", "FNL", "ONE"):
                a_ = [e["r1"] for e in P if e["sys"] == z_ and e["i"] in s_]; b_ = [e["r1"] for e in P if e["sys"] == z_ and e["i"] not in s_]
                if len(a_) >= 5:
                    ya = {}
                    for e in P:
                        if e["sys"] == z_ and e["i"] in s_: ya.setdefault(idx[min(int(e["t1"]), n - 1)].year, []).append(e["r1"])
                    print(f"      {z_}: z newsem sr. {np.mean(a_):+.2f}% med {np.median(a_):+.2f} WR {np.mean(np.array(a_) > 0):.0%} (n {len(a_)}) vs bez {np.mean(b_):+.2f}% med {np.median(b_):+.2f} WR {np.mean(np.array(b_) > 0):.0%}"
                          + "  | lata z newsem: " + " ".join(f"{y}:{np.mean(v):+.1f}({len(v)})" for y, v in sorted(ya.items())), flush=True)
            if W in (3, 24) and s_:
                wiersz("bez nog z newsem", U.graj(Wd, P, SYS4, mnoz_t=mn(s_, 0.0), **EK), [U.graj(Wd, P, SYS4, mnoz_t=mn(losowo(s_), 0.0), **EK) for _ in range(5)])
                wiersz("noga z newsem x0,5", U.graj(Wd, P, SYS4, mnoz_t=mn(s_, 0.5), **EK), [U.graj(Wd, P, SYS4, mnoz_t=mn(losowo(s_), 0.5), **EK) for _ in range(3)])
    print(f"(czas {time.time() - Wd['t_']:.0f} s)")


if __name__ == "__main__":
    main()
