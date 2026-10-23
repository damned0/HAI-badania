#!/usr/bin/env python3
"""NOWE ZRODLA W MIEJSCE SNP: "WOLUMEN BEZ RUCHU" (WBR) i "WYBICIE PO KONSOLIDACJI" (WPK) (2026-10-23, "Dawaj oba").

Jak nowe_cisza.py: swiece 1h, U100 na tamten dzien, cechy z ZAMKNIETYCH swiec do t, wejscie po cenie c[t], wyjscie c[t+H],
koszt + funding, jedna pozycja na monete. Siatki ustalone przed pomiarem:
 WBR  obrot 24 h >= V x sredni obrot dobowy z poprzednich 7 dni (V 3 / 5) i |zmiana ceny 24 h| <= m (3% / 5%); H 48 / 120 h.
      (ktos skupuje / absorbuje podaz, cena stoi)
 WPK  zakres 7 dni do t-1: (max h - min l) / c <= R (15% / 25%), zamkniecie t > max h z tych 7 dni (wybicie gora);
      filtr hossy: indeks rynku > jego srednia 30 dni (z / bez); H 72 / 168 h.
Kazdy wariant: SAMO (liczba, sr. %, WR, lata) + KONTROLA losowe godziny na tych samych monetach; ZBR z nowym zrodlem
ZAMIAST SNP + kontrola losowa w portfelu; lata; korelacja dzienna z DEV+FNL+ONE i wynik w dni, gdy reszta na minusie.
"""
import os, sys, time
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import swiat_u100 as U
z = U.z; KOSZT = z.KOSZT
BEZ_SNP = ["DEV", "FNL", "ONE"]


