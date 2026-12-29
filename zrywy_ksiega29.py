#!/usr/bin/env python3
"""ZRYWY A KSIEGA ZLECEN (29.12). Zdarzenie: cena (zamkniecie 1m) pierwszy raz o X% (2 / 3 / 5) od szczytu (dolka) z ostatnich 30 min. Pytania: ile trwa ruch, czy dojdzie jeszcze k% dalej
zanim odbije k% (k = 2, 3, 4), czy ksiega zlecen (bookDepth Binance, ostatni zapis PRZED decyzja) to mowi, ile trzeba przecierpiec po drodze. Swiece 1m Binance futures 2023-01..2026-11.
Ta sama swieca dotyka obu poziomow = liczone jako porazka (osobno zliczane). Krok 1: python zrywy_ksiega29.py MONETA"""
import io, sys, time, urllib.request, urllib.error, zipfile
import numpy as np, pandas as pd
S = sys.argv[1]; B = "https://data.binance.vision/data/futures/um"
def zip_(u):
    for k in range(4):
        try:
            z = zipfile.ZipFile(io.BytesIO(urllib.request.urlopen(u, timeout=60).read())); return z.read(z.namelist()[0])
        except urllib.error.HTTPError as e:
            if e.code == 404: return None
        except Exception: pass
        time.sleep(2 + 3 * k)
    return None
L = []
for m in pd.period_range("2023-01", "2026-11", freq="M"):
    b = zip_(f"{B}/monthly/klines/{S}/1m/{S}-1m-{m}.zip")
    if b is None: continue
    d = pd.read_csv(io.BytesIO(b), header=None, usecols=[0, 2, 3, 4, 7, 10], names=list("abcdefghijkl"), dtype=str); d = d[d.a.str.isdigit()].astype(float); L.append(d)
if not L: print(S, "brak swiec"); sys.exit()
K = pd.concat(L).drop_duplicates("a").sort_values("a"); t = K.a.to_numpy(np.int64); g = np.arange(t[0], t[-1] + 1, 60000); K = K.set_index("a").reindex(g)
h, l, c, q, tb = (K[x].to_numpy(float) for x in "cdehk"); n = len(g); print(S, "swiec", n, "dziur", int(np.isnan(c).sum()), flush=True)
cs = pd.Series(c); szc, dol = cs.rolling(30, min_periods=25).max().to_numpy(), cs.rolling(30, min_periods=25).min().to_numpy(); v24 = pd.Series(q).rolling(1440, min_periods=1000).mean().to_numpy()
_KS = {}
def ksiega(dz):
    if dz not in _KS:
        if len(_KS) > 6: _KS.pop(next(iter(_KS)))
        b = zip_(f"{B}/daily/bookDepth/{S}/{S}-bookDepth-{dz}.zip"); r = None
        if b is not None:
            try:
                d = pd.read_csv(io.BytesIO(b)); d["t"] = pd.to_datetime(d.timestamp).astype("datetime64[ms]").astype("int64"); d["percentage"] = d.percentage.astype(float).round(2)
                r = d.pivot_table(index="t", columns="percentage", values="notional"); r = r[[x for x in (-5., -4., -3., -2., -1., 1., 2., 3., 4., 5.) if x in r]]; r = r if r.shape[1] == 10 else None
            except Exception as e: print("ksiega", dz, type(e).__name__)
        _KS[dz] = r
    return _KS[dz]
W = []
for X in (.02, .03, .05):
    for kier in (-1, 1):          # -1 zjazd, +1 zryw w gore
        r = c / (szc if kier < 0 else dol) - 1; Z = np.flatnonzero((r * kier >= X)); ost = -10**9
        for i in Z:
            if i - ost < 240 or i < 1500 or i > n - 1500: continue
            ost = i; p = c[i]; w0 = i - 29 + int(np.nanargmax(c[i - 29:i + 1]) if kier < 0 else np.nanargmin(c[i - 29:i + 1])); hh, ll = h[i + 1:i + 1441], l[i + 1:i + 1441]
            if np.isnan(hh).mean() > .02: continue
            dalej, wroc = ((ll / p - 1) * -1, hh / p - 1) if kier < 0 else (hh / p - 1, (ll / p - 1) * -1); e = dict(m=S, t=int(g[i]) + 60000, X=X, kier=kier, p=p, min_do=i - w0, ruch=abs(p / c[w0] - 1))
            pierw = lambda a, k: (lambda f: int(f[0]) + 1 if len(f) else 99999)(np.flatnonzero(a >= k))
            for k in (.02, .03, .04): e[f"d{int(k*100)}"], e[f"w{int(k*100)}"] = pierw(dalej, k), pierw(wroc, k)
            # koniec ruchu: skrajny punkt, zanim cena odda polowe drogi od poczatku ruchu do skrajnego punktu
            st, sk, sk_i = c[w0], p, 0
            for j in range(1440):
                x = ll[j] if kier < 0 else hh[j]; y = hh[j] if kier < 0 else ll[j]
                if x == x and (x < sk if kier < 0 else x > sk): sk, sk_i = x, j + 1
                elif y == y and abs(y - sk) >= abs(st - sk) / 2 and (y > sk if kier < 0 else y < sk): break
            e.update(trwa=i - w0 + sk_i, caly=abs(sk / st - 1), po=sk_i)
            for k in (3, 4): f = e[f"w{k}"]; e[f"bol{k}"] = float(np.nanmax(dalej[:f])) if f < 99999 else np.nan      # ile szlo przeciwko, zanim odbilo k%
            e["maxbol"] = float(np.nanmax(dalej)); e["naj_zwrot"] = float(np.nanmax(wroc))
            for w in (5, 15): s = np.nansum(q[i - w + 1:i + 1]); e[f"kup{w}"] = np.nansum(tb[i - w + 1:i + 1]) / s if s else np.nan
            e["obrot"] = np.nansum(q[i - 14:i + 1]) / 15 / v24[i - 15] if v24[i - 15] else np.nan; e["zm24"] = p / c[i - 1440] - 1; e["zm5"] = p / c[i - 5] - 1
            te = e["t"]; dz = pd.Timestamp(te, unit="ms"); a, b = ksiega(str((dz - pd.Timedelta(days=1)).date())), ksiega(str(dz.date())); O = [x for x in (a, b) if x is not None]
            if O:
                O = pd.concat(O); O = O[O.index <= te]; O = O[O.index > te - 86400000]
                if len(O) > 200 and te - O.index[-1] < 180000:
                    N = O.iloc[-1]; P30 = O[O.index <= te - 1800000]; med = O.median()
                    for k in (1., 3., 5.): e[f"imb{int(k)}"] = N[-k] / (N[-k] + N[k]); e[f"pod{int(k)}"] = N[-k] / med[-k]; e[f"nad{int(k)}"] = N[k] / med[k]
                    e["sciana_dol"] = (N[-4.] - N[-2.]) / N[-5.]; e["sciana_gora"] = (N[4.] - N[2.]) / N[5.]; e["usd3"] = N[-3.]
                    if len(P30): e["dimb3"] = e["imb3"] - P30.iloc[-1][-3.] / (P30.iloc[-1][-3.] + P30.iloc[-1][3.])
            W.append(e)
        print(S, X, kier, "zdarzen", len(W), flush=True)
pd.DataFrame(W).to_parquet(f"zr_{S}.parquet", index=False)
