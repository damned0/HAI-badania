#!/usr/bin/env python3
"""ZESTAW GB: Binance + Gate, wszystkie kontrakty USDT notowane 2023-01..2026-09, LACZNIE Z WYCOFANYMI (2026-10-20,
"zrób pełne WFV ... 3 uniwersa 300 / 150 / 75 ... trzy zestawy tych samych danych").

Po co: wyniki na 98 dzisiejszych monetach sa optymistyczne (monety wybrane dzis = przetrwaly; ustawienia dobierane na nich).
Zestaw do walidacji na uniwersach "na tamten dzien": co miesiac top N wg obrotu z poprzednich 30 dni, tylko monety
notowane wtedy na OBU gieldach. Nic nie jest symulowane ani dosztukowane — moneta, ktorej nie bylo, nie istnieje.

Tryby:
  lista                 lista kontraktow z archiwum Binance (S3) + pierwszy/ostatni miesiac -> gb_lista.csv
  dane  K N             shard K z N: dla kazdej monety 1h i 5m Binance + Gate, funding Binance + Gate
                        -> gb_out/{1h_binance,1h_gate,funding}_K.parquet, gb_out/m5b/{SYM}.parquet, gb_out/m5g/{SYM}.parquet
  m1    K N             shard K z N: swiece 1m Binance + Gate miesiac po miesiacu (bez zapisu swiec), wejscia limitu 1m
                        (6/8/10% pod max zamkniec 5 min, model C, 12 h, jedna pozycja na monete) -> gb_out/m1_{gielda}_K.parquet
  scal                  laczy shardy 1h / funding / m1 w pliki paczki + wolumen miesieczny -> gb_paczka/
                        (5m zostaje w paczkach per shard: m5b_K.tar, m5g_K.tar)
Nazwy: SYM = nazwa bazowa kontraktu Binance (BTC, 1000PEPE); Gate po swojej nazwie (PEPE), mapowanie w gb_lista.csv.
Ceny Gate i Binance moga sie roznic mnoznikiem (1000PEPE vs PEPE) — strategie licza w %, wiec to bez znaczenia.
Gate: wolumen w kontraktach x mnoznik (z API; dla wycofanych z Gate brak mnoznika -> wolumen NaN).
"""
import gzip, io, json, os, re, sys, time, zipfile, tarfile, urllib.request, urllib.parse
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd

TU = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(TU, "gb_out")
BB = "https://data.binance.vision/data/futures/um"
S3 = "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision?delimiter=/&prefix="
GG = "https://download.gatedata.org/futures_usdt"
OD, DO = os.environ.get("ZESTAW_OD", "2023-01"), os.environ.get("ZESTAW_DO", "2026-09")   # 24.10: ZESTAW_OD=2020-01 ZESTAW_DO=2022-12 = lata krachow
MIES = [f"{d:%Y-%m}" for d in pd.date_range(OD + "-01", DO + "-01", freq="MS")]
SZYBKO = os.environ.get("SZYBKO") == "1"
KOSZT = 0.0885


def get(u, ok404=(400, 403, 404)):
    for p in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "hai-badania"}), timeout=90) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code in ok404: return None
            time.sleep(2 + 4 * p)
        except Exception:
            time.sleep(2 + 4 * p)
    return None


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


