#!/usr/bin/env python3
"""ODBICIE PO ZJEZDZIE (2026-12-17) — czemu shorty z bessy czasem lapia odbicie w ksztalcie V.
System jak wdrozony: zamkniecie ponizej dolka 7 dni, bramka indeks<sr168 i <sr720, cel -5%, max 168 h, bez stopu.
1) mediana ruchu po wejsciu (sciezka ceny, najgorszy ruch przeciw, czas do celu)
2) stan rynku przy wejsciu: spadek altow/BTC 24/72 h, tlok wybic, sygnaly w tej samej dobie, RSI, zmiennosc
3) zasady: nie wchodz gdy ... / wyjdz gdy alty odbija X% w trakcie."""
import os, numpy as np, pandas as pd
exec(open("knyfy.py").read().split("# ---------- 09.12: knyfy")[0])
TP, HMAX = 5.0, 168
Cs = pd.Series
def zm(a, k):
    out = np.full_like(a, np.nan, dtype=np.float64); out[k:] = a[k:] / a[:-k] - 1; return out
i24, i72 = zm(ind, 24), zm(ind, 72)
b24, b72 = zm(c[:, jb].astype(np.float64), 24), zm(c[:, jb].astype(np.float64), 72)
ilo72 = ind / pd.Series(ind).rolling(72).max().to_numpy() - 1           # indeks altow wzgledem szczytu 72 h
r24 = np.vstack([np.full((24, m), np.nan, np.float32), (c[24:] / c[:-24] - 1)])
r72 = np.vstack([np.full((72, m), np.nan, np.float32), (c[72:] / c[:-72] - 1)])
d = pd.DataFrame(c).diff(); up = d.clip(lower=0).ewm(alpha=1 / 14, min_periods=14).mean(); dn = (-d.clip(upper=0)).ewm(alpha=1 / 14, min_periods=14).mean()
rsi = (100 - 100 / (1 + up / dn)).to_numpy(np.float32); del d, up, dn
f24 = np.vstack([np.full((24, m), 0, np.float32), FRc[25:n + 1] - FRc[1:n - 23]])
BR2 = BR["ind<sr168&720"]
BAZA = (c < lo7) & U2 & BR2[:, None]
with np.errstate(invalid="ignore"):
    tlok = np.nansum(BAZA, axis=1) / np.maximum(np.nansum(U2, axis=1), 1)          # odsetek monet przebijajacych dolek w tej godzinie
    wyb = (c < lo7) & U2
    tlok24 = pd.Series(np.nansum(wyb, axis=1)).rolling(24).sum().to_numpy() / np.maximum(np.nansum(U2, axis=1), 1)
pod = c / lo7 - 1
K = (1, 3, 6, 12, 24, 48, 72, 120, 167)
rows, SC = [], []
for j in range(m):
    if j == jb: continue
    last = -1
    for t in np.flatnonzero(BAZA[:, j]):
        if t <= last or t < start or t >= n - 30 or not np.isfinite(o[t + 1, j]): continue
        e, f = o[t + 1, j] * 0.999, t + 1
        ex = min(f + HMAX - 1, n - 1); hh, ll, cc = h[f:ex + 1, j], l[f:ex + 1, j], c[f:ex + 1, j]; ok = np.isfinite(cc)
        if not ok.all():
            q = int(np.argmin(ok)); hh, ll, cc = hh[:q], ll[:q], cc[:q]
        if len(cc) == 0: continue
        hit = ll <= e * (1 - TP / 100)
        if hit.any():
            q = int(np.argmax(hit)); exx = f + q; r = TP - KOSZT + float(FRc[exx + 1, j] - FRc[f, j]) * 100; tr = True
        else:
            q = len(cc) - 1; exx = f + q; r = (e / cc[-1] - 1) * 100 - KOSZT + float(FRc[exx + 1, j] - FRc[f, j]) * 100; tr = False
        mae = (np.nanmax(hh[:q + 1]) / e - 1) * 100
        sc = np.full(HMAX, np.nan, np.float32); sc[:len(cc)] = (cc / e - 1) * 100      # sciezka ceny pelne 168 h (nawet po celu)
        si = np.full(HMAX, np.nan, np.float32); L = min(HMAX, n - f); si[:L] = (ind[f:f + L] / ind[t] - 1) * 100
        rows.append(dict(t=t, f=f, ex=exx, j=j, r=r, traf=tr, mae=mae, godz=q + 1,
            i24=i24[t] * 100, i72=i72[t] * 100, ilo72=ilo72[t] * 100, b24=b24[t] * 100, b72=b72[t] * 100,
            m24=r24[t, j] * 100, m72=r72[t, j] * 100, rsi=rsi[t, j], pod=pod[t, j] * 100, fund=f24[t, j] * 100,
            zm=roz[t, j] / c[t, j] * 100, tlok=tlok[t] * 100, tlok24=tlok24[t] * 100))
        SC.append((sc, si)); last = exx
