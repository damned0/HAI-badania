#!/usr/bin/env python3
"""CEL 2,0 ATR — pelna procedura kontrolna (2026-10-08).

Z pomiaru stopow wyszlo, ze cel 2,0 ATR jest JEDYNYM wariantem wyjscia, ktory
nie traci wobec zegara 24 h: +2,373 wobec +2,342, odpala w 12,9%, prawy ogon
nawet nieznacznie lepszy. To +1,3%, czyli w granicach szumu — i wlasnie dlatego
nie wolno z tym nic robic bez kontroli.

CZTERY KONTROLE, dopasowane do tego, ze to regula WYJSCIA, nie wejscia:

  1. LOSOWA GODZINA WYJSCIA. Dla tego samego odsetka transakcji, ktore cel
     trafil, wychodzimy w LOSOWEJ godzinie z 24. Odpowiada na pytanie: czy
     wartosc jest w POZIOMIE celu, czy w samym fakcie wczesniejszego wyjscia.
     To jest kluczowa kontrola — wczesniejsze wyjscie skraca ekspozycje i samo
     w sobie zmienia wynik.
  2. LOSOWY POZIOM CELU. Cel stawiany na losowej wielokrotnosci ATR dobranej
     tak, by trafial z ta sama czestoscia. Odpowiada: czy 2,0 jest szczegolne.
  3. DRUGI WSZECHSWIAT — 98 granych wobec 133 z magazynu.
  4. OKNA KROCZACE — 9 okien.

BEZ PULAPKI KOLEJNOSCI: cel sam, bez stopa, nie ma z czym kolidowac wewnatrz
godziny — szczyt swiecy godzinowej jest prawdziwym szczytem tej godziny, wiec
"czy cel zostal dotkniety" liczymy dokladnie. To wazna roznica wobec wariantow
z TP i SL naraz, gdzie kolejnosci nie znamy.
"""
import sys

import numpy as np
import pandas as pd

KOSZT, HZ, GLEB, OST, PROG_ATR = 0.0885, 24, 2.0, 0.0005, 0.40
MNOZNIKI = (1.0, 1.5, 2.0, 2.5, 3.0, 4.0)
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
    return pd.DataFrame({"timestamp": g.timestamp.values, "c": C.values, "h": H.values,
                         "l": L.values, "atr": atr.values, "atrp": (atr / C * 100).values,
                         "fs": ((bbw > bmed) & (poz4 >= 2) & swd).values})


def ksiega(D, kolumny):
    W = pd.concat([wskazniki(g).assign(sym=s) for s, g in D.groupby("sym", sort=True)],
                  ignore_index=True)
    P = lambda k: W.pivot(index="timestamp", columns="sym", values=k).sort_index()[kolumny]
    CE, HI, LO, AT, ATP, SG = P("c"), P("h"), P("l"), P("atr"), P("atrp"), P("fs")
    pct = ATP.rank(axis=1, pct=True)
    ryn = (1 + P("c").pct_change().mean(axis=1)).cumprod()
    c, h, l, atr = CE.to_numpy(), HI.to_numpy(), LO.to_numpy(), AT.to_numpy()
    sg, pc, mi = SG.fillna(False).to_numpy(bool), pct.to_numpy(), ryn.to_numpy()
    n = c.shape[0]
    t = np.arange(320, n - HZ - 26)
    b = sg[t] & (pc[t] >= PROG_ATR) & np.isfinite(atr[t]) & (atr[t] > 0)
    L0 = c[t] - GLEB * atr[t]
    fk = np.full(b.shape, -1, dtype=np.int16)
    for k in range(1, 25):
        j = (fk < 0) & b & (l[t + k] <= L0 * (1 - OST))
        fk[j] = k
    we = fk > 0
    gi, gj = np.where(we)
    tw = t[gi] + fk[we]
    H24 = np.stack([h[tw + k, gj] for k in range(1, HZ + 1)], axis=1)
    C24 = np.stack([c[tw + k, gj] for k in range(1, HZ + 1)], axis=1)
    return dict(cena_we=L0[we], atr_we=atr[t][we], H24=H24, C24=C24,
                mi=mi, tw=tw, czas=CE.index[tw])


