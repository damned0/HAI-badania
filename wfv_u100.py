#!/usr/bin/env python3
"""WFV SYSTEMOW NA U100 (2026-10-21, "to teraz WFV zrob systemow na tych 100").

Swiat i nogi jak wfv_reguly (DEV 14%/48 h siatka, SNP 2,0 rozst./24 h, FNL 10% 5m, ONE 6%/5 min 1m, funding, model C).
Uniwersa:
  1. lista 98 z dzis — odniesienie (ZAWYZONE: wybor z wiedza o przyszlosci)
  2. U100 z dzis, stala lista — tez zawyzone (ta sama pulapka)
  3. U100 z dzis, moneta wchodzi dopiero gdy jej kontrakt ma 24 mies. — czesciowo uczciwsze
  4. zasada U100 NA TAMTEN DZIEN: co miesiac wiek >= 24 m., obie gieldy, top 100 wg obrotu slabszej gieldy (wfv_reguly) — UCZCIWE
  5. to samo top 150 (dla porownania)
Dla kazdego: kazdy system SAM (portfel 20 x 5%, pulap 1000) + ZBR dzis (DEV+SNP+FNL+ONE, 20 x 5%) + ZBR mapa (4%, max 40,
pulap = saldo) + ZBR mapa z bezpiecznikiem krachu (rynek 12 h <= -8% -> 24 h bez FNL/ONE, jak wdrozone 21.10).
Okna 45 d: ostatnie 12 (walidator 12 x 45). Wynik w % salda startowego na rok.
"""
import os, sys, time, json
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wfv_reguly as R_
z, W, cd, p, m5 = R_.z, R_.W, R_.cd, R_.p, R_.m5
TU = R_.TU; GIELDA = R_.GIELDA; SZYBKO = R_.SZYBKO; HMS = R_.HMS
BZ = dict(dzienny=0.08, dd=[(0.15, 0.5), (0.25, 0.25)])


