#!/usr/bin/env python3
"""BRAMKA NA DOKLADKE (2026-10-20, "czy ZBR drabinkuje? ... pewność/filtr/bramka do dokładki" -> "Puść pomiar").

Uniwersum uczciwe (jak wdrozone 20.10 na ZBR): co miesiac top 150 wg obrotu z poprzedniego miesiaca, tylko monety z kontraktem
>= 24 mies., notowane na obu gieldach (wfv_reguly.reguly). Systemy, portfel ZBR 20 x 5%, koszty, funding jak wfv_reguly.
Dokladka (noga 2) jest tylko w DEV (21%, 100 USDT) i SNP (3,0 rozstepu, 100 USDT). Warianty dla NOGI 2 (noga 1 bez zmian):
  dzis 2x | bez dokladki | dokladka 1x
  bramki (ustalone PRZED pomiarem; decyzja z danych do zamkniecia godziny PRZED wypelnieniem nogi 2):
    rynek nie w panice   indeks rynku 24 h >= -4%          |  tylko w panice   < -4%
    szybka               noga 2 wypelniona <= 3 h po nodze 1 |  wolna            > 3 h
    moneta z rynkiem     zmiana monety 24 h - zmiana rynku 24 h >= -10 pkt  |  moneta sama  < -10 pkt
  KONTROLA kazdej bramki: losowe odrzucenie tylu samo dokladek (5 losowan).
"""
import os, sys, time
import numpy as np, pandas as pd
os.environ.setdefault("TYLKO_P5", "1")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import zbr_portfel as z
import zbr_wfv_doktryn as W
import mala_skala_5m as m5
import wfv_reguly as R_
cd = z.cd; p = cd.p
TU = os.path.dirname(os.path.abspath(__file__))
KOSZT, HMS = z.KOSZT, z.HMS
GIELDA = os.environ.get("GIELDA", "binance")
SZYBKO = os.environ.get("SZYBKO") == "1"
BZ = dict(dzienny=0.08, dd=[(0.15, 0.5), (0.25, 0.25)])
pln = lambda x: f"{x * 10:+,.0f}".replace(",", " ")
rng = np.random.default_rng(9)


