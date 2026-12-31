#!/usr/bin/env python3
"""KiT NA HISTORII, dane (31.12): 28 monet, ktore model zna; chwile rowno od 2026-01-06 (uczyl sie do 2025-12-31); 1848 swiec 1h przed (rozgrzanie sredniej obrotu) + 12 po (tylko do oceny).  python kit31_dane.py KATALOG(1h) WYJSCIE.npz ILE_CHWIL"""
import sys, os
K = sys.argv[1]; Z = "AAVE ADA ALGO APT ATOM AVAX BCH BNB BTC DOGE DOT ETH FIL GRAM HBAR INJ LINK LTC NEAR POL SEI SOL SUI TRX UNI XLM XRP ZEC".split(); s = open(os.path.dirname(os.path.abspath(__file__)) + "/ruch412.py").read(); s = s[:s.index("ch = np.flatnonzero")]
def z(a, b):
    global s; assert s.count(a) == 1, a; s = s.replace(a, b)
z('("high", "low", "close", "volume")}', '("open", "high", "low", "close", "volume")}'); z("H, L, C, V = (pd.DataFrame(Q[k]) for k in (\"high\", \"low\", \"close\", \"volume\"))", "OO, H, L, C, V = (pd.DataFrame(Q[k]) for k in (\"open\", \"high\", \"low\", \"close\", \"volume\"))"); z("if s in NK: continue", "if s[:-4] not in Z: continue"); z("H, L, C, O, U = (a[kol] for a in (H, L, C, O, U))", "OO, V, H, L, C, O, U = (a[kol] for a in (OO, V, H, L, C, O, U))")
exec(compile(s, "x", "exec")); LB, HZ = 1848, 12; A = np.stack([a.to_numpy("float64") for a in (OO, H, L, C, V)], -1); rng = np.random.default_rng(31); od = np.flatnonzero(ix >= "2026-01-06")[0]; NC = int(sys.argv[3])
ch = np.minimum(np.linspace(od, len(ix) - HZ - 2, NC).astype(int) + rng.integers(0, 12, NC), len(ix) - HZ - 2); r = C.pct_change(fill_method=None).clip(-.5, .5); V_ = (.5 * r.rolling(24, min_periods=20).std() + .5 * r.rolling(168, min_periods=120).std()).to_numpy(); W, M = [], []
for i in ch:
    for j in range(len(kol)):
        a = A[i - LB + 1:i + HZ + 1, j]
        if np.isfinite(a).all() and (a[:, :4] > 0).all() and np.isfinite(V_[i, j]): W.append(a); M.append((i, j, V_[i, j]))
p = rng.permutation(len(W)); np.savez_compressed(sys.argv[2], W=np.array(W)[p], M=np.array(M)[p], kol=np.array(list(kol), dtype="U20"), t=ix.as_unit("s").asi8); print("probek", len(W), "chwil", len(set(ch)), "monety", len(kol), "brak:", sorted(set(Z) - {k[:-4] for k in kol}), "od", ix[ch[0]], "do", ix[ch[-1]])
