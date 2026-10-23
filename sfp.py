#!/usr/bin/env python3
"""SFP FAILURE FADE na 4h i 1d (2026-10-23, koncept uzytkownika "SFP Failure Fade (wersja systematyczna)").

Na 1h juz zmierzone 05.10 (knot za szczytem/dolkiem 48 h + powrot: 75% przebija, long -0,25% < kontrola). Tu NOWE elementy:
wyzszy interwal (4h, 1d, wyrownane do 00 UTC, z swiec 1h), dolek = fraktal N (N 2 / 3 swiece z kazdej strony, potwierdzony po N),
pierwsze zejscie pod niezlamany dolek, KORPUS z powrotem nad poziomem (otwarcie i zamkniecie > poziom; otwarcie = zamkniecie
poprzedniej swiecy), opcjonalnie "displacement": zamkniecie w gornej polowie swiecy. Tylko LONG (short zamkniety w projekcie).
Wejscie: rynkowo na zamknieciu swiecy SFP (koszt KOSZT + funding). U100 na tamten dzien.
Wyjscia (ustalone przed pomiarem): zegar 1 / 3 / 6 swiec; stop pod knotem SFP (-0,1%) + cel 1R / 2R, max 10 swiec
(przebieg ze swiec 1h, w tej samej godzinie stop przed celem).
KONTROLE: (a) te same monety, losowe chwile (zamkniecie swiecy TF), ta sama regula wyjscia, 5x;
(b) "SFP nieudane" = zejscie pod dolek z zamknieciem PONIZEJ (wybicie) — czy powrot w ogole cos znaczy.
Do tego: lata, polowy, i osobne saldo 20% obok ZBR (zysk/zmiennosc vs gotowka).
"""
import os, sys, time
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import swiat_u100 as U
z = U.z; KOSZT = z.KOSZT


def main():
    Wd = U.zbuduj(); S, idx, n, od, fund, M, pol = Wd["S"], Wd["idx"], Wd["n"], Wd["od"], Wd["fund"], Wd["M"], Wd["pol"]
    c, h, l = S["c"], S["h"], S["l"]; J = c.shape[1]; rr = np.random.default_rng(17)
    assert idx[0].hour == 0
    def agreguj(TF):
        nb = n // TF; sl = slice(0, nb * TF)
        H = np.nanmax(h[sl].reshape(nb, TF, J), axis=1); L = np.nanmin(l[sl].reshape(nb, TF, J), axis=1)
        C = c[TF - 1:nb * TF:TF]; O = np.vstack([np.full((1, J), np.nan), C[:-1]])
        return H, L, C, O, nb
    def wyjscie(t, j, e0, tryb, TF, stop=None):
        """t = indeks swiecy 1h zamkniecia sygnalu; zwrot % po kosztach i fundingu"""
        if tryb[0] == "zegar":
            hh = tryb[1] * TF
            if t + hh >= n: return None
            e1 = c[t + hh, j]; tx = t + hh
        else:
            R = tryb[1]; ryz = e0 - stop
            if ryz <= 0: return None
            cel = e0 + R * ryz; e1 = None
            for k in range(1, 10 * TF + 1):
                if t + k >= n: return None
                if l[t + k, j] <= stop: e1, tx = stop, t + k; break
                if h[t + k, j] >= cel: e1, tx = cel, t + k; break
            if e1 is None: tx = t + 10 * TF; e1 = c[tx, j]
        if not np.isfinite(e1): return None
        return (e1 / e0 - 1) * 100 - KOSZT - fund(j, t + 1, tx + 1)
    TRYBY = [("zegar", 1), ("zegar", 3), ("zegar", 6), ("stop", 1), ("stop", 2)]
    for TF, nzt in ((4, "4h"), (24, "1d")):
        H, L, C, O, nb = agreguj(TF)
        for N in (2, 3):
            for disp in (False, True):
                ev, ev_nie = [], []
                for j in range(J):
                    lv = None; zlamany = True
                    for k in range(2 * N, nb):
                        i = k - N                                          # kandydat na fraktal, potwierdzony na swiecy k
                        okno = L[i - N:i + N + 1, j]
                        if np.isfinite(okno).all() and L[i, j] == okno.min() and (okno == L[i, j]).sum() == 1:
                            lv, zlamany = L[i, j], False
                        if lv is None or zlamany or not np.isfinite(L[k, j]): continue
                        if L[k, j] < lv:
                            zlamany = True
                            t = (k + 1) * TF - 1
                            if t < od or not M[min(t, n - 1), j]: continue
                            if C[k, j] > lv and O[k, j] > lv:
                                if disp and not (C[k, j] - L[k, j] >= 0.5 * (H[k, j] - L[k, j])): continue
                                ev.append((t, j, C[k, j], L[k, j] * 0.999))
                            elif C[k, j] < lv:
                                ev_nie.append((t, j, C[k, j], L[k, j] * 0.999))
                nz = f"{nzt} fraktal N{N}{' + displacement' if disp else ''}"
                if len(ev) < 30: print(f"\n=== {nz}: za malo zdarzen ({len(ev)})"); continue
                print(f"\n=== {nz}: SFP {len(ev)} ({len(ev) / ((n - od) / 24):.2f}/dzien), nieudane (wybicie) {len(ev_nie)}", flush=True)
                for tr in TRYBY:
                    r = np.array([x for x in (wyjscie(t, j, e0, tr, TF, st) for t, j, e0, st in ev) if x is not None])
                    rn = np.array([x for x in (wyjscie(t, j, e0, tr, TF, st) for t, j, e0, st in ev_nie) if x is not None])
                    kon = []
                    for _ in range(5):
                        x = []
                        for t, j, e0, st in ev:
                            ok = np.flatnonzero(M[:, j]); ok = ok[(ok >= od) & (ok < n - 10 * TF - 2) & ((ok + 1) % TF == 0)]
                            if not len(ok): continue
                            tl = int(rr.choice(ok)); e0l = c[tl, j]
                            if not np.isfinite(e0l): continue
                            stl = e0l * (st / e0)                              # ta sama odleglosc stopu w %
                            v = wyjscie(tl, j, e0l, tr, TF, stl)
                            if v is not None: x.append(v)
                        kon.append(np.mean(x))
                    ts = np.array([t for t, j, e0, st in ev][:len(r)])
                    y = idx[np.clip(ts, 0, n - 1)].year
                    lata = ", ".join(f"{yy} {r[y == yy].mean():+.2f}" for yy in np.unique(y))
                    nzw = f"zegar {tr[1]} sw." if tr[0] == "zegar" else f"stop + cel {tr[1]}R"
                    print(f"    {nzw:<14} sr. {r.mean():+.3f}%, mediana {np.median(r):+.2f}, WR {(r > 0).mean():.0%} | KONTROLA losowe {np.mean(kon):+.3f}% "
                          f"(SFP lepsze {sum(r.mean() > k for k in kon)}/5) | nieudane SFP {rn.mean() if len(rn) else np.nan:+.3f}% | "
                          f"polowy {r[ts < pol].mean():+.2f} / {r[ts >= pol].mean():+.2f} | lata {lata}", flush=True)
    print(f"(czas {time.time() - Wd['t_']:.0f} s)")


if __name__ == "__main__":
    main()
