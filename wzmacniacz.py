#!/usr/bin/env python3
"""WZMACNIACZ ZBR (2026-10-26, "modele wplesc jako wzmacniacze do ZBR ... potwierdzajacy" -> "Przejdz od razu do GH").

Model na samych nogach ZBR (DEV/SNP/FNL/ONE z swiat_u100, U100 na tamten dzien), cel = wynik nogi po kosztach i fundingu
(obie nogi z dokladka, wagi w1/w2). Cechy TYLKO z zamknietych swiec PRZED godzina wypelnienia (g = floor(t1), wiersze <= g-1)
plus to, co znane przy wystawieniu zlecenia (zrodlo, glebokosc limitu wzgledem ostatniego zamkniecia). Rodziny, ktore
przetrwaly kontrole: HTF (RSI 4 h / 1 d, ruch 24 h / 7 d), polozenie wzgledem sredniej tygodnia, ruch ostatniej godziny,
ksztalt zrzutu (knot vs pelzanie), zmiennosc i jej sciskanie, wolumen, rynek 12/24 h, OI rynku 24 h, BTC.
WFV rosnace: okna testu po 6 mies. od 2024-01, trening na nogach z t1 < start - 7 dni (embargo), LightGBM (reg., cel
przyciety). Prog wzmocnienia = 67. percentyl prognoz z TRENINGU tego okna (bez zagladania w test).
Rola: TYLKO wzmacniacz — gorna tercja prognoz dostaje stawke x MN (1,5; tez 2,0), nic nie jest odrzucane.
Kontrola: ta sama liczba nog w kazdym oknie wzmocniona losowo (5 losowan). Portfel K+T10 (glowny 70 + SNP 20 + trend 10,
stawka co 200), ocena od 2024-01. Wydruk: nogi (gorna tercja vs reszta, korelacja rang, per okno, per zrodlo) + portfel."""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import swiat_u100 as U
import zbr_konfig as ZK
_W = {}; _ZB = U.zbuduj
OD_TEST = os.environ.get("WZM_OD", "2024-01-01")
MN = [float(x) for x in os.environ.get("WZM_MN", "1.5,2.0").split(",")]
ZR = ("DEV", "SNP", "FNL", "ONE")


def zb():
    if "w" not in _W: _W["w"] = _ZB()
    return _W["w"]


def rsi(x, k):
    d = np.diff(x); up = np.clip(d, 0, None)[-k:].mean(); dn = np.clip(-d, 0, None)[-k:].mean()
    return 100.0 if dn == 0 else 100 - 100 / (1 + up / dn)


