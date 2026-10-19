#!/usr/bin/env python3
"""TA SAMA DOKTRYNA W MALEJ SKALI CZASU (2026-10-15, pomysl 2 z "calkowicie innego podejscia").

Swiece 5m Binance (data.binance.vision), 2023-01..2026-10-07. Kazda moneta osobno, bez sygnalu (siatka na wszystkim):
  zlecenie kupna = zamkniecie swiecy t x (1 - d), wazne W swiec; nie wypelnione -> nowe od nowej ceny;
  wypelnienie gdy dolek <= limit x (1 - ost) (od swiecy t+1, bez zagladania) -> trzymanie H swiec -> wyjscie po zamknieciu;
  po wyjsciu od razu nowe zlecenie. Koszt 0,0885% od transakcji, surowo.
Model A: ost 0,05%. Model C (proporcjonalny): ost = 1% x d / 16% — to samo przebicie wzgledem glebokosci co C przy 16%.
Portfel: stawka 50, saldo/pulap 1000 (20 miejsc), kto pierwszy (czas wypelnienia), odrzucone przepadaja.
Siatka: d {2,3,4,6,8,12}% x W {1 h, 4 h} x H {1 h, 4 h, 12 h}. Wybor ukladu na 1. polowie (do 2024-11), ocena na 2.
Kontrola: tyle samo wejsc na monete w miesiacu, wejscie po zamknieciu losowej swiecy, to samo H (ma wyjsc ~ -koszt).
Uzycie: python3 mala_skala_5m.py 98|133
"""
import os, sys, heapq
import numpy as np, pandas as pd

SP = "/tmp/claude-0/-root-ProjektHAI/d0ab66b8-17c0-4ede-8590-1a5f17719aaa/scratchpad"
SWIECE = "/tmp/opencode/HAI-badania/swiece_pelne.parquet"
KOSZT = 0.0885
B = 300_000                                   # 5 min w ms
POL = pd.Timestamp("2024-12-01").value // 10 ** 6
D_ = (0.02, 0.03, 0.04, 0.06, 0.08, 0.12)
W_ = (12, 48)
H_ = (12, 48, 144)


