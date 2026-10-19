#!/usr/bin/env python3
"""CO DALEJ PO PROCENTACH (2026-10-14, notatka CO_DALEJ_PO_PROCENTACH). Wszystko przy glebokosci w stalym %.

Uklad odniesienia = DOC: noga 1 = cena x (1 - 16%), dokladka = cena x (1 - 24%) za x2, F+S, prog rangi 0,4, K=3 na godz.
po rozstepie, 50 + 100, saldo/pulap 1000, 24 h, surowo, kolejnosc wypelnien z minut 1m (kto pierwszy), model A i C.

TRYB sym (symulacje portfela, ZBIOR=98 albo 133):
  S1  siatka w % (DEV: SNP + siatka + 48 h): rozstepy (dzis na DEV) wobec 16% / 18%, siatka ranga 0,70 i 0,0, siatka 24 h
  A1  kolejnosc kandydatow losowa zamiast po rozstepie (4 losowania)
  A3  bez filtra F+S (prog 0,4 i 0,0)
  A4  K = 1 / 3 / 5 / 10
  K(stres), K(dyspersja): K=10 w godzinach skrajnego stanu (gorne albo dolne 20%, prog z poprzednich 30 dni), K=3 poza nimi;
      kontrola: tyle samo godzin z K=10 losowo (8 losowan)
TRYB zap (zapytania na poziomie zlecenia/wypelnienia, oba zbiory, model A, bez portfela — kazde zlecenie osobno):
  Z2  stres przekroju w godzinie zlozenia (mediana zmiany godzinowej, odsetek monet na nowym dolku 24 h, odsetek pod VWAP 24 h)
  Z3  dyspersja przekroju (odchylenie zmian godzinowych 98/133 monet)
      -> kwintyle: zlecen, szansa wypelnienia, wynik na wypelnienie, trafnosc, wartosc na zlecenie; osobno trojka i miejsca 4-10
  Z4  glebokosc knota w swiecy wypelnienia -> wynik wejscia po zamknieciu tej swiecy (uczciwa "ciagla drabina")
  Z5  powrot do ref (mediana zamkniec 24 h przed wypelnieniem): odsetek w 48 h, czas, wynik przy powrocie wobec 24/48 h
  Z6  godzina zlozenia i wypelnienia (UTC): 24 kubly, zgodnosc polow
"""
import os, sys
import numpy as np, pandas as pd
os.environ.setdefault("TYLKO_P5", "1")
import p5_p7 as q
p, km = q.p, q.km
ZDK = p.zdarzenie
GLEB = {"D": 0.16}                 # None = rozstepy (G1/G2), liczba = staly ulamek ceny
A_, C_ = 0.0005, 0.01


def zdarzenie(t, j, typ, S, ost, anul=10 ** 9):
    if GLEB["D"] is None:
        return ZDK(t, j, typ, S, ost, anul)
    c, l = S["c"], S["l"]
    if t >= c.shape[0] - p.WAZNE - p.H - 1 or not np.isfinite(c[t, j]): return None
    l1 = c[t, j] * (1 - GLEB["D"]); l2 = c[t, j] * (1 - 1.5 * GLEB["D"])
    kon = min(p.WAZNE, anul - 1 - t)
    tw1 = next((t + k for k in range(1, kon + 1) if l[t + k, j] <= l1 * (1 - ost)), 0)
    if not tw1: return None
    tw2 = next((t + k for k in range(tw1 - t, kon + 1) if l[t + k, j] <= l2 * (1 - ost)), 0)
    km.ZD.append((tw1, j, l1, 1))
    if tw2: km.ZD.append((tw2, j, l2, 2))
    return (tw1, tw2, j, l1, l2, typ)


