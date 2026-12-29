#!/usr/bin/env python3
"""KAZDA MIESZANKA 3 WSKAZNIKOW (29.12): 13 wskaznikow x 3 stany, wszystkie trojki. Gra: wejscie, wyjscie przy +10% / -10% / po 7 dniach, koszt 0,2%. Wybor 2023-24, sprawdzian 2025-26.
Pewnosc liczona po blokach 2 tygodni; kontrola: te same dane z losowo odwroconym znakiem calych blokow.   python trojki_mieszane29.py trend3.npz"""
import sys, itertools, numpy as np
N = "srednia 7 dni|srednia 20 dni|srednia 50 dni|zmiana 24 h|zmiana 7 dni|zmiana 30 dni|nowy dolek/szczyt 7 dni|miejsce w pudle 7 dni|sila do BTC 7 dni|sila do BTC 30 dni|obrot z ruchem|BTC do sredniej 50 dni|caly rynek 7 dni".split("|")
z = np.load(sys.argv[1]); I = [z[f"i{n}"].astype("int64") + 1 for n in range(13)]; P, rok, bl = z["P10"], z["rok"], z["ty"] // 2; nb = bl.max() + 1; KO = .002; ST = ["W DOL", "srodek", "W GORE"]
v10 = np.where(P == 1, .1, np.where((P == -1) | (P == -2), -.1, np.nan_to_num(np.clip(z["y168"], -.1, .1)))); a, b = rok < 2025, rok >= 2025; rng = np.random.default_rng(7)
TR = list(itertools.combinations(range(13), 3))
def tabela(v):
    """suma i liczba w (trojka, stan, blok) dla calosci"""
    S = np.empty((len(TR), 27, nb)); L = np.empty((len(TR), 27, nb))
    for q, (i, j, k) in enumerate(TR): c = (I[i] * 9 + I[j] * 3 + I[k]) * nb + bl; S[q] = np.bincount(c, v, 27 * nb).reshape(27, nb); L[q] = np.bincount(c, minlength=27 * nb).reshape(27, nb)
    return S, L
ob = np.array([rok[bl == q].min() if (bl == q).any() else 0 for q in range(nb)]); A, B = np.flatnonzero((ob > 0) & (ob < 2025)), np.flatnonzero(ob >= 2025)
def st(S, L, q): s, l = S[..., q], L[..., q]; n = l.sum(-1); m = s.sum(-1) / np.maximum(n, 1); e = s - m[..., None] * l; se = np.sqrt((e ** 2).sum(-1)) / np.maximum(n, 1); return m, m / np.where(se > 0, se, np.nan), n, (l > 0).sum(-1)
def ocen(S, L):
    ma, ta, na, wa = st(S, L, A); mb, tb, nb_, wb = st(S, L, B); s = np.sign(ma); ok = (na >= 1500) & (wa >= 15) & (nb_ >= 1000) & (wb >= 12); w = ok & (np.abs(ma) > KO) & (np.abs(ta) >= 2); zb = s * mb - KO; return ok.sum(), w, zb, w & (s * tb >= 2) & (zb > 0), (s * ma - KO, ta, na, wa, tb, nb_, wb, s)
for nm, v in (("GRA +10 / -10 / 7 dni", v10), ("RUCH 24 h", np.nan_to_num(z["y24"])), ("RUCH 72 h", np.nan_to_num(np.clip(z["y72"], -.5, .5)))):
    S, L = tabela(v); n, w, zb, p, x = ocen(S, L); print(f"\n{nm}: kombinacji z dosc duza liczba przypadkow {n}; dobre w 2023-24: {w.sum()}; z nich na plusie po koszcie w 2025-26: {(zb[w] > 0).sum()} ({(zb[w] > 0).mean():.0%}), sredni wynik {zb[w].mean():+.2%}; potwierdzone: {p.sum()}")
    R = []
    for _ in range(200): f = rng.choice([-1, 1], nb); n_, w_, z_, p_, _x = ocen(S * f, L); R.append((w_.sum(), (z_[w_] > 0).mean() if w_.any() else np.nan, z_[w_].mean() if w_.any() else np.nan, p_.sum()))
    R = np.array(R, float); print(f"   na losowych: dobre {np.median(R[:, 0]):.0f} (5-95%: {np.quantile(R[:, 0], .05):.0f}-{np.quantile(R[:, 0], .95):.0f}), sredni wynik potem {np.nanmean(R[:, 2]):+.2%}, potwierdzone srednio {R[:, 3].mean():.1f}, 95%: {np.quantile(R[:, 3], .95):.0f}, szansa na tyle co u nas lub wiecej {(R[:, 3] >= p.sum()).mean():.0%}")
    q = np.argwhere(p); q = q[np.argsort(-zb[p])][:14]
    for t, c in q:
        i, j, k = TR[t]; r = (c // 9, c // 3 % 3, c % 3); m = (I[i] == r[0]) & (I[j] == r[1]) & (I[k] == r[2]); s = x[7][t, c]; G, Dn = (P[m] == 1).mean(), (P[m] == -1).mean()
        print(f"   {'KUP' if s > 0 else 'SPRZEDAJ'}: {N[i]} {ST[r[0]]} + {N[j]} {ST[r[1]]} + {N[k]} {ST[r[2]]}: 23-24 {x[0][t, c]:+.2%} (blokow {x[3][t, c]}), 25-26 {zb[t, c]:+.2%} (n {x[5][t, c]:.0f}, blokow {x[6][t, c]}, t {abs(x[4][t, c]):.1f}); lata {[f'{s * v[m & (rok == y)].mean() - KO:+.1%}' if (m & (rok == y)).sum() > 200 else '-' for y in (2023, 2024, 2025, 2026)]}; najpierw +10/-10: {G:.0%}/{Dn:.0%}")
