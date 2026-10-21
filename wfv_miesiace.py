#!/usr/bin/env python3
"""ZBR MIESIAC PO MIESIACU NA TLE BTC (2026-10-21, "rozbij na miesiace i systemy" -> "A zrob taki pomiar").

Swiat jak wdrozony ZBR (wfv_dokladka.swiat: wiek >= 24 m. top 150, DEV/SNP/FNL/ONE, funding, bezpieczniki), 2023-01..2026-09.
Portfele: dzis (1000, 20 x 5%, pulap 1000) | mapa 20.10 (4%, dokladka 2x, max 40, pulap = saldo).
Wynik pozycji przypisany do miesiaca WEJSCIA; w % salda startowego. Kazdy system tez SAM (ten sam portfel, tylko on).
Rezim BTC co miesiac: HOSSA = BTC <= 20% pod dotychczasowym szczytem i zmiana 3 mies. > 0; BESSA = > 20% pod szczytem;
reszta = BOK. Szczyt liczony z przeszlosci (bez zagladania w przyszlosc).
"""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wfv_dokladka as WD
z = WD.z
SS = ["DEV", "SNP", "FNL", "ONE"]


def main():
    P, S, idx, n, od, okna, pol, t_ = WD.swiat()
    kol = S["kol"]; btc = pd.Series(S["c"][:, kol.index("BTC")], index=idx).ffill()
    mc = btc.resample("ME").last(); mx = btc.cummax().resample("ME").last()
    ms = btc.resample("ME").first()
    B = pd.DataFrame({"btc": mc, "zm": (mc / ms - 1) * 100, "pod_szczytem": (mc / mx - 1) * 100, "zm3": (mc / mc.shift(3) - 1) * 100})
    B["rezim"] = np.where(B.pod_szczytem < -20, "BESSA", np.where(B.zm3 > 0, "HOSSA", "BOK"))
    B.index = B.index.strftime("%Y-%m")
    mies = lambda pl: idx[np.minimum(np.asarray(pl).astype(int), n - 1)].strftime("%Y-%m")
    PORT = [("DZIS 20x5%", dict(proc=5.0, max_poz=20, pulap_saldo=False)), ("MAPA 4%/40", dict(proc=4.0, max_poz=40, pulap_saldo=True))]
    print(f"=== ZBR MIESIACAMI: gielda {WD.GIELDA.upper()}, {idx[od]:%Y-%m-%d}..{idx[-1]:%Y-%m-%d}", flush=True)
    for nz, kw in PORT:
        w = z.graj(P, S, idx, SS, 1000, kw["proc"], 1, False, od, None, max_poz=kw["max_poz"], bezp=WD.BZ, pulap_saldo=kw["pulap_saldo"])
        tx = pd.DataFrame(w["tx"], columns=["pl", "sys", "pnl"]); tx["m"] = mies(tx.pl)
        T = tx.pivot_table(index="m", columns="sys", values="pnl", aggfunc="sum").reindex(columns=SS).fillna(0) / 10
        T["RAZEM"] = T.sum(axis=1); T["tx"] = tx.groupby("m").size(); T["WR"] = tx.groupby("m").pnl.apply(lambda v: (v > 0).mean() * 100)
        SAM = {}
        for s in SS:
            ws = z.graj(P, S, idx, [s], 1000, kw["proc"], 1, False, od, None, max_poz=kw["max_poz"], bezp=WD.BZ, pulap_saldo=kw["pulap_saldo"])
            ts = pd.DataFrame(ws["tx"], columns=["pl", "sys", "pnl"]); ts["m"] = mies(ts.pl)
            SAM[s] = ts.groupby("m").pnl.sum() / 10
        SAM = pd.DataFrame(SAM).reindex(T.index).fillna(0)
        T = T.join(B, how="left")
        print(f"\n##### {nz}: caly okres rocznie {w['cagr']:+.1f}%, spadek {w['dd_ch']:.1f}%")
        print("miesiac | BTC zm. % | pod szczytem % | rezim | DEV SNP FNL ONE (w portfelu, % startu) | RAZEM | tx | WR | SAM: DEV SNP FNL ONE")
        for m, r in T.iterrows():
            print(f"  {m} | {r.zm:+6.1f} | {r.pod_szczytem:+6.1f} | {r.rezim:<5} | " + " ".join(f"{r[s]:+6.1f}" for s in SS) +
                  f" | {r.RAZEM:+6.1f} | {r.tx:4.0f} | {r.WR:4.0f} | " + " ".join(f"{SAM.loc[m, s]:+6.1f}" for s in SS), flush=True)
        print(f"--- {nz} wg REZIMU BTC: srednio na miesiac (% startu), miesiace na plusie")
        for rz, g in T.groupby("rezim"):
            sg = SAM.loc[g.index]
            print(f"  {rz:<5} ({len(g):2d} mies.) | " + " ".join(f"{s} {g[s].mean():+5.2f}" for s in SS) + f" | RAZEM {g.RAZEM.mean():+5.2f} "
                  f"(plus {(g.RAZEM > 0).sum()}/{len(g)}, najg. {g.RAZEM.min():+5.1f}) | WR {g.WR.mean():.0f}% | SAM: " +
                  " ".join(f"{s} {sg[s].mean():+5.2f} ({(sg[s] > 0).sum()}/{len(g)})" for s in SS), flush=True)
        print(f"--- {nz} wg ROKU (% startu)")
        T["rok"] = T.index.str[:4]
        for rk, g in T.groupby("rok"):
            print(f"  {rk} | " + " ".join(f"{s} {g[s].sum():+6.1f}" for s in SS) + f" | RAZEM {g.RAZEM.sum():+6.1f} | mies. na plusie {(g.RAZEM > 0).sum()}/{len(g)}", flush=True)


if __name__ == "__main__":
    main()
