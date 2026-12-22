#!/usr/bin/env python3
"""ZRYWY — CZY COS JE ZAPOWIADA? (2026-12-22, "na tej historii co mamy nie widac schematu?"). 906 perpow Binance z martwymi,
uniwersum top200 obrotu (bez BTC), 2023-01..2026-10. Zryw = zamkniecie za H h >= +X% ORAZ >= +X-2 pkt lepiej niz indeks altow
(zeby nie liczyc wzrostu calego rynku). Dla kazdej cechy znanej na zamknieciu godziny t: przedzialy (granice z 2023-24),
czestosc zrywu w przedziale / czestosc ogolna (= ile razy czesciej), osobno 2023-24 i 2025-26, plus sredni wynik kupna
na zamknieciu t i sprzedazy po H h (po kosztach 0,2%). Na koniec polaczenie 2-3 najlepszych cech wybranych na 2023-24."""
import os, time
import numpy as np, pandas as pd
src = open("macd.py").read()
exec(src.split("\n# =====")[0])
T1 = time.time()
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
C = pd.DataFrame(c); Hh = pd.DataFrame(h)
with np.errstate(invalid="ignore", divide="ignore"):
    V = pd.DataFrame(v)
    F = {}
    F["obrot 1h / mediana 7 d"] = (V / V.rolling(168, min_periods=120).median()).to_numpy()
    F["obrot 24h / sredni 30 d"] = (V.rolling(24).sum() / (V.rolling(720, min_periods=500).sum() / 30)).to_numpy()
    F["rozstep 14h / sredni 30 d (sciskanie)"] = (pd.DataFrame(roz) / pd.DataFrame(roz).rolling(720, min_periods=500).mean()).to_numpy()
    F["zmiana 1h %"] = ch * 100
    F["zmiana 24h %"] = (C / C.shift(24) - 1).to_numpy() * 100
    F["zmiana 30 d %"] = r30 * 100
    F["nad dolkiem 7 d %"] = (c / lo7 - 1) * 100
    hi30 = Hh.rolling(720, min_periods=500).max().to_numpy()
    F["pod szczytem 30 d %"] = (c / hi30 - 1) * 100
    F["funding 72 h %"] = (FRc[1:] - np.vstack([np.zeros((72, m), np.float32), FRc[1:-72]])) * 100
    F["wiek monety (dni)"] = wiek / 24.0
    i24 = (I / I.shift(24) - 1).to_numpy() * 100
    F["rynek altow 24h %"] = np.repeat(i24[:, None], m, axis=1)
    F["godzina UTC"] = np.repeat(idx.hour.to_numpy()[:, None], m, axis=1).astype(float)
    F = {k_: np.asarray(v_, np.float32) for k_, v_ in F.items()}
    del C, Hh, V
    import gc; gc.collect()

