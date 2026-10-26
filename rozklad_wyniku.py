#!/usr/bin/env python3
"""ROZKLAD WYNIKU DOKTRYNY BEZ MNOZNIKA + REALISTYCZNE WYPELNIENIE (2026-10-12 wieczor).

Po audycie czasu mnoznika (przeciek chwili) zostaje doktryna PLASKA. Pytania z planu konsultanta:
  1. z czego sklada sie wynik: rynek / beta monety / wybor monety / cena limitu / sam sygnal
  2. czy ranking glebokosci 1,0 / 1,5 / 2,0 / 2,5 przezywa ostrzejszy model wypelnienia
  3. jak wynik narasta po 1 / 4 / 12 / 24 h, MAE i MFE
Silnik (sygnal F+S, ranga rozstepu >= 40%, 3 nowe/godz., jedno zlecenie na monete 24 h, zegar 24 h,
sloty 20, pulap 1000, 25 USDT na pozycje, koszt maker 0,0885) = kopia z podmiana_warunkow.py.
Wszystko PLASKO — zadnego mnoznika.
"""
import os
import numpy as np, pandas as pd

KOSZT, HZ, PROG_ATR, WAZNE, K = 0.0885, 24, 0.40, 24, 3
BAZA, SLOTY, PULAP = 25.0, 20, 1000.0
LOS = 10
SWIECE = "/tmp/opencode/HAI-badania/swiece_pelne.parquet"
MODELE = (("A dotkniecie -0,05% (dotad)", 0.0005), ("B przebicie -0,3%", 0.003), ("C przebicie -1,0%", 0.010))


def warunki(g):
    g = g.sort_values("timestamp")
    H, L, C, V = g.high, g.low, g.close, g.volume
    atr = H.rolling(14).max() - L.rolling(14).min()
    sr = C.rolling(20).mean(); od = C.rolling(20).std()
    bbw = (4 * od) / sr * 100
    bmed = bbw.rolling(720, min_periods=240).median()
    tk = (H.rolling(9).max() + L.rolling(9).min()) / 2
    kj = (H.rolling(26).max() + L.rolling(26).min()) / 2
    kud = pd.concat([((tk + kj) / 2).shift(26),
                     ((H.rolling(52).max() + L.rolling(52).min()) / 2).shift(26)], axis=1).min(axis=1)
    d = C.diff()
    rsi = 100 - 100 / (1 + d.clip(lower=0).rolling(14).mean()
                       / (-d.clip(upper=0)).rolling(14).mean().replace(0, np.nan))
    vz = (V - V.rolling(168).mean()) / V.rolling(168).std()
    mn24 = L.rolling(24).min().shift(1)
    swd = ((L < mn24) & (C > mn24)).rolling(3, min_periods=1).max().shift(1).fillna(0) > 0
    if os.environ.get("WARUNKI_LIVE") == "1":   # 26.10 audyt: silnik live liczy na tablicy z biezaca (1-minutowa) swieca na koncu ->
        swd = ((L < mn24) & (C > mn24)).rolling(3, min_periods=1).max().fillna(0) > 0     # zmiecenie z t, t-1, t-2 (nie t-1..t-3)
        vz = vz * 0.0                                                                       # wolumen z 1 minuty: z > 1 prawie nigdy
    poz4 = ((rsi < 40).astype(int) + (C < kud).astype(int) + (tk <= kj).astype(int) + (vz > 1.0).astype(int))
    return pd.DataFrame({"timestamp": g.timestamp.values, "c": C.values, "h": H.values, "l": L.values,
                         "atr": atr.values, "atrp": (atr / C * 100).values,
                         "fs": ((bbw > bmed) & swd & (poz4 >= 2)).values})


def zlecenia(FS, atr, pc, ap, c):
    """lista zlecen (t, j) — niezalezna od modelu wypelnienia, bo blokada monety liczy sie od ZLOZENIA"""
    n = c.shape[0]; zaj, out = {}, []
    for t in np.arange(320, n - 2 * HZ - 2):
        kand = np.where(FS[t] & (pc[t] >= PROG_ATR) & np.isfinite(atr[t]) & (atr[t] > 0))[0]
        if not len(kand): continue
        nowe = 0
        for j in kand[np.argsort(-ap[t][kand])]:
            if nowe >= K: break
            if zaj.get(j, -1) >= t: continue
            zaj[j] = t + WAZNE; nowe += 1
            if np.isfinite(c[t, j]) and atr[t, j] > 0: out.append((t, j))
    return out


def wypelnienia(Z, c, l, atr, gleb, ost):
    rek = []
    for t, j in Z:
        limit = c[t, j] - gleb * atr[t, j]
        if not (np.isfinite(limit) and limit > 0): continue
        okno = l[t + 1:t + WAZNE + 1, j]
        hit = np.nonzero(okno <= limit * (1 - ost))[0]
        if len(hit): rek.append((t, j, t + 1 + hit[0], limit))
    return rek


