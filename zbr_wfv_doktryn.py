#!/usr/bin/env python3
"""WFV DOKTRYN ZBR (2026-10-19, "zrob pelna walidacje doktryn 2023-2026 ... daj to na GH").

Pytanie: czy glebokosci doktryn grajacych w ZBR (DEV 16% / 48 h, SNP 2,0 rozstepu, FNL 12% / 12 h) przezyja, gdy sa
wybierane WYLACZNIE z przeszlosci. Dotad dobrane na danych obejmujacych caly okres, wiec WFV ZBR (2025-26) ich nie walidowal.

Okna 45 dni od 2023-01-14 do konca danych (98 granych monet). Przed oknem k: dla kazdego zrodla osobno wybor ukladu
z siatki po SUMIE wyniku okien wczesniejszych (samodzielnie, stawka 5%, bez portfela), ktore koncza sie >= 7 dni przed
startem k (embargo). Potem portfel ZBR w oknie k z wybranymi ukladami — jak live: stawka 10% stala, max 10 pozycji,
bezpieczniki ZBR (dzienny -8%, hamulec 15%/25%), jedna pozycja na monete. Porownanie z ukladem STALYM (obecnym).
Test od okna 5 (min. 4 okna historii). Model wypelnien C (ostroznie) do wyboru i oceny; A w podsumowaniu.

SIATKA:  DEV  glebokosc {10,12,14,16,18,20}% x trzymanie {24,48} h  (siatka K=3 + siatka rangi, dokladka 1,5 x glebokosc)
         SNP  glebokosc {1,5; 2,0; 2,5; 3,0} rozstepu (dokladka 1,5 x), 24 h
         FNL  glebokosc {8,10,12,14,16}% pod swieca 5m x trzymanie {6,12} h, waznosc 4 h
Wynik w PLN przy saldzie 10 000 (x10 wzgledem 1000 USDT symulacji).
"""
import os, sys
import numpy as np, pandas as pd
os.environ.setdefault("TYLKO_P5", "1")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import zbr_portfel as z
cd, m5 = z.cd, z.m5
KOSZT, HMS = z.KOSZT, z.HMS
SZYBKO = os.environ.get("SZYBKO") == "1"            # test dymny: po 1-2 uklady i kilka okien


def nogi_dok(S, Z, tryb, d, H, ost, sys_, st1, st2, st_dod):
    """jak zbr_portfel.nogi_doktryny, ale z glebokoscia rozstepu jako parametrem (tryb ('atr', k))"""
    c, l, atr = S["c"], S["l"], S["atr"]; n = c.shape[0]; out = []
    for t, j, typ, anul in Z:
        if t >= n - 24 - H - 2 or not np.isfinite(c[t, j]): continue
        if tryb == "atr":
            if not (np.isfinite(atr[t, j]) and atr[t, j] > 0): continue
            l1, l2 = c[t, j] - d * atr[t, j], c[t, j] - 1.5 * d * atr[t, j]
        else:
            l1, l2 = c[t, j] * (1 - d), c[t, j] * (1 - 1.5 * d)
        if not l1 > 0: continue
        kon = min(24, anul - 1 - t)
        tw1 = next((t + k for k in range(1, kon + 1) if l[t + k, j] <= l1 * (1 - ost)), 0)
        if not tw1: continue
        tw2 = next((t + k for k in range(tw1 - t, kon + 1) if l2 > 0 and l[t + k, j] <= l2 * (1 - ost)), 0)
        ex = tw1 + H
        r1 = (c[ex, j] / l1 - 1) * 100 - KOSZT
        if not np.isfinite(r1): continue
        lo = l[tw1 + 1:ex + 1, j]; lo = lo[np.isfinite(lo)]
        m1 = (min(lo.min() if len(lo) else l1, l1 * (1 - ost)) / l1 - 1) * 100
        w1, w2 = (st_dod if typ == 0 else (st1, st2))
        e = dict(sys=sys_, j=j, t1=tw1 + 0.5, wyj=ex + 1.0, r1=r1, m1=m1, w1=w1, t2=None, ce1=l1, t0=t, do=t + kon + 1)
        if tw2 and tw2 < ex and l2 > 0:
            lo2 = l[tw2 + 1:ex + 1, j]; lo2 = lo2[np.isfinite(lo2)]
            r2 = (c[ex, j] / l2 - 1) * 100 - KOSZT
            if np.isfinite(r2):
                e.update(t2=tw2 + 0.5 + (0.01 if tw2 == tw1 else 0), r2=r2, w2=w2, ce2=l2,
                         m2=(min(lo2.min() if len(lo2) else l2, l2 * (1 - ost)) / l2 - 1) * 100)
        out.append(e)
    return out


