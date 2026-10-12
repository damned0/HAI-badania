#!/usr/bin/env python3
"""PULAP, SALDO, ROZMIAR POZYCJI, DZWIGNIA — przeglad dla doktryny (2026-10-12).

To nie jest pytanie o sygnal, tylko o kapital: regula zostaje ta sama, zmienia
sie ile pieniedzy na niej pracuje. Dlatego przeszukiwanie jest tu uczciwe —
nie dobieramy warunkow wejscia, tylko wielkosc zakladu.

MIERZONE DLA DWOCH GLEBOKOSCI:
  1,0 — jedyny wdrozony wariant, ktory bije kontrole losowa w 100% (DOC)
  2,0 — najlepszy pieniadz przy plaskim rozmiarze z przegladu z 12.10

ZMIENNE:
  rozmiar bazowy pozycji  (mnozniki silnika x1/x3/x5 dzialaja na nim)
  pulap zaangazowania     (suma WARTOSCI otwartych pozycji)
  liczba slotow

CO JEST KLUCZOWE, A CZEGO DOTAD NIE LICZYLISMY:
  ile wypelnien ODRZUCONO, bo brakowalo pulapu albo slotu. Dopiero to mowi,
  czy pulap wiaze. Bez tego "optymalny pulap" bylby zgadywaniem.

DZWIGNIA — osobno, bo jest mnoznikiem na wyniku i kosztem na ryzyku:
  pieniadz skaluje sie liniowo (pozycja x L, koszt x L),
  ale pojawia sie LIKWIDACJA. Liczymy ja z najglebszego dolka w czasie
  trzymania kazdej pozycji: likwidacja, gdy ruch przeciw nam przekroczy 1/L.
  Konserwatywnie, bez marginesu utrzymania.
"""
import numpy as np
import pandas as pd

KOSZT, HZ, OST, PROG_ATR, WAZNE, K = 0.0885, 24, 0.0005, 0.40, 24, 3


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


def zlozenia(S, gleb):
    """Przebieg 1: jakie zlecenia zostaja zlozone i kiedy sie wypelniaja.
    Nie zalezy od kapitalu — oczekujace zlecenie nie kosztuje slotu."""
    z, c, l, atr, ap, pc, sg = S["z"], S["c"], S["l"], S["atr"], S["ap"], S["pc"], S["FS"]
    zaj, lista = {}, []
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
            lista.append((t, j, limit, k))
    return lista


def wypelnienia(S, lista, gleb):
    """Przebieg 2: dla kazdego WYPELNIENIA licz mnoznik, zwrot i najglebszy
    dolek w czasie trzymania (do likwidacji). Bez limitow kapitalu."""
    c, l, atr, mi, idx, kol = S["c"], S["l"], S["atr"], S["mi"], S["idx"], S["kol"]
    out = []
    for t, j, limit, k in lista:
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
        if not np.isfinite(r):
            continue
        dol = float(np.nanmin(l[tw:tw + HZ + 1, j]))     # najglebszy dolek w trzymaniu
        obsun_pct = (dol / limit - 1) * 100
        out.append((tw, kol[j], idx[tw], mult, r, obsun_pct))
    return pd.DataFrame(out, columns=["tw", "sym", "czas", "mult", "r_pct", "dolek_pct"])


def symuluj_kapital(W, baza, pulap, sloty):
    """Przydzial slotow i pulapu w kolejnosci WYPELNIEN. Zwraca wynik i ile
    wypelnien odrzucono z jakiego powodu."""
    otw, out = [], []
    odrzut_slot = odrzut_pulap = 0
    for r in W.sort_values("tw").itertuples():
        wartosc = baza * r.mult
        otw = [(kon, w) for kon, w in otw if kon > r.tw]
        if len(otw) >= sloty:
            odrzut_slot += 1; continue
        if pulap is not None and sum(w for _, w in otw) + wartosc > pulap:
            odrzut_pulap += 1; continue
        otw.append((r.tw + HZ, wartosc))
        out.append((r.czas, r.r_pct / 100 * wartosc, wartosc, r.dolek_pct))
    d = pd.DataFrame(out, columns=["czas", "usdt", "wartosc", "dolek_pct"])
    return d, odrzut_slot, odrzut_pulap