def wczytaj(s):
    x = pd.read_parquet(f"{SP}/m5/{s}.parquet")
    if len(x) < 1000: return None
    b = (x.ms.to_numpy() // B).astype(np.int64); b0 = b[0]; n = b[-1] - b0 + 1
    lo = np.full(n, np.nan, np.float32); cl = np.full(n, np.nan, np.float32)
    lo[b - b0] = x.low.to_numpy(); cl[b - b0] = x.close.to_numpy()
    cl = pd.Series(cl).ffill().to_numpy(np.float32)       # luki i koniec notowan: ostatnia znana cena (wycofana moneta NIE znika z wyniku)
    return b0, lo, cl


def zdarzenia(b0, lo, cl, d, W, H, ost):
    """lista (czas wypelnienia ms, czas wyjscia ms, wynik %)"""
    out = []; n = len(cl); t = 0
    while t < n - W - 1:
        c0 = cl[t]
        if not np.isfinite(c0): t += 1; continue
        lim = c0 * (1 - d)
        okno = lo[t + 1:t + W + 1] <= lim * (1 - ost)
        k = int(np.argmax(okno))
        if not okno[k]: t += W; continue
        tf = t + 1 + k; ex = min(tf + H, n - 1)
        ce = cl[ex]
        if np.isfinite(ce):
            out.append(((b0 + tf) * B, (b0 + ex) * B, (ce / lim - 1) * 100 - KOSZT))
        t = ex
    return np.array(out, dtype=np.float64).reshape(-1, 3)


def portfel(E, dni, stawka=50.0, pulap=1000.0):
    """E: lista (wejscie ms, wyjscie ms, wynik %, moneta) posortowana po wejsciu"""
    E = E[np.argsort(E[:, 0], kind="stable")]
    otw = []; wyn = []
    for we, wy, r, j in E.tolist():
        while otw and otw[0][0] <= we: heapq.heappop(otw)
        if (len(otw) + 1) * stawka > pulap: continue
        heapq.heappush(otw, (wy, j)); wyn.append((wy, r / 100 * stawka))
    if not wyn: return None
    wyn.sort(); a = np.array([x[1] for x in wyn]); t = np.array([x[0] for x in wyn])
    kap = 1000 + np.cumsum(a); szczyt = np.maximum.accumulate(np.concatenate([[1000.0], kap]))[1:]
    rok = pd.Series(a, index=pd.to_datetime(t, unit="ms").year).groupby(level=0).sum()
    dz = pd.Series(a, index=pd.to_datetime(t, unit="ms").normalize()).groupby(level=0).sum()
    h1 = a[t < POL].sum(); h2 = a[t >= POL].sum()
    d1 = (POL - t.min()) / 86_400_000; d2 = (t.max() - POL) / 86_400_000
    return dict(rok=a.sum() / dni * 365.25, txpd=len(a) / dni, tr=(a > 0).mean(), pf=a[a > 0].sum() / max(1e-9, -a[a < 0].sum()),
                ou=(kap - szczyt).min(), lata=rok, h1=h1 / d1 * 365.25, h2=h2 / d2 * 365.25, g10=dz.sort_values().iloc[:10].sum(),
                sr=np.mean(a) / stawka * 100, dz=dz)


def opis(w):
    return (f"na rok {w['rok']:+6.0f} (1. pol. {w['h1']:+5.0f} / 2. pol. {w['h2']:+5.0f}), wejsc/d {w['txpd']:5.2f}, sr/wejscie {w['sr']:+.2f}%, "
            f"traf. {w['tr']:.1%}, PF {w['pf']:.2f}, 10 najg. dni {w['g10']:+.0f}, spadek {w['ou']:+.0f}, lata {'/'.join(f'{x:+.0f}' for x in w['lata'].values)}")


def main():
    zb = sys.argv[1]
    D = pd.read_parquet(SWIECE, columns=["sym", "grana"]).drop_duplicates("sym")
    syms = sorted(D[D.grana].sym if zb == "98" else D.sym)
    if zb == "200":
        syms = sorted(pd.read_parquet(f"{SP}/pelna/swiece_200.parquet", columns=["sym"]).sym.unique())
    E = {}                                     # (d, W, H, model) -> lista zdarzen
    zakres = [None, None]
    for j, s in enumerate(syms):
        if not os.path.exists(f"{SP}/m5/{s}.parquet"): continue
        r = wczytaj(s)
        if r is None: continue
        b0, lo, cl = r
        zakres[0] = b0 * B if zakres[0] is None else min(zakres[0], b0 * B)
        zakres[1] = (b0 + len(cl)) * B if zakres[1] is None else max(zakres[1], (b0 + len(cl)) * B)
        for d in D_:
            for W in W_:
                for H in H_:
                    for mn, ost in (("A", 0.0005), ("C", 0.01 * d / 0.16)):
                        z = zdarzenia(b0, lo, cl, d, W, H, ost)
                        E.setdefault((d, W, H, mn), []).append(np.column_stack([z, np.full(len(z), j)]))
        print(f"  {s} gotowe", file=sys.stderr, flush=True)
    dni = (zakres[1] - zakres[0]) / 86_400_000
    print(f"=== {zb} monet, swiece 5m Binance {pd.to_datetime(zakres[0], unit='ms'):%Y-%m-%d}..{pd.to_datetime(zakres[1], unit='ms'):%Y-%m-%d} "
          f"({dni:.0f} dni), siatka bez sygnalu, 50 USDT/wejscie, pulap 1000 (20 miejsc), surowo\n")
    WYN = {}
    E = {k: np.concatenate(v) for k, v in E.items()}
    for k in sorted(E):
        Ek = E[k]; w = portfel(Ek, dni)
        if w is None: continue
        WYN[k] = w
        a = Ek[:, 2]
        print(f"  d {k[0]:4.0%} W {k[1] // 12:>2} h H {k[2] // 12:>2} h {k[3]}: wszystkie wypelnienia {len(a) / dni:6.1f}/d sr {a.mean():+.3f}% | "
              f"portfel: {opis(w)}", flush=True)

    print("\nWYBOR NA 1. POLOWIE (model A), OCENA NA 2. POLOWIE")
    naj = sorted([k for k in WYN if k[3] == "A"], key=lambda k: -WYN[k]["h1"])[:5]
    for k in naj:
        kc = k[:3] + ("C",)
        print(f"  d {k[0]:.0%} W {k[1] // 12} h H {k[2] // 12} h: 1. pol. {WYN[k]['h1']:+.0f} -> 2. pol. A {WYN[k]['h2']:+.0f}, C {WYN[kc]['h2']:+.0f}")
    ranga = pd.Series({k: WYN[k]["h1"] for k in WYN if k[3] == "A"}).rank()
    r2 = pd.Series({k: WYN[k]["h2"] for k in WYN if k[3] == "A"}).rank()
    print(f"  zgodnosc kolejnosci ukladow miedzy polowami (korelacja rang): {ranga.corr(r2):+.2f}")

    print("\nKONTROLA: losowe wejscie po zamknieciu (ta sama liczba wejsc na monete i miesiac, to samo H), najlepszy z 1. polowy")
    k = naj[0]; Ek = E[k]; rng = np.random.default_rng(7); PAM = {}
    ev = pd.DataFrame(Ek, columns=["we", "wy", "r", "j"]); ev["m"] = pd.to_datetime(ev.we, unit="ms").dt.to_period("M")
    L = []
    for s_ in range(3):
        K = []
        for (j, m), g in ev.groupby(["j", "m"]):
            j = int(j)
            if j not in PAM: PAM[j] = wczytaj(syms[j])
            b0, lo, cl = PAM[j]
            a0 = max(0, int(m.start_time.value // 10 ** 6 // B - b0)); a1 = min(len(cl) - k[2] - 1, int(m.end_time.value // 10 ** 6 // B - b0))
            if a1 <= a0: continue
            for t in rng.integers(a0, a1, len(g)):
                if np.isfinite(cl[t]) and np.isfinite(cl[t + k[2]]):
                    K.append(((b0 + t) * B, (b0 + t + k[2]) * B, (cl[t + k[2]] / cl[t] - 1) * 100 - KOSZT, j))
        wk = portfel(np.array(K), dni); L.append(wk)
        print(f"  losowanie {s_ + 1}: {opis(wk)}", flush=True)
    pd.DataFrame({"dz": WYN[k]["dz"]}).to_csv(f"{SP}/mala_skala_dzienne_{zb}.csv")


if __name__ == "__main__":
    main()
