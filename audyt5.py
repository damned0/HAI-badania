#!/usr/bin/env python3
"""PIEC POMIAROW PO REWIZJI DROG Z DEEPSEEK (2026-10-23, "Tak przemierz").

Swiat i portfel: swiat_u100 (wdrozony ZBR 21.10). Ustalone przed pomiarem:
 A  ZEGAR DEV 24 / 36 / 48 (dzis) / 72 h — audyt "rogu siatki": wynik w kazdym roku i polowie, obie gieldy.
 B  SNP NA OSOBNYM SALDZIE: ZBR bez SNP + SNP sam, wagi 90/10, 80/20, 70/30; odniesienie ZBR dzis i "ZBR bez SNP + gotowka"
    (gotowka nie zmienia zysku/zmiennosci). Liczy sie zysk/zmiennosc, spadek, najg. 45 d.
 C  150 MONET ZAMIAST 100 ("wiek >= 24 m., top 150" na tamten dzien) — caly wynik, spadek, lata; pokrycie danych 5m / 1m.
 D  "ZARAZENIE": zamkniecie 5m BTC spadlo o >= X w 15 min (X 1,5% / 2,5%) -> od nastepnej swiecy na kazdej monecie U100 limit
    g pod jej ostatnim zamknieciem 5m (g 3% / 5%), wazny 1 h, trzymanie 12 h, przerwa 1 h miedzy wyzwoleniami; zrodlo "ZAR" w ZBR.
    KONTROLA: ten sam szereg wyzwolen przesuniety o losowe 30-300 dni (3x).
 E  OI-FLUSH -> DLUZSZY ZEGAR: rynkowy OI (oi_rynek_5m, lidx) spadl o >= P w ostatniej godzinie (zamkniete 5m) przed wypelnieniem
    nogi 1 -> pozycja dluzej o +E h (P 3% / 5%, E 12 / 24 h), wyjscie po zamknieciu 1h. KONTROLA: tyle samo losowych pozycji
    z tych samych zrodel przedluzonych (3x).
"""
import os, sys, time
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import swiat_u100 as U
z, W, m5 = U.z, U.W, U.m5
SYS4 = U.SYS4; KOSZT, HMS, B = z.KOSZT, z.HMS, m5.B


def lata(w, w0, idx, n):
    yy = lambda t: t.groupby(idx[np.clip(t.pl.astype(int), 0, n - 1)].year).pnl.sum()
    return ", ".join(f"{y} {v:+.0f}" for y, v in (yy(w["txdf"]) - yy(w0["txdf"])).items())


def wiersz(nz, w, w0, idx, n, dod=""):
    print(f"  {nz:<40} | {U.linia(w)} | vs dzis: rok {w['cagr'] - w0['cagr']:+5.1f} / WR {(w['tr'] - w0['tr']) * 100:+4.1f} / TxPD {w['txpd'] - w0['txpd']:+5.2f} / "
          f"spadek {w['dd_ch'] - w0['dd_ch']:+5.1f} / najg. 45 d {w['najg'] - w0['najg']:+5.1f}{dod}\n      lata USDT vs dzis: {lata(w, w0, idx, n)}", flush=True)


def reindeks(Q):
    Q = sorted(Q, key=lambda e: e["t1"])
    for i, e in enumerate(Q): e["i"] = i
    return Q


