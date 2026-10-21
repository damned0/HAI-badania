#!/usr/bin/env python3
"""SZYBSZY BEZPIECZNIK NA KRACH Z OI (2026-10-21, "A czy dane OI i likwidacje nie bylyby w stanie wspomoc doktryn?" -> "Tak pusc to").

Swiat jak wdrozony ZBR od 21.10: zasada U100 na tamten dzien (UNI_N=100: wiek >= 24 m., top 100), DEV/SNP/FNL/ONE, funding,
bezpieczniki, portfel mapa (4%, dokladka 2x, max 40, pulap = saldo). ODNIESIENIE = bezpiecznik wdrozony 21.10 (indeks cen 12 h <= -8%
na zamknietych swiecach 1h -> 24 h bez nowych FNL/ONE).
NOWE: indeks OI rynku (oi_rynek_5m.parquet: srednia rowna waga zmian log liczby kontraktow 98 monet Binance, co 5 min) spadl o >= X%
w oknie w -> pauza P h dla FNL/ONE. Decyzja z paskow 5m ZAMKNIETYCH przed chwila wejscia (wejscie FNL = swieca 5m, ONE = minuta;
DEV/SNP nie sa blokowane). Warianty: samo OI zamiast ceny | OI LUB cena (oba bezpieczniki naraz).
KONTROLA: maska OI przesunieta o losowy odcinek (5 losowan). Likwidacji godzinowych z Coinalyze jest ~67 dni — za malo na historie.
"""
import os, sys
os.environ.setdefault("UNI_N", "100")
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wfv_dokladka as WD
z = WD.z
SS = ["DEV", "SNP", "FNL", "ONE"]
TU = os.path.dirname(os.path.abspath(__file__))
rng = np.random.default_rng(31)
NLOS = int(os.environ.get("NLOS", "5"))


def main():
    P, S, idx, n, od, okna, pol, t_ = WD.swiat()
    mi = S["mi"]; lmi = np.log(mi)
    sp = np.zeros(n); sp[13:] = np.exp(lmi[12:-1] - lmi[:-13]) - 1
    bl_cena = pd.Series((sp <= -0.08).astype(float)).rolling(24, min_periods=1).max().to_numpy() > 0      # godzinowa maska (jak wdrozone)
    O = pd.read_parquet(os.path.join(TU, "oi_rynek_5m.parquet"))
    t0 = idx[0].value // 10 ** 6
    k5 = ((O.ms.to_numpy() - t0) // 300_000).astype(np.int64)                 # numer paska 5m od poczatku swiata
    N5 = n * 12; L5 = np.full(N5, np.nan); ok = (k5 >= 0) & (k5 < N5); L5[k5[ok]] = O.lidx.to_numpy()[ok]
    L5 = pd.Series(L5).ffill().fillna(0).to_numpy()
    paz = (int(idx.searchsorted(pd.Timestamp("2025-10-01"))), int(idx.searchsorted(pd.Timestamp("2025-11-01"))))

    def maska_oi(w5, thr, ph):
        """bl5[k] = pauza w pasku 5m k: spadek OI w w5 paskach konczacych sie na pasku k-1 (zamknietym) <= -thr% ; pauza ph h"""
        ch = np.zeros(N5); ch[w5 + 1:] = np.exp(L5[w5:-1] - L5[:-w5 - 1]) - 1
        trig = ch <= -thr / 100
        return pd.Series(trig.astype(float)).rolling(int(ph * 12), min_periods=1).max().to_numpy() > 0

    def gra(mn):
        w = z.graj(P, S, idx, SS, 1000, 4.0, 1, False, od, None, max_poz=40, bezp=WD.BZ, pulap_saldo=True, mnoz_t=mn)
        tx = pd.DataFrame(w["tx"], columns=["pl", "sys", "pnl"])
        o = [tx[(tx.pl >= a) & (tx.pl < b)].pnl.sum() for a, b in okna]
        w.update(najg=min(o) / 10, ok=sum(x > 0 for x in o), no=len(o), p1=tx[tx.pl < pol].pnl.sum() / 10, p2=tx[tx.pl >= pol].pnl.sum() / 10,
                 paz=tx[(tx.pl >= paz[0]) & (tx.pl < paz[1])].pnl.sum() / 10)
        return w
    h_ = lambda c: min(max(int(c), 0), n - 1)
    k_ = lambda c: min(max(int(c * 12), 0), N5 - 1)                           # pasek 5m, w ktorym jest chwila wejscia
    def fab(B5, cena):
        return lambda e, czas: 0.0 if (e["sys"] in ("FNL", "ONE") and (B5[k_(czas)] or (cena and bl_cena[h_(czas)]))) else 1.0
    b0 = gra(None); b1 = gra(lambda e, czas: 0.0 if (e["sys"] in ("FNL", "ONE") and bl_cena[h_(czas)]) else 1.0)
    print(f"=== KRACH Z OI: gielda {WD.GIELDA.upper()}, U100 na tamten dzien, portfel mapa 4%/40, {idx[od]:%Y-%m-%d}..{idx[-1]:%Y-%m-%d}", flush=True)
    print("wariant | rocznie % | vs wdrozone | WR | TxPD | PF | spadek % | najg. 45 d | okna+ | polowy vs wdrozone | pazdz. 2025 | % czasu pauzy | KONTROLA rocznie / spadek | bije los. zysk / spadek")
    def linia(nz, w, L, udz):
        lk = (f"{np.mean([x['cagr'] for x in L]):+6.1f} / {np.mean([x['dd_ch'] for x in L]):6.1f} | {sum(w['cagr'] > x['cagr'] for x in L)}/{len(L)} / "
              f"{sum(w['dd_ch'] > x['dd_ch'] for x in L)}/{len(L)}") if L else "-"
        print(f"  {nz:<48} | {w['cagr']:+6.1f} | {w['cagr'] - b1['cagr']:+5.1f} | {w['tr']:.1%} | {w['txpd']:.2f} | {w['pf']:.2f} | {w['dd_ch']:6.1f} | "
              f"{w['najg']:+5.1f} | {w['ok']}/{w['no']} | {w['p1'] - b1['p1']:+5.0f} / {w['p2'] - b1['p2']:+5.0f} | {w['paz']:+6.1f} | {udz} | {lk}", flush=True)
    linia("bez bezpiecznika", b0, [], "-"); linia("WDROZONE: cena 12 h <= -8%, pauza 24 h", b1, [], f"{bl_cena[od:].mean():.1%}")
    for w5, nz_w, thrs in ((3, "15 min", (2, 3, 4)), (12, "1 h", (3, 5, 7)), (48, "4 h", (5, 8, 12))):
        for thr in thrs:
            for ph in (6, 12, 24):
                B5 = maska_oi(w5, thr, ph); udz = f"{B5[od * 12:].mean():.1%}"
                for cena in (False, True):
                    w = gra(fab(B5, cena))
                    L = [gra(fab(np.roll(B5, int(rng.integers(30 * 288, N5 - 30 * 288))), cena)) for _ in range(NLOS)]
                    linia(f"OI {nz_w} <= -{thr}%, pauza {ph:2d} h" + (" + cena" if cena else " (sam)"), w, L, udz)
    print(f"(czas {__import__('time').time() - t_:.0f} s)")


if __name__ == "__main__":
    main()
