#!/usr/bin/env python3
"""KANDYDAT MOMENTUM BEZ PRZECIEKOW (2026-10-09).

Pomiar z 08.10 dal +1,099 na transakcje i trafnosc 53,7%. Przy pisaniu
instancji wyszlo, ze ta liczba zawiera DWA warunki, ktorych na zywo nie da sie
spelnic:

  1. COFKA liczona z PELNEJ godziny t+1, a wejscie po cenie z godziny t:
         cofka = (c[t] - l[t+1]) / rozstep[t]
         zwrot =  c[t+24]/c[t]
     Filtr wybiera godziny, w ktorych cena sie trzymala — i ten wzrost jest
     doliczony do zwrotu. W chwili wejscia tej informacji jeszcze nie ma.

  2. TYLKO SYGNALY, KTORYCH LIMIT SIE NIE WYPELNIL przez 24 h:
         wszedl |= l[t+k] <= limit   dla k = 1..24
     To patrzenie 24 h w przod i wycina najglebsze spadki. Na zywo kandydat
     wchodzi w t+1 i nie wie, co zrobi limit przez kolejne 23 h.

Ten skrypt rozklada oba przecieki na skladniki, zeby bylo widac, ile wnosi
kazdy, i podaje DWIE wersje wykonalne:

  WARIANT A  filtr tylko z godziny t (czyli BEZ cofki), wejscie c[t]
             — to jest to, co faktycznie gra instancja SNP, bo swieca z
               /dev/shm jest w budowie i okno cofki ma kilka minut
  WARIANT B  cofka z PELNEJ godziny t+1, ale wejscie c[t+1] i wyjscie c[t+1+24]
             — filtr uczciwy, placimy godzina ruchu

Bramki 0,80 i -10,2 byly wybrane na 2023-24, wiec ocena na 2025-26 zostaje
uczciwa proba poza okresem wyboru. Kontrole jak poprzednio: losowa o tej samej
liczbie sygnalow i 9 okien kroczacych, wszystko na okresie OCENY.

Koszt: polspread per moneta + 0,02% (taker wobec makera), wejscie RYNKOWE.
"""
import numpy as np
import pandas as pd

KOSZT, HZ, GLEB, OST, PROG_ATR, K, SLOTY = 0.0885, 24, 2.0, 0.0005, 0.40, 3, 20
LOSOWAN, OKIEN = 300, 9
GRANICA = pd.Timestamp("2025-01-01")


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
                         "rsi": rsi.values, "volz": vz.values,
                         "nad168": (C / C.rolling(168).mean() - 1).values * 100,
                         "fs": ((bbw > bmed) & (poz4 >= 2) & swd).values,
                         "warunkow": poz4.values})


def ksiega(D, kol, SP):
    """Jak w pomiarze z 08.10, ale zwraca DWA zwroty: z wejsciem w t i w t+1."""
    W = pd.concat([wskazniki(g).assign(sym=s) for s, g in D.groupby("sym", sort=True)],
                  ignore_index=True)
    P = lambda k: W.pivot(index="timestamp", columns="sym", values=k).sort_index()[kol]
    CE, LO, AT, ATP = P("c"), P("l"), P("atr"), P("atrp")
    SG = P("fs").fillna(False).astype(bool)
    pct = ATP.rank(axis=1, pct=True)
    ryn = (1 + CE.pct_change().mean(axis=1)).cumprod()
    c, l, atr = CE.to_numpy(), LO.to_numpy(), AT.to_numpy()
    sg, pc, mi = SG.to_numpy(), pct.to_numpy(), ryn.to_numpy()
    RSI, VZ, N168, WAR = (P(k).to_numpy() for k in ("rsi", "volz", "nad168", "warunkow"))
    n = c.shape[0]
    t = np.arange(320, n - HZ - 2)
    syg = sg[t] & (pc[t] >= PROG_ATR) & np.isfinite(atr[t]) & (atr[t] > 0)
    cof = (c[t] - l[t + 1]) / np.where(atr[t] > 0, atr[t], np.nan)
    L0 = c[t] - GLEB * atr[t]
    wszedl = np.zeros_like(syg)
    for k in range(1, 25):
        wszedl |= l[t + k] <= L0 * (1 - OST)
    ps = np.array([SP.get(s, SP.median()) for s in kol], float)
    kosz = np.broadcast_to(ps, (len(t), len(kol))) + KOSZT + 0.02
    # wejscie w godzinie t (cena z chwili sygnalu)
    r0 = ((c[t + HZ] / c[t] - 1) * 100
          - (mi[t + HZ, None] / mi[t, None] - 1) * 100) - kosz
    # wejscie w godzinie t+1 (po zamknieciu godziny, z ktorej czytamy cofke)
    r1 = ((c[t + 1 + HZ] / c[t + 1] - 1) * 100
          - (mi[t + 1 + HZ, None] / mi[t + 1, None] - 1) * 100) - kosz
    gi, gj = np.where(syg & np.isfinite(r0) & np.isfinite(r1) & np.isfinite(cof))
    return pd.DataFrame({
        "sym": np.array(kol)[gj], "t": CE.index[t][gi],
        "atrp": ATP.to_numpy()[t][gi, gj], "pct": pc[t][gi, gj],
        "cofka": cof[gi, gj], "rsi": RSI[t][gi, gj], "volz": VZ[t][gi, gj],
        "nad168": N168[t][gi, gj], "warunkow": WAR[t][gi, gj],
        "r0": r0[gi, gj], "r1": r1[gi, gj], "limit_wszedl": wszedl[gi, gj]})


