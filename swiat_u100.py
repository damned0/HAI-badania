#!/usr/bin/env python3
"""SWIAT ZBR NA U100 (2026-10-22) — jeden budowniczy dla pomiarow alokacji, wkladu zrodel i bezpiecznikow.

Dokladnie jak wfv_u100.py, uniwersum "zasada U100 na tamten dzien (wiek >= 24, top 100)": DEV 14%/48 h + siatka,
SNP 2,0 rozst./24 h, FNL 10% 5m/12 h, ONE 6%/5 min 1m/12 h, funding za czas trzymania, model C.
Dochodza nogi HYB jak wfv_hyb_czas_portfel (sygnaly_LXCpERH_srednia, limit 1,0 rozst. / 1 h, cel/stop 1,5 rozst. / 6 h,
0,5 jednostki) — tylko w okresie sygnalow 2025-02..2026-08 i tylko na monetach z uniwersum w chwili sygnalu.
Portfel jak wdrozony ZBR 21.10: 4% salda (40 USDT przy 1000), dokladka 2x, max 40, pulap = saldo, krach (rynek 12 h <= -8% ->
24 h bez FNL/ONE), stop dzienny -8%, hamulec 15/25%, blokada hybrydy 30 USDT / x2.
"""
import os, sys, time
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wfv_reguly as R_
z, W, cd, p, m5 = R_.z, R_.W, R_.cd, R_.p, R_.m5
TU = R_.TU; GIELDA = R_.GIELDA; SZYBKO = R_.SZYBKO; HMS = R_.HMS; KOSZT = z.KOSZT
BZ = dict(dzienny=0.08, dd=[(0.15, 0.5), (0.25, 0.25)])
SYS4 = ["DEV", "SNP", "FNL", "ONE"]
KRACH_ZR = ("FNL", "ONE")


