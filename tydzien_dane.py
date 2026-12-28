#!/usr/bin/env python3
"""TYDZIEN — DOPISEK DANYCH od 12.2026 do wczoraj (kopia zestaw_dopisz.py): 1h, 5m i funding Binance USDT-perp od 2026-10 (5m) / 2026-11 (1h) do ostatniego pelnego dnia archiwum.
Miesiac z archiwum miesiecznego, a gdy go nie ma — z plikow dziennych. Funding: tylko miesieczny (grudnia moze jeszcze nie byc)."""
import io, os, re, sys, zipfile, datetime as dt
from concurrent.futures import ThreadPoolExecutor
import pandas as pd
from zestaw_gb import get, lista_s3, BB
K, N = int(sys.argv[1]), int(sys.argv[2])
KON = dt.datetime.now(dt.timezone.utc).date() - dt.timedelta(1)
MC = []; _d = KON.replace(day=1)
while (_d.year, _d.month) >= (2026, 12): MC.append((_d.year, _d.month)); _d = (_d - dt.timedelta(1)).replace(day=1)
sy = sorted({p.split("/")[-2] for p in lista_s3("data/futures/um/daily/klines/") if p.endswith("USDT/")})
sy = [s for s in sy if re.fullmatch(r"[A-Z0-9]+USDT", s)][K::N]
def wcz(u, kol):
    b = get(u)
    if not b: return None
    z = zipfile.ZipFile(io.BytesIO(b)); x = pd.read_csv(z.open(z.namelist()[0]), header=None)
    if not str(x.iloc[0, 0]).isdigit(): x = x.iloc[1:]
    x = x.iloc[:, list(kol)].astype(float); x.columns = list(kol.values()); return x
KL = {0: "ms", 1: "open", 2: "high", 3: "low", 4: "close", 5: "volume", 7: "qvol"}
def miesiac(s, tf, y, m):
    x = wcz(f"{BB}/monthly/klines/{s}/{tf}/{s}-{tf}-{y}-{m:02d}.zip", KL)
    if x is not None: return [x]
    d = dt.date(y, m, 1); L = []
    while d.month == m and d <= KON:
        L.append(wcz(f"{BB}/daily/klines/{s}/{tf}/{s}-{tf}-{d}.zip", KL)); d += dt.timedelta(1)
    return [q for q in L if q is not None]
def jedna(s):
    w = {}
    for tf in ("1h", "5m"):
        c = [q for y, m in MC for q in miesiac(s, tf, y, m)]
        if c:
            x = pd.concat(c).drop_duplicates("ms").sort_values("ms"); os.makedirs(f"dop/{tf}", exist_ok=True); x.to_parquet(f"dop/{tf}/{s}.parquet", index=False)
            w[tf] = (len(x), int(x.ms.max()))
    f = [wcz(f"{BB}/monthly/fundingRate/{s}/{s}-fundingRate-{y}-{m:02d}.zip", {0: "ms", 2: "rate"}) for y, m in MC]; f = [q for q in f if q is not None]
    if f: os.makedirs("dop/funding", exist_ok=True); pd.concat(f).to_parquet(f"dop/funding/{s}.parquet", index=False); w["f"] = sum(map(len, f))
    return s, w
with ThreadPoolExecutor(12) as ex: R = list(ex.map(jedna, sy))
print(f"shard {K}/{N}: symboli {len(sy)}, z 1h {sum('1h' in w for _, w in R)}, z 5m {sum('5m' in w for _, w in R)}, z fundingiem {sum('f' in w for _, w in R)}")
print("ostatnia swieca 1h:", pd.to_datetime(max(w["1h"][1] for _, w in R if "1h" in w), unit="ms"))
print("przyklad", R[:3])
