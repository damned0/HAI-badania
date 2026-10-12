#!/usr/bin/env python3
"""A — RANKING UWZGLEDNIAJACY SZANSE WYPELNIENIA (2026-10-09).

Doktryna ustawia kolejke kandydatow po ruchu (rozstep 14 h). Ale moneta o
najwiekszym ruchu nie musi byc ta, ktora da najwiecej PO WYPELNIENIU limitu —
limit wypelnia sie w ~2% przypadkow i to on decyduje, czy w ogole zagramy.

CZTERY KOLEJKI na tym samym strumieniu sygnalow:
  R1  rozstep (obecna)
  R2  historyczna szansa wypelnienia monety
  R3  oczekiwany wynik netto = szansa x sredni wynik po wypelnieniu
  R4  polaczenie: srednia rang R1 i R2

UCZCIWOSC CZASU — tu lezy caly ciezar tego pomiaru:
Szansa i sredni wynik licza sie z okna, ktore KONCZY SIE 24 h PRZED decyzja.
Inaczej uzylbym okien jeszcze nierozstrzygnietych, czyli przyszlosci. To jest
dokladnie ten blad, ktory 09.10 kosztowal nas kandydata momentum.

I drugie: kolejki oceniamy po WSZYSTKICH zlozonych zleceniach, razem z
niewypelnionymi. Ocena tylko po tych, ktore weszly, byla by wyborem po fakcie —
kolejka stawiajaca na monety latwo wypelniane wygralaby z definicji.

Kryterium: laczny wynik NETTO, nie srednia na transakcje.
"""
import numpy as np
import pandas as pd

KOSZT, HZ, GLEB, OST, PROG_ATR = 0.0885, 24, 2.0, 0.0005, 0.40
SLOTY, K = 20, 3
OKNO_H = 90 * 24          # okno historii do szacowania szansy
MIN_PROB = 30             # minimum rozstrzygnietych okien, inaczej bierzemy srednia rynku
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
                         "fs": ((bbw > bmed) & (poz4 >= 2) & swd).values})


def przygotuj(D, kol):
    W = pd.concat([wskazniki(g).assign(sym=s) for s, g in D.groupby("sym", sort=True)],
                  ignore_index=True)
    P = lambda k: W.pivot(index="timestamp", columns="sym", values=k).sort_index()[kol]
    CE, LO, AT, ATP = P("c"), P("l"), P("atr"), P("atrp")
    FS = P("fs").fillna(False).astype(bool)
    RYN = (1 + CE.pct_change().mean(axis=1)).cumprod()
    c, l, atr = CE.to_numpy(), LO.to_numpy(), AT.to_numpy()
    n, m = c.shape

    # --- dla KAZDEJ godziny: czy limit 2,0 by sie wypelnil i z jakim wynikiem
    L0 = c - GLEB * atr
    kfill = np.zeros((n, m), int)
    for k in range(1, HZ + 1):
        przesun = np.full((n, m), np.inf)
        przesun[:n - k] = l[k:]
        kfill[(przesun <= L0 * (1 - OST)) & (kfill == 0)] = k
    mi = RYN.to_numpy()
    rfill = np.full((n, m), np.nan)
    tt = np.arange(n)
    for k in range(1, HZ + 1):
        maska = kfill == k
        if not maska.any():
            continue
        # POPRAWKA 12.10: `we`/`wy` mialy ksztalt (n,1), a indeksowalem je
        # kolumna monety (jj do 94) — IndexError, przebieg padl 09.10 i lezal
        # trzy dni niezauwazony. Godzina wejscia nie zalezy od monety, wiec
        # liczymy ja wprost z numeru wiersza.
        ok = ((tt + k + HZ) < n)[:, None] & maska
        ii, jj = np.where(ok)
        we_i = ii + k
        wy_i = we_i + HZ
        rfill[ii, jj] = ((c[wy_i, jj] / L0[ii, jj] - 1) * 100
                         - (mi[wy_i] / mi[we_i] - 1) * 100) - KOSZT

    # --- historia PRZESUNIETA: okno konczy sie 24 h przed decyzja
    wyp = pd.DataFrame((kfill > 0).astype(float), index=CE.index, columns=kol)
    wyn = pd.DataFrame(rfill, index=CE.index, columns=kol)
    wyp.loc[np.isnan(c).any(axis=1) & False] = np.nan        # (zachowanie NaN)
    szansa = wyp.rolling(OKNO_H, min_periods=MIN_PROB).mean().shift(HZ + 1)
    ile = wyp.rolling(OKNO_H, min_periods=MIN_PROB).count().shift(HZ + 1)
    srwyn = wyn.rolling(OKNO_H, min_periods=10).mean().shift(HZ + 1)

    z = np.arange(320, n - 2 * HZ - 2)
    pc = ATP.rank(axis=1, pct=True).to_numpy()
    ok_sig = FS.to_numpy()[z] & (pc[z] >= PROG_ATR) & np.isfinite(atr[z]) & (atr[z] > 0)
    return dict(z=z, ok=ok_sig, L0=L0, kfill=kfill, c=c, mi=mi, idx=CE.index, kol=kol,
                ap=ATP.to_numpy(), szansa=szansa.to_numpy(), ile=ile.to_numpy(),
                srwyn=srwyn.to_numpy())


