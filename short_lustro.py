#!/usr/bin/env python3
"""SHORT — LUSTRO DOKTRYNY z kontrolą. Czy da się znaleźć bramkę do shortów.

Pytanie: czy symetryczna doktryna SHORT ('sprzedaj wybicie 2x rozstęp NAD ceną'
na monecie wykupionej) ma jakąkolwiek przewagę nad losową monetą w tej samej
godzinie, przy tym samym wyjściu (zegar 24 h albo szybki TP)?

Kontekst (zmierzone 27-28.09): shorty tracą -574 przy longach +424, WR 27-36%,
mediana dodatnia a średnia ujemna (short squeeze). Informacja kierunkowa JEST po
stronie short, ale nie zamienia się w pieniądz. Tu sprawdzam wprost, czy którakolwiek
bramka (szybki TP, ranking ATR) to zmienia.

WAŻNE: wypełnienie liczone od świecy PO świecy wypełnienia (k=1..24) — dołek
świecy, w której limit się wypełnił, to spadek SPRZED wejścia i nie liczy się
jako zysk (to był błąd pierwszej wersji: sztucznie +15000% przy TP 2%).

Kontrola: losowa moneta w TEJ SAMEJ godzinie, short po close, ten sam TP.
Wyjścia: zegar 24 h oraz TP 0,5/1/2/3% (short zarabia na spadku poniżej limitu).
"""
import sys
import numpy as np
import pandas as pd

HZ = 24; WAZNE = 24; GLEBOKOSC = 2.0

def wskazniki(g):
    g = g.sort_values("timestamp")
    H, L, C, V = g.high, g.low, g.close, g.volume
    atr = (H.rolling(14).max() - L.rolling(14).min())
    sr = C.rolling(20).mean(); od = C.rolling(20).std()
    bbw = (4 * od) / sr * 100
    bmed = bbw.rolling(720, min_periods=240).median()
    tk = (H.rolling(9).max() + L.rolling(9).min()) / 2
    kj = (H.rolling(26).max() + L.rolling(26).min()) / 2
    sa = ((tk + kj) / 2).shift(26); sb = ((H.rolling(52).max() + L.rolling(52).min()) / 2).shift(26)
    kug = pd.concat([sa, sb], axis=1).max(axis=1)
    d = C.diff(); zy = d.clip(lower=0).rolling(14).mean(); stl = (-d.clip(upper=0)).rolling(14).mean()
    rsi = 100 - 100 / (1 + zy / stl.replace(0, np.nan))
    vz = (V - V.rolling(168).mean()) / V.rolling(168).std()
    max24 = H.rolling(24).max().shift(1)
    zmn = ((H > max24) & (C < max24)).rolling(3, min_periods=1).max().shift(1).fillna(0) > 0
    poz4 = ((rsi > 60).astype(int) + (C > kug).astype(int) + (tk >= kj).astype(int) + (vz > 1.0).astype(int))
    syg = (bbw > bmed) & (poz4 >= 2) & zmn
    return pd.DataFrame({"timestamp": g.timestamp.values, "close": C.values,
                         "high": H.values, "low": L.values, "atr": atr.values, "syg": syg.values})

