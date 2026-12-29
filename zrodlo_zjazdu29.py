#!/usr/bin/env python3
"""ZRODLO ZJAZDU (29.12): szpilka tylko na Gate / zjazd kontraktow / zjazd spot - sekundy przed kazdym odtworzonym wejsciem DEV/SNP (zl + tab z zbr_strefa29, transakcje Gate jak w poslizg29) + transakcje Binance spot i kontrakty + OI co 5 min.
Cechy tylko z transakcji do chwili dojscia ceny do poziomu. Klasy i progi ustalone z gory (nie dobierane). Koszt 0,2%, bez fundingu, bez portfela.
python zrodlo_zjazdu29.py MIES [ile_monet] | python zrodlo_zjazdu29.py suma"""
import sys, io, gzip, glob, json, time, zipfile, numpy as np, pandas as pd
NK = set(json.load(open("nie_krypto_binance.json"))) | {"DEFIUSDT", "BTCDOMUSDT", "ALLUSDT", "METAUSDT", "ADIUSDT"}; OKNA = (60, 300, 3600)
def baza(c):
    for p in ("1000000", "1000", "1M"):
        if c.startswith(p) and len(c) > len(p): return c[len(p):]
    return c
if sys.argv[1] != "suma":
    import requests
    M = sys.argv[1]; Z = pd.read_parquet(glob.glob("zl/**/zl.parquet", recursive=True)[0]); W = pd.read_parquet(glob.glob(f"tab/**/w_{M}.parquet", recursive=True)[0]); W = W[(W.X == 9.0) & (W.i == 0) & (W.k >= 0)]
    Z = Z[Z.mies == M].merge(W[["zr", "j", "t", "k"]], on=["zr", "j", "t"]).drop_duplicates(["zr", "j", "t"]); Z["tf"] = Z.t0 + Z.k * 60; Z = Z[~(Z.coin + "USDT").isin(NK)]; print(M, "wypelnien", len(Z), "monet", Z.coin.nunique(), flush=True); S = requests.Session(); R = []; LICZ = {}
    def sciag(u):
        for p in range(5):
            try:
                r = S.get(u, timeout=240)
                if r.status_code == 404: return None
                r.raise_for_status(); return r.content
            except Exception as e: print("blad", type(e).__name__, u[-50:]); time.sleep(3 * (p + 1))
        LICZ["pobranie_nieudane"] = LICZ.get("pobranie_nieudane", 0) + 1; return None
    def gate(co, m):
        for q in dict.fromkeys((co, baza(co))):
            b = sciag(f"https://download.gatedata.org/futures_usdt/trades/{m}/{q}_USDT-{m}.csv.gz")
            if b is not None: return pd.read_csv(io.BytesIO(gzip.decompress(b)), header=None, usecols=[0, 2], names=["t", "id", "p", "s"], dtype={"t": "float64", "p": "float64"}).sort_values("t", kind="stable")
    PAM = {}
    def bn(rodz, sym, dz):
        """czas [s], cena, wartosc, sprzedaz po rynku"""
        k = (rodz, sym, dz)
        if k not in PAM:
            b = sciag(f"https://data.binance.vision/data/{rodz}/daily/aggTrades/{sym}/{sym}-aggTrades-{dz}.zip"); d = None
            if b is not None:
                z = zipfile.ZipFile(io.BytesIO(b)); raw = z.read(z.namelist()[0]); d = pd.read_csv(io.BytesIO(raw), header=None, skiprows=0 if raw[:1].isdigit() else 1, usecols=[1, 2, 5, 6]); d.columns = ["p", "q", "t", "m"]
                t = d.t.to_numpy(float); t = t / (1e6 if t[0] > 1e14 else 1e3); o = np.argsort(t, kind="stable"); d = (t[o], d.p.to_numpy(float)[o], (d.p * d.q).to_numpy(float)[o], d.m.astype(str).str.lower().eq("true").to_numpy()[o])
            PAM[k] = d
        return PAM[k]
    def tasma(rodz, sym, t):
        a, b = (pd.Timestamp(x, unit="s").strftime("%Y-%m-%d") for x in (t - 7300, t)); L = [x for x in (bn(rodz, sym, q) for q in dict.fromkeys((a, b))) if x is not None]
        if not L or bn(rodz, sym, b) is None: return None
        return tuple(np.concatenate([x[i] for x in L]) for i in range(4))
    def oi(sym, t):
        L = []
        for q in dict.fromkeys(pd.Timestamp(x, unit="s").strftime("%Y-%m-%d") for x in (t - 7300, t)):
            k = ("oi", sym, q)
            if k not in PAM:
                b = sciag(f"https://data.binance.vision/data/futures/um/daily/metrics/{sym}/{sym}-metrics-{q}.zip"); PAM[k] = None
                if b is not None: z = zipfile.ZipFile(io.BytesIO(b)); d = pd.read_csv(z.open(z.namelist()[0]), usecols=["create_time", "sum_open_interest"]); PAM[k] = (pd.to_datetime(d.create_time).astype("datetime64[s]").astype("int64").to_numpy(), d.sum_open_interest.to_numpy(float))
            if PAM[k] is not None: L.append(PAM[k])
        if not L: return np.nan
        x, y = (np.concatenate([a[i] for a in L]) for i in (0, 1)); o = np.argsort(x); x, y = x[o], y[o]; a, b = np.searchsorted(x, t - 300, "right") - 1, np.searchsorted(x, t - 3900, "right") - 1
        return y[a] / y[b] - 1 if b >= 0 and a > b and t - x[a] < 1200 and y[b] > 0 else np.nan
    def cena(T, t, stare):
        a = np.searchsorted(T[0], t, "right") - 1; return T[1][a] if a >= 0 and t - T[0][a] <= stare else np.nan
    for co, g in Z.groupby("coin") if len(sys.argv) < 3 else list(Z.groupby("coin"))[:int(sys.argv[2])]:
        d = gate(co, M); PAM.clear()
        if d is None: LICZ["brak_gate"] = LICZ.get("brak_gate", 0) + len(g); continue
        if pd.Timestamp(g.tf.max() + 86400 * 3, unit="s").strftime("%Y%m") != M:
            d2 = gate(co, pd.Timestamp(g.tf.max() + 86400 * 3, unit="s").strftime("%Y%m"))
            if d2 is not None: d = pd.concat([d, d2[d2.t < g.tf.max() + 86400 * 4]])
        t, p = d.t.to_numpy(), d.p.to_numpy(); del d
        for r in g.sort_values("tf").itertuples(index=False):
            a = np.searchsorted(t, r.t0) - 1
            if a < 0 or r.t0 - t[a] > 600: continue
            sk = p[a] / r.c0; sk = sk if abs(np.log10(sk) - round(np.log10(sk))) > .02 or abs(sk - 1) < .03 else sk; L, L2 = r.l1 * sk, r.l2 * sk; b, e = np.searchsorted(t, r.t0), np.searchsorted(t, r.tf + 180); f = np.flatnonzero(p[b:e] <= L)
            if not len(f): LICZ["bez_dotkniecia"] = LICZ.get("bez_dotkniecia", 0) + 1; continue
            i = b + int(f[0]); tw = t[i]; H = 60 if r.zr == "DEV" else 24; o = dict(zr=r.zr, coin=co, t=tw, gleb=r.l1 / r.c0 - 1, od_wyst=(tw - r.t0) / 3600)
            # --- przed wejsciem
            G_ = (t, p); P_ = tasma("futures/um", co + "USDT", tw); Q_ = None
            for q in dict.fromkeys((baza(co), co)):
                Q_ = tasma("spot", q + "USDT", tw)
                if Q_ is not None: break
            o["ma_fut"], o["ma_spot"] = P_ is not None, Q_ is not None
            for nm, T, st in (("g", G_, 300), ("f", P_, 60), ("s", Q_, 120)):
                for w in OKNA: o[f"{nm}{w}"] = np.nan if T is None else (L if nm == "g" else cena(T, tw, st)) / cena(T, tw - w, max(st, 300)) - 1
            if P_ is not None:
                q = np.arange(tw - 7200, tw - 899, 60); pf = np.array([cena(P_, x, 600) for x in q]); o["gate_do_fut"] = (L / cena(P_, tw, 60)) / np.nanmedian([cena(G_, x, 600) / y for x, y in zip(q, pf)]) - 1        # Gate wobec Binance teraz / zwykle (2 h do 15 min temu)
                if Q_ is not None: o["fut_do_spot"] = (cena(P_, tw, 60) / cena(Q_, tw, 120)) / np.nanmedian([y / cena(Q_, x, 600) for x, y in zip(q, pf)]) - 1
                for nm, T in (("f", P_), ("s", Q_)):
                    if T is None: continue
                    a5, a1, k = (np.searchsorted(T[0], tw - x, "right") for x in (300, 60, 0)); v, sp = T[2], T[3]; o[f"obr5_{nm}"] = v[a5:k].sum(); o[f"sprz5_{nm}"] = v[a5:k][sp[a5:k]].sum() / max(v[a5:k].sum(), 1); hh = np.searchsorted(T[0], tw - 7200); o[f"krot_{nm}"] = v[a5:k].sum() / max(v[hh:a5].sum() / 23, 1)
                    s1, s4 = v[a1:k][sp[a1:k]].sum(), v[a5:a1][sp[a5:a1]].sum(); r1, r4 = (cena(T, tw, 120) / cena(T, tw - 60, 300) - 1), (cena(T, tw - 60, 300) / cena(T, tw - 300, 300) - 1); o[f"tempo_{nm}"] = r1 - r4 / 4; o[f"wsiaka_{nm}"] = np.log((max(-r1, 1e-4) / max(s1, 1)) / (max(-r4, 1e-4) / max(s4, 1)))
                if Q_ is not None:
                    c0f, c0s = cena(P_, tw - 900, 600), cena(Q_, tw - 900, 600); a, k = np.searchsorted(P_[0], tw - 900), np.searchsorted(P_[0], tw, "right"); a2, k2 = np.searchsorted(Q_[0], tw - 900), np.searchsorted(Q_[0], tw, "right")
                    if k > a and k2 > a2:
                        df, ds = P_[1][a:k] / c0f - 1, Q_[1][a2:k2] / c0s - 1; wsp = max(df.min(), ds.min())
                        if wsp < -.01: o["wyprz"] = float(np.mean([Q_[0][a2 + np.argmax(ds <= wsp * x)] - P_[0][a + np.argmax(df <= wsp * x)] for x in (.25, .5, .75)]))     # sekundy; + = kontrakty pierwsze
            o["oi1h"] = oi(co + "USDT", tw)
            # --- po wejsciu (transakcje Gate)
            for w in (60, 300, 1800): x = p[i:np.searchsorted(t, tw + w)]; o[f"dol{w}"], o[f"gora{w}"] = x.min() / L - 1, x.max() / L - 1
            z = np.searchsorted(t, tw + H * 3600); x = p[i:z]; tt = t[i:z]; o["pelne"] = bool(t[-1] >= tw + H * 3600); c = np.flatnonzero(x >= L * 1.3) if r.zr == "DEV" else []; ex = int(c[0]) if len(c) else len(x) - 1; wyj = L * 1.3 if len(c) else x[-1]
            w24 = np.searchsorted(tt, r.t0 + 86400); y = x[:min(ex + 1, max(w24, 1))]; o["dno24"] = y.min() / L - 1; o["l2"] = L2 / L - 1; o["r1"] = wyj / L - 1 - .002; hit = np.flatnonzero(y <= L2) if L2 > 0 else []; o["dwie"] = len(hit) > 0; o["r2"] = wyj / L2 - 1 - .002 if len(hit) else np.nan
            u = np.flatnonzero(x >= L * 1.03); o["l2_przed_3"] = bool(len(hit) and (not len(u) or hit[0] < u[0])); o["h_do_3"] = (tt[u[0]] - tw) / 3600 if len(u) else np.nan; o["wyj"] = wyj / L - 1; R.append(o)
    R = pd.DataFrame(R); R["mies"] = M; R.to_parquet(f"z_{M}.parquet"); print(LICZ, "wierszy", len(R)); print(R.describe().T.to_string() if len(R) else "pusto"); sys.exit()