def licz(H, X):
    with np.errstate(invalid="ignore", divide="ignore"):
        fw = np.vstack([c[H:] / c[:-H] - 1, np.full((H, m), np.nan)]) * 100
        fi = np.concatenate([ind[H:] / ind[:-H] - 1, np.full(H, np.nan)]) * 100
    Z = (fw >= X) & (fw - fi[:, None] >= X - 2)
    # wczesniejsze zrywy tej monety w 90 dniach (bez zagladania: zryw zakonczony przed t)
    zk = np.vstack([np.zeros((H, m)), Z[:-H].astype(float)])
    zk = np.where(np.isfinite(fw) | True, zk, 0)
    F["zrywy tej monety w 90 d"] = pd.DataFrame(zk).rolling(2160, min_periods=1).sum().to_numpy().astype(np.float32)
    ok = U2 & np.isfinite(fw); ok[:start] = False; ok[-H - 1:] = False
    tt, jj = np.nonzero(ok)
    rok = idx.year.to_numpy()[tt]; ucz = rok <= 2024
    z = Z[tt, jj]; zw = fw[tt, jj] - 0.2
    print(f"\n######## ZRYW = +{X}% w {H} h (i {X-2} pkt ponad rynek) ########")
    print(f"probek {len(tt):,}; zrywow {z.sum():,} = {z.mean()*100:.2f}% godzin-monet; na dobe srednio {z.sum()/((n-start)/24):.1f}"
          f" | 2023-24 {z[ucz].mean()*100:.2f}%  2025-26 {z[~ucz].mean()*100:.2f}%", flush=True)
    p0u, p0s = z[ucz].mean(), z[~ucz].mean()
    NAJ = []
    for nm, A_ in F.items():
        x = A_[tt, jj].astype(float); fin = np.isfinite(x)
        if nm == "godzina UTC":
            gr = np.array([-0.5, 3.5, 7.5, 11.5, 15.5, 19.5, 23.5])
        else:
            gr = np.unique(np.nanquantile(x[ucz & fin], [0, .1, .2, .3, .4, .5, .6, .7, .8, .9, .95, .99, 1]))
            gr[0] -= 1e-9; gr[-1] += 1e-9
        b = np.digitize(x, gr[1:-1]); b[~fin] = -1
        R = []
        for k in range(len(gr) - 1):
            s = b == k
            if s.sum() < 2000: continue
            su, ss = s & ucz, s & ~ucz
            R.append(dict(przedzial=f"{gr[k]:.3g}..{gr[k+1]:.3g}", udzial=round(s.mean()*100, 1),
                          razy_23_24=round(z[su].mean()/p0u, 2), razy_25_26=round(z[ss].mean()/p0s, 2),
                          traf_25_26=round(z[ss].mean()*100, 2), wynik_23_24=round(zw[su].mean(), 3), wynik_25_26=round(zw[ss].mean(), 3)))
        D = pd.DataFrame(R); print(f"\n--- {nm} ---"); print(D.to_string(index=False), flush=True)
        if len(D):
            q = D.razy_23_24.idxmax(); NAJ.append((D.razy_23_24[q], nm, gr[q], gr[q + 1], D.razy_25_26[q]))
    NAJ.sort(reverse=True)
    print("\nNAJLEPSZY przedzial kazdej cechy (wybrany na 2023-24 -> sprawdzenie 2025-26):")
    for r_, nm, a, b_, r2 in NAJ: print(f"  {nm:40s} {a:.3g}..{b_:.3g}: x{r_:.2f} -> x{r2:.2f}")
    # polaczenia 2 i 3 najlepszych (rozne cechy, bez godziny)
    top = [t_ for t_ in NAJ if t_[1] != "godzina UTC"][:4]
    def maska(sel):
        mk = np.ones(len(tt), bool)
        for _, nm, a, b_, _ in sel:
            x = F[nm][tt, jj]; mk &= (x > a) & (x <= b_)
        return mk
    print("\nPOLACZENIA (koszt 0,2% wliczony w wynik; 'na dobe' = ile takich sygnalow dziennie):")
    import itertools
    for kk in (2, 3):
        for sel in itertools.combinations(top, kk):
            mk = maska(sel)
            if mk.sum() < 200: continue
            su, ss = mk & ucz, mk & ~ucz
            yr = {y: round(zw[mk & (rok == y)].mean(), 2) for y in (2023, 2024, 2025, 2026)}
            print(f"  {' + '.join(s_[1] for s_ in sel)}: n {mk.sum():,} ({mk.sum()/((n-start)/24):.1f}/dobe) | "
                  f"x{z[su].mean()/p0u:.2f} -> x{z[ss].mean()/p0s:.2f}, traf 2025-26 {z[ss].mean()*100:.1f}% | sredni wynik po latach {yr}", flush=True)
for H, X in ((4, 8), (24, 20)):
    licz(H, X)
print(f"\nczas {time.time()-T1:.0f}s")
