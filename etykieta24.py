#!/usr/bin/env python3
"""ETYKIETA 24 H DLA HYBRYDY (2026-11-02, punkt 3: "zrob test z punktu 3").

Hybryda uczy sie dzis r_1.5_1.5_6_L (cel/stop 1,5 rozstepu w 6 h), a pieniadz robi wyjscie po czasie 24 h.
Tu dla zbioru hybrydy liczymy r_99.0_99.0_24_L = (zamkniecie po 24 h - zamkniecie swiecy sygnalu) / rozstep, tym samym
wyniki_sciezki i tym samym rozstepem co etykieta 6 h (cel/stop 99 = nieosiagalne -> czyste wyjscie po czasie).
Kontrola: ta sama sciezka odtwarza r_1.5_1.5_6_L ze zbioru (musi wyjsc ~0 roznic), inaczej przerywa.
Uzycie: HAI_ROOT=/root/ProjektHAI python etykieta24.py zbior.parquet etykieta24.parquet"""
import os, sys
import numpy as np, pandas as pd
TU = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(TU, "hai_common_kod")); sys.path.insert(0, TU)
import poszukiwania as PZ
import hai_common.ml_trainer as mt


def main(zbior, wyj):
    Z = pd.read_parquet(zbior, columns=["symbol", "_t", "r_1.5_1.5_6_L"])
    czesci, rozn = [], []
    for s, g in Z.groupby("symbol", sort=False):
        o = pd.read_parquet(f"{PZ.ROOT}/data_warehouse/ohlcv/binance/1h/{s}.parquet")
        o["timestamp"] = pd.to_datetime(o["timestamp"]); o = o.drop_duplicates("timestamp").sort_values("timestamp").reset_index(drop=True)
        c, h, l = (o[k].values.astype(float) for k in ("close", "high", "low"))
        atr = mt.calc_atr(h, l, c, mt.ATR_PERIOD)
        idx = pd.Series(np.arange(len(o)), index=o["timestamp"]).reindex(pd.to_datetime(g["_t"])).values
        m = ~np.isnan(idx); ii = idx[m].astype(int)
        r6 = PZ.wyniki_sciezki(c, h, l, atr, 1.5, 1.5, 6, 1)[ii]
        r24 = np.full(len(g), np.nan); r24[m] = PZ.wyniki_sciezki(c, h, l, atr, 99.0, 99.0, 24, 1)[ii]
        stare = g["r_1.5_1.5_6_L"].values[m]; ok = np.isfinite(stare) & np.isfinite(r6)
        rozn.append((s, ok.sum(), int((np.abs(r6[ok] - stare[ok]) > 1e-3).sum())))
        czesci.append(pd.DataFrame({"symbol": s, "_t": g["_t"].values, "r_99.0_99.0_24_L": r24.astype(np.float32)}))
    R = pd.DataFrame(rozn, columns=["sym", "n", "rozne"])
    print(f"kontrola 6 h: {R.n.sum():,} wierszy, roznych {R.rozne.sum():,} ({R.rozne.sum() / R.n.sum():.4%}); "
          f"najgorsze: {R.sort_values('rozne').tail(3).values.tolist()}", flush=True)
    assert R.rozne.sum() / R.n.sum() < 0.001, "etykieta 6 h NIE odtworzona — sciezka/rozstep inne niz w zbiorze"
    E = pd.concat(czesci, ignore_index=True)
    print(f"r_99.0_99.0_24_L: {E.iloc[:, 2].notna().sum():,} wierszy, srednia {E.iloc[:, 2].mean():+.3f}, >0 {(E.iloc[:, 2] > 0).mean():.1%}")
    E.to_parquet(wyj, index=False)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
