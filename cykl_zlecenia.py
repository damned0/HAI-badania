#!/usr/bin/env python3
"""G — PELNE ROZLICZENIE CYKLU ZLECENIA (2026-10-09).

Pytanie: zysk doktryny bierze sie z CENY WEJSCIA (limit kupuje taniej) czy z
WYBORU MONETY (F+S i ranga po ruchu)? Dotad mielismy na to jedna liczbe z
podzialu 84/16. Tu rozliczamy KAZDE zlozone zlecenie, rowniez niewypelnione —
inaczej jest to selekcja po fakcie.

TRZY PRZEBIEGI NA TYM SAMYM STRUMIENIU SYGNALOW, te same sloty i ten sam limit
nowych na godzine:
  LIMIT    2,0 rozstepu pod cena, wazny 24 h, koszt makera, slot zajety od
           WYPELNIENIA (oczekujace zlecenie nie kosztuje slotu)
  RYNEK    wejscie po cenie z chwili decyzji, koszt makera + polspread + 0,02
  LOSOWO   ta sama liczba zlecen w TYCH SAMYCH godzinach, ale moneta losowa
           sposrod wszystkich dostepnych — mierzy sam WYBOR MONETY

Metryki (standard z 09.10): wynik NETTO jako glowna, plus liczba transakcji,
wykorzystanie kapitalu, obsuniecie, ogon strat, lata i obie polowy okresu.

Wykorzystanie kapitalu = udzial slotogodzin zajetych wobec dostepnych.
Obsuniecie liczone z krzywej kapitalu po CZASIE WYJSCIA, nie wejscia.
"""
import numpy as np
import pandas as pd

KOSZT, HZ, GLEB, OST, PROG_ATR = 0.0885, 24, 2.0, 0.0005, 0.40
SLOTY, K, LOSOWAN = 20, 3, 30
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


def przygotuj(D, kol, SP):
    W = pd.concat([wskazniki(g).assign(sym=s) for s, g in D.groupby("sym", sort=True)],
                  ignore_index=True)
    P = lambda k: W.pivot(index="timestamp", columns="sym", values=k).sort_index()[kol]
    CE, LO, AT, ATP = P("c"), P("l"), P("atr"), P("atrp")
    FS = P("fs").fillna(False).astype(bool)
    RYN = (1 + CE.pct_change().mean(axis=1)).cumprod()
    c, l, atr = CE.to_numpy(), LO.to_numpy(), AT.to_numpy()
    n = c.shape[0]
    z = np.arange(320, n - 2 * HZ - 2)
    pc = ATP.rank(axis=1, pct=True).to_numpy()
    ok = FS.to_numpy()[z] & (pc[z] >= PROG_ATR) & np.isfinite(atr[z]) & (atr[z] > 0)
    zywy = np.isfinite(c[z]) & (c[z] > 0)          # moneta istnieje w tej godzinie
    L0 = c[z] - GLEB * atr[z]
    kfill = np.zeros(ok.shape, int)
    for k in range(1, HZ + 1):
        kfill[(l[z + k] <= L0 * (1 - OST)) & (kfill == 0)] = k
    ps = np.array([SP.get(s, SP.median()) for s in kol], float)
    return dict(z=z, ok=ok, zywy=zywy, L0=L0, kfill=kfill, c=c, ap=ATP.to_numpy(),
                mi=RYN.to_numpy(), idx=CE.index, kol=kol, ps=ps)


def przebieg(S, tryb, rng=None, ile_na_godz=None):
    """tryb: 'limit' | 'rynek' | 'losowo'. Zwraca ksiege ZLECEN (nie tylko wejsc).

    POPRAWKA 09.10: wczesniej bralem K najlepszych monet PRZED sprawdzeniem, czy
    nie sa zablokowane — gdy wszystkie trzy byly zajete, nie skladalem nic. Silnik
    idzie lista DALEJ, az zlozy K nowych. Blad zanizal liczbe wejsc (117 zamiast
    209) i zawyzal srednia na transakcje (+4,195 zamiast +2,126), bo wybieral
    tylko monety o najwiekszym ruchu.
    """
    z, ok, L0, kfill = S["z"], S["ok"], S["L0"], S["kfill"]
    c, ap, mi, idx, kol, ps = S["c"], S["ap"], S["mi"], S["idx"], S["kol"], S["ps"]
    zaj, konce, out = {}, [], []
    licznik = {}
    for i, t in enumerate(z):
        if idx[t] < GRANICA:
            continue
        kand = np.where(ok[i])[0]
        if not len(kand):
            continue
        if tryb == "losowo":
            kolejka = np.where(S["zywy"][i])[0]
            rng.shuffle(kolejka)
            limit_godz = K if ile_na_godz is None else ile_na_godz.get(t, 0)
        else:
            kolejka = kand[np.argsort(-ap[t][kand])]
            limit_godz = K
        nowe = 0
        for j in kolejka:
            if nowe >= limit_godz:
                break
            s = kol[j]
            if zaj.get(s, -1) >= t:
                continue
            zaj[s] = t + HZ
            nowe += 1
            if tryb == "limit":
                k = kfill[i, j] if ok[i, j] else 0
                if not k:
                    out.append((idx[t], s, 0.0, 0, 0))       # zlecenie NIEWYPELNIONE
                    continue
                tw = t + k
                konce = [x for x in konce if x > tw]
                if len(konce) >= SLOTY:
                    out.append((idx[t], s, 0.0, 0, 0))       # brak slotu
                    continue
                konce.append(tw + HZ)
                r = ((c[tw + HZ, j] / L0[i, j] - 1) * 100
                     - (mi[tw + HZ] / mi[tw] - 1) * 100) - KOSZT
                out.append((idx[tw], s, r, 1, HZ))
            else:
                konce = [x for x in konce if x > t]
                if len(konce) >= SLOTY:
                    out.append((idx[t], s, 0.0, 0, 0)); continue
                konce.append(t + HZ)
                r = ((c[t + HZ, j] / c[t, j] - 1) * 100
                     - (mi[t + HZ] / mi[t] - 1) * 100) - KOSZT - ps[j] - 0.02
                out.append((idx[t], s, r, 1, HZ))
        licznik[t] = nowe
    d = pd.DataFrame(out, columns=["t", "sym", "r", "weszlo", "godzin"])
    return d[np.isfinite(d.r)], licznik