def cechy(Wd, P):
    S, idx, n = Wd["S"], Wd["idx"], Wd["n"]
    c = pd.DataFrame(S["cz"]).ffill().to_numpy(); h, l, v = S["h"], S["l"], S["v"]
    kol = list(Wd["kol"]); jb = kol.index("BTC") if "BTC" in kol else None
    lmi = np.log(S["mi"]); sp12, sp24 = S["sp12"], S["sp24"]
    try:
        O = pd.read_parquet(os.path.join(U.TU, "oi_rynek_5m.parquet")); O["t"] = pd.to_datetime(O.ms, unit="ms")
        oi = O.set_index("t").lidx.resample("1h").last().reindex(idx).ffill().to_numpy()
    except Exception:
        oi = np.full(n, np.nan)
    R = []
    for e in P:
        g, j = int(np.floor(e["t1"])), e["j"]
        if g < 721: R.append(None); continue
        cc = c[g - 721:g, j]; hh = h[g - 169:g, j]; ll = l[g - 169:g, j]; vv = v[g - 169:g, j]
        if not np.isfinite(cc[-169:]).all() or cc[-1] <= 0: R.append(None); continue
        k1 = cc[-1]
        r = lambda a: k1 / cc[-1 - a] - 1
        rng = (hh - ll) / np.where(cc[-169:] > 0, cc[-169:], np.nan)
        x = dict(
            zr=ZR.index(e["sys"]), gleb=e["ce1"] / k1 - 1, ruch1=r(1), roc4=r(4), roc24=r(24), roc168=r(168), roc720=r(720),
            nad168=k1 / np.nanmean(cc[-168:]) - 1, od_min30=k1 / np.nanmin(cc) - 1, od_max7=k1 / np.nanmax(cc[-168:]) - 1,
            knot=(r(1) / r(24)) if r(24) < -0.005 else 0.0, pelz=(r(4) / r(24)) if r(24) < -0.005 else 0.0,
            rsi14=rsi(cc[-15:], 14), rsi4h=rsi(cc[-1::-4][:15][::-1], 14), rsi1d=rsi(cc[-1::-24][:15][::-1], 14),
            atrp=np.nanmean(rng[-14:]), atr_z=(np.nanmean(rng[-14:]) / np.nanmean(rng) - 1), scisk=np.nanmean(rng[-24:]) / np.nanmean(rng),
            vol_z=np.nansum(vv[-24:]) / max(np.nansum(vv) / 7, 1e-12) - 1, vol1=vv[-1] / max(np.nanmean(vv), 1e-12),
            ryn12=sp12[g], ryn24=sp24[g], ryn168=np.exp(lmi[g - 1] - lmi[g - 169]) - 1,
            oi24=oi[g - 1] - oi[g - 25] if np.isfinite(oi[g - 1]) and np.isfinite(oi[g - 25]) else np.nan,
            godz=idx[g].hour, dzien=idx[g].dayofweek)
        if jb is not None:
            a = np.diff(np.log(c[g - 73:g, j])); b = np.diff(np.log(c[g - 73:g, jb]))
            ok = np.isfinite(a) & np.isfinite(b)
            if ok.sum() > 30 and np.std(b[ok]) > 0:
                x["btc_kor"] = float(np.corrcoef(a[ok], b[ok])[0, 1]); x["btc_beta"] = float(np.cov(a[ok], b[ok])[0, 1] / np.var(b[ok]))
                x["btc24"] = c[g - 1, jb] / c[g - 25, jb] - 1
        R.append(x)
    return R


def wynik(e):
    n2 = e.get("t2") is not None
    return (e["r1"] * e["w1"] + (e["r2"] * e["w2"] if n2 else 0)) / (e["w1"] + (e["w2"] if n2 else 0))


