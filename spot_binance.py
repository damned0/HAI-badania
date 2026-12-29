#!/usr/bin/env python3
"""Kiedy moneta miala zwykly rynek (spot USDT) na Binance: pierwszy i ostatni miesiac wg spisu plikow data.binance.vision -> spot_binance.json {baza: [RRRR-MM, RRRR-MM]}"""
import re, json, time, requests, concurrent.futures as cf
U = "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision"; S = requests.Session()
def spis(pre, dl="/"):
    m, o = "", []
    while True:
        for q in range(6):
            try: r = S.get(U, params=dict(prefix=pre, delimiter=dl, marker=m), timeout=25); r.raise_for_status(); x = r.text; break
            except requests.RequestException: time.sleep(2 * q + 1)
        else: raise SystemExit("spis nie dziala")
        o += re.findall(r"<Prefix>([^<]+/)</Prefix>", x)[0 if m == "" else 0:] + re.findall(r"<Key>([^<]+)</Key>", x)
        if "<IsTruncated>true" not in x: return o
        m = re.findall(r"<NextMarker>([^<]+)", x)[0]
P = "data/spot/monthly/klines/"; L = sorted({x.split("/")[4] for x in spis(P) if x.count("/") == 5 and x.split("/")[4].endswith("USDT")}); print("par USDT", len(L))
def jeden(s): d = sorted(set(re.findall(r"-1d-(\d{4}-\d{2})\.zip", " ".join(spis(f"{P}{s}/1d/"))))); return s[:-4], [d[0], d[-1]] if d else None
with cf.ThreadPoolExecutor(8) as e: D = {a: b for a, b in e.map(jeden, L) if b}
json.dump(D, open("spot_binance.json", "w"), sort_keys=True); print(len(D), {k: D.get(k) for k in ("BTC", "ZRO", "PEPE", "HYPE", "XMR", "BTW", "M")}); import collections; print(collections.Counter(v[1] for v in D.values()).most_common(5))
