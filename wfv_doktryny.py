#!/usr/bin/env python3
"""WALK-FORWARD DOKTRYN — cztery wdrozone warianty + przeglad glebokosci (2026-10-12).

Doktryna nie ma modeli, wiec nie ma czego trenowac — "walk-forward" znaczy tu:
czy TA SAMA regula trzyma sie w kolejnych oknach czasu, czy tylko w jednym.
Dlatego nie ma podzialu na trening i ocene; sa okna i podzial na lata i polowy.

CO JEST WDROZONE (stan 12.10, czytane z .env instancji):
  EPV   F     glebokosc 1,5   rozmiar x3                    pulap 1000
  DEV   F+S   glebokosc 1,5   rozmiar x3                    pulap 1000
  SNP   F+S   glebokosc 1,5   rozmiar x3, x5 na mlotku      pulap  500
  DOC   F+S   glebokosc 1,0   rozmiar x3                    pulap 1000

MNOZNIKI ROZMIARU — dokladnie jak w silniku (doktryna_atr.py:532-540):
  x3  gdy swieca wypelnienia ZAMKNELA SIE NAD limitem (odbicie)
  x5  gdy dodatkowo cena zeszla ponizej limitu o wiecej niz 0,5 rozstepu
      z chwili sygnalu (gleboki crash + odbicie = mlotek)

ZEGAR: wyjscie po 24 h od WYPELNIENIA, bez celu i bez stopa.
KOSZT: maker (0,0885) — zlecenie czeka, nie placimy poslizgu ani takera.
SLOT:  zajmowany od WYPELNIENIA; oczekujace zlecenie nie kosztuje slotu.
       Pulap zaangazowania liczony po WARTOSCI pozycji (rozmiar x mnoznik).

METRYKI (standard z 09.10): wynik netto w USDT jako glowna, obok liczba zlecen
i wejsc, wypelnialnosc, trafnosc, wykorzystanie kapitalu, obsuniecie, ogon
strat, lata, obie polowy i 12 okien po 45 dni.

KONTROLA: ta sama liczba zlecen w TYCH SAMYCH godzinach, moneta losowa.
Zachowuje strukture godzin — nigdy globalne tasowanie.
"""
import numpy as np
import pandas as pd

KOSZT, HZ, OST, PROG_ATR = 0.0885, 24, 0.0005, 0.40
BAZA_USDT, K, LOSOWAN = 25.0, 3, 30
WAZNE, SLOTY = 24, 20      # waznosc zlecenia w h, liczba slotow
OKNA, DNI_OKNA = 12, 45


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
    szer = bbw > bmed
    return pd.DataFrame({"timestamp": g.timestamp.values, "c": C.values, "l": L.values,
                         "atr": atr.values, "atrp": (atr / C * 100).values,
                         "f": (szer & (poz4 >= 2)).values,
                         "fs": (szer & (poz4 >= 2) & swd).values})


def przygotuj(D, kol):
    W = pd.concat([wskazniki(g).assign(sym=s) for s, g in D.groupby("sym", sort=True)],
                  ignore_index=True)
    P = lambda k: W.pivot(index="timestamp", columns="sym", values=k).sort_index()[kol]
    CE, LO, AT, ATP = P("c"), P("l"), P("atr"), P("atrp")
    F = P("f").fillna(False).astype(bool).to_numpy()
    FS = P("fs").fillna(False).astype(bool).to_numpy()
    RYN = (1 + CE.pct_change().mean(axis=1)).cumprod().to_numpy()
    c, l, atr = CE.to_numpy(), LO.to_numpy(), AT.to_numpy()
    n = c.shape[0]
    z = np.arange(320, n - 2 * HZ - 2)
    return dict(z=z, c=c, l=l, atr=atr, ap=ATP.to_numpy(),
                pc=ATP.rank(axis=1, pct=True).to_numpy(),
                F=F, FS=FS, mi=RYN, idx=CE.index, kol=kol,
                zywy=(np.isfinite(c) & (c > 0)))


