#!/usr/bin/env python3
"""ZASADY WYBORU MONET "NA TAMTEN DZIEN" (2026-10-20, "No te filtry z zasadami są ciekawe").

Po wfv_gb.py: na uniwersach top N wg obrotu z poprzedniego miesiaca ZBR daje +1..4k zamiast +8..10k na dzisiejszej liscie 98.
Podejrzenie: top wg obrotu z jednego miesiaca lapie monety "gorace" (po pompie, swieze notowania), ktore po zjezdzie spadaja dalej.
Tu kilka zasad wyboru — kazda dla miesiaca m patrzy WYLACZNIE na dane do konca miesiaca m-1:
  obrot 1 mies.        top N wg obrotu z m-1 (jak wfv_gb — punkt odniesienia)
  obrot mediana 6 m.   top N wg mediany miesiecznego obrotu z m-6..m-1 (plynnosc stala, nie chwilowa)
  wiek >= 12 / 24 m.   tylko monety notowane na Binance futures co najmniej 12 / 24 miesiace, potem top N wg obrotu z m-1
  bez skoku obrotu     obrot m-1 <= 2 x mediana m-6..m-2, potem top N wg obrotu z m-1
  bez pompy            zmiana ceny z 3 miesiecy (koniec m-4 -> koniec m-1) <= +100%, potem top N wg obrotu z m-1
  laczona              wiek >= 12 + bez pompy + top N wg mediany 6 m.
PROGI=1 (20.10, "Sprawdź te progi"): zamiast zasad siatka wiek {0,12,18,24,30,36} m. x top {100,150,200} — czy 24 m. to nie przypadkowy szczyt.
Pula: monety notowane na obu gieldach (>= 600 h swiec w m-1 na kazdej). Te same systemy, portfel, koszty i funding co wfv_gb.
Uwaga na wielokrotne testowanie: wariantow jest ~14 — liczy sie ZGODNY wzor (obie gieldy, obie polowy, ostatnie 12 okien),
nie najwyzsza liczba.
"""
import os, sys, time
import numpy as np, pandas as pd
os.environ.setdefault("TYLKO_P5", "1")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import zbr_portfel as z
import zbr_wfv_doktryn as W
import mala_skala_5m as m5
cd = z.cd; p = cd.p
TU = os.path.dirname(os.path.abspath(__file__))
KOSZT, HMS = z.KOSZT, z.HMS
GIELDA = os.environ.get("GIELDA", "binance")
SZYBKO = os.environ.get("SZYBKO") == "1"
BZ = dict(dzienny=0.08, dd=[(0.15, 0.5), (0.25, 0.25)])
pln = lambda x: f"{x * 10:+,.0f}".replace(",", " ")
mies_prz = lambda m, k: (pd.Period(m, "M") - k).strftime("%Y-%m")