def main():
    plik = sys.argv[1] if len(sys.argv) > 1 else "swiece_pelne.parquet"
    D = pd.read_parquet(plik); D["timestamp"] = pd.to_datetime(D.timestamp)
    print(f"monet {D.sym.nunique()} | wierszy {len(D):,} | "
          f"{D.timestamp.min():%Y-%m-%d}..{D.timestamp.max():%Y-%m-%d}", flush=True)

    grana = D.groupby("sym")["grana"].first()
    close = D.pivot_table(index="timestamp", columns="sym", values="close").sort_index()
    low = D.pivot_table(index="timestamp", columns="sym", values="low").reindex_like(close)
    syms = close.columns.to_list(); col = {s: i for i, s in enumerate(syms)}
    ts_idx = {t: i for i, t in enumerate(close.index)}
    years = close.index.year.to_numpy()
    is_grana = np.array([bool(grana.get(s, False)) for s in syms])
    CM = close.to_numpy(); LM = low.to_numpy(); NT = len(CM)

    fi, en, sc, sret24 = [], [], [], []
    for s, g in D.groupby("sym", sort=True):
        W = wskazniki(g).reset_index(drop=True)
        c = W.close.to_numpy(float); h = W.high.to_numpy(float)
        atr = W.atr.to_numpy(float); syg = W.syg.to_numpy(bool)
        N = len(c); kon = N - WAZNE - HZ - 2
        if kon < 400: continue
        t = np.arange(400, kon); sel = syg[t]
        if not sel.any(): continue
        tt = t[sel]; L = c[tt] + GLEBOKOSC * atr[tt]
        wa = np.isfinite(L) & (L > 0)
        fk = np.full(len(tt), -1, np.int64)
        for k in range(1, WAZNE + 1):
            j = (fk < 0) & wa & (h[tt + k] >= L); fk[j] = k
        wyp = fk > 0
        if not wyp.any(): continue
        tw = tt[wyp]; kw = fk[wyp]; we = tw + kw; wy = we + HZ
        for i in range(len(we)):
            gi = ts_idx.get(W.timestamp.values[we[i]])
            if gi is None or gi + HZ >= NT: continue
            fi.append(gi); en.append(L[wyp][i]); sc.append(col.get(s))
            sret24.append((L[wyp][i] - c[wy[i]]) / L[wyp][i] * 100)
    fi = np.array(fi); en = np.array(en); sc = np.array(sc); sret24 = np.array(sret24)
    print(f"wypełnione shorty sygnału: {len(fi)}", flush=True)

    rng = np.random.default_rng(11)
    # precompute okno low dla sygnału (bez świecy wypełnienia) i kontroli
    def lo_win(cols):
        return np.stack([LM[np.minimum(fi + k, NT - 1), cols] for k in range(1, HZ + 1)], axis=1)

    kc = rng.integers(0, len(syms), size=len(fi))
    lo_s = lo_win(sc); lo_c = lo_win(kc)
    ec = CM[fi, kc]

    def report(mask, etyk):
        for TP in [0.5, 1.0, 2.0, 3.0]:
            hit_s = np.nanmin(lo_s[mask], axis=1) <= en[mask] * (1 - TP / 100)
            ret_s = np.where(hit_s, TP, sret24[mask])
            hit_c = np.nanmin(lo_c[mask], axis=1) <= ec[mask] * (1 - TP / 100)
            ret_c = np.where(hit_c, TP,
                             (ec[mask] - CM[np.minimum(fi[mask] + HZ, NT - 1), kc[mask]]) / ec[mask] * 100)
            ok = np.isfinite(ret_s) & np.isfinite(ret_c)
            s, k = ret_s[ok], ret_c[ok]
            if len(s) < 30:
                continue
            print(f"  TP {TP:>4.1f}%  sygnał n={len(s):>6} sr={s.mean():>+6.3f}% WR={(s>0).mean()*100:>5.1f}% | "
                  f"kontrola n={len(k):>6} sr={k.mean():>+6.3f}% WR={(k>0).mean()*100:>5.1f}% | "
                  f"różnica {s.mean()-k.mean():>+6.3f}%", flush=True)
        print(f"  --- zegar 24h (bez TP): sygnał sr={sret24[mask].mean():+.3f}%  "
              f"med={np.median(sret24[mask]):+.3f}%  WR={(sret24[mask]>0).mean()*100:.1f}%", flush=True)

    for mask, etyk in [(np.ones(len(fi), bool), "WSZYSTKIE 133 monety"),
                       (is_grana[sc], "98 GRANYCH (grana=True)")]:
        if mask.sum() < 30: continue
        print("\n" + "=" * 100); print(f"{etyk} — n={int(mask.sum())}"); print("=" * 100)
        report(mask, etyk)
        yr = years[fi[mask]]
        print("  sygnał 24h po latach: " +
              "  ".join(f"{y}:{sret24[mask][yr==y].mean():+.2f}" for y in sorted(set(yr))))

if __name__ == "__main__":
    main()
