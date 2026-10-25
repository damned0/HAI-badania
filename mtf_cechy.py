#!/usr/bin/env python3
"""CECHY MTF PRZY NOGACH ZBR (2026-10-25, "a moze cechowania wedlug tych pdfow" -> "Tak porachuj to").

Odniesienie: ZBR jak dzis (C: 40+40 x 0,25, krach, dokladka FNL 18%). Cechy liczone z swiec 5m ZAMKNIETYCH przed swieca wypelnienia
(plus sam fakt wypelnienia limitu = cena ce1 osiagnieta). Czas lokalny = Europe/Warsaw.
 1 SSL: wypelnienie PONIZEJ dolka poprzedniego dnia UTC (zebranie PDL) / ponizej dolka Azji (2:00-5:00, gdy po 5:00) / zadne
 2 PREMIUM/DISCOUNT: miejsce ce1 w zakresie POPRZEDNIEGO tygodnia (pon 00 UTC): pod dolkiem / dolna polowa / gorna polowa
 3 KILLZONE: wypelnienie w Londynie 9:00-12:30 albo NY 15:30-18:00
 4 PROFIL TYGODNIA: pon-wt / sr / czw-pt / weekend
 5 CISD PO WEJSCIU (wyjscie): w ciagu W h od wypelnienia zamkniecie 5m nad otwarciem pierwszej swiecy nogi spadkowej do dolka po
   wypelnieniu. Regula: BRAK CISD do W h -> zamknij po W h (W 1 / 3 / 6). Kontrola: ten sam odsetek nog ucinany losowo.
Najpierw opis (sredni wynik nogi wg kubelka, wg zrodla, polowy), potem portfel: wyciecie najgorszego kubelka / x1,5 najlepszego
vs losowe oznaczenie tego samego odsetka w kazdym (zrodlo, miesiac), 5x.
"""
import os, sys, time
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import swiat_u100 as U
m5, z = U.m5, U.z
SYS4 = U.SYS4; KOSZT, HMS, B = z.KOSZT, z.HMS, m5.B
EK = dict(ekstra=dict(E=40, m=0.25, usd=0.0))
DZ = 288


