#!/usr/bin/env python3
"""TRZY POMIARY (2026-10-23, pomysly uzytkownika + DeepSeek; na bazie kompresja.py). Odniesienie: ZBR jak dzis (C: 40+40 x 0,25, krach, dokladka FNL 18%).
 F  FUNDING SKRAJNIE UJEMNY przy wypelnieniu (pomysl 4 uzytkownika): ostatnia stawka fundingu ROZLICZONA przed godzina wypelnienia
    <= -0,05% / -0,10% na okres. Wynik na wejscie oznaczonych vs reszta; portfel: oznaczone x1,5 / x2 vs ten sam odsetek losowo (zrodlo, miesiac)
    i vs rowna podwyzka stawki.
 W  WCZESNIEJSZE WYJSCIE (pomysl 2 uzytkownika), zegar zostaje jako maksimum; decyzja na zamknieciu swiecy 1h PO godzinie wypelnienia, wyjscie po
    cenie tego zamkniecia (koszt jak zawsze). W1 powrot do sredniej 24 h; W2 powrot do sredniej 72 h; W3 zmiennosc 6 h < 0,5 x zmiennosci 24 h
    sprzed wypelnienia (rynek sie uspokoil); W4 cel +3% / +5% na zamknieciu (odniesienie, mierzone 20.10). Noga 2 wypelniona przed wyjsciem
    wychodzi razem; po wyjsciu przepada. KONTROLA: wyjscie po tej samej liczbie godzin co reguła, ale na LOSOWEJ nodze tego samego zrodla.
 I  JEDNA MONETA SPADA, RYNEK STOI (DeepSeek-sceptyk): na zamknieciu h: moneta 4 h <= -8%, rynek (sr. U100) 4 h >= -1%. Kupno po zamknieciu h
    (taker), wyjscie po 24 / 48 h. Wynik na wejscie, per rok, kontrola: ta sama moneta w losowej godzinie; pokrycie z nogami ZBR (+-6 h, ta sama moneta);
    korelacja dziennego wyniku z ZBR.
"""
import os, sys, time
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import swiat_u100 as U
m5, z = U.m5, U.z
SYS4 = U.SYS4; KOSZT, HMS, B = z.KOSZT, z.HMS, m5.B
EK = dict(ekstra=dict(E=40, m=0.25, usd=0.0))
TU = os.path.dirname(os.path.abspath(__file__))