def przebieg(S, gleb, zmiecenie, mlotek, pulap, plaskie=False, od=None,
             losowo=False, rng=None, na_godz=None):
    """Dwa przebiegi: najpierw SKLADANIE zlecen, potem przydzial slotow w
    kolejnosci WYPELNIEN.

    Dlaczego dwa: oczekujace zlecenie nie kosztuje slotu, wiec skladanie zalezy
    tylko od blokady monety i limitu na godzine. Slot zajmuje sie w chwili
    WYPELNIENIA, a wypelnienia przychodza w innej kolejnosci niz skladanie
    (zlecenie z godziny t moze wypelnic sie po 20 h, a z t+1 po 2 h). Liczenie
    slotow w kolejnosci skladania daje zly obraz zajetosci — to byl blad mojej
    pierwszej wersji.

    Zwraca ksiege ZLECEN: (czas zdarzenia, moneta, USDT, weszlo, wartosc, godzin).
    """
    z, c, l, atr = S["z"], S["c"], S["l"], S["atr"]
    ap, pc, mi, idx, kol = S["ap"], S["pc"], S["mi"], S["idx"], S["kol"]
    sg = (S["FS"] if zmiecenie else S["F"])

    # ---- przebieg 1: ktore zlecenia w ogole zostaja zlozone
    zaj, zlozone, licz = {}, [], {}
    for t in z:
        if od is not None and idx[t] < od:
            licz[t] = 0; continue
        ok_t = sg[t] & (pc[t] >= PROG_ATR) & np.isfinite(atr[t]) & (atr[t] > 0)
        kand = np.where(ok_t)[0]
        if not len(kand):
            licz[t] = 0; continue
        if losowo:
            kolejka = np.where(S["zywy"][t])[0].copy()
            rng.shuffle(kolejka)
            limit_godz = K if na_godz is None else na_godz.get(t, 0)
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
            zaj[s] = t + WAZNE
            nowe += 1
            if not (np.isfinite(atr[t, j]) and atr[t, j] > 0 and np.isfinite(c[t, j])):
                continue
            limit = c[t, j] - gleb * atr[t, j]
            if not (np.isfinite(limit) and limit > 0):
                continue
            k = 0
            for kk in range(1, WAZNE + 1):
                if l[t + kk, j] <= limit * (1 - OST):
                    k = kk; break
            zlozone.append((t, j, limit, k))
        licz[t] = nowe

    # ---- przebieg 2: slot i pulap w kolejnosci WYPELNIEN
    out = []
    wypelnione = sorted((t + k, t, j, limit) for t, j, limit, k in zlozone if k)
    niewypelnione = [(t, j) for t, j, limit, k in zlozone if not k]
    otw = []                                  # (koniec, wartosc)
    for tw, t, j, limit in wypelnione:
        mult = 1.0
        if not plaskie and c[tw, j] > limit:
            mult = 3.0
            if mlotek and atr[t, j] > 0 and (limit - l[tw, j]) / atr[t, j] > 0.5:
                mult = 5.0
        wartosc = BAZA_USDT * mult
        otw = [(kon, w) for kon, w in otw if kon > tw]
        if len(otw) >= SLOTY or sum(w for _, w in otw) + wartosc > pulap:
            out.append((idx[t], kol[j], 0.0, 0, 0.0, 0)); continue
        r_pct = ((c[tw + HZ, j] / limit - 1) * 100
                 - (mi[tw + HZ] / mi[tw] - 1) * 100) - KOSZT
        if not np.isfinite(r_pct):
            out.append((idx[t], kol[j], 0.0, 0, 0.0, 0)); continue
        otw.append((tw + HZ, wartosc))
        out.append((idx[tw], kol[j], r_pct / 100 * wartosc, 1, wartosc, HZ))
    for t, j in niewypelnione:
        out.append((idx[t], kol[j], 0.0, 0, 0.0, 0))
    d = pd.DataFrame(out, columns=["t", "sym", "usdt", "weszlo", "wartosc", "godzin"])
    return d.sort_values("t").reset_index(drop=True), licz


