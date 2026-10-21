#!/usr/bin/env python3
"""MAPA ZAROBKOW OD SALDA (2026-10-20, "symulacja optymalnej mapy zarobkow od salda 300-500-1000-2000$ ... slot/pozycja/dokladka
z pokryciem 80%").

Swiat jak wfv_skala (uniwersum wiek >= 24 m. top 150, DEV/SNP/FNL/ONE, funding, bezpieczniki ZBR), pulap = biezace saldo x POKRYCIE.
NOWE wobec wfv_skala: kazda noga zaokraglona do PELNYCH kontraktow Gate (mnoznik z gb_lista.csv, cena wejscia), 0 kontraktow ->
noga pominieta. Dopiero to sprawia, ze saldo 300 i 2000 sie roznia (bez tego wynik w % jest identyczny dla kazdego salda).
Siatka: saldo (env SALDO) x pokrycie 80/100% x jednostka % startu x dokladka (krotnosc nogi 1) x max pozycji.
"""
import os, sys, re
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wfv_dokladka as WD
z = WD.z
SS = ["DEV", "SNP", "FNL", "ONE"]
TU = os.path.dirname(os.path.abspath(__file__))
SALDA = [float(x) for x in os.environ.get("SALDO", "300,500,1000,2000").split(",")]


def main():
    P, S, idx, n, od, okna, pol, t_ = WD.swiat()
    kol = S["kol"]; m = len(kol)
    L_ = pd.read_csv(os.path.join(TU, "gb_lista.csv")).set_index("sym")
    pref = lambda s: 10 ** len(re.match(r"^1(0+)", s).group(1)) if re.match(r"^10{3,}", s) else 1
    cv = np.array([L_.gate_mnoznik.get(s, np.nan) / (pref(s) if WD.GIELDA == "binance" else 1) for s in kol])
    brak = [s for s, x in zip(kol, cv) if not np.isfinite(x)]
    print(f"=== MAPA OD SALDA: gielda {WD.GIELDA.upper()}, {idx[od]:%Y-%m-%d}..{idx[-1]:%Y-%m-%d}, monet {m}, bez kontraktu Gate dzis "
          f"{len(brak)} ({' '.join(brak[:20])}) — u nich bez zaokraglenia", flush=True)
    # minimum (1 kontrakt) przy wejsciu, rozklad po wejsciach
    mins = np.array([cv[e["j"]] * e["ce1"] for e in P if np.isfinite(cv[e["j"]])])
    print("  1 kontrakt przy wejsciu (USDT): mediana %.2f, 90%% %.2f, 95%% %.2f, 99%% %.2f, max %.0f" %
          (np.median(mins), *np.percentile(mins, [90, 95, 99]), mins.max()), flush=True)
    print("saldo | pokrycie | jedn.% | jedn.USDT | dok x | max poz | rocznie % | rocznie USDT | WR | TxPD | PF | spadek % | najg.45d % | "
          "okna+ | polowy % | pominiete za male (n1/n2)", flush=True)
    for pk in (0.8, 1.0):
        for u, mp in ((5.0, 20), (5.0, 30)):
            w = z.graj(P, S, idx, SS, 1000, u, pk, False, od, None, max_poz=mp, bezp=WD.BZ, pulap_saldo=True)
            print(f"  ODNIESIENIE bez kontraktow (kazde saldo tak samo): pokrycie {pk:.0%}, jedn. {u}%, dok 2x, max {mp}: rocznie {w['cagr']:+.1f}% | "
                  f"WR {w['tr']:.3f} | TxPD {w['txpd']:.2f} | PF {w['pf']:.2f} | spadek {w['dd_ch']:.1f}%", flush=True)
    for s0 in SALDA:
        for pk in (0.8, 1.0):
            for u in (3.0, 4.0, 5.0, 6.0, 7.5, 10.0):
                for dm in (1.0, 1.5, 2.0, 3.0):
                    Pd = [dict(e, w2=e["w2"] * dm / 2.0) if e.get("t2") is not None else e for e in P]
                    for mp in (10, 15, 20, 25, 30, 40):
                        w = z.graj(Pd, S, idx, SS, s0, u, pk, False, od, None, max_poz=mp, bezp=WD.BZ, pulap_saldo=True, kontrakt=cv)
                        tx = pd.DataFrame(w["tx"], columns=["pl", "sys", "pnl"])
                        o = [tx[(tx.pl >= x) & (tx.pl < y)].pnl.sum() for x, y in okna]
                        print(f"W | {s0:.0f} | {pk:.0%} | {u:.1f} | {u / 100 * s0:.1f} | {dm:.1f} | {mp} | {w['cagr']:+.1f} | {w['rok']:+.0f} | "
                              f"{w['tr']:.3f} | {w['txpd']:.2f} | {w['pf']:.2f} | {w['dd_ch']:.1f} | {min(o) / s0 * 100:+.1f} | "
                              f"{sum(x > 0 for x in o)}/{len(o)} | {tx[tx.pl < pol].pnl.sum() / s0 * 100:+.0f} / {tx[tx.pl >= pol].pnl.sum() / s0 * 100:+.0f} | "
                              f"{w['hb'].get('kmin', 0)}/{w['hb'].get('kmin2', 0)}", flush=True)


if __name__ == "__main__":
    main()