def main():
    D = pd.read_parquet("swiece_pelne.parquet")
    D["timestamp"] = pd.to_datetime(D.timestamp)
    grane = sorted(D[D.grana].sym.unique())
    S = przygotuj(D[D.grana], grane)
    dni = (S["idx"][S["z"]].max() - S["idx"][S["z"]].min()).days
    print(f"98 granych, {dni} dni ({S['idx'][S['z']].min():%Y-%m-%d} .. "
          f"{S['idx'][S['z']].max():%Y-%m-%d})\n", flush=True)

    for gleb in (1.0, 2.0):
        lista = zlozenia(S, gleb)
        W = wypelnienia(S, lista, gleb)
        print("=" * 124, flush=True)
        print(f"GLEBOKOSC {gleb} — zlozonych zlecen {len(lista):,}, "
              f"wypelnien bez limitow kapitalu {len(W):,} "
              f"({len(W)/max(len(lista),1):.1%})", flush=True)
        print(f"  rozklad mnoznika: {W.mult.value_counts().sort_index().to_dict()}", flush=True)
        print("=" * 124, flush=True)
        print(f"  {'baza':>5} {'pulap':>7} {'slotow':>6} | {'USDT':>9} {'wejsc':>6} "
              f"{'odrzut slot':>11} {'odrzut pulap':>12} {'sr.wartosc':>10} "
              f"{'obsun.USDT':>10} {'obsun.%pulapu':>13}", flush=True)
        najlepsze = []
        for baza in (10, 25, 50, 100):
            for pulap in (250, 500, 1000, 2000, None):
                for sloty in (10, 20, 40):
                    d, os_, op = symuluj_kapital(W, baza, pulap, sloty)
                    if len(d) < 20:
                        continue
                    kap = d.usdt.cumsum()
                    obs = float((kap - kap.cummax()).min())
                    pul_txt = "bez lim." if pulap is None else str(pulap)
                    odn = pulap if pulap else max(d.wartosc.sum() / max(len(d), 1) * sloty, 1)
                    print(f"  {baza:>5} {pul_txt:>7} {sloty:>6} | {d.usdt.sum():>+9.1f} "
                          f"{len(d):>6,} {os_:>11,} {op:>12,} {d.wartosc.mean():>10.1f} "
                          f"{obs:>+10.1f} {obs/odn*100:>12.1f}%", flush=True)
                    najlepsze.append((d.usdt.sum(), baza, pul_txt, sloty, obs, odn))
        najlepsze.sort(reverse=True)
        print(f"\n  NAJWIECEJ PIENIEDZY: " + ", ".join(
            f"{u:+.0f} USDT (baza {b}, pulap {p}, slotow {s})"
            for u, b, p, s, _, _ in najlepsze[:3]), flush=True)
        print(f"  NAJLEPSZY STOSUNEK zysk/obsuniecie: " + ", ".join(
            f"{u/abs(o):.1f}x (baza {b}, pulap {p}, slotow {s}, obsun {o:+.0f})"
            for u, b, p, s, o, _ in sorted(najlepsze, key=lambda x: -x[0]/abs(x[4]))[:3]),
            flush=True)

        print(f"\n  DZWIGNIA — likwidacja z najglebszego dolka w czasie trzymania "
              f"({len(W):,} wypelnien):", flush=True)
        for L in (1, 2, 3, 5, 10):
            prog = -100.0 / L
            ile = int((W.dolek_pct <= prog).sum())
            print(f"    x{L:<3} likwidacja gdy dolek <= {prog:>7.1f}%  -> "
                  f"{ile:>5} pozycji = {ile/len(W)*100:>5.2f}%  "
                  f"({'co ' + str(round(len(W)/ile)) + '-ta pozycja' if ile else 'nigdy'})",
                  flush=True)
        print(f"    najglebszy dolek w calym zbiorze: {W.dolek_pct.min():.1f}% | "
              f"5% najgorszych ponizej {np.percentile(W.dolek_pct,5):.1f}%\n", flush=True)


if __name__ == "__main__":
    main()
