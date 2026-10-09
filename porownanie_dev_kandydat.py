#!/usr/bin/env python3
"""DOKTRYNA (DEV/EPV) wobec KANDYDATA na TYM SAMYM okresie 2025-26 (2026-10-09).

Dotad porownywalem jablka z gruszkami: liczby doktryny byly z 2023-26, a
kandydata z 2025-26. Tu wszystko leci na jednym okresie i z wlasciwym kosztem
dla kazdego sposobu wejscia:

  DOKTRYNA  limit 2,0 rozstepu pod cena, wazny 24 h -> koszt MAKERA (0,0885),
            bez poslizgu, bo zlecenie czeka. Wypelnia sie ~3% razy.
            Wejscie po cenie LIMITU, trzymanie 24 h OD WYPELNIENIA.
  KANDYDAT  wejscie RYNKOWE -> koszt makera + polspread monety + 0,02 (taker).

Zasady wspolne: 20 slotow, jedna pozycja/zlecenie na monete, K nowych na
godzine, kolejnosc po rozstepie malejaco (jak w silniku od 07.10).

Slot zajmuje sie dopiero przy WYPELNIENIU — oczekujace zlecenie nie kosztuje
slotu, tylko blokuje monete. Tak dziala silnik.
"""
import numpy as np
import pandas as pd

KOSZT, HZ, GLEB, OST = 0.0885, 24, 2.0, 0.0005
SLOTY, OKIEN = 20, 9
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
    szer = (bbw > bmed)
    return pd.DataFrame({"timestamp": g.timestamp.values, "c": C.values, "l": L.values,
                         "atr": atr.values, "atrp": (atr / C * 100).values,
                         "nad168": (C / C.rolling(168).mean() - 1).values * 100,
                         "f": (szer & (poz4 >= 2)).values,
                         "fs": (szer & (poz4 >= 2) & swd).values})


def macierze(D, kol):
    W = pd.concat([wskazniki(g).assign(sym=s) for s, g in D.groupby("sym", sort=True)],
                  ignore_index=True)
    P = lambda k: W.pivot(index="timestamp", columns="sym", values=k).sort_index()[kol]
    CE = P("c")
    return (CE, P("l"), P("atr"), P("atrp"), P("nad168"),
            P("f").fillna(False).astype(bool), P("fs").fillna(False).astype(bool),
            (1 + CE.pct_change().mean(axis=1)).cumprod())


def przebieg_limit(M, kol, SP, kolumna_sygnalu, K, prog_atr):
    """Doktryna: limit pod cena, slot zajmowany przy WYPELNIENIU."""
    CE, LO, AT, ATP, N168, F, FS, RYN = M
    c, l, atr = CE.to_numpy(), LO.to_numpy(), AT.to_numpy()
    sg = (FS if kolumna_sygnalu == "fs" else F).to_numpy()
    pc = ATP.rank(axis=1, pct=True).to_numpy()
    ap, mi, idx = ATP.to_numpy(), RYN.to_numpy(), CE.index
    n = c.shape[0]
    zakres = np.arange(320, n - 2 * HZ - 2)
    ok = sg[zakres] & (pc[zakres] >= prog_atr) & np.isfinite(atr[zakres]) & (atr[zakres] > 0)
    L0 = c[zakres] - GLEB * atr[zakres]
    # pierwsza godzina, w ktorej limit zostaje dotkniety (0 = nigdy w 24 h)
    kfill = np.zeros(ok.shape, int)
    for k in range(1, HZ + 1):
        trafia = (l[zakres + k] <= L0 * (1 - OST)) & (kfill == 0)
        kfill[trafia] = k
    zaj_do = {}; konce = []; out = []
    for i, t in enumerate(zakres):
        if idx[t] < GRANICA:
            continue
        kand = np.where(ok[i])[0]
        if not len(kand):
            continue
        kand = kand[np.argsort(-ap[t][kand])]
        nowe = 0
        for j in kand:
            if nowe >= K:
                break
            s = kol[j]
            if zaj_do.get(s, -1) >= t:
                continue
            zaj_do[s] = t + HZ          # moneta zablokowana na dobe
            nowe += 1
            k = kfill[i, j]
            if not k:
                continue                 # zlecenie wygaslo niewypelnione
            tw = t + k                   # wypelnienie
            konce = [z for z in konce if z > tw]
            if len(konce) >= SLOTY:
                continue                 # brak slotu w chwili wypelnienia
            konce.append(tw + HZ)
            r = ((c[tw + HZ, j] / L0[i, j] - 1) * 100
                 - (mi[tw + HZ] / mi[tw] - 1) * 100) - KOSZT
            if np.isfinite(r):
                out.append((idx[tw], s, r))
    return pd.DataFrame(out, columns=["t", "sym", "r"])