P = pd.DataFrame(rows); S = np.array([s for s, _ in SC]); SI = np.array([s for _, s in SC])
order = np.argsort(P.f.to_numpy(), kind="stable"); P = P.iloc[order].reset_index(drop=True); S, SI = S[order], SI[order]
P["rok"] = idx[P.f.to_numpy()].year
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 500); pd.set_option("display.max_columns", 40)
print(f"\nTRANSAKCJI {len(P)}, WR {100*(P.r>0).mean():.1f}%, do celu {100*P.traf.mean():.1f}%, srednio {P.r.mean():+.2f}%", flush=True)

# ---- 1) mediana ruchu
print("\n=== 1) RUCH PRZECIW NAM (najwyzej ile cena wzrosla nad wejscie zanim pozycja sie zamknela) ===")
for nm, M in (("wszystkie", P.traf | ~P.traf), ("doszly do celu", P.traf), ("nie doszly", ~P.traf)):
    x = P.mae[M]; print(f"{nm:15} n={M.sum():5}  mediana +{x.median():.1f}%  3/4 +{x.quantile(.75):.1f}%  9/10 +{x.quantile(.9):.1f}%  19/20 +{x.quantile(.95):.1f}%")
print("czas do celu (h) u tych co doszly: mediana", P.godz[P.traf].median(), " 3/4", P.godz[P.traf].quantile(.75), " 9/10", P.godz[P.traf].quantile(.9))
print("ile doszlo do celu w ciagu: " + ", ".join(f"{k} h {100*((P.traf)&(P.godz<=k)).mean():.0f}%" for k in (6, 24, 48, 72, 120, 168)))
print("\nsciezka ceny wzgledem wejscia (mediana; ujemne = dobrze dla shorta), pelne 168 h niezaleznie od wyjscia:")
tab = {}
for nm, M in (("wszystkie", np.ones(len(P), bool)), ("doszly", P.traf.to_numpy()), ("nie doszly", ~P.traf.to_numpy())):
    tab[nm] = [np.nanmedian(S[M, k - 1]) for k in K]
    tab[nm + " alty"] = [np.nanmedian(SI[M, k - 1]) for k in K]
print(pd.DataFrame(tab, index=[f"{k} h" for k in K]).round(1).T.to_string())
print("\nczy nieudane sa 'od razu zle'? cena po 6 h / 24 h — rozklad:")
for k in (6, 24):
    for prog in (0, 3, 5):
        M = S[:, k - 1] > prog
        print(f"  po {k} h cena >{prog}% nad wejsciem: {100*M.mean():.0f}% transakcji, z nich do celu {100*P.traf[M].mean():.0f}%, WR {100*(P.r[M]>0).mean():.0f}%, srednio {P.r[M].mean():+.1f}%")

# ---- 2) stan rynku przy wejsciu: piatki
print("\n=== 2) STAN PRZY WEJSCIU — piatki (1 = najnizsze) ===")
cechy = {"i24": "alty 24h %", "i72": "alty 72h %", "ilo72": "alty od szczytu 72h %", "b24": "BTC 24h %", "b72": "BTC 72h %",
         "m24": "moneta 24h %", "m72": "moneta 72h %", "rsi": "RSI 1h monety", "pod": "pod dolkiem %", "fund": "funding 24h %",
         "zm": "zmiennosc (rozstep 14h/cena) %", "tlok": "tlok w godzinie % monet", "tlok24": "tlok 24h % monet"}
for k, opis in cechy.items():
    x = P[k]
    try: q = pd.qcut(x.rank(method="first"), 5, labels=False)
    except Exception: continue
    g = P.groupby(q).agg(od=(k, "min"), do=(k, "max"), n=("r", "size"), WR=("r", lambda s: 100 * (s > 0).mean()), sr=("r", "mean"),
                         zle=("r", lambda s: 100 * (s < -10).mean()), mae_med=("mae", "median"))
    print(f"\n-- {opis}\n" + g.round(1).to_string())