# ---------------------------------------------------------------- lista
def lista():
    syms = sorted({p.split("/")[-2] for p in lista_s3("data/futures/um/monthly/klines/") if p.endswith("USDT/")})
    syms = [s for s in syms if re.fullmatch(r"[A-Z0-9]+USDT", s)]
    print(f"kontraktow USDT w archiwum Binance: {len(syms)}", flush=True)

    def zakres(s):
        try: k = [x for x in lista_s3(f"data/futures/um/monthly/klines/{s}/1h/") if x.endswith(".zip")]
        except RuntimeError: return (s, None, None)
        ms = sorted(re.findall(r"-(\d{4}-\d{2})\.zip$", x)[0] for x in k)
        return (s, ms[0] if ms else None, ms[-1] if ms else None)
    with ThreadPoolExecutor(4) as ex: L = list(ex.map(zakres, syms))
    D = pd.DataFrame(L, columns=["binance", "pierwszy", "ostatni"]).dropna()
    D = D[(D.ostatni >= OD) & (D.pierwszy <= DO)].copy()
    D["sym"] = D.binance.str[:-4]
    # mnozniki Gate (tylko kontrakty dzis notowane na Gate)
    gc = json.loads(get("https://api.gateio.ws/api/v4/futures/usdt/contracts") or b"[]")
    mn = {c["name"]: float(c.get("quanto_multiplier") or "nan") for c in gc}
    def gate_nazwa(s):
        kand = [s] + ([re.sub(r"^1000+", "", s)] if re.match(r"^1000", s) else [])
        for k in kand:
            if f"{k}_USDT" in mn: return k
        return kand[-1]
    D["gate"] = D.sym.map(gate_nazwa)
    D["gate_mnoznik"] = D.gate.map(lambda g: mn.get(f"{g}_USDT", np.nan))
    D["gate_dzis"] = D.gate.map(lambda g: f"{g}_USDT" in mn)
    D = D.sort_values("sym").reset_index(drop=True)
    D.to_csv(os.path.join(TU, "gb_lista.csv"), index=False)
    print(f"notowanych na Binance w {OD}..{DO}: {len(D)}; z tego dzis na Gate: {int(D.gate_dzis.sum())}; "
          f"wycofanych z Binance przed {DO}: {int((D.ostatni < DO).sum())}", flush=True)


def moje(K, N):
    D = pd.read_csv(os.path.join(TU, "gb_lista.csv"))
    D = D.iloc[K::N]
    return D.head(3) if SZYBKO else D


def mies_monety(r):
    return [m for m in MIES if r.pierwszy <= m <= r.ostatni] if not SZYBKO else [m for m in MIES[-3:] if r.pierwszy <= m <= r.ostatni]


def binance_kl(sym, tf, m):
    b = get(f"{BB}/monthly/klines/{sym}/{tf}/{sym}-{tf}-{m}.zip")
    if not b: return None
    z = zipfile.ZipFile(io.BytesIO(b)); x = pd.read_csv(z.open(z.namelist()[0]), header=None, usecols=[0, 2, 3, 4, 7])
    if not str(x.iloc[0, 0]).isdigit(): x = x.iloc[1:]
    x = x.astype(float); x.columns = ["ms", "high", "low", "close", "qvol"]
    return x


def gate_kl(g, tf, m, mnoz):
    gm = m.replace("-", "")
    b = get(f"{GG}/candlesticks_{tf}/{gm}/{g}_USDT-{gm}.csv.gz")
    if not b: return None
    try: x = pd.read_csv(io.BytesIO(gzip.decompress(b)), header=None, names=["t", "v", "c", "h", "l", "o"])
    except Exception: return None
    return pd.DataFrame({"ms": x.t.astype(float) * 1000, "high": x.h.astype(float), "low": x.l.astype(float),
                         "close": x.c.astype(float), "qvol": x.v.astype(float) * mnoz * x.c.astype(float)})


def sklej(cz):
    cz = [c for c in cz if c is not None and len(c)]
    if not cz: return None
    x = pd.concat(cz).drop_duplicates("ms").sort_values("ms")
    return x