def przebieg_rynek(M, kol, SP, K):
    """Kandydat wariant A: rozstep w gornych 20% + ponizej sredniej z tygodnia."""
    CE, LO, AT, ATP, N168, F, FS, RYN = M
    c, atr = CE.to_numpy(), AT.to_numpy()
    sg = FS.to_numpy()
    pc = ATP.rank(axis=1, pct=True).to_numpy()
    ap, nd, mi, idx = ATP.to_numpy(), N168.to_numpy(), RYN.to_numpy(), CE.index
    n = c.shape[0]
    zakres = np.arange(320, n - HZ - 2)
    ok = (sg[zakres] & (pc[zakres] >= 0.80) & (nd[zakres] <= -10.2)
          & np.isfinite(atr[zakres]) & (atr[zakres] > 0))
    ps = np.array([SP.get(s, SP.median()) for s in kol], float)
    zaj_do = {}; konce = []; out = []
    for i, t in enumerate(zakres):
        if idx[t] < GRANICA:
            continue
        kand = np.where(ok[i])[0]
        if not len(kand):
            continue
        kand = kand[np.argsort(-ap[t][kand])]
        nowe = 0
        for j in kand:
            if nowe >= K:
                break
            s = kol[j]
            if zaj_do.get(s, -1) >= t:
                continue
            konce = [z for z in konce if z > t]
            if len(konce) >= SLOTY:
                continue
            zaj_do[s] = t + HZ; konce.append(t + HZ); nowe += 1
            r = ((c[t + HZ, j] / c[t, j] - 1) * 100
                 - (mi[t + HZ] / mi[t] - 1) * 100) - KOSZT - ps[j] - 0.02
            if np.isfinite(r):
                out.append((idx[t], s, r))
    return pd.DataFrame(out, columns=["t", "sym", "r"])


def wiersz(nazwa, b, dni):
    if len(b) < 30:
        print(f"  {nazwa:<40} {'za malo transakcji':>28}", flush=True); return
    gr = pd.date_range(b.t.min(), b.t.max(), periods=OKIEN + 1)
    dobre = sum(1 for i in range(OKIEN)
                if ((b.t >= gr[i]) & (b.t < gr[i+1])).sum() >= 10
                and b.r[(b.t >= gr[i]) & (b.t < gr[i+1])].mean() > 0)
    txpd = len(b) / dni
    print(f"  {nazwa:<40} {len(b):>6,} {txpd:>6.2f} {(b.r>0).mean():>6.1%} "
          f"{b.r.mean():>+8.3f} {b.r.mean()*txpd:>+9.3f} {b.r.sum():>+8.0f} "
          f"{dobre:>5}/{OKIEN}", flush=True)


def main():
    D = pd.read_parquet("swiece_pelne.parquet")
    D["timestamp"] = pd.to_datetime(D.timestamp)
    SP = pd.read_parquet("polspread.parquet").set_index("sym").polspread
    grane = sorted(D[D.grana].sym.unique()); wszystkie = sorted(D.sym.unique())

    for nazwa, kol, Dx in (("98 GRANYCH", grane, D[D.grana]),
                           ("133 Z MAGAZYNU", wszystkie, D)):
        M = macierze(Dx, kol)
        idx = M[0].index
        dni = (idx[idx >= GRANICA].max() - idx[idx >= GRANICA].min()).days
        print("\n" + "=" * 110, flush=True)
        print(f"{nazwa} — WSZYSTKO na 2025-01..{idx.max():%Y-%m} ({dni} dni)", flush=True)
        print("=" * 110, flush=True)
        print(f"  {'system':<40} {'tx':>6} {'TxPD':>6} {'traf.':>6} {'sr/tx':>8} "
              f"{'na dobe':>9} {'LACZNIE':>8} {'okien+':>7}", flush=True)
        wiersz("DEV  F+S limit 2,0 (K=3)",
               przebieg_limit(M, kol, SP, "fs", 3, 0.40), dni)
        wiersz("EPV  F   limit 2,0 (K=3)",
               przebieg_limit(M, kol, SP, "f", 3, 0.40), dni)
        wiersz("DEV  F+S limit 2,0 (K=20)",
               przebieg_limit(M, kol, SP, "fs", 20, 0.40), dni)
        wiersz("SNP  kandydat A rynkowo (K=3)",
               przebieg_rynek(M, kol, SP, 3), dni)
        wiersz("SNP  kandydat A rynkowo (bez limitu/godz.)",
               przebieg_rynek(M, kol, SP, 99), dni)
    print("\n'na dobe' = sredni zwrot na transakcje x transakcje na dobe, "
          "w procentach pozycji. To jedyna kolumna, ktora porownuje systemy "
          "grajace z inna czestotliwoscia.", flush=True)


if __name__ == "__main__":
    main()