def main():
    Wd = U.zbuduj(); P, S, idx, n, fund, M, od, kol = Wd["P"], Wd["S"], Wd["idx"], Wd["n"], Wd["fund"], Wd["M"], Wd["od"], Wd["kol"]
    c = S["c"]; t0 = idx[0].value // 10 ** 6; rr = np.random.default_rng(31)
    w0 = U.graj(Wd, P, SYS4)
    print(f"\n  wariant | {U.NAGL} | porownanie\n  {'dzis':<40} | {U.linia(w0)}", flush=True)

    print("\n################ A. ZEGAR DEV")
    for H in (24, 36, 72):
        L = W.nogi_dok(S, Wd["Zd"], "proc", 0.14, H, 0.01, "DEV", 50, 100, (25, 50))
        for e in L:
            e["r1"] -= fund(e["j"], e["t1"], e["wyj"])
            if e.get("t2") is not None: e["r2"] -= fund(e["j"], e["t2"], e["wyj"])
        Q = reindeks([dict(e) for e in P if e["sys"] != "DEV"] + [e for e in L if e["t1"] >= od])
        wiersz(f"DEV trzymanie {H} h (dzis 48)", U.graj(Wd, Q, SYS4), w0, idx, n)

    print("\n################ B. SNP NA OSOBNYM SALDZIE")
    wb = U.graj(Wd, P, ["DEV", "FNL", "ONE"]); ws = U.graj(Wd, reindeks([dict(e) for e in P if e["sys"] == "SNP"]), ["SNP"])
    d0, d1 = od // 24, n // 24
    dz = lambda w: w["txdf"].groupby((w["txdf"].pl.astype(float) // 24).astype(int)).pnl.sum().reindex(range(d0, d1), fill_value=0.0).to_numpy() / 1000
    def miary(r):
        eq = np.cumsum(r); sz = np.maximum.accumulate(np.concatenate([[0], eq]))[1:]
        return r.mean() * 365 * 100, (eq - sz).min() * 100, min(r[i:i + 45].sum() for i in range(0, len(r) - 44, 45)) * 100, r.mean() / r.std() * np.sqrt(365)
    r0, rb, rs = dz(w0), dz(wb), dz(ws)
    print(f"  korelacja dzienna: SNP sam vs ZBR bez SNP {np.corrcoef(rb, rs)[0, 1]:+.2f}; SNP sam: {U.linia(ws)}")
    print("  ksiega | rocznie % (bez skladania) | spadek % | najg. 45 d % | zysk/zmienn.")
    for nz, r in [("ZBR dzis (z SNP) 100%", r0), ("ZBR bez SNP 100%", rb), ("ZBR bez SNP 80% + gotowka 20%", 0.8 * rb)] + \
                 [(f"ZBR bez SNP {wg:.0%} + SNP osobno {1 - wg:.0%}", wg * rb + (1 - wg) * rs) for wg in (0.9, 0.8, 0.7)]:
        a, b_, cc, d = miary(r); print(f"    {nz:<36} | {a:+7.1f} | {b_:6.1f} | {cc:+6.1f} | {d:5.2f}", flush=True)

    print("\n################ D. ZARAZENIE (zrzut BTC -> limity na altach)")
    D5 = {}
    for j, s in enumerate(kol):
        if os.path.exists(f"{m5.SP}/m5/{s}.parquet"):
            r = m5.wczytaj(s)
            if r is not None: D5[j] = r
    k0 = t0 // B; N5 = n * 12
    zr = next((s for s in ("BTC", "ETH") if s in kol and kol.index(s) in D5), None)
    if zr is None:
        print("  brak 5m BTC/ETH — pomijam")
    else:
        b0, lo_b, cl_b = D5[kol.index(zr)]
        btc = np.full(N5, np.nan); a_ = b0 - k0; x0, x1 = max(a_, 0), min(a_ + len(cl_b), N5); btc[x0:x1] = cl_b[x0 - a_:x1 - a_]
        r15 = np.full(N5, np.nan); r15[3:] = btc[3:] / btc[:-3] - 1
        z.PRI["ZAR"] = max(z.PRI.values()) + 1
        def zar_nogi(wyz, g):
            out = []
            for j, (bj, lo, cl) in D5.items():
                if kol[j] == zr: continue
                ost_k = -10 ** 9
                for k in wyz:
                    if k - ost_k < 12: continue
                    kj = k + k0 - bj                                   # zamkniecie swiecy k w indeksie monety
                    if kj < 1 or kj + 12 + 144 >= len(cl): continue
                    h_ = (k + 1) // 12
                    if not (0 <= h_ < n and M[h_, j]): continue
                    c0 = cl[kj]
                    if not np.isfinite(c0): continue
                    lim = c0 * (1 - g); okn = lo[kj + 1:kj + 13] <= lim * (1 - 0.0075)
                    if not okn.any(): continue
                    tf = kj + 1 + int(np.argmax(okn)); ex = tf + 144
                    r_ = (cl[ex] / lim - 1) * 100 - KOSZT
                    t1 = ((bj + tf) * B - t0) / HMS; wy = ((bj + ex + 1) * B - t0) / HMS
                    if not np.isfinite(r_) or t1 < od or wy >= n: continue
                    out.append(dict(sys="ZAR", j=j, t1=t1, wyj=wy, r1=r_ - fund(j, t1, wy), w1=50.0, t2=None, ce1=lim, m1=0.0))
                    ost_k = k
            return out
        for X in (0.015, 0.025):
            wyz_all = np.flatnonzero(r15 <= -X)
            wyz = []; last = -10 ** 9
            for k in wyz_all:
                if k - last >= 12: wyz.append(k); last = k
            for g in (0.03, 0.05):
                L = zar_nogi(wyz, g)
                if not L: print(f"  X {X:.1%} g {g:.0%}: brak wejsc"); continue
                rr_ = np.array([e["r1"] for e in L])
                w = U.graj(Wd, reindeks([dict(e) for e in P] + L), SYS4 + ["ZAR"])
                kon = []
                for _ in range(3):
                    sh = int(rr.integers(30, 300)) * 288
                    Lk = zar_nogi(sorted(((np.array(wyz) + sh) % N5).tolist()), g)
                    kon.append(U.graj(Wd, reindeks([dict(e) for e in P] + Lk), SYS4 + ["ZAR"]))
                wiersz(f"ZAR BTC 15 min <= -{X:.1%}, limit {g:.0%}", w, w0, idx, n,
                       f" | wyzwolen {len(wyz)}, wejsc {len(L)}, sr. {rr_.mean():+.2f}%, WR {(rr_ > 0).mean():.0%} | KONTROLA przesunieta: rok "
                       f"{np.mean([q['cagr'] for q in kon]):+.1f} (lepszy {sum(w['cagr'] > q['cagr'] for q in kon)}/3)")
        del D5

    print("\n################ E. OI-FLUSH -> DLUZSZY ZEGAR")
    O = pd.read_parquet(os.path.join(os.path.dirname(os.path.abspath(__file__)), "oi_rynek_5m.parquet")).sort_values("ms")
    oms, olx = O.ms.to_numpy(), O.lidx.to_numpy()
    def oi_1h(t1):
        ms = t0 + t1 * HMS; k = np.searchsorted(oms, ms, side="right") - 2          # ostatnia ZAMKNIETA swieca 5m
        if k < 12: return np.nan
        return np.exp(olx[k] - olx[k - 12]) - 1
    zm = {e["i"]: oi_1h(e["t1"]) for e in P}
    def przedluz(e, E):
        hh = int(np.ceil(e["wyj"] + E))
        if hh > n - 1: return e
        cn = c[hh - 1, e["j"]]
        if not np.isfinite(cn): return e
        f = dict(e, wyj=float(hh)); f["r1"] = (cn / e["ce1"] - 1) * 100 - KOSZT - fund(e["j"], e["t1"], hh)
        if e.get("t2") is not None and e.get("ce2"): f["r2"] = (cn / e["ce2"] - 1) * 100 - KOSZT - fund(e["j"], e["t2"], hh)
        return f
    for Pp in (0.03, 0.05):
        cel = {i for i, v in zm.items() if np.isfinite(v) and v <= -Pp}
        ile = {}
        for i in cel: ile[P[i]["sys"]] = ile.get(P[i]["sys"], 0) + 1
        pula = {s: [e["i"] for e in P if e["sys"] == s and e["i"] not in cel] for s in ile}
        for E in (12, 24):
            w = U.graj(Wd, [przedluz(e, E) if e["i"] in cel else e for e in P], SYS4)
            kon = []
            for _ in range(3):
                ls = set()
                for s, k in ile.items(): ls |= set(rr.choice(pula[s], size=min(k, len(pula[s])), replace=False).tolist())
                kon.append(U.graj(Wd, [przedluz(e, E) if e["i"] in ls else e for e in P], SYS4))
            wiersz(f"OI rynku 1 h <= -{Pp:.0%} -> +{E} h", w, w0, idx, n,
                   f" | przedluzonych {ile} | KONTROLA losowe: rok {np.mean([q['cagr'] for q in kon]):+.1f} (lepszy {sum(w['cagr'] > q['cagr'] for q in kon)}/3)")

    print("\n################ C. 150 MONET ZAMIAST 100")
    W1 = U.zbuduj("wiek >= 24 m., top 150")
    w1 = U.graj(W1, W1["P"], SYS4)
    print(f"  monety: 100 -> {len(kol)} w puli, 150 -> {len(W1['kol'])}; nog: " + ", ".join(
        f"{s} {sum(e['sys'] == s for e in P)}->{sum(e['sys'] == s for e in W1['P'])}" for s in SYS4))
    wiersz("150 monet (wiek >= 24 m.)", w1, w0, idx, n)
    print(f"(czas {time.time() - Wd['t_']:.0f} s)")


if __name__ == "__main__":
    main()