def zlecenia(S, kg, prog=0.4, fs=True, los=None, siatka=False, prog_s=0.70, z_miejscem=False):
    """jak pomysly_krach.zlecenia, z opcjami: bez F+S, losowa kolejnosc, prog siatki; z_miejscem -> (t, j, typ, anul, miejsce)"""
    FS, pc, ap, atr, c, zyje = S["FS"], S["pc"], S["ap"], S["atr"], S["c"], S["zyje"]
    n = c.shape[0]; zaj, out, sia = {}, [], {}
    for t in range(320, n - p.WAZNE - 72 - 2):
        ok = np.isfinite(atr[t]) & (atr[t] > 0) & zyje[t]
        m = (pc[t] >= prog) & ok
        if fs: m &= FS[t]
        kand = np.where(m)[0]
        kand = los.permutation(kand) if los is not None else kand[np.argsort(-ap[t][kand])]
        nowe = 0
        for j in kand:
            if nowe >= kg[t]: break
            if zaj.get(j, -1) >= t:
                if j not in sia: continue
                i = sia.pop(j); o = out[i]; out[i] = (o[0], o[1], o[2], t) + o[4:]
            zaj[j] = t + p.WAZNE; sia.pop(j, None)
            out.append((t, j, 1 if nowe < 3 else 0, 10 ** 9) + ((nowe,) if z_miejscem else ())); nowe += 1
        if siatka:
            for j in np.where((pc[t] >= prog_s) & ok)[0]:
                if zaj.get(j, -1) >= t: continue
                zaj[j] = t + p.WAZNE; sia[j] = len(out); out.append((t, j, 0, 10 ** 9) + ((-1,) if z_miejscem else ()))
    return out


def wczytaj(zb):
    D = pd.read_parquet(p.SWIECE); D["timestamp"] = pd.to_datetime(D.timestamp)
    if zb == "98": D = D[D.grana]
    S = p.przygotuj(D); kol = sorted(D.sym.unique()); idx = S["idx"]
    P = lambda k: D.pivot(index="timestamp", columns="sym", values=k).reindex(index=idx, columns=kol).to_numpy()
    S["h"], S["v"], S["cz"] = P("high"), P("volume"), P("close")
    return D, S, kol, idx


def stany(S):
    """stan przekroju w godzinie t (znany na jej zamknieciu): mediana zmiany, odsetek na nowym dolku 24 h, odsetek pod VWAP 24 h, dyspersja"""
    c, l, cz, v = S["cz"], S["l"], S["cz"], S["v"]
    r = c[1:] / c[:-1] - 1; r = np.vstack([np.full((1, c.shape[1]), np.nan), r])
    with np.errstate(all="ignore"):
        med = np.nanmedian(r, axis=1); dys = np.nanstd(r, axis=1)
        lmin = pd.DataFrame(l).rolling(24, min_periods=24).min().shift(1).to_numpy()
        dolek = np.where(np.isfinite(lmin) & np.isfinite(l), (l <= lmin).astype(float), np.nan)
        pv = pd.DataFrame(c * v).rolling(24, min_periods=24).sum().to_numpy(); vv = pd.DataFrame(v).rolling(24, min_periods=24).sum().to_numpy()
        vwap = pv / vv; pod = np.where(np.isfinite(vwap) & np.isfinite(c), (c < vwap).astype(float), np.nan)
        return {"mediana zmiany godz.": med, "odsetek na nowym dolku 24h": np.nanmean(dolek, axis=1),
                "odsetek pod VWAP 24h": np.nanmean(pod, axis=1), "dyspersja przekroju": dys}


