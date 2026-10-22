#!/usr/bin/env python3
"""TRZY HIPOTEZY O KNOTACH (2026-10-22, pomysl uzytkownika, kolejnosc 1 -> 2 -> 3).

Swiat i portfel: swiat_u100 (wdrozony ZBR 21.10 na U100 na tamten dzien, +59,0 / +59,4 %/rok). Swiece 5m tej samej gieldy.
1. PROFIL ZJAZDOW MONETY — glebokosc limitu FNL (dzis 10%) i DEV (dzis 14%, dokladka 1,5 x) per moneta, co miesiac
   WYLACZNIE z 180 dni przed poczatkiem miesiaca:
   Q   kwantyl: rozklad zjazdu monety (FNL: dolek 4 h po zlozeniu / cena, siatka co 4 h; DEV: dolek 24 h / zamkniecie godziny);
       q = odsetek wypelnien przy stalym progu na wszystkich monetach (ta sama liczba wypelnien z zalozenia),
       glebokosc monety = jej wlasny kwantyl q. Moneta zmienna -> glebiej, spokojna -> plycej.
   QW  wynik: dla kazdej glebokosci z siatki (FNL 6..16%, DEV 10..20%) wynik monety w przeszlosci: sredni wynik na wypelnienie
       sciagniety do sredniej wszystkich monet (waga 20 wypelnien) x tempo wypelnien; wybor najlepszej.
   KONTROLA: te same glebokosci rozdane losowo miedzy monety w kazdym miesiacu (10 losowan) — czy liczy sie TRAFIENIE w monete.
   Odniesienie liczby wypelnien: stale 8% / 12% (FNL), 12% / 16% (DEV). Ocena w portfelu ZBR (podmiana nog jednego zrodla).
2. SEKWENCJA PRZED WYPELNIENIEM (diagnoza) — dla wszystkich nog DEV/SNP/FNL/ONE, z zamknietych swiec 5m PRZED swieca wypelnienia
   (swieca wypelnienia = pierwsza 5m z dolkiem <= limit). Cechy: glebokosc wzgledem wlasnej zmiennosci, czas zjazdu od szczytu 4 h,
   liczba impulsow (5m <= -1%), najwieksze odbicie w trakcie zjazdu, ruch ostatnich 15 min, czesc zjazdu na sama swiece wypelnienia,
   obrot 15 min. Tercyle z 1. polowy, wynik w obu polowach.
3. DROGA PO WYPELNIENIU (diagnoza) — po 15/30/60/120/180 min od poczatku swiecy wypelnienia: zmiana wzgledem wejscia, najwieksze
   odbicie, najglebsze dalsze zejscie, czy cena wrocila do szczytu sprzed zjazdu; wygrane vs przegrane; i ile przynosi RESZTA
   trzymania (wynik koncowy - zmiana do tej chwili) w przedzialach zmiany — ujemna reszta = tam wyjscie by pomoglo.
"""
import os, sys, time
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import swiat_u100 as U
m5, W, z = U.m5, U.W, U.z
KOSZT, HMS = U.KOSZT, U.HMS
B = m5.B
SYS4 = U.SYS4
NLOS = int(os.environ.get("NLOS", "10"))
OKNO_D = 180


