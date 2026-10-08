#!/usr/bin/env python3
"""STOP REAGUJACY NA TEMPO, nie na poziom (2026-10-08).

PYTANIE WLASCICIELA: silnik skanuje co 5 minut, wiec niech stop reaguje na
biezaco — gdy moneta zaczyna MOCNO spadac, wtedy wychodzimy, a nie na stalym
poziomie, zeby nie lapalo kazdej jednej.

CO JUZ WIEMY I CZEGO NIE POWTARZAMY: stopy STALE sa zmierzone i niszcza przewage
(28.09: "wyjscie 24 h bije 10 alternatyw doktrynalnych; stopy niszcza, cel scina
prawy ogon"; 16.09: "stop-loss niszczy alfe"). Ale tam chodzilo o POZIOM —
"wyjdz, gdy cena spadnie o X". Tutaj pytamy o TEMPO — "wyjdz, gdy cena spada
SZYBKO". To inna rzecz i nie byla mierzona.

UCZCIWE OGRANICZENIE DANYCH, bez ktorego wynik klamie: mamy swiece GODZINOWE.
Dolek swiecy godzinowej jest prawdziwym dolkiem tej godziny, wiec "czy poziom
zostal dotkniety" liczymy dokladnie. Czego NIE wiemy, to KOLEJNOSCI zdarzen
wewnatrz godziny — przy TP i SL naraz nie da sie powiedziec, ktory byl pierwszy.
Dlatego przy wariantach z TP podajemy OBIE skrajnosci: najpierw SL (pesymizm)
i najpierw TP (optymizm). Reakcja co 5 minut wymagalaby swiec 5-minutowych,
ktorych jeszcze nie mamy — wiec to jest DOLNA granica rozdzielczosci, nie
odwzorowanie silnika.
"""
import sys

import numpy as np
import pandas as pd

KOSZT, HZ, GLEB, OST, PROG_ATR = 0.0885, 24, 2.0, 0.0005, 0.40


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
    return pd.DataFrame({"timestamp": g.timestamp.values, "c": C.values, "h": H.values,
                         "l": L.values, "atr": atr.values, "atrp": (atr / C * 100).values,
                         "fs": ((bbw > bmed) & (poz4 >= 2) & swd).values})


