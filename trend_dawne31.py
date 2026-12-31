#!/usr/bin/env python3
"""TREND BTC+ETH na latach niewidzianych (31.12): dlugo, gdy dzienne zamkniecie > sredniej N dni, inaczej gotowka; 2018-2022, swiece dzienne Binance spot; koszt 0,1% na strone. Po rowno BTC i ETH.  python trend_dawne31.py"""
import json, time, urllib.request, numpy as np
from datetime import datetime, timezone
def sw(s):
    w = []; t = int(datetime(2017, 8, 17, tzinfo=timezone.utc).timestamp() * 1000); k = int(datetime(2026, 12, 27, tzinfo=timezone.utc).timestamp() * 1000)
    while t < k:
        q = json.load(urllib.request.urlopen(f"https://data-api.binance.vision/api/v3/klines?symbol={s}&interval=1d&startTime={t}&limit=1000", timeout=20))
        if not q: break
        w += [(x[0], float(x[4])) for x in q if x[0] < k]; t = q[-1][0] + 86400000
    return np.array(w)
B, E = sw("BTCUSDT"), sw("ETHUSDT"); assert (B[:, 0] == E[:, 0]).all(); rok = np.array([datetime.fromtimestamp(t / 1000, timezone.utc).year for t in B[:, 0]]); print("dni", len(B))
def rw(c, n):
    s = np.convolve(c, np.ones(n) / n, "full")[:len(c)]; p = (c > s).astype(float); p[:n] = 0; r = np.zeros(len(c)); r[1:] = p[:-1] * (c[1:] / c[:-1] - 1); zm = np.abs(np.diff(p, prepend=0)); return r - zm * .001, int((np.diff(p, prepend=0) > 0).sum())
print("srednia | suma % na wejscie wg roku | 2018-22 rocznie, spadek | 2023-26 rocznie, spadek")
for n in (25, 30, 35, 40, 45, 50, 55, 60, 70, 80, 100):
    r = (rw(B[:, 1], n)[0] + rw(E[:, 1], n)[0]) / 2; o = []
    for a, b in ((2018, 2022), (2023, 2026)):
        k = (rok >= a) & (rok <= b); e = np.cumprod(1 + r[k]); o.append(f"{100 * (e[-1] ** (365 / k.sum()) - 1):+5.0f}% / {100 * (e / np.maximum.accumulate(e) - 1).min():.0f}%")
    print(n, {y: round(100 * float(np.prod(1 + r[rok == y]) - 1)) for y in range(2018, 2027)}, "|", " | ".join(o))
