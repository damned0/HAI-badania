#!/usr/bin/env python3
"""SZPILKI TYLKO NA GATE (28.12). Oferta kupna na Gate stoi x% pod UCZCIWA cena = zamkniecie minuty na Binance * zwykla roznica Gate/Binance (mediana 60 min wstecz).
Cena oferty znana PRZED minuta, w ktorej sie wypelnia; opoznienie 0 albo 1 dodatkowa minuta. Wypelnienie: minimum minuty 0,1% PONIZEJ oferty. Wyjscie po cenie Gate po
0/1/5/15/60 min (0 = zamkniecie tej samej minuty). Lustrzanie short na szpilkach w gore. Koszt liczony potem. Po wejsciu 60 min przerwy na monecie. Dane: oficjalne swiece 1m obu gield."""
import sys, io, gzip, zipfile, time, numpy as np, pandas as pd, requests
from concurrent.futures import ThreadPoolExecutor
R = "".join(l for l in open("zbr_wsp29.py") if l.startswith("L61 =")); exec(R)
MIES = sys.argv[1]; S = requests.Session()
def http(u):
    for p in range(4):
        try:
            r = S.get(u, timeout=90)
            if r.status_code == 404: return None
            r.raise_for_status(); return r.content
        except Exception: time.sleep(3 * (p + 1))
    return None
def gate(s):
    z = http(f"https://download.gatedata.org/futures_usdt/candlesticks_1m/{MIES}/{s}_USDT-{MIES}.csv.gz")
    if z is None: return None
    d = pd.read_csv(io.BytesIO(gzip.decompress(z)), header=None).iloc[:, :6]; d.columns = ["t", "v", "c", "h", "l", "o"]; return d.drop_duplicates("t").set_index("t").astype(float)
def bin_(s):
    for q in (s, "1000" + s, "1000000" + s, "1M" + s):
        z = http(f"https://data.binance.vision/data/futures/um/monthly/klines/{q}USDT/1m/{q}USDT-1m-{MIES[:4]}-{MIES[4:]}.zip")
        if z is None: continue
        f = zipfile.ZipFile(io.BytesIO(z)); d = pd.read_csv(f.open(f.namelist()[0]), header=None, low_memory=False)
        if str(d.iloc[0, 0]).startswith("open"): d = d.iloc[1:]
        d = d.iloc[:, [0, 1, 2, 3, 4, 7]].astype(float); d.columns = ["t", "o", "h", "l", "c", "q"]; d["t"] = (d.t // 1000).astype("int64"); return d.drop_duplicates("t").set_index("t")
    return None
HOR = (0, 1, 5, 15, 60)
def licz(s):
    try:
        g = gate(s); b = bin_(s) if g is not None else None
        if g is None or b is None: return s, None, 0
        t = np.arange(b.index[0], b.index[-1] + 60, 60); B = b.reindex(t); G = g.reindex(t); gc = G.c.ffill(limit=5); bc = B.c
        ob = float(np.nanmedian(pd.Series(B.q).rolling(1440).sum())); baza = np.log(gc / bc).rolling(60, min_periods=30).median(); W = []
        fair = (bc * np.exp(baza)).to_numpy(); go, gh, gl, c_, bl, bh, gv = G.o.to_numpy(), G.h.to_numpy(), G.l.to_numpy(), gc.to_numpy(), B.l.to_numpy(), B.h.to_numpy(), G.v.to_numpy(); vm = pd.Series(gv).rolling(1440, min_periods=300).median().shift(1).to_numpy(); eb = np.exp(baza.to_numpy())
        for op in (0, 1):
            f_ = np.r_[np.full(1 + op, np.nan), fair[:-(1 + op)]]
            for x in (.01, .015, .02, .03, .05, .08):
                for st in (1, -1):
                    L = f_ * (1 - st * x); hit = (gl < L * .999) if st == 1 else (gh > L * 1.001); last = -999
                    for i in np.flatnonzero(hit):
                        if i - last < 60 or i + 61 >= len(t): continue
                        last = i; e = min(L[i], go[i]) if st == 1 else max(L[i], go[i]); skr = bl[i] if st == 1 else bh[i]
                        W.append((s, int(t[i]), op, x, st, *[st * (c_[i + h] / e - 1) * 100 for h in HOR], st * (1 - skr / f_[i] * eb[i]) * 100, gv[i], gv[i] / max(vm[i], 1e-9) if np.isfinite(vm[i]) else np.nan, ob, st * (1 - (gl if st == 1 else gh)[i] / f_[i]) * 100))
        return s, W, len(t)
    except Exception as ex: return s, f"BLAD {type(ex).__name__} {ex}", 0
with ThreadPoolExecutor(6) as P: O = list(P.map(licz, L197))
W = [w for _, a, _ in O if isinstance(a, list) for w in a]; print(MIES, "monet policzonych", sum(isinstance(a, list) for _, a, _ in O), "bez danych", sum(a is None for _, a, _ in O), [(s, a) for s, a, _ in O if isinstance(a, str)][:5])
D = pd.DataFrame(W, columns=["coin", "t", "op", "x", "st"] + [f"r{h}" for h in HOR] + ["bin_ruch", "vol", "vol_x", "obrot", "gleb"]); D.to_parquet(f"zd_{MIES}.parquet", index=False)
print(D.groupby(["op", "x", "st"])[["r0", "r1", "r5", "r15", "r60"]].agg(["mean"]).assign(n=D.groupby(["op", "x", "st"]).size()).round(2).to_string())