def klucz(S, i, t, kand, tryb):
    ap, sz, sw = S["ap"][t], S["szansa"][t], S["srwyn"][t]
    if tryb == "R1":
        return -ap[kand]
    if tryb == "R2":
        v = np.where(np.isfinite(sz[kand]), sz[kand], -1.0)
        return -v
    if tryb == "R3":
        s_ = np.where(np.isfinite(sz[kand]), sz[kand], 0.0)
        w_ = np.where(np.isfinite(sw[kand]), sw[kand], 0.0)
        return -(s_ * w_)
    # R4: srednia rang rozstepu i szansy
    r1 = pd.Series(-ap[kand]).rank().to_numpy()
    v = np.where(np.isfinite(sz[kand]), sz[kand], -1.0)
    r2 = pd.Series(-v).rank().to_numpy()
    return (r1 + r2) / 2


def przebieg(S, tryb):
    z, ok, L0, kfill = S["z"], S["ok"], S["L0"], S["kfill"]
    c, mi, idx, kol = S["c"], S["mi"], S["idx"], S["kol"]
    zaj, konce, out = {}, [], []
    for i, t in enumerate(z):
        if idx[t] < GRANICA:
            continue
        kand = np.where(ok[i])[0]
        if not len(kand):
            continue
        kolejka = kand[np.argsort(klucz(S, i, t, kand, tryb), kind="stable")]
        nowe = 0
        for j in kolejka:
            if nowe >= K:
                break
            s = kol[j]
            if zaj.get(s, -1) >= t:
                continue
            zaj[s] = t + HZ; nowe += 1
            k = kfill[t, j]
            if not k:
                out.append((idx[t], s, 0.0, 0)); continue
            tw = t + k
            konce = [x for x in konce if x > tw]
            if len(konce) >= SLOTY:
                out.append((idx[t], s, 0.0, 0)); continue
            konce.append(tw + HZ)
            r = ((c[tw + HZ, j] / L0[t, j] - 1) * 100
                 - (mi[tw + HZ] / mi[tw] - 1) * 100) - KOSZT
            out.append((idx[tw], s, r, 1))
    d = pd.DataFrame(out, columns=["t", "sym", "r", "weszlo"])
    return d[np.isfinite(d.r)]


def metryki(nazwa, d, dni):
    we = d[d.weszlo == 1].sort_values("t")
    if len(we) < 20:
        print(f"  {nazwa:<34} za malo wejsc ({len(we)})", flush=True); return
    kap = we.r.cumsum()
    obs = float((kap - kap.cummax()).min())
    lata = we.assign(rok=we.t.dt.year).groupby("rok").r.mean()
    sr = we.t.min() + (we.t.max() - we.t.min()) / 2
    pol = we.assign(p=np.where(we.t < sr, "I", "II")).groupby("p").r.mean()
    print(f"  {nazwa:<34} {we.r.sum():>+8.0f} {len(d):>7,} {len(we):>6,} "
          f"{len(we)/len(d):>6.1%} {we.r.mean():>+8.3f} {(we.r>0).mean():>6.1%} "
          f"{obs:>+7.0f} {float(np.percentile(we.r,5)):>+7.2f}  "
          + " ".join(f"{int(r)}:{v:+.2f}" for r, v in lata.items())
          + "  " + " ".join(f"{k}:{v:+.2f}" for k, v in pol.items()), flush=True)


def main():
    D = pd.read_parquet("swiece_pelne.parquet")
    D["timestamp"] = pd.to_datetime(D.timestamp)
    grane = sorted(D[D.grana].sym.unique()); wszystkie = sorted(D.sym.unique())
    for nazwa, kol, Dx in (("98 GRANYCH", grane, D[D.grana]),
                           ("133 Z MAGAZYNU", wszystkie, D)):
        S = przygotuj(Dx, kol)
        idx, z = S["idx"], S["z"]
        okr = idx[z][idx[z] >= GRANICA]
        dni = (okr.max() - okr.min()).days
        print("\n" + "=" * 128, flush=True)
        print(f"{nazwa} — kolejka kandydatow, 2025-01..{idx.max():%Y-%m} ({dni} dni)",
              flush=True)
        print("=" * 128, flush=True)
        print(f"  {'kolejka':<34} {'NETTO':>8} {'zlecen':>7} {'wejsc':>6} {'wypeln':>6} "
              f"{'sr/tx':>8} {'traf.':>6} {'obsun.':>7} {'ogon5%':>7}  lata / polowy",
              flush=True)
        for tryb, opis in (("R1", "R1 rozstep (obecna)"),
                           ("R2", "R2 szansa wypelnienia"),
                           ("R3", "R3 oczekiwany wynik netto"),
                           ("R4", "R4 rozstep + szansa")):
            metryki(opis, przebieg(S, tryb), dni)


if __name__ == "__main__":
    main()