def main():
    D = pd.read_parquet(sys.argv[1] if len(sys.argv) > 1 else "swiece_pelne.parquet")
    D["timestamp"] = pd.to_datetime(D.timestamp)
    D = D[D.grana]
    W = pd.concat([wskazniki(g).assign(sym=s) for s, g in D.groupby("sym", sort=True)],
                  ignore_index=True)
    P = lambda k: W.pivot(index="timestamp", columns="sym", values=k).sort_index()
    CE, HI, LO, AT, ATP, SG = P("c"), P("h"), P("l"), P("atr"), P("atrp"), P("fs")
    SG = SG.fillna(False).astype(bool)
    pct = ATP.rank(axis=1, pct=True)
    ryn = (1 + CE.pct_change().mean(axis=1)).cumprod()
    c, h, l, atr = CE.to_numpy(), HI.to_numpy(), LO.to_numpy(), AT.to_numpy()
    sg, pc, mi = SG.to_numpy(), pct.to_numpy(), ryn.to_numpy()
    n = c.shape[0]
    print(f"wczytane: {CE.shape[1]} monet granych, {n:,} godzin", flush=True)

    # --- ksiega WYPELNIONYCH zlecen doktryny
    t = np.arange(320, n - HZ - 26)
    baza = sg[t] & (pc[t] >= PROG_ATR) & np.isfinite(atr[t]) & (atr[t] > 0)
    L0 = c[t] - GLEB * atr[t]
    fk = np.full(baza.shape, -1, dtype=np.int16)
    for k in range(1, 25):
        j = (fk < 0) & baza & (l[t + k] <= L0 * (1 - OST))
        fk[j] = k
    we = fk > 0
    gi, gj = np.where(we)                      # indeks godziny sygnalu, moneta
    tw = t[gi] + fk[we]                        # godzina WEJSCIA
    cena_we = L0[we]
    atr_we = atr[t][we]
    print(f"wypelnionych zlecen: {len(tw):,}", flush=True)

    # sciezka 24 h po wejsciu
    H24 = np.stack([h[tw + k, gj] for k in range(1, HZ + 1)], axis=1)
    L24 = np.stack([l[tw + k, gj] for k in range(1, HZ + 1)], axis=1)
    C24 = np.stack([c[tw + k, gj] for k in range(1, HZ + 1)], axis=1)
    rynek = (mi[tw + HZ] / mi[tw] - 1) * 100

    def wynik(cena_wy, rm):
        return ((cena_wy / cena_we - 1) * 100 - rm) - KOSZT

    def rap(naz, r, ile_stop=None):
        lata = " ".join(f"{y}:{v:+.2f}" for y, v in
                        pd.Series(r).groupby(pd.to_datetime(CE.index[tw]).year).mean().items())
        extra = f"  stop uzyty {ile_stop/len(r):>5.1%}" if ile_stop is not None else ""
        print(f"  {naz:<36} {r.mean():>+7.3f} {np.median(r):>+8.3f} "
              f"{(r > 0).mean():>6.1%} {r.sum():>+9.0f} {np.percentile(r,5):>+8.2f} "
              f"{np.percentile(r,95):>+8.2f}{extra}", flush=True)

    print(f"\n  {'wariant wyjscia':<36} {'sr/tx':>7} {'mediana':>8} {'WR':>6} "
          f"{'LACZNIE':>9} {'5% ogon':>8} {'95% ogon':>8}", flush=True)
    # 0. ODNIESIENIE: zegar 24 h
    r0 = wynik(C24[:, -1], rynek)
    rap("ODNIESIENIE: zegar 24 h", r0)

    # 1. STOP STALY na poziomie k x ATR pod wejsciem (to, co juz wiemy)
    for k in (0.5, 1.0, 1.5, 2.0):
        prog = cena_we - k * atr_we
        tr = L24 <= prog[:, None]
        pierwszy = np.where(tr.any(1), tr.argmax(1), HZ - 1)
        uzyty = tr.any(1)
        cena_wy = np.where(uzyty, prog, C24[:, -1])
        rm = (mi[tw + pierwszy + 1] / mi[tw] - 1) * 100
        rap(f"STOP STALY {k} ATR", wynik(cena_wy, np.where(uzyty, rm, rynek)),
            uzyty.sum())

    # 2. STOP NA TEMPO: wyjdz, gdy w JEDNEJ godzinie spadek > v x ATR
    for v in (0.5, 0.75, 1.0, 1.5):
        spadek = (C24 - np.concatenate([cena_we[:, None], C24[:, :-1]], axis=1))
        szybki = spadek < -v * atr_we[:, None]
        pierwszy = np.where(szybki.any(1), szybki.argmax(1), HZ - 1)
        uzyty = szybki.any(1)
        cena_wy = C24[np.arange(len(tw)), pierwszy]
        rm = (mi[tw + pierwszy + 1] / mi[tw] - 1) * 100
        rap(f"STOP NA TEMPO {v} ATR / godzine",
            wynik(np.where(uzyty, cena_wy, C24[:, -1]),
                  np.where(uzyty, rm, rynek)), uzyty.sum())

    # 3. STOP NA TEMPO tylko w pierwszych 6 godzinach
    for v in (0.75, 1.0):
        spadek = (C24 - np.concatenate([cena_we[:, None], C24[:, :-1]], axis=1))
        szybki = spadek < -v * atr_we[:, None]
        szybki[:, 6:] = False
        pierwszy = np.where(szybki.any(1), szybki.argmax(1), HZ - 1)
        uzyty = szybki.any(1)
        rm = (mi[tw + pierwszy + 1] / mi[tw] - 1) * 100
        rap(f"STOP NA TEMPO {v} ATR, tylko 1-6 h",
            wynik(np.where(uzyty, C24[np.arange(len(tw)), pierwszy], C24[:, -1]),
                  np.where(uzyty, rm, rynek)), uzyty.sum())

    # 4. CEL (TP) m x ATR nad wejsciem — dwie skrajnosci kolejnosci
    for m in (1.0, 2.0, 3.0):
        cel = cena_we + m * atr_we
        tr = H24 >= cel[:, None]
        uzyty = tr.any(1)
        pierwszy = np.where(uzyty, tr.argmax(1), HZ - 1)
        rm = (mi[tw + pierwszy + 1] / mi[tw] - 1) * 100
        rap(f"CEL {m} ATR (bez stopa)",
            wynik(np.where(uzyty, cel, C24[:, -1]), np.where(uzyty, rm, rynek)),
            uzyty.sum())


if __name__ == "__main__":
    main()