def main():
    Wd = U.zbuduj(); P, S, idx, n, fund, od, kol = Wd["P"], Wd["S"], Wd["idx"], Wd["n"], Wd["fund"], Wd["od"], Wd["kol"]
    c, h, l = S["c"], S["h"], S["l"]; J = c.shape[1]; kr = Wd["krach"]; rr = np.random.default_rng(23)
    t0 = idx[0].value // 10 ** 6; g5 = lambda x: int((x * HMS + t0) // B)
    # dokladka FNL 18% jak na zywo (zbr_pelny)
    Q = []
    for e in P:
        if e["sys"] == "FNL" and os.path.exists(f"{m5.SP}/m5/{kol[e['j']]}.parquet"):
            r = m5.wczytaj(kol[e["j"]])
            if r is not None:
                b0, lo, cl = r; a = g5(e["t1"]) - b0; b = g5(e["wyj"]) - b0 - 1
                if 0 <= a <= b < len(lo):
                    wy = e["ce1"] * (1 + (e["r1"] + fund(e["j"], e["t1"], e["wyj"]) + KOSZT) / 100)
                    lim2 = e["ce1"] / 0.90 * 0.82; ok = lo[a:b + 1] <= lim2 * (1 - 0.0075)
                    if ok.any():
                        k = int(np.argmax(ok)); t2 = min(((b0 + a + k + 1) * B - t0) / HMS, e["wyj"] - 1e-6)
                        e = dict(e, t2=t2, r2=(wy / lim2 - 1) * 100 - KOSZT - fund(e["j"], t2, e["wyj"]), w2=100.0, ce2=lim2, m2=e["m1"])
        Q.append(e)
    P = [dict(e, i=i) for i, e in enumerate(Q)]
    w0 = U.graj(Wd, P, SYS4, **EK)
    yy = lambda w: w["txdf"].groupby(idx[np.clip(w["txdf"].pl.astype(int), 0, n - 1)].year).pnl.sum()
    def wiersz(nz, w, kon=None):
        d = f" | KONTROLA losowa: rok {np.mean([k['cagr'] for k in kon]):+.1f} (lepszy {sum(w['cagr'] > k['cagr'] for k in kon)}/{len(kon)})" if kon else ""
        print(f"  {nz:<44} | {U.linia(w)} | vs C: rok {w['cagr'] - w0['cagr']:+5.1f} / WR {(w['tr'] - w0['tr']) * 100:+4.1f} / TxPD {w['txpd'] - w0['txpd']:+5.2f} / "
              f"spadek {w['dd_ch'] - w0['dd_ch']:+5.1f} / najg. 45 d {w['najg'] - w0['najg']:+5.1f}{d}\n      lata USDT vs C: "
              + ", ".join(f"{y} {v:+.0f}" for y, v in (yy(w) - yy(w0)).items()), flush=True)
    print(f"\n  wariant | {U.NAGL}\n  {'C = ZBR dzis':<44} | {U.linia(w0)}", flush=True)
    mies = {e["i"]: (e["sys"], idx[min(int(e["t1"]), n - 1)].strftime("%Y-%m")) for e in P}
    grp = {}
    for i, g in mies.items(): grp.setdefault(g, []).append(i)
    def losowo(zb):
        out = set()
        for g, ii in grp.items():
            k = sum(1 for i in ii if i in zb)
            if k: out |= set(rr.choice(ii, size=k, replace=False).tolist())
        return out
    mn = lambda zb, m: (lambda e, czas: kr(e, czas) * (m if e["i"] in zb else 1.0))

    # ================= F: funding
    print("\n################ F: FUNDING SKRAJNIE UJEMNY PRZY WYPELNIENIU", flush=True)
    G = os.environ.get("GIELDA", "binance")
    F = pd.read_parquet(os.path.join(TU, "gb_funding.parquet")); F = F[(F.gielda == G) & F.sym.isin(kol)]
    Jm = {s: i for i, s in enumerate(kol)}
    OST = np.full((n + 1, J), np.nan)                                     # stawka rozliczona w godzinie hh
    hh = ((F.ms.to_numpy() - t0) // HMS).astype(np.int64); ok = (hh >= 0) & (hh < n)
    OST[hh[ok], F.sym[ok].map(Jm).to_numpy()] = F.rate.to_numpy()[ok]
    OST = pd.DataFrame(OST).ffill().to_numpy()
    def fr(e):
        t = int(np.floor(e["t1"])) - 1
        return OST[t, e["j"]] if t >= 0 else np.nan
    for prog in (-0.0005, -0.001):
        s_ = {e["i"] for e in P if e["sys"] != "HYB" and np.isfinite(fr(e)) and fr(e) <= prog}
        print(f"  prog {prog * 100:.2f}%: {len(s_)} nog z {len(P)} ({len(s_) / len(P):.1%})", flush=True)
        for z_ in ("DEV", "SNP", "FNL", "ONE"):
            a_ = [e["r1"] for e in P if e["sys"] == z_ and e["i"] in s_]; b_ = [e["r1"] for e in P if e["sys"] == z_ and e["i"] not in s_]
            if a_: print(f"      {z_}: przy skrajnym fundingu sr. {np.mean(a_):+.2f}% med {np.median(a_):+.2f} WR {np.mean(np.array(a_) > 0):.0%} (n {len(a_)})"
                         f" vs reszta {np.mean(b_):+.2f}% med {np.median(b_):+.2f} WR {np.mean(np.array(b_) > 0):.0%}")
        for m in (1.5, 2.0):
            wiersz(f"funding <= {prog * 100:.2f}% x{m}", U.graj(Wd, P, SYS4, mnoz_t=mn(s_, m), **EK),
                   [U.graj(Wd, P, SYS4, mnoz_t=mn(losowo(s_), m), **EK) for _ in range(5)])
    for pr in (4.1, 4.2):
        wiersz(f"ODNIESIENIE: stawka {pr}% wszystkim", U.graj(Wd, P, SYS4, proc=pr, **EK))

    # ================= W: wczesniejsze wyjscie
    print("\n################ W: WCZESNIEJSZE WYJSCIE (zegar = maksimum)", flush=True)
    C = pd.DataFrame(c); rg = pd.DataFrame((h - l) / c)
    sma24, sma72 = C.rolling(24, min_periods=20).mean().to_numpy(), C.rolling(72, min_periods=60).mean().to_numpy()
    v6 = rg.rolling(6, min_periods=5).mean().to_numpy(); v24 = rg.rolling(24, min_periods=20).mean().to_numpy()
    def przepisz(e, t_wyj):
        """noga e zamknieta na zamknieciu swiecy t_wyj (czas t_wyj+1)"""
        px = c[t_wyj, e["j"]]; tw = t_wyj + 1.0
        if not np.isfinite(px) or tw >= e["wyj"]: return e
        q = dict(e, wyj=tw, r1=(px / e["ce1"] - 1) * 100 - KOSZT - fund(e["j"], e["t1"], tw))
        if e.get("t2") is not None:
            if e["t2"] < tw: q["r2"] = (px / e["ce2"] - 1) * 100 - KOSZT - fund(e["j"], e["t2"], tw)
            else: q["t2"] = None
        return q
    def regula(e, typ):
        k0 = int(np.floor(e["t1"])); j = e["j"]; kb = max(k0 - 1, 0)
        for t in range(k0, int(np.ceil(e["wyj"])) - 1):
            x = c[t, j]
            if not np.isfinite(x): continue
            if typ == "W1" and x >= sma24[t, j]: return t
            if typ == "W2" and x >= sma72[t, j]: return t
            if typ == "W3" and t >= k0 + 2 and v6[t, j] < 0.5 * v24[kb, j]: return t
            if typ == "W4a" and x >= e["ce1"] * 1.03: return t
            if typ == "W4b" and x >= e["ce1"] * 1.05: return t
        return None
    zr_w = ("DEV", "SNP", "FNL", "ONE")
    for typ in ("W1", "W2", "W3", "W4a", "W4b"):
        Pn = []; dl = {}; nz = 0
        for e in P:
            t = regula(e, typ) if e["sys"] in zr_w else None
            if t is not None and t + 1.0 < e["wyj"]:
                q = przepisz(e, t); Pn.append(q); nz += 1; dl.setdefault(e["sys"], []).append(t + 1.0 - e["t1"])
            else: Pn.append(e)
        zm = [(a["r1"], b["r1"]) for a, b in zip(P, Pn) if a is not b]
        print(f"  {typ}: zmienione {nz} nog z {len(P)}; sr. noga przed {np.mean([x for x, _ in zm]):+.2f}% po {np.mean([y for _, y in zm]):+.2f}%; "
              f"strata sr. przed {np.mean([x for x, _ in zm if x < 0] or [0]):+.2f} po {np.mean([y for _, y in zm if y < 0] or [0]):+.2f}; "
              f"skrocenie h: " + ", ".join(f"{k} {np.median(v):.0f}" for k, v in dl.items()), flush=True)
        # kontrola: te same skrocenia (liczba godzin od wypelnienia) przypisane losowym nogom tego samego zrodla i miesiaca
        kon = []
        for _ in range(3):
            Pk = list(P)
            for g, ii in grp.items():
                zmi = [i for i in ii if Pn[i] is not P[i]]
                if not zmi: continue
                cel = rr.choice(ii, size=len(zmi), replace=False)
                for src, dst in zip(zmi, cel):
                    e = P[dst]; t = int(np.floor(e["t1"] + (Pn[src]["wyj"] - P[src]["t1"]))) - 1
                    Pk[dst] = przepisz(e, max(t, int(np.floor(e["t1"]))))
            kon.append(U.graj(Wd, Pk, SYS4, **EK))
        wiersz(f"wyjscie {typ}", U.graj(Wd, Pn, SYS4, **EK), kon)

    # ================= I: jedna moneta spada, rynek stoi
    print("\n################ I: MONETA 4 h <= -8%, RYNEK 4 h >= -1% (kupno po zamknieciu, taker)", flush=True)
    mi = S["mi"]; M = np.isfinite(c)
    r4 = np.full_like(c, np.nan); r4[4:] = c[4:] / c[:-4] - 1
    rm4 = np.full(n, np.nan); rm4[4:] = mi[4:] / mi[:-4] - 1
    zbr_nogi = {}
    for e in P: zbr_nogi.setdefault(e["j"], []).append(e["t1"])
    for j_ in zbr_nogi: zbr_nogi[j_] = np.sort(zbr_nogi[j_])
    dzien = idx.normalize()
    for H in (24, 48):
        wy = []; kon = []; pokr = 0; ost = {}
        for t in range(od, n - H - 1):
            for j in np.where((r4[t] <= -0.08) & (rm4[t] >= -0.01))[0]:
                if ost.get(j, -1e9) > t - H: continue                        # jedna pozycja na monete
                x0, x1 = c[t, j], c[t + H, j]
                if not (np.isfinite(x0) and np.isfinite(x1)): continue
                ost[j] = t
                r = (x1 / x0 - 1) * 100 - KOSZT - fund(j, t + 1, t + 1 + H)
                wy.append((t, j, r))
                tt = zbr_nogi.get(j)
                if tt is not None and np.any(np.abs(tt - t) <= 6): pokr += 1
                for _ in range(5):
                    a = int(rr.integers(od, n - H - 1))
                    if np.isfinite(c[a, j]) and np.isfinite(c[a + H, j]):
                        kon.append((c[a + H, j] / c[a, j] - 1) * 100 - KOSZT - fund(j, a + 1, a + 1 + H))
        if not wy: print("  brak zdarzen"); continue
        d = pd.DataFrame(wy, columns=["t", "j", "r"]); d["rok"] = idx[d.t].year
        print(f"  trzymanie {H} h: {len(d)} wejsc ({len(d) / ((n - od) / 24):.2f}/dobe), sr. {d.r.mean():+.2f}% med {d.r.median():+.2f} WR {np.mean(d.r > 0):.0%} | "
              f"kontrola losowa godzina: sr. {np.mean(kon):+.2f}% med {np.median(kon):+.2f} | pokrycie z nogami ZBR (+-6 h): {pokr / len(d):.0%}", flush=True)
        print("      lata: " + ", ".join(f"{y} {g.r.mean():+.2f}% (n {len(g)}, WR {np.mean(g.r > 0):.0%})" for y, g in d.groupby("rok")))
        print(f"      bez 5 najlepszych: sr. {np.sort(d.r)[:-5].mean():+.2f}%")
        # korelacja dzienna z ZBR (wynik zrodla I przy 4% salda 1000 na wejscie vs dzienny pnl ZBR)
        dI = pd.Series(d.r.values * 0.4, index=dzien[np.minimum(d.t + H, n - 1)]).groupby(level=0).sum()
        tx = w0["txdf"]; dZ = tx.groupby(dzien[np.clip(tx.pl.astype(int), 0, n - 1)]).pnl.sum()
        al = pd.concat([dI, dZ], axis=1).fillna(0)
        print(f"      korelacja dzienna z ZBR: {al.corr().iloc[0, 1]:+.2f}; w dni z wynikiem ZBR < -1%: I sr. {al[al.iloc[:, 1] < -10].iloc[:, 0].mean():+.1f} USDT")
    print(f"(czas {time.time() - Wd['t_']:.0f} s)")


if __name__ == "__main__":
    main()
