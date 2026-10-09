#!/usr/bin/env python3
"""PRAWY OGON jako DRUGA NOGA (long). Czy ATR-ranking daje PIENIĄDZ, nie tylko częstość.

tail_gap.py pokazał, że ATR #1 podnosi CZĘSTOŚĆ prawego ogona 6,79x (próg +10%/24h).
Ale częstość to nie PnL: wysokie ATR ma GORSZĄ medianę (decyl 10: mediana -0,62%,
średnia +0,45%). Tu mierzymy, czy 'kup najwyższy ATR, trzymaj 24h' daje dodatnią
średnią PO kosztach i czy bije losową monetę — a nie tylko ogon.

Strategie (wejście rynkowe po close, trzymanie 24h, zwrot PONAD rynek):
  ATR #1      — jedna moneta o najwyższym ATR% w godzinie
  top decyl   — wszystkie monety z górnego decyla ATR%, równa waga
  F+S         — sygnał doktryny (odniesienie: doktryna unika ogona)

Kontrola: losowa moneta w TEJ SAMEJ godzinie (ta sama liczebność).
"""
import sys
import numpy as np
import pandas as pd

HZ = 24

def wskazniki(g):
    g = g.sort_values("timestamp")
    H, L, C, V = g.high, g.low, g.close, g.volume
    atr = (H.rolling(14).max() - L.rolling(14).min())
    sr = C.rolling(20).mean(); od = C.rolling(20).std()
    bbw = (4 * od) / sr * 100
    bmed = bbw.rolling(720, min_periods=240).median()
    tk = (H.rolling(9).max() + L.rolling(9).min()) / 2
    kj = (H.rolling(26).max() + L.rolling(26).min()) / 2
    sa = ((tk + kj) / 2).shift(26); sb = ((H.rolling(52).max() + L.rolling(52).min()) / 2).shift(26)
    kud = pd.concat([sa, sb], axis=1).min(axis=1)
    d = C.diff(); zy = d.clip(lower=0).rolling(14).mean(); stl = (-d.clip(upper=0)).rolling(14).mean()
    rsi = 100 - 100 / (1 + zy / stl.replace(0, np.nan))
    vz = (V - V.rolling(168).mean()) / V.rolling(168).std()
    mn24 = L.rolling(24).min().shift(1)
    swd = ((L < mn24) & (C > mn24)).rolling(3, min_periods=1).max().shift(1).fillna(0) > 0
    poz4 = ((rsi < 40).astype(int) + (C < kud).astype(int) + (tk <= kj).astype(int) + (vz > 1.0).astype(int))
    fs = (bbw > bmed) & (poz4 >= 2) & swd
    return pd.DataFrame({"timestamp": g.timestamp.values, "close": C.values,
                         "atrp": (atr / C * 100).values, "fs": fs.values})

def main():
    plik = sys.argv[1] if len(sys.argv) > 1 else "swiece_pelne.parquet"
    D = pd.read_parquet(plik); D["timestamp"] = pd.to_datetime(D.timestamp)
    print(f"monet {D.sym.nunique()} | {len(D):,} wierszy | "
          f"{D.timestamp.min():%Y-%m-%d}..{D.timestamp.max():%Y-%m-%d}", flush=True)

    W = [wskazniki(g).assign(sym=s) for s, g in D.groupby("sym", sort=True)]
    W = pd.concat(W, ignore_index=True)
    CE = W.pivot(index="timestamp", columns="sym", values="close").sort_index()
    AT = W.pivot(index="timestamp", columns="sym", values="atrp").reindex(CE.index)
    SG = W.pivot(index="timestamp", columns="sym", values="fs").reindex(CE.index).fillna(False)
    years = CE.index.year.to_numpy()
    print(f"przekrój: {CE.shape[0]:,} godzin x {CE.shape[1]} monet", flush=True)

    rng = np.random.default_rng(7)
    R = (CE.shift(-HZ) / CE - 1) * 100
    NAD = R.sub(R.mean(axis=1), axis=0)              # zwrot ponad rynek
    ok = NAD.notna().sum(axis=1) >= 40
    N = NAD[ok].to_numpy(dtype=np.float32)
    wazne = np.isfinite(N)
    rA = AT[ok].rank(axis=1, pct=True).to_numpy(dtype=np.float32)
    fs = SG[ok].to_numpy(dtype=bool)
    yr = years[ok]
    godzin = N.shape[0]

    tmp = np.where(wazne, rA, -np.inf)
    m1 = np.zeros_like(wazne)
    m1[np.arange(godzin), tmp.argmax(axis=1)] = True
    m1 &= wazne
    m_dec = wazne & (rA > 0.9)
    m_fs = wazne & fs

    def stat(mask, etyk):
        v = N[mask]
        if len(v) == 0: return
        print(f"  {etyk:<22} n={len(v):>7,}  sr={np.nanmean(v):>+7.3f}%  "
              f"med={np.nanmedian(v):>+7.3f}%  WR={(v>0).mean()*100:>5.1f}%  "
              f"p90={np.nanpercentile(v,90):>+6.2f}  p10={np.nanpercentile(v,10):>+6.2f}")

    print("\n" + "="*100)
    print(f"ZWROT PONAD RYNEK, {HZ} h, wejście rynkowe po close (bez kosztu taker)")
    print("="*100)
    stat(m1, "ATR #1")
    stat(m_dec, "top decyl ATR")
    stat(m_fs, "F+S (doktryna)")
    # kontrola losowa (ta sama liczebność co top1 i top decyl)
    for naz, m in (("ATR #1", m1), ("top decyl", m_dec)):
        k = m.sum(axis=1)
        kontr = []
        for _ in range(200):
            U = rng.random(wazne.shape); U[~wazne] = np.inf
            rk = U.argsort(axis=1).argsort(axis=1)
            mk = rk < k[:, None]
            kontr.append(np.nanmean(N[mk]))
        kontr = np.array(kontr)
        print(f"  kontrola losowa '{naz}': {np.mean(kontr):+.3f}%  [5-95%: "
              f"{np.percentile(kontr,5):+.3f}..{np.percentile(kontr,95):+.3f}]  "
              f"bije w {(np.nanmean(N[m])>kontr).mean()*100:.0f}%")

    # po latach: srednia per godzina, potem srednia godzin w roku (zeby NIE faworyzowac
    # godzin z wieloma monetami w decylu)
    print("\n  po latach (ATR #1):  " + "  ".join(
        f"{y}:{np.nanmean(N[m1][yr==y]):+.2f}" for y in sorted(set(yr))))
    dek_yr = []
    for y in sorted(set(yr)):
        mrow = m_dec[yr == y]
        dek_yr.append(f"{y}:{np.nanmean(np.where(mrow, N[yr==y], np.nan)):.2f}")
    print("  po latach (top decyl):" + "  ".join(dek_yr))

if __name__ == "__main__":
    main()