def usdt(tws, rs):
    """plasko, sloty i pulap w kolejnosci wypelnien"""
    o = np.argsort(tws, kind="stable"); otw, out = [], []
    for i in o:
        tw = tws[i]
        otw = [k for k in otw if k > tw]
        if len(otw) >= SLOTY or (len(otw) + 1) * BAZA > PULAP: continue
        otw.append(tw + HZ); out.append(rs[i] / 100 * BAZA)
    a = np.array(out)
    if not len(a): return 0.0, 0.0, 0, 0.0
    kap = np.cumsum(a)
    return a.sum(), float((kap - np.maximum.accumulate(kap)).min()), len(a), (a > 0).mean()


def main():
    D = pd.read_parquet(SWIECE); D["timestamp"] = pd.to_datetime(D.timestamp)
    for nazwa, Dx in (("98 GRANYCH", D[D.grana]), ("133 Z MAGAZYNU", D)):
        kol = sorted(Dx.sym.unique())
        W = pd.concat([warunki(g).assign(sym=s) for s, g in Dx.groupby("sym", sort=True)], ignore_index=True)
        P = lambda k: W.pivot(index="timestamp", columns="sym", values=k).sort_index()[kol]
        CE = P("c"); idx = CE.index
        c, h, l, atr, ap = CE.to_numpy(), P("h").to_numpy(), P("l").to_numpy(), P("atr").to_numpy(), P("atrp").to_numpy()
        pc = P("atrp").rank(axis=1, pct=True).to_numpy()
        FS = P("fs").fillna(False).astype(bool).to_numpy()
        R = CE.pct_change()
        Mr = R.mean(axis=1)                                   # rynek = srednia ZWROTOW
        mi = (1 + Mr).cumprod().to_numpy()
        # beta monety wobec rynku z POPRZEDNICH 720 h (tylko przeszlosc)
        beta = (R.rolling(720, min_periods=240).cov(Mr) .div(Mr.rolling(720, min_periods=240).var(), axis=0)).shift(1).to_numpy()
        Z = zlecenia(FS, atr, pc, ap, c)
        pol = idx[len(idx) // 2]
        print("\n" + "=" * 118 + f"\n{nazwa}: {len(Z):,} zlecen, okres {idx[320]:%Y-%m-%d}..{idx[-1]:%Y-%m-%d}, PLASKO 25 USDT, bez mnoznika\n" + "=" * 118, flush=True)

        # ── 2. RANKING GLEBOKOSCI W TRZECH MODELACH WYPELNIENIA ──
        print(f"\n  RANKING GLEBOKOSCI x MODEL WYPELNIENIA (wynik wobec rynku, po koszcie)", flush=True)
        print(f"  {'glebokosc':<10}{'model':<30}{'wypeln.':>8}{'wejsc':>7}{'sr/tx':>9}{'traf.':>7}{'USDT':>9}{'obsun.':>8}", flush=True)
        for gleb in (1.0, 1.5, 2.0, 2.5):
            for mnaz, ost in MODELE:
                Fw = wypelnienia(Z, c, l, atr, gleb, ost)
                tws = np.array([x[2] for x in Fw])
                rs = np.array([((c[tw + HZ, j] / lim - 1) - (mi[tw + HZ] / mi[tw] - 1)) * 100 - KOSZT for t, j, tw, lim in Fw])
                ok = np.isfinite(rs); u, o, n, tr = usdt(tws[ok], rs[ok])
                print(f"  {gleb:<10}{mnaz:<30}{ok.sum():>8}{n:>7}{np.nanmean(rs):>+9.3f}{tr:>7.1%}{u:>+9.1f}{o:>+8.1f}", flush=True)

        # ── 1. ROZKLAD WYNIKU (model A i B) ──
        for gleb in (1.0, 2.0):
            for mnaz, ost in MODELE[:2]:
                Fw = wypelnienia(Z, c, l, atr, gleb, ost)
                T = np.array([x[0] for x in Fw]); J = np.array([x[1] for x in Fw])
                TW = np.array([x[2] for x in Fw]); LIM = np.array([x[3] for x in Fw])
                wyj = c[TW + HZ, J]; rynek = (mi[TW + HZ] / mi[TW] - 1) * 100
                surowo = (wyj / LIM - 1) * 100 - KOSZT
                b = beta[TW, J]
                wzg_r = surowo - rynek
                wzg_b = surowo - np.where(np.isfinite(b), b, 1.0) * rynek
                # ta sama pozycja, ale kupiona RYNKOWO w chwili sygnalu (cena zamkniecia t), to samo wyjscie
                rynk_wejscie = (wyj / c[T, J] - 1) * 100 - (mi[TW + HZ] / mi[T] - 1) * 100 - (KOSZT + 0.02 + 0.05)
                # sam sygnal bez limitu: WSZYSTKIE zlecenia, kupno rynkowe na t, 24 h
                Tz = np.array([t for t, j in Z]); Jz = np.array([j for t, j in Z])
                sam = (c[Tz + HZ, Jz] / c[Tz, Jz] - 1) * 100 - (mi[Tz + HZ] / mi[Tz] - 1) * 100 - (KOSZT + 0.02 + 0.05)
                ok = np.isfinite(surowo) & np.isfinite(wzg_r)
                print(f"\n  ROZKLAD — glebokosc {gleb}, model {mnaz}: {ok.sum()} wypelnien", flush=True)
                print(f"    {'miara':<62}{'sr/tx':>9}{'USDT':>9}{'obsun.':>8}", flush=True)
                for opis, rr, tt in (
                        ("surowo (bez odjecia rynku)", surowo, TW),
                        ("wobec rynku (dotychczasowa umowa)", wzg_r, TW),
                        ("wobec rynku x BETA monety z 720 h przed wejsciem", wzg_b, TW),
                        ("te same wypelnienia, ale kupione RYNKOWO w chwili sygnalu", rynk_wejscie, TW)):
                    m = ok & np.isfinite(rr); u, o, n, _ = usdt(tt[m], rr[m])
                    print(f"    {opis:<62}{np.mean(rr[m]):>+9.3f}{u:>+9.1f}{o:>+8.1f}", flush=True)
                m = np.isfinite(sam); u, o, n, _ = usdt(Tz[m], sam[m])
                print(f"    {'SAM SYGNAL: wszystkie zlecenia kupione rynkowo, bez limitu':<62}{np.mean(sam[m]):>+9.3f}{u:>+9.1f}{o:>+8.1f}", flush=True)
                print(f"    srednia beta wypelnionych monet {np.nanmean(b):.2f} (mediana {np.nanmedian(b):.2f})", flush=True)
                # polowy
                for op, mm in (("1. polowa", idx[TW] < pol), ("2. polowa", idx[TW] >= pol)):
                    m = ok & mm; u, _, n, _ = usdt(TW[m], wzg_r[m])
                    print(f"    {op}: {m.sum()} wypelnien, wobec rynku {np.mean(wzg_r[m]):+.3f}%/tx, {u:+.1f} USDT", flush=True)
                if mnaz.startswith("A"):
                    # horyzonty i MAE/MFE
                    lin = []
                    for hh in (1, 4, 12, 24):
                        rh = (c[TW + hh, J] / LIM - 1) * 100 - (mi[TW + hh] / mi[TW] - 1) * 100 - KOSZT
                        lin.append(f"{hh} h {np.nanmean(rh):+.3f}%")
                    mae = np.array([(l[tw:tw + HZ + 1, j].min() / lim - 1) * 100 for tw, j, lim in zip(TW, J, LIM)])
                    mfe = np.array([(h[tw + 1:tw + HZ + 1, j].max() / lim - 1) * 100 for tw, j, lim in zip(TW, J, LIM)])
                    print(f"    po czasie (wobec rynku): " + "  ".join(lin), flush=True)
                    print(f"    MAE (najglebszy dolek w 24 h) mediana {np.nanmedian(mae):+.2f}%  |  MFE (najwyzszy szczyt) mediana {np.nanmedian(mfe):+.2f}%", flush=True)
                    # WYBOR MONETY: w tych samych godzinach zlozenia losowa moneta, ta sama glebokosc i model
                    kon = []
                    for s_ in range(LOS):
                        rng = np.random.default_rng(s_); zaj = {}; Fr = []
                        for t, j in Z:
                            wazne = np.nonzero(np.isfinite(atr[t]) & (atr[t] > 0) & np.isfinite(c[t]))[0]
                            wazne = [x for x in wazne if zaj.get(x, -1) < t]
                            if not wazne: continue
                            jj = rng.choice(wazne); zaj[jj] = t + WAZNE
                            lim = c[t, jj] - gleb * atr[t, jj]
                            if not lim > 0: continue
                            hit = np.nonzero(l[t + 1:t + WAZNE + 1, jj] <= lim * (1 - ost))[0]
                            if len(hit):
                                tw = t + 1 + hit[0]
                                Fr.append((tw, ((c[tw + HZ, jj] / lim - 1) - (mi[tw + HZ] / mi[tw] - 1)) * 100 - KOSZT))
                        Fr = np.array(Fr); mm = np.isfinite(Fr[:, 1])
                        kon.append(usdt(Fr[mm, 0].astype(int), Fr[mm, 1]))
                    m = ok; u0, _, n0, _ = usdt(TW[m], wzg_r[m])
                    ku = np.array([k[0] for k in kon])
                    print(f"    WYBOR MONETY: nasza {u0:+.1f} USDT ({n0} wejsc) wobec losowej monety w tych samych godzinach "
                          f"{ku.mean():+.1f} [{ku.min():+.1f}..{ku.max():+.1f}], wejsc {np.mean([k[2] for k in kon]):.0f} -> bije w {(u0 > ku).mean():.0%}", flush=True)


if __name__ == "__main__":
    main()