def metryki(nazwa, d, dni):
    we = d[d.weszlo == 1]
    if len(we) < 20:
        print(f"  {nazwa:<22} za malo wejsc ({len(we)})", flush=True); return
    we = we.sort_values("t")
    kap = we.r.cumsum()
    obs = float((kap - kap.cummax()).min())
    wyk = we.godzin.sum() / (SLOTY * dni * 24) * 100
    strat = we.r[we.r < 0]
    ogon = float(np.percentile(we.r, 5))
    lata = we.assign(rok=we.t.dt.year).groupby("rok").r.mean()
    pol = we.assign(p=np.where(we.t < we.t.min() + (we.t.max()-we.t.min())/2, "I", "II"))
    polowy = pol.groupby("p").r.mean()
    print(f"  {nazwa:<22} {we.r.sum():>+9.0f} {len(d):>7,} {len(we):>7,} "
          f"{len(we)/len(d):>6.1%} {we.r.mean():>+8.3f} {(we.r>0).mean():>6.1%} "
          f"{wyk:>7.1f}% {obs:>+8.0f} {ogon:>+8.2f} "
          f"{float(strat.mean()) if len(strat) else 0:>+8.2f}", flush=True)
    print(f"  {'':<22} lata: " + "  ".join(f"{int(r)}:{v:+.2f}" for r, v in lata.items())
          + "   polowy: " + "  ".join(f"{k}:{v:+.2f}" for k, v in polowy.items()), flush=True)


def main():
    D = pd.read_parquet("swiece_pelne.parquet")
    D["timestamp"] = pd.to_datetime(D.timestamp)
    SP = pd.read_parquet("polspread.parquet").set_index("sym").polspread
    grane = sorted(D[D.grana].sym.unique()); wszystkie = sorted(D.sym.unique())
    rng = np.random.default_rng(7)

    for nazwa, kol, Dx in (("98 GRANYCH", grane, D[D.grana]),
                           ("133 Z MAGAZYNU", wszystkie, D)):
        S = przygotuj(Dx, kol, SP)
        idx, z = S["idx"], S["z"]
        okr = idx[z][idx[z] >= GRANICA]
        dni = (okr.max() - okr.min()).days
        print("\n" + "=" * 126, flush=True)
        print(f"{nazwa} — pelny cykl zlecenia, 2025-01..{idx.max():%Y-%m} ({dni} dni)",
              flush=True)
        print("=" * 126, flush=True)
        print(f"  {'wariant':<22} {'NETTO':>9} {'zlecen':>7} {'wejsc':>7} {'wypeln':>6} "
              f"{'sr/tx':>8} {'traf.':>6} {'kapital':>8} {'obsun.':>8} {'ogon5%':>8} "
              f"{'sr.straty':>8}", flush=True)
        lim, na_godz = przebieg(S, "limit")
        ryn, _ = przebieg(S, "rynek")
        metryki("LIMIT 2,0 (doktryna)", lim, dni)
        metryki("RYNEK w chwili decyzji", ryn, dni)
        kon = []
        for s_ in range(LOSOWAN):
            los, _ = przebieg(S, "losowo", np.random.default_rng(s_), na_godz)
            w = los[los.weszlo == 1]
            kon.append(w.r.sum() if len(w) > 20 else np.nan)
        kon = np.array(kon, float)
        wl = lim[lim.weszlo == 1].r.sum(); wr = ryn[ryn.weszlo == 1].r.sum()
        print(f"\n  WYBOR MONETY — kontrola: ta sama liczba zlecen w tych samych "
              f"godzinach, moneta LOSOWA ({LOSOWAN} losowan, wejscie rynkowe)", flush=True)
        print(f"    rynek z naszym wyborem {wr:+.0f} wobec losowego "
              f"{np.nanmean(kon):+.0f} [{np.nanpercentile(kon,5):+.0f}.."
              f"{np.nanpercentile(kon,95):+.0f}]  bije w {(wr>kon).mean():.0%}", flush=True)
        print(f"\n  ROZLOZENIE: limit {wl:+.0f} wobec rynku {wr:+.0f} na tym samym "
              f"strumieniu zlecen -> przewaga SAMEJ CENY WEJSCIA {wl-wr:+.0f}", flush=True)
        print(f"              rynek {wr:+.0f} wobec losowej monety "
              f"{np.nanmean(kon):+.0f} -> przewaga SAMEGO WYBORU "
              f"{wr-np.nanmean(kon):+.0f}", flush=True)


if __name__ == "__main__":
    main()
