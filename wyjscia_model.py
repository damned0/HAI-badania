#!/usr/bin/env python3
"""MODEL KONTROLI POZYCJI (2026-10-20, "modelami też nie zautomatyzujemy tej kontroli pozycji?" -> "Zrób ten pomiar").

Te same wejscia i ten sam portfel co wyjscia_48h.py (DEV 14%/48 h, SNP 2,0/24 h, FNL 10%/12 h, ONE 6%/12 h; ZBR 20 x 5%,
bezpieczniki, funding, bez strefy). Pozycja domyslnie trzyma do 48 h. W punktach kontrolnych (6, 12, 18, 24, 30, 36, 42 h
od wypelnienia) model patrzy na stan pozycji i prognozuje, ile da DOTRZYMANIE do 48 h od tej chwili (po fundingu).
Prognoza ponizej progu -> zamknij teraz.
Stan pozycji (tylko z przeszlosci danej godziny): godziny od wejscia, zrodlo, wynik teraz, szczyt i dolek od wejscia,
zmiana 1 h / 4 h, RSI 14, odleglosc od sredniej 20 h, rozstep 14 h, rynek 6 h / 24 h, ruch monety 24 h przed wejsciem, funding.
Uczenie WFV: okna 45 dni, model uczony na pozycjach, ktorych 48 h skonczylo sie >= 7 dni przed oknem (min. 4 okna historii).
Kontrola: losowe zamykanie z ta sama czestoscia w kazdym punkcie kontrolnym (5 losowan). Porownanie z BAZA i "wszystko 48 h".\nCz. 3 (20.10): odwrotnie — zegar jak dzis, model tylko przedluza pozycje z dobra prognoza (raz do 48 h albo kaskadowo).
"""
import os, sys, time
import numpy as np, pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
os.environ.setdefault("TYLKO_P5", "1")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import zbr_portfel as z
import zbr_wfv_doktryn as W
cd = z.cd
TU = os.path.dirname(os.path.abspath(__file__))
KOSZT, HMS = z.KOSZT, z.HMS
SZYBKO = os.environ.get("SZYBKO") == "1"
MAXH = 48
PK = (6, 12, 18, 24, 30, 36, 42)
BAZA_H = {"DEV": 48, "SNP": 24, "FNL": 12, "ONE": 12}
ZR = list(BAZA_H)
BZ = dict(dzienny=0.08, dd=[(0.15, 0.5), (0.25, 0.25)])
PROGI = (-2.0, -1.0, 0.0, 1.0)
pln = lambda x: f"{x * 10:+,.0f}".replace(",", " ")