# ------------------------------------------------------------------ PODSUMOWANIE
D = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob("z/**/z_*.parquet", recursive=True))], ignore_index=True); D["okres"] = np.where(pd.to_datetime(D.t, unit="s").dt.year < 2025, "23-24", "25-26"); D["dz"] = (D.t // 86400).astype(int); n0 = len(D); D = D[D.pelne]; rng = np.random.default_rng(29)
D["r"] = np.where(D.dwie, (D.r1 + 2 * D.r2.fillna(0)), D.r1) * 100; D["r1"] *= 100; D["r2"] *= 100                              # r = wynik obu nog w % pierwszej stawki (druga noga = 2 stawki)
D["lok"] = D.gate_do_fut * 100; D["bas"] = D.fut_do_spot * 100
D["klasa"] = np.select([D.lok <= -1, ~D.ma_fut.astype(bool) | D.lok.isna(), D.bas.isna(), D.bas <= -.3, D.bas > -.3], ["A tylko Gate", "? brak Binance", "? brak spot", "B kontrakty", "C spot"], "? inne")
for z_ in ("DEV", "SNP"): q = D.zr == z_; D.loc[q, "ogon"] = D.r[q] <= D.r[q].quantile(.07)
D["udz_spot"] = D.obr5_s / (D.obr5_s + D.obr5_f); st = D[D.r < 0]; print("wejsc", n0, "z pelnym czasem", len(D), "dni", D.dz.nunique(), "| najgorsze 7% to", f"{D[D.ogon.astype(bool)].r.sum() / st.r.sum():.0%} strat", D.groupby(["zr", "okres"]).size().to_dict())
def blok(x, y, dx, dy, n=3000):
    """roznica srednich x-y, losowanie calych dni"""
    dn = np.unique(np.r_[dx, dy]); f = lambda v, d: (np.bincount(np.searchsorted(dn, d), v, len(dn)), np.bincount(np.searchsorted(dn, d), minlength=len(dn))); (a, na), (b, nb) = f(x, dx), f(y, dy); I = rng.integers(0, len(dn), (n, len(dn))); q = a[I].sum(1) / np.maximum(na[I].sum(1), 1) - b[I].sum(1) / np.maximum(nb[I].sum(1), 1); return np.quantile(q, [.05, .95])
for z_ in ("DEV", "SNP"):
    for ok in ("23-24", "25-26", "razem"):
        Q = D[(D.zr == z_) & ((D.okres == ok) | (ok == "razem"))]; print(f"\n=== {z_} {ok}: {len(Q)} wejsc"); T = Q.groupby("klasa").agg(n=("r", "size"), dni=("dz", "nunique"), r1=("r1", "mean"), med=("r1", "median"), traf=("r1", lambda x: (x > 0).mean() * 100), obie=("r", "mean"), druga=("dwie", "mean"), l2_przed_3=("l2_przed_3", "mean"), r2=("r2", "mean"), h_do_3=("h_do_3", "median"), dol5m=("dol300", "mean"), gora5m=("gora300", "mean"), dol30=("dol1800", "mean"), gora30=("gora1800", "mean"), ogon=("ogon", "mean")); T[["druga", "l2_przed_3", "dol5m", "gora5m", "dol30", "gora30", "ogon"]] = T[["druga", "l2_przed_3", "dol5m", "gora5m", "dol30", "gora30", "ogon"]].astype(float) * 100; print(T.round(1).to_string())
        for k in ("A tylko Gate", "B kontrakty", "C spot"):
            a, b = Q[Q.klasa == k], Q[(Q.klasa != k) & Q.klasa.isin(["A tylko Gate", "B kontrakty", "C spot"])]
            if len(a) < 15: continue
            c1, c2 = blok(a.r1.to_numpy(), b.r1.to_numpy(), a.dz.to_numpy(), b.dz.to_numpy()), blok(a.r.to_numpy(), b.r.to_numpy(), a.dz.to_numpy(), b.dz.to_numpy())
            print(f"   {k} minus reszta: 1. noga {a.r1.mean() - b.r1.mean():+.1f} [{c1[0]:+.1f}..{c1[1]:+.1f}], obie {a.r.mean() - b.r.mean():+.1f} [{c2[0]:+.1f}..{c2[1]:+.1f}]")
OS = {"Gate wobec Binance": "lok", "kontrakty wobec spot": "bas", "kto pierwszy (s)": "wyprz", "OI 1 h": "oi1h", "wsiakanie kontrakty": "wsiaka_f", "wsiakanie spot": "wsiaka_s", "tempo ostatniej minuty": "tempo_f", "udzial spot w obrocie": "udz_spot", "sprzedaz kontrakty": "sprz5_f", "sprzedaz spot": "sprz5_s", "ile x zwykly obrot": "krot_f", "KONTR. spadek 5 min": "g300", "KONTR. glebokosc": "gleb"}
rk = lambda x: pd.Series(x).rank().to_numpy()
def kor(a, b): return np.corrcoef(rk(a), rk(b))[0, 1]
def reszta(Q, y):
    """wynik po odjeciu sredniej z podobnych: glebokosc x predkosc (po 4 czesci) x kwartal"""
    k = [pd.qcut(Q.gleb, 4, labels=False, duplicates="drop"), pd.qcut(Q.g300, 4, labels=False, duplicates="drop"), pd.to_datetime(Q.t, unit="s").dt.to_period("Q").astype(str)]; return Q[y].clip(-60, 60) - Q[y].clip(-60, 60).groupby(k).transform("mean")
print("\n\n=== OSIE: piate czesci (granice z 23-24), wynik 1. nogi; zwiazek rang z wynikiem, w nawiasie los: przetasowanie calych dni")
for z_ in ("DEV", "SNP"):
    print(f"\n--- {z_}"); mx = {o_: [] for o_ in ("23-24", "25-26")}
    for nm, k in OS.items():
        A = D[(D.zr == z_) & D[k].notna() & D.g300.notna()]; g = np.unique(np.nanquantile(A[k][A.okres == "23-24"], [.2, .4, .6, .8])); w = f"{nm:24}"
        for ok in ("23-24", "25-26"):
            Q = A[A.okres == ok].sort_values("t"); q = np.searchsorted(g, Q[k]); y = Q.r1.to_numpy(); e = reszta(Q, "r1").to_numpy(); x = Q[k].to_numpy(); c, ce = kor(x, y), kor(x, e); Lc = []; Le = []
            for _ in range(400):
                s = int(rng.integers(len(Q) // 20, len(Q) - len(Q) // 20)); Lc.append(kor(np.roll(x, s), y)); Le.append(kor(np.roll(x, s), e))
            f = lambda v: "/".join(f"{v[q == i].mean():+.1f}" if (q == i).sum() > 9 else "-" for i in range(len(g) + 1)); og = Q.ogon.astype(float).to_numpy() * 100
            w += f" | {ok} n{len(Q)} {f(y)} zw {c:+.2f} (p {np.mean(np.abs(Lc) >= abs(c)):.2f}) po wyrown. {ce:+.2f} (p {np.mean(np.abs(Le) >= abs(ce)):.2f}) ogon% {f(og)}"
        print(w)
print("\n\n=== DRUGA NOGA: gdzie ja stawiac (odleglosc L1->L2 razy m; dotkniecie do 24 h od wystawienia; ta sama cena wyjscia). Zysk 2. nogi na 100 wejsc w % stawki, 2 stawki")
for z_ in ("DEV", "SNP"):
    for k in ("wszystkie", "A tylko Gate", "B kontrakty", "C spot"):
        for ok in ("23-24", "25-26"):
            Q = D[(D.zr == z_) & (D.okres == ok) & ((D.klasa == k) | (k == "wszystkie"))]; w = f"{z_} {k:14} {ok} n{len(Q):5}"
            for m_ in (.5, .75, 1, 1.25, 1.5, 2):
                e = 1 + Q.l2 * m_; h = (1 + Q.dno24 <= e) & (e > .05); w += f" | x{m_}: {200 * (((1 + Q.wyj) / e - 1 - .002) * h).mean():+.2f} ({h.mean():.0%})"
            print(w)
D.to_parquet("zrodlo_zjazdu29.parquet")