def symuluj(x, kol_r):
    """20 slotow, jedno zlecenie na monete, trzymanie 24 h, kolejnosc po ATR."""
    x = x.sort_values(["t", "atrp"], ascending=[True, False])
    zaj, kon, out = {}, [], []
    for tw, g in x.groupby("t", sort=True):
        kon = [z for z in kon if z > tw]
        for s, r in zip(g.sym.values, g[kol_r].values):
            if zaj.get(s, pd.Timestamp.min) > tw or len(kon) >= SLOTY:
                continue
            z = tw + pd.Timedelta(hours=HZ)
            zaj[s] = z; kon.append(z); out.append((tw, s, r))
    return pd.DataFrame(out, columns=["t", "sym", "r"])


# (nazwa, maska, ktory zwrot, czy wykonalne)
WERSJE = [
    ("PRZECIEK oba (pomiar 08.10)",  lambda d: (d.cofka < 0.05) & (d.pct >= 0.80)
     & (d.nad168 <= -10.2) & ~d.limit_wszedl, "r0", False),
    ("przeciek tylko cofka",         lambda d: (d.cofka < 0.05) & (d.pct >= 0.80)
     & (d.nad168 <= -10.2), "r0", False),
    ("przeciek tylko limit",         lambda d: (d.pct >= 0.80) & (d.nad168 <= -10.2)
     & ~d.limit_wszedl, "r0", False),
    ("WARIANT A (tak gra SNP)",      lambda d: (d.pct >= 0.80) & (d.nad168 <= -10.2),
     "r0", True),
    ("WARIANT B (cofka, wejscie +1h)", lambda d: (d.cofka < 0.05) & (d.pct >= 0.80)
     & (d.nad168 <= -10.2), "r1", True),
    ("samo F+S bez bramek",          lambda d: d.pct >= 0.0, "r0", True),
]


def main():
    D = pd.read_parquet("swiece_pelne.parquet")
    D["timestamp"] = pd.to_datetime(D.timestamp)
    SP = pd.read_parquet("polspread.parquet").set_index("sym").polspread
    grane = sorted(D[D.grana].sym.unique()); wszystkie = sorted(D.sym.unique())

    for nazwa, kol, Dx in (("98 GRANYCH", grane, D[D.grana]),
                           ("133 Z MAGAZYNU", wszystkie, D)):
        kand = ksiega(Dx, kol, SP)
        kand["rg"] = kand.groupby("t").atrp.rank(ascending=False, method="first")
        kand = kand[kand.rg <= K]
        te = kand[kand.t >= GRANICA]
        dni = (te.t.max() - te.t.min()).days
        print("\n" + "=" * 114, flush=True)
        print(f"{nazwa} — OCENA na {te.t.min():%Y-%m}..{te.t.max():%Y-%m} "
              f"({len(te):,} sygnalow, {dni} dni). Bramki wybrane na 2023-24.", flush=True)
        print("=" * 114, flush=True)
        print(f"  {'wersja':<32} {'wykon.':>7} {'tx':>7} {'TxPD':>6} {'traf.':>7} "
              f"{'sr/tx':>8} {'LACZNIE':>9} {'okien+':>7}", flush=True)
        wyniki = {}
        for w, f, kr, wyk in WERSJE:
            b = symuluj(te[f(te)], kr)
            if len(b) < 50:
                print(f"  {w:<32} {'za malo transakcji':>30}", flush=True); continue
            gr = pd.date_range(b.t.min(), b.t.max(), periods=OKIEN + 1)
            dobre = sum(1 for i in range(OKIEN)
                        if ((b.t >= gr[i]) & (b.t < gr[i+1])).sum() >= 20
                        and b.r[(b.t >= gr[i]) & (b.t < gr[i+1])].mean() > 0)
            wyniki[w] = (b, f, kr)
            print(f"  {w:<32} {'TAK' if wyk else 'NIE':>7} {len(b):>7,} "
                  f"{len(b)/dni:>6.2f} {(b.r>0).mean():>6.1%} {b.r.mean():>+8.3f} "
                  f"{b.r.sum():>+9.0f} {dobre:>5}/{OKIEN}", flush=True)

        print("\n  KONTROLA LOSOWA (te same godziny, losowe sygnaly F+S, "
              f"{LOSOWAN} losowan):", flush=True)
        for w in ("WARIANT A (tak gra SNP)", "WARIANT B (cofka, wejscie +1h)"):
            if w not in wyniki:
                continue
            b, f, kr = wyniki[w]
            ile = int(f(te).sum())
            kon = np.empty(LOSOWAN)
            for j in range(LOSOWAN):
                s = symuluj(te.sample(n=min(ile, len(te)), random_state=j), kr)
                kon[j] = s.r.mean() if len(s) else np.nan
            print(f"    {w:<32} {b.r.mean():+.3f} wobec {np.nanmean(kon):+.3f} "
                  f"[{np.nanpercentile(kon,5):+.3f}..{np.nanpercentile(kon,95):+.3f}]"
                  f"  bije w {(b.r.mean()>kon).mean():.0%}", flush=True)


if __name__ == "__main__":
    main()
