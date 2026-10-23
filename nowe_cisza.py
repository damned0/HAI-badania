#!/usr/bin/env python3
"""NOWE ZRODLO W MIEJSCE SNP: "CISZA PO ZJEZDZIE" (CPZ) (2026-10-23, "Tak pomierz to").

Pomysl: po duzym spadku monety czekamy, az sprzedajacy sie wyczerpia (zmiennosc opada, nowego dolka brak), kupujemy
i trzymamy kilka dni. Ma zarabiac DNI po panice, gdy DEV/FNL/ONE juz nie graja.
Swiece 1h, uniwersum U100 na tamten dzien (swiat_u100). Wszystko z ZAMKNIETYCH swiec do t wlacznie; wejscie po zamknieciu t
(cena c[t], koszt KOSZT), wyjscie po zamknieciu t+H, funding za czas trzymania. Jedna pozycja na monete (nastepna po wyjsciu).
  zjazd   c[t] / max(c[t-167..t]) - 1 <= -D
  dolek   najnizszy dolek z 168 h byl >= 24 h temu (od doby bez nowego minimum)
  cisza   sr. (h-l)/c z ostatnich 24 h <= k x sr. z poprzednich 144 h
Siatka ustalona przed pomiarem: D 20% / 30%, k 0,5 / 0,7, H 72 / 120 h.
1) SAMO: liczba, sr. %, WR, lata. KONTROLA: tyle samo wejsc w LOSOWYCH godzinach na tych samych monetach (to samo H) —
   czy sygnal cos wnosi ponad "byc dlugo w altach przez kilka dni".
2) W ZBR ZAMIAST SNP (stawka 1 jednostka, jak FNL): wynik, spadek, lata + KONTROLA losowa w portfelu.
3) Czy zarabia w INNE dni: korelacja dziennego wyniku CPZ z DEV+FNL+ONE w portfelu.
"""
import os, sys, time
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import swiat_u100 as U
z = U.z; KOSZT = z.KOSZT
BEZ_SNP = ["DEV", "FNL", "ONE"]