# ---------------------------------------------------------------- dane
def dane(K, N):
    os.makedirs(f"{OUT}/m5b", exist_ok=True); os.makedirs(f"{OUT}/m5g", exist_ok=True)
    H1B, H1G, FU = [], [], []
    for r in moje(K, N).itertuples():
        t_ = time.time(); ms_ = mies_monety(r); s, g = r.sym, r.gate
        mn = r.gate_mnoznik if np.isfinite(r.gate_mnoznik) else np.nan
        with ThreadPoolExecutor(8) as ex:
            b1 = list(ex.map(lambda m: binance_kl(r.binance, "1h", m), ms_))
            b5 = list(ex.map(lambda m: binance_kl(r.binance, "5m", m), ms_))
            g1 = list(ex.map(lambda m: gate_kl(g, "1h", m, mn), ms_))
            g5 = list(ex.map(lambda m: gate_kl(g, "5m", m, mn), ms_))
            fb = list(ex.map(lambda m: get(f"{BB}/monthly/fundingRate/{r.binance}/{r.binance}-fundingRate-{m}.zip"), ms_))
            fg = list(ex.map(lambda m: get(f"{GG}/funding_applies/{m.replace('-', '')}/{g}_USDT-{m.replace('-', '')}.csv.gz"), ms_))
        for cz, lst in ((b1, H1B), (g1, H1G)):
            x = sklej(cz)
            if x is not None:
                lst.append(pd.DataFrame({"timestamp": pd.to_datetime(x.ms, unit="ms"), "high": x.high.astype("float32"),
                                         "low": x.low.astype("float32"), "close": x.close.astype("float32"),
                                         "volume": x.qvol.astype("float32"), "sym": s}))
        for cz, kat in ((b5, "m5b"), (g5, "m5g")):
            x = sklej(cz)
            if x is not None:
                x = x.astype({"ms": "int64", "high": "float32", "low": "float32", "close": "float32", "qvol": "float32"})
                x.to_parquet(f"{OUT}/{kat}/{s}.parquet", index=False, compression="zstd")
        for b in fb:
            if not b: continue
            z = zipfile.ZipFile(io.BytesIO(b)); x = pd.read_csv(z.open(z.namelist()[0]))
            FU.append(pd.DataFrame({"gielda": "binance", "sym": s, "ms": x.calc_time.astype("int64") // 1000 * 1000,
                                    "rate": x.last_funding_rate.astype(float)}))
        for b in fg:
            if not b: continue
            try: x = pd.read_csv(io.BytesIO(gzip.decompress(b)), header=None, names=["t", "r"])
            except Exception: continue
            FU.append(pd.DataFrame({"gielda": "gate", "sym": s, "ms": x.t.astype("int64") * 1000, "rate": x.r.astype(float)}))
        print(f"  {s} ({g}): 1h B {sum(x is not None for x in b1)}/G {sum(x is not None for x in g1)} mies., "
              f"5m B {sum(x is not None for x in b5)}/G {sum(x is not None for x in g5)}, funding B {sum(bool(x) for x in fb)}/G "
              f"{sum(bool(x) for x in fg)} ({time.time() - t_:.0f} s)", flush=True)
    for nz, lst in (("1h_binance", H1B), ("1h_gate", H1G), ("funding", FU)):
        if lst: pd.concat(lst, ignore_index=True).to_parquet(f"{OUT}/{nz}_{K}.parquet", index=False)
    for kat in ("m5b", "m5g"):                    # paczka 5m tego sharda (release: kazdy plik < 2 GB)
        with tarfile.open(f"{OUT}/{kat}_{K}.tar", "w") as t:
            for a in sorted(os.listdir(f"{OUT}/{kat}")): t.add(f"{OUT}/{kat}/{a}", arcname=f"{kat}/{a}")


