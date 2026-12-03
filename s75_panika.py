#!/usr/bin/env python3
"""DZIEN PANIKI -> BTC/ETH Z DZWIGNIA (2026-12-03). Sygnaly E (F+S, limit k x rozstep 14 h) przychodza stadami w dni krachu
(103 tx = 23 dni). Pomysl: stado = "rynek sie czysci"; zamiast 15 malych monet (dolki -60%) wejsc w BTC/ETH, ktore spadaja plycej.
Zdarzenie: w oknie 6 h co najmniej N dotkniec limitu (k) -> decyzja na zamknieciu tej godziny (bez zagladania w przyszlosc),
potem 72 h przerwy. Wejscie: od razu (zamkniecie) albo po odbiciu y% od dna (do 12 h). Wyjscie: cel tp% albo po H h.
Wynik na marzy przy L: likwidacja gdy dolek <= -(100/L - 0,5)%. Porownanie: to samo wejscie co 24 h bez paniki (losowo).
Cechy dnia (do odroznienia dobrych/zlych): BTC 24 h, BTC 7 d, BTC od szczytu 30 d, szerokosc (% monet -10% w 24 h), liczba."""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import swiat_u100 as U
cd, KOSZT = U.cd, U.KOSZT
Wd = U.zbuduj(); S, idx, n, M, fund, kol = Wd["S"], Wd["idx"], Wd["n"], Wd["M"], Wd["fund"], Wd["kol"]
c, l, h, atr = S["c"], S["l"], S["h"], S["atr"]
G = os.environ.get("GIELDA", "gate"); J = {s: j for j, s in enumerate(kol)}
INS = [s for s in ("BTC", "ETH", "SOL") if s in J]
ret = lambda j, t, d: (c[t, j] / c[t - d, j] - 1) * 100 if t - d >= 0 and np.isfinite(c[t - d, j]) else np.nan

def dotkniecia(k, prog=0.0):
    Z = cd.zlecenia(S, np.full(n, 3), prog=prog, fs=True); out = []
    for t, j, typ, anul in Z:
        if typ == 0 or not (np.isfinite(c[t, j]) and np.isfinite(atr[t, j]) and atr[t, j] > 0) or not M[t, j]: continue
        l1 = c[t, j] - k * atr[t, j]
        if not l1 > 0: continue
        kon = min(24, anul - 1 - t)
        tw = next((t + q for q in range(1, kon + 1) if t + q < n and l[t + q, j] <= l1 * 0.99), 0)
        if tw: out.append(tw)
    return np.bincount(np.array(out, int), minlength=n)

def zdarzenia(licz, N, okno=6, przerwa=72):
    cs = np.concatenate([[0], np.cumsum(licz)]); ev, ost = [], -10 ** 9
    for t in range(okno, n - 80):
        if cs[t + 1] - cs[t + 1 - okno] >= N and t - ost >= przerwa: ev.append(t); ost = t
    return ev

def wejdz(te, j, y, tp, H):
    if y == 0: q = te
    else:
        lmin, q = np.inf, 0
        for u in range(te, min(te + 13, n - H - 2)):
            lmin = min(lmin, l[u, j])
            if c[u, j] >= lmin * (1 + y / 100): q = u; break
        if not q: return None
    e = c[q, j]
    if not np.isfinite(e) or q + H >= n: return None
    mn, r, ex = np.inf, None, q + H
    for u in range(q + 1, q + H + 1):
        if not np.isfinite(l[u, j]): continue
        mn = min(mn, l[u, j])
        if h[u, j] >= e * (1 + tp / 100): r, ex = tp, u; break
    if r is None: r = (c[ex, j] / e - 1) * 100
    return dict(q=q, r=r - KOSZT - fund(j, q + 0.5, ex + 1.0), dno=(mn / e - 1) * 100 if np.isfinite(mn) else 0.0, h_poz=ex - q)

def marza(T, L):
    lik = -(100 / L - 0.5); return np.where(T.dno <= lik, -100.0, T.r * L)

def cechy(te, licz):
    jb = J["BTC"]; w = c[te] / c[te - 24] - 1
    mm = M[te] & np.isfinite(w)
    szczyt = np.nanmax(c[max(0, te - 720):te + 1, jb])
    return dict(btc24=round(ret(jb, te, 24), 1), btc7d=round(ret(jb, te, 168), 1), btc_szczyt30=round((c[te, jb] / szczyt - 1) * 100, 1),
                szer=round(100 * (w[mm] < -0.10).mean(), 0) if mm.any() else np.nan, liczba=int(licz[max(0, te - 5):te + 1].sum()))

pd.set_option("display.width", 250); pd.set_option("display.max_rows", 500)
wiersze, zap = [], []
los = list(range(400, n - 80, 24))
for k in (4.0, 3.0, 2.0):
    licz = dotkniecia(k)
    for N in (3, 5, 8):
        ev = zdarzenia(licz, N)
        if len(ev) < 5: continue
        for s in INS:
            j = J[s]
            for y in (0, 1, 2):
                for tp in (1, 2, 3, 5):
                    for H in (24, 72):
                        T = pd.DataFrame([dict(te=te, **x) for te in ev if (x := wejdz(te, j, y, tp, H))])
                        B = pd.DataFrame([x for te in los if (x := wejdz(te, j, y, tp, H))]) if (k == 4.0 and N == 3) else None
                        if len(T) < 5: continue
                        rok = idx[T.q.astype(int)].year
                        wr = dict(k=k, N=N, ins=s, odb=y, cel=tp, H=H, zdarzen=len(T), na_rok=round(len(T) / ((idx[-1] - idx[0]).days / 365.25), 1),
                                  WR=round(100 * (T.r > 0).mean(), 0), WR_2324=round(100 * (T.r[rok <= 2024] > 0).mean(), 0),
                                  WR_2526=round(100 * (T.r[rok >= 2025] > 0).mean(), 0), sr=round(T.r.mean(), 2),
                                  dno_med=round(T.dno.median(), 1), dno_90=round(T.dno.quantile(.1), 1), dno_max=round(T.dno.min(), 1),
                                  h_med=int(T.h_poz.median()), x10=round(marza(T, 10).mean(), 1), x20=round(marza(T, 20).mean(), 1),
                                  x30=round(marza(T, 30).mean(), 1))
                        if B is not None and len(B): wr.update(los_WR=round(100 * (B.r > 0).mean(), 0), los_x10=round(marza(B, 10).mean(), 1))
                        wiersze.append(wr)
                        if y == 0 and tp == 3 and H == 72 and s == "BTC":
                            for _, e in T.iterrows():
                                zap.append(dict(k=k, N=N, czas=idx[int(e.te)], **cechy(int(e.te), licz), r_btc=round(e.r, 2), dno_btc=round(e.dno, 1), h=int(e.h_poz)))
R = pd.DataFrame(wiersze); R.to_csv(f"panika_{G}.csv", index=False)
E = pd.DataFrame(zap); E.to_csv(f"panika_dni_{G}.csv", index=False)
print(f"=== {G}: wszystkie warianty ({len(R)}) ===\n" + R.to_string(index=False))
for L in ("x10", "x20", "x30"):
    print(f"\n=== najlepsze pod {L} (>= 3 zdarzenia/rok, WR >= 80%) ===")
    print(R[(R.na_rok >= 3) & (R.WR >= 80)].nlargest(15, L).to_string(index=False))
print("\n=== dni paniki (k=4, N=3), BTC od razu, cel +3%, 72 h ===")
print(E[(E.k == 4.0) & (E.N == 3)].to_string(index=False))
