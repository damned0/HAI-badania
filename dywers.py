#!/usr/bin/env python3
"""DRUGI SILNIK NA OSOBNYM SALDZIE — TEST DYWERSYFIKACJI CALOSCI (2026-10-23, "Puść wszystkie pomiary tych pomysłów",
dokument TRZECI_SILNIK_23102026.md).

Zarzut: kandydatow liczylismy WEWNATRZ ZBR (jedno saldo, te same miejsca), a dywersyfikator ocenia sie po CALOSCI.
Tu: ZBR bez zmian na swoim saldzie 1000 + kandydat na OSOBNYM saldzie 1000 (40 miejsc x 4%, pulap = saldo, te same
bezpieczniki), dzienne wyniki obu ksiag, kombinacja wag przy tym samym kapitale lacznym (bez procentu skladanego).
Kandydaci (wszystkie z nowe_cisza / nowe_dwa + z dokumentu):
  CPZ  cisza po zjezdzie (8 wariantow jak nowe_cisza)          WBR  wolumen bez ruchu (8 jak nowe_dwa)
  WPK  wybicie po konsolidacji (8 jak nowe_dwa)
  OGN  "prawy ogon": co godzine top-N rangi rozstepu 14 h w U100 (N 1 / 3), kupno rynkowe c[t], trzymanie 24 / 72 h
  LVS  hybryda jak LIV: sygnaly LXCpERH (tylko long), kupno rynkowe c[t], cel/stop 1,5 rozstepu, 6 h (dolek i szczyt
       w tej samej swiecy -> stop), bez dzwigni; tylko okres sygnalow 2025-02..2026-08 (ZBR porownywany w tym samym okresie)
Kwotowanie dwustronne: NIE mierzone (31 h historii ksiegi).
Warunek ustalony przed pomiarem (z dokumentu): przy wadze 80/20 calosc lepsza od samego ZBR w >= 2 z 3:
spadek salda, najgorsze 45 dni, zysk/zmiennosc (dzienny, x sqrt 365) — na OBU gieldach (sprawdzane po zestawieniu),
znak korelacji dziennej ten sam na B i G. Dodatkowo: korelacja z przedzialem 90% (bootstrap blokowy 45 dni), wynik
kandydata w 5% najgorszych dni ZBR, lata, i KONTROLA: ksiega losowych wejsc (te same monety, liczba, trzymanie) — czy
poprawa calosci bierze sie z sygnalu, czy z samego trzymania altow.
"""
import os, sys, time
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import swiat_u100 as U
z = U.z; KOSZT, TU = z.KOSZT, U.TU
WAGI = (1.0, 0.9, 0.8, 0.7, 0.5)