def reguly(D):
    L = pd.read_csv(os.path.join(TU, "gb_lista.csv")); pierwszy = dict(zip(L.sym, L.pierwszy))
    vb = pd.read_parquet(os.path.join(TU, "gb_wolumen_binance.parquet")); vg = pd.read_parquet(os.path.join(TU, "gb_wolumen_gate.parquet"))
    v = vb.merge(vg, on=["sym", "m"], how="inner", suffixes=("_b", "_g"))
    v = v[(v.godzin_b >= 600) & (v.godzin_g >= 600)].copy()
    ok = np.isfinite(v.qvol_g) & (v.qvol_g > 0)
    ratio = (v[ok].qvol_g / v[ok].qvol_b).groupby(v[ok].m).median()
    v["obrot"] = np.where(ok, np.minimum(v.qvol_b, v.qvol_g), v.qvol_b * v.m.map(ratio).fillna(0.1))
    OB = v.pivot(index="m", columns="sym", values="obrot").sort_index()          # obrot miesieczny (NaN = poza pula)
    MED6 = OB.rolling(6, min_periods=3).median()
    MED5p = OB.shift(1).rolling(5, min_periods=3).median()                        # m-6..m-2 wzgledem m-1
    KC = D.assign(m=D.timestamp.dt.strftime("%Y-%m")).groupby(["m", "sym"]).close.last().unstack().reindex(OB.index)
    ZM3 = KC / KC.shift(3) - 1
    out = {}
    for m_prev in OB.index:
        m = (pd.Period(m_prev, "M") + 1).strftime("%Y-%m")
        ob = OB.loc[m_prev].dropna()
        if ob.empty: continue
        wiek = pd.Series({s: (pd.Period(m, "M") - pd.Period(pierwszy.get(s, m), "M")).n for s in ob.index})
        med6 = MED6.loc[m_prev].reindex(ob.index); skok = (ob <= 2 * MED5p.loc[m_prev].reindex(ob.index)).fillna(False)
        pompa = (ZM3.loc[m_prev].reindex(ob.index) <= 1.0).fillna(True)
        if os.environ.get("LISTA_STALA"):              # 27.11 "top 100 CoinGecko bez stable, tylko Gate": stala lista (kto ma dane w danym miesiacu)
            out.setdefault("lista stala", {})[m] = set(ob.index) & set(os.environ["LISTA_STALA"].split(","))
        if os.environ.get("PROGI") == "3":           # 20.10 "zostac przy 98 z nizszym prio na mniej stabilne": top 150 + kto mlody
            out.setdefault("top 150 (wszystkie)", {})[m] = set(ob.nlargest(150).index)
            out.setdefault("_mlode", {})[m] = set(ob.nlargest(150).index) & set(wiek[wiek < 24].index)
            continue
        if os.environ.get("PROGI") == "2":           # 20.10 "jak wtedy TxPD i WR PF wyglada": tylko wybrany wariant + bez zasady
            for wk in (0, 24):
                out.setdefault(f"wiek >= {wk:2d} m., top 150", {})[m] = set(ob[wiek >= wk].nlargest(150).index)
            continue
        if os.environ.get("PROGI") == "1":           # 20.10 "Sprawdź te progi": siatka wiek x liczba monet
            for wk in (0, 12, 18, 24, 30, 36):
                for N in (100, 150, 200):
                    out.setdefault(f"wiek >= {wk:2d} m., top {N}", {})[m] = set(ob[wiek >= wk].nlargest(N).index)
            continue
        for N in (75, 150):
            out.setdefault(f"obrot 1 mies., top {N}", {})[m] = set(ob.nlargest(N).index)
            out.setdefault(f"obrot mediana 6 m., top {N}", {})[m] = set(med6.dropna().nlargest(N).index)
            out.setdefault(f"wiek >= 12 m., top {N}", {})[m] = set(ob[wiek >= 12].nlargest(N).index)
            out.setdefault(f"wiek >= 24 m., top {N}", {})[m] = set(ob[wiek >= 24].nlargest(N).index)
            out.setdefault(f"bez skoku obrotu, top {N}", {})[m] = set(ob[skok].nlargest(N).index)
            out.setdefault(f"bez pompy, top {N}", {})[m] = set(ob[pompa].nlargest(N).index)
            out.setdefault(f"laczona, top {N}", {})[m] = set(med6[(wiek >= 12) & pompa].dropna().nlargest(N).index)
    return out