def sym(zb):
    p.zdarzenie = zdarzenie
    D, S, kol, idx = wczytaj(zb); n = S["c"].shape[0]; dni = (idx[-1] - idx[320]).days
    print(f"=== {zb} monet, {idx[320]:%Y-%m-%d}..{idx[-1]:%Y-%m-%d}, kolejnosc minutowa, surowo, saldo/pulap 1000", flush=True)

    def gra(Z, ost, H=24, sia=False):
        st = {1: (50.0, 100.0), 0: ((25.0, 50.0) if sia else (50.0, 100.0)), 2: (50.0, 100.0)}
        p.H = H; p.graj = km.ORYG_GRAJ
        q.minuty(S, kol, idx, lambda: p.graj(Z, S, ost, stawki=st, surowo=True), ost)
        p.graj = q.GRAJ
        w = p.graj(Z, S, ost, stawki=st, surowo=True); a = np.array(w["pnl_lista"])
        dz = pd.Series([x[2] for x in w["pozycje"]], index=idx[np.minimum([x[0] for x in w["pozycje"]], n - 1)].normalize())
        g10 = dz.groupby(level=0).sum().sort_values().iloc[:10].sum()
        rok = w["u"] / dni * 365.25
        return rok, (f"na rok {rok:+5.0f}, wejsc/d {w['txpd']:.2f}, traf. {w['tr']:.1%}, PF {a[a > 0].sum() / max(1e-9, -a[a < 0].sum()):.2f}, "
                     f"10 najg. dni {g10:+.0f}, spadek {w['ou']:+.0f}, lata {'/'.join(f'{x:+.0f}' for x in w['lata'].values)}")

    def wiersz(nazwa, Z, H=24, sia=False, tylko_a=False):
        out = {}
        for mn, ost in (("A", A_),) + ((("C", C_),) if not tylko_a else ()):
            out[mn], txt = gra(Z, ost, H, sia)
            print(f"  {nazwa:<44} {mn}: {txt}", flush=True)
        return out

    K3 = np.full(n, 3)
    if os.environ.get("TYLKO_K"):
        return stan_k(S, n, wiersz, gra, os.environ["TYLKO_K"].split("|"))
    print("\nODNIESIENIE (DOC: 16% + 24%, F+S, prog 0,4, K=3, po rozstepie)")
    GLEB["D"] = 0.16; Z0 = zlecenia(S, K3); wiersz("DOC 16%", Z0)

    print("\nS1 — SIATKA W % (uklad DEV: SNP + siatka ranga >= 0,70, 25+50, 48 h)")
    GLEB["D"] = None; wiersz("DEV dzis: 2,0 + 3,0 rozstepu, 48 h", zlecenia(S, K3, siatka=True), 48, True)
    for d in (0.16, 0.18):
        GLEB["D"] = d
        wiersz(f"siatka {d:.0%}, 48 h", zlecenia(S, K3, siatka=True), 48, True)
    GLEB["D"] = 0.16
    wiersz("siatka 16%, 24 h", zlecenia(S, K3, siatka=True), 24, True)
    wiersz("siatka 16%, ranga siatki >= 0,0 (kazda moneta), 48 h", zlecenia(S, K3, siatka=True, prog_s=0.0), 48, True)
    wiersz("siatka 16%, ranga siatki >= 0,40, 48 h", zlecenia(S, K3, siatka=True, prog_s=0.40), 48, True)

    print("\nA1 — KOLEJNOSC KANDYDATOW LOSOWA (16%, 4 losowania, model A; srednia)")
    L = [gra(zlecenia(S, K3, los=np.random.default_rng(10 + s)), A_)[0] for s in range(4)]
    print(f"  losowa kolejnosc A: na rok sr {np.mean(L):+.0f} (min {min(L):+.0f}, max {max(L):+.0f})", flush=True)

    print("\nA3 — BEZ FILTRA F+S (16%, K=3)")
    wiersz("bez F+S, prog rangi 0,4", zlecenia(S, K3, fs=False))
    wiersz("bez F+S, prog rangi 0,0 (kazda moneta, kazda godzina)", zlecenia(S, K3, prog=0.0, fs=False))

    print("\nA4 — K NOWYCH ZLECEN NA GODZINE (16%, F+S)")
    for k in (1, 5, 10):
        wiersz(f"K = {k}", zlecenia(S, np.full(n, k)))

    stan_k(S, n, wiersz, gra, ("odsetek na nowym dolku 24h", "odsetek pod VWAP 24h", "dyspersja przekroju"))


def stan_k(S, n, wiersz, gra, nazwy):
    print("\nK = f(STANU): K=10 w godzinach skrajnego stanu (prog = 80. / 20. percentyl z poprzednich 30 dni), inaczej K=3")
    GLEB["D"] = 0.16
    ST = stany(S)
    for nazwa in nazwy:
        x = pd.Series(ST[nazwa])
        for strona, qq in (("gorne 20%", 0.8), ("dolne 20%", 0.2)):
            thr = x.rolling(720, min_periods=240).quantile(qq).shift(1).to_numpy()
            mask = (x.to_numpy() >= thr) if qq > 0.5 else (x.to_numpy() <= thr)
            mask &= np.isfinite(thr); mask[:320] = False
            kg = np.where(mask, 10, 3)
            u = wiersz(f"{nazwa}, {strona} ({mask.mean():.0%} godz.)", zlecenia(S, kg))
            zakres = np.arange(320, n); Lk = []
            for s in range(8):
                r = np.random.default_rng(50 + s); kk = np.full(n, 3); kk[r.choice(zakres, int(mask.sum()), replace=False)] = 10
                Lk.append(gra(zlecenia(S, kk), A_)[0])
            print(f"    kontrola (tyle samo godzin K=10 losowo) A: sr {np.mean(Lk):+.0f}, pobite {np.mean([u['A'] > y for y in Lk]):.0%}", flush=True)


