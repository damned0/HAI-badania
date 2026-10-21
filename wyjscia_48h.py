#!/usr/bin/env python3
"""MECHANIZMY WYJSC DO 48 h (2026-10-20, "rsi powyzej coś tam, pozycja w plusie trzymamy jeszcze godzinę i tak maksymalnie
do 48h ... skan co godzinę ... system antyobsunięciowy" -> "Ok mierzmy").

Wejscia jak w ZBR (model C): DEV 14% / 48 h (siatka, dokladka 21%), SNP 2,0 rozstepu / 24 h (dokladka 3,0), FNL 10% pod
swieca 5m / 12 h, ONE = limit 1m 6% pod max zamkniecia z 5 min / 12 h (nogi_1m.parquet). Mechanizm zmienia TYLKO wyjscie.
Siatka godzinowa: decyzja na zamknieciu godziny, wyjscie po tym zamknieciu (bez zagladania w przyszlosc). Czas bazowy
liczony od godziny wypelnienia (FNL/ONE przyblizone do pelnej godziny — tak samo dla bazy i wariantow). Twarda granica 48 h.
Funding prawdziwy (za czas trzymania kazdej czesci), koszt 0,0885% na wejscie+wyjscie.
Warianty:
  czasy     wszystko 48 h, baza x2, 1/3 baza + 1/3 24 h + 1/3 48 h, 1/2 baza + 1/2 48 h
  TP czesc  czesc pozycji na +X% (dotkniecie high w czasie bazowym), reszta po bazie albo po 48 h
  skan      od czasu bazowego co godzine: warunek spelniony -> +1 h, nie -> zamknij (do 48 h)
            KONTROLA: to samo przedluzanie losowo z ta sama czestoscia co regula (5 losowan)
  sila      od wypelnienia co godzine: na plusie i RSI > 70 -> zamknij (najpozniej baza)
  czerwony guzik  stop awaryjny -X% od ceny 1. nogi (wyjscie po cenie stopu - 0,5% poslizgu)
Ocena: kazde wejscie osobno (wynik, WR, polowy, lata) + portfel ZBR 20 x 5% z bezpiecznikami (dzienny -8%, hamulec
15/25%), bez strefy 8%: wynik, WR, TxPD, PF, spadek, okna 45 dni, polowy; dobor wariantu z przeszlosci (WFV, embargo 7 dni).
Czesci pozycji trzymaja miejsce do ostatniego wyjscia (ostroznie). Wynik w PLN przy 10 000.
"""
import os, sys, time
import numpy as np, pandas as pd
os.environ.setdefault("TYLKO_P5", "1")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import zbr_portfel as z
import zbr_wfv_doktryn as W
cd = z.cd
TU = os.path.dirname(os.path.abspath(__file__))
KOSZT, HMS = z.KOSZT, z.HMS
SZYBKO = os.environ.get("SZYBKO") == "1"
MAXH = 48
BAZA_H = {"DEV": 48, "SNP": 24, "FNL": 12, "ONE": 12}
BZ = dict(dzienny=0.08, dd=[(0.15, 0.5), (0.25, 0.25)])
POSLIZG = 0.5
pln = lambda x: f"{x * 10:+,.0f}".replace(",", " ")