def main():
    Wd = U.zbuduj(); P, S, idx, n, fund, od, kol = Wd["P"], Wd["S"], Wd["idx"], Wd["n"], Wd["fund"], Wd["od"], Wd["kol"]
    c = S["c"]; kr = Wd["krach"]; rr = np.random.default_rng(31)
    t0 = idx[0].value // 10 ** 6; g5 = lambda x: int((x * HMS + t0) // B)
    Q = []
    cache = {}
    def m5c(j):
        if j not in cache:
            r = m5.wczytaj(kol[j]) if os.path.exists(f"{m5.SP}/m5/{kol[j]}.parquet") else None
            if r is not None:
                b0, lo, cl = r; nb = len(lo); ab = b0 + np.arange(nb)
                dzien = ab // DZ; tydz = (dzien + 3) // 7
                lo_f = np.where(np.isfinite(lo), lo, cl)
                dmin = pd.Series(lo_f).groupby(dzien).min(); wmin = pd.Series(lo_f).groupby(tydz).min(); wmax = pd.Series(cl).groupby(tydz).max()
                t = pd.to_datetime(ab * B, unit="ms", utc=True).tz_convert("Europe/Warsaw")
                mloc = (t.hour * 60 + t.minute).to_numpy(); dow = t.dayofweek.to_numpy()
                r = dict(b0=b0, lo=lo_f, cl=cl, dzien=dzien, tydz=tydz, dmin=dmin, wmin=wmin, wmax=wmax, mloc=mloc, dow=dow)
            cache.clear() if len(cache) > 3 else None
            cache[j] = r
        return cache[j]
    for e in P:   # dokladka FNL 18% jak na zywo
        if e["sys"] == "FNL":
            r = m5c(e["j"])
            if r is not None:
                b0, lo = r["b0"], r["lo"]; a = g5(e["t1"]) - b0; b = g5(e["wyj"]) - b0 - 1
                if 0 <= a <= b < len(lo):
                    wy = e["ce1"] * (1 + (e["r1"] + fund(e["j"], e["t1"], e["wyj"]) + KOSZT) / 100)
                    lim2 = e["ce1"] / 0.90 * 0.82; ok = lo[a:b + 1] <= lim2 * (1 - 0.0075)
                    if ok.any():
                        k = int(np.argmax(ok)); t2 = min(((b0 + a + k + 1) * B - t0) / HMS, e["wyj"] - 1e-6)
                        e = dict(e, t2=t2, r2=(wy / lim2 - 1) * 100 - KOSZT - fund(e["j"], t2, e["wyj"]), w2=100.0, ce2=lim2, m2=e["m1"])
        Q.append(e)
    P = [dict(e, i=i) for i, e in enumerate(Q)]
    # ---------------- cechy
    C_ = {}; CI = {}
    for e in sorted(P, key=lambda q: q["j"]):
        r = m5c(e["j"])
        if r is None: continue
        i = g5(e["t1"]) - r["b0"]
        if not (DZ * 8 <= i < len(r["lo"]) - 80): continue
        p = e["ce1"]; d = r["dzien"][i]; w = r["tydz"][i]
        pdl = r["dmin"].get(d - 1, np.nan)
        dz0 = i - (r["dzien"][i] * DZ - r["b0"]) if False else i - int((r["b0"] + i) % DZ)   # poczatek doby UTC (indeks)
        az = np.flatnonzero((r["mloc"][max(dz0, 0):i] >= 120) & (r["mloc"][max(dz0, 0):i] < 300)) + max(dz0, 0)
        po_azji = r["mloc"][i] >= 300 and len(az) > 0
        azl = r["lo"][az].min() if po_azji else np.nan
        ssl = "pod PDL" if np.isfinite(pdl) and p < pdl else ("pod Azja" if np.isfinite(azl) and p < azl else "zadne")
        wl, wh = r["wmin"].get(w - 1, np.nan), r["wmax"].get(w - 1, np.nan)
        pdp = "brak" if not (np.isfinite(wl) and wh > wl) else ("pod tyg. dolkiem" if p < wl else ("dyskont" if p < (wl + wh) / 2 else "premium"))
        ml = r["mloc"][i]; kz = "KZ" if (540 <= ml < 750) or (930 <= ml < 1080) else "poza KZ"
        dw = r["dow"][i]; prof = "pon-wt" if dw <= 1 else ("sr" if dw == 2 else ("czw-pt" if dw <= 4 else "weekend"))
        C_[e["i"]] = dict(ssl=ssl, pdp=pdp, kz=kz, prof=prof)
        # CISD po wejsciu (long): do W h
        lo, cl = r["lo"], r["cl"]; op = np.r_[np.nan, cl[:-1]]
        mn = i; ci = None
        for k in range(i + 1, min(i + 6 * 12 + 1, len(cl))):
            if lo[k] < lo[mn]: mn = k
            jj = mn
            while jj - 1 > i - 48 and cl[jj - 1] < op[jj - 1]: jj -= 1
            if k > mn and cl[k] > op[jj]: ci = (k - i) / 12.0; break
        CI[e["i"]] = ci
    print(f"  cechy policzone dla {len(C_)} z {len(P)} nog", flush=True)
    pol_h = Wd["pol"]
    SLADY = os.environ.get("TRYB") == "slady"      # 25.10 "Policz": tylko dwa slady + filtr, bez opisu
    if not SLADY:
     print("\n################ OPIS: sredni wynik nogi 1(% netto) wg kubelka; [polowa 1 / polowa 2]; N")
     for cech in ("ssl", "pdp", "kz", "prof"):
         print(f"--- {cech}")
         for zr in SYS4 + ["HYB", "wszystkie"]:
             rows = [(C_[e["i"]][cech], e["r1"], e["t1"] < pol_h) for e in P if e["i"] in C_ and (zr == "wszystkie" or e["sys"] == zr)]
             if not rows: continue
             D = pd.DataFrame(rows, columns=["k", "r", "p1"])
             s = " | ".join(f"{k}: {g.r.mean():+5.2f} [{g[g.p1].r.mean():+5.2f}/{g[~g.p1].r.mean():+5.2f}] WR {(g.r > 0).mean():4.0%} N {len(g)}"
                            for k, g in D.groupby("k"))
             print(f"  {zr:<9} {s}", flush=True)
     print("--- CISD po wejsciu: wynik nogi gdy CISD do W h / brak")
     for W in (1, 3, 6):
         for zr in SYS4 + ["HYB"]:
             x = [(CI[e["i"]] is not None and CI[e["i"]] <= W, e["r1"]) for e in P if e["i"] in CI and e["sys"] == zr]
             if not x: continue
             D = pd.DataFrame(x, columns=["ci", "r"])
             print(f"  W {W} h {zr:<4} CISD: {D[D.ci].r.mean():+5.2f} (N {D.ci.sum()}, WR {(D[D.ci].r > 0).mean():4.0%}) | brak: {D[~D.ci].r.mean():+5.2f} (N {(~D.ci).sum()}, WR {(D[~D.ci].r > 0).mean():4.0%})", flush=True)
    # ---------------- portfel
    mies = {e["i"]: (e["sys"], idx[min(int(e["t1"]), n - 1)].strftime("%Y-%m")) for e in P}
    def losowo(zb):
        grp = {}
        for i, g in mies.items(): grp.setdefault(g, []).append(i)
        out = set()
        for g, ii in grp.items():
            k = sum(1 for i in ii if i in zb)
            if k: out |= set(rr.choice(ii, size=k, replace=False).tolist())
        return out
    w0 = U.graj(Wd, P, SYS4, **EK)
    yy = lambda w: w["txdf"].groupby(idx[np.clip(w["txdf"].pl.astype(int), 0, n - 1)].year).pnl.sum()
    def wiersz(nz, w, kon=None):
        d = f" | KONTROLA: rok {np.mean([k['cagr'] for k in kon]):+.1f} (lepszy {sum(w['cagr'] > k['cagr'] for k in kon)}/{len(kon)})" if kon else ""
        print(f"  {nz:<44} | {U.linia(w)} | vs C: rok {w['cagr'] - w0['cagr']:+5.1f} / WR {(w['tr'] - w0['tr']) * 100:+4.1f} / TxPD {w['txpd'] - w0['txpd']:+5.2f} / "
              f"spadek {w['dd_ch'] - w0['dd_ch']:+5.1f}{d}\n      lata USDT vs C: " + ", ".join(f"{y} {v:+.0f}" for y, v in (yy(w) - yy(w0)).items()), flush=True)
    print(f"\n  wariant | {U.NAGL}\n  {'C = ZBR dzis':<44} | {U.linia(w0)}", flush=True)
    mn = lambda zb, m: (lambda e, czas: kr(e, czas) * (m if e["i"] in zb else 1.0))
    if SLADY:
        zz = lambda f_: {e["i"] for e in P if e["i"] in C_ and f_(e, C_[e["i"]])}
        Z = {"DEV pon-wt": zz(lambda e, v: e["sys"] == "DEV" and v["prof"] == "pon-wt"),
             "DEV weekend": zz(lambda e, v: e["sys"] == "DEV" and v["prof"] == "weekend"),
             "FNL+ONE w KZ": zz(lambda e, v: e["sys"] in ("FNL", "ONE") and v["kz"] == "KZ"),
             "nic nie zebrane": zz(lambda e, v: v["ssl"] == "zadne")}
        def mn2(sets):           # sets: lista (zbior, mnoznik)
            def f_(e, czas):
                m = kr(e, czas)
                for zb_, mm in sets:
                    if e["i"] in zb_: m *= mm
                return m
            return f_
        WAR = [("DEV pon-wt x1,5", [("DEV pon-wt", 1.5)]), ("DEV pon-wt x2", [("DEV pon-wt", 2.0)]),
               ("DEV weekend x0", [("DEV weekend", 0.0)]), ("DEV weekend x0,5", [("DEV weekend", 0.5)]),
               ("FNL+ONE w KZ x1,5", [("FNL+ONE w KZ", 1.5)]), ("FNL+ONE w KZ x2", [("FNL+ONE w KZ", 2.0)]),
               ("nic nie zebrane x0", [("nic nie zebrane", 0.0)]), ("nic nie zebrane x0,5", [("nic nie zebrane", 0.5)]),
               ("RAZEM: DEV pon-wt x1,5 + FNL/ONE KZ x1,5 + nic x0", [("DEV pon-wt", 1.5), ("FNL+ONE w KZ", 1.5), ("nic nie zebrane", 0.0)]),
               ("RAZEM bez filtra: DEV pon-wt x1,5 + FNL/ONE KZ x1,5", [("DEV pon-wt", 1.5), ("FNL+ONE w KZ", 1.5)])]
        for k_, v_ in Z.items(): print(f"  {k_}: {len(v_)} nog ({len(v_) / len(P):.1%})", flush=True)
        print("\n################ DWA SLADY + FILTR (kontrola: te same odsetki losowo w kazdym (zrodlo, miesiac), 5x)")
        for nz, sets in WAR:
            w = U.graj(Wd, P, SYS4, mnoz_t=mn2([(Z[k_], m_) for k_, m_ in sets]), **EK)
            kon = [U.graj(Wd, P, SYS4, mnoz_t=mn2([(losowo(Z[k_]), m_) for k_, m_ in sets]), **EK) for _ in range(5)]
            wiersz(nz, w, kon)
        for pr in (4.2, 4.4):
            wiersz(f"ODNIESIENIE: stawka {pr}% wszystkim", U.graj(Wd, P, SYS4, proc=pr, **EK))
        print(f"(czas {time.time() - Wd['t_']:.0f} s)"); return
    print("\n################ PORTFEL: wyciecie kubelka (x0) / wieksza stawka (x1,5)")
    for cech in ("ssl", "pdp", "kz", "prof"):
        for kub in sorted({v[cech] for v in C_.values()}):
            zb = {i for i, v in C_.items() if v[cech] == kub}
            if len(zb) < 0.03 * len(P): continue
            for m in (0.0, 1.5):
                w = U.graj(Wd, P, SYS4, mnoz_t=mn(zb, m), **EK)
                kon = [U.graj(Wd, P, SYS4, mnoz_t=mn(losowo(zb), m), **EK) for _ in range(5)]
                wiersz(f"{cech}={kub} ({len(zb) / len(P):.0%}) x{m}", w, kon)
    print("\n################ WYJSCIE: brak CISD do W h -> zamknij po W h")
    def utnij(e, W):
        hh = e["t1"] + W
        if hh >= e["wyj"]: return e
        g = int(np.ceil(hh)); cn = c[min(g, n - 1) - 1, e["j"]]
        if not np.isfinite(cn): return e
        f = dict(e, wyj=float(g)); f["r1"] = (cn / e["ce1"] - 1) * 100 - KOSZT - fund(e["j"], e["t1"], g)
        if e.get("t2") is not None:
            if e["t2"] < g: f["r2"] = (cn / e["ce2"] - 1) * 100 - KOSZT - fund(e["j"], e["t2"], g)
            else: f["t2"] = None
        return f
    for W in (1, 3, 6):
        for zr in (None, ("FNL", "ONE"), ("DEV", "SNP")):
            zb = {e["i"] for e in P if e["i"] in CI and not (CI[e["i"]] is not None and CI[e["i"]] <= W) and (zr is None or e["sys"] in zr)}
            w = U.graj(Wd, [utnij(e, W) if e["i"] in zb else e for e in P], SYS4, **EK)
            kon = []
            for _ in range(5):
                ls = losowo(zb); kon.append(U.graj(Wd, [utnij(e, W) if e["i"] in ls else e for e in P], SYS4, **EK))
            wiersz(f"brak CISD do {W} h -> wyjscie, {'+'.join(zr) if zr else 'wszystkie'} ({len(zb) / len(P):.0%})", w, kon)
    print(f"(czas {time.time() - Wd['t_']:.0f} s)")


if __name__ == "__main__":
    main()