def metryki(nazwa, d, dni, pulap, gr_okna):
    we = d[d.weszlo == 1].sort_values("t")
    if len(we) < 10:
        print(f"  {nazwa:<34} za malo wejsc ({len(we)})", flush=True); return None
    kap = we.usdt.cumsum()
    obs = float((kap - kap.cummax()).min())
    wyk = float(we.wartosc.mul(we.godzin).sum() / (pulap * dni * 24) * 100)
    straty = we.usdt[we.usdt < 0]
    lata = we.assign(rok=we.t.dt.year).groupby("rok").usdt.sum()
    sr = we.t.min() + (we.t.max() - we.t.min()) / 2
    pol = we.assign(p=np.where(we.t < sr, "I", "II")).groupby("p").usdt.sum()
    dobre = 0; ile_okien = 0
    for a, b in zip(gr_okna[:-1], gr_okna[1:]):
        m = (we.t >= a) & (we.t < b)
        if m.sum() >= 5:
            ile_okien += 1; dobre += we.usdt[m].sum() > 0
    print(f"  {nazwa:<34} {we.usdt.sum():>+9.1f} {len(d):>7,} {len(we):>6,} "
          f"{len(we)/max(len(d),1):>6.1%} {(we.usdt>0).mean():>6.1%} "
          f"{we.usdt.mean():>+7.3f} {wyk:>6.1f}% {obs:>+8.1f} "
          f"{float(np.percentile(we.usdt,5)):>+7.2f} {dobre}/{ile_okien}", flush=True)
    print(f"  {'':<34} lata: " + "  ".join(f"{int(r)}:{v:+.0f}" for r, v in lata.items())
          + "   polowy: " + "  ".join(f"{k}:{v:+.0f}" for k, v in pol.items()), flush=True)
    return we.usdt.sum()


def audyt_danych(D):
    """Zanim cokolwiek policzymy — co jest w danych i czy nie ma dziur."""
    print("=" * 132, flush=True)
    print("AUDYT DANYCH", flush=True)
    print("=" * 132, flush=True)
    D = D.copy(); D["timestamp"] = pd.to_datetime(D.timestamp)
    print(f"  wierszy {len(D):,} | monet {D.sym.nunique()} | "
          f"granych {D[D.grana].sym.nunique()} | "
          f"okres {D.timestamp.min():%Y-%m-%d} .. {D.timestamp.max():%Y-%m-%d}", flush=True)
    dubel = D.duplicated(["sym", "timestamp"]).sum()
    braki = {k: int(D[k].isna().sum()) for k in ("open", "high", "low", "close", "volume")
             if k in D}
    print(f"  duplikaty (moneta, godzina): {dubel} | braki w cenach: {braki}", flush=True)
    zle = int((D.high < D.low).sum()) + int((D.close > D.high).sum()) + int((D.close < D.low).sum())
    print(f"  wiersze z niemozliwymi cenami (high<low, close poza zakresem): {zle}", flush=True)
    g = D.groupby(D.timestamp.dt.year).agg(godzin=("timestamp", "size"),
                                           monet=("sym", "nunique"))
    print("  po latach: " + "  ".join(f"{int(r)}: {v.godzin:,} wierszy / {v.monet} monet"
                                      for r, v in g.iterrows()), flush=True)
    # dziury w szeregu godzinowym najdluzszej monety
    naj = D.sym.value_counts().index[0]
    t = D[D.sym == naj].timestamp.sort_values()
    luki = t.diff().dt.total_seconds().div(3600).fillna(1)
    print(f"  {naj} (najdluzsza): {len(t):,} godzin, przeskoki >1 h: {int((luki > 1).sum())}, "
          f"najwiekszy {luki.max():.0f} h", flush=True)
    print(f"  ostatnia godzina w danych: {D.timestamp.max()} "
          f"(wiek wobec dzis: {(pd.Timestamp.utcnow().tz_localize(None) - D.timestamp.max()).days} dni)",
          flush=True)