def main():
    t_ = time.time()
    D = pd.read_parquet(os.path.join(TU, f"gb_1h_{GIELDA}.parquet")); D["timestamp"] = pd.to_datetime(D.timestamp)
    R = reguly(D)
    wsz = set().union(*[set().union(*r.values()) for r in R.values()])
    l98 = set(open(os.path.join(TU, "lista98.txt")).read().split())
    D = D[D.sym.isin(wsz | l98)]
    if SZYBKO: D = D[D.timestamp >= "2025-06-01"]
    D["grana"] = True
    S0 = p.przygotuj(D); kol = sorted(D.sym.unique()); idx = S0["idx"]; n = S0["c"].shape[0]
    P_ = lambda k: D.pivot_table(index="timestamp", columns="sym", values=k).reindex(index=idx, columns=kol).to_numpy()
    S0["h"], S0["v"], S0["cz"] = P_("high"), P_("volume"), P_("close")
    J = {s: j for j, s in enumerate(kol)}; t0 = idx[0].value // 10 ** 6
    print(f"=== ZASADY WYBORU MONET: gielda {GIELDA.upper()}, {idx[0]:%Y-%m-%d}..{idx[-1]:%Y-%m-%d}, monet w danych {len(kol)} "
          f"(czas {time.time() - t_:.0f} s)", flush=True)
    F = pd.read_parquet(os.path.join(TU, "gb_funding.parquet")); F = F[(F.gielda == GIELDA) & F.sym.isin(kol)]
    FE = np.zeros((n + 1, len(kol))); hh = ((F.ms.to_numpy() - t0) // HMS).astype(np.int64); ok = (hh >= 0) & (hh < n)
    np.add.at(FE, (hh[ok], F.sym[ok].map(J).to_numpy()), F.rate.to_numpy()[ok])
    FRc = np.vstack([np.zeros((1, len(kol))), np.cumsum(FE[:n], axis=0)])
    fund = lambda j, a, b: (FRc[min(int(np.ceil(b)), n), j] - FRc[max(int(np.floor(a)), 0), j]) * 100
    os.makedirs(f"{m5.SP}/m5", exist_ok=True)
    FN = W.nogi_fnl(S0, kol, idx, 0.0075, 0.10, 144)
    N1 = pd.read_parquet(os.path.join(TU, f"gb_m1_{GIELDA}.parquet")); N1 = N1[(N1.d == 0.06) & N1.sym.isin(kol)]
    ONE = [dict(sys="ONE", j=J[s_], t1=(mw - t0) / HMS, wyj=(mx - t0) / HMS, r1=r_, w1=50.0, t2=None, ce1=lim_, m1=m1_)
          for s_, mw, mx, lim_, r_, m1_ in zip(N1.sym, N1.ms_wej, N1.ms_wyj, N1.lim, N1.r, N1.m1)]
    ONE = [e for e in ONE if 0 <= int(e["t1"]) < n - 13]
    z.PRI["ONE"] = 6
    mies_h = idx.strftime("%Y-%m"); od = 320 if not SZYBKO else 30
    pol = int(idx.searchsorted(pd.Timestamp("2024-11-15")))
    dl = 45 * 24; okna = [(od + i * dl, min(od + (i + 1) * dl, n)) for i in range((n - od) // dl)]
    dni = (idx[-1] - idx[od]).days
    print("  zasada                          | monet naraz | wejscie srednio DEV / SNP / FNL / ONE | ZBR dzis: na rok, WR, spadek, 12x45 okna+ suma | "
          "ZBR+ONE: na rok, WR, TxPD, spadek, 12x45 okna+ suma, polowy | sam SNP na rok", flush=True)
    MLODE = R.pop("_mlode", None)
    WAR = [("lista 98 z dzis (odniesienie)", None)] + list(R.items())
    if MLODE is not None:
        # warianty: mlode (< 24 mies.) z mniejsza stawka / tylko przy wolnych miejscach / wcale
        base = R["top 150 (wszystkie)"]
        WAR = [("lista 98 z dzis (odniesienie)", None), ("top 150, mlode normalnie", base)]
        for nz in ("mlode stawka x0,5", "mlode stawka x0,25", "mlode tylko gdy >= 10 wolnych miejsc", "mlode tylko gdy >= 15 wolnych miejsc"):
            WAR.append((nz, base))
        WAR.append(("mlode WYLACZONE (wiek >= 24)", {m: base[m] - MLODE.get(m, set()) for m in base}))
    for nazwa, MIES in WAR:
        if MIES is None: M = np.zeros((n, len(kol)), bool); M[:, [J[s] for s in l98 if s in J]] = True
        else:
            M = np.zeros((n, len(kol)), bool)
            for m in np.unique(mies_h):
                rows = np.flatnonzero(mies_h == m); cols = [J[s] for s in MIES.get(m, ()) if s in J]
                if cols: M[np.ix_(rows, cols)] = True
        S = dict(S0); S["FS"] = S0["FS"] & M; S["zyje"] = S0["zyje"] & M
        S["pc"] = pd.DataFrame(np.where(M, S0["ap"], np.nan)).rank(axis=1, pct=True).to_numpy()
        K3 = np.full(n, 3); Z = cd.zlecenia(S, K3); Zd = cd.zlecenia(S, K3, siatka=True)
        P = (W.nogi_dok(S, Zd, "proc", 0.14, 48, 0.01, "DEV", 50, 100, (25, 50)) +
             W.nogi_dok(S, Z, "atr", 2.0, 24, 0.01, "SNP", 50, 100, (50, 100)))
        P += [dict(e) for e in FN if 0 <= int(e["tz"]) < n and M[int(e["tz"]), e["j"]]]
        P += [dict(e) for e in ONE if M[int(e["t1"]), e["j"]]]
        for e in P:
            if e["sys"] != "ONE": e["r1"] -= fund(e["j"], e["t1"], e["wyj"])
            else: e["r1"] -= fund(e["j"], e["t1"], e["wyj"])
            if e.get("t2") is not None: e["r2"] -= fund(e["j"], e["t2"], e["wyj"])
        P = [e for e in P if e["t1"] >= od]
        dozw = None
        if MLODE is not None and nazwa.startswith("mlode") and "WYLACZ" not in nazwa:
            ml = lambda e: kol[e["j"]] in MLODE.get(mies_h[min(int(e["t1"]), n - 1)], ())
            if "stawka" in nazwa:
                x = 0.5 if "0,5" in nazwa else 0.25
                for e in P:
                    if ml(e):
                        e["w1"] *= x
                        if e.get("w2") is not None: e["w2"] *= x
            else:
                wolne = 10 if ">= 10" in nazwa else 15
                dozw = lambda e, czas, n_otw: (not ml(e)) or (20 - n_otw >= wolne)
        sr = {s: np.mean([e["r1"] for e in P if e["sys"] == s]) if any(e["sys"] == s for e in P) else np.nan for s in ("DEV", "SNP", "FNL", "ONE")}
        def gr(ss):
            w = z.graj(P, S, idx, ss, 1000, 5.0, 1, False, od, None, max_poz=20, bezp=BZ, dozwol=dozw)
            tx = pd.DataFrame(w["tx"], columns=["pl", "sys", "pnl"])
            ok_ = [tx[(tx.pl >= a) & (tx.pl < b)].pnl.sum() for a, b in okna][-12:]
            w["o12"] = (sum(x > 0 for x in ok_), sum(ok_)); w["pol"] = (tx[tx.pl < pol].pnl.sum(), tx[tx.pl >= pol].pnl.sum())
            return w
        a, b, c_ = gr(["DEV", "SNP", "FNL"]), gr(["DEV", "SNP", "FNL", "ONE"]), gr(["SNP"])
        print(f"  {nazwa:<31} | {M.sum(axis=1)[od:].mean():5.0f}       | {sr['DEV']:+5.2f} / {sr['SNP']:+5.2f} / {sr['FNL']:+5.2f} / {sr['ONE']:+5.2f}% | "
              f"{pln(a['rok']):>7} {a['tr']:5.1%} TxPD {a['txpd']:4.2f} PF {a['pf']:4.2f} {a['dd_ch']:6.1f}% {a['o12'][0]:2d}/12 {pln(a['o12'][1]):>7} | "
              f"{pln(b['rok']):>7} {b['tr']:5.1%} {b['txpd']:4.2f} PF {b['pf']:4.2f} {b['dd_ch']:6.1f}% {b['o12'][0]:2d}/12 {pln(b['o12'][1]):>7} {pln(b['pol'][0])}/{pln(b['pol'][1])} | "
              f"{pln(c_['rok']):>7} WR {c_['tr']:5.1%} TxPD {c_['txpd']:4.2f} PF {c_['pf']:4.2f}", flush=True)
    print(f"(czas {time.time() - t_:.0f} s)")


if __name__ == "__main__":
    main()
