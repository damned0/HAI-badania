#!/usr/bin/env python3
"""KANDYDAT MOMENTUM — pelna procedura kontrolna (2026-10-08).

CO TESTUJEMY: sygnal doktryny F+S, ktory NIE cofnal sie o 0,10 rozstepu
w pierwszej godzinie i ktorego limit 2,0 rozstepu NIE wszedl w 24 h. Wejscie
RYNKOWE w godzinie sygnalu, wyjscie zegarem 24 h.

SKAD SIE WZIAL: konsultant twierdzil, ze niewypelnione sygnaly daja +6,97 (jego
liczba z obserwatora rangi 1 jest PRAWDZIWA: 63 wiersze, srednia +6,755). Na
103 553 sygnalach doktryny wyszlo +0,023 ze znakiem odwracajacym sie miedzy
polowami — bo obserwator ma limit 0,10 ATR wazny GODZINE (wypelnialnosc 84%),
a doktryna 2,0 rozstepu na 24 h (2,9%). Jego "niewypelnione" to waski ogon
warunkowany natychmiastowym ruchem, nasze to 97% populacji.

Po przeniesieniu JEGO WARUNKU, a nie nazwy, wyszlo +0,186/tx i +44% rocznie
przez silnik. To pierwszy kandydat od tygodni, ktory przeszedl pierwszy test —
i dlatego dostaje pelna procedure, ta sama, ktora zabila 18 poprzednich.

CZTERY RZECZY, KTORYCH BRAKOWALO:
  1. KONTROLA LOSOWA — w tej samej godzinie losujemy TYLE SAMO sygnalow F+S
     i udajemy, ze to one nie mialy cofki. Odpowiada: czy warunek "brak cofki"
     wskazuje WLASCIWE monety, czy tylko wlasciwe godziny.
  2. KONTROLA DOPASOWANA — ta sama godzina i ten sam DECYL ATR, ale monety,
     ktore cofke MIALY. Odpowiada: czy to nie przebrana zmiennosc.
  3. DRUGI WSZECHSWIAT — 98 monet granych wobec 133 z magazynu. Nasza wlasna
     lekcja z 25.09: przewaga wysokiej zmiennosci ZNIKA na stalym wszechswiecie,
     wiec to nie jest formalnosc.
  4. OKNA KROCZACE — 9 okien, kazde ocenia tylko swoj odcinek czasu.
"""
import sys

import numpy as np
import pandas as pd

KOSZT = 0.0885
HZ, GLEB, PROG_COFKI, OST = 24, 2.0, 0.10, 0.0005
PROG_ATR = 0.40
LOSOWAN = 300
OKIEN = 9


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
    return pd.DataFrame({"timestamp": g.timestamp.values, "close": C.values,
                         "low": L.values, "atr": atr.values,
                         "atrp": (atr / C * 100).values,
                         "fs": ((bbw > bmed) & (poz4 >= 2) & swd).values})


def przygotuj(D):
    W = pd.concat([wskazniki(g).assign(sym=s) for s, g in D.groupby("sym", sort=True)],
                  ignore_index=True)
    P = lambda k: W.pivot(index="timestamp", columns="sym", values=k).sort_index()
    CE, LO, AT, ATP, SG = P("close"), P("low"), P("atr"), P("atrp"), P("fs")
    SG = SG.fillna(False).astype(bool)
    pct = ATP.rank(axis=1, pct=True)                      # percentyl ATR w godzinie
    ryn = (1 + CE.pct_change().mean(axis=1)).cumprod()    # indeks rownowazony
    return CE, LO, AT, ATP, SG, pct, ryn


def zbuduj(CE, LO, AT, ATP, SG, pct, ryn, kolumny):
    CE, LO, AT, ATP, SG, pct = [x[kolumny] for x in (CE, LO, AT, ATP, SG, pct)]
    c, lo, atr = CE.to_numpy(), LO.to_numpy(), AT.to_numpy()
    sg, pc = SG.to_numpy(), pct.to_numpy()
    mi = ryn.reindex(CE.index).to_numpy()
    n, m = c.shape
    t = np.arange(320, n - HZ - 2)
    sygnal = sg[t] & (pc[t] >= PROG_ATR) & np.isfinite(atr[t]) & (atr[t] > 0)
    # brak cofki 0,10 rozstepu w 1. godzinie
    bez_cofki = lo[t + 1] > (c[t] - PROG_COFKI * atr[t])
    # czy limit 2,0 wszedl w 24 h
    L = c[t] - GLEB * atr[t]
    wszedl = np.zeros_like(sygnal)
    for k in range(1, 25):
        wszedl |= lo[t + k] <= L * (1 - OST)
    # wejscie RYNKOWE w godzinie sygnalu, wyjscie po 24 h, wzgledem rynku
    r = ((c[t + HZ] / c[t] - 1) * 100
         - (mi[t + HZ, None] / mi[t, None] - 1) * 100) - KOSZT
    return dict(t=t, czas=CE.index[t], sygnal=sygnal, bez_cofki=bez_cofki,
                wszedl=wszedl, r=r, pct=pc[t])


