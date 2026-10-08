#!/usr/bin/env python3
"""KANDYDAT MOMENTUM — pelna procedura dla WSZYSTKICH wariantow (2026-10-08).

PROBLEM, KTORY TEN SKRYPT MA ROZWIAZAC: przebieglem czternascie wariantow bramek
na tych samych danych i wybralem najlepsze. Przy czternastu probach jeden wyjdzie
dobrze PRZEZ PRZYPADEK — dokladnie tak zginela premia Coinbase i pietnascie
innych pomyslow. Zwykle kontrole tego nie lapia, bo liczy sie je na tych samych
danych, na ktorych dokonano wyboru.

DLATEGO: wariant OCENIAMY na okresie, ktorego przy wyborze nie bylo widac.
  WYBOR      2023-2024  (tu wolno patrzec i porownywac warianty)
  OCENA      2025-2026  (tu kazdy wariant dostaje jeden strzal)
Podzial KALENDARZOWY, nigdy per symbol — podzial per symbol przeciekа
(14.09: WR 74,5% spadlo na 61,6% po zmianie na kalendarzowy).

Plus komplet, ktory przeszedl sam kandydat:
  1. kontrola LOSOWA     — te same godziny, losowe sygnaly F+S o tej samej liczbie
  2. kontrola DOPASOWANA — ten sam decyl ATR, ale monety Z cofka
  3. drugi WSZECHSWIAT   — 98 granych wobec 133 z magazynu
  4. okna KROCZACE       — 9 okien
Wszystkie liczone na OKRESIE OCENY, zeby nie byly skazone wyborem.

Koszt: polspread per moneta + 0,02% (taker wobec makera). Wejscie jest RYNKOWE.
"""
import sys

import numpy as np
import pandas as pd

KOSZT, HZ, GLEB, OST, PROG_ATR, K, SLOTY = 0.0885, 24, 2.0, 0.0005, 0.40, 3, 20
LOSOWAN, OKIEN = 300, 9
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
                         "rsi": rsi.values, "volz": vz.values,
                         "nad168": (C / C.rolling(168).mean() - 1).values * 100,
                         "fs": ((bbw > bmed) & (poz4 >= 2) & swd).values,
                         "warunkow": poz4.values})


def ksiega(D, kol, SP):
    W = pd.concat([wskazniki(g).assign(sym=s) for s, g in D.groupby("sym", sort=True)],
                  ignore_index=True)
    P = lambda k: W.pivot(index="timestamp", columns="sym", values=k).sort_index()[kol]
    CE, LO, AT, ATP = P("c"), P("l"), P("atr"), P("atrp")
    SG = P("fs").fillna(False).astype(bool)
    pct = ATP.rank(axis=1, pct=True)
    ryn = (1 + CE.pct_change().mean(axis=1)).cumprod()
    c, l, atr = CE.to_numpy(), LO.to_numpy(), AT.to_numpy()
    sg, pc, mi = SG.to_numpy(), pct.to_numpy(), ryn.to_numpy()
    RSI, VZ, N168, WAR = (P(k).to_numpy() for k in ("rsi", "volz", "nad168", "warunkow"))
    n = c.shape[0]
    t = np.arange(320, n - HZ - 2)
    syg = sg[t] & (pc[t] >= PROG_ATR) & np.isfinite(atr[t]) & (atr[t] > 0)
    cof = (c[t] - l[t + 1]) / np.where(atr[t] > 0, atr[t], np.nan)
    L0 = c[t] - GLEB * atr[t]
    wszedl = np.zeros_like(syg)
    for k in range(1, 25):
        wszedl |= l[t + k] <= L0 * (1 - OST)
    r = ((c[t + HZ] / c[t] - 1) * 100 - (mi[t + HZ, None] / mi[t, None] - 1) * 100) - KOSZT
    ps = np.array([SP.get(s, SP.median()) for s in kol], float)
    r = r - np.broadcast_to(ps, r.shape) - 0.02          # realny koszt wejscia rynkowego
    gi, gj = np.where(syg & ~wszedl & np.isfinite(r) & np.isfinite(cof))
    return pd.DataFrame({
        "sym": np.array(kol)[gj], "t": CE.index[t][gi],
        "atrp": ATP.to_numpy()[t][gi, gj], "pct": pc[t][gi, gj],
        "cofka": cof[gi, gj], "rsi": RSI[t][gi, gj], "volz": VZ[t][gi, gj],
        "nad168": N168[t][gi, gj], "warunkow": WAR[t][gi, gj], "r": r[gi, gj],
        # do kontroli dopasowanej potrzebne sa te Z cofka
    }), (syg, wszedl, cof, r, pc, CE.index[t], np.array(kol))


def symuluj(x):
    """20 slotow, jedno zlecenie na monete, trzymanie 24 h, wybor po ATR."""
    x = x.sort_values(["t", "atrp"], ascending=[True, False])
    zaj, kon, out = {}, [], []
    for tw, g in x.groupby("t", sort=True):
        kon = [z for z in kon if z > tw]
        for s, r in zip(g.sym.values, g.r.values):
            if zaj.get(s, pd.Timestamp.min) > tw or len(kon) >= SLOTY:
                continue
            z = tw + pd.Timedelta(hours=HZ)
            zaj[s] = z; kon.append(z); out.append((tw, s, r))
    return pd.DataFrame(out, columns=["t", "sym", "r"])