def main():
    Wd = U.zbuduj(); P, S, idx, n, fund, M, od = Wd["P"], Wd["S"], Wd["idx"], Wd["n"], Wd["fund"], Wd["M"], Wd["od"]
    c, h, l, v = S["c"], S["h"], S["l"], S["v"]; J = c.shape[1]
    ro_ = pd.DataFrame(h - l).rolling(14, min_periods=10).mean().to_numpy()
    rr = np.random.default_rng(21)

    # ---------- nogi ----------
    def nogi(nz, wej, H=None, tpsl=False):
        """wej: lista (t, j) posortowana po t; jedna pozycja na monete"""
        out, nast = [], {}
        for t, j in wej:
            t = int(t)
            if t < max(od, nast.get(j, -1)) or t + (H or 6) + 1 >= n: continue
            e0 = c[t, j]
            if not (np.isfinite(e0) and e0 > 0): continue
            if tpsl:
                ro = ro_[t, j]
                if not (np.isfinite(ro) and ro > 0): continue
                tp, sl = e0 + 1.5 * ro, e0 - 1.5 * ro; wy, kk = None, 6
                for k in range(1, 7):
                    if l[t + k, j] <= sl: wy, kk = sl, k; break
                    if h[t + k, j] >= tp: wy, kk = tp, k; break
                if wy is None: wy = c[t + 6, j]
                Hh = kk
            else:
                wy, Hh = c[t + H, j], H
            if not np.isfinite(wy): continue
            out.append(dict(sys=nz, j=j, t1=t + 1.0, wyj=t + 1.0 + Hh, r1=(wy / e0 - 1) * 100 - KOSZT - fund(j, t + 1, t + 1 + Hh),
                            w1=50.0, t2=None, ce1=e0, m1=0.0))
            nast[j] = t + Hh + 1
        for i, e in enumerate(out): e["i"] = i
        return out
    def z_maski(sy):
        tt, jj = np.nonzero(sy); o = np.argsort(tt, kind="stable"); return list(zip(tt[o], jj[o]))
    def losowe(L, nz, H=None, tpsl=False):
        ile = {}
        for e in L: ile[e["j"]] = ile.get(e["j"], 0) + 1
        wej = []
        for j, k in ile.items():
            ok = np.flatnonzero(M[:, j] & np.isfinite(c[:, j])); ok = ok[(ok >= od) & (ok < n - (H or 6) - 2)]
            if len(ok): wej += [(t, j) for t in rr.choice(ok, size=min(k * 3, len(ok)), replace=False)]
        wej.sort()
        # przytnij do tej samej liczby na monete
        out, cnt = [], {}
        for e in nogi(nz, wej, H, tpsl):
            if cnt.get(e["j"], 0) < ile[e["j"]]: out.append(e); cnt[e["j"]] = cnt.get(e["j"], 0) + 1
        for i, e in enumerate(out): e["i"] = i
        return out

    # ---------- cechy (jak nowe_cisza / nowe_dwa) ----------
    with np.errstate(invalid="ignore", divide="ignore"):
        mx = pd.DataFrame(c).rolling(168, min_periods=120).max().to_numpy()
        wiek = pd.DataFrame(l).rolling(168, min_periods=120).apply(lambda x: len(x) - 1 - np.nanargmin(x) if np.isfinite(x).any() else 0, raw=True).to_numpy()
        rg = pd.DataFrame((h - l) / c); r24 = rg.rolling(24, min_periods=20).mean().to_numpy(); r144 = rg.shift(24).rolling(144, min_periods=100).mean().to_numpy()
        dd = c / mx - 1
        V24 = pd.DataFrame(v).rolling(24, min_periods=20).sum(); vbaza = V24.shift(24).rolling(168, min_periods=120).mean().to_numpy(); V24 = V24.to_numpy()
        zm24 = np.full_like(c, np.nan); zm24[24:] = c[24:] / c[:-24] - 1
        hx = pd.DataFrame(h).shift(1).rolling(168, min_periods=150).max().to_numpy(); ln = pd.DataFrame(l).shift(1).rolling(168, min_periods=150).min().to_numpy()
        zak = (hx - ln) / c
        mi = S["mi"]; hossa = mi > pd.Series(mi).rolling(720, min_periods=600).mean().to_numpy()
        pc = np.where(M, S["pc"], np.nan)
        KAND = []
        for D in (0.20, 0.30):
            for k in (0.5, 0.7):
                for H in (72, 120): KAND.append((f"CPZ D{D:.0%} k{k} H{H}", "CPZ", (dd <= -D) & (wiek >= 24) & (r24 <= k * r144) & M, H, False))
        for V in (3, 5):
            for m in (0.03, 0.05):
                for H in (48, 120): KAND.append((f"WBR x{V} {m:.0%} H{H}", "WBR", (V24 >= V * vbaza) & (np.abs(zm24) <= m) & M, H, False))
        for R in (0.15, 0.25):
            for hs in (False, True):
                sy = (zak <= R) & (c > hx) & M
                if hs: sy = sy & hossa[:, None]
                for H in (72, 168): KAND.append((f"WPK {R:.0%}{' hossa' if hs else ''} H{H}", "WPK", sy, H, False))
        rk = pd.DataFrame(pc).rank(axis=1, ascending=False, method="first").to_numpy()
        for N in (1, 3):
            for H in (24, 72): KAND.append((f"OGN top{N} H{H}", "OGN", (rk <= N) & M, H, False))
    B = pd.read_parquet(os.path.join(TU, "sygnaly_LXCpERH_srednia.parquet")); ti = idx.get_indexer(pd.to_datetime(B._t)); Jm = {s: j for j, s in enumerate(S["kol"])}
    sy = np.zeros_like(M)
    for s, t in zip(B.symbol, ti):
        if s in Jm and t >= 0 and M[t, Jm[s]]: sy[t, Jm[s]] = True
    hy = np.flatnonzero(sy.any(axis=1)); okres_lvs = (int(hy.min()), int(hy.max()) + 7)
    KAND.append(("LVS hybryda long jak LIV", "LVS", sy, None, True))
    for nz in ("CPZ", "WBR", "WPK", "OGN", "LVS"): z.PRI[nz] = max(z.PRI.values()) + 1
    print(f"  cechy i sygnaly gotowe ({time.time() - Wd['t_']:.0f} s); okres LVS {idx[okres_lvs[0]]:%Y-%m-%d}..{idx[min(okres_lvs[1], n - 1)]:%Y-%m-%d}", flush=True)

    # ---------- ksiegi dzienne ----------
    w0 = U.graj(Wd, P, U.SYS4)
    def dzien(tx, d0, d1):
        s = tx.groupby((tx.pl.astype(float) // 24).astype(int)).pnl.sum()
        return s.reindex(range(d0, d1), fill_value=0.0).to_numpy() / 1000.0          # ulamek salda 1000
    def miary(r, d0):
        eq = np.cumsum(r); szczyt = np.maximum.accumulate(np.concatenate([[0], eq]))[1:]
        dd_ = (eq - szczyt).min() * 100
        w45 = min(r[i:i + 45].sum() for i in range(0, len(r) - 44, 45)) * 100 if len(r) >= 45 else 0.0
        sh = r.mean() / r.std() * np.sqrt(365) if r.std() > 0 else 0.0
        return r.mean() * 365 * 100, dd_, w45, sh
    def boot(a, b, nb=500):
        bl = 45; m = len(a) // bl; out = []
        for _ in range(nb):
            ix = np.concatenate([np.arange(s, s + bl) for s in rr.integers(0, len(a) - bl, m)])
            if a[ix].std() > 0 and b[ix].std() > 0: out.append(np.corrcoef(a[ix], b[ix])[0, 1])
        return np.percentile(out, [5, 95]) if out else (np.nan, np.nan)
    def ocena(rz, rkand):
        base = miary(rz, 0); kom = {wg: miary(wg * rz + (1 - wg) * rkand, 0) for wg in WAGI}
        b80 = kom[0.8]
        lep = int(b80[1] > base[1]) + int(b80[2] > base[2]) + int(b80[3] > base[3])
        return base, kom, lep
    print(f"\n  ZBR na swoim saldzie | {U.linia(w0)}", flush=True)
    for nzw, zr, sy, H, tpsl in KAND:
        L = nogi(zr, z_maski(sy), H, tpsl)
        if len(L) < 30: print(f"\n=== {nzw}: za malo wejsc ({len(L)})"); continue
        if zr == "LVS": d0, d1 = okres_lvs[0] // 24, min(okres_lvs[1], n) // 24
        else: d0, d1 = od // 24, n // 24
        wk = U.graj(Wd, L, [zr]); rz = dzien(w0["txdf"], d0, d1); rkd = dzien(wk["txdf"], d0, d1)
        base, kom, lep = ocena(rz, rkd)
        rho = np.corrcoef(rz, rkd)[0, 1]; ci = boot(rz, rkd)
        zle = rz <= np.percentile(rz, 5)
        r_k = miary(rkd, 0)
        Lk = losowe(L, zr, H, tpsl); wl = U.graj(Wd, Lk, [zr]); rl = dzien(wl["txdf"], d0, d1)
        _, koml, lepl = ocena(rz, rl)
        print(f"\n=== {nzw}: {len(L)} wejsc ({len(L) / (d1 - d0):.2f}/dzien), sr. {np.mean([e['r1'] for e in L]):+.2f}%/wej. | "
              f"KSIEGA SAMA: rocznie {r_k[0]:+.1f}%, spadek {r_k[1]:.1f}%, najg. 45 d {r_k[2]:+.1f}%, zysk/zmienn. {r_k[3]:.2f}")
        print(f"    korelacja dzienna z ZBR {rho:+.2f} (90%: {ci[0]:+.2f}..{ci[1]:+.2f}); w 5% najgorszych dni ZBR: ZBR sr. {rz[zle].mean() * 1000:+.1f}, "
              f"kandydat sr. {rkd[zle].mean() * 1000:+.1f} USDT/dzien")
        print("    waga ZBR/kand. | rocznie % | spadek % | najg. 45 d % | zysk/zmienn.")
        for wg, (a, b, cc, d) in kom.items():
            print(f"      {wg:.0%}/{1 - wg:.0%}      | {a:+7.1f} | {b:7.1f} | {cc:+7.1f} | {d:5.2f}")
        print(f"    80/20 lepsze od samego ZBR w {lep}/3 miar | KONTROLA losowa ksiega 80/20: rocznie {koml[0.8][0]:+.1f}, spadek {koml[0.8][1]:.1f}, "
              f"najg. 45 d {koml[0.8][2]:+.1f}, zysk/zmienn. {koml[0.8][3]:.2f} ({lepl}/3) | sygnal 80/20 lepszy od losowej: "
              f"zysk/zmienn. {'TAK' if kom[0.8][3] > koml[0.8][3] else 'nie'}", flush=True)
        yy = lambda r: pd.Series(r, index=idx[np.clip(np.arange(d0, d1) * 24, 0, n - 1)].year).groupby(level=0).sum() * 100
        a_, b_ = yy(rz), yy(0.8 * rz + 0.2 * rkd)
        print("    lata (sam ZBR -> 80/20, % salda): " + ", ".join(f"{y} {a_[y]:+.0f}->{b_[y]:+.0f}" for y in a_.index), flush=True)
    print(f"(czas {time.time() - Wd['t_']:.0f} s)")


if __name__ == "__main__":
    main()