def nogi_fnl(S, kol, idx, ost, gleb, H5):
    """jak zbr_portfel.nogi_fnl z glebokoscia i trzymaniem (w swiecach 5m) jako parametrami; waznosc 4 h (48 swiec)"""
    t0 = idx[0].value // 10 ** 6; out = []; n = S["c"].shape[0]
    for j, s in enumerate(kol):
        if not os.path.exists(f"{m5.SP}/m5/{s}.parquet"): continue
        r = m5.wczytaj(s)
        if r is None: continue
        b0, lo, cl = r; N = len(cl); t = 0
        while t < N - 48 - 1:
            c0 = cl[t]
            if not np.isfinite(c0): t += 1; continue
            lim = c0 * (1 - gleb); okno = lo[t + 1:t + 49] <= lim * (1 - ost); k = int(np.argmax(okno))
            if not okno[k]: t += 48; continue
            tf = t + 1 + k; ex = min(tf + H5, N - 1)
            r_ = (cl[ex] / lim - 1) * 100 - KOSZT; po = lo[tf + 1:ex + 1]; po = po[np.isfinite(po)]
            tfh = ((b0 + tf) * m5.B - t0) / HMS; exh = ((b0 + ex + 1) * m5.B - t0) / HMS
            if np.isfinite(r_) and 0 <= tfh and exh < n:
                out.append(dict(sys="FNL", j=j, t1=tfh, wyj=exh, r1=r_, w1=50.0, t2=None, ce1=lim, tz=((b0 + t + 1) * m5.B - t0) / HMS,
                                m1=(min(po.min() if len(po) else lim, lim * (1 - ost)) / lim - 1) * 100))
            t = ex
    return out