# ---------------------------------------------------------------- m1
def nogi_1m(m0, lo, cl, d, W=5, H=12):
    clf = pd.Series(cl).ffill().to_numpy(); N = len(cl)
    ref = pd.Series(clf).rolling(W, min_periods=1).max().shift(1).to_numpy()
    ost = 0.01 * d / 0.16; lim = ref * (1 - d)
    with np.errstate(invalid="ignore"): kand = np.flatnonzero(lo <= lim * (1 - ost))
    out = []; i = 0; wolne = 0; Hm = H * 60
    while i < len(kand):
        m = kand[i]
        if m < wolne: i = np.searchsorted(kand, wolne); continue
        if m + Hm >= N: break
        po = lo[m + 1:m + Hm + 1]; po = po[np.isfinite(po)]
        out.append((m0 + m * 60_000, m0 + (m + Hm) * 60_000 + 60_000, lim[m], (clf[m + Hm] / lim[m] - 1) * 100 - KOSZT,
                    (min(po.min() if len(po) else lim[m], lim[m] * (1 - ost)) / lim[m] - 1) * 100))
        wolne = m + Hm + 1; i += 1
    return out


def m1(K, N):
    os.makedirs(OUT, exist_ok=True)
    R = {"binance": [], "gate": []}
    for r in moje(K, N).itertuples():
        t_ = time.time(); ms_ = mies_monety(r); mn = r.gate_mnoznik if np.isfinite(r.gate_mnoznik) else np.nan
        for gl, f in (("binance", lambda m: binance_kl(r.binance, "1m", m)), ("gate", lambda m: gate_kl(r.gate, "1m", m, mn))):
            with ThreadPoolExecutor(6) as ex: cz = list(ex.map(f, ms_))
            x = sklej(cz)
            if x is None or len(x) < 10_000: continue
            a = x[["ms", "low", "close"]].to_numpy(); del x, cz
            m0 = int(a[0, 0]); n = int((a[-1, 0] - m0) // 60_000) + 1
            lo = np.full(n, np.nan, np.float32); cl = np.full(n, np.nan, np.float32); k = ((a[:, 0] - m0) // 60_000).astype(np.int64)
            lo[k] = a[:, 1]; cl[k] = a[:, 2]; del a
            for d in (0.06, 0.08, 0.10):
                R[gl] += [(r.sym, d) + w for w in nogi_1m(m0, lo, cl, d)]
        print(f"  {r.sym}: wejsc B {sum(1 for x in R['binance'] if x[0] == r.sym)} / G {sum(1 for x in R['gate'] if x[0] == r.sym)} "
              f"({time.time() - t_:.0f} s)", flush=True)
    for gl, L in R.items():
        pd.DataFrame(L, columns=["sym", "d", "ms_wej", "ms_wyj", "lim", "r", "m1"]).to_parquet(f"{OUT}/m1_{gl}_{K}.parquet", index=False)


# ---------------------------------------------------------------- scal
def scal():
    P = os.path.join(TU, "gb_paczka"); os.makedirs(P, exist_ok=True)
    import glob
    for nz in ("1h_binance", "1h_gate", "funding", "m1_binance", "m1_gate"):
        f = sorted(glob.glob(f"{OUT}/**/{nz}_*.parquet", recursive=True))
        if not f: print(f"  BRAK {nz}"); continue
        x = pd.concat([pd.read_parquet(a) for a in f], ignore_index=True)
        if nz.startswith("1h"): x["grana"] = False
        x.to_parquet(f"{P}/gb_{nz}.parquet", index=False)
        print(f"  gb_{nz}: {len(x)} wierszy, {x.sym.nunique()} monet", flush=True)
        if nz.startswith("1h"):
            v = x.assign(m=x.timestamp.dt.to_period("M").astype(str)).groupby(["sym", "m"]).agg(qvol=("volume", "sum"), godzin=("close", "size"))
            v.reset_index().to_parquet(f"{P}/gb_wolumen_{nz[3:]}.parquet", index=False)
    import shutil; shutil.copy(os.path.join(TU, "gb_lista.csv"), f"{P}/gb_lista.csv")


if __name__ == "__main__":
    tr = sys.argv[1]
    if tr == "lista": lista()
    elif tr == "dane": dane(int(sys.argv[2]), int(sys.argv[3]))
    elif tr == "m1": m1(int(sys.argv[2]), int(sys.argv[3]))
    elif tr == "scal": scal()
