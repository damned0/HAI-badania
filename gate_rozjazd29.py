#!/usr/bin/env python3
"""ROZJAZD GATE/BINANCE NA KONIEC MINUTY (28.12), wszystko znane przed wejsciem. d = Gate/Binance wzgledem zwyklej roznicy (mediana 60 min wstecz). d <= -x -> kupno na Gate po
OTWARCIU nastepnej minuty (op=1: jeszcze minute pozniej), wyjscie po 1/5/15/60/240 min albo gdy rozjazd zniknie (<0,2%, najdluzej 60 min; rz). Lustrzanie short. Bez kosztow; koszt liczony w podsumowaniu."""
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
HOR = (1, 5, 15, 60, 240)
def licz(s):
    try:
        g = gate(s); b = bin_(s) if g is not None else None
        if g is None or b is None: return s, None, 0
        t = np.arange(b.index[0], b.index[-1] + 60, 60); B = b.reindex(t); G = g.reindex(t); gc = G.c.ffill(limit=5); ob = float(np.nanmedian(pd.Series(B.q).rolling(1440).sum()))
        baza = np.log(gc / B.c).rolling(60, min_periods=30).median().shift(1); d = (gc / B.c * np.exp(-baza) - 1).to_numpy(); go, c_, gv, bc = G.o.to_numpy(), gc.to_numpy(), G.v.fillna(0).to_numpy(), B.c.to_numpy(); W = []
        for op in (0, 1):
            for x in (.005, .01, .015, .02, .03, .05):
                for st in (1, -1):
                    hit = (st * d <= -x) & (gv > 0); last = -999
                    for i in np.flatnonzero(hit):
                        k = i + 1 + op
                        if i <= last or k + 241 >= len(t) or not np.isfinite(go[k]) or gv[k] <= 0: continue
                        e = go[k]; z = np.flatnonzero(st * d[k:k + 60] > -.002); zb = int(z[0]) if len(z) else 59; last = k + zb if zb < 59 else i + 60
                        w0 = max(i - 60, 0); W.append((s, int(t[i]), op, x, st, *[st * (c_[k + h - 1] / e - 1) * 100 for h in HOR], st * (c_[k + zb] / e - 1) * 100, zb + 1, -st * d[i] * 100, st * (bc[i] / bc[max(i - 15, 0)] - 1) * 100, st * (bc[k + zb] / bc[i] - 1) * 100, gv[i:k + 1].sum(), ob))
        return s, W, len(t)
    except Exception as ex: return s, f"BLAD {type(ex).__name__} {ex}", 0
with ThreadPoolExecutor(6) as P: O = list(P.map(licz, L197))
W = [w for _, a, _ in O if isinstance(a, list) for w in a]; print(MIES, "monet policzonych", sum(isinstance(a, list) for _, a, _ in O), "bez danych", sum(a is None for _, a, _ in O), [(s, a) for s, a, _ in O if isinstance(a, str)][:5])
D = pd.DataFrame(W, columns=["coin", "t", "op", "x", "st"] + [f"r{h}" for h in HOR] + ["rz", "min_z", "rozjazd", "bin15", "bin_po", "vol", "obrot"]); D.to_parquet(f"zd_{MIES}.parquet", index=False)
print(D.groupby(["op", "x", "st"])[["r1", "r5", "r15", "r60", "rz"]].agg(["mean"]).assign(n=D.groupby(["op", "x", "st"]).size()).round(2).to_string())
