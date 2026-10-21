#!/usr/bin/env python3
"""MODEL PRZEDLUZAJACY — SPRAWDZIAN ODPORNOSCI (2026-10-20, "Tak sprawdźmy ten trop do końca").

Kandydat z wyjscia_model.py cz. 3: zegar jak dzis (SNP 24 h, FNL/ONE 12 h; DEV 48 h bez zmian), a w chwili czasu bazowego
model prognozuje, ile da dotrzymanie do 48 h; prognoza > prog -> trzymaj do 48 h. Najlepszy byl prog +1% (wybrany po fakcie
z 4), progi skakaly. Trzy sprawdziany:
  1. PROG Z PRZESZLOSCI  przed kazdym oknem 45 dni wybor progu (albo "nie przedluzaj") po sumie okien wczesniejszych,
                         embargo 7 dni — zero wyboru po fakcie. Gesta siatka progow, zeby bylo widac czy efekt jest gladki.
  2. INNE USTAWIENIA     4 modele: prosty, obecny, zlozony, liniowy. Kazdy osobno, ten sam WFV.
  3. INNE MONETY         63 monety z listy Gate spoza 98 (model ich nigdy nie widzial): model uczony TYLKO na 98, oceniany
                         na pozycjach DEV/SNP/FNL tych 63 monet (doktryna liczona w swiecie 161 monet), osobny portfel 20 x 5%.
                         Uwaga: brak fundingu dla monet spoza pliku funding.parquet (= 0).
Kontrola wszedzie: losowe przedluzanie z ta sama czestoscia (5 losowan).
"""
import os, sys, time
import numpy as np, pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import Ridge
os.environ.setdefault("TYLKO_P5", "1")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import zbr_portfel as z
import zbr_wfv_doktryn as W
cd = z.cd; p = cd.p
TU = os.path.dirname(os.path.abspath(__file__))
KOSZT, HMS = z.KOSZT, z.HMS
SZYBKO = os.environ.get("SZYBKO") == "1"
MAXH = 48
PK = (6, 12, 18, 24, 30, 36, 42)
BAZA_H = {"DEV": 48, "SNP": 24, "FNL": 12, "ONE": 12}
ZR = list(BAZA_H)
BZ = dict(dzienny=0.08, dd=[(0.15, 0.5), (0.25, 0.25)])
PROGI = (0.0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 4.0)
CE = ["k", "zr", "wynik", "szczyt", "dolek", "zm1", "zm4", "rsi", "sma20", "roz", "ryn6", "ryn24", "przed24", "fund"]
OD = pd.Timestamp("2023-01-14")
DL_MS = 45 * 24 * HMS
pln = lambda x: f"{x * 10:+,.0f}".replace(",", " ")
rng = np.random.default_rng(5)


class Liniowy:
    def __init__(self): self.m = Ridge(alpha=10.0)
    def fit(self, X, y):
        self.med = X.median(); self.sd = X.std().replace(0, 1)
        self.m.fit(((X.fillna(self.med) - self.med) / self.sd).clip(-5, 5), y); return self
    def predict(self, X): return self.m.predict(((X.fillna(self.med) - self.med) / self.sd).clip(-5, 5))


MODELE = {
    "prosty": lambda: HistGradientBoostingRegressor(max_iter=100, learning_rate=0.05, max_leaf_nodes=7, min_samples_leaf=500,
                                                    l2_regularization=2.0, random_state=7),
    "obecny": lambda: HistGradientBoostingRegressor(max_iter=300, learning_rate=0.05, max_leaf_nodes=15, min_samples_leaf=200,
                                                    l2_regularization=1.0, random_state=7),
    "zlozony": lambda: HistGradientBoostingRegressor(max_iter=600, learning_rate=0.03, max_leaf_nodes=31, min_samples_leaf=100,
                                                     l2_regularization=0.5, random_state=7),
    "liniowy": Liniowy,
}


def wczytaj(zb):
    if zb == "98":
        return cd.wczytaj("98")
    D = pd.read_parquet(os.path.join(TU, "swiece_200.parquet")); D["timestamp"] = pd.to_datetime(D.timestamp)
    D = D[D.sym.isin(open(os.path.join(TU, "lista_gate.txt")).read().split())]
    S = p.przygotuj(D); kol = sorted(D.sym.unique()); idx = S["idx"]
    P = lambda k: D.pivot(index="timestamp", columns="sym", values=k).reindex(index=idx, columns=kol).to_numpy()
    S["h"], S["v"], S["cz"] = P("high"), P("volume"), P("close")
    return D, S, kol, idx