def main():
    t_ = time.time()
    D = pd.read_parquet(os.path.join(TU, f"gb_1h_{GIELDA}.parquet")); D["timestamp"] = pd.to_datetime(D.timestamp)
    os.environ["PROGI"] = "1"; RR = R_.reguly(D)
    U = {"zasada U100 na tamten dzien (wiek>=24, top 100)": RR["wiek >= 24 m., top 100"],
         "zasada na tamten dzien, top 150": RR["wiek >= 24 m., top 150"]}
    l98 = set(open(os.path.join(TU, "lista98.txt")).read().split())
    u100 = open(os.path.join(TU, "lista_u100.txt")).read().split()
    L = pd.read_csv(os.path.join(TU, "gb_lista.csv")); pier = dict(zip(L.sym, L.pierwszy))
    wsz = set().union(*[set().union(*r.values()) for r in U.values()]) | l98 | set(u100)
    D = D[D.sym.isin(wsz)]
    if SZYBKO: D = D[D.timestamp >= "2025-06-01"]
    D["grana"] = True
    S0 = p.przygotuj(D); kol = sorted(D.sym.unique()); idx = S0["idx"]; n = S0["c"].shape[0]
    P_ = lambda k: D.pivot_table(index="timestamp", columns="sym", values=k).reindex(index=idx, columns=kol).to_numpy()
    S0["h"], S0["v"], S0["cz"] = P_("high"), P_("volume"), P_("close")
    J = {s: j for j, s in enumerate(kol)}; t0 = idx[0].value // 10 ** 6
    print(f"=== WFV SYSTEMOW NA U100: gielda {GIELDA.upper()}, {idx[0]:%Y-%m-%d}..{idx[-1]:%Y-%m-%d}, monet w danych {len(kol)}, "
          f"U100 w danych {sum(s in J for s in u100)}/100 (czas {time.time() - t_:.0f} s)", flush=True)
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
    def maska_stala(lista, wiek24=False):
        M = np.zeros((n, len(kol)), bool)
        for s in lista:
            if s not in J: continue
            if wiek24:
                od_m = (pd.Period(pier.get(s, "2000-01"), "M") + 24).strftime("%Y-%m")
                M[mies_h >= od_m, J[s]] = True
            else: M[:, J[s]] = True
        return M
    def maska_mies(MIES):
        M = np.zeros((n, len(kol)), bool)
        for m in np.unique(mies_h):
            rows = np.flatnonzero(mies_h == m); cols = [J[s] for s in MIES.get(m, ()) if s in J]
            if cols: M[np.ix_(rows, cols)] = True
        return M
    WAR = [("lista 98 z dzis (ZAWYZONE)", maska_stala(l98)), ("U100 z dzis, stala (ZAWYZONE)", maska_stala(u100)),
           ("U100 z dzis, od 24 mies. kontraktu", maska_stala(u100, True))] + [(k, maska_mies(v)) for k, v in U.items()]
    print("uniwersum | system | monet naraz | rocznie % | WR | TxPD | PF | spadek % | najg. 45 d % | ost. 12 okien 45 d: na plusie / suma % | polowy %")
    for nazwa, M in WAR:
        S = dict(S0); S["FS"] = S0["FS"] & M; S["zyje"] = S0["zyje"] & M
        S["pc"] = pd.DataFrame(np.where(M, S0["ap"], np.nan)).rank(axis=1, pct=True).to_numpy()
        mi = (1 + pd.DataFrame(np.where(M, S0["c"], np.nan)).pct_change(fill_method=None).mean(axis=1)).cumprod().ffill().fillna(1).to_numpy()
        K3 = np.full(n, 3); Z = cd.zlecenia(S, K3); Zd = cd.zlecenia(S, K3, siatka=True)
        P = (W.nogi_dok(S, Zd, "proc", 0.14, 48, 0.01, "DEV", 50, 100, (25, 50)) +
             W.nogi_dok(S, Z, "atr", 2.0, 24, 0.01, "SNP", 50, 100, (50, 100)))
        P += [dict(e) for e in FN if 0 <= int(e["tz"]) < n and M[int(e["tz"]), e["j"]]]
        P += [dict(e) for e in ONE if M[int(e["t1"]), e["j"]]]
        for e in P:
            e["r1"] -= fund(e["j"], e["t1"], e["wyj"])
            if e.get("t2") is not None: e["r2"] -= fund(e["j"], e["t2"], e["wyj"])
        P = [e for e in P if e["t1"] >= od]
        lmi = np.log(mi); sp = np.zeros(n); sp[13:] = np.exp(lmi[12:-1] - lmi[:-13]) - 1
        bl = pd.Series((sp <= -0.08).astype(float)).rolling(24, min_periods=1).max().to_numpy() > 0
        hh_ = lambda c: min(max(int(c), 0), n - 1)
        krach = lambda e, czas: 0.0 if (bl[hh_(czas)] and e["sys"] in ("FNL", "ONE")) else 1.0
        def gr(ss, proc=5.0, mp=20, ps=False, mn=None):
            w = z.graj(P, S, idx, ss, 1000, proc, 1, False, od, None, max_poz=mp, bezp=BZ, pulap_saldo=ps, mnoz_t=mn)
            tx = pd.DataFrame(w["tx"], columns=["pl", "sys", "pnl"])
            o = [tx[(tx.pl >= a) & (tx.pl < b)].pnl.sum() for a, b in okna]
            w["najg"] = min(o) / 10 if o else 0; w["o12"] = (sum(x > 0 for x in o[-12:]), sum(o[-12:]) / 10)
            w["pol"] = (tx[tx.pl < pol].pnl.sum() / 10, tx[tx.pl >= pol].pnl.sum() / 10)
            return w
        nm = M.sum(axis=1)[od:].mean()
        for nz, kw in [("DEV sam", dict(ss=["DEV"])), ("SNP sam", dict(ss=["SNP"])), ("FNL sam", dict(ss=["FNL"])), ("ONE sam", dict(ss=["ONE"])),
                       ("ZBR dzis 20x5%", dict(ss=["DEV", "SNP", "FNL", "ONE"])),
                       ("ZBR mapa 4%/40", dict(ss=["DEV", "SNP", "FNL", "ONE"], proc=4.0, mp=40, ps=True)),
                       ("ZBR mapa 4%/40 + krach", dict(ss=["DEV", "SNP", "FNL", "ONE"], proc=4.0, mp=40, ps=True, mn=krach))]:
            w = gr(**kw)
            print(f"  {nazwa:<50} | {nz:<22} | {nm:4.0f} | {w['cagr']:+6.1f} | {w['tr']:.1%} | {w['txpd']:.2f} | {w['pf']:.2f} | {w['dd_ch']:6.1f} | "
                  f"{w['najg']:+6.1f} | {w['o12'][0]:2d}/12 {w['o12'][1]:+6.0f} | {w['pol'][0]:+5.0f} / {w['pol'][1]:+5.0f}", flush=True)
    print(f"(czas {time.time() - t_:.0f} s)")


if __name__ == "__main__":
    main()