def main():
    t_ = time.time()
    D, S, kol, idx = cd.wczytaj("98"); n = S["c"].shape[0]; K3 = np.full(n, 3)
    c, l, h = S["c"], S["l"], S["h"]
    od = 320 if not SZYBKO else n - 24 * 150
    t0 = idx[0].value // 10 ** 6
    # --- wskazniki godzinowe (tylko z przeszlosci danej godziny)
    C = pd.DataFrame(c).ffill()
    dlt = C.diff(); up = dlt.clip(lower=0).ewm(alpha=1 / 14, adjust=False).mean(); dn = (-dlt.clip(upper=0)).ewm(alpha=1 / 14, adjust=False).mean()
    RSI = (100 - 100 / (1 + up / dn.replace(0, np.nan))).to_numpy()
    SMA = C.rolling(20, min_periods=15).mean().to_numpy()
    RYN6 = pd.Series(np.nanmean((C / C.shift(1) - 1).to_numpy(), axis=1)).rolling(6, min_periods=6).sum().to_numpy()
    cf = C.to_numpy()
    # --- funding
    F = pd.read_parquet(os.path.join(TU, "funding.parquet")); F["timestamp"] = pd.to_datetime(F.timestamp)
    r_ = F.funding_rate.astype(float); F["r"] = np.where(r_.abs() > 0.02, r_ / 100, r_)
    FR = F.pivot_table(index="timestamp", columns="symbol", values="r").reindex(index=idx, columns=kol).ffill().fillna(0.0).to_numpy()
    FRc = np.vstack([np.zeros((1, len(kol))), np.cumsum(FR / 8.0, axis=0)])
    fund = lambda j, a, b: (FRc[min(int(np.ceil(b)), n), j] - FRc[max(int(np.floor(a)), 0), j]) * 100
    # --- wejscia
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
    # pozycje z miejscem na 48 h, z opisem sciezki
    POZ = []
    for e in P:
        fh = int(np.floor(e["t1"]))
        if e["t1"] < od or fh + MAXH + 1 >= n or not np.isfinite(e["ce1"]) or e["ce1"] <= 0: continue
        e = dict(e); e["fh"] = fh; e["E0"] = fh + BAZA_H[e["sys"]]
        e["f2"] = int(np.floor(e["t2"])) if e.get("t2") is not None else None
        POZ.append(e)
    print(f"=== WYJSCIA DO 48 h: 98 monet, {idx[od]:%Y-%m-%d}..{idx[-1]:%Y-%m-%d}, wejsc "
          + ", ".join(f"{s} {sum(e['sys'] == s for e in POZ)}" for s in BAZA_H) + f" (czas {time.time() - t_:.0f} s)\n", flush=True)

    # --- plan wyjscia: lista (ulamek, godzina wyjscia E, cena albo None = zamkniecie E)
    rng = np.random.default_rng(11)

    def skan(e, warunek, p_los=None):
        j, ce, E = e["j"], e["ce1"], e["E0"]; Em = e["fh"] + MAXH
        dec = tak = 0
        while E < Em:
            dec += 1
            ok = (rng.random() < p_los) if p_los is not None else bool(warunek(E, j, ce, e))
            if not ok: break
            tak += 1; E += 1
        return [(1.0, E, None)], dec, tak

    def tp(e, X, f, reszta):
        j, ce = e["j"], e["ce1"]; cel = ce * (1 + X)
        hh = h[e["fh"] + 1:e["E0"] + 1, j]; k = np.flatnonzero(hh >= cel)
        Er = e["fh"] + MAXH if reszta == 48 else e["E0"]
        if not len(k): return [(1.0, Er, None)]
        return [(f, e["fh"] + 1 + int(k[0]), cel), (1 - f, Er, None)]

    def stop(e, X, plan):
        j, ce = e["j"], e["ce1"]; poz_ = ce * (1 - X); Ek = max(E for _, E, _ in plan)
        ll = l[e["fh"] + 1:Ek + 1, j]; k = np.flatnonzero(ll <= poz_)
        if not len(k): return plan
        Es = e["fh"] + 1 + int(k[0]); px = poz_ * (1 - POSLIZG / 100)
        return [(f, E, p) if E < Es else (f, Es, px) for f, E, p in plan]

    def sila(e):
        j, ce = e["j"], e["ce1"]
        for E in range(e["fh"] + 1, e["E0"]):
            if cf[E, j] > ce and RSI[E, j] > 70: return [(1.0, E, None)]
        return [(1.0, e["E0"], None)]

    def baza(e): return [(1.0, e["E0"], None)]
    def do48(e): return [(1.0, e["fh"] + MAXH, None)]

    nad0 = lambda E, j, ce, e: cf[E, j] > ce
    WAR = {"plusie": nad0,
           "minusie": lambda E, j, ce, e: cf[E, j] <= ce,
           "RSI>50": lambda E, j, ce, e: RSI[E, j] > 50,
           "RSI>60": lambda E, j, ce, e: RSI[E, j] > 60,
           "RSI>70": lambda E, j, ce, e: RSI[E, j] > 70,
           "nad SMA20": lambda E, j, ce, e: cf[E, j] > SMA[E, j],
           "nie oddal polowy szczytu": lambda E, j, ce, e: (lambda pk: pk > 0.02 and cf[E, j] / ce - 1 >= 0.5 * pk)(
               np.nanmax(h[e["fh"] + 1:E + 1, j]) / ce - 1),
           "rynek 6 h na plusie": lambda E, j, ce, e: RYN6[E] > 0,
           "plusie i RSI>60": lambda E, j, ce, e: cf[E, j] > ce and RSI[E, j] > 60,
           "plusie i nad SMA20": lambda E, j, ce, e: cf[E, j] > ce and cf[E, j] > SMA[E, j],
           "minusie, rynek 6 h na plusie": lambda E, j, ce, e: cf[E, j] <= ce and RYN6[E] > 0}

    WARIANTY = {"BAZA (dzis)": baza, "wszystko 48 h": do48,
                "baza x2 (max 48)": lambda e: [(1.0, min(e["fh"] + 2 * BAZA_H[e["sys"]], e["fh"] + MAXH), None)],
                "1/3 baza + 1/3 24 h + 1/3 48 h": lambda e: [(1 / 3, e["E0"], None), (1 / 3, max(e["E0"], e["fh"] + 24), None), (1 / 3, e["fh"] + MAXH, None)],
                "1/2 baza + 1/2 48 h": lambda e: [(0.5, e["E0"], None), (0.5, e["fh"] + MAXH, None)]}
    for X in (0.03, 0.05, 0.08):
        WARIANTY[f"TP 1/2 na +{X:.0%}, reszta baza"] = lambda e, X=X: tp(e, X, 0.5, "b")
    WARIANTY["TP 1/3 na +5%, reszta baza"] = lambda e: tp(e, 0.05, 1 / 3, "b")
    for X in (0.05, 0.08):
        WARIANTY[f"TP 1/2 na +{X:.0%}, reszta 48 h"] = lambda e, X=X: tp(e, X, 0.5, 48)
    WARIANTY["sila: plus i RSI>70 -> zamknij"] = sila
    for X in (0.20, 0.30, 0.40, 0.50):
        WARIANTY[f"BAZA + czerwony guzik -{X:.0%}"] = lambda e, X=X: stop(e, X, baza(e))
    for X in (0.30, 0.50):
        WARIANTY[f"48 h + czerwony guzik -{X:.0%}"] = lambda e, X=X: stop(e, X, do48(e))

    def zbuduj(planer):
        out = []
        for e in POZ:
            pl = planer(e); j = e["j"]
            r1 = r2 = 0.0; w2 = 0.0
            for f, E, px in pl:
                cena = px if px is not None else cf[E, j]
                r1 += f * ((cena / e["ce1"] - 1) * 100 - KOSZT - fund(j, e["t1"], E + 1))
                if e["f2"] is not None and e["f2"] < E:
                    r2 += f * ((cena / e["ce2"] - 1) * 100 - KOSZT - fund(j, e["t2"], E + 1)); w2 += f
            if not np.isfinite(r1): continue
            e2 = dict(e, r1=r1, wyj=max(E for _, E, _ in pl) + 1.0, pl1=e["t1"])
            if e["f2"] is not None and w2 > 0 and np.isfinite(r2): e2["r2"] = r2
            else: e2["t2"] = None
            out.append(e2)
        return out

    pol = int(idx.get_indexer([pd.Timestamp("2024-11-15")], method="nearest")[0])
    def nogi_opis(N_, nazwa):
        d = pd.DataFrame([(e["sys"], e["t1"], e["r1"]) for e in N_], columns=["sys", "t", "r"])
        dni = (idx[-1] - idx[od]).days
        sz = []
        for s in BAZA_H:
            x = d[d.sys == s]
            sz.append(f"{s} {x.r.mean():+5.2f}%/{(x.r > 0).mean():4.0%}")
        a, b = d[d.t < pol].r.mean(), d[d.t >= pol].r.mean()
        return f"  {nazwa:<40} | wsz. {d.r.mean():+5.2f}% WR {(d.r > 0).mean():5.1%} | pol. {a:+5.2f}/{b:+5.2f} | " + " | ".join(sz)

    dl = 45 * 24
    okna = [(od + i * dl, min(od + (i + 1) * dl, n)) for i in range((n - od) // dl)]
    def portfel(N_, ss):
        w = z.graj(N_, S, idx, ss, 1000, 5.0, 1, False, od, None, max_poz=20, bezp=BZ)
        tx = pd.DataFrame(w["tx"], columns=["pl", "sys", "pnl"])
        ok = [tx[(tx.pl >= a) & (tx.pl < b)].pnl.sum() for a, b in okna]
        w["okna"] = ok; w["p1"] = tx[tx.pl < pol].pnl.sum(); w["p2"] = tx[tx.pl >= pol].pnl.sum()
        return w
    def linia(nazwa, w, dop=""):
        return (f"  {nazwa:<40} | na rok {pln(w['rok']):>8} | WR {w['tr']:5.1%} | TxPD {w['txpd']:4.2f} | PF {w['pf']:4.2f} | "
                f"spadek {w['dd_ch']:5.1f}% | 10 najg. dni {pln(w['g10']):>7} | okna+ {sum(x > 0 for x in w['okna'])}/{len(w['okna'])} "
                f"najg. {pln(min(w['okna'])):>7} | polowy {pln(w['p1'])} / {pln(w['p2'])}{dop}")

    # --- 1. jak gleboko spada pozycja (czerwony guzik)
    print("--- 1. NAJGLEBSZY SPADEK OD CENY 1. NOGI (dolek godzinowy) — ile pozycji na 1000 schodzi tak nisko", flush=True)
    for s in BAZA_H:
        E_ = [e for e in POZ if e["sys"] == s]
        for H_, nz in ((None, "w czasie bazowym"), (MAXH, "w 48 h")):
            dd = np.array([np.nanmin(l[e["fh"] + 1:(e["E0"] if H_ is None else e["fh"] + MAXH) + 1, e["j"]]) / e["ce1"] - 1 for e in E_]) * 100
            ko = np.array([cf[(e["E0"] if H_ is None else e["fh"] + MAXH), e["j"]] / e["ce1"] - 1 for e in E_]) * 100
            print(f"  {s:<4} {nz:<17} n={len(E_):5d} | " + " | ".join(f"<= -{p}%: {np.mean(dd <= -p) * 1000:5.1f}" for p in (10, 20, 30, 40, 50, 70))
                  + f" | najgl. {np.nanmin(dd):6.1f}% | te ponizej -30% skonczyly sr. {np.nanmean(ko[dd <= -30]) if (dd <= -30).any() else np.nan:+6.1f}%", flush=True)

    # --- 2. warianty stale
    UNI = {"ZBR dzis (DEV+SNP+FNL)": ["DEV", "SNP", "FNL"], "ZBR + ONE 6%": ["DEV", "SNP", "FNL", "ONE"]}
    WYN = {u: {} for u in UNI}
    print("\n--- 2. KAZDE WEJSCIE OSOBNO (srednio po kosztach i fundingu / WR) i PORTFEL ZBR 20 x 5%", flush=True)
    for nazwa, f in WARIANTY.items():
        N_ = zbuduj(f); print(nogi_opis(N_, nazwa), flush=True)
        for u, ss in UNI.items(): WYN[u][nazwa] = portfel(N_, ss)
    for u in UNI:
        print(f"\n  >>> PORTFEL {u}")
        for nazwa, w in WYN[u].items(): print(linia(nazwa, w), flush=True)

    # --- 3. skan co godzine od czasu bazowego + kontrola losowa
    print("\n--- 3. SKAN CO GODZINE OD CZASU BAZOWEGO: warunek -> +1 h (max 48 h) | KONTROLA: losowe przedluzanie z ta sama czestoscia", flush=True)
    for wn, warunek in WAR.items():
        pl = {}; dec = tak = 0
        for e in POZ:
            p_, d_, t_k = skan(e, warunek); pl[id(e)] = p_; dec += d_; tak += t_k
        pr = tak / max(dec, 1)
        N_ = zbuduj(lambda e: pl[id(e)])
        nazwa = f"skan: {wn}"
        print(nogi_opis(N_, nazwa) + f" | przedluzen {pr:4.0%} decyzji", flush=True)
        los = []
        for _ in range(3 if SZYBKO else 5):
            pl2 = {id(e): skan(e, None, pr)[0] for e in POZ}
            los.append(zbuduj(lambda e: pl2[id(e)]))
        print(nogi_opis(los[0], "   losowo, ta sama czestosc (1. los.)"), flush=True)
        for u, ss in UNI.items():
            w = portfel(N_, ss); WYN[u][nazwa] = w
            wl = [portfel(L_, ss) for L_ in los]
            lepiej = sum(w["rok"] > x["rok"] for x in wl)
            print(linia(f"[{u[:9]}] {wn}", w, f" | LOSOWO sr. {pln(np.mean([x['rok'] for x in wl]))}, regula lepsza w {lepiej}/{len(wl)}"), flush=True)

    # --- 4. dobor z przeszlosci (WFV): przed oknem wybierz wariant o najlepszej sumie okien wczesniejszych (embargo 7 dni)
    print("\n--- 4. DOBOR Z PRZESZLOSCI (okna 45 dni, embargo 7 dni, min. 4 okna historii) vs BAZA", flush=True)
    for u in UNI:
        nazwy = list(WYN[u]); M = np.array([WYN[u][k]["okna"] for k in nazwy])
        wyb, sw, sb = [], [], []
        for k_, (a, b) in enumerate(okna):
            hist = [i for i, (aa, bb) in enumerate(okna[:k_]) if bb + 7 * 24 <= a]
            if len(hist) < 4: continue
            ch = int(np.argmax(M[:, hist].sum(axis=1))); wyb.append(nazwy[ch]); sw.append(M[ch, k_]); sb.append(M[0, k_])
        sw, sb = np.array(sw), np.array(sb)
        if not len(sw): print(f"  {u}: za malo okien"); continue
        print(f"  {u}: dobor {pln(sw.sum())} (okna+ {(sw > 0).sum()}/{len(sw)}, najg. {pln(sw.min())}) | BAZA {pln(sb.sum())} "
              f"(okna+ {(sb > 0).sum()}/{len(sb)}, najg. {pln(sb.min())}) | dobor lepszy w {(sw > sb).sum()}/{len(sw)} oknach", flush=True)
        print(f"    wybierane: {pd.Series(wyb).value_counts().to_dict()}", flush=True)
    print(f"\n(czas {time.time() - t_:.0f} s)")


if __name__ == "__main__":
    main()
