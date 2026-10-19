#!/usr/bin/env python3
"""WIECEJ TRANSAKCJI BEZ UTRATY TRAFNOSCI + LEWAR NA SALDZIE 1000 (2026-10-13).

Silnik jak SNP (tools/drabina_silnik.py, tools/zegar_wyjscia.py): noga 1 = 50 USDT na 2,0, dokladka 100 USDT na 3,0
(dolicza sie do pozycji, wychodzi z noga 1, przepada po zamknieciu pozycji), jedna pozycja na monete, sloty 20,
pulap = saldo 1000 liczony z DEPOZYTOW. Sygnal F+S + ranga rozstepu >= 40%, top K na godzine po rozstepie.

Dzwignie (kazda osobno, reszta jak dzis):
  WSZECHSWIAT   98 granych / 133 z magazynu / wszystkie kontrakty USDT z Binance (swiece_wszystkie.parquet, jesli jest)
  K             3 (dzis) / 5 / 10 nowych zlecen na godzine
  SIATKA        dodatkowe zlecenia 2,0 na monetach z ranga rozstepu >= 70% bez sygnalu (sygnal kasuje siatkowe)
  ZEGAR         24 (dzis) / 36 / 48 / 72 h
  LEWAR         1 / 2 / 3 / 5 na saldzie 1000: pozycja = depozyt x lewar, margin izolowany, likwidacja gdy dolek
                w trzymaniu siega sredniej ceny wejscia x (1 - 1/lewar + 0,5%) — strata calego depozytu pozycji.
                Pulap = min(1000, saldo biezace). Wynik SUROWY (prawdziwe pieniadze) i wobec rynku.
Zlecenia obciete tak, zeby najdluzszy zegar miescil sie w danych — wszystkie warianty na tych samych godzinach.
"""
import os, sys
import numpy as np, pandas as pd
from rozklad_wyniku import warunki, KOSZT, PROG_ATR, WAZNE, SWIECE

WSZYSTKIE = "/tmp/claude-0/-root-ProjektHAI/d0ab66b8-17c0-4ede-8590-1a5f17719aaa/scratchpad/pelna/swiece_wszystkie.parquet"
HMAX = 72
B1, B2, SALDO, SLOTY = 50.0, 100.0, 1000.0, 20
MODELE = (("A", 0.0005), ("B", 0.003), ("C", 0.010))


def zlecenia(FS, pc, ap, c, atr, K, siatka70):
    """(t, j, typ, anul) — typ 1 sygnal, 0 siatka; anul = godzina skasowania siatkowego przez sygnal"""
    n = c.shape[0]; zaj, typ_z, idx_z, out = {}, {}, {}, []
    for t in np.arange(320, n - WAZNE - HMAX - 2):
        ok = np.isfinite(atr[t]) & (atr[t] > 0) & np.isfinite(c[t])
        kand = np.where(FS[t] & (pc[t] >= PROG_ATR) & ok)[0]
        nowe = 0
        for j in kand[np.argsort(-ap[t][kand])]:
            if nowe >= K: break
            if zaj.get(j, -1) >= t:
                if typ_z[j] == 1: continue
                o = out[idx_z[j]]; out[idx_z[j]] = (o[0], o[1], o[2], t)
            zaj[j] = t + WAZNE; typ_z[j] = 1; idx_z[j] = len(out); out.append((t, j, 1, 10 ** 9)); nowe += 1
        if siatka70:
            for j in np.where((pc[t] >= 0.70) & ok)[0]:
                if zaj.get(j, -1) >= t: continue
                zaj[j] = t + WAZNE; typ_z[j] = 0; idx_z[j] = len(out); out.append((t, j, 0, 10 ** 9))
    return out


def zdarzenia(Z, c, l, atr, ost):
    E = []
    for oid, (t, j, typ, anul) in enumerate(Z):
        l1 = c[t, j] - 2.0 * atr[t, j]; l2 = c[t, j] - 3.0 * atr[t, j]
        if not l1 > 0: continue
        kon = min(t + WAZNE, anul - 1)
        tw1 = next((t + k for k in range(1, kon - t + 1) if l[t + k, j] <= l1 * (1 - ost)), 0)
        if not tw1: continue
        tw2 = 0
        if l2 > 0: tw2 = next((t + k for k in range(tw1 - t, kon - t + 1) if l[t + k, j] <= l2 * (1 - ost)), 0)
        E.append((tw1, tw2, oid, j, l1, l2, typ))
    return E


