#!/usr/bin/env python3
"""DWIE BRAMKI KANDYDATA NALOZONE NA DOKTRYNE (2026-10-09).

Z kandydata przezyly dwie rzeczy: moneta w gornych 20% ruchu i cena ponizej
sredniej z tygodnia. Oba byly u nas badane jako KOLEJNOSC i przegraly z
ustawianiem po ruchu, ktore doktryna juz ma. Jako WARUNEK WEJSCIA na doktryne
— niesprawdzone. To jest ten jeden strzal.

ZASADY, zeby to nie bylo kolejne dopasowanie:
  - progi BEZ ZMIAN: 0,80 i -10,2, przeniesione wprost, nic nie przeszukuje
  - cztery warianty, zadnego wyboru po fakcie
  - KONTROLA LOSOWA: bramka losowa o TEJ SAMEJ surowosci, 30 losowan. Bramka
    pod limitem zlecen na godzine nie tylko odrzuca — zwalnia miejsce
    nastepnej monecie, wiec musi bic losowe odrzucanie tej samej wielkosci.
    Bez tej kontroli kazda bramka wyglada na skuteczna.
  - dwa wszechswiaty i 9 okien

DEV = F+S, limit 2,0 rozstepu pod cena, wazny 24 h, 3 nowe zlecenia na godzine,
kolejnosc po ruchu malejaco, 20 slotow, koszt makera.
"""
import numpy as np
import pandas as pd

KOSZT, HZ, GLEB, OST = 0.0885, 24, 2.0, 0.0005
SLOTY, K, PROG_ATR, OKIEN, LOSOWAN = 20, 3, 0.40, 9, 30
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
                         "nad168": (C / C.rolling(168).mean() - 1).values * 100,
                         "fs": ((bbw > bmed) & (poz4 >= 2) & swd).values})


def przygotuj(D, kol):
    W = pd.concat([wskazniki(g).assign(sym=s) for s, g in D.groupby("sym", sort=True)],
                  ignore_index=True)
    P = lambda k: W.pivot(index="timestamp", columns="sym", values=k).sort_index()[kol]
    CE, LO, AT, ATP, N168 = P("c"), P("l"), P("atr"), P("atrp"), P("nad168")
    FS = P("fs").fillna(False).astype(bool)
    RYN = (1 + CE.pct_change().mean(axis=1)).cumprod()
    c, l, atr = CE.to_numpy(), LO.to_numpy(), AT.to_numpy()
    n = c.shape[0]
    z = np.arange(320, n - 2 * HZ - 2)
    pc = ATP.rank(axis=1, pct=True).to_numpy()
    ok = (FS.to_numpy()[z] & (pc[z] >= PROG_ATR)
          & np.isfinite(atr[z]) & (atr[z] > 0))
    L0 = c[z] - GLEB * atr[z]
    kfill = np.zeros(ok.shape, int)
    for k in range(1, HZ + 1):
        kfill[(l[z + k] <= L0 * (1 - OST)) & (kfill == 0)] = k
    return dict(z=z, ok=ok, L0=L0, kfill=kfill, c=c, ap=ATP.to_numpy(),
                pc=pc, nd=N168.to_numpy(), mi=RYN.to_numpy(), idx=CE.index, kol=kol)


def symuluj(S, maska):
    """maska: tablica bool o ksztalcie ok (godziny x monety) albo None."""
    z, ok, L0, kfill = S["z"], S["ok"], S["L0"], S["kfill"]
    c, ap, mi, idx, kol = S["c"], S["ap"], S["mi"], S["idx"], S["kol"]
    dop = ok if maska is None else (ok & maska)
    zaj, konce, out = {}, [], []
    for i, t in enumerate(z):
        if idx[t] < GRANICA:
            continue
        kand = np.where(dop[i])[0]
        if not len(kand):
            continue
        nowe = 0
        for j in kand[np.argsort(-ap[t][kand])]:
            if nowe >= K:
                break
            s = kol[j]
            if zaj.get(s, -1) >= t:
                continue
            zaj[s] = t + HZ; nowe += 1
            k = kfill[i, j]
            if not k:
                continue
            tw = t + k
            konce = [x for x in konce if x > tw]
            if len(konce) >= SLOTY:
                continue
            konce.append(tw + HZ)
            r = ((c[tw + HZ, j] / L0[i, j] - 1) * 100
                 - (mi[tw + HZ] / mi[tw] - 1) * 100) - KOSZT
            if np.isfinite(r):
                out.append((idx[tw], r))
    return pd.DataFrame(out, columns=["t", "r"])