def zbuduj(regula=os.environ.get("ZBR_REGULA", "wiek >= 24 m., top 100")):
    t_ = time.time()
    D = pd.read_parquet(os.path.join(TU, f"gb_1h_{GIELDA}.parquet")); D["timestamp"] = pd.to_datetime(D.timestamp)
    os.environ["PROGI"] = "1"; MIES = R_.reguly(D)[regula]
    D = D[D.sym.isin(set().union(*MIES.values()))]
    if SZYBKO: D = D[D.timestamp >= "2025-01-01"]
    D["grana"] = True
    S0 = p.przygotuj(D); kol = sorted(D.sym.unique()); idx = S0["idx"]; n = S0["c"].shape[0]
    P_ = lambda k: D.pivot_table(index="timestamp", columns="sym", values=k).reindex(index=idx, columns=kol).to_numpy()
    S0["h"], S0["v"], S0["cz"] = P_("high"), P_("volume"), P_("close")
    J = {s: j for j, s in enumerate(kol)}; t0 = idx[0].value // 10 ** 6
    mies_h = idx.strftime("%Y-%m")
    M = np.zeros((n, len(kol)), bool)
    for m in np.unique(mies_h):
        rows = np.flatnonzero(mies_h == m); cols = [J[s] for s in MIES.get(m, ()) if s in J]
        if cols: M[np.ix_(rows, cols)] = True
    S = dict(S0); S["FS"] = S0["FS"] & M; S["zyje"] = S0["zyje"] & M; S["kol"] = kol; S["M"] = M
    S["pc"] = pd.DataFrame(np.where(M, S0["ap"], np.nan)).rank(axis=1, pct=True).to_numpy()
    mi = (1 + pd.DataFrame(np.where(M, S0["c"], np.nan)).pct_change(fill_method=None).mean(axis=1)).cumprod().ffill().fillna(1).to_numpy()
    lmi = np.log(mi); sp = np.zeros(n); sp[13:] = np.exp(lmi[12:-1] - lmi[:-13]) - 1          # rynek 12 h, zamkniete swiece przed h
    sp24 = np.zeros(n); sp24[25:] = np.exp(lmi[24:-1] - lmi[:-25]) - 1
    S["mi"], S["sp12"], S["sp24"] = mi, sp, sp24
    F = pd.read_parquet(os.path.join(TU, "gb_funding.parquet")); F = F[(F.gielda == GIELDA) & F.sym.isin(kol)]
    FE = np.zeros((n + 1, len(kol))); hh = ((F.ms.to_numpy() - t0) // HMS).astype(np.int64); ok = (hh >= 0) & (hh < n)
    np.add.at(FE, (hh[ok], F.sym[ok].map(J).to_numpy()), F.rate.to_numpy()[ok])
    FRc = np.vstack([np.zeros((1, len(kol))), np.cumsum(FE[:n], axis=0)])
    fund = lambda j, a, b: (FRc[min(int(np.ceil(b)), n), j] - FRc[max(int(np.floor(a)), 0), j]) * 100
    os.makedirs(f"{m5.SP}/m5", exist_ok=True)
    K3 = np.full(n, 3); Z = cd.zlecenia(S, K3); Zd = cd.zlecenia(S, K3, siatka=True)
    P = (W.nogi_dok(S, Zd, "proc", 0.14, 48, 0.01, "DEV", 50, 100, (25, 50)) +
         W.nogi_dok(S, Z, "atr", 2.0, 24, 0.01, "SNP", 50, 100, (50, 100)))
    FNL_H5 = int(os.environ.get("FNL_H5", "144"))                 # 30.11: trzymanie FNL w swiecach 5m (144 = 12 h, 576 = 48 h)
    P += [e for e in W.nogi_fnl(S, kol, idx, 0.0075, 0.10, FNL_H5) if 0 <= int(e["tz"]) < n and M[int(e["tz"]), e["j"]]]
    ONE_H = int(os.environ.get("ONE_H", "0"))                     # 30.11: >0 = wyjscie ONE po ONE_H godzinach (zamkniecie 1h), zamiast 12 h z m1
    c_, l_ = S["c"], S["l"]
    N1 = pd.read_parquet(os.path.join(TU, f"gb_m1_{GIELDA}.parquet")); N1 = N1[(N1.d == 0.06) & N1.sym.isin(kol)]
    for s_, mw, mx, lim_, r_, m1_ in zip(N1.sym, N1.ms_wej, N1.ms_wyj, N1.lim, N1.r, N1.m1):
        t1 = (mw - t0) / HMS
        if 0 <= int(t1) < n - 13 and M[int(t1), J[s_]]:
            if ONE_H > 0:
                a_ = int(np.ceil(t1)); ex = min(a_ + ONE_H, n - 1); cx = c_[ex, J[s_]]
                if not np.isfinite(cx): continue
                po = l_[a_:ex + 1, J[s_]]; po = po[np.isfinite(po)]
                r_ = (cx / lim_ - 1) * 100 - KOSZT; mx = (ex + 1) * HMS + t0
                m1_ = min(m1_, (po.min() / lim_ - 1) * 100) if len(po) else m1_
            P.append(dict(sys="ONE", j=J[s_], t1=t1, wyj=(mx - t0) / HMS, r1=r_, w1=50.0, t2=None, ce1=lim_, m1=m1_))
    z.PRI["ONE"] = 6
    # HYB (wfv_hyb_czas_portfel, wariant cel/stop jak live)
    c, h, l = S["c"], S["h"], S["l"]
    ro_ = pd.DataFrame(h - l).rolling(14, min_periods=10).mean().to_numpy()
    B = pd.read_parquet(os.path.join(TU, "sygnaly_LXCpERH_srednia.parquet")); ti = idx.get_indexer(pd.to_datetime(B._t))
    HYB = []
    for s, t in zip(B.symbol, ti):
        j = J.get(s)
        if j is None or t < 15 or t + 26 >= n or not M[t, j]: continue
        e_, ro = c[t, j], ro_[t, j]
        if not (np.isfinite(e_) and np.isfinite(ro) and ro > 0): continue
        lim = e_ - ro; o_ = max(0.0005, 0.01 * (ro / e_) / 0.16)
        if not (l[t + 1, j] <= lim * (1 - o_)): continue
        f = t + 1; tp, sl = lim + 1.5 * ro, lim - 1.5 * ro; wy, kk = None, 0
        if l[f, j] <= sl: wy = sl
        else:
            for kk in range(1, 7):
                if l[f + kk, j] <= sl: wy = sl; break
                if h[f + kk, j] >= tp: wy = tp; break
        if wy is None: wy = c[f + 6, j]; kk = 6
        if not np.isfinite(wy): continue
        HYB.append(dict(sys="HYB", j=j, t1=f + 0.5, wyj=f + kk + 1.0, r1=(wy / lim - 1) * 100 - KOSZT, ce1=lim, w1=25.0, t2=None,
                        m1=(sl / lim - 1) * 100))
    P += HYB
    for e in P:
        e["r1"] -= fund(e["j"], e["t1"], e["wyj"])
        if e.get("t2") is not None: e["r2"] -= fund(e["j"], e["t2"], e["wyj"])
    od = 320 if not SZYBKO else 30
    if os.environ.get("OCENA_OD"): od = max(od, int(idx.searchsorted(pd.Timestamp(os.environ["OCENA_OD"]))))   # 24.10 zestaw 2020-22
    P = [e for e in P if e["t1"] >= od]
    for i, e in enumerate(P): e["i"] = i
    pol = int(idx.searchsorted(pd.Timestamp("2024-11-15")))
    dl = 45 * 24; okna = [(od + i * dl, min(od + (i + 1) * dl, n)) for i in range((n - od) // dl)]
    hy = [e["t1"] for e in P if e["sys"] == "HYB"]
    hyb_ok = (int(min(hy)), int(max(hy)) + 1) if hy else (od, n)
    bl = pd.Series((sp <= -0.08).astype(float)).rolling(24, min_periods=1).max().to_numpy() > 0
    hh_ = lambda x: min(max(int(x), 0), n - 1)
    # 30.11 KONTEKST: BTC 10-40% pod szczytem (rekord od 2021: 69 000) i nizej niz 30 dni temu -> stawka x KONTEKST (pusty = wylaczone).
    # Tylko zamkniete swiece przed godzina wejscia.
    KTX = os.environ.get("KONTEKST", "")
    zly = np.zeros(n, bool)
    if KTX != "" and "BTC" in J:
        b_ = pd.Series(S0["cz"][:, J["BTC"]]).ffill().to_numpy()
        szczyt = np.maximum.accumulate(np.where(np.isfinite(b_), b_, 0)); szczyt = np.maximum(szczyt, 69000.0)
        dd_ = b_ / szczyt - 1; r30 = np.full(n, np.nan); r30[720:] = b_[720:] / b_[:-720] - 1
        z0 = (dd_ > -0.40) & (dd_ <= -0.10) & (r30 < 0); zly[1:] = z0[:-1]
        print(f"  KONTEKST x{KTX}: zla strefa {zly[320:].mean():.1%} godzin", flush=True)
    kmn = float(KTX) if KTX != "" else 1.0
    krach = lambda e, czas: 0.0 if (bl[hh_(czas)] and e["sys"] in KRACH_ZR) else (kmn if zly[hh_(czas)] and e["sys"] in SYS4 + ["HYB"] else 1.0)
    print(f"=== SWIAT U100 (zasada na tamten dzien): gielda {GIELDA.upper()}, {idx[od]:%Y-%m-%d}..{idx[-1]:%Y-%m-%d}, "
          f"nog " + ", ".join(f"{s} {sum(e['sys'] == s for e in P)}" for s in SYS4 + ["HYB"]) +
          f"; okres HYB {idx[hyb_ok[0]]:%Y-%m-%d}..{idx[min(hyb_ok[1], n - 1)]:%Y-%m-%d} (czas {time.time() - t_:.0f} s)", flush=True)
    return dict(P=P, S=S, idx=idx, n=n, od=od, Z_snp=Z, Zd=Zd, fund=fund, kol=kol, M=M, okna=okna, pol=pol, krach=krach, blok=bl, hyb_ok=hyb_ok, t_=t_)


def graj(Wd, P, ss, od=None, do_=None, **kw):
    """portfel jak wdrozony ZBR; kw nadpisuje (mnoz_t, dozwol, wolne, odrz, max_poz, pulap_mn ...). Dodaje okna/polowy/sr. na tx."""
    S, idx, n = Wd["S"], Wd["idx"], Wd["n"]
    od = Wd["od"] if od is None else od; do_ = n if do_ is None else do_
    a = dict(max_poz=40, bezp=BZ, pulap_saldo=True, mnoz_t=Wd["krach"], hyb_blok=(30, 2) if "HYB" in ss else None)
    proc = kw.pop("proc", 4.0); rosnie = kw.pop("rosnie", False); a.update(kw)
    w = z.graj(P, S, idx, ss, 1000, proc, 1, rosnie, od, do_, **a)
    tx = pd.DataFrame(w["tx"], columns=["pl", "sys", "pnl"])
    ok = [(x, y) for x, y in Wd["okna"] if x >= od and y <= do_ + 24]
    o = [tx[(tx.pl >= x) & (tx.pl < y)].pnl.sum() for x, y in ok]
    w["najg"] = min(o) / 10 if o else 0.0
    w["o12"] = (sum(x > 0 for x in o[-12:]), len(o[-12:]), sum(o[-12:]) / 10)
    pm = Wd["pol"] if od < Wd["pol"] < do_ else (od + do_) // 2
    w["pol"] = (tx[tx.pl < pm].pnl.sum() / 10, tx[tx.pl >= pm].pnl.sum() / 10)
    w["sr_tx"] = tx.pnl.mean() if len(tx) else 0.0
    w["ntx"] = len(tx); w["txdf"] = tx
    return w


NAGL = "rocznie % | WR | TxPD | PF | spadek % | najg. 45 d % | 12 okien 45 d na plus / suma % | polowy % | sr. USDT/tx"


def linia(w):
    return (f"{w['cagr']:+6.1f} | {w['tr']:5.1%} | {w['txpd']:4.2f} | {w['pf']:4.2f} | {w['dd_ch']:6.1f} | {w['najg']:+6.1f} | "
            f"{w['o12'][0]:2d}/{w['o12'][1]} {w['o12'][2]:+6.0f} | {w['pol'][0]:+5.0f} / {w['pol'][1]:+5.0f} | {w['sr_tx']:+5.2f}")