def main():
    t_ = time.time()
    D, S, kol, idx = cd.wczytaj("98"); n = S["c"].shape[0]; K3 = np.full(n, 3)
    c, l, h = S["c"], S["l"], S["h"]
    od = 320 if not SZYBKO else n - 24 * 300
    t0 = idx[0].value // 10 ** 6
    C = pd.DataFrame(c).ffill(); cf = C.to_numpy()
    dlt = C.diff(); up = dlt.clip(lower=0).ewm(alpha=1 / 14, adjust=False).mean(); dn = (-dlt.clip(upper=0)).ewm(alpha=1 / 14, adjust=False).mean()
    RSI = (100 - 100 / (1 + up / dn.replace(0, np.nan))).to_numpy()
    SMA = C.rolling(20, min_periods=15).mean().to_numpy()
    ROZ = (pd.DataFrame(h - l).rolling(14, min_periods=10).mean() / C).to_numpy()
    rr = np.nanmean((C / C.shift(1) - 1).to_numpy(), axis=1)
    RYN6 = pd.Series(rr).rolling(6, min_periods=6).sum().to_numpy(); RYN24 = pd.Series(rr).rolling(24, min_periods=24).sum().to_numpy()
    F = pd.read_parquet(os.path.join(TU, "funding.parquet")); F["timestamp"] = pd.to_datetime(F.timestamp)
    r_ = F.funding_rate.astype(float); F["r"] = np.where(r_.abs() > 0.02, r_ / 100, r_)
    FR = F.pivot_table(index="timestamp", columns="symbol", values="r").reindex(index=idx, columns=kol).ffill().fillna(0.0).to_numpy()
    FRc = np.vstack([np.zeros((1, len(kol))), np.cumsum(FR / 8.0, axis=0)])
    fund = lambda j, a, b: (FRc[min(int(np.ceil(b)), n), j] - FRc[max(int(np.floor(a)), 0), j]) * 100
    Z = cd.zlecenia(S, K3); Zd = cd.zlecenia(S, K3, siatka=True)
    P = (W.nogi_dok(S, Zd, "proc", 0.14, 48, 0.01, "DEV", 50, 100, (25, 50)) +
         W.nogi_dok(S, Z, "atr", 2.0, 24, 0.01, "SNP", 50, 100, (50, 100)) +
         W.nogi_fnl(S, kol, idx, 0.0075, 0.10, 144))
    N1 = pd.read_parquet(os.path.join(TU, "nogi_1m.parquet"))
    g = N1[(N1.W == 5) & (N1.d == 0.06) & (N1.H == 12)]
    J = {s: j for j, s in enumerate(kol)}
    for s_, mw, lim_ in zip(g.sym, g.ms_wej, g.lim):
        if s_ in J: P.append(dict(sys="ONE", j=J[s_], t1=(mw - t0) / HMS, r1=0.0, w1=50.0, t2=None, ce1=lim_, m1=0.0))
    z.PRI["ONE"] = 6
    POZ = []
    for e in P:
        fh = int(np.floor(e["t1"]))
        if e["t1"] < od or fh + MAXH + 1 >= n or not np.isfinite(e["ce1"]) or e["ce1"] <= 0 or fh < 30: continue
        e = dict(e); e["fh"] = fh; e["E0"] = fh + BAZA_H[e["sys"]]
        e["f2"] = int(np.floor(e["t2"])) if e.get("t2") is not None else None
        e["_i"] = len(POZ); POZ.append(e)
    print(f"=== MODEL KONTROLI POZYCJI: 98 monet, {idx[od]:%Y-%m-%d}..{idx[-1]:%Y-%m-%d}, wejsc "
          + ", ".join(f"{s} {sum(e['sys'] == s for e in POZ)}" for s in ZR) + f", punkty kontrolne {PK} h", flush=True)

    # --- wiersze: pozycja x punkt kontrolny
    R = []
    for i, e in enumerate(POZ):
        j, ce, fh = e["j"], e["ce1"], e["fh"]; E48 = fh + MAXH
        for k in PK:
            E = fh + k
            if not np.isfinite(cf[E, j]): continue
            y = (cf[E48, j] / cf[E, j] - 1) * 100 - fund(j, E + 1, E48 + 1)
            R.append((i, k, E, ZR.index(e["sys"]), (cf[E, j] / ce - 1) * 100,
                      (np.nanmax(h[fh + 1:E + 1, j]) / ce - 1) * 100, (np.nanmin(l[fh + 1:E + 1, j]) / ce - 1) * 100,
                      (cf[E, j] / cf[E - 1, j] - 1) * 100, (cf[E, j] / cf[E - 4, j] - 1) * 100, RSI[E, j],
                      (cf[E, j] / SMA[E, j] - 1) * 100, ROZ[E, j] * 100, RYN6[E] * 100, RYN24[E] * 100,
                      (cf[fh, j] / cf[fh - 24, j] - 1) * 100, FR[E, j] * 100, y, E48))
    X = pd.DataFrame(R, columns=["i", "k", "E", "zr", "wynik", "szczyt", "dolek", "zm1", "zm4", "rsi", "sma20", "roz", "ryn6", "ryn24",
                                 "przed24", "fund", "y", "E48"])
    X = X.replace([np.inf, -np.inf], np.nan).dropna(subset=["y"])
    CE = ["k", "zr", "wynik", "szczyt", "dolek", "zm1", "zm4", "rsi", "sma20", "roz", "ryn6", "ryn24", "przed24", "fund"]
    print(f"  wierszy {len(X)} (sr. wynik dotrzymania do 48 h {X.y.mean():+.2f}%, na plus {(X.y > 0).mean():.1%})", flush=True)

    # --- WFV
    dl = 45 * 24
    okna = [(od + i * dl, min(od + (i + 1) * dl, n)) for i in range((n - od) // dl)]
    fh_i = np.array([POZ[i]["fh"] for i in X.i])
    X["pred"] = np.nan
    for k_, (a, b) in enumerate(okna):
        if k_ < 4: continue
        tr = X[(X.E48 + 1 + 7 * 24) <= a]; te = (fh_i >= a) & (fh_i < b)
        if len(tr) < 2000 or not te.any(): continue
        m = HistGradientBoostingRegressor(max_iter=300, learning_rate=0.05, max_leaf_nodes=15, min_samples_leaf=200,
                                          l2_regularization=1.0, random_state=7)
        m.fit(tr[CE], tr.y.clip(-30, 30))
        X.loc[te, "pred"] = m.predict(X.loc[te, CE])
    T = X.dropna(subset=["pred"])
    a0 = okna[4][0]
    print(f"\n--- 1. CZY MODEL WIE (poza proba, {len(T)} wierszy, od {idx[a0]:%Y-%m-%d})", flush=True)
    for k in PK:
        t = T[T.k == k]
        if len(t) < 50: continue
        q = pd.qcut(t.pred.rank(method="first"), 5, labels=False)
        g5 = t.groupby(q).y.mean()
        print(f"  {k:>2} h: korelacja rang {t.pred.corr(t.y, method='spearman'):+.3f} | dotrzymanie do 48 h wg piatek prognozy "
              f"(najgorsza..najlepsza): " + " ".join(f"{v:+5.2f}%" for v in g5.values), flush=True)

    # --- polityki
    P_ = {i: {} for i in set(T.i)}
    for i, k, p in zip(T.i, T.k, T.pred): P_[i][k] = p
    POZ_T = [POZ[i] for i in sorted(P_)]
    def zbuduj(planer, lista):
        out = []
        for e in lista:
            E = planer(e); j = e["j"]
            r1 = (cf[E, j] / e["ce1"] - 1) * 100 - KOSZT - fund(j, e["t1"], E + 1)
            if not np.isfinite(r1): continue
            e2 = dict(e, r1=r1, wyj=E + 1.0, pl1=e["t1"])
            if e["f2"] is not None and e["f2"] < E:
                e2["r2"] = (cf[E, j] / e["ce2"] - 1) * 100 - KOSZT - fund(j, e["t2"], E + 1)
            else: e2["t2"] = None
            out.append(e2)
        return out
    pol = int(idx.get_indexer([pd.Timestamp("2024-11-15")], method="nearest")[0])
    def portfel(N_, ss):
        w = z.graj(N_, S, idx, ss, 1000, 5.0, 1, False, a0, None, max_poz=20, bezp=BZ)
        tx = pd.DataFrame(w["tx"], columns=["pl", "sys", "pnl"])
        w["okna"] = [tx[(tx.pl >= a) & (tx.pl < b)].pnl.sum() for a, b in okna[4:]]
        w["p1"] = tx[tx.pl < pol].pnl.sum(); w["p2"] = tx[tx.pl >= pol].pnl.sum()
        return w
    def linia(nazwa, w, dop=""):
        return (f"  {nazwa:<44} | na rok {pln(w['rok']):>8} | WR {w['tr']:5.1%} | TxPD {w['txpd']:4.2f} | PF {w['pf']:4.2f} | "
                f"spadek {w['dd_ch']:5.1f}% | 10 najg. dni {pln(w['g10']):>7} | okna+ {sum(x > 0 for x in w['okna'])}/{len(w['okna'])} "
                f"najg. {pln(min(w['okna'])):>7} | polowy {pln(w['p1'])} / {pln(w['p2'])}{dop}")
    def nog(N_):
        r = np.array([e["r1"] for e in N_]); return f"sr. {r.mean():+5.2f}% WR {(r > 0).mean():5.1%}"
    UNI = {"ZBR dzis (DEV+SNP+FNL)": ["DEV", "SNP", "FNL"], "ZBR + ONE 6%": ["DEV", "SNP", "FNL", "ONE"]}
    rng = np.random.default_rng(5)
    print(f"\n--- 2. PORTFEL ZBR 20 x 5% (okres poza proba od {idx[a0]:%Y-%m-%d}; kazde wejscie osobno: srednio / WR)", flush=True)
    stale = {"BAZA (dzis)": lambda e: e["E0"], "wszystko 48 h": lambda e: e["fh"] + MAXH}
    Wst = {u: {} for u in UNI}
    for nz, f in stale.items():
        N_ = zbuduj(f, POZ_T)
        for u, ss in UNI.items():
            Wst[u][nz] = portfel(N_, ss); print(linia(f"[{u[:9]}] {nz}", Wst[u][nz], f" | wejscia {nog(N_)}"), flush=True)
    for prog in PROGI:
        def model(e, prog=prog):
            for k in PK:
                p = P_.get(e["_i"], {}).get(k)
                if p is not None and p < prog: return e["fh"] + k
            return e["fh"] + MAXH
        N_ = zbuduj(model, POZ_T)
        # czestosc zamkniec w kazdym punkcie (warunkowo: wsrod jeszcze otwartych)
        otw = {k: 0 for k in PK}; zam = {k: 0 for k in PK}
        for e in POZ_T:
            E = model(e)
            for k in PK:
                if e["fh"] + k > E: break
                otw[k] += 1; zam[k] += (e["fh"] + k == E)
        hz = {k: zam[k] / max(otw[k], 1) for k in PK}
        def losowo(e):
            for k in PK:
                if rng.random() < hz[k]: return e["fh"] + k
            return e["fh"] + MAXH
        Ls = [zbuduj(losowo, POZ_T) for _ in range(3 if SZYBKO else 5)]
        print(f"  model prog {prog:+.0f}%: zamyka w punktach " + " ".join(f"{k}h:{hz[k]:.0%}" for k in PK) + f" | wejscia {nog(N_)} | losowo {nog(Ls[0])}", flush=True)
        for u, ss in UNI.items():
            w = portfel(N_, ss); wl = [portfel(L_, ss) for L_ in Ls]
            print(linia(f"[{u[:9]}] model prog {prog:+.0f}%", w,
                        f" | LOSOWO sr. {pln(np.mean([x['rok'] for x in wl]))}, model lepszy w {sum(w['rok'] > x['rok'] for x in wl)}/{len(wl)}"
                        f" | vs BAZA okna lepsze {sum(a > b for a, b in zip(w['okna'], Wst[u]['BAZA (dzis)']['okna']))}/{len(w['okna'])}"), flush=True)

    # --- 3. ODWROTNIE (20.10, "Tak puść pomiar"): zegar jak dzis, model tylko PRZEDLUZA pozycje z dobra prognoza
    #     A "raz": w chwili czasu bazowego prognoza > prog -> trzymaj do 48 h, inaczej zamknij jak dzis
    #     B "kaskada": w czasie bazowym i potem w kazdym punkcie kontrolnym: prognoza > prog -> trzymaj do nastepnego punktu
    #     DEV ma baze 48 h — nie ma czego przedluzac (zostaje jak dzis). Kontrola: losowe przedluzanie z ta sama czestoscia.
    print("\n--- 3. ODWROTNIE: zegar jak dzis, model PRZEDLUZA tylko pozycje z dobra prognoza (SNP od 24 h, FNL/ONE od 12 h)", flush=True)
    def przedluz(prog, kaskada):
        def f(e):
            bh = BAZA_H[e["sys"]]
            if bh >= MAXH: return e["E0"]
            pr = P_.get(e["_i"], {})
            if not kaskada:
                p = pr.get(bh)
                return e["fh"] + MAXH if p is not None and p > prog else e["E0"]
            for k in [x for x in PK if x >= bh]:
                p = pr.get(k)
                if p is None or p <= prog: return e["fh"] + k
            return e["fh"] + MAXH
        return f
    for kaskada in (False, True):
        for prog in (1.0, 2.0, 3.0, 4.0):
            f = przedluz(prog, kaskada)
            N_ = zbuduj(f, POZ_T)
            kand = [e for e in POZ_T if BAZA_H[e["sys"]] < MAXH]
            dl_ = np.array([f(e) - e["E0"] for e in kand])
            udz = (dl_ > 0).mean() if len(dl_) else 0.0
            if kaskada:
                # losowo: w kazdym punkcie od bazy przedluz z ta sama warunkowa czestoscia co model
                otw = {}; dal = {}
                for e in kand:
                    E = f(e)
                    for k in [x for x in PK if x >= BAZA_H[e["sys"]]]:
                        otw[k] = otw.get(k, 0) + 1
                        if e["fh"] + k < E: dal[k] = dal.get(k, 0) + 1
                        else: break
                hz = {k: dal.get(k, 0) / max(otw[k], 1) for k in otw}
                def los(e):
                    if BAZA_H[e["sys"]] >= MAXH: return e["E0"]
                    for k in [x for x in PK if x >= BAZA_H[e["sys"]]]:
                        if rng.random() >= hz.get(k, 0): return e["fh"] + k
                    return e["fh"] + MAXH
            else:
                los = lambda e: (e["fh"] + MAXH if BAZA_H[e["sys"]] < MAXH and rng.random() < udz else e["E0"])
            Ls = [zbuduj(los, POZ_T) for _ in range(3 if SZYBKO else 5)]
            nz = f"{'kaskada' if kaskada else 'raz do 48 h'}, prognoza > {prog:+.0f}%"
            print(f"  {nz}: przedluzonych {udz:.0%} pozycji SNP/FNL/ONE, sr. o {dl_[dl_ > 0].mean() if (dl_ > 0).any() else 0:.0f} h | wejscia {nog(N_)} | losowo {nog(Ls[0])}", flush=True)
            for u, ss in UNI.items():
                w = portfel(N_, ss); wl = [portfel(L_, ss) for L_ in Ls]
                print(linia(f"[{u[:9]}] {nz}", w,
                            f" | LOSOWO sr. {pln(np.mean([x['rok'] for x in wl]))} (najg. okno sr. {pln(np.mean([min(x['okna']) for x in wl]))}), model lepszy w {sum(w['rok'] > x['rok'] for x in wl)}/{len(wl)}"
                            f" | vs BAZA okna lepsze {sum(a > b for a, b in zip(w['okna'], Wst[u]['BAZA (dzis)']['okna']))}/{len(w['okna'])}"), flush=True)
    print(f"\n(czas {time.time() - t_:.0f} s)")


if __name__ == "__main__":
    main()
