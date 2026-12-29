#!/usr/bin/env python3
"""TROJKI osobno dla KUPNA i SPRZEDAZY (29.12): gra +10/-10/7 dni; a) wynik zwykly, b) po odjeciu sredniej wszystkich monet z tego samego tygodnia (= wybor monety, nie chwili). Reszta jak trojki_mieszane29.  python ... trend3.npz"""
import sys; s = open("trojki_mieszane29.py").read(); exec(compile(s[:s.index("for nm, v in ((")], "x", "exec")); ty = z["ty"]; rng = np.random.default_rng(11)
sr = np.bincount(ty, v10) / np.maximum(np.bincount(ty), 1); print("baza: srednia gry na kupno", {int(y): f"{v10[rok == y].mean():+.2%}" for y in (2023, 2024, 2025, 2026)})
for nm, v, KO in (("ZWYKLE", v10, .002), ("PONAD INNE MONETY", v10 - sr[ty], 0.0)):
    S, L = tabela(v); n, w, zb, p, x = ocen(S, L); sg = x[7]; R = []
    for _ in range(200): n_, w_, z_, p_, x_ = ocen(S * rng.choice([-1, 1], nb), L); R.append([(w_ & (x_[7] == q)).sum() for q in (1, -1)] + [(p_ & (x_[7] == q)).sum() for q in (1, -1)])
    R = np.array(R)
    for i_, (q, nz) in enumerate(((1, "KUPNO"), (-1, "SPRZEDAZ"))):
        ww, pp = w & (sg == q), p & (sg == q); print(f"\n{nm} / {nz}: dobre 23-24: {ww.sum()}, sredni wynik 25-26 {zb[ww].mean() if ww.any() else 0:+.2%}, na plusie {(zb[ww] > 0).mean() if ww.any() else 0:.0%}, potwierdzone {pp.sum()} (losowo srednio {R[:, 2 + i_].mean():.1f}, 95%: {np.quantile(R[:, 2 + i_], .95):.0f})")
        o_ = np.argwhere(ww); o_ = o_[np.argsort(-x[0][ww])]; m10 = [zb[t, c] for t, c in o_[:20]]; print(f"   20 najlepszych z 23-24 potem srednio {np.mean(m10) if m10 else 0:+.2%}")
        k_ = np.argwhere(pp); k_ = k_[np.argsort(-np.minimum(x[0], zb)[pp])][:9]
        for t, c in k_:
            i, j, k = TR[t]; r = (c // 9, c // 3 % 3, c % 3); m = (I[i] == r[0]) & (I[j] == r[1]) & (I[k] == r[2]); print(f"   {N[i]} {ST[r[0]]} + {N[j]} {ST[r[1]]} + {N[k]} {ST[r[2]]}: 23-24 {x[0][t, c]:+.2%}, 25-26 {zb[t, c]:+.2%} (n {x[5][t, c]:.0f}, blokow {x[6][t, c]}); lata {[f'{q * v[m & (rok == y)].mean() - KO:+.1%}' if (m & (rok == y)).sum() > 200 else '-' for y in (2023, 2024, 2025, 2026)]}; +10/-10: {(P[m] == 1).mean():.0%}/{(P[m] == -1).mean():.0%}")