def main():
    D = pd.read_parquet(sys.argv[1] if len(sys.argv) > 1 else "swiece_pelne.parquet")
    D["timestamp"] = pd.to_datetime(D.timestamp)
    grane = sorted(D[D.grana].sym.unique())
    wszystkie = sorted(D.sym.unique())
    print(f"wczytane: {len(wszystkie)} monet, {len(grane)} granych, "
          f"{len(D):,} wierszy", flush=True)
    baza = przygotuj(D)
    rng = np.random.default_rng(11)

    for nazwa, kol in (("98 GRANYCH (nasz wszechswiat)", grane),
                       ("133 Z MAGAZYNU (drugi wszechswiat)", wszystkie)):
        X = zbuduj(*baza, kol)
        S, B, WE, R, PC = X["sygnal"], X["bez_cofki"], X["wszedl"], X["r"], X["pct"]
        ok = np.isfinite(R)
        kand = S & B & ~WE & ok
        odrzut = S & ~B & ok                        # te z cofka
        print("\n" + "=" * 100, flush=True)
        print(f"{nazwa} — {len(kol)} monet, {int(S.sum()):,} sygnalow F+S", flush=True)
        print("=" * 100, flush=True)
        print(f"  KANDYDAT (bez cofki, limit nie wszedl) {int(kand.sum()):>8,} tx  "
              f"sr {R[kand].mean():>+7.3f}  LACZNIE {R[kand].sum():>+8.0f}", flush=True)
        print(f"  z cofka w 1. godzinie                  {int(odrzut.sum()):>8,} tx  "
              f"sr {R[odrzut].mean():>+7.3f}  LACZNIE {R[odrzut].sum():>+8.0f}", flush=True)
        print(f"  wszystkie sygnaly F+S                  {int((S&ok).sum()):>8,} tx  "
              f"sr {R[S & ok].mean():>+7.3f}", flush=True)

        # 1. KONTROLA LOSOWA — w godzinie losujemy tyle samo sygnalow
        k = (S & ok).sum(axis=1)
        kk = kand.sum(axis=1)
        wyn = np.empty(LOSOWAN)
        for j in range(LOSOWAN):
            U = rng.random(S.shape); U[~(S & ok)] = np.inf
            mk = U.argsort(axis=1).argsort(axis=1) < kk[:, None]
            wyn[j] = R[mk & (S & ok)].mean()
        print(f"\n  1. KONTROLA LOSOWA (te same godziny, losowe sygnaly F+S)", flush=True)
        print(f"     prawdziwe {R[kand].mean():+.3f}   kontrola {wyn.mean():+.3f} "
              f"[{np.percentile(wyn,5):+.3f} .. {np.percentile(wyn,95):+.3f}]   "
              f"bije w {(R[kand].mean() > wyn).mean():.0%}", flush=True)

        # 2. KONTROLA DOPASOWANA — ten sam decyl ATR, ale Z cofka
        dec = np.floor(PC * 10).clip(0, 9)
        par, prz = [], []
        for d in range(10):
            a = kand & (dec == d); b = odrzut & (dec == d)
            if a.sum() > 50 and b.sum() > 50:
                par.append(R[a].mean()); prz.append(R[b].mean())
        print(f"  2. KONTROLA DOPASOWANA (ten sam decyl ATR, monety Z cofka)", flush=True)
        print(f"     kandydat {np.mean(par):+.3f}   dopasowana {np.mean(prz):+.3f}   "
              f"roznica {np.mean(par)-np.mean(prz):+.3f}   "
              f"decyli gdzie kandydat lepszy: {sum(np.array(par)>np.array(prz))}/{len(par)}",
              flush=True)

        # 4. OKNA KROCZACE
        czas = X["czas"]
        granice = pd.date_range(czas.min(), czas.max(), periods=OKIEN + 1)
        print(f"  4. OKNA KROCZACE ({OKIEN} okien)", flush=True)
        dobre = 0
        for i in range(OKIEN):
            m = (czas >= granice[i]) & (czas < granice[i + 1])
            mm = kand & m[:, None]
            if mm.sum() < 50:
                continue
            sr = R[mm].mean(); dobre += sr > 0
            print(f"     {granice[i]:%Y-%m-%d} .. {granice[i+1]:%Y-%m-%d}  "
                  f"{int(mm.sum()):>6,} tx  sr {sr:>+7.3f}", flush=True)
        print(f"     okien dodatnich: {dobre}/{OKIEN}", flush=True)


if __name__ == "__main__":
    main()
