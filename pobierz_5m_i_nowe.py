#!/usr/bin/env python3
"""Dane do dwoch pomiarow z 15.10 (data.binance.vision, futures USDT-M):

  5m    swiece 5-minutowe 2023-01..2026-10-07 dla 133 monet z swiece_pelne -> scratchpad/m5/{SYM}.parquet
  nowe  lista WSZYSTKICH kontraktow USDT kiedykolwiek notowanych (z wycofanymi), pierwszy miesiac notowan,
        i swiece 1h z pierwszych 4 miesiecy dla notowanych od 2023-02 -> scratchpad/nowe/{SYM}.parquet + _lista.csv
Uzycie: python3 pobierz_5m_i_nowe.py 5m|nowe
"""
import io, os, re, sys, time, zipfile, urllib.request, urllib.parse
from concurrent.futures import ThreadPoolExecutor
import pandas as pd

SP = "/tmp/claude-0/-root-ProjektHAI/d0ab66b8-17c0-4ede-8590-1a5f17719aaa/scratchpad"
SWIECE = "/tmp/opencode/HAI-badania/swiece_pelne.parquet"
BAZA = "https://data.binance.vision/data/futures/um"
S3 = "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision?delimiter=/&prefix="


def get(u, raw=True):
    for proba in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "hai-badania"}), timeout=60) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404: return None
            time.sleep(2 + 3 * proba)
        except Exception:
            time.sleep(2 + 3 * proba)
    return None


def czytaj_zip(b):
    z = zipfile.ZipFile(io.BytesIO(b)); x = pd.read_csv(z.open(z.namelist()[0]), header=None, usecols=[0, 2, 3, 4, 7])
    if not str(x.iloc[0, 0]).isdigit(): x = x.iloc[1:]
    x = x.astype(float); x.columns = ["ms", "high", "low", "close", "qvol"]
    return x


def miesiace(od, do):
    return [f"{d:%Y-%m}" for d in pd.date_range(od, do, freq="MS")]


def jedna_5m(s):
    cel = f"{SP}/m5/{s}.parquet"
    if os.path.exists(cel): return
    czesci = []
    for m in miesiace("2023-01-01", "2026-09-01"):
        b = get(f"{BAZA}/monthly/klines/{s}USDT/5m/{s}USDT-5m-{m}.zip")
        if b: czesci.append(czytaj_zip(b))
    for d in pd.date_range("2026-10-01", "2026-10-07"):
        b = get(f"{BAZA}/daily/klines/{s}USDT/5m/{s}USDT-5m-{d:%Y-%m-%d}.zip")
        if b: czesci.append(czytaj_zip(b))
    x = pd.concat(czesci) if czesci else pd.DataFrame(columns=["ms", "high", "low", "close", "qvol"])
    x = x.drop_duplicates("ms").sort_values("ms")
    for k in ("high", "low", "close", "qvol"): x[k] = x[k].astype("float64")
    x.to_parquet(cel + ".tmp", index=False); os.replace(cel + ".tmp", cel)
    print(f"5m {s}: {len(x)}", flush=True)


def lista_s3(prefix):
    out, marker = [], ""
    while True:
        b = None
        for _ in range(6):
            b = get(S3 + urllib.parse.quote(prefix, safe="/") + (f"&marker={urllib.parse.quote(marker, safe='/')}" if marker else ""))
            if b: break
            time.sleep(10)
        if b is None: raise RuntimeError(f"lista S3 nie przyszla: {prefix}")
        b = b.decode()
        out += re.findall(r"<Prefix>([^<]+)</Prefix>", b)[1:] + re.findall(r"<Key>([^<]+)</Key>", b)
        if "<IsTruncated>true</IsTruncated>" not in b: break
        marker = (re.findall(r"<NextMarker>([^<]+)</NextMarker>", b) or [out[-1]])[0]
    return out


def nowe():
    os.makedirs(f"{SP}/nowe", exist_ok=True)
    pl = f"{SP}/nowe/_lista.csv"
    if not os.path.exists(pl):
        syms = sorted({p.split("/")[-2] for p in lista_s3("data/futures/um/monthly/klines/") if p.endswith("USDT/")})
        print(f"kontraktow USDT w archiwum: {len(syms)}", flush=True)

        def pierwszy(s):
            if not re.fullmatch(r"[A-Z0-9]+USDT", s): return (s, None, None, 0)
            try: k = [x for x in lista_s3(f"data/futures/um/monthly/klines/{s}/1h/") if x.endswith(".zip")]
            except RuntimeError: return (s, None, None, -1)
            ms = sorted(re.findall(r"-(\d{4}-\d{2})\.zip$", x)[0] for x in k)
            return (s, ms[0] if ms else None, ms[-1] if ms else None, len(ms))
        with ThreadPoolExecutor(3) as ex: L = list(ex.map(pierwszy, syms))
        pd.DataFrame(L, columns=["sym", "pierwszy", "ostatni", "miesiecy"]).to_csv(pl, index=False)
    L = pd.read_csv(pl).dropna()
    L = L[(L.pierwszy >= "2023-02") & (L.pierwszy <= "2026-09")]
    print(f"notowane po raz pierwszy 2023-02..2026-09: {len(L)}", flush=True)

    def jedna(r):
        s = r.sym; cel = f"{SP}/nowe/{s}.parquet"
        if os.path.exists(cel): return
        czesci = []
        for m in miesiace(r.pierwszy + "-01", (pd.Timestamp(r.pierwszy + "-01") + pd.DateOffset(months=3)).strftime("%Y-%m-01")):
            if m > "2026-09": break
            b = get(f"{BAZA}/monthly/klines/{s}/1h/{s}-1h-{m}.zip")
            if b: czesci.append(czytaj_zip(b))
        x = pd.concat(czesci) if czesci else pd.DataFrame(columns=["ms", "high", "low", "close", "qvol"])
        x = x.drop_duplicates("ms").sort_values("ms")
        x.to_parquet(cel + ".tmp", index=False); os.replace(cel + ".tmp", cel)
    with ThreadPoolExecutor(8) as ex: list(ex.map(jedna, L.itertuples()))
    print("nowe: gotowe", flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "5m":
        os.makedirs(f"{SP}/m5", exist_ok=True)
        syms = sorted(pd.read_parquet(SWIECE, columns=["sym"]).sym.unique())
        if len(sys.argv) > 2: syms = open(sys.argv[2]).read().split()          # lista z pliku (np. dodatkowe z zestawu 200)
        with ThreadPoolExecutor(6) as ex: list(ex.map(jedna_5m, syms))
        print("5m: gotowe", flush=True)
    else:
        nowe()