def main():
    Wd = U.zbuduj(); P, S, idx, n, fund, M, od = Wd["P"], Wd["S"], Wd["idx"], Wd["n"], Wd["fund"], Wd["M"], Wd["od"]
    c, h, l, v = S["c"], S["h"], S["l"], S["v"]; J = c.shape[1]
    V24 = pd.DataFrame(v).rolling(24, min_periods=20).sum()
    vbaza = V24.shift(24).rolling(168, min_periods=120).mean().to_numpy(); V24 = V24.to_numpy()
    zm24 = np.full_like(c, np.nan); zm24[24:] = c[24:] / c[:-24] - 1
    hx = pd.DataFrame(h).shift(1).rolling(168, min_periods=150).max().to_numpy()
    ln = pd.DataFrame(l).shift(1).rolling(168, min_periods=150).min().to_numpy()
    zak = (hx - ln) / c
    mi = S["mi"]; hossa = mi > pd.Series(mi).rolling(720, min_periods=600).mean().to_numpy()
    print(f"  cechy policzone ({time.time() - Wd['t_']:.0f} s)", flush=True)
    rok = lambda L: pd.Series([e["r1"] for e in L], index=idx[[int(e["t1"]) for e in L]].year).groupby(level=0).agg(["count", "mean"])

    def nogi(nz, sy, H, los=None, ile=None):
        out = []
        for j in range(J):
            if los is None:
                tt = np.flatnonzero(sy[:, j])
            else:
                if not ile.get(j): continue
                ok = np.flatnonzero(M[:, j] & np.isfinite(c[:, j])); ok = ok[(ok >= od) & (ok < n - H - 1)]
                if not len(ok): continue
                tt = np.sort(los.choice(ok, size=min(ile[j] * 3, len(ok)), replace=False))
            nast = -1; cnt = 0
            for t in tt:
                if t < max(od, nast) or t + H >= n: continue
                if los is not None and cnt >= ile[j]: break
                e0, e1 = c[t, j], c[t + H, j]
                if not (np.isfinite(e0) and np.isfinite(e1) and e0 > 0): continue
                r = (e1 / e0 - 1) * 100 - KOSZT - fund(j, t + 1, t + 1 + H)
                po = l[t + 1:t + H + 1, j]; po = po[np.isfinite(po)]
                out.append(dict(sys=nz, j=j, t1=t + 1.0, wyj=t + 1.0 + H, r1=r, w1=50.0, t2=None, ce1=e0,
                                m1=((po.min() if len(po) else e0) / e0 - 1) * 100))
                nast = t + H + 1; cnt += 1
        return out

    w0 = U.graj(Wd, P, U.SYS4)
    print(f"\n  ZBR dzis | {U.linia(w0)}", flush=True)
    rr = np.random.default_rng(13)
    WAR = []
    with np.errstate(invalid="ignore"):
        for V in (3, 5):
            for m in (0.03, 0.05):
                sy = (V24 >= V * vbaza) & (np.abs(zm24) <= m) & M
                for H in (48, 120): WAR.append(("WBR", f"WBR obrot x{V} zmiana <= {m:.0%} H {H}", sy, H))
        for R in (0.15, 0.25):
            for hs in (False, True):
                sy = (zak <= R) & (c > hx) & M
                if hs: sy &= hossa[:, None]
                for H in (72, 168): WAR.append(("WPK", f"WPK zakres <= {R:.0%}{' hossa' if hs else ''} H {H}", sy, H))
    for zr, nz, sy, H in WAR:
        z.PRI[zr] = max(z.PRI.values()) + 1 if zr not in z.PRI else z.PRI[zr]
        L = nogi(zr, sy, H)
        if not L: print(f"\n=== {nz}: brak sygnalow"); continue
        ile = {}
        for e in L: ile[e["j"]] = ile.get(e["j"], 0) + 1
        K = [nogi(zr, None, H, rr, ile) for _ in range(5)]
        r = np.array([e["r1"] for e in L]); rk = [np.mean([e["r1"] for e in x]) for x in K]
        print(f"\n=== {nz}: SAMO {len(r)} wejsc ({len(r) / ((n - od) / 24):.2f}/dzien), sr. {r.mean():+.2f}%, mediana {np.median(r):+.2f}%, "
              f"WR {(r > 0).mean():.0%}\n    KONTROLA losowe godziny: sr. {np.mean(rk):+.2f}% (sygnal lepszy {sum(r.mean() > x for x in rk)}/5)", flush=True)
        print("    lata (wejsc / sr. %): " + ", ".join(f"{y} {int(a)}/{b:+.2f}" for y, (a, b) in rok(L).iterrows()))
        Q = sorted(P + L, key=lambda e: e["t1"])
        for i, e in enumerate(Q): e["i"] = i
        w = U.graj(Wd, Q, BEZ_SNP + [zr])
        kon = []
        for x in K[:3]:
            Qk = sorted(P + x, key=lambda e: e["t1"])
            for i, e in enumerate(Qk): e["i"] = i
            kon.append(U.graj(Wd, Qk, BEZ_SNP + [zr]))
        print(f"    ZBR zamiast SNP | {U.linia(w)}\n    vs dzis: rok {w['cagr'] - w0['cagr']:+5.1f}, WR {(w['tr'] - w0['tr']) * 100:+4.1f}, spadek {w['dd_ch'] - w0['dd_ch']:+5.1f}, "
              f"najg. 45 d {w['najg'] - w0['najg']:+5.1f} | KONTROLA losowe w ZBR: rok {np.mean([q['cagr'] for q in kon]):+6.1f} (lepszy {sum(w['cagr'] > q['cagr'] for q in kon)}/3)", flush=True)
        tx, t0_ = w["txdf"], w0["txdf"]
        yy = lambda t: t.groupby(idx[np.clip(t.pl.astype(int), 0, n - 1)].year).pnl.sum()
        print("    lata ZBR (USDT vs dzis): " + ", ".join(f"{y} {x:+.0f}" for y, x in (yy(tx) - yy(t0_)).items()))
        dz = lambda t: t.groupby(np.clip(t.pl.astype(int), 0, n - 1) // 24).pnl.sum()
        a = dz(tx[tx.sys == zr]); b = dz(tx[tx.sys.isin(BEZ_SNP)])
        al = pd.concat([a, b], axis=1).fillna(0)
        if len(al) > 10:
            print(f"    dni: korelacja z DEV+FNL+ONE {al.corr().iloc[0, 1]:+.2f}; w dni, gdy reszta na minusie: {a.reindex(b[b < 0].index).fillna(0).sum():+.0f} USDT; "
                  f"razem {a.sum():+.0f} USDT", flush=True)
    print(f"(czas {time.time() - Wd['t_']:.0f} s)")


if __name__ == "__main__":
    main()