def swiat(zb, tylko=None):
    """pozycje + wiersze (pozycja x punkt kontrolny) dla zestawu monet; tylko = zbior monet, ktorych pozycje zostaja"""
    D, S, kol, idx = wczytaj(zb); n = S["c"].shape[0]; K3 = np.full(n, 3)
    c, l, h = S["c"], S["l"], S["h"]
    od = int(idx.searchsorted(OD)) if not SZYBKO else n - 24 * 300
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
    J = {s: j for j, s in enumerate(kol)}
    if zb == "98":
        N1 = pd.read_parquet(os.path.join(TU, "nogi_1m.parquet"))
        g = N1[(N1.W == 5) & (N1.d == 0.06) & (N1.H == 12)]
        for s_, mw, lim_ in zip(g.sym, g.ms_wej, g.lim):
            if s_ in J: P.append(dict(sys="ONE", j=J[s_], t1=(mw - t0) / HMS, r1=0.0, w1=50.0, t2=None, ce1=lim_, m1=0.0))
    z.PRI["ONE"] = 6
    POZ = []
    for e in P:
        fh = int(np.floor(e["t1"]))
        if e["t1"] < od or fh + MAXH + 1 >= n or fh < 30 or not np.isfinite(e["ce1"]) or e["ce1"] <= 0: continue
        if tylko is not None and kol[e["j"]] not in tylko: continue
        e = dict(e); e["fh"] = fh; e["E0"] = fh + BAZA_H[e["sys"]]
        e["f2"] = int(np.floor(e["t2"])) if e.get("t2") is not None else None
        e["_i"] = len(POZ); POZ.append(e)
    R = []
    for e in POZ:
        j, ce, fh = e["j"], e["ce1"], e["fh"]; E48 = fh + MAXH
        for k in PK:
            E = fh + k
            if not np.isfinite(cf[E, j]): continue
            y = (cf[E48, j] / cf[E, j] - 1) * 100 - fund(j, E + 1, E48 + 1)
            R.append((e["_i"], k, ZR.index(e["sys"]), (cf[E, j] / ce - 1) * 100,
                      (np.nanmax(h[fh + 1:E + 1, j]) / ce - 1) * 100, (np.nanmin(l[fh + 1:E + 1, j]) / ce - 1) * 100,
                      (cf[E, j] / cf[E - 1, j] - 1) * 100, (cf[E, j] / cf[E - 4, j] - 1) * 100, RSI[E, j],
                      (cf[E, j] / SMA[E, j] - 1) * 100, ROZ[E, j] * 100, RYN6[E] * 100, RYN24[E] * 100,
                      (cf[fh, j] / cf[fh - 24, j] - 1) * 100, FR[E, j] * 100, y, t0 + fh * HMS, t0 + (E48 + 1) * HMS))
    X = pd.DataFrame(R, columns=["i"] + CE + ["y", "ms_fh", "ms_kon"]).replace([np.inf, -np.inf], np.nan).dropna(subset=["y"])
    okna = [(od + i * 1080, min(od + (i + 1) * 1080, n)) for i in range((n - od) // 1080)]
    pol = int(idx.searchsorted(pd.Timestamp("2024-11-15")))

    def zbuduj(planer):
        out = []
        for e in POZ:
            E = planer(e); j = e["j"]
            r1 = (cf[E, j] / e["ce1"] - 1) * 100 - KOSZT - fund(j, e["t1"], E + 1)
            if not np.isfinite(r1): continue
            e2 = dict(e, r1=r1, wyj=E + 1.0, pl1=e["t1"])
            if e["f2"] is not None and e["f2"] < E:
                e2["r2"] = (cf[E, j] / e["ce2"] - 1) * 100 - KOSZT - fund(j, e["t2"], E + 1)
            else: e2["t2"] = None
            out.append(e2)
        return out

    def portfel(N_, ss, a0):
        w = z.graj(N_, S, idx, ss, 1000, 5.0, 1, False, a0, None, max_poz=20, bezp=BZ)
        tx = pd.DataFrame(w["tx"], columns=["pl", "sys", "pnl"])
        w["okna"] = [tx[(tx.pl >= a) & (tx.pl < b)].pnl.sum() for a, b in okna if a >= a0]
        w["p1"] = tx[tx.pl < pol].pnl.sum(); w["p2"] = tx[tx.pl >= pol].pnl.sum()
        return w
    return dict(S=S, kol=kol, idx=idx, POZ=POZ, X=X, okna=okna, t0=t0, zbuduj=zbuduj, portfel=portfel, od=od)


def ucz_wfv(Xu, Xt, okna_ms, model):
    """Xu = wiersze do uczenia, Xt = wiersze do prognozy; okna_ms = [(a_ms, b_ms)], od 5. okna; uczenie na wierszach,
    ktorych 48 h skonczylo sie >= 7 dni przed oknem"""
    pred = pd.Series(np.nan, index=Xt.index)
    for k_, (a, b) in enumerate(okna_ms):
        if k_ < 4: continue
        tr = Xu[Xu.ms_kon + 7 * 24 * HMS <= a]; te = (Xt.ms_fh >= a) & (Xt.ms_fh < b)
        if len(tr) < 2000 or not te.any(): continue
        m = MODELE[model](); m.fit(tr[CE], tr.y.clip(-30, 30))
        pred[te] = m.predict(Xt.loc[te, CE])
    return pred


def polityka(Wd, pred, prog):
    """zegar jak dzis; w czasie bazowym prognoza > prog -> do 48 h"""
    T = Wd["X"].assign(pred=pred).dropna(subset=["pred"])
    pr = {(i, k): v for i, k, v in zip(T.i, T.k, T.pred)}
    def f(e):
        bh = BAZA_H[e["sys"]]
        if bh >= MAXH: return e["E0"]
        v = pr.get((e["_i"], bh))
        return e["fh"] + MAXH if v is not None and v > prog else e["E0"]
    kand = [e for e in Wd["POZ"] if BAZA_H[e["sys"]] < MAXH and (e["_i"], BAZA_H[e["sys"]]) in pr]
    udz = np.mean([f(e) > e["E0"] for e in kand]) if kand else 0.0
    return f, udz


def linia(nazwa, w, dop=""):
    return (f"  {nazwa:<42} | na rok {pln(w['rok']):>8} | WR {w['tr']:5.1%} | TxPD {w['txpd']:4.2f} | PF {w['pf']:4.2f} | "
            f"spadek {w['dd_ch']:5.1f}% | okna+ {sum(x > 0 for x in w['okna'])}/{len(w['okna'])} najg. {pln(min(w['okna'])):>7} | "
            f"polowy {pln(w['p1'])} / {pln(w['p2'])}{dop}")


def ocena(Wd, pred, ss_uni, a0, nazwa_m, progi=PROGI, wfv=True):
    """portfel dla bazy, 48 h i kazdego progu (+ losowe); dobor progu z przeszlosci"""
    zb, pf = Wd["zbuduj"], Wd["portfel"]
    baza = lambda e: e["E0"]; do48 = lambda e: e["fh"] + MAXH
    out = {}
    for u, ss in ss_uni.items():
        out[u] = {"BAZA": pf(zb(baza), ss, a0), "48 h": pf(zb(do48), ss, a0)}
        print(linia(f"[{u[:12]}] BAZA (dzis)", out[u]["BAZA"]), flush=True)
        print(linia(f"[{u[:12]}] wszystko 48 h", out[u]["48 h"]), flush=True)
    for prog in progi:
        f, udz = polityka(Wd, pred, prog)
        N_ = zb(f)
        los = lambda e: (e["fh"] + MAXH if BAZA_H[e["sys"]] < MAXH and rng.random() < udz else e["E0"])
        Ls = [zb(los) for _ in range(3 if SZYBKO else 5)]
        for u, ss in ss_uni.items():
            w = pf(N_, ss, a0); wl = [pf(L_, ss, a0) for L_ in Ls]; out[u][prog] = w
            lr = np.mean([x["rok"] for x in wl]); lo = np.mean([min(x["okna"]) for x in wl])
            print(linia(f"[{u[:12]}] {nazwa_m} > {prog:+.1f}% ({udz:.0%} przedl.)", w,
                        f" | LOSOWO {pln(lr)} najg. {pln(lo)} | model-losowo {pln(w['rok'] - lr)}, lepszy {sum(w['rok'] > x['rok'] for x in wl)}/{len(wl)}"
                        f" | okna lepsze od BAZY {sum(a > b for a, b in zip(w['okna'], out[u]['BAZA']['okna']))}/{len(w['okna'])}"), flush=True)
    if wfv:
        for u in ss_uni:
            opcje = ["BAZA"] + list(progi); M = np.array([out[u][o]["okna"] for o in opcje]); nw = M.shape[1]
            sw, sb, wyb = [], [], []
            for k_ in range(nw):
                hist = list(range(0, k_ - 1))          # bez okna bezposrednio przed (embargo >= 7 dni)
                if len(hist) < 3: continue
                ch = int(np.argmax(M[:, hist].sum(axis=1))); wyb.append(opcje[ch]); sw.append(M[ch, k_]); sb.append(M[0, k_])
            sw, sb = np.array(sw), np.array(sb)
            if len(sw):
                print(f"  >> [{u[:12]}] {nazwa_m}, PROG Z PRZESZLOSCI: {pln(sw.sum())} (okna+ {(sw > 0).sum()}/{len(sw)}, najg. {pln(sw.min())}) | "
                      f"BAZA {pln(sb.sum())} (okna+ {(sb > 0).sum()}/{len(sb)}, najg. {pln(sb.min())}) | lepszy w {(sw > sb).sum()}/{len(sw)} oknach"
                      f" | wybierane {pd.Series([str(x) for x in wyb]).value_counts().to_dict()}", flush=True)
    return out


def main():
    t_ = time.time()
    W98 = swiat("98")
    X = W98["X"]; idx = W98["idx"]
    okna_ms = [(W98["t0"] + a * HMS, W98["t0"] + b * HMS) for a, b in W98["okna"]]
    a0 = W98["okna"][4][0]
    print(f"=== MODEL PRZEDLUZAJACY — ODPORNOSC: 98 monet, {len(W98['POZ'])} pozycji, {len(X)} wierszy, poza proba od "
          f"{idx[a0]:%Y-%m-%d} (czas {time.time() - t_:.0f} s)", flush=True)
    UNI = {"ZBR dzis": ["DEV", "SNP", "FNL"], "ZBR + ONE": ["DEV", "SNP", "FNL", "ONE"]}
    PRED = {}
    for nm in (("obecny", "prosty") if SZYBKO else MODELE):
        print(f"\n--- MODEL {nm.upper()} (98 monet, WFV)", flush=True)
        PRED[nm] = ucz_wfv(X, X, okna_ms, nm)
        ocena(W98, PRED[nm], UNI, a0, nm)

    # --- 3. inne monety: 63 z listy Gate spoza 98, model uczony tylko na 98
    l98 = set(open(os.path.join(TU, "lista98.txt")).read().split())
    obce = set(open(os.path.join(TU, "lista_gate.txt")).read().split()) - l98
    WG = swiat("gate", tylko=obce)
    XG = WG["X"]
    okna_g = [(WG["t0"] + a * HMS, WG["t0"] + b * HMS) for a, b in WG["okna"]]
    ag = WG["okna"][4][0]
    print(f"\n=== INNE MONETY: {len(obce)} spoza 98 (z listy Gate), pozycji {len(WG['POZ'])} ("
          + ", ".join(f"{s} {sum(e['sys'] == s for e in WG['POZ'])}" for s in ("DEV", "SNP", "FNL")) + f"), wierszy {len(XG)}, "
          f"od {WG['idx'][ag]:%Y-%m-%d}; model uczony WYLACZNIE na 98", flush=True)
    for nm in (("obecny",) if SZYBKO else MODELE):
        print(f"\n--- MODEL {nm.upper()} na obcych monetach", flush=True)
        pg = ucz_wfv(X, XG, okna_g, nm)
        T = XG.assign(pred=pg).dropna(subset=["pred"])
        for k in (12, 24):
            t = T[T.k == k]
            if len(t) > 50:
                q = pd.qcut(t.pred.rank(method="first"), 5, labels=False)
                print(f"  punkt {k} h: korelacja rang {t.pred.corr(t.y, method='spearman'):+.3f} | dotrzymanie do 48 h wg piatek prognozy: "
                      + " ".join(f"{v:+5.2f}%" for v in t.groupby(q).y.mean().values), flush=True)
        ocena(WG, pg, {"obce 63": ["DEV", "SNP", "FNL"]}, ag, nm, progi=(0.0, 1.0, 2.0, 3.0))
    print(f"\n(czas {time.time() - t_:.0f} s)")


if __name__ == "__main__":
    main()
