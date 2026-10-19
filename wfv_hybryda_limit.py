#!/usr/bin/env python3
"""HYBRYDA — CELNIEJSZE PROGNOZY POD TO, CO GRAMY (2026-10-19, "sprobujmy te hybrydy zmodyfikowac" -> "puść od 1 do 3").

Dzis hybryda uczy sie etykiety barierowej przy wejsciu RYNKOWYM (r_1.5_1.5_6_L > 0), a ZBR gra ja LIMITEM 1,0 rozstepu pod
zamknieciem swiecy sygnalu, waznym 1 h, potem cel/stop 1,5 rozstepu od limitu, 6 h. Kampania sprawdza:
  1. UCZ TEGO, CO GRAMY: P(wypelnienie limitu w 1 h) i P(zysk | wypelnienie) — etykiety liczone ze swiec 1h (model C).
  2. PRZECIECIE dwoch celow: barierowy (dzisiejszy) i "pobije rynek" (zwrot 6 h minus mediana 61 monet w tej godzinie);
     oba musza sie zgadzac (minimum percentyli). 26.09 przeciecie pobilo oba skladniki i filtr losowy 5/6 okien.
  3. RANKING zamiast progu: 2-3 najsilniejsze sygnaly w godzinie (o ile percentyl >= 0,95), zamiast "wszystko > 0,991"
     (w krachu hybryda strzela do 53 sygnalow naraz).
Okna: 12 x 45 dni + 7 dni przerwy, te same co obecna hybryda (koniec = ostatnia godzina - 3 dni - 6 h). W kazdym oknie
dla kazdego celu dwa modele (LightGBM + ExtraTrees) na 15 cechach wybranych w tym oknie z treningu (|rho| <= 0,5),
przyczynowy percentyl wzgledem 168 h. OCENA ZAWSZE TA SAMA: wynik transakcji limit 1,0/1 h (model C, koszt 0,0885%) dla
wybranych sygnalow + KONTROLA LOSOWA (te same godziny, tyle samo sygnalow, losowe monety, 20 losowan).
Odniesienie: obecna hybryda (sygnaly_LXCpERH_srednia.parquet z WFV 18.10) — WR wypelnien ~57,8%, +1,05%/wejscie.
"""
import os, sys, time, json
from collections import deque
import numpy as np, pandas as pd

TU = os.path.dirname(os.path.abspath(__file__))
ZBIOR = os.environ.get("ZBIOR", os.path.join(TU, "hybryda_1.5_1.5_6_od2023.parquet"))
SWIECE = os.path.join(TU, "swiece_pelne.parquet")
SYG = os.path.join(TU, "sygnaly_LXCpERH_srednia.parquet")
OKNA, DNI, EMB = 12, 45, 7
KOSZT = 0.0885
NJ = int(os.environ.get("NJ", "4"))
SZYBKO = os.environ.get("SZYBKO") == "1"
MAKRO = ('gold_chg', 'oil_wti_chg', 'sp500_chg', 'vix_chg', 'us10y_chg', 'dxy_chg')
RYNKOWE = {"fear_greed", "btc_trend_1h", "btc_trend_4h", "btc_trend_1d", "btc_rsi_4h", "btc_dominance_chg",
           "hour_sin", "hour_cos", "day_of_week", "x_weekend"}
MARTWE = ("WAVES", "OCEAN", "FTM", "OMG", "MKR", "TON", "ICX", "STORJ")


def przyczynowy_pct(t, v):
    """percentyl wzgledem wartosci z poprzednich 168 h (sama przeszlosc) — jak wfv_hybrydy.przyczynowy_pct"""
    df = pd.DataFrame({"t": t, "v": v, "i": np.arange(len(v))}).sort_values("t")
    out = np.full(len(v), np.nan); okno = deque(); ref = np.array([])
    for tt, g in df.groupby("t", sort=True):
        zm = False
        while okno and okno[0][0] <= tt - pd.Timedelta(hours=168):
            okno.popleft(); zm = True
        if zm or len(ref) != sum(len(x) for _, x in okno):
            ref = np.sort(np.concatenate([x for _, x in okno])) if okno else np.array([])
        if len(ref) >= (100 if SZYBKO else 500):            # test dymny na 2 monetach ma za malo wierszy w 168 h
            out[g.i.values] = np.searchsorted(ref, g.v.values, side="right") / len(ref)
        okno.append((tt, g.v.values)); ref = np.sort(np.concatenate([ref, g.v.values]))
    return out


