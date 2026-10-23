#!/usr/bin/env python3
"""INNE KONSTRUKCJE WEJSC I GRY (2026-10-23, "Policz to"; na bazie nowe_trzy.py). Odniesienie: ZBR jak dzis (C).
 1 PIRAMIDA: noga bez dokladki, po H = 3/6/12 h na zamknieciu >= +3/+5% -> dokup tyle co noga 1 (taker), wyjscie razem. Kontrola: dokup po H h na losowych nogach (ten sam odsetek w zrodle i miesiacu).
 2 ASYMETRYCZNY ZEGAR: na zwyklym wyjsciu noga > 0 / > 3% trzymana +24/+48 h, reszta wychodzi. Kontrola: przedluzenie losowych nog; odniesienie: wszystkie przedluzone.
 3 POTWIERDZENIE ODBICIA: zamiast wejscia limitem w dole stop-kupno 2/4/6% nad najnizszym dolkiem od chwili, gdy limit by sie wypelnil (z zamknietych swiec), bez nogi 2.
 4 TYGODNIOWA ROTACJA: poniedzialek 00 UTC kup 5/10 monet U100 z najgorszym 7 d, trzymaj 7 d; vs najlepsze, losowe, caly U100; korelacja z ZBR; 80/20 vs gotowka.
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


    # ================= 1: PIRAMIDA
    print("\n################ 1: PIRAMIDA — doloz (stawka nogi 1, taker po zamknieciu) gdy po H h noga na plus >= X", flush=True)
    zr4 = ("DEV", "SNP", "FNL", "ONE")
    def wy_brutto(e): return e["ce1"] * (1 + (e["r1"] + fund(e["j"], e["t1"], e["wyj"]) + KOSZT) / 100)
    def doloz(e, t):
        j = e["j"]; px = c[t, j]; tw = t + 1.0
        if not np.isfinite(px) or tw >= e["wyj"] - 0.5: return e
        lo = l[t + 1:int(np.ceil(e["wyj"])), j]; lo = lo[np.isfinite(lo)]
        return dict(e, t2=tw, ce2=px * (1 + 0.0005), r2=(wy_brutto(e) / (px * 1.0005) - 1) * 100 - KOSZT - fund(j, tw, e["wyj"]),
                    w2=e["w1"], m2=((lo.min() if len(lo) else px) / px - 1) * 100)
    for H_ in (3, 6, 12):
        for X in (0.03, 0.05):
            Pn = list(P); zm = set()
            for e in P:
                if e["sys"] not in zr4 or e.get("t2") is not None: continue
                t = int(np.floor(e["t1"])) + H_
                if t + 1.0 < e["wyj"] - 0.5 and np.isfinite(c[t, e["j"]]) and c[t, e["j"]] >= e["ce1"] * (1 + X):
                    q = doloz(e, t)
                    if q is not e: Pn[e["i"]] = q; zm.add(e["i"])
            r2 = [Pn[i]["r2"] for i in zm]
            kon = []
            for _ in range(4):
                Pk = list(P); wolne = {g: [i for i in ii if P[i]["sys"] in zr4 and P[i].get("t2") is None] for g, ii in grp.items()}
                for g, ii in grp.items():
                    k = sum(1 for i in ii if i in zm)
                    if k and wolne[g]:
                        for i in rr.choice(wolne[g], size=min(k, len(wolne[g])), replace=False):
                            e = P[i]; t = int(np.floor(e["t1"])) + H_
                            if t + 1.0 < e["wyj"] - 0.5: Pk[i] = doloz(e, t)
                kon.append(U.graj(Wd, Pk, SYS4, **EK))
            print(f"  H {H_} h, X {X:.0%}: dolozone {len(zm)} nog, dokladka sr. {np.mean(r2) if r2 else 0:+.2f}% med {np.median(r2) if r2 else 0:+.2f} WR {np.mean(np.array(r2) > 0) if r2 else 0:.0%}", flush=True)
            wiersz(f"piramida H{H_} X{X:.0%}", U.graj(Wd, Pn, SYS4, **EK), kon)
    for pr in (4.2, 4.4):
        wiersz(f"ODNIESIENIE: stawka {pr}% wszystkim", U.graj(Wd, P, SYS4, proc=pr, **EK))

    # ================= 2: ASYMETRYCZNY ZEGAR
    print("\n################ 2: ASYMETRYCZNY ZEGAR — na zwyklym wyjsciu: na plusie trzymaj +E h, na minusie wyjdz", flush=True)
    def przedluz(e, E_):
        j = e["j"]; tw = int(np.ceil(e["wyj"])) + E_ - 1
        if tw >= n or not np.isfinite(c[tw, j]): return e
        px = c[tw, j]; q = dict(e, wyj=tw + 1.0, r1=(px / e["ce1"] - 1) * 100 - KOSZT - fund(j, e["t1"], tw + 1.0))
        if e.get("t2") is not None: q["r2"] = (px / e["ce2"] - 1) * 100 - KOSZT - fund(j, e["t2"], tw + 1.0)
        return q
    for E_ in (24, 48):
        for prog in (0.0, 0.03):
            Pn = list(P); zm = set()
            for e in P:
                if e["sys"] in zr4 and e["r1"] > prog * 100:
                    q = przedluz(e, E_)
                    if q is not e: Pn[e["i"]] = q; zm.add(e["i"])
            d = [Pn[i]["r1"] - P[i]["r1"] for i in zm]
            kon = []
            for _ in range(4):
                Pk = list(P)
                for g, ii in grp.items():
                    k = sum(1 for i in ii if i in zm)
                    if k:
                        for i in rr.choice([i for i in ii if P[i]["sys"] in zr4] or ii, size=k, replace=False): Pk[i] = przedluz(P[i], E_)
                kon.append(U.graj(Wd, Pk, SYS4, **EK))
            print(f"  +{E_} h gdy noga > {prog:.0%}: przedluzone {len(zm)} nog, zmiana nogi sr. {np.mean(d):+.2f} pkt med {np.median(d):+.2f}", flush=True)
            wiersz(f"asym. zegar +{E_} h, prog {prog:.0%}", U.graj(Wd, Pn, SYS4, **EK), kon)
        Pa = [przedluz(e, E_) if e["sys"] in zr4 else e for e in P]
        wiersz(f"ODNIESIENIE: wszystkie +{E_} h", U.graj(Wd, Pa, SYS4, **EK))

    # ================= 3: WEJSCIE PO POTWIERDZENIU ODBICIA
    print("\n################ 3: POTWIERDZENIE — zamiast limitu w dole: stop-kupno Y nad najnizszym dolkiem od chwili wypelnienia limitu", flush=True)
    print("  (oba warianty BEZ nogi 2; poziom stopu ustalany z zamknietych swiec, wejscie max(poziom, poprzednie zamkniecie) + 0,1% poslizgu, wyjscie jak oryginal)")
    P1 = [dict(e, t2=None) if e["sys"] in zr4 else e for e in P]
    w1_ = U.graj(Wd, P1, SYS4, **EK); print(f"  {'ODNIESIENIE: ZBR bez nogi 2':<44} | {U.linia(w1_)}")
    for Y in (0.02, 0.04, 0.06):
        Pn = []; ile = 0; rr_ = []
        for e in P1:
            if e["sys"] not in zr4: Pn.append(e); continue
            j = e["j"]; k0 = int(np.floor(e["t1"])); dno = min(e["ce1"], l[k0, j]); wej = None
            for t in range(k0 + 1, int(np.ceil(e["wyj"])) - 1):
                poz = dno * (1 + Y)
                if np.isfinite(h[t, j]) and h[t, j] >= poz:
                    wej = (t + 0.5, max(poz, c[t - 1, j]) * 1.001); break
                if np.isfinite(l[t, j]): dno = min(dno, l[t, j])
            if wej is None: continue
            tw, px = wej; ile += 1
            r = (wy_brutto(e) / px - 1) * 100 - KOSZT - fund(j, tw, e["wyj"]); rr_.append(r - e["r1"])
            Pn.append(dict(e, t1=tw, ce1=px, r1=r, m1=e["m1"]))
        for i, e in enumerate(Pn): Pn[i] = dict(e, i=i)
        print(f"  Y {Y:.0%}: wejsc {ile} z {sum(1 for e in P1 if e['sys'] in zr4)}; wobec limitu noga sr. {np.mean(rr_):+.2f} pkt", flush=True)
        w = U.graj(Wd, Pn, SYS4, **EK)
        print(f"  {'potwierdzenie Y ' + format(Y, '.0%'):<44} | {U.linia(w)} | vs ZBR bez nogi 2: rok {w['cagr'] - w1_['cagr']:+5.1f} / WR {(w['tr'] - w1_['tr']) * 100:+4.1f} / spadek {w['dd_ch'] - w1_['dd_ch']:+5.1f}", flush=True)

    # ================= 4: TYGODNIOWA ROTACJA PRZECENIONYCH
    print("\n################ 4: TYGODNIOWA ROTACJA — poniedzialek 00 UTC: kup N monet U100 o najgorszym 7 d, trzymaj 7 d (osobne saldo)", flush=True)
    M = Wd["M"]; pon = [t for t in range(max(od, 169), n - 169) if idx[t].dayofweek == 0 and idx[t].hour == 0]
    tx = w0["txdf"]; tyg_z = tx.groupby(np.searchsorted(pon, tx.pl.to_numpy(), side="right")).pnl.sum() / 1000 * 100
    def rot(N, kier):
        out = []
        for t in pon:
            ok = np.where(M[t] & np.isfinite(c[t]) & np.isfinite(c[t - 168]) & np.isfinite(c[t + 168]))[0]
            if len(ok) < 3 * N: out.append(np.nan); continue
            r7 = c[t, ok] / c[t - 168, ok] - 1
            if kier == "los": wyb = rr.choice(ok, N, replace=False)
            elif kier == "wsz": wyb = ok
            else: wyb = ok[np.argsort(r7)[:N] if kier == "dol" else np.argsort(r7)[-N:]]
            out.append(np.mean([(c[t + 168, j] / c[t, j] - 1) * 100 - KOSZT - fund(j, t, t + 168) for j in wyb]))
        return pd.Series(out, index=idx[pon])
    for N in (5, 10):
        for kier in ("dol", "gora", "los", "wsz"):
            if kier == "wsz" and N == 10: continue
            s_ = rot(N, kier).dropna()
            if kier == "los": s_ = pd.concat([rot(N, "los") for _ in range(5)], axis=1).mean(axis=1).dropna()
            zz = tyg_z.reindex(range(1, len(pon) + 1)).fillna(0).to_numpy()[:len(s_)]
            kor = np.corrcoef(s_.to_numpy(), zz)[0, 1] if len(s_) > 10 else np.nan
            nz = {"dol": f"{N} najgorszych", "gora": f"{N} najlepszych", "los": f"{N} losowych (5x)", "wsz": "caly U100 (rynek)"}[kier]
            print(f"  {nz:<22}: tyg. sr. {s_.mean():+.2f}% med {s_.median():+.2f} tyg. na plus {np.mean(s_ > 0):.0%}, najgorszy {s_.min():+.1f}%, "
                  f"rocznie (proste) {s_.mean() * 52:+.0f}%, korelacja z ZBR {kor:+.2f} | lata: "
                  + ", ".join(f"{y} {g.mean():+.2f}" for y, g in s_.groupby(s_.index.year)), flush=True)
            if kier == "dol":
                a = 0.8 * zz + 0.2 * s_.to_numpy(); b = 0.8 * zz
                print(f"      80% ZBR + 20% rotacja: tyg. sr. {a.mean():+.2f} odch. {a.std():.2f} (stosunek {a.mean() / a.std():.3f}) vs 80% ZBR + 20% gotowka: {b.mean():+.2f} / {b.std():.2f} ({b.mean() / b.std():.3f})")
    print(f"(czas {time.time() - Wd['t_']:.0f} s)")


if __name__ == "__main__":
    main()
