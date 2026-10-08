#!/usr/bin/env python3
"""TAIL GAP — czy prawy ogon ma PRZEWIDYWALNA strukture. Wersja WEKTOROWA.

Pytanie: czy informacja dostepna W CHWILI t podnosi czestosc ekstremalnie
dodatnich nadwyzek ponad kontrole — po odjeciu efektu liczby prob i korelacji
przekroju?

Powstalo po dwoch odrzuceniach:
  * Oracle Gap odpadl, bo wyrocznia na SZUMIE (+18,2%) bila prawdziwa (+17,0%) —
    maksimum z 98 losowan jest duze niezaleznie od przewidywalnosci;
  * model rankingowy odpadl, bo korelacja rangowa ATR z nadwyzka to -0,056
    przy DODATNIM pieniadzu — ranking optymalizowalby pod prad.

DWIE KONTROLE, bo jedna nie wystarcza:
  1. losowa moneta W TEJ SAMEJ GODZINIE — usuwa efekt godziny (w godzinie krachu
     wiele monet wpada w ogon naraz, wiec selektor trafiajacy w GODZINY, a nie
     w monety, wygladalby jak przewaga);
  2. tasowanie selektora W GODZINIE z zachowaniem LICZBY wybranych — zachowuje
     czestosc ogona tej godziny, zrywa zwiazek moneta-selektor.

Pierwsza wersja liczyla kontrole petla po godzinach: 52 mln iteracji, 45-75 min
bez widocznego postepu. Tu to samo jest zrobione macierzowo (ranga z losowej
macierzy), czyli sekundy.
"""
import os
import sys

import numpy as np
import pandas as pd

PROGI = (3.0, 5.0, 8.0, 10.0)
HORYZONTY = (24, 72)
LOSOWAN = 500
MIN_MONET = 40


def wskazniki(g: pd.DataFrame):
    """Rozstep 14 h (nasz 'ATR') i sygnal F+S — 1:1 z doktryna."""
    g = g.sort_values("timestamp")
    H, L, C, V = g.high, g.low, g.close, g.volume
    atr = (H.rolling(14).max() - L.rolling(14).min())
    sr = C.rolling(20).mean(); od = C.rolling(20).std()
    bbw = (4 * od) / sr * 100
    bmed = bbw.rolling(720, min_periods=240).median()
    tk = (H.rolling(9).max() + L.rolling(9).min()) / 2
    kj = (H.rolling(26).max() + L.rolling(26).min()) / 2
    sa = ((tk + kj) / 2).shift(26)
    sb = ((H.rolling(52).max() + L.rolling(52).min()) / 2).shift(26)
    kud = pd.concat([sa, sb], axis=1).min(axis=1)
    d = C.diff()
    zy = d.clip(lower=0).rolling(14).mean(); stl = (-d.clip(upper=0)).rolling(14).mean()
    rsi = 100 - 100 / (1 + zy / stl.replace(0, np.nan))
    vz = (V - V.rolling(168).mean()) / V.rolling(168).std()
    mn24 = L.rolling(24).min().shift(1)
    swd = ((L < mn24) & (C > mn24)).rolling(3, min_periods=1).max().shift(1).fillna(0) > 0
    poz4 = ((rsi < 40).astype(int) + (C < kud).astype(int)
            + (tk <= kj).astype(int) + (vz > 1.0).astype(int))
    return pd.DataFrame({"timestamp": g.timestamp.values, "close": C.values,
                         "atrp": (atr / C * 100).values,
                         "fs": ((bbw > bmed) & (poz4 >= 2) & swd).values})


def losowa_maska(ile_w_rzedzie, wazne, rng):
    """Dla kazdego rzedu losuje DOKLADNIE `ile_w_rzedzie` kolumn z `wazne`.
    Macierzowo: ranga losowych liczb, nieważne kolumny wypchniete na koniec."""
    U = rng.random(wazne.shape)
    U[~wazne] = np.inf
    rangi = U.argsort(axis=1).argsort(axis=1)
    return rangi < ile_w_rzedzie[:, None]


def main():
    plik = sys.argv[1] if len(sys.argv) > 1 else "swiece98.parquet"
    D = pd.read_parquet(plik)
    D["timestamp"] = pd.to_datetime(D.timestamp)
    print(f"wczytane: {D.sym.nunique()} monet, {len(D):,} wierszy", flush=True)

    W = [wskazniki(g).assign(sym=s) for s, g in D.groupby("sym", sort=True)]
    W = pd.concat(W, ignore_index=True)
    CE = W.pivot(index="timestamp", columns="sym", values="close").sort_index()
    AT = W.pivot(index="timestamp", columns="sym", values="atrp").reindex(CE.index)
    SG = W.pivot(index="timestamp", columns="sym", values="fs").reindex(CE.index).fillna(False)
    print(f"przekroj: {CE.shape[0]:,} godzin x {CE.shape[1]} monet", flush=True)

    rng = np.random.default_rng(7)
    rA = AT.rank(axis=1, pct=True)

    for hz in HORYZONTY:
        R = (CE.shift(-hz) / CE - 1) * 100
        NAD = R.sub(R.mean(axis=1), axis=0)
        ok = NAD.notna().sum(axis=1) >= MIN_MONET
        N = NAD[ok].to_numpy(dtype=np.float32)
        Dc = rA[ok].to_numpy(dtype=np.float32)
        Sg = SG[ok].to_numpy(dtype=bool)
        wazne = np.isfinite(N)
        godzin = N.shape[0]

        m_dec = wazne & (Dc > 0.9)
        m_fs = wazne & Sg
        # ATR #1 w godzinie, macierzowo
        tmp = np.where(wazne, Dc, -np.inf)
        m_jeden = np.zeros_like(wazne)
        m_jeden[np.arange(godzin), tmp.argmax(axis=1)] = True
        m_jeden &= wazne

        print("\n" + "=" * 104, flush=True)
        print(f"TAIL GAP, horyzont {hz} h — {godzin:,} godzin, "
              f"{int(wazne.sum()):,} par moneta-godzina", flush=True)
        print("=" * 104, flush=True)

        for prog in PROGI:
            T = wazne & (N > prog)
            baza = T.sum() / wazne.sum()
            print(f"\n  prog nadwyzki > {prog:.0f}%   czestosc bazowa {baza:.3%}", flush=True)
            print(f"    {'selektor':<20} {'n':>10} {'czestosc':>9} {'wobec bazy':>11} "
                  f"{'kontrola':>10} {'5-95% kontroli':>18} {'bije w':>7}", flush=True)
            for naz, m in (("gorny decyl ATR", m_dec), ("ATR #1", m_jeden),
                           ("sygnal F+S", m_fs)):
                if m.sum() == 0:
                    continue
                p = (T & m).sum() / m.sum()
                k = m.sum(axis=1)
                kontr = np.empty(LOSOWAN)
                for j in range(LOSOWAN):
                    mk = losowa_maska(k, wazne, rng)
                    kontr[j] = (T & mk).sum() / max(mk.sum(), 1)
                print(f"    {naz:<20} {int(m.sum()):>10,} {p:>8.3%} {p/baza:>10.2f}x "
                      f"{kontr.mean():>9.3%} [{np.percentile(kontr,5):.3%}"
                      f" .. {np.percentile(kontr,95):.3%}] {(p > kontr).mean():>6.0%}",
                      flush=True)


if __name__ == "__main__":
    main()
