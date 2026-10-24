#!/usr/bin/env python3
"""LOKALNA PANIKA NIEPOTWIERDZONA PRZEZ RYNEK (2026-10-24, pomysl uzytkownika; na bazie kompresja.py). Oznaczenie ISTNIEJACYCH nog ZBR,
mechanika limitu/zegara/stawki bez zmian. Wszystko z ostatniej ZAMKNIETEJ swiecy 1h przed godzina wypelnienia nogi 1.
 Odchylenie: zwrot monety 6 h / 24 h minus (beta_BTC x BTC + beta_ETH x ETH) z regresji na 30 dniach zwrotow godzinowych,
   podzielone przez typowa zmiennosc monety (odch. resztowe 30 d x pierwiastek z okna) -> z. "Lokalna" = z <= -2 (-3) i rynek U100 24 h >= -3%.
   "Rynkowa" = rynek U100 24 h <= -5%.
 Slabnaca sprzedaz (przyblizenie godzinowe): ostatnia zamknieta swieca bez nowego minimum wzgledem 3 poprzednich ORAZ jej wolumen < sredni z 3 poprzednich.
Warianty: tylko oznaczone / bez oznaczonych / oznaczone x1,5; KONTROLA 5x: ten sam odsetek nog w (zrodlo, miesiac) losowo; odniesienie: rowna podwyzka.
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

    v = S.get("v", S.get("vol")); print("  wolumen w danych:", v is not None, flush=True)
    C = pd.DataFrame(c); r1 = np.log(C).diff().to_numpy()
    jb, je = list(kol).index("BTC"), list(kol).index("ETH")
    rb, re_ = r1[:, jb], r1[:, je]
    # bety kroczace 30 d (720 h) z dwiema zmiennymi: przez momenty
    W_ = 720
    def roll(x): return pd.DataFrame(x).rolling(W_, min_periods=500).mean().to_numpy()
    Rb = np.repeat(rb[:, None], J, 1); Re = np.repeat(re_[:, None], J, 1)
    mbb, mee, mbe = roll(rb * rb)[:, 0] - roll(rb)[:, 0] ** 2, roll(re_ * re_)[:, 0] - roll(re_)[:, 0] ** 2, roll(rb * re_)[:, 0] - roll(rb)[:, 0] * roll(re_)[:, 0]
    my = roll(r1); myb = roll(r1 * Rb) - my * roll(rb)[:, [0]]; mye = roll(r1 * Re) - my * roll(re_)[:, [0]]
    det = (mbb * mee - mbe ** 2)[:, None]
    bB = (myb * mee[:, None] - mye * mbe[:, None]) / det; bE = (mye * mbb[:, None] - myb * mbe[:, None]) / det
    res = r1 - bB * Rb - bE * Re
    sd = pd.DataFrame(res).shift(1).rolling(W_, min_periods=500).std().to_numpy()
    cum = lambda x, k: pd.DataFrame(x).rolling(k).sum().to_numpy()
    z6, z24 = cum(res, 6) / (sd * np.sqrt(6)), cum(res, 24) / (sd * np.sqrt(24))
    sp24 = S["sp24"]
    ll = pd.DataFrame(l); nowe_min = (ll < ll.shift(1).rolling(3).min()).to_numpy()
    if v is not None:
        vv = pd.DataFrame(v); v_spada = (vv < vv.shift(1).rolling(3).mean()).to_numpy()
    else: v_spada = np.ones_like(nowe_min, dtype=bool)
    def cechy(e):
        t = int(np.floor(e["t1"])) - 1; j = e["j"]
        if t < 800: return None
        return dict(z6=z6[t, j], z24=z24[t, j], rynek=sp24[t + 1] if t + 1 < n else np.nan, wyczerp=(not nowe_min[t, j]) and bool(v_spada[t, j]))
    CE = {e["i"]: cechy(e) for e in P if e["sys"] != "HYB"}
    def zb(f): return {i for i, x in CE.items() if x is not None and all(np.isfinite([x["z6"], x["z24"], x["rynek"]])) and f(x)}
    OZ = {
        "lokalna z24<=-2, rynek>=-3%": zb(lambda x: x["z24"] <= -2 and x["rynek"] >= -0.03),
        "lokalna z6<=-2, rynek>=-3%": zb(lambda x: x["z6"] <= -2 and x["rynek"] >= -0.03),
        "lokalna z24<=-3, rynek>=-3%": zb(lambda x: x["z24"] <= -3 and x["rynek"] >= -0.03),
        "lokalna z24<=-2 + slabnaca sprzedaz": zb(lambda x: x["z24"] <= -2 and x["rynek"] >= -0.03 and x["wyczerp"]),
        "lokalna z6<=-2 + slabnaca sprzedaz": zb(lambda x: x["z6"] <= -2 and x["rynek"] >= -0.03 and x["wyczerp"]),
        "RYNKOWA (rynek 24 h <= -5%)": zb(lambda x: x["rynek"] <= -0.05),
    }
    for k, s_ in OZ.items():
        print(f"  {k}: {len(s_)} nog ({len(s_) / len(P):.1%})", flush=True)
        for z_ in ("DEV", "SNP", "FNL", "ONE"):
            a_ = [e["r1"] for e in P if e["sys"] == z_ and e["i"] in s_]; b_ = [e["r1"] for e in P if e["sys"] == z_ and e["i"] not in s_]
            if a_: print(f"      {z_}: oznaczone sr. {np.mean(a_):+.2f}% med {np.median(a_):+.2f} WR {np.mean(np.array(a_) > 0):.0%} (n {len(a_)}) vs reszta {np.mean(b_):+.2f}% med {np.median(b_):+.2f} WR {np.mean(np.array(b_) > 0):.0%}")
    w0 = U.graj(Wd, P, SYS4, **EK)
    yy = lambda w: w["txdf"].groupby(idx[np.clip(w["txdf"].pl.astype(int), 0, n - 1)].year).pnl.sum()
    def wiersz(nz, w, kon=None):
        d = f" | KONTROLA losowa: rok {np.mean([k['cagr'] for k in kon]):+.1f} (lepszy {sum(w['cagr'] > k['cagr'] for k in kon)}/{len(kon)})" if kon else ""
        print(f"  {nz:<46} | {U.linia(w)} | vs C: rok {w['cagr'] - w0['cagr']:+5.1f} / WR {(w['tr'] - w0['tr']) * 100:+4.1f} / TxPD {w['txpd'] - w0['txpd']:+5.2f} / "
              f"spadek {w['dd_ch'] - w0['dd_ch']:+5.1f} / najg. 45 d {w['najg'] - w0['najg']:+5.1f}{d}\n      lata USDT vs C: "
              + ", ".join(f"{y} {v:+.0f}" for y, v in (yy(w) - yy(w0)).items()), flush=True)
    print(f"\n  wariant | {U.NAGL}\n  {'C = ZBR dzis':<46} | {U.linia(w0)}", flush=True)
    mn = lambda zb_, m: (lambda e, czas: kr(e, czas) * (m if e["i"] in zb_ else 1.0))
    wszy = {e["i"] for e in P}
    for k, s_ in OZ.items():
        if not s_: continue
        print(f"\n################ {k}")
        wiersz("tylko oznaczone", U.graj(Wd, P, SYS4, mnoz_t=mn(wszy - s_, 0.0), **EK), [U.graj(Wd, P, SYS4, mnoz_t=mn(wszy - losowo(s_), 0.0), **EK) for _ in range(3)])
        wiersz("bez oznaczonych", U.graj(Wd, P, SYS4, mnoz_t=mn(s_, 0.0), **EK), [U.graj(Wd, P, SYS4, mnoz_t=mn(losowo(s_), 0.0), **EK) for _ in range(5)])
        wiersz("oznaczone x1,5", U.graj(Wd, P, SYS4, mnoz_t=mn(s_, 1.5), **EK), [U.graj(Wd, P, SYS4, mnoz_t=mn(losowo(s_), 1.5), **EK) for _ in range(5)])
    for pr in (4.1, 4.2, 4.4):
        wiersz(f"ODNIESIENIE: stawka {pr}% wszystkim", U.graj(Wd, P, SYS4, proc=pr, **EK))
    print(f"(czas {time.time() - Wd['t_']:.0f} s)")


if __name__ == "__main__":
    main()
