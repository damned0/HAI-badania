#!/usr/bin/env python3
"""SPADAJACY NOZ POD DZWIGNIE (2026-12-03). Sygnaly jak SYSTEM 75 (F+S, limit k x rozstep 14 h). Wejscie E ma po wypelnieniu
dno mediana -7%, 10% tx -35..-41% -> przy 10x wiekszosc likwidacji. Tu: inne sposoby wejscia/wyjscia, liczone pod dzwignie.
  odbicie y: po dotknieciu limitu czekamy (do W h) az zamkniecie godziny bedzie >= najnizsza cena od dotkniecia x (1+y%);
             wchodzimy po tym zamknieciu (bez zagladania w przyszlosc); y=0 -> stare wejscie po limicie.
  stop s:    twarde wyjscie -s% od wejscia (+0,3% poslizgu); swieca z celem i stopem naraz liczona jako STOP (ostroznie).
  cel tp, max H h.  Wynik przy dzwigni L: likwidacja (strata calej marzy) gdy dolek <= -(100/L - 0,5)% i nie bylo stopu wczesniej.
Metryki: liczba/rok, WR, sr wynik x1, dolek po wejsciu (mediana/90%/99%), sr wynik na marze przy 5/10/20x, WR 2025-26,
najwiecej sygnalow w jednej godzinie (stado)."""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import swiat_u100 as U
cd, KOSZT = U.cd, U.KOSZT
Wd = U.zbuduj(); S, idx, n, M, fund, kol = Wd["S"], Wd["idx"], Wd["n"], Wd["M"], Wd["fund"], Wd["kol"]
c, l, h, atr = S["c"], S["l"], S["h"], S["atr"]
G = os.environ.get("GIELDA", "gate"); W = int(os.environ.get("OKNO_ODB", "12")); H = 24; POSL = 0.3

def dotkniecia(Z, k):
    out = []
    for t, j, typ, anul in Z:
        if typ == 0 or t >= n - 30 - H - W - 24 or not (np.isfinite(c[t, j]) and np.isfinite(atr[t, j]) and atr[t, j] > 0) or not M[t, j]: continue
        l1 = c[t, j] - k * atr[t, j]
        if not l1 > 0: continue
        kon = min(24, anul - 1 - t)
        tw = next((t + q for q in range(1, kon + 1) if l[t + q, j] <= l1 * 0.99), 0)
        if tw: out.append((t, tw, j, l1))
    return out

def transakcje(D, y, tp, s):
    out = []
    for t, tw, j, l1 in D:
        if y == 0: q, e = tw, l1; mn = l[tw, j]          # stare wejscie: dolek liczony od swiecy wypelnienia
        else:
            lmin, q = np.inf, 0
            for u in range(tw, tw + W + 1):
                lmin = min(lmin, l[u, j])
                if np.isfinite(c[u, j]) and c[u, j] >= lmin * (1 + y / 100): q = u; break
            if not q: continue
            e = c[q, j]; mn = np.inf
        r, ex = None, q + H
        for u in range(q + 1, q + H + 1):
            if not np.isfinite(l[u, j]): continue
            mn = min(mn, l[u, j])
            if s and l[u, j] <= e * (1 - s / 100): r, ex = -s - POSL, u; break
            if tp and h[u, j] >= e * (1 + tp / 100): r, ex = tp, u; break
        if r is None: r = (c[ex, j] / e - 1) * 100
        if not np.isfinite(r): continue
        dno = (mn / e - 1) * 100 if np.isfinite(mn) else 0.0
        if s and y == 0 and dno <= -s and r > -s - POSL: r = -s - POSL      # stary sposob: stop trafiony juz w swiecy wypelnienia
        seg = l[q + 1:ex + 1, j]; hdno = int(np.nanargmin(seg)) + 1 if np.isfinite(seg).any() else 0
        out.append(dict(t0=t, tq=q, ex=ex, sym=kol[j], e=e, r=r - KOSZT - fund(j, q + 0.5, ex + 1.0), dno=dno,
                        h_dno=hdno, h_poz=ex - q, rozst=atr[t, j] / c[t, j] * 100))
    return pd.DataFrame(out)

def na_marzy(T, L, s):
    lik = -(100 / L - 0.5)
    if s and -s - POSL > lik: return T.r * L          # stop przed likwidacja
    return np.where(T.dno <= lik, -100.0, T.r * L)

Z = {(p): cd.zlecenia(S, np.full(n, 3), prog=p, fs=True) for p in (0.0, 0.4)}
if os.environ.get("ZAPISZ"):      # 03.12: pelna lista transakcji jednego wariantu "prog:k:odb:cel:stop"
    for w in os.environ["ZAPISZ"].split():
        pr, k, y, tp, s_ = map(float, w.split(":")); T = transakcje(dotkniecia(Z[pr], k), y, tp, s_)
        T.assign(czas_wej=idx[T.tq.astype(int)], czas_wyj=idx[T.ex.astype(int)]).to_csv(f"noz_tx_{G}_{w.replace(':', '_')}.csv", index=False)
        print("zapisano", w, len(T))
    sys.exit(0)
wiersze = []
for pr in (0.0, 0.4):
    for k in (2.0, 3.0, 4.0):
        D = dotkniecia(Z[pr], k)
        for y in (0, 1, 2, 3, 5):
            for tp in (2, 3, 5):
                for s in (0, 3, 5, 8):
                    T = transakcje(D, y, tp, s)
                    if len(T) < 20: continue
                    rok = idx[T.tq.astype(int)].year; lat = (idx[n - 1] - idx[0]).days / 365.25
                    nowe = (rok >= 2025)
                    wiersze.append(dict(prog=pr, k=k, odb=y, cel=tp, stop=s, tx=len(T), na_rok=round(len(T) / lat, 1),
                        WR=round(100 * (T.r > 0).mean(), 1), WR_2526=round(100 * (T.r[nowe] > 0).mean(), 1) if nowe.any() else np.nan,
                        sr_x1=round(T.r.mean(), 2), dno_med=round(T.dno.median(), 1), dno_90=round(T.dno.quantile(.1), 1),
                        dno_99=round(T.dno.quantile(.01), 1), x5=round(na_marzy(T, 5, s).mean(), 1), x10=round(na_marzy(T, 10, s).mean(), 1),
                        x20=round(na_marzy(T, 20, s).mean(), 1), stado=int(T.groupby("tq").size().max())))
R = pd.DataFrame(wiersze); R.to_csv(f"noz_{G}.csv", index=False)
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 400)
print(f"=== {G}: wszystkie warianty ({len(R)}) ===")
print(R.to_string(index=False))
for L in ("x10", "x20"):
    print(f"\n=== najlepsze pod {L} (WR >= 75%, WR 2025-26 >= 70%, >= 10 tx/rok) ===")
    print(R[(R.WR >= 75) & (R.WR_2526 >= 70) & (R.na_rok >= 10)].nlargest(15, L).to_string(index=False))
