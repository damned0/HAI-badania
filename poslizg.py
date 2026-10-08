#!/usr/bin/env python3
"""POSLIZG kandydata momentum — prawdziwy koszt wejscia RYNKOWEGO (2026-10-08).

Kandydat przeszedl cztery kontrole na dwoch wszechswiatach (9/9 okien), ale ma
jedna dziure: KOSZT 0,0885 to koszt wejscia LIMITEM (maker). On wchodzi RYNKOWO,
a tego nie modelowalismy w ogole. Wrazliwosc mowila: +0,06% -> +34% rocznie,
+0,15% -> +18%, przy ~0,25% kandydat PADA. Wiec wszystko zalezy od tej liczby.

CO SKLADA SIE NA ROZNICE wejscia rynkowego wobec limitowego:
  1. POLOWA SPREADU — przechodzimy przez ksiege zamiast w niej stac.
     Zmierzone na binance, 109 monet, 23 dni: mediana 0,0074%, 95. percentyl
     0,0261%, najgorsza 0,043%. Stosujemy PER MONETE, nie srednia.
  2. ROZNICA OPLAT taker wobec maker. Binance futures: maker 0,02%, taker 0,04%
     -> +0,02% na wejsciu. Podajemy kilka wariantow, bo zalezy od poziomu VIP.
  3. POSLIZG Z GLEBOKOSCI — ile cena ucieka, gdy nasze zlecenie zjada ksiege.
     Przy 30 USDT to praktycznie zero: mediana ksiegi w pasmie +-0,2% to
     ~100 tys. USDT, czyli nasze zlecenie to 0,03% tego. Nawet w NAJCIENSZEJ
     ksiedze (AKE, ~2 tys. USDT) to 1,5%, wiec wplyw na cene jest o rzad
     wielkosci mniejszy od spreadu. Liczymy to jednak, zeby nie zgadywac.

Czego ten pomiar NIE rozstrzyga: spready mamy z 23 dni (od 15.09) i stosujemy
je do 3,75 roku. Zalozenie: spread jest cecha STRUKTURALNA plynnosci monety,
a nie stanu rynku. To zalozenie jest mocne dla rankingu monet i slabe dla
poziomu bezwzglednego w kryzysie — w panice spready rosna. Dlatego podajemy tez
wariant ze spreadem x3 i x5.
"""
import sys

import numpy as np
import pandas as pd

KOSZT, HZ, GLEB, PROG_COFKI, OST, PROG_ATR = 0.0885, 24, 2.0, 0.10, 0.0005, 0.40


def wskazniki(g):
    g = g.sort_values("timestamp")
    H, L, C, V = g.high, g.low, g.close, g.volume
    atr = H.rolling(14).max() - L.rolling(14).min()
    sr = C.rolling(20).mean(); od = C.rolling(20).std()
    bbw = (4 * od) / sr * 100
    bmed = bbw.rolling(720, min_periods=240).median()
    tk = (H.rolling(9).max() + L.rolling(9).min()) / 2
    kj = (H.rolling(26).max() + L.rolling(26).min()) / 2
    kud = pd.concat([((tk + kj) / 2).shift(26),
                     ((H.rolling(52).max() + L.rolling(52).min()) / 2).shift(26)],
                    axis=1).min(axis=1)
    d = C.diff()
    rsi = 100 - 100 / (1 + d.clip(lower=0).rolling(14).mean()
                       / (-d.clip(upper=0)).rolling(14).mean().replace(0, np.nan))
    vz = (V - V.rolling(168).mean()) / V.rolling(168).std()
    mn24 = L.rolling(24).min().shift(1)
    swd = ((L < mn24) & (C > mn24)).rolling(3, min_periods=1).max().shift(1).fillna(0) > 0
    poz4 = ((rsi < 40).astype(int) + (C < kud).astype(int)
            + (tk <= kj).astype(int) + (vz > 1.0).astype(int))
    return pd.DataFrame({"timestamp": g.timestamp.values, "c": C.values, "l": L.values,
                         "atr": atr.values, "atrp": (atr / C * 100).values,
                         "fs": ((bbw > bmed) & (poz4 >= 2) & swd).values})