def opis(nazwa, b, dni, surowosc=None):
    if len(b) < 30:
        print(f"  {nazwa:<34} {'za malo transakcji':>30}", flush=True); return None
    gr = pd.date_range(b.t.min(), b.t.max(), periods=OKIEN + 1)
    dobre = sum(1 for i in range(OKIEN)
                if ((b.t >= gr[i]) & (b.t < gr[i+1])).sum() >= 10
                and b.r[(b.t >= gr[i]) & (b.t < gr[i+1])].mean() > 0)
    txpd = len(b) / dni
    s = "" if surowosc is None else f"{surowosc:>6.0%}"
    print(f"  {nazwa:<34} {s:>7} {len(b):>6,} {txpd:>6.2f} {(b.r>0).mean():>6.1%} "
          f"{b.r.mean():>+8.3f} {b.r.mean()*txpd:>+8.3f} {b.r.sum():>+8.0f} "
          f"{dobre:>5}/{OKIEN}", flush=True)
    return b.r.mean() * txpd


def main():
    D = pd.read_parquet("swiece_pelne.parquet")
    D["timestamp"] = pd.to_datetime(D.timestamp)
    grane = sorted(D[D.grana].sym.unique()); wszystkie = sorted(D.sym.unique())

    for nazwa, kol, Dx in (("98 GRANYCH", grane, D[D.grana]),
                           ("133 Z MAGAZYNU", wszystkie, D)):
        S = przygotuj(Dx, kol)
        z, idx = S["z"], S["idx"]
        okres = idx[z][idx[z] >= GRANICA]
        dni = (okres.max() - okres.min()).days
        BRAMKI = {
            "DEV bez zmian (odniesienie)": None,
            "+ ruch w gornych 20%":        S["pc"][z] >= 0.80,
            "+ ponizej sredniej z tyg.":   S["nd"][z] <= -10.2,
            "+ obie":                     (S["pc"][z] >= 0.80) & (S["nd"][z] <= -10.2),
        }
        print("\n" + "=" * 112, flush=True)
        print(f"{nazwa} — DEV z bramkami kandydata, 2025-01..{idx.max():%Y-%m} "
              f"({dni} dni)", flush=True)
        print("=" * 112, flush=True)
        print(f"  {'wariant':<34} {'przep.':>7} {'tx':>6} {'TxPD':>6} {'traf.':>6} "
              f"{'sr/tx':>8} {'na dobe':>8} {'LACZNIE':>8} {'okien+':>7}", flush=True)
        wyniki = {}
        for w, m in BRAMKI.items():
            sur = None if m is None else float((S["ok"] & m).sum() / S["ok"].sum())
            wyniki[w] = (opis(w, symuluj(S, m), dni, sur), sur, m)

        print(f"\n  KONTROLA: bramka LOSOWA o tej samej surowosci, {LOSOWAN} losowan",
              flush=True)
        for w, (wart, sur, m) in wyniki.items():
            if m is None or wart is None:
                continue
            kon = []
            for seed in range(LOSOWAN):
                rng = np.random.default_rng(seed)
                los = rng.random(S["ok"].shape) < sur
                b = symuluj(S, los)
                kon.append(b.r.mean() * len(b) / dni if len(b) > 30 else np.nan)
            kon = np.array(kon, float)
            print(f"    {w:<32} {wart:+.3f} wobec {np.nanmean(kon):+.3f} "
                  f"[{np.nanpercentile(kon,5):+.3f}..{np.nanpercentile(kon,95):+.3f}]"
                  f"  bije w {(wart > kon).mean():.0%}", flush=True)

    print("\n'na dobe' = sr/tx x TxPD, w procentach pozycji. Bramka ma sens tylko "
          "wtedy, gdy podnosi TE kolumne i bije bramke losowa.", flush=True)


if __name__ == "__main__":
    main()