def etykiety(D):
    """etykiety ze swiec 1h dla (symbol, _t): fill / wynik limitu 1,0 rozst./1 h (model C), 'pobije rynek' 6 h"""
    S = pd.read_parquet(SWIECE); S["timestamp"] = pd.to_datetime(S.timestamp)
    S = S[S.sym.isin(D.symbol.unique())]
    idx = pd.DatetimeIndex(sorted(S.timestamp.unique())); kol = sorted(S.sym.unique())
    P = lambda k: S.pivot(index="timestamp", columns="sym", values=k).reindex(index=idx, columns=kol).to_numpy()
    h, l, c = P("high"), P("low"), P("close"); n = len(idx)
    ro = pd.DataFrame(h - l).rolling(14, min_periods=10).mean().to_numpy()
    lim = c - ro
    ost = np.maximum(0.0005, 0.01 * (ro / c) / 0.16)
    l1 = np.vstack([l[1:], np.full((1, len(kol)), np.nan)])
    fill = l1 <= lim * (1 - ost)
    R = np.full(c.shape, np.nan)
    tp, sl = lim + 1.5 * ro, lim - 1.5 * ro
    ti, tj = np.nonzero(fill & np.isfinite(ro) & (ro > 0))
    for t, j in zip(ti, tj):
        f = t + 1
        if f + 6 >= n: continue
        wy = None
        if l[f, j] <= sl[t, j]: wy = sl[t, j]
        else:
            for k in range(1, 7):
                if l[f + k, j] <= sl[t, j]: wy = sl[t, j]; break
                if h[f + k, j] >= tp[t, j]: wy = tp[t, j]; break
        if wy is None: wy = c[f + 6, j]
        R[t, j] = (wy / lim[t, j] - 1) * 100 - KOSZT
    f6 = np.vstack([c[6:] / c[:-6] - 1, np.full((6, len(kol)), np.nan)])
    rel = f6 - np.nanmedian(f6, axis=1, keepdims=True)
    T = pd.DataFrame({"_t": np.repeat(idx.values.astype("datetime64[ns]"), len(kol)), "symbol": np.tile(kol, n),
                      "y_fill": fill.ravel().astype(float), "r_lim": R.ravel(), "rel6": rel.ravel()})
    T.loc[~np.isfinite(ro).ravel(), "y_fill"] = np.nan
    return T


def modele(nr, start, Z, cechy, kor, cele):
    """dla kazdego celu: LGB + ET na 15 cechach wybranych z treningu tego okna; zwraca percentyle per cel na oknie (+7 d rozbiegu)"""
    import lightgbm as lgb
    from sklearn.ensemble import ExtraTreesClassifier
    tr = Z[Z._t < start - pd.Timedelta(days=EMB)]
    kon = start + pd.Timedelta(days=DNI)
    P = Z[(Z._t >= start - pd.Timedelta(days=7)) & (Z._t < kon)][["symbol", "_t"]].copy()
    for cel, (kol_y, maska) in cele.items():
        t2 = tr[maska(tr)] if maska else tr
        t2 = t2[t2[kol_y].notna()]
        if len(t2) > 600_000: t2 = t2.sample(600_000, random_state=nr)
        y = t2[kol_y].astype(int)
        s0 = t2.sample(min(250_000, len(t2)), random_state=2)
        m0 = lgb.LGBMClassifier(n_estimators=200, learning_rate=0.05, num_leaves=15, min_child_samples=400, subsample=0.7,
                                subsample_freq=1, colsample_bytree=0.7, reg_lambda=5.0, verbose=-1, n_jobs=NJ)
        m0.fit(s0[cechy].astype(np.float32), s0[kol_y].astype(int))
        wyb = []
        for j in np.argsort(-m0.booster_.feature_importance("gain")):
            if all(kor[cechy[j]][g] <= 0.5 for g in wyb): wyb.append(cechy[j])
            if len(wyb) == 15: break
        X = t2[wyb].astype(np.float32)
        m1 = lgb.LGBMClassifier(n_estimators=300, learning_rate=0.03, num_leaves=15, min_child_samples=600, subsample=0.7,
                                subsample_freq=1, colsample_bytree=0.7, reg_lambda=5.0, verbose=-1, n_jobs=NJ).fit(X, y)
        m2 = ExtraTreesClassifier(n_estimators=200, max_depth=10, min_samples_leaf=500, max_features="sqrt", n_jobs=NJ,
                                  random_state=1).fit(X.fillna(0), y)
        Xt = Z.loc[P.index, wyb].astype(np.float32)
        p1 = m1.predict_proba(Xt)[:, 1]; p2 = m2.predict_proba(Xt.fillna(0))[:, 1]
        P[cel] = (przyczynowy_pct(P._t.values, p1) + przyczynowy_pct(P._t.values, p2)) / 2
        print(f"    okno {nr:2d} cel {cel:<6} trening {len(t2):>7} wierszy, cechy: {', '.join(wyb[:5])}...", flush=True)
    P["okno"] = nr
    return P[P._t >= start]