def main():
    import lightgbm as lgb
    U.zbuduj = zb
    Wd = zb(); idx = Wd["idx"]
    os.environ.setdefault("KROKI", "200"); os.environ["KONFIGI"] = "K+T10"; os.environ.setdefault("MIES_EXTRA", "2025-10")
    hold = {}

    def hak_cechy(Q, Wd_):        # nogi PO dokladce FNL (pelny wynik), raz
        if "Q" not in hold:
            E = [e for e in Q if e["sys"] in ZR]; X = cechy(Wd_, E)
            hold["Q"] = [(e, x) for e, x in zip(E, X) if x is not None]
        return Q
    ZK.PRZED_GRA = hak_cechy        # portfel od poczatku swiata; wzmocnienie dotyczy tylko nog od OD_TEST (wczesniejsze = trening)
    print("\n================ ODNIESIENIE: bez wzmacniacza", flush=True); ZK.main()
    Q = hold["Q"]
    X = pd.DataFrame([x for _, x in Q]); y = np.array([wynik(e) for e, _ in Q]); t = np.array([e["t1"] for e, _ in Q])
    tt = idx[np.clip(t.astype(int), 0, len(idx) - 1)]
    print(f"\nnog z cechami {len(Q)}, cech {X.shape[1]}, od {tt.min():%Y-%m-%d} do {tt.max():%Y-%m-%d}", flush=True)
    starty = pd.date_range(OD_TEST, tt.max(), freq="6MS")
    pred = np.full(len(y), np.nan); prog = np.full(len(y), np.nan); okno = np.full(len(y), -1)
    imp = np.zeros(X.shape[1])
    for k, st in enumerate(starty):
        kon = starty[k + 1] if k + 1 < len(starty) else tt.max() + pd.Timedelta(hours=1)
        tr = tt < st - pd.Timedelta(days=7); te = (tt >= st) & (tt < kon)
        if tr.sum() < 1000 or te.sum() == 0: continue
        yc = np.clip(y[tr], np.percentile(y[tr], 2), np.percentile(y[tr], 98))
        m = lgb.LGBMRegressor(n_estimators=300, learning_rate=0.03, num_leaves=15, min_child_samples=80, subsample=0.8,
                              subsample_freq=1, colsample_bytree=0.8, reg_lambda=5.0, verbose=-1, random_state=k)
        m.fit(X[tr], yc); imp += m.feature_importances_
        pt = m.predict(X[tr]); pred[te] = m.predict(X[te]); prog[te] = np.percentile(pt, 67); okno[te] = k
        g = te & (pred >= prog)
        rk = pd.Series(pred[te]).rank().corr(pd.Series(y[te]).rank())
        print(f"  okno {k} {st:%Y-%m}: trening {tr.sum()}, test {te.sum()} | gorna tercja {g.sum()} ({g.sum() / te.sum():.0%}) "
              f"sr. {y[g].mean():+.2f}% WR {(y[g] > 0).mean():.1%} | reszta sr. {y[te & ~g].mean():+.2f}% WR {(y[te & ~g] > 0).mean():.1%} | korel. rang {rk:+.3f}", flush=True)
    te = okno >= 0; g = te & (pred >= prog)
    print(f"\n  RAZEM test {te.sum()}: gorna tercja {g.sum()} sr. {y[g].mean():+.2f}% WR {(y[g] > 0).mean():.1%} ogon 1% {np.percentile(y[g], 1):+.1f} | "
          f"reszta sr. {y[te & ~g].mean():+.2f}% WR {(y[te & ~g] > 0).mean():.1%} ogon 1% {np.percentile(y[te & ~g], 1):+.1f} | "
          f"korel. rang {pd.Series(pred[te]).rank().corr(pd.Series(y[te]).rank()):+.3f}", flush=True)
    for s in ZR:
        ms = te & (X.zr.to_numpy() == ZR.index(s))
        if ms.sum(): print(f"     {s}: test {ms.sum()}, gorna {(ms & g).sum()} sr. {y[ms & g].mean():+.2f}% | reszta {y[ms & ~g].mean():+.2f}%", flush=True)
    print("  waznosc cech: " + ", ".join(f"{c_} {v_:.0f}" for c_, v_ in sorted(zip(X.columns, imp), key=lambda z: -z[1])), flush=True)
    klucz = lambda e: (e["sys"], e["j"], round(e["t1"], 4))
    WZM = {klucz(e) for (e, _), w in zip(Q, g) if w}
    rng = np.random.default_rng(11); LOS = []
    for _ in range(5):
        ss = set()
        for k in np.unique(okno[te]):
            ii = np.flatnonzero(okno == k); ile = int((g & (okno == k)).sum())
            ss |= {klucz(Q[i][0]) for i in rng.choice(ii, ile, replace=False)}
        LOS.append(ss)

    def hak_mn(zbior, mn):
        def h(Q_, Wd_):
            R = []
            for e in Q_:
                if e["sys"] in ZR and klucz(e) in zbior:
                    e = dict(e, w1=e["w1"] * mn)
                    if e.get("w2") is not None: e["w2"] = e["w2"] * mn
                R.append(e)
            return R
        return h
    for mn in MN:
        print(f"\n================ WZMACNIACZ MODEL x{mn} (gorna tercja prognoz)", flush=True)
        ZK.PRZED_GRA = hak_mn(WZM, mn); ZK.main()
        for z_, ss in enumerate(LOS):
            print(f"\n================ KONTROLA losowa x{mn} ziarno {z_}", flush=True)
            ZK.PRZED_GRA = hak_mn(ss, mn); ZK.main()


if __name__ == "__main__":
    main()