def wczytaj5(s):
    f = f"{m5.SP}/m5/{s}.parquet"
    if not os.path.exists(f): return None
    x = pd.read_parquet(f)
    if len(x) < 1000: return None
    b = (x.ms.to_numpy() // B).astype(np.int64); b0 = b[0]; n = b[-1] - b0 + 1
    A = {k: np.full(n, np.nan, np.float32) for k in ("h", "l", "c", "v")}
    for k, kk in (("h", "high"), ("l", "low"), ("c", "close"), ("v", "qvol")): A[k][b - b0] = x[kk].to_numpy()
    A["c"] = pd.Series(A["c"]).ffill().to_numpy(np.float32)
    A["b0"] = b0
    return A


def nogi_fnl_d(S, kol, idx, ost, D5, dfun, H5=144):
    """W.nogi_fnl z glebokoscia dfun(j, bar_bezwzgledny)"""
    t0 = idx[0].value // 10 ** 6; out = []; n = S["c"].shape[0]
    for j, s in enumerate(kol):
        A = D5.get(j)
        if A is None: continue
        b0, lo, cl = A["b0"], A["l"], A["c"]; N = len(cl); t = 0
        while t < N - 48 - 1:
            c0 = cl[t]
            if not np.isfinite(c0): t += 1; continue
            lim = c0 * (1 - dfun(j, b0 + t)); okno = lo[t + 1:t + 49] <= lim * (1 - ost); k = int(np.argmax(okno))
            if not okno[k]: t += 48; continue
            tf = t + 1 + k; ex = min(tf + H5, N - 1)
            r_ = (cl[ex] / lim - 1) * 100 - KOSZT; po = lo[tf + 1:ex + 1]; po = po[np.isfinite(po)]
            tfh = ((b0 + tf) * B - t0) / HMS; exh = ((b0 + ex + 1) * B - t0) / HMS
            if np.isfinite(r_) and 0 <= tfh and exh < n:
                out.append(dict(sys="FNL", j=j, t1=tfh, wyj=exh, r1=r_, w1=50.0, t2=None, ce1=lim, tz=((b0 + t + 1) * B - t0) / HMS,
                                m1=(min(po.min() if len(po) else lim, lim * (1 - ost)) / lim - 1) * 100))
            t = ex
    return out


def nogi_dev_d(S, Z, dfun, H=48, ost=0.01, st1=50, st2=100, st_dod=(25, 50)):
    """W.nogi_dok (tryb proc, DEV) z glebokoscia dfun(j, t)"""
    c, l = S["c"], S["l"]; n = c.shape[0]; out = []
    for t, j, typ, anul in Z:
        if t >= n - 24 - H - 2 or not np.isfinite(c[t, j]): continue
        d = dfun(j, t); l1, l2 = c[t, j] * (1 - d), c[t, j] * (1 - 1.5 * d)
        if not l1 > 0: continue
        kon = min(24, anul - 1 - t)
        tw1 = next((t + k for k in range(1, kon + 1) if l[t + k, j] <= l1 * (1 - ost)), 0)
        if not tw1: continue
        tw2 = next((t + k for k in range(tw1 - t, kon + 1) if l2 > 0 and l[t + k, j] <= l2 * (1 - ost)), 0)
        ex = tw1 + H
        r1 = (c[ex, j] / l1 - 1) * 100 - KOSZT
        if not np.isfinite(r1): continue
        lo = l[tw1 + 1:ex + 1, j]; lo = lo[np.isfinite(lo)]
        m1 = (min(lo.min() if len(lo) else l1, l1 * (1 - ost)) / l1 - 1) * 100
        w1, w2 = (st_dod if typ == 0 else (st1, st2))
        e = dict(sys="DEV", j=j, t1=tw1 + 0.5, wyj=ex + 1.0, r1=r1, m1=m1, w1=w1, t2=None, ce1=l1, t0=t, do=t + kon + 1)
        if tw2 and tw2 < ex and l2 > 0:
            lo2 = l[tw2 + 1:ex + 1, j]; lo2 = lo2[np.isfinite(lo2)]
            r2 = (c[ex, j] / l2 - 1) * 100 - KOSZT
            if np.isfinite(r2):
                e.update(t2=tw2 + 0.5 + (0.01 if tw2 == tw1 else 0), r2=r2, w2=w2, ce2=l2,
                         m2=(min(lo2.min() if len(lo2) else l2, l2 * (1 - ost)) / l2 - 1) * 100)
        out.append(e)
    return out


def main():
    Wd = U.zbuduj(); P, S, idx, n, od = Wd["P"], Wd["S"], Wd["idx"], Wd["n"], Wd["od"]
    kol, M, fund, pol = Wd["kol"], Wd["M"], Wd["fund"], Wd["pol"]
    t0 = idx[0].value // 10 ** 6
    D5 = {}
    for j, s in enumerate(kol):
        A = wczytaj5(s)
        if A is not None: D5[j] = A
    print(f"  swiece 5m: {len(D5)}/{len(kol)} monet", flush=True)
    # miesiace: poczatki w godzinach
    mies = pd.date_range(idx[0].normalize().replace(day=1), idx[-1], freq="MS")
    mh = np.array([max(0, idx.searchsorted(m)) for m in mies]); NM = len(mies)
    m_od_h = lambda t: max(0, int(np.searchsorted(mh, t, side="right")) - 1)
    mb = np.array([(t0 + h * HMS) // B for h in mh])                       # poczatek miesiaca w barach 5m (bezwzgl.)
    m_od_b = lambda b: max(0, int(np.searchsorted(mb, b, side="right")) - 1)
    okn_h = OKNO_D * 24; okn_b = OKNO_D * 288

    def popraw(L):
        """funding, uniwersum, od — jak w zbuduj"""
        out = []
        for e in L:
            if e["sys"] == "FNL" and not (0 <= int(e["tz"]) < n and M[int(e["tz"]), e["j"]]): continue
            e["r1"] -= fund(e["j"], e["t1"], e["wyj"])
            if e.get("t2") is not None: e["r2"] -= fund(e["j"], e["t2"], e["wyj"])
            if e["t1"] >= od: out.append(e)
        return out

    def podmien(src, L):
        Q = [dict(e) for e in P if e["sys"] != src] + L
        for i, e in enumerate(Q): e["i"] = i
        return Q

    def sam(L):
        r = np.array([e["r1"] for e in L]); t = np.array([e["t1"] for e in L])
        dni = (n - od) / 24; a, b = r[t < pol], r[t >= pol]
        return (f"{len(r) / dni:4.2f}/d WR {(r > 0).mean():5.1%} sr {r.mean():+5.2f}% | polowy: WR {(a > 0).mean():5.1%} / {(b > 0).mean():5.1%}"
                f", sr {a.mean():+5.2f} / {b.mean():+5.2f}")

    w0 = U.graj(Wd, P, SYS4)
    print(f"\n  ZBR dzis | {U.NAGL}\n  {'dzis':<34} | {U.linia(w0)}", flush=True)

    def wiersz(nz, L, src, dod=""):
        w = U.graj(Wd, podmien(src, L), SYS4)
        print(f"  {nz:<34} | {U.linia(w)} | vs dzis: rok {w['cagr'] - w0['cagr']:+5.1f} / WR {(w['tr'] - w0['tr']) * 100:+4.1f} / "
              f"TxPD {w['txpd'] - w0['txpd']:+5.2f} / spadek {w['dd_ch'] - w0['dd_ch']:+5.1f} / najg. 45 d {w['najg'] - w0['najg']:+5.1f}"
              f" || sam: {sam(L)}{dod}", flush=True)
        return w

    rr = np.random.default_rng(7)
    # ================================================================ 1. PROFIL ZJAZDOW
    print("\n################ 1. PROFIL ZJAZDOW MONETY (glebokosc per moneta z 180 dni przed miesiacem)")
    for src in ("FNL", "DEV"):
        if src == "FNL":
            g0, ost, siatka, ref = 0.10, 0.0075, (0.06, 0.08, 0.10, 0.12, 0.14, 0.16), (0.08, 0.12)
            gen = lambda df: popraw(nogi_fnl_d(S, kol, idx, ost, D5, df))
            # zjazd 4 h po zlozeniu, siatka co 48 barow: (bar bezwzgl., X)
            XS = {}
            for j, A in D5.items():
                lo, cl = A["l"], A["c"]; N = (len(cl) - 49) // 48
                if N < 10: continue
                tt = np.arange(N) * 48
                mn = np.array([np.nanmin(lo[t + 1:t + 49]) if np.isfinite(lo[t + 1:t + 49]).any() else np.nan for t in tt])
                XS[j] = (A["b0"] + tt, mn / cl[tt] - 1)
            m_od = m_od_b; okn = okn_b; pocz = mb
            uni = lambda m, j: M[min(mh[m], n - 1), j]
        else:
            g0, ost, siatka, ref = 0.14, 0.01, (0.10, 0.12, 0.14, 0.16, 0.18, 0.20), (0.12, 0.16)
            gen = lambda df: popraw(nogi_dev_d(S, Wd["Zd"], df))
            c, l = S["c"], S["l"]
            lmin = pd.DataFrame(l[::-1]).rolling(24, min_periods=12).min().to_numpy()[::-1]   # min l[t..t+23]
            XS = {}
            for j in range(len(kol)):
                x = np.full(n, np.nan); x[:-1] = lmin[1:, j] / c[:-1, j] - 1
                XS[j] = (np.arange(n), x)
            m_od = m_od_h; okn = okn_h; pocz = mh
            uni = lambda m, j: M[min(mh[m], n - 1), j]
        prog = (1 - g0) * (1 - ost) - 1
        # Q: glebokosc[m, j]
        GQ = np.full((NM, len(kol)), g0)
        for m in range(NM):
            a, b = pocz[m] - okn, pocz[m]
            past = {j: x[(t >= a) & (t < b) & np.isfinite(x)] for j, (t, x) in XS.items()}
            wsz = [past[j] for j in past if uni(m, j) and len(past[j]) >= 100]
            if not wsz: continue
            q = float(np.mean(np.concatenate(wsz) <= prog))
            for j, x in past.items():
                if len(x) >= 100: GQ[m, j] = np.clip(1 - (1 + np.quantile(x, q)) / (1 - ost), 0.03, 0.35)
        # QW: nogi przy kazdej stalej glebokosci, wynik monety w przeszlosci
        STAL = {g: gen(lambda j, t, g=g: g) for g in siatka}
        TT = {g: (np.array([e["t1"] for e in L]), np.array([e["j"] for e in L]), np.array([e["r1"] for e in L])) for g, L in STAL.items()}
        GW = np.full((NM, len(kol)), g0)
        for m in range(NM):
            a, b = mh[m] - okn_h, mh[m]
            if a < 0: continue
            sc = np.full((len(siatka), len(kol)), -np.inf)
            for gi, g in enumerate(siatka):
                t1, jj, r1 = TT[g]; k = (t1 >= a) & (t1 < b)
                if k.sum() < 30: continue
                gm = r1[k].mean()
                nj = np.bincount(jj[k], minlength=len(kol)); sj = np.bincount(jj[k], weights=r1[k], minlength=len(kol))
                sc[gi] = (sj + 20 * gm) / (nj + 20) * (nj + 1)
            ok = np.isfinite(sc).any(axis=0)
            GW[m, ok] = np.array(siatka)[np.argmax(sc[:, ok], axis=0)]
        print(f"\n  === {src}: dzis {g0:.0%}. Q: glebokosci (mediana / 10%-90%) {np.median(GQ[6:]):.1%} / {np.quantile(GQ[6:], 0.1):.1%}-"
              f"{np.quantile(GQ[6:], 0.9):.1%}; QW: wybory " + ", ".join(f"{g:.0%} {np.mean(GW[6:] == g):.0%}" for g in siatka), flush=True)
        # odtworzenie dzisiejszych nog
        L10 = STAL[g0]; Lw = [e for e in P if e["sys"] == src]
        print(f"  odtworzenie {src} {g0:.0%}: {len(L10)} nog, suma {sum(e['r1'] for e in L10):.0f}% vs w swiecie {len(Lw)}, "
              f"{sum(e['r1'] for e in Lw):.0f}%", flush=True)
        wiersz(f"{src} stale {g0:.0%} (odtworzenie)", L10, src)
        for g in ref: wiersz(f"{src} stale {g:.0%} (odniesienie)", STAL[g], src)
        for nz, G in (("Q kwantyl monety", GQ), ("QW wynik monety", GW)):
            df = (lambda G: (lambda j, t: G[m_od(t), j]))(G)
            w = wiersz(f"{src} {nz}", gen(df), src)
            kon = []
            for _ in range(NLOS):
                Gp = G.copy()
                for m in range(NM): Gp[m] = G[m, rr.permutation(len(kol))]
                kon.append(U.graj(Wd, podmien(src, gen((lambda G: (lambda j, t: G[m_od(t), j]))(Gp))), SYS4))
            print(f"    KONTROLA (losowe rozdanie tych glebokosci, {NLOS}x): rok {np.mean([k['cagr'] for k in kon]):+6.1f} "
                  f"(metoda lepsza {sum(w['cagr'] > k['cagr'] for k in kon)}/{NLOS}), WR {np.mean([k['tr'] for k in kon]):5.1%}, "
                  f"TxPD {np.mean([k['txpd'] for k in kon]):4.2f}, spadek {np.mean([k['dd_ch'] for k in kon]):6.1f} "
                  f"(plytszy {sum(w['dd_ch'] > k['dd_ch'] for k in kon)}/{NLOS})", flush=True)

    # ================================================================ 2 i 3: cechy przed i droga po wypelnieniu
    KK = (2, 5, 11, 23, 35); MIN = (15, 30, 60, 120, 180)
    R = []
    for e in P:
        if e["sys"] not in SYS4: continue
        A = D5.get(e["j"])
        if A is None: continue
        sms = t0 + (np.floor(e["t1"]) if e["sys"] in ("DEV", "SNP") else e["t1"]) * HMS
        b = int(sms // B) - A["b0"]; lim = e["ce1"]
        if b < 2100 or b + 60 >= len(A["c"]): continue
        hh, ll, cc, vv = A["h"], A["l"], A["c"], A["v"]
        f = next((b + k for k in range(13) if ll[b + k] <= lim * 1.0005), None)
        if f is None: continue
        hi = hh[f - 48:f]
        if not np.isfinite(hi).any(): continue
        kp = int(np.nanargmax(hi)); P0 = hi[kp]; a0 = f - 48 + kp
        lr = np.diff(np.log(cc[f - 2016:f])); vol = np.nanstd(lr) * np.sqrt(48)
        seg_l = np.fmin.accumulate(np.nan_to_num(ll[a0:f], nan=np.inf)) if f > a0 else np.array([P0])
        odb = np.nanmax(hh[a0:f] / seg_l - 1) if f > a0 else 0.0
        v15 = np.nansum(vv[f - 3:f]); vmed = np.nanmedian(pd.Series(vv[f - 288:f]).rolling(3).sum().to_numpy()[2:])
        rz = cc[f - 48:f] / cc[f - 49:f - 1] - 1
        x = dict(sys=e["sys"], t1=e["t1"], r=e["r1"], gl_wzgl=np.log(P0 / lim) / vol if vol > 0 else np.nan,
                 czas_zjazdu=(f - a0) * 5, impulsy=float(np.nansum(rz <= -0.01)), odbicie_w_trakcie=odb * 100,
                 ost15=(cc[f - 1] / cc[f - 4] - 1) * 100, czesc_na_swiece=(cc[f - 1] - lim) / (P0 - lim) if P0 > lim else np.nan,
                 obrot15=v15 / vmed if vmed > 0 else np.nan)
        for k, mi in zip(KK, MIN):
            x[f"zm{mi}"] = (cc[f + k] / lim - 1) * 100
            x[f"up{mi}"] = (np.nanmax(hh[f + 1:f + k + 1]) / lim - 1) * 100
            x[f"dn{mi}"] = (np.nanmin(ll[f + 1:f + k + 1]) / lim - 1) * 100
            x[f"odz{mi}"] = float(np.nanmax(hh[f + 1:f + k + 1]) >= P0)
        R.append(x)
    R = pd.DataFrame(R); R["p2"] = R.t1 >= pol
    print(f"\n  nog z odnaleziona swieca wypelnienia 5m: " + ", ".join(f"{s} {(R.sys == s).sum()}/{sum(e['sys'] == s for e in P)}" for s in SYS4))
    st = lambda r: f"{len(r):5d} WR {(r > 0).mean():5.1%} sr {r.mean():+6.2f}" if len(r) else "    0"
    print("\n################ 2. SEKWENCJA PRZED WYPELNIENIEM — tercyle z 1. polowy | 1. polowa | 2. polowa | roznica sr. T3-T1 (1. / 2.)")
    CE = ["gl_wzgl", "czas_zjazdu", "impulsy", "odbicie_w_trakcie", "ost15", "czesc_na_swiece", "obrot15"]
    for s in SYS4:
        X = R[R.sys == s]
        if len(X) < 90: continue
        print(f"  --- {s} (wszystkie: 1. {st(X[~X.p2].r)} | 2. {st(X[X.p2].r)})")
        for c_ in CE:
            a = X[~X.p2][c_].dropna()
            if a.nunique() < 3: continue
            q1, q2 = np.quantile(a, [1 / 3, 2 / 3])
            if q1 == q2: q2 = q1 + 1e-9
            tc = np.where(X[c_] <= q1, 0, np.where(X[c_] <= q2, 1, 2)); tc = np.where(X[c_].isna(), -1, tc)
            lin = []; rz_ = []
            for h in (False, True):
                Y = X[X.p2 == h]; tY = tc[(X.p2 == h).to_numpy()]
                lin.append(" / ".join(st(Y.r[tY == k]) for k in range(3)))
                rz_.append(Y.r[tY == 2].mean() - Y.r[tY == 0].mean())
            print(f"    {c_:<18} progi {q1:7.2f} {q2:7.2f} | {lin[0]} | {lin[1]} | {rz_[0]:+5.2f} / {rz_[1]:+5.2f}")
    print("\n################ 3. DROGA PO WYPELNIENIU")
    for s in SYS4:
        X = R[R.sys == s]
        if len(X) < 90: continue
        wg, pg = X[X.r > 0], X[X.r <= 0]
        print(f"  --- {s}: mediany wygrane ({len(wg)}) / przegrane ({len(pg)}) — zmiana | najw. odbicie | najgl. zejscie | wrocila do szczytu")
        for mi in MIN:
            print(f"    {mi:3d} min: {wg[f'zm{mi}'].median():+6.2f} / {pg[f'zm{mi}'].median():+6.2f} | {wg[f'up{mi}'].median():+6.2f} / "
                  f"{pg[f'up{mi}'].median():+6.2f} | {wg[f'dn{mi}'].median():+6.2f} / {pg[f'dn{mi}'].median():+6.2f} | "
                  f"{wg[f'odz{mi}'].mean():5.1%} / {pg[f'odz{mi}'].mean():5.1%}")
        print(f"    RESZTA trzymania (wynik koncowy - zmiana do tej chwili) w przedzialach zmiany, 1. / 2. polowa: n, WR koncowa, sr. reszta")
        PRZ = [(-1e9, -5), (-5, -2), (-2, 0), (0, 2), (2, 5), (5, 1e9)]
        for mi in MIN:
            cz = []
            for a, b in PRZ:
                k = (X[f"zm{mi}"] > a) & (X[f"zm{mi}"] <= b)
                pp = []
                for h in (False, True):
                    Y = X[k & (X.p2 == h)]
                    pp.append(f"{len(Y):4d} {(Y.r > 0).mean() if len(Y) else 0:4.0%} {(Y.r - Y[f'zm{mi}']).mean() if len(Y) else 0:+5.2f}")
                cz.append(f"[{max(a, -99):+.0f},{min(b, 99):+.0f}] " + " / ".join(pp))
            print(f"    {mi:3d} min: " + " | ".join(cz))
        for mi in (60, 180):
            pp = []
            for v in (1.0, 0.0):
                for h in (False, True):
                    Y = X[(X[f"odz{mi}"] == v) & (X.p2 == h)]
                    pp.append(f"{len(Y)} WR {(Y.r > 0).mean() if len(Y) else 0:.0%} sr {Y.r.mean() if len(Y) else 0:+.2f}")
            print(f"    wrocila do szczytu w {mi} min: TAK {pp[0]} / {pp[1]} | NIE {pp[2]} / {pp[3]}")
    print(f"(czas {time.time() - Wd['t_']:.0f} s)")


if __name__ == "__main__":
    main()