def swiat():
    """wejscia ZBR (DEV, SNP, FNL, ONE) z fundingiem na uniwersum wiek >= 24 m. top 150; zwraca P, S, idx, n, od, okna, pol"""
    t_ = time.time()
    D = pd.read_parquet(os.path.join(TU, f"gb_1h_{GIELDA}.parquet")); D["timestamp"] = pd.to_datetime(D.timestamp)
    os.environ["PROGI"] = "1"
    MIES = R_.reguly(D)[f"wiek >= 24 m., top {os.environ.get('UNI_N', '150')}"]   # UNI_N=100: U100 (21.10)
    D = D[D.sym.isin(set().union(*MIES.values()))]
    if SZYBKO: D = D[D.timestamp >= "2025-06-01"]
    D["grana"] = True
    S = p.przygotuj(D); kol = sorted(D.sym.unique()); idx = S["idx"]; n = S["c"].shape[0]
    S["kol"] = kol
    P_ = lambda k: D.pivot_table(index="timestamp", columns="sym", values=k).reindex(index=idx, columns=kol).to_numpy()
    S["h"], S["v"], S["cz"] = P_("high"), P_("volume"), P_("close")
    J = {s: j for j, s in enumerate(kol)}; t0 = idx[0].value // 10 ** 6
    mies_h = idx.strftime("%Y-%m")
    M = np.zeros((n, len(kol)), bool)
    for m in np.unique(mies_h):
        rows = np.flatnonzero(mies_h == m); cols = [J[s] for s in MIES.get(m, ()) if s in J]
        if cols: M[np.ix_(rows, cols)] = True
    S["FS"] = S["FS"] & M; S["zyje"] = S["zyje"] & M
    S["pc"] = pd.DataFrame(np.where(M, S["ap"], np.nan)).rank(axis=1, pct=True).to_numpy()
    F = pd.read_parquet(os.path.join(TU, "gb_funding.parquet")); F = F[(F.gielda == GIELDA) & F.sym.isin(kol)]
    FE = np.zeros((n + 1, len(kol))); hh = ((F.ms.to_numpy() - t0) // HMS).astype(np.int64); ok = (hh >= 0) & (hh < n)
    np.add.at(FE, (hh[ok], F.sym[ok].map(J).to_numpy()), F.rate.to_numpy()[ok])
    FRc = np.vstack([np.zeros((1, len(kol))), np.cumsum(FE[:n], axis=0)])
    fund = lambda j, a, b: (FRc[min(int(np.ceil(b)), n), j] - FRc[max(int(np.floor(a)), 0), j]) * 100
    K3 = np.full(n, 3); Z = cd.zlecenia(S, K3); Zd = cd.zlecenia(S, K3, siatka=True)
    P = (W.nogi_dok(S, Zd, "proc", 0.14, 48, 0.01, "DEV", 50, 100, (25, 50)) +
         W.nogi_dok(S, Z, "atr", 2.0, 24, 0.01, "SNP", 50, 100, (50, 100)))
    os.makedirs(f"{m5.SP}/m5", exist_ok=True)
    P += [e for e in W.nogi_fnl(S, kol, idx, 0.0075, 0.10, 144) if 0 <= int(e["tz"]) < n and M[int(e["tz"]), e["j"]]]
    N1 = pd.read_parquet(os.path.join(TU, f"gb_m1_{GIELDA}.parquet")); N1 = N1[(N1.d == 0.06) & N1.sym.isin(kol)]
    for s_, mw, mx, lim_, r_, m1_ in zip(N1.sym, N1.ms_wej, N1.ms_wyj, N1.lim, N1.r, N1.m1):
        t1 = (mw - t0) / HMS
        if 0 <= int(t1) < n - 13 and M[int(t1), J[s_]]:
            P.append(dict(sys="ONE", j=J[s_], t1=t1, wyj=(mx - t0) / HMS, r1=r_, w1=50.0, t2=None, ce1=lim_, m1=m1_))
    z.PRI["ONE"] = 6
    for e in P:
        e["r1"] -= fund(e["j"], e["t1"], e["wyj"])
        if e.get("t2") is not None: e["r2"] -= fund(e["j"], e["t2"], e["wyj"])
    od = 320 if not SZYBKO else 30
    P = [e for e in P if e["t1"] >= od]
    pol = int(idx.searchsorted(pd.Timestamp("2024-11-15")))
    dl = 45 * 24; okna = [(od + i * dl, min(od + (i + 1) * dl, n)) for i in range((n - od) // dl)]
    return P, S, idx, n, od, okna, pol, t_


def main():
    P, S, idx, n, od, okna, pol, t_ = swiat()
    # stan w chwili decyzji o nodze 2 (zamkniecie godziny przed jej wypelnieniem)
    c = S["c"]; sp = S["sp"]
    for e in P:
        if e.get("t2") is None: continue
        h2 = int(e["t2"]) - 1; j = e["j"]
        e["ryn24"] = sp[h2] if 0 <= h2 < n else np.nan
        e["mon24"] = (c[h2, j] / c[h2 - 24, j] - 1) * 100 if h2 >= 24 and np.isfinite(c[h2 - 24, j]) else np.nan
        e["po_h"] = e["t2"] - e["t1"]
    z2 = [e for e in P if e.get("t2") is not None]
    print(f"=== BRAMKA NA DOKLADKE: gielda {GIELDA.upper()}, wiek >= 24 m. top 150, {idx[od]:%Y-%m-%d}..{idx[-1]:%Y-%m-%d}, "
          f"pozycji z dokladka {len(z2)} (DEV {sum(e['sys'] == 'DEV' for e in z2)}, SNP {sum(e['sys'] == 'SNP' for e in z2)}), "
          f"sr. noga 2 {np.mean([e['r2'] for e in z2]):+.2f}% (czas {time.time() - t_:.0f} s)", flush=True)

    def portfel(Pw):
        w = z.graj(Pw, S, idx, ["DEV", "SNP", "FNL", "ONE"], 1000, 5.0, 1, False, od, None, max_poz=20, bezp=BZ)
        tx = pd.DataFrame(w["tx"], columns=["pl", "sys", "pnl"])
        o = [tx[(tx.pl >= a) & (tx.pl < b)].pnl.sum() for a, b in okna]
        w["o12"] = (sum(x > 0 for x in o[-12:]), sum(o[-12:])); w["najg"] = min(o)
        w["pol"] = (tx[tx.pl < pol].pnl.sum(), tx[tx.pl >= pol].pnl.sum())
        return w

    def wariant(zostaw=None, mn=1.0):
        out = []
        for e in P:
            e2 = dict(e)
            if e.get("t2") is not None:
                if zostaw is not None and not zostaw(e): e2["t2"] = None
                else: e2["w2"] = e["w2"] * mn
            out.append(e2)
        return out

    def linia(nazwa, w, dop=""):
        print(f"  {nazwa:<34} | na rok {pln(w['rok']):>7} | WR {w['tr']:5.1%} | TxPD {w['txpd']:4.2f} | PF {w['pf']:4.2f} | spadek {w['dd_ch']:6.1f}% | "
              f"10 najg. dni {pln(w['g10']):>7} | najg. okno {pln(w['najg']):>7} | 12x45 okna+ {w['o12'][0]}/12 suma {pln(w['o12'][1]):>7} | "
              f"polowy {pln(w['pol'][0])} / {pln(w['pol'][1])}{dop}", flush=True)

    baza = portfel(wariant())
    linia("dzis: dokladka 2x zawsze", baza)
    linia("bez dokladki", portfel(wariant(lambda e: False)))
    linia("dokladka 1x (polowa)", portfel(wariant(mn=0.5)))
    BR = {"rynek nie w panice (>= -4%)": lambda e: not (e["ryn24"] < -4),
          "tylko w panice (< -4%)": lambda e: e["ryn24"] < -4,
          "szybka (<= 3 h po nodze 1)": lambda e: e["po_h"] <= 3,
          "wolna (> 3 h po nodze 1)": lambda e: e["po_h"] > 3,
          "moneta z rynkiem (>= -10 pkt)": lambda e: not (e["mon24"] - e["ryn24"] < -10),
          "moneta sama (< -10 pkt)": lambda e: e["mon24"] - e["ryn24"] < -10}
    for nz, f in BR.items():
        zost = [bool(f(e)) for e in z2]; udz = np.mean(zost)
        sr_z = np.mean([e["r2"] for e, k in zip(z2, zost) if k]) if any(zost) else np.nan
        sr_o = np.mean([e["r2"] for e, k in zip(z2, zost) if not k]) if not all(zost) else np.nan
        w = portfel(wariant(f))
        wl = [portfel(wariant(lambda e, u=udz: rng.random() < u)) for _ in range(3 if SZYBKO else 5)]
        lr = np.mean([x["rok"] for x in wl])
        linia(nz, w, f" | zostaje {udz:.0%} dokladek (noga 2 sr. {sr_z:+.2f}% vs odrzucone {sr_o:+.2f}%) | LOSOWO {pln(lr)}, "
                     f"bramka lepsza {sum(w['rok'] > x['rok'] for x in wl)}/{len(wl)}, vs dzis {pln(w['rok'] - baza['rok'])}")
    print(f"(czas {time.time() - t_:.0f} s)")


if __name__ == "__main__":
    main()