def graj(E, c, l, mi, idx, H=24, lew=1, surowo=False):
    ryn = (lambda a, b: 0.0) if surowo else (lambda a, b: (mi[b] / mi[a] - 1) * 100)
    ak = []
    for e in E:
        ak.append((e[0], 0, e))
        if e[1]: ak.append((e[1], 1, e))
    ak.sort(key=lambda x: (x[0], x[2][2], x[1]))
    otw, wyn = {}, []; zysk = 0.0; likw = 0; dok = 0

    def zamknij(v):
        nonlocal zysk, likw
        j, tw1, wyj = v["j"], v["tw1"], v["wyj"]
        pnl = 0.0; lik = False
        if lew > 1:
            # faza 1: tylko noga 1 (do dokladki albo do konca), faza 2: srednia po dokladce
            kon1 = (v["tw2"] - 1) if v["tw2"] else wyj
            if kon1 >= tw1 and np.nanmin(l[tw1:kon1 + 1, j]) <= v["l1"] * (1 - 1 / lew + 0.005): lik = True
            if v["tw2"] and not lik:
                sr = (B1 + B2) / (B1 / v["l1"] + B2 / v["l2"])
                if np.nanmin(l[v["tw2"]:wyj + 1, j]) <= sr * (1 - 1 / lew + 0.005): lik = True
        if lik:
            pnl = -v["w"] * (1 + KOSZT / 100 * lew); likw += 1
        else:
            pnl = v["r1"] / 100 * B1 * lew + (v["r2"] / 100 * B2 * lew if v["tw2"] else 0.0)
        zysk += pnl; wyn.append((wyj, pnl, v["w"], v["typ"]))

    for czas, typ, e in ak:
        for k in [k for k, v in otw.items() if v["wyj"] <= czas]:
            zamknij(otw.pop(k))
        tw1, tw2, oid, j, l1, l2, tz = e
        pulap = min(SALDO, SALDO + zysk)
        if pulap <= 0: break
        if typ == 0:
            if len(otw) >= SLOTY or sum(v["w"] for v in otw.values()) + B1 > pulap: continue
            r1 = (c[tw1 + H, j] / l1 - 1) * 100 - ryn(tw1, tw1 + H) - KOSZT
            if not np.isfinite(r1): continue                      # dziura w swiecach monety -> nie liczymy
            otw[oid] = dict(j=j, tw1=tw1, tw2=0, wyj=tw1 + H, w=B1, l1=l1, l2=l2, r1=r1, r2=0.0, typ=tz)
        else:
            v = otw.get(oid)
            if v is None or tw2 >= v["wyj"] or sum(x["w"] for x in otw.values()) + B2 > pulap: continue
            r2 = (c[tw1 + H, j] / l2 - 1) * 100 - ryn(tw2, tw1 + H) - KOSZT
            if not np.isfinite(r2): continue
            v["tw2"] = tw2; v["w"] += B2; dok += 1; v["r2"] = r2
    for v in list(otw.values()): zamknij(v)
    wyn.sort()
    a = np.array([x[1] for x in wyn]); tws = np.array([x[0] for x in wyn]); ty = np.array([x[3] for x in wyn])
    dni = (idx[-1] - idx[320]).days; kap = SALDO + np.cumsum(a); szczyt = np.maximum.accumulate(np.concatenate([[SALDO], kap]))[1:]
    lata = pd.Series(a, index=idx[np.minimum(tws, len(idx) - 1)].year).groupby(level=0).sum()
    pol = len(idx) // 2
    return dict(u=a.sum(), n=len(a), dok=dok, txpd=len(a) / dni, tr=(a > 0).mean() if len(a) else np.nan,
                tr_s=(a[ty == 1] > 0).mean() if (ty == 1).any() else np.nan,
                tr_g=(a[ty == 0] > 0).mean() if (ty == 0).any() else np.nan, ng=int((ty == 0).sum()),
                rok=((kap[-1] / SALDO) ** (365.25 / dni) - 1) * 100 if kap[-1] > 0 else -100.0,
                o=((kap - szczyt) / szczyt).min() * 100, ou=(kap - szczyt).min(), likw=likw, h1=a[tws < pol].sum(), h2=a[tws >= pol].sum(), lata=lata)


def wiersz(opis, mn, w):
    lt = " ".join(f"{k % 100}:{v:+.0f}" for k, v in w["lata"].items())
    sg = f"{w['tr_s']:>6.1%}/{w['tr_g']:>5.1%}({w['ng']})" if w["ng"] else f"{'':>21}"
    print(f"  {opis:<34}{mn:>3}{w['n']:>6}{w['dok']:>5}{w['txpd']:>6.2f}{w['tr']:>7.1%} {sg}{w['u']:>+9.1f}{w['rok']:>+7.1f}%"
          f"{w['o']:>+7.1f}%{w['ou']:>+8.0f}{w['likw']:>5}{w['h1']:>+8.1f}{w['h2']:>+8.1f}  {lt}", flush=True)