def main():
    D = pd.read_parquet("swiece_pelne.parquet")
    D["timestamp"] = pd.to_datetime(D.timestamp)
    audyt_danych(D)
    grane = sorted(D[D.grana].sym.unique()); wszystkie = sorted(D.sym.unique())

    # (nazwa, glebokosc, zmiecenie, mlotek, pulap, plaskie, od)
    WARIANTY = [
        ("ODNIESIENIE F+S 2,0 plaskie od 2025", 2.0, True, False, 1000.0, True,
         pd.Timestamp("2025-01-01")),
        (None, "— WDROZONE (stan 12.10) —", None, None, None, None, None),
        ("EPV  F    1,5  x3",           1.5, False, False, 1000.0, False, None),
        ("DEV  F+S  1,5  x3",           1.5, True,  False, 1000.0, False, None),
        ("SNP  F+S  1,5  x3/x5 mlotek", 1.5, True,  True,   500.0, False, None),
        ("DOC  F+S  1,0  x3",           1.0, True,  False, 1000.0, False, None),
        (None, "— PRZEGLAD GLEBOKOSCI (F+S, plaskie 25 USDT) —", None, None, None, None, None),
        ("     glebokosc 0,5", 0.5, True, False, 1000.0, True, None),
        ("     glebokosc 1,0", 1.0, True, False, 1000.0, True, None),
        ("     glebokosc 1,5", 1.5, True, False, 1000.0, True, None),
        ("     glebokosc 2,0", 2.0, True, False, 1000.0, True, None),
        ("     glebokosc 2,5", 2.5, True, False, 1000.0, True, None),
        ("     glebokosc 3,0", 3.0, True, False, 1000.0, True, None),
        (None, "— CO WNOSI SAM MNOZNIK ROZMIARU (ta sama regula) —", None, None, None, None, None),
        ("     1,5 plaskie",          1.5, True, False, 1000.0, True,  None),
        ("     1,5 z x3",             1.5, True, False, 1000.0, False, None),
        ("     1,5 z x3 i x5",        1.5, True, True,  1000.0, False, None),
    ]
    for nazwa_u, kol, Dx in (("98 GRANYCH", grane, D[D.grana]),
                             ("133 Z MAGAZYNU", wszystkie, D)):
        S = przygotuj(Dx, kol)
        idx, z = S["idx"], S["z"]
        okr = idx[z]
        dni = (okr.max() - okr.min()).days
        gr = pd.date_range(okr.max() - pd.Timedelta(days=OKNA * DNI_OKNA),
                           okr.max(), periods=OKNA + 1)
        print("\n" + "=" * 132, flush=True)
        print(f"{nazwa_u} — {okr.min():%Y-%m-%d} .. {okr.max():%Y-%m-%d} ({dni} dni); "
              f"okna {OKNA}x{DNI_OKNA} dni na KONCU okresu "
              f"({gr[0]:%Y-%m-%d} .. {gr[-1]:%Y-%m-%d})", flush=True)
        print("=" * 132, flush=True)
        print(f"  {'wariant':<36} {'USDT':>9} {'zlecen':>7} {'wejsc':>6} {'wypeln':>6} "
              f"{'traf.':>6} {'sr/tx':>7} {'kapital':>7} {'obsun.':>8} {'ogon5%':>7} okna+",
              flush=True)
        ksiegi = {}
        for w, gleb, zm, ml, pul, plask, od in WARIANTY:
            if w is None:
                print(f"\n  {gleb}", flush=True); continue
            d, licz = przebieg(S, gleb, zm, ml, pul, plaskie=plask, od=od)
            dni_w = dni if od is None else (okr.max() - od).days
            metryki(w, d, dni_w, pul, gr)
            ksiegi[w] = (d, licz, pul, gleb, zm)

        print(f"\n  KONTROLA — moneta LOSOWA w TYCH SAMYCH godzinach, "
              f"ta sama liczba zlecen, {LOSOWAN} losowan:", flush=True)
        for w in ("DEV  F+S  1,5  x3", "DOC  F+S  1,0  x3", "EPV  F    1,5  x3"):
            if w not in ksiegi: continue
            d, licz, pul, gleb, zm = ksiegi[w]
            praw = d[d.weszlo == 1].usdt.sum()
            kon = []
            for s_ in range(LOSOWAN):
                dl, _ = przebieg(S, gleb, zm, False, pul, losowo=True,
                                 rng=np.random.default_rng(s_), na_godz=licz)
                wl = dl[dl.weszlo == 1]
                kon.append(wl.usdt.sum() if len(wl) > 10 else np.nan)
            kon = np.array(kon, float)
            print(f"    {w:<34} {praw:+.1f} wobec {np.nanmean(kon):+.1f} "
                  f"[{np.nanpercentile(kon,5):+.1f}..{np.nanpercentile(kon,95):+.1f}]"
                  f"  bije w {(praw > kon).mean():.0%}", flush=True)


if __name__ == "__main__":
    main()