def ocen(nazwa, S, T, dni, los_pula, rng):
    """S: wybrane (symbol, _t, okno) -> wynik limitu z T; kontrola: te same godziny, losowe monety"""
    M = S.merge(T, on=["symbol", "_t"], how="left")
    W = M[M.r_lim.notna()]
    if not len(W):
        print(f"  {nazwa:<44} brak wypelnien"); return
    po_oknach = W.groupby("okno").r_lim.mean()
    kontr = []
    godz = S.groupby("_t").size()
    for _ in range(20):
        wyb = []
        for t, k in godz.items():
            pula = los_pula.get(t)
            if pula is None or not len(pula): continue
            wyb.append(pula.sample(min(k, len(pula)), random_state=int(rng.integers(1e9))))
        K = pd.concat(wyb).merge(T, on=["symbol", "_t"], how="left") if wyb else pd.DataFrame()
        Kw = K[K.r_lim.notna()] if len(K) else K
        kontr.append((Kw.r_lim.mean() if len(Kw) else np.nan, (Kw.r_lim > 0).mean() if len(Kw) else np.nan))
    kontr = np.array(kontr)
    print(f"  {nazwa:<44} sygn/d {len(S) / dni:5.2f} | wejsc/d {len(W) / dni:4.2f} ({len(W) / max(len(S), 1):5.1%}) | "
          f"WR {(W.r_lim > 0).mean():5.1%} | sr. {W.r_lim.mean():+.3f}% | suma/rok {W.r_lim.sum() / dni * 365.25:+7.1f}% | "
          f"okna+ {(po_oknach > 0).sum()}/{len(po_oknach)} najg. {po_oknach.min():+.2f}% | LOSOWE sr. {np.nanmean(kontr[:, 0]):+.3f}% "
          f"WR {np.nanmean(kontr[:, 1]):5.1%} | bije losowe {np.mean(W.r_lim.mean() > kontr[:, 0]):.0%}", flush=True)
    return W


