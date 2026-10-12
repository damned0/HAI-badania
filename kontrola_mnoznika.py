#!/usr/bin/env python3
"""KONTROLA MNOZNIKA ROZMIARU (2026-10-12) — dziura w moim wlasnym standardzie.

12.10 zmierzylem, ze mnoznik x3/x5 daje czterokrotnie wiecej pieniedzy
(+202 plasko wobec +887 z mnoznikami) i na tej podstawie napisalem, ze "caly
zysk robi rozmiar". Czego NIE zrobilem: kontroli. Bez niej nie wiem, czy
mnoznik WYBIERA dobre wejscia, czy po prostu stawia wiekszy zaklad na tym
samym rozkladzie.

PYTANIE: czy regula mnoznika bije LOSOWE rozdanie TYCH SAMYCH mnoznikow?

KONTROLA: te same wypelnienia, ta sama liczba kazdego mnoznika (np. 369 razy
x1, 484 razy x3, 82 razy x5), ale przypisane LOSOWO — tasowane WEWNATRZ DOBY,
zeby nie mieszac rezimow (globalne tasowanie dalo nam kiedys 126 falszywych
wzorcow na 162). 200 losowan.

Jesli regula nie bije losowego rozdania, to mnoznik jest tylko dzwignia na
wielkosci zakladu — i wtedy ta sama kase da zwykle podniesienie pozycji, bez
calej mechaniki.

Reguly mnoznika — dokladnie jak w silniku (doktryna_atr.py:532-540):
  x3 gdy swieca wypelnienia zamknela sie NAD limitem
  x5 gdy dodatkowo cena zeszla >0,5 rozstepu pod limit
"""
import numpy as np
import pandas as pd

KOSZT, HZ, OST, PROG_ATR, WAZNE, K = 0.0885, 24, 0.0005, 0.40, 24, 3
BAZA, SLOTY, PULAP, LOSOWAN = 25.0, 20, 1000.0, 200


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


def przygotuj(D, kol):
    W = pd.concat([wskazniki(g).assign(sym=s) for s, g in D.groupby("sym", sort=True)],
                  ignore_index=True)
    P = lambda k: W.pivot(index="timestamp", columns="sym", values=k).sort_index()[kol]
    CE, LO, AT, ATP = P("c"), P("l"), P("atr"), P("atrp")
    FS = P("fs").fillna(False).astype(bool).to_numpy()
    RYN = (1 + CE.pct_change().mean(axis=1)).cumprod().to_numpy()
    c, l, atr = CE.to_numpy(), LO.to_numpy(), AT.to_numpy()
    n = c.shape[0]
    return dict(z=np.arange(320, n - 2 * HZ - 2), c=c, l=l, atr=atr,
                ap=ATP.to_numpy(), pc=ATP.rank(axis=1, pct=True).to_numpy(),
                FS=FS, mi=RYN, idx=CE.index, kol=kol)


def wypelnienia(S, gleb):
    """Zlecenia -> wypelnienia, z mnoznikiem z REGULY. Bez limitow kapitalu."""
    z, c, l, atr, ap, pc, sg = S["z"], S["c"], S["l"], S["atr"], S["ap"], S["pc"], S["FS"]
    idx, kol, mi = S["idx"], S["kol"], S["mi"]
    zaj, out = {}, []
    for t in z:
        kand = np.where(sg[t] & (pc[t] >= PROG_ATR) & np.isfinite(atr[t]) & (atr[t] > 0))[0]
        if not len(kand):
            continue
        nowe = 0
        for j in kand[np.argsort(-ap[t][kand])]:
            if nowe >= K:
                break
            if zaj.get(j, -1) >= t:
                continue
            zaj[j] = t + WAZNE; nowe += 1
            if not (np.isfinite(c[t, j]) and atr[t, j] > 0):
                continue
            limit = c[t, j] - gleb * atr[t, j]
            if not (np.isfinite(limit) and limit > 0):
                continue
            k = 0
            for kk in range(1, WAZNE + 1):
                if l[t + kk, j] <= limit * (1 - OST):
                    k = kk; break
            if not k:
                continue
            tw = t + k
            mult = 1.0
            if c[tw, j] > limit:
                mult = 3.0
                if (limit - l[tw, j]) / atr[t, j] > 0.5:
                    mult = 5.0
            r = ((c[tw + HZ, j] / limit - 1) * 100
                 - (mi[tw + HZ] / mi[tw] - 1) * 100) - KOSZT
            if np.isfinite(r):
                out.append((tw, idx[tw], kol[j], mult, r))
    return pd.DataFrame(out, columns=["tw", "czas", "sym", "mult", "r_pct"])


