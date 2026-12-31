#!/usr/bin/env python3
"""KRONOS-small NA HISTORII (31.12): 30 sciezek po 12 h na probke, zapis surowych prognoz do kronos31_CZESC.csv.  python kronos31.py DANE.npz CZESC ILE_CZESCI [LIMIT]"""
import sys, time, os, numpy as np, pandas as pd, torch, kronos_szybki as ks
from concurrent.futures import ProcessPoolExecutor
from model.kronos import calc_time_stamps
D = np.load(sys.argv[1]); C, N = int(sys.argv[2]), int(sys.argv[3]); W, M, t = D["W"], D["M"], D["t"]; I = np.arange(len(W))[C::N]; I = I[:int(sys.argv[4])] if len(sys.argv) > 4 else I; LB, H, SC = 400, 12, 30; G = {}
st = lambda x: torch.from_numpy(calc_time_stamps(pd.Series(pd.to_datetime(x, unit="s"))).values.astype("float32"))
def jedna(n):
    if not G: torch.set_num_threads(1); G["m"] = ks.laduj()
    i, j, v = M[n]; i = int(i); a = W[n].astype("float64"); p = a[LB - 1, 3]; a[:, :4] *= 100 / p; h = a[:LB].astype("float32"); mu, sd = h.mean(0), h.std(0); z = np.clip((h - mu) / (sd + 1e-5), -5, 5); torch.manual_seed(n)
    o = ks.sciezki(*G["m"], torch.from_numpy(z), st(t[i - LB + 1:i + 1]), st(t[i + 1:i + H + 1]), SC)[0].numpy()[..., :4] * (sd[:4] + 1e-5) + mu[:4]; f = a[LB:]; x = .9 * v * np.sqrt(H) * 100; bl, bh = h[-48:, 2].min(), h[-48:, 1].max(); g, d = o.max((1, 2)), o.min((1, 2)); k = o[:, -1, 3] - 100
    return dict(n=n, i=i, j=int(j), x=x, zl=float(z[-1, 3]), r48=100 / h[-49, 3] * 100 - 100, k_med=np.median(k), k_sr=k.mean(), k_plus=(k > 0).mean(), k_long=(g >= 100 + x).mean(), k_short=(d <= 100 - x).mean(), k_pud=((g <= bh) & (d >= bl)).mean(), k_zak=np.median(g - d),
                y=f[-1, 3] - 100, y_long=float(f[:, 1].max() >= 100 + x), y_short=float(f[:, 2].min() <= 100 - x), y_pud=float(f[:, 1].max() <= bh and f[:, 2].min() >= bl), y_zak=f[:, 1].max() - f[:, 2].min())
if __name__ == "__main__":
    t0 = time.time(); R = []
    with ProcessPoolExecutor(os.cpu_count() if len(sys.argv) < 5 else 2) as e:
        for q, r in enumerate(e.map(jedna, I)):
            R.append(r)
            if q % 50 == 0: print(q, len(I), round(time.time() - t0), "s", flush=True); pd.DataFrame(R).to_csv(f"kronos31_{C}.csv", index=False)
    pd.DataFrame(R).to_csv(f"kronos31_{C}.csv", index=False); print("gotowe", len(R), round(time.time() - t0), "s")