def main():
    D = pd.read_parquet("swiece_pelne.parquet")
    D["timestamp"] = pd.to_datetime(D.timestamp)
    SP = pd.read_parquet("polspread.parquet").set_index("sym").polspread

    for nazwa, Dx in (("98 GRANYCH", D[D.grana]), ("133 Z MAGAZYNU", D)):
        kol = sorted(Dx.sym.unique())
        W = pd.concat([wskazniki(g).assign(sym=s) for s, g in Dx.groupby("sym", sort=True)],
                      ignore_index=True)
        P = lambda k: W.pivot(index="timestamp", columns="sym", values=k).sort_index()[kol]
        CE, LO, AT, ATP, SG = P("c"), P("l"), P("atr"), P("atrp"), P("fs")
        pct = ATP.rank(axis=1, pct=True)
        ryn = (1 + CE.pct_change().mean(axis=1)).cumprod()
        c, l, atr = CE.to_numpy(), LO.to_numpy(), AT.to_numpy()
        sg, pc, mi = SG.fillna(False).to_numpy(bool), pct.to_numpy(), ryn.to_numpy()
        n = c.shape[0]
        t = np.arange(320, n - HZ - 2)
        syg = sg[t] & (pc[t] >= PROG_ATR) & np.isfinite(atr[t]) & (atr[t] > 0)
        bez = l[t + 1] > (c[t] - PROG_COFKI * atr[t])
        L0 = c[t] - GLEB * atr[t]
        wszedl = np.zeros_like(syg)
        for k in range(1, 25):
            wszedl |= l[t + k] <= L0 * (1 - OST)
        r = ((c[t + HZ] / c[t] - 1) * 100
             - (mi[t + HZ, None] / mi[t, None] - 1) * 100) - KOSZT
        kand = syg & bez & ~wszedl & np.isfinite(r)
        # polspread per MONETA, rozlozony na macierz
        ps = np.array([SP.get(s, SP.median()) for s in kol], dtype=float)
        PS = np.broadcast_to(ps, r.shape)

        print("\n" + "=" * 92, flush=True)
        print(f"{nazwa} — kandydat momentum, {int(kand.sum()):,} transakcji", flush=True)
        print("=" * 92, flush=True)
        print(f"  polspread uzytych monet: mediana {np.median(PS[kand]):.4f}%  "
              f"95. percentyl {np.percentile(PS[kand],95):.4f}%  "
              f"maks {PS[kand].max():.4f}%", flush=True)
        print(f"\n  {'wariant kosztu wejscia':<44} {'sr/tx':>8} {'LACZNIE':>9} "
              f"{'wobec zera':>11}", flush=True)
        r0 = r[kand]
        baza = r0.mean()
        for naz, dod in (("bez dodatkowego kosztu (jak dotad)", np.zeros_like(PS)),
                         ("polspread PER MONETE", PS),
                         ("polspread + 0,02% (taker-maker)", PS + 0.02),
                         ("polspread + 0,04%", PS + 0.04),
                         ("polspread x3 (panika) + 0,02%", PS * 3 + 0.02),
                         ("polspread x5 (panika) + 0,04%", PS * 5 + 0.04),
                         ("plaskie 0,10% (pesymizm)", np.full_like(PS, 0.10)),
                         ("plaskie 0,25% (prog padniecia)", np.full_like(PS, 0.25))):
            rr = r[kand] - dod[kand]
            print(f"  {naz:<44} {rr.mean():>+8.3f} {rr.sum():>+9.0f} "
                  f"{rr.mean()/baza-1:>+10.1%}", flush=True)
        # po latach dla wariantu realistycznego
        # UWAGA: `r` jest indeksowane podzbiorem `t`, nie pelnym indeksem swiec.
        # Pierwsza wersja brala rok z CE.index (33 037) i probowala rozlozyc go
        # na (32 691, 98) — stad ValueError. Rok musi byc wziety PO `t`.
        rok = pd.to_datetime(CE.index[t]).year.to_numpy()
        ROK = np.broadcast_to(rok[:, None], r.shape)
        rr = r[kand] - (PS[kand] + 0.02)
        print(f"\n  wariant realistyczny (polspread + 0,02%) po latach:", flush=True)
        for y in np.unique(ROK[kand]):
            m = ROK[kand] == y
            print(f"     {y}  {int(m.sum()):>7,} tx  sr {rr[m].mean():>+7.3f}", flush=True)


if __name__ == "__main__":
    main()
