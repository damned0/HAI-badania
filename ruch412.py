#!/usr/bin/env python3
"""RUCH 4/8/12 h (29.12). Czy da sie przewidziec kierunek i wielkosc ruchu; osobno: BTC w pudelku 48 h a reszta monet. 100 najwiekszych krypto wg obrotu 30 d z tamtej chwili,
decyzja co 4 h na zamknieciu swiecy 1h, tylko dane sprzed. Reguly/uczenie 2023-24, sprawdzian 2025-26. Koszt 0,2%.  python ruch412.py KATALOG_DANYCH"""
import sys, glob, os, json, warnings, numpy as np, pandas as pd; warnings.filterwarnings("ignore")
K = sys.argv[1]; ix = pd.date_range("2022-11-01", "2026-12-26 23:00", freq="h"); NK = set(json.load(open(os.path.dirname(os.path.abspath(__file__)) + "/nie_krypto_binance.json"))) | {"DEFIUSDT", "BTCDOMUSDT", "ALLUSDT", "METAUSDT", "ADIUSDT", "USDCUSDT"}
Q = {k: {} for k in ("high", "low", "close", "volume")}
for p in sorted(glob.glob(K + "/1h/*USDT.parquet")):
    s = os.path.basename(p)[:-8]
    if s in NK: continue
    x = pd.read_parquet(p, columns=["timestamp", *Q]).drop_duplicates("timestamp"); x["timestamp"] = pd.to_datetime(x.timestamp).astype("datetime64[ns]"); x = x.set_index("timestamp").reindex(ix)
    if x.close.notna().sum() < 1000: continue
    for k in Q: Q[k][s] = x[k].astype("float32")
H, L, C, V = (pd.DataFrame(Q[k]) for k in ("high", "low", "close", "volume")); del Q
O = V * C; U = O.rolling(720, min_periods=400).sum().rank(axis=1, ascending=False) <= 100; kol = U.any()[lambda x: x].index
H, L, C, O, U = (a[kol] for a in (H, L, C, O, U)); print("monet", len(kol), flush=True)
ch = np.flatnonzero((ix.hour % 4 == 3) & (ix >= "2023-01-01")); ch = ch[ch < len(ix) - 13]; r1 = C.pct_change(fill_method=None).clip(-.5, .5); B = C["BTCUSDT"]; rb = r1["BTCUSDT"]
rynek = r1.where(U.shift(1, fill_value=False)).mean(axis=1); I = (1 + rynek.fillna(0)).cumprod()
u = U.to_numpy()[ch]; w, k = np.nonzero(u)
class Pr(dict):                                                                          # od razu tylko chwile decyzji (oszczedza pamiec)
    def __setitem__(s_, n_, a_): super().__setitem__(n_, a_.to_numpy("float32")[ch][w, k])
F = Pr(); z = lambda a, n: a / a.shift(n) - 1
for n in (1, 4, 12, 24, 72, 168): F[f"zm{n}"] = z(C, n)
mx, mn = H.rolling(48).max(), L.rolling(48).min(); F["w_pudle"] = (C - mn) / (mx - mn); F["pudlo_szer"] = mx / mn - 1; F["od_szczytu7"] = C / H.rolling(168).max() - 1; F["od_dolka7"] = C / L.rolling(168).min() - 1
sd24, sd168 = r1.rolling(24).std(), r1.rolling(168).std(); F["zmien24"] = sd24; F["zmien168"] = sd168; F["zmien_ost4"] = r1.rolling(4).std(); F["obrot4"] = O.rolling(4).sum() / (O.rolling(168).sum() / 42); F["obrot24"] = O.rolling(24).sum() / (O.rolling(720, min_periods=400).sum() / 30)
beta = r1.rolling(168).cov(rb).div(rb.rolling(168).var(), axis=0); F["beta"] = beta
for n in (1, 4, 24): F[f"zaleglosc{n}"] = beta.mul(z(B, n), axis=0) - z(C, n)             # ile moneta "powinna" jeszcze dogonic BTC
fu = {}
for s in kol:
    f = f"{K}/funding/{s}.parquet"
    if os.path.exists(f): y = pd.read_parquet(f); c = [q for q in y if q != "ms"][0]; y = y.assign(t=pd.to_datetime(y.ms, unit="ms").dt.ceil("h").astype("datetime64[ns]")).drop_duplicates("t").set_index("t")[c]; fu[s] = y.reindex(ix, method="ffill", tolerance=pd.Timedelta("9h")).astype("float32")
F["funding"] = pd.DataFrame(fu).reindex(columns=kol)
W = {}; bmx, bmn = H["BTCUSDT"].rolling(48).max(), L["BTCUSDT"].rolling(48).min()
for n in (1, 4, 12, 24, 168, 720): W[f"btc{n}"] = z(B, n)
W["btc_pudlo"] = (B - bmn) / (bmx - bmn); W["btc_szer"] = bmx / bmn - 1; W["btc_wyb_gora"] = (B > bmx.shift(1)).astype(float); W["btc_wyb_dol"] = (B < bmn.shift(1)).astype(float); W["btc_zmien"] = rb.rolling(24).std(); W["rynek4"], W["rynek24"], W["rynek168"] = z(I, 4), z(I, 24), z(I, 168); W["godzina"] = pd.Series(ix.hour, ix)
D = pd.DataFrame(dict(F) | {a: b.to_numpy("float32")[ch][w] for a, b in W.items()}); CF, CW = list(F), list(W); D["t"] = ix[ch][w]; D["m"] = np.array(kol)[k]; D["rok"] = D.t.dt.year
for h in (4, 8, 12):
    D[f"y{h}"] = z(C, h).shift(-h).to_numpy("float32")[ch][w, k]; D[f"r{h}"] = (z(I, h).shift(-h)).to_numpy("float32")[ch][w]; D[f"b{h}"] = z(B, h).shift(-h).to_numpy("float32")[ch][w]
    D[f"g{h}"] = (H.rolling(h).max().shift(-h) / C - 1).to_numpy("float32")[ch][w, k]; D[f"d{h}"] = (1 - L.rolling(h).min().shift(-h) / C).to_numpy("float32")[ch][w, k]
D = D.replace([np.inf, -np.inf], np.nan).dropna(subset=["y12", "g12", "zm168", "beta", "zmien168"]).reset_index(drop=True); print("wierszy", len(D), D.groupby("rok").size().to_dict(), flush=True); D.to_parquet(K + "/ruch412.parquet")
