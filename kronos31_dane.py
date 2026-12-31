#!/usr/bin/env python3
"""KRONOS NA HISTORII, dane (31.12): 240 chwil od 2025-09-01 (po publikacji modelu, 08.2025), w kazdej 40 losowych ze 150 najwiekszych krypto z tamtej chwili; 400 swiec 1h przed + 12 po (tylko do oceny).  python kronos31_dane.py KATALOG(1h) WYJSCIE.npz"""
import sys, os
K = sys.argv[1]; s = open(os.path.dirname(os.path.abspath(__file__)) + "/ruch412.py").read(); s = s[:s.index("ch = np.flatnonzero")].replace("<= 100", "<= 150").replace('("high", "low", "close", "volume")', '("open", "high", "low", "close", "volume")').replace("H, L, C, V = (pd.DataFrame(Q[k])", "OO, H, L, C, V = (pd.DataFrame(Q[k])").replace("H, L, C, O, U = (a[kol] for a in (H, L, C, O, U))", "OO, V, H, L, C, O, U = (a[kol] for a in (OO, V, H, L, C, O, U))")
exec(compile(s, "x", "exec")); LB, HZ = 400, 12; A = np.stack([a.to_numpy("float64") for a in (OO, H, L, C, V, O)], -1); UN = U.to_numpy(); rng = np.random.default_rng(31); od = np.flatnonzero(ix >= "2025-09-01")[0] + LB * 0; ch = np.linspace(od, len(ix) - HZ - 2, 240).astype(int) + rng.integers(0, 12, 240); ch = np.minimum(ch, len(ix) - HZ - 2)
r = C.pct_change(fill_method=None).clip(-.5, .5); V_ = (.5 * r.rolling(24, min_periods=20).std() + .5 * r.rolling(168, min_periods=120).std()).to_numpy(); W, M = [], []
for i in ch:
    d = [j for j in np.flatnonzero(UN[i]) if np.isfinite(A[i - LB + 1:i + HZ + 1, j]).all() and np.isfinite(V_[i, j]) and A[i - LB + 1:i + 1, j, 3].std() > 0]
    for j in rng.choice(d, min(40, len(d)), replace=False): W.append(A[i - LB + 1:i + HZ + 1, j].astype("float32")); M.append((i, j, V_[i, j]))
np.savez_compressed(sys.argv[2], W=np.array(W), M=np.array(M), kol=np.array(kol), t=ix.as_unit("s").asi8); print("probek", len(W), "chwil", len(set(ch)), "od", ix[ch[0]], "do", ix[ch[-1]])