def main():
    D, S, kol, idx = cd.wczytaj("98"); n = S["c"].shape[0]; K3 = np.full(n, 3)
    Z = cd.zlecenia(S, K3); Zd = cd.zlecenia(S, K3, siatka=True)
    start = 320; dl = 45 * 24
    okna = [(i, start + i * dl, min(start + (i + 1) * dl, n)) for i in range((n - start) // dl)]
    if SZYBKO: okna = okna[:7]
    SIATKA = {
        "DEV": [(d, H) for d in ((0.12, 0.16) if SZYBKO else (0.10, 0.12, 0.14, 0.16, 0.18, 0.20)) for H in (24, 48)],
        "SNP": [(k,) for k in ((2.0,) if SZYBKO else (1.5, 2.0, 2.5, 3.0))],
        "FNL": [(g, H) for g in ((0.12,) if SZYBKO else (0.08, 0.10, 0.12, 0.14, 0.16)) for H in ((12,) if SZYBKO else (6, 12))],
    }
    STALY = {"DEV": (0.16, 48), "SNP": (2.0,), "FNL": (0.12, 12)}
    BZ = dict(dzienny=0.08, dd=[(0.15, 0.5), (0.25, 0.25)])
    pln = lambda x: f"{x * 10:+,.0f}".replace(",", " ")
    print(f"=== WFV DOKTRYN ZBR: 98 monet, {len(okna)} okien x 45 dni, {idx[okna[0][1]]:%Y-%m-%d}..{idx[okna[-1][2] - 1]:%Y-%m-%d}"
          f", siatka DEV {len(SIATKA['DEV'])} / SNP {len(SIATKA['SNP'])} / FNL {len(SIATKA['FNL'])}\n", flush=True)
    for mn, ost, ostf in (("C", 0.01, 0.0075), ("A", 0.0005, 0.0005)):
        NOGI = {}
        for (d, H) in SIATKA["DEV"]:
            NOGI[("DEV", (d, H))] = nogi_dok(S, Zd, "proc", d, H, ost, "DEV", 50, 100, (25, 50))
        for (k,) in SIATKA["SNP"]:
            NOGI[("SNP", (k,))] = nogi_dok(S, Z, "atr", k, 24, ost, "SNP", 50, 100, (50, 100))
        for (g, H) in SIATKA["FNL"]:
            NOGI[("FNL", (g, H))] = nogi_fnl(S, kol, idx, ostf, g, H * 12)
            print(f"  [{mn}] FNL {g:.0%}/{H} h: {len(NOGI[('FNL', (g, H))])} wejsc", flush=True)
        # samodzielny wynik kazdego ukladu w kazdym oknie (do wyboru)
        SAM = {(zr, u, i): z.graj(P, S, idx, [zr], 1000, 5.0, 1, False, a, b)["kon"] - 1000
               for (zr, u), P in NOGI.items() for i, a, b in okna}
        print(f"\n################ MODEL WYPELNIEN {mn}")
        print("--- samodzielnie, suma wszystkich okien (PLN przy 10k, stawka 5%) — tylko do wgladu, NIE do wyboru")
        for (zr, u) in NOGI:
            s_ = sum(SAM[(zr, u, i)] for i, _, _ in okna); plus = sum(SAM[(zr, u, i)] > 0 for i, _, _ in okna)
            print(f"  {zr} {str(u):<14} {pln(s_):>9}  okien na plus {plus}/{len(okna)}" + ("   <- obecny" if STALY[zr] == u else ""))
        print("--- portfel ZBR w oknie: dobor z przeszlosci vs uklad staly (obecny)")
        wiersze, wyb = [], {zr: [] for zr in SIATKA}
        for k_, (i, a, b) in enumerate(okna):
            hist = [ii for ii, aa, bb in okna[:k_] if bb + 7 * 24 <= a]
            if len(hist) < 4: continue
            ch = {zr: max(SIATKA[zr], key=lambda u: sum(SAM[(zr, u, ii)] for ii in hist)) for zr in SIATKA}
            for zr in SIATKA: wyb[zr].append(ch[zr])
            Pw = sum((NOGI[(zr, ch[zr])] for zr in SIATKA), [])
            Ps = sum((NOGI[(zr, STALY[zr])] for zr in SIATKA), [])
            ww = z.graj(Pw, S, idx, list(SIATKA), 1000, 10.0, 1, False, a, b, max_poz=10, bezp=BZ)
            ws = z.graj(Ps, S, idx, list(SIATKA), 1000, 10.0, 1, False, a, b, max_poz=10, bezp=BZ)
            wiersze.append((ww["kon"] - 1000, ws["kon"] - 1000, ww["dd_ch"], ws["dd_ch"], ww["tr"], ww["txpd"]))
            print(f"  okno {i:>2} {idx[a]:%Y-%m-%d}: dobor {pln(ww['kon'] - 1000):>8} (spadek {ww['dd_ch']:5.1f}%) | staly "
                  f"{pln(ws['kon'] - 1000):>8} ({ws['dd_ch']:5.1f}%) | wybrane DEV {ch['DEV']} SNP {ch['SNP']} FNL {ch['FNL']}", flush=True)
        W = np.array(wiersze)
        print(f"  RAZEM {len(W)} okien: dobor z przeszlosci {pln(W[:, 0].sum())} ({(W[:, 0] > 0).sum()}/{len(W)} na plus, najgorsze "
              f"{pln(W[:, 0].min())}, spadek do {W[:, 2].min():.1f}%) | staly {pln(W[:, 1].sum())} ({(W[:, 1] > 0).sum()}/{len(W)}, "
              f"najgorsze {pln(W[:, 1].min())}, spadek do {W[:, 3].min():.1f}%)")
        print(f"  dobor lepszy od stalego w {(W[:, 0] > W[:, 1]).sum()}/{len(W)} oknach; sr. WR {W[:, 4].mean():.1%}, TxPD {W[:, 5].mean():.2f}")
        for zr in SIATKA:
            print(f"  {zr}: wybory {pd.Series([str(u) for u in wyb[zr]]).value_counts().to_dict()} (obecny {STALY[zr]})")
        lata = pd.Series(W[:, 0], index=[idx[a].year for (i, a, b) in okna if len([ii for ii, aa, bb in okna[:i] if bb + 7 * 24 <= a]) >= 4])
        print(f"  dobor z przeszlosci wg lat: " + " / ".join(f"{y} {pln(v)}" for y, v in lata.groupby(level=0).sum().items()), flush=True)


if __name__ == "__main__":
    main()