NAGL = (f"  {'wariant':<34}{'mod':>3}{'poz.':>6}{'dok':>5}{'TxPD':>6}{'traf.':>7} {'traf. syg/siat(n)':>21}{'USDT':>9}"
        f"{'rok':>8}{'obs.%':>8}{'obs.USDT':>8}{'likw':>5}{'1.pol':>8}{'2.pol':>8}  lata")


def przygotuj(Dx):
    kol = sorted(Dx.sym.unique())
    W = pd.concat([warunki(g).assign(sym=s) for s, g in Dx.groupby("sym", sort=True)], ignore_index=True)
    P = lambda k: W.pivot(index="timestamp", columns="sym", values=k).sort_index()[kol]
    CE = P("c"); idx = CE.index
    c, l, atr, ap = CE.to_numpy(), P("l").to_numpy(), P("atr").to_numpy(), P("atrp").to_numpy()
    pc = P("atrp").rank(axis=1, pct=True).to_numpy(); FS = P("fs").fillna(False).astype(bool).to_numpy()
    mi = (1 + CE.pct_change(fill_method=None).mean(axis=1)).cumprod().to_numpy()
    return dict(c=c, l=l, atr=atr, ap=ap, pc=pc, FS=FS, mi=mi, idx=idx, n=len(kol))


def main():
    co = sys.argv[1] if len(sys.argv) > 1 else "wszystko"
    D = pd.read_parquet(SWIECE); D["timestamp"] = pd.to_datetime(D.timestamp)
    wszech = [("98 GRANYCH", D[D.grana]), ("133 Z MAGAZYNU", D)]
    if os.path.exists(WSZYSTKIE) and co in ("wszystko", "monety"):
        A = pd.read_parquet(WSZYSTKIE); A["timestamp"] = pd.to_datetime(A.timestamp)
        wszech.append((f"WSZYSTKIE BINANCE ({A.sym.nunique()})", A))
    for nazwa, Dx in wszech:
        S = przygotuj(Dx)
        c, l, atr, mi, idx = S["c"], S["l"], S["atr"], S["mi"], S["idx"]
        print(f"\n{'=' * 150}\n{nazwa}: {S['n']} monet, {idx[320]:%Y-%m-%d}..{idx[-1]:%Y-%m-%d}, SNP 50@2,0+100@3,0, saldo/pulap 1000\n{'=' * 150}", flush=True)
        print(NAGL, flush=True)
        for mn, ost in MODELE:
            Z3 = zlecenia(S["FS"], S["pc"], S["ap"], c, atr, 3, False)
            E3 = zdarzenia(Z3, c, l, atr, ost)
            wiersz("TERAZ: K=3, 24 h, lewar 1", mn, graj(E3, c, l, mi, idx))
            if co in ("wszystko", "k") or not nazwa.startswith("WSZ"):
                for K in (5, 10):
                    wiersz(f"K={K}", mn, graj(zdarzenia(zlecenia(S["FS"], S["pc"], S["ap"], c, atr, K, False), c, l, atr, ost), c, l, mi, idx))
                wiersz("SIATKA 2,0 ranga>=70% obok syg.", mn, graj(zdarzenia(zlecenia(S["FS"], S["pc"], S["ap"], c, atr, 3, True), c, l, atr, ost), c, l, mi, idx))
                for H in (36, 48, 72):
                    wiersz(f"zegar {H} h", mn, graj(E3, c, l, mi, idx, H=H))
            print(flush=True)
        if nazwa.startswith("WSZ"):
            continue
        print(f"  --- LEWAR na saldzie 1000 (SUROWO = prawdziwe pieniadze; wobec rynku w nawiasie w USDT) ---", flush=True)
        print(NAGL, flush=True)
        for mn, ost in MODELE[:2]:
            E3 = zdarzenia(zlecenia(S["FS"], S["pc"], S["ap"], c, atr, 3, False), c, l, atr, ost)
            for H in (24, 48):
                for lew in (1, 2, 3, 5):
                    w = graj(E3, c, l, mi, idx, H=H, lew=lew, surowo=True)
                    wr = graj(E3, c, l, mi, idx, H=H, lew=lew)
                    wiersz(f"lewar x{lew}, {H} h (wobec ryn. {wr['u']:+.0f})", mn, w)
            print(flush=True)


if __name__ == "__main__":
    main()