WAR = {
    "odniesienie (cofka<0,10)":        lambda d: d.cofka < 0.10,
    "cofka<0,05":                      lambda d: d.cofka < 0.05,
    "cofka<0,03":                      lambda d: d.cofka < 0.03,
    "cofka<0,10 + ATR>=80%":           lambda d: (d.cofka < 0.10) & (d.pct >= 0.80),
    "cofka<0,05 + ATR>=80%":           lambda d: (d.cofka < 0.05) & (d.pct >= 0.80),
    "cofka<0,05 + ATR>=90%":           lambda d: (d.cofka < 0.05) & (d.pct >= 0.90),
    "cofka<0,10 + nad168<=-10,2":      lambda d: (d.cofka < 0.10) & (d.nad168 <= -10.2),
    "cofka<0,05 + nad168<=-10,2":      lambda d: (d.cofka < 0.05) & (d.nad168 <= -10.2),
    "cofka<0,05 + ATR>=80% + nad168":  lambda d: (d.cofka < 0.05) & (d.pct >= 0.80) & (d.nad168 <= -10.2),
    "cofka<0,10 + volz>1":             lambda d: (d.cofka < 0.10) & (d.volz > 1.0),
    "cofka<0,10 + RSI<30":             lambda d: (d.cofka < 0.10) & (d.rsi < 30),
    "cofka<0,10 + warunkow>=3":        lambda d: (d.cofka < 0.10) & (d.warunkow >= 3),
}


def main():
    D = pd.read_parquet("swiece_pelne.parquet")
    D["timestamp"] = pd.to_datetime(D.timestamp)
    SP = pd.read_parquet("polspread.parquet").set_index("sym").polspread
    grane = sorted(D[D.grana].sym.unique()); wszystkie = sorted(D.sym.unique())
    rng = np.random.default_rng(31)

    for nazwa, kol, Dx in (("98 GRANYCH", grane, D[D.grana]),
                           ("133 Z MAGAZYNU", wszystkie, D)):
        kand, _ = ksiega(Dx, kol, SP)
        kand["rg"] = kand.groupby("t").atrp.rank(ascending=False, method="first")
        kand = kand[kand.rg <= K]
        tr = kand[kand.t < GRANICA]; te = kand[kand.t >= GRANICA]
        dni_te = (te.t.max() - te.t.min()).days
        print("\n" + "=" * 112, flush=True)
        print(f"{nazwa} — WYBOR na {tr.t.min():%Y-%m}..{tr.t.max():%Y-%m} "
              f"({len(tr):,} sygn.), OCENA na {te.t.min():%Y-%m}..{te.t.max():%Y-%m} "
              f"({len(te):,} sygn.)", flush=True)
        print("=" * 112, flush=True)
        print(f"  {'wariant':<34} {'WYBOR sr/tx':>12} | {'OCENA tx':>9} {'TxPD':>6} "
              f"{'WR':>6} {'sr/tx':>8} {'LACZNIE':>8} {'okien+':>7}", flush=True)
        wyniki = {}
        for w, f in WAR.items():
            a = symuluj(tr[f(tr)]); b = symuluj(te[f(te)])
            if len(b) < 100:
                print(f"  {w:<34} {'za malo na ocene':>12}", flush=True); continue
            gr = pd.date_range(b.t.min(), b.t.max(), periods=OKIEN + 1)
            dobre = sum(1 for i in range(OKIEN)
                        if ((b.t >= gr[i]) & (b.t < gr[i+1])).sum() >= 20
                        and b.r[(b.t >= gr[i]) & (b.t < gr[i+1])].mean() > 0)
            wyniki[w] = b
            print(f"  {w:<34} {a.r.mean():>+12.3f} | {len(b):>9,} {len(b)/dni_te:>6.2f} "
                  f"{(b.r>0).mean():>5.1%} {b.r.mean():>+8.3f} {b.r.sum():>+8.0f} "
                  f"{dobre:>5}/{OKIEN}", flush=True)

        # KONTROLE na OKRESIE OCENY dla odniesienia i dla najlepszego z WYBORU
        najl = max(WAR, key=lambda w: symuluj(tr[WAR[w](tr)]).r.mean()
                   if len(symuluj(tr[WAR[w](tr)])) > 50 else -9)
        print(f"\n  najlepszy wariant WEDLUG OKRESU WYBORU: {najl}", flush=True)
        for w in ("odniesienie (cofka<0,10)", najl):
            if w not in wyniki:
                continue
            b = wyniki[w]; m = WAR[w](te)
            ile = int(m.sum())
            kon = np.empty(LOSOWAN)
            for j in range(LOSOWAN):
                los = te.sample(n=min(ile, len(te)), random_state=j)
                s = symuluj(los)
                kon[j] = s.r.mean() if len(s) else np.nan
            dop = te[~(te.cofka < 0.10)]
            dopm = []
            for dcl in range(10):
                aa = b.merge(te[["sym", "t", "pct"]], on=["sym", "t"], how="left")
                A = aa[(aa.pct > dcl/10) & (aa.pct <= (dcl+1)/10)]
                B = dop[(dop.pct > dcl/10) & (dop.pct <= (dcl+1)/10)]
                if len(A) > 30 and len(B) > 30:
                    dopm.append((A.r.mean(), B.r.mean()))
            print(f"    {w}", flush=True)
            print(f"      kontrola LOSOWA     {b.r.mean():+.3f} wobec "
                  f"{np.nanmean(kon):+.3f} [{np.nanpercentile(kon,5):+.3f}.."
                  f"{np.nanpercentile(kon,95):+.3f}]  bije w "
                  f"{(b.r.mean()>kon).mean():.0%}", flush=True)
            if dopm:
                a_, b_ = zip(*dopm)
                print(f"      kontrola DOPASOWANA {np.mean(a_):+.3f} wobec {np.mean(b_):+.3f}"
                      f"  roznica {np.mean(a_)-np.mean(b_):+.3f}  decyli lepszych "
                      f"{sum(x>y for x,y in dopm)}/{len(dopm)}", flush=True)


if __name__ == "__main__":
    main()