def main():
    t0 = time.time()
    import pyarrow.parquet as pq, re
    wk = re.compile(r"^r_\d+\.\d+_\d+\.\d+_\d+_[LS]$")
    kol = pq.read_schema(ZBIOR).names
    kand = [k for k in kol if not wk.match(k) and not k.startswith(("_", "label_", "trade_", "cel_", "__"))
            and k not in ("timestamp", "symbol", "close") and k not in MAKRO and k not in RYNKOWE]
    filtr = None
    if SZYBKO:                                        # test dymny: 12 monet (bez ladowania calego zbioru do RAM)
        filtr = [("symbol", "in", ["BTC", "ETH", "SOL", "XRP", "DOGE", "ADA", "AVAX", "LINK", "DOT", "LTC", "BCH", "TRX"])]
    Z = pd.read_parquet(ZBIOR, columns=kand + ["_t", "symbol", "r_1.5_1.5_6_L"], filters=filtr)
    Z = Z[~Z.symbol.isin(MARTWE)].reset_index(drop=True)
    Z["_t"] = pd.to_datetime(Z._t).astype("datetime64[ns]")
    print(f"zbior: {len(Z)} wierszy, {Z.symbol.nunique()} monet, {Z._t.min()}..{Z._t.max()} ({time.time() - t0:.0f} s)", flush=True)
    T = etykiety(Z)
    Z = Z.merge(T, on=["symbol", "_t"], how="left")
    Z["y_bar"] = (Z["r_1.5_1.5_6_L"] > 0).astype(float).where(Z["r_1.5_1.5_6_L"].notna())
    Z["y_win"] = (Z.r_lim > 0).astype(float).where(Z.r_lim.notna())
    Z["y_x"] = (Z.rel6 > 0).astype(float).where(Z.rel6.notna())
    print(f"etykiety: wypelnien limitu {Z.y_fill.mean():.1%} wierszy, WR wypelnionych {Z.y_win.mean():.1%}, "
          f"sr. {Z.r_lim.mean():+.3f}% ({time.time() - t0:.0f} s)", flush=True)
    koniec = Z._t.max().normalize() - pd.Timedelta(days=3) - pd.Timedelta(hours=6)
    starty = [koniec - pd.Timedelta(days=DNI * k) for k in range(OKNA, 0, -1)]
    if SZYBKO: starty = starty[-2:]
    tr0 = Z[Z._t < starty[0] - pd.Timedelta(days=EMB)]
    cechy = [k for k in kand if pd.api.types.is_numeric_dtype(Z[k]) and Z[k].nunique() > 10 and tr0[k].notna().mean() > 0.5]
    kor = tr0[cechy].sample(min(200_000, len(tr0)), random_state=3).replace([np.inf, -np.inf], np.nan).rank().corr().abs().fillna(0).to_dict()
    del tr0
    for k in cechy: Z[k] = Z[k].replace([np.inf, -np.inf], np.nan)
    cele = {"bar": ("y_bar", None), "fill": ("y_fill", None), "win": ("y_win", lambda d: d.y_fill == 1), "x": ("y_x", None)}
    print(f"{len(cechy)} cech, okna {starty[0].date()} -> {koniec.date()}, cele: {list(cele)}\n", flush=True)
    czesci = [modele(nr, st, Z, cechy, kor, cele) for nr, st in enumerate(starty, 1 if not SZYBKO else OKNA - 1)]
    D = pd.concat(czesci).dropna(subset=list(cele))
    dni = (koniec - starty[0]).days + DNI if not SZYBKO else 2 * DNI
    # pula do kontroli: wszystkie (symbol, _t) z okien
    los_pula = {t: g[["symbol", "_t"]] for t, g in D.groupby("_t")}
    rng = np.random.default_rng(7)
    n_sym = D.symbol.nunique(); stawka_syg = 13.0
    q = 1 - stawka_syg / (n_sym * 24)
    print(f"\n=== OCENA: transakcja limit 1,0 rozst./1 h, model C, {n_sym} monet, {dni} dni okien; prog ~{stawka_syg:.0f} sygnalow/d (pct >= {q:.4f})")
    # 0) obecna hybryda z pliku
    B = pd.read_parquet(SYG); B["_t"] = pd.to_datetime(B._t).astype("datetime64[ns]")
    B = B[B._t.isin(D._t.unique())][["symbol", "_t", "okno"]]
    ocen("0. OBECNA hybryda (LXC+ERH|srednia, plik)", B, T, dni, los_pula, rng)
    wynik = {}
    def wybor(nazwa, sc, tryb):
        pc = przyczynowy_pct(D._t.values, sc.values)
        X = D[["symbol", "_t", "okno"]].copy(); X["pc"] = pc
        if tryb == "prog":
            S = X[X.pc >= q]
        else:
            k = int(tryb[-1]); S = X[X.pc >= 0.95].sort_values("pc", ascending=False).groupby("_t").head(k)
        wynik[nazwa] = S; ocen(nazwa, S[["symbol", "_t", "okno"]], T, dni, los_pula, rng)
    print("--- 1. UCZ TEGO, CO GRAMY")
    wybor("1a. bar (dzisiejszy cel, nasze 2 modele), prog", D.bar, "prog")
    wybor("1b. win = P(zysk | wypelnienie), prog", D.win, "prog")
    wybor("1c. fill x win (P(wyp.) i P(zysk) razem), prog", (D.fill + D.win) / 2, "prog")
    wybor("1d. min(fill, win), prog", np.minimum(D.fill, D.win), "prog")
    print("--- 2. PRZECIECIE CELOW")
    wybor("2a. x = pobije rynek 6 h, prog", D.x, "prog")
    wybor("2b. min(bar, x), prog", np.minimum(D.bar, D.x), "prog")
    wybor("2c. min(win, x), prog", np.minimum(D.win, D.x), "prog")
    wybor("2d. min(bar, win, x), prog", np.minimum(np.minimum(D.bar, D.win), D.x), "prog")
    print("--- 3. RANKING ZAMIAST PROGU (top-k w godzinie, pct >= 0,95)")
    for nazwa, sc in (("bar", D.bar), ("win", D.win), ("min(win,x)", np.minimum(D.win, D.x)), ("min(bar,x)", np.minimum(D.bar, D.x))):
        for k in (2, 3):
            wybor(f"3. {nazwa}, top{k}", sc, f"top{k}")
    os.makedirs(os.path.join(TU, "wyniki_hyb_limit"), exist_ok=True)
    mapa = {}
    for i, (nazwa, S) in enumerate(wynik.items()):
        S.to_parquet(os.path.join(TU, "wyniki_hyb_limit", f"syg_{i:02d}.parquet"), index=False); mapa[f"syg_{i:02d}"] = nazwa
    json.dump(mapa, open(os.path.join(TU, "wyniki_hyb_limit", "mapa.json"), "w"), indent=1, ensure_ascii=False)
    print(f"\n(czas {time.time() - t0:.0f} s)", flush=True)


if __name__ == "__main__":
    main()