print("\nnieudane (wynik < -10%) vs reszta — mediany:")
print(pd.DataFrame({"zle": P[P.r < -10][list(cechy)].median(), "reszta": P[P.r >= -10][list(cechy)].median()}).round(2).T.to_string())

# ---- 3) zasady
dni = (idx[-1] - idx[start]).days
def ocen(nazwa, Q):
    Q = Q.sort_values("f").reset_index(drop=True)
    if len(Q) < 30: print(f"{nazwa:42} za malo ({len(Q)})"); return
    sal, mdd, wz, lata = portfel(Q); W = Q[wz]; r = W.r.to_numpy()
    ev = sorted(zip(W.ex, 200 * r / 100)); eq = 1000 + np.cumsum([x for _, x in ev]); e0 = np.concatenate([[1000], eq])
    dd = (e0 / np.maximum.accumulate(e0) - 1).min() * 100
    print(f"{nazwa:42} tx {len(W):5} ({len(W)/dni:.2f}/d)  WR {100*(r>0).mean():5.1f}  sr {r.mean():+5.2f}  PF {r[r>0].sum()/max(-r[r<0].sum(),1e-9):5.2f}  "
          f"najg {r.min():6.1f}  rocznie {(sal/1000-1)*100/lat:+6.1f}%  spadek {dd:6.1f}%  lata " +
          " ".join(f"{y}:{lata.get(y,0)/10:+.0f}%" for y in (2023, 2024, 2025, 2026)), flush=True)
print("\n=== 3a) NIE WCHODZ GDY... (portfel 200 $ z 1000, max 5, cel -5%) ===")
ocen("WDROZONY (bez zmian)", P)
for k, progi in (("i72", (-5, -8, -10, -15)), ("i24", (-3, -5, -8)), ("b72", (-5, -8, -10)), ("ilo72", (-5, -8, -10, -15)),
                 ("m72", (-15, -20, -30)), ("rsi", (15, 20, 25)), ("tlok", (2, 5, 10)), ("tlok24", (10, 20, 30))):
    for p in progi:
        if k.startswith("tlok"): ocen(f"nie gdy {cechy[k]} >= {p}", P[~(P[k] >= p)])
        else: ocen(f"nie gdy {cechy[k]} <= {p}", P[~(P[k] <= p)])

print("\n=== 3b) WYJDZ W TRAKCIE gdy alty odbija o X% od najnizszego punktu od wejscia (pozostale bez zmian) ===")
def wyjscie_alty(X, min_h=0):
    out = []
    for i, rw in P.iterrows():
        f, ex, j, t = int(rw.f), int(rw.ex), int(rw.j), int(rw.t)
        seg = ind[f:ex + 1]; lo = np.minimum.accumulate(np.concatenate([[ind[t]], seg]))[1:]
        sig = (seg >= lo * (1 + X / 100)); sig[:min_h] = False
        if sig.any():
            q = int(np.argmax(sig)); e2 = f + q
            if e2 < ex and np.isfinite(c[e2, j]):
                e = o[f, j] * 0.999
                r = (e / c[e2, j] - 1) * 100 - KOSZT + float(FRc[e2 + 1, j] - FRc[f, j]) * 100
                out.append(dict(rw, r=r, ex=e2)); continue
        out.append(dict(rw))
    return pd.DataFrame(out)
for X in (3, 5, 8, 12):
    ocen(f"wyjdz gdy alty +{X}% od dolka", wyjscie_alty(X))

# ---- 4) okresy jak teraz: kilka wejsc w dobie po zjezdzie altow > 5% w 72 h
print("\n=== 4) DOBY Z TLOKIEM: wejscia po zjezdzie altow (72 h <= -5%) ===")
M = P.i72 <= -5
print(f"takich wejsc {M.sum()} ({100*M.mean():.0f}%), WR {100*(P.r[M]>0).mean():.0f}%, srednio {P.r[M].mean():+.1f}%, wynik < -10%: {100*(P.r[M]<-10).mean():.0f}% (reszta {100*(P.r[~M]<-10).mean():.0f}%)")
print("po latach:\n" + P.assign(zj=M).groupby(["rok", "zj"]).agg(n=("r", "size"), WR=("r", lambda s: 100 * (s > 0).mean()), sr=("r", "mean")).round(1).to_string())
P.to_csv("odbicie.csv", index=False)
