#!/usr/bin/env python3
"""PELNY ZBR PO ZMIANACH 22-23.10 — WALIDACJA KROCZACA (2026-10-23, "puść WFV na pełnym sys ZBR jak on się będzie prezentować").

Swiat swiat_u100 (U100 na tamten dzien, model C, koszty + funding). Warianty:
 A  ZBR do 22.10 (40 x 4%, krach, stop dzienny, hamulec)
 B  A + 40 dodatkowych miejsc x 0,25 przy pulapie = saldo (WDROZONE 23.10)
 C  B + dokladka FNL 18% x2 wazna do wyjscia (wdrozenie 23.10)
 D  C bez SNP na saldzie 80% + SNP osobno 20% (kandydat; dzienne wyniki, bez skladania)
Okna 45 dni po kolei, lata, polowy, najdluzszy czas pod szczytem, miesiace na minusie, wklad zrodel.
"""
import os, sys, time
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import swiat_u100 as U
m5, z = U.m5, U.z
SYS4 = U.SYS4; KOSZT, HMS, B = z.KOSZT, z.HMS, m5.B
EK = dict(ekstra=dict(E=40, m=0.25, usd=0.0))


def main():
    Wd = U.zbuduj(); P, idx, n, fund, od = Wd["P"], Wd["idx"], Wd["n"], Wd["fund"], Wd["od"]; kol = Wd["kol"]
    t0 = idx[0].value // 10 ** 6; g5 = lambda h: int((h * HMS + t0) // B)
    Q = []
    for e in P:
        if e["sys"] == "FNL" and os.path.exists(f"{m5.SP}/m5/{kol[e['j']]}.parquet"):
            r = m5.wczytaj(kol[e["j"]])
            if r is not None:
                b0, lo, cl = r; a = g5(e["t1"]) - b0; b = g5(e["wyj"]) - b0 - 1
                if 0 <= a <= b < len(lo):
                    wy = e["ce1"] * (1 + (e["r1"] + fund(e["j"], e["t1"], e["wyj"]) + KOSZT) / 100)
                    lim2 = e["ce1"] / 0.90 * 0.82; ok = lo[a:b + 1] <= lim2 * (1 - 0.0075)
                    if ok.any():
                        k = int(np.argmax(ok)); t2 = min(((b0 + a + k + 1) * B - t0) / HMS, e["wyj"] - 1e-6)
                        e = dict(e, t2=t2, r2=(wy / lim2 - 1) * 100 - KOSZT - fund(e["j"], t2, e["wyj"]), w2=100.0, ce2=lim2, m2=e["m1"])
        Q.append(e)
    print(f"  dokladek FNL: {sum(1 for e in Q if e['sys'] == 'FNL' and e.get('t2') is not None)} z {sum(e['sys'] == 'FNL' for e in Q)}", flush=True)
    WA = {"A do 22.10": U.graj(Wd, P, SYS4), "B +40 miejsc (wdrozone)": U.graj(Wd, P, SYS4, **EK),
          "C + dokladka FNL 18%": U.graj(Wd, Q, SYS4, **EK)}
    QS = [dict(e, i=i) for i, e in enumerate(sorted([dict(x) for x in Q if x["sys"] == "SNP"], key=lambda e: e["t1"]))]
    wcb = U.graj(Wd, Q, ["DEV", "FNL", "ONE"], **EK); ws = U.graj(Wd, QS, ["SNP"])
    print(f"\n  wariant | {U.NAGL}")
    for k, w in WA.items(): print(f"  {k:<26} | {U.linia(w)}", flush=True)
    d0, d1 = od // 24, n // 24
    dz = lambda w: w["txdf"].groupby((w["txdf"].pl.astype(float) // 24).astype(int)).pnl.sum().reindex(range(d0, d1), fill_value=0.0).to_numpy() / 10
    R = {k: dz(w) for k, w in WA.items()}; R["D C bez SNP 80% + SNP 20%"] = 0.8 * dz(wcb) + 0.2 * dz(ws)
    dni = idx[np.clip(np.arange(d0, d1) * 24, 0, n - 1)]
    print("\n  MIARY Z DZIENNYCH WYNIKOW (% salda 1000, bez skladania)")
    print("  wariant | rocznie | spadek | najdluzej pod szczytem (dni) | miesiecy na minusie | najgorszy miesiac | zysk/zmienn.")
    for k, r in R.items():
        eq = np.cumsum(r); sz = np.maximum.accumulate(np.concatenate([[0], eq]))[1:]; pod = eq < sz - 1e-9
        dl, mx = 0, 0
        for p_ in pod: dl = dl + 1 if p_ else 0; mx = max(mx, dl)
        mies = pd.Series(r, index=dni).groupby(dni.strftime("%Y-%m")).sum()
        print(f"  {k:<28} | {r.mean() * 365:+7.1f} | {(eq - sz).min():6.1f} | {mx:4d} | {(mies < 0).sum():2d}/{len(mies)} | {mies.min():+6.1f} ({mies.idxmin()}) | "
              f"{r.mean() / r.std() * np.sqrt(365):.2f}", flush=True)
    print("\n  LATA (% salda): " + " | ".join(R))
    for y in np.unique(dni.year):
        print(f"    {y}: " + " | ".join(f"{r[dni.year == y].sum():+7.1f}" for r in R.values()))
    print("\n  OKNA 45 DNI (% salda): " + " | ".join(R))
    for i in range(0, d1 - d0 - 44, 45):
        print(f"    {dni[i]:%Y-%m-%d}: " + " | ".join(f"{r[i:i + 45].sum():+7.1f}" for r in R.values()))
    tx = WA["C + dokladka FNL 18%"]["txdf"]
    print("\n  C: wklad zrodel (USDT, liczba, WR): " + ", ".join(f"{s} {g.pnl.sum():+.0f} ({len(g)}, {(g.pnl > 0).mean():.0%})" for s, g in tx.groupby("sys")))
    print(f"(czas {time.time() - Wd['t_']:.0f} s)")


if __name__ == "__main__":
    main()