def main():
    D = pd.read_parquet(sys.argv[1] if len(sys.argv) > 1 else "swiece_pelne.parquet")
    D["timestamp"] = pd.to_datetime(D.timestamp)
    grane = sorted(D[D.grana].sym.unique()); wszystkie = sorted(D.sym.unique())
    rng = np.random.default_rng(23)

    for nazwa, kol, Dx in (("98 GRANYCH", grane, D[D.grana]),
                           ("133 Z MAGAZYNU", wszystkie, D)):
        K = ksiega(Dx, kol)
        cw, aw, H24, C24, mi, tw, czas = (K["cena_we"], K["atr_we"], K["H24"],
                                          K["C24"], K["mi"], K["tw"], K["czas"])
        N = len(cw)
        rynek = (mi[tw + HZ] / mi[tw] - 1) * 100
        wy = lambda cena, rm: ((cena / cw - 1) * 100 - rm) - KOSZT
        r0 = wy(C24[:, -1], rynek)
        print("\n" + "=" * 96, flush=True)
        print(f"{nazwa} — {len(kol)} monet, {N:,} wypelnionych zlecen", flush=True)
        print("=" * 96, flush=True)
        print(f"  ODNIESIENIE zegar 24 h: sr {r0.mean():+.3f}  "
              f"LACZNIE {r0.sum():+.0f}", flush=True)
        print(f"\n  {'cel':<10} {'sr/tx':>8} {'LACZNIE':>9} {'odpala':>7} "
              f"{'wobec zegara':>13}", flush=True)
        wyniki = {}
        for m in MNOZNIKI:
            cel = cw + m * aw
            tr = H24 >= cel[:, None]
            u = tr.any(1); p = np.where(u, tr.argmax(1), HZ - 1)
            rm = (mi[tw + p + 1] / mi[tw] - 1) * 100
            r = wy(np.where(u, cel, C24[:, -1]), np.where(u, rm, rynek))
            wyniki[m] = (r, u)
            print(f"  {m:<10.1f} {r.mean():>+8.3f} {r.sum():>+9.0f} {u.mean():>6.1%} "
                  f"{r.sum()/r0.sum()-1:>+12.1%}", flush=True)

        r2, u2 = wyniki[2.0]
        czesc = u2.mean()
        # 1. LOSOWA GODZINA WYJSCIA dla tego samego odsetka
        k1 = np.empty(LOSOWAN)
        for j in range(LOSOWAN):
            u = rng.random(N) < czesc
            g = rng.integers(0, HZ, N)
            rm = (mi[tw + g + 1] / mi[tw] - 1) * 100
            k1[j] = wy(np.where(u, C24[np.arange(N), g], C24[:, -1]),
                       np.where(u, rm, rynek)).mean()
        print(f"\n  1. LOSOWA GODZINA WYJSCIA (ten sam odsetek {czesc:.1%})", flush=True)
        print(f"     cel 2,0 {r2.mean():+.3f}   kontrola {k1.mean():+.3f} "
              f"[{np.percentile(k1,5):+.3f} .. {np.percentile(k1,95):+.3f}]   "
              f"bije w {(r2.mean() > k1).mean():.0%}", flush=True)
        # 2. LOSOWY POZIOM CELU o tej samej czestosci trafien
        k2 = np.empty(LOSOWAN)
        for j in range(LOSOWAN):
            mm = rng.uniform(0.5, 4.0, N)
            cel = cw + mm * aw
            tr = H24 >= cel[:, None]
            u = tr.any(1); p = np.where(u, tr.argmax(1), HZ - 1)
            rm = (mi[tw + p + 1] / mi[tw] - 1) * 100
            k2[j] = wy(np.where(u, cel, C24[:, -1]), np.where(u, rm, rynek)).mean()
        print(f"  2. LOSOWY POZIOM CELU (0,5-4,0 ATR na transakcje)", flush=True)
        print(f"     cel 2,0 {r2.mean():+.3f}   kontrola {k2.mean():+.3f} "
              f"[{np.percentile(k2,5):+.3f} .. {np.percentile(k2,95):+.3f}]   "
              f"bije w {(r2.mean() > k2).mean():.0%}", flush=True)
        # 4. OKNA
        gr = pd.date_range(czas.min(), czas.max(), periods=OKIEN + 1)
        print(f"  4. OKNA KROCZACE", flush=True)
        dobre = 0
        for i in range(OKIEN):
            m = (czas >= gr[i]) & (czas < gr[i + 1])
            if m.sum() < 30:
                continue
            a, b = r2[m].mean(), r0[m].mean()
            dobre += a > b
            print(f"     {gr[i]:%Y-%m-%d}  {int(m.sum()):>5} tx  cel {a:>+7.3f}  "
                  f"zegar {b:>+7.3f}  {'CEL' if a > b else 'zegar'}", flush=True)
        print(f"     okien gdzie CEL lepszy: {dobre}/{OKIEN}", flush=True)


if __name__ == "__main__":
    main()