def main():
    Wd = U.zbuduj(); P, S, idx, n, fund, M, od = Wd["P"], Wd["S"], Wd["idx"], Wd["n"], Wd["fund"], Wd["M"], Wd["od"]
    c, h, l = S["c"], S["h"], S["l"]; J = c.shape[1]
    C = pd.DataFrame(c); mx = C.rolling(168, min_periods=120).max().to_numpy()
    Lw = pd.DataFrame(l)
    wiek = Lw.rolling(168, min_periods=120).apply(lambda x: len(x) - 1 - np.nanargmin(x) if np.isfinite(x).any() else 0, raw=True).to_numpy()
    rg = pd.DataFrame((h - l) / c)
    r24 = rg.rolling(24, min_periods=20).mean().to_numpy()
    r144 = rg.shift(24).rolling(144, min_periods=100).mean().to_numpy()
    dd = c / mx - 1
    print(f"  cechy policzone ({time.time() - Wd['t_']:.0f} s)", flush=True)
    z.PRI["CPZ"] = max(z.PRI.values()) + 1
    def nogi(D, k, H, los=None, ile=None):
        out = []
        if los is None:
            sy = (dd <= -D) & (wiek >= 24) & (r24 <= k * r144) & M
        for j in range(J):
            if los is None:
                tt = np.flatnonzero(sy[:, j])
            else:
                ok = np.flatnonzero(M[:, j] & np.isfinite(c[:, j])); ok = ok[(ok >= od) & (ok < n - H - 1)]
                tt = np.sort(los.choice(ok, size=min(ile.get(j, 0) * 3, len(ok)), replace=False)) if ile.get(j, 0) and len(ok) else []
            nast = -1; cnt = 0
            for t in tt:
                if t < max(od, nast) or t + H >= n: continue
                if los is not None and cnt >= ile.get(j, 0): break
                e0, e1 = c[t, j], c[t + H, j]
                if not (np.isfinite(e0) and np.isfinite(e1) and e0 > 0): continue
                r = (e1 / e0 - 1) * 100 - KOSZT - fund(j, t + 1, t + 1 + H)
                po = l[t + 1:t + H + 1, j]; po = po[np.isfinite(po)]
                out.append(dict(sys="CPZ", j=j, t1=t + 1.0, wyj=t + 1.0 + H, r1=r, w1=50.0, t2=None, ce1=e0,
                                m1=((po.min() if len(po) else e0) / e0 - 1) * 100))
                nast = t + H + 1; cnt += 1
        return out
    rok = lambda L: pd.Series([e["r1"] for e in L], index=idx[[int(e["t1"]) for e in L]].year).groupby(level=0).agg(["count", "mean"]) if L else None
    w0 = U.graj(Wd, P, U.SYS4); wb = U.graj(Wd, P, BEZ_SNP)
    print(f"\n  ZBR dzis       | {U.linia(w0)}\n  ZBR bez SNP    | {U.linia(wb)}", flush=True)
    rr = np.random.default_rng(9)
    for D in (0.20, 0.30):
        for k in (0.5, 0.7):
            for H in (72, 120):
                L = nogi(D, k, H)
                if not L: print(f"  D {D:.0%} k {k} H {H}: brak sygnalow"); continue
                ile = {}
                for e in L: ile[e["j"]] = ile.get(e["j"], 0) + 1
                K = [nogi(D, k, H, rr, ile) for _ in range(5)]
                r = np.array([e["r1"] for e in L]); rk = [np.mean([e["r1"] for e in x]) for x in K]
                nz = f"D {D:.0%} k {k} H {H}"
                print(f"\n=== {nz}: SAMO {len(r)} wejsc ({len(r) / ((n - od) / 24):.2f}/dzien), sr. {r.mean():+.2f}%, mediana {np.median(r):+.2f}%, "
                      f"WR {(r > 0).mean():.0%} | KONTROLA losowe godziny: sr. {np.mean(rk):+.2f}% (sygnal lepszy {sum(r.mean() > x for x in rk)}/5)", flush=True)
                ry = rok(L); print("    lata (wejsc / sr. %): " + ", ".join(f"{y} {int(a)}/{b:+.2f}" for y, (a, b) in ry.iterrows()))
                Q = sorted(P + L, key=lambda e: e["t1"])
                for i, e in enumerate(Q): e["i"] = i
                w = U.graj(Wd, Q, BEZ_SNP + ["CPZ"])
                kon = []
                for x in K[:3]:
                    Qk = sorted(P + x, key=lambda e: e["t1"])
                    for i, e in enumerate(Qk): e["i"] = i
                    kon.append(U.graj(Wd, Qk, BEZ_SNP + ["CPZ"]))
                print(f"    ZBR z CPZ zamiast SNP | {U.linia(w)} | vs dzis: rok {w['cagr'] - w0['cagr']:+5.1f}, spadek {w['dd_ch'] - w0['dd_ch']:+5.1f}, "
                      f"najg. 45 d {w['najg'] - w0['najg']:+5.1f} | KONTROLA losowe CPZ w ZBR: rok {np.mean([q['cagr'] for q in kon]):+6.1f} (lepszy {sum(w['cagr'] > q['cagr'] for q in kon)}/3)", flush=True)
                tx, t0_ = w["txdf"], w0["txdf"]
                yy = lambda t: t.groupby(idx[np.clip(t.pl.astype(int), 0, n - 1)].year).pnl.sum()
                print("    lata ZBR (USDT vs dzis): " + ", ".join(f"{y} {v:+.0f}" for y, v in (yy(tx) - yy(t0_)).items()))
                dz = lambda t: t.groupby(np.clip(t.pl.astype(int), 0, n - 1) // 24).pnl.sum()
                a = dz(tx[tx.sys == "CPZ"]); b = dz(tx[tx.sys.isin(BEZ_SNP)])
                al = pd.concat([a, b], axis=1).fillna(0)
                if len(al) > 10:
                    zl = b[b < 0].index
                    print(f"    dni: korelacja CPZ vs DEV+FNL+ONE {al.corr().iloc[0, 1]:+.2f}; CPZ w dni, gdy reszta na minusie: "
                          f"{a.reindex(zl).fillna(0).sum():+.0f} USDT; CPZ razem {a.sum():+.0f} USDT", flush=True)
    print(f"(czas {time.time() - Wd['t_']:.0f} s)")


if __name__ == "__main__":
    main()