def symuluj(W, multy):
    """Przydzial slotow i pulapu w kolejnosci WYPELNIEN, z podanymi mnoznikami."""
    otw, suma = [], 0.0
    wziete = 0
    for (tw, r), m in zip(W[["tw", "r_pct"]].itertuples(index=False, name=None), multy):
        wartosc = BAZA * m
        otw = [(kon, w) for kon, w in otw if kon > tw]
        if len(otw) >= SLOTY or sum(w for _, w in otw) + wartosc > PULAP:
            continue
        otw.append((tw + HZ, wartosc))
        suma += r / 100 * wartosc
        wziete += 1
    return suma, wziete


def main():
    D = pd.read_parquet("swiece_pelne.parquet")
    D["timestamp"] = pd.to_datetime(D.timestamp)
    for nazwa, kol, Dx in (("98 GRANYCH", sorted(D[D.grana].sym.unique()), D[D.grana]),
                           ("133 Z MAGAZYNU", sorted(D.sym.unique()), D)):
        S = przygotuj(Dx, kol)
        print("\n" + "=" * 110, flush=True)
        print(f"{nazwa} — kontrola mnoznika rozmiaru, {LOSOWAN} losowan", flush=True)
        print("=" * 110, flush=True)
        for gleb in (1.0, 1.5, 2.0):
            W = wypelnienia(S, gleb).sort_values("tw").reset_index(drop=True)
            if len(W) < 50:
                print(f"  glebokosc {gleb}: za malo wypelnien ({len(W)})", flush=True); continue
            rozklad = W.mult.value_counts().sort_index().to_dict()
            # 1) plasko
            pl, n_pl = symuluj(W, np.ones(len(W)))
            # 2) regula
            rg, n_rg = symuluj(W, W.mult.to_numpy())
            # 3) kontrola: te same mnozniki, tasowane WEWNATRZ DOBY
            dzien = W.czas.dt.floor("D").to_numpy()
            kon = np.empty(LOSOWAN)
            for s_ in range(LOSOWAN):
                rng = np.random.default_rng(s_)
                m = W.mult.to_numpy().copy()
                for d in np.unique(dzien):
                    maska = dzien == d
                    if maska.sum() > 1:
                        m[maska] = rng.permutation(m[maska])
                kon[s_], _ = symuluj(W, m)
            print(f"\n  glebokosc {gleb} — wypelnien {len(W)}, rozklad mnoznika {rozklad}",
                  flush=True)
            print(f"    plasko (wszystko x1)        {pl:>+9.1f} USDT  ({n_pl} wzietych)", flush=True)
            print(f"    REGULA  (x3 po odbiciu)     {rg:>+9.1f} USDT  ({n_rg} wzietych)", flush=True)
            print(f"    kontrola: te same mnozniki  {np.mean(kon):>+9.1f} USDT  "
                  f"[{np.percentile(kon,5):+.1f}..{np.percentile(kon,95):+.1f}]", flush=True)
            print(f"    regula bije losowe rozdanie w {(rg > kon).mean():.0%} losowan", flush=True)
            if np.mean(kon) != 0:
                print(f"    nadwyzka reguly nad losowym: {rg - np.mean(kon):+.1f} USDT "
                      f"({(rg/np.mean(kon)-1)*100:+.0f}%)", flush=True)


if __name__ == "__main__":
    main()