def kwintyle(df, kol_x, tyt):
    print(f"  {tyt}")
    df = df[np.isfinite(df[kol_x])].copy()
    df["kw"] = pd.qcut(df[kol_x].rank(method="first"), 5, labels=["Q1 (najnizszy)", "Q2", "Q3", "Q4", "Q5 (najwyzszy)"])
    pol = df.t.median()
    for (k, g) in df.groupby("kw", observed=True):
        w = g.r1.dropna()
        h = [g[g.t < pol], g[g.t >= pol]]
        wz = [x.r1.fillna(0).mean() for x in h]
        print(f"    {k:<15} x {g[kol_x].min():+.4f}..{g[kol_x].max():+.4f} | zlecen {len(g):>6}, wypeln. {g.r1.notna().mean():6.2%}, "
              f"wynik/wypeln. {w.mean():+6.2f}%, traf. {np.mean(w > 0):5.1%}, wartosc/zlecenie {g.r1.fillna(0).mean():+.4f}% "
              f"(polowy {wz[0]:+.4f} / {wz[1]:+.4f})", flush=True)


def zap(zb):
    p.zdarzenie = zdarzenie; GLEB["D"] = 0.16; p.H = 24
    D, S, kol, idx = wczytaj(zb); n = S["c"].shape[0]
    c, l, h = S["c"], S["l"], S["h"]
    print(f"\n=== ZAPYTANIA, {zb} monet, {idx[320]:%Y-%m-%d}..{idx[-1]:%Y-%m-%d}, 16% + 24%, model A, kazde zlecenie osobno (bez portfela)", flush=True)
    Z = zlecenia(S, np.full(n, 10), z_miejscem=True)
    R = []
    for t, j, typ, anul, m in Z:
        e = zdarzenie(t, j, typ, S, A_)
        if t + 24 + 50 >= n: continue
        if not e:
            R.append((t, j, m, np.nan, 0, 0, np.nan, np.nan)); continue
        tw1, tw2, _, l1, l2, _ = e
        if tw1 + 72 >= n: continue
        r1 = (c[tw1 + 24, j] / l1 - 1) * 100 - p.KOSZT
        R.append((t, j, m, r1, tw1, tw2, l1, l2))
    R = pd.DataFrame(R, columns=["t", "j", "m", "r1", "tw1", "tw2", "l1", "l2"])
    km.ZD.clear()
    print(f"  zlecen {len(R)}, wypelnien {R.r1.notna().sum()} (trojka: {R[R.m < 3].r1.notna().sum()}, miejsca 4-10: {R[R.m >= 3].r1.notna().sum()})")

    print("\nZ2/Z3 — STAN PRZEKROJU W GODZINIE ZLOZENIA (kwintyle)")
    ST = stany(S)
    for nazwa, x in ST.items():
        R["x"] = x[R.t.to_numpy()]
        kwintyle(R[R.m < 3], "x", f"{nazwa} — pierwsza trojka (dzisiejsze zlecenia)")
        kwintyle(R[R.m >= 3], "x", f"{nazwa} — miejsca 4-10 (to, co dodaje wiekszy K)")

    F = R[R.r1.notna()].copy(); F["tw1"] = F.tw1.astype(int)
    tw, jj = F.tw1.to_numpy(), F.j.to_numpy()

    print("\nZ4 — GLEBOKOSC KNOTA W SWIECY WYPELNIENIA (limit - dolek) / limit -> wejscie po ZAMKNIECIU tej swiecy, 24 h")
    F["g"] = (F.l1 - l[tw, jj]) / F.l1
    F["rz"] = (c[tw + 24, jj] / c[tw, jj] - 1) * 100 - p.KOSZT
    F["dok_ta_sama"] = (F.tw2 == F.tw1)
    F["kw"] = pd.qcut(F.g.rank(method="first"), 5, labels=["Q1 (plytki)", "Q2", "Q3", "Q4", "Q5 (gleboki)"])
    pol = F.t.median()
    for k, g in F.groupby("kw", observed=True):
        hh = [g[g.t < pol].rz.mean(), g[g.t >= pol].rz.mean()]
        print(f"    {k:<13} knot {g.g.min():.1%}..{g.g.max():.1%} | wypelnien {len(g):>5}, noga 1 {g.r1.mean():+6.2f}% (traf. {np.mean(g.r1 > 0):.1%}), "
              f"wejscie po zamknieciu swiecy {g.rz.mean():+6.2f}% (traf. {np.mean(g.rz > 0):.1%}; polowy {hh[0]:+.2f} / {hh[1]:+.2f}), "
              f"dokladka 24% w tej samej swiecy {g.dok_ta_sama.mean():.0%}", flush=True)
    print(f"    wszystkie: wejscie po zamknieciu swiecy {F.rz.mean():+.2f}%, losowe wejscie po zamknieciu dowolnej godziny tej monety: "
          f"{np.nanmean([(c[t_ + 24, j_] / c[t_, j_] - 1) * 100 - p.KOSZT for t_, j_ in zip(np.random.default_rng(1).integers(320, n - 30, 20000), np.random.default_rng(2).choice(F.j.to_numpy(), 20000))]):+.2f}%")

    print("\nZ5 — POWROT DO REF (mediana zamkniec 24 h przed swieca wypelnienia), szukany od nastepnej godziny do 48 h")
    ref = np.array([np.nanmedian(c[t_ - 24:t_, j_]) for t_, j_ in zip(tw, jj)])
    wr_c, wr_h, czas = [], [], []
    for i, (t_, j_) in enumerate(zip(tw, jj)):
        kz = next((k for k in range(1, 49) if c[t_ + k, j_] >= ref[i]), 0)
        kh = next((k for k in range(1, 49) if h[t_ + k, j_] >= ref[i]), 0)
        czas.append(kh if kh else np.nan)
        e24 = c[t_ + 24, j_]
        wr_c.append(c[t_ + kz, j_] if kz and kz < 24 else e24)       # wyjscie na zamknieciu godziny powrotu, inaczej zegar 24 h
        wr_h.append(ref[i] if kh and kh < 24 else e24)               # zlecenie sprzedazy na ref (limit), inaczej zegar 24 h
    czas = np.array(czas); l1 = F.l1.to_numpy()
    w = lambda x: (np.asarray(x) / l1 - 1) * 100 - p.KOSZT
    r24, r48 = w(c[tw + 24, jj]), w(c[tw + 48, jj]); rc, rh = w(wr_c), w(wr_h)
    hold_h = np.where(np.isfinite(czas) & (czas < 24), czas, 24)
    print(f"    ref ponad limitem srednio {np.mean(ref / l1 - 1):.1%}; wraca w 48 h: {np.isfinite(czas).mean():.1%}, w 24 h: {np.mean(czas < 24):.1%}; "
          f"mediana czasu powrotu (gdy wraca) {np.nanmedian(czas):.0f} h")
    for nazwa, x in (("zegar 24 h (dzis)", r24), ("zegar 48 h", r48), ("sprzedaz limitem na ref, inaczej 24 h", rh),
                     ("wyjscie na zamknieciu po powrocie, inaczej 24 h", rc)):
        print(f"    {nazwa:<48} sr {np.mean(x):+6.2f}%, traf. {np.mean(x > 0):.1%}, 10% najgorszych {np.mean(np.sort(x)[:len(x) // 10]):+.2f}%")
    print(f"    sredni czas trzymania przy wyjsciu na ref: {hold_h.mean():.1f} h wobec 24 h; wynik na godzine trzymania {np.mean(rh) / hold_h.mean():+.3f}% wobec {np.mean(r24) / 24:+.3f}%")
    print(f"    udzial wyniku 24 h zrealizowany przy powrocie (gdy wraca < 24 h): {np.mean(rh[czas < 24]) / max(1e-9, np.mean(r24[czas < 24])):.0%}")

    print("\nZ6 — GODZINA UTC (wartosc na zlecenie = wynik po wypelnieniu albo 0; zgodnosc polow)")
    R["hz"] = idx[R.t.to_numpy()].hour; R["v"] = R.r1.fillna(0); pol = R.t.median()
    F["hw"] = idx[tw].hour
    for nazwa, df, kolh, kolv in (("godzina zlozenia (wartosc na zlecenie)", R, "hz", "v"), ("godzina wypelnienia (wynik na wypelnienie)", F, "hw", "r1")):
        a = df[df.t < pol].groupby(kolh)[kolv].mean().reindex(range(24)); b = df[df.t >= pol].groupby(kolh)[kolv].mean().reindex(range(24))
        top = a.sort_values().index[-8:]
        print(f"  {nazwa}: korelacja polow {a.corr(b):+.2f}; 8 najlepszych godzin z 1. polowy w 2. polowie {b[top].mean():+.4f} wobec reszty {b.drop(top).mean():+.4f}")
        cal = df.groupby(kolh)[kolv].agg(["mean", "size"])
        print("    " + " ".join(f"{hh:02d}:{cal.loc[hh, 'mean']:+.3f}" for hh in cal.index), flush=True)


if __name__ == "__main__":
    tryb, zb = sys.argv[1], sys.argv[2]
    (sym if tryb == "sym" else zap)(zb)
