#!/usr/bin/env python3
"""FABRYKA DOKTRYN (2026-10-24, "Tak dawaj"). Hurtowe warianty limitu kupna na swiecach 1h, oceniane po WKLADZIE do ZBR, nie samodzielnie.
 Decyzja co 4 h (zamkniete swiece do t wlacznie), na kazdej monecie U100 bez otwartej pozycji tego wariantu: limit = kotwica x (1 - d).
 Wypelnienie: low swiecy t+k (k = 1..V) <= limit x (1 - 1%) (jak doktryny). Wyjscie: zamkniecie po H h. Koszt 0,0885% + funding. Noga 1, bez dokladki.
 Kotwice: VWAP 24 h, minimum wczorajszej doby UTC, minimum 24 h, minimum 7 d, dolne pasmo (srednia 48 h - 2 odch.), poziom okragly
   (zaokraglenie w dol do 2 cyfr znaczacych ceny x (1 - d)).
 d: 0 / 2 / 4 / 6% (okragly: 2 / 4 / 6 / 8%), V: 4 / 24 h, H: 12 / 24 / 48 h, warunek: brak / ranga rozstepu >= 0,7 / rynek 24 h <= -3%.
 NOWOSC: noga wariantu jest "nowa", jesli ZBR nie ma na tej monecie otwartej nogi ani wejscia w +-6 h.
 WYBOR wylacznie na 2023-2025: srednia nowych nog > 0,5%, kazdy rok 2023/24/25 na plus, >= 100 nowych nog; ranking = nowe nogi/dobe x srednia.
 TEST: top 8 dodane do ZBR jako zrodlo NOW (w1 = 50 jak FNL/ONE); WYNIK 2026 (I-IX) = proba nietknieta przez wybor. Kontrola: te same
   nogi wariantu przesuniete na losowa godzine tej samej monety w tym samym miesiacu, wejscie po zamknieciu (bez limitu).
"""
import os, sys, time, itertools
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import swiat_u100 as U
z = U.z
SYS4 = U.SYS4; KOSZT, HMS = z.KOSZT, z.HMS
EK = dict(ekstra=dict(E=40, m=0.25, usd=0.0))
TU = os.path.dirname(os.path.abspath(__file__))
OST = 0.01


def main():
    Wd = U.zbuduj(); P, S, idx, n, od, kol = Wd["P"], Wd["S"], Wd["idx"], Wd["n"], Wd["od"], Wd["kol"]
    c, h, l = S["c"], S["h"], S["l"]; v = S.get("v"); J = c.shape[1]; M = S["M"]; rr = np.random.default_rng(24)
    t0 = idx[0].value // 10 ** 6
    G = os.environ.get("GIELDA", "binance")
    F = pd.read_parquet(os.path.join(TU, "gb_funding.parquet")); F = F[(F.gielda == G) & F.sym.isin(kol)]
    Jm = {s: i for i, s in enumerate(kol)}
    FE = np.zeros((n + 1, J)); hh = ((F.ms.to_numpy() - t0) // HMS).astype(np.int64); ok = (hh >= 0) & (hh < n)
    np.add.at(FE, (hh[ok], F.sym[ok].map(Jm).to_numpy()), F.rate.to_numpy()[ok])
    FRc = np.vstack([np.zeros((1, J)), np.cumsum(FE[:n], axis=0)]) * 100
    rok = idx.year.to_numpy(); t26 = int(idx.searchsorted(pd.Timestamp("2026-01-01")))
    dni_tr = (t26 - od) / 24
    # ---------- kotwice (wartosc w t z zamknietych swiec do t)
    C = pd.DataFrame(c); Lw = pd.DataFrame(l)
    A = {}
    if v is not None:
        V_ = pd.DataFrame(v); A["vwap24"] = ((C * V_).rolling(24, min_periods=20).sum() / V_.rolling(24, min_periods=20).sum()).to_numpy()
    dzien = idx.normalize(); dl = Lw.groupby(dzien).min(); dl.index = dl.index + pd.Timedelta(days=1)   # minimum wczoraj, znane od 00 UTC
    A["min_wczoraj"] = dl.reindex(dzien).to_numpy()
    A["min24"] = Lw.rolling(24, min_periods=20).min().to_numpy()
    A["min7d"] = Lw.rolling(168, min_periods=150).min().to_numpy()
    A["pasmo48"] = (C.rolling(48, min_periods=40).mean() - 2 * C.rolling(48, min_periods=40).std()).to_numpy()
    A["okragly"] = c.copy(); A["okragly_los"] = c.copy()          # kontrola: ta sama procedura na cenie przemnozonej losowo (ten sam rozklad glebokosci, bez okraglosci)
    pc = S["pc"]; sp24 = S["sp24"]
    # ---------- zajetosc ZBR
    zaj = np.zeros((n + 2, J), dtype=bool); start = np.zeros((n + 2, J), dtype=bool)
    for e in P:
        a, b = int(e["t1"]), min(int(np.ceil(e["wyj"])), n); zaj[a:b + 1, e["j"]] = True
        start[max(a - 6, 0):min(a + 7, n), e["j"]] = True
    nowa_m = ~(zaj | start)
    T = np.arange(max(od, 200), n - 80, 4)                                   # chwile decyzji
    wyniki = []; NOGI = {}
    print(f"decyzji {len(T)}, monet {J}, ZBR nog {len(P)}; trening do {idx[t26 - 1]:%Y-%m-%d} ({dni_tr:.0f} dni)", flush=True)
    t_ = time.time()
    for an in A:
        for d in ((0.02, 0.04, 0.06, 0.08) if an.startswith("okragly") else (0.0, 0.02, 0.04, 0.06)):
            if an.startswith("okragly"):
                x = c[T] * (1 - d)
                u = np.exp(np.random.default_rng(int(d * 1000)).uniform(0, np.log(10), x.shape)) if an == "okragly_los" else 1.0
                xu = x * u; mag = 10 ** (np.floor(np.log10(np.where(xu > 0, xu, np.nan))) - 1); L0 = np.floor(xu / mag) * mag / u
            else:
                L0 = A[an][T] * (1 - d)
            L0 = np.where(M[T] & np.isfinite(L0) & (L0 > 0) & (L0 < c[T]), L0, np.nan)   # limit musi byc pod cena
            for V in (4, 24):
                tf = np.full(L0.shape, -1, dtype=np.int64)
                for k in range(V, 0, -1):                                       # pierwsze dotkniecie (od konca, nadpisuje)
                    hit = l[T + k] <= L0 * (1 - OST)
                    tf[hit] = (T + k)[:, None].repeat(J, 1)[hit]
                ti, jj = np.nonzero(tf >= 0)
                if not len(ti): continue
                for H in (12, 24, 48):
                    fill = tf[ti, jj]; ex = fill + H; okk = ex < n
                    ti_, jj_, fill_, ex_ = ti[okk], jj[okk], fill[okk], ex[okk]
                    lim = L0[ti_, jj_]
                    r = (c[ex_, jj_] / lim - 1) * 100 - KOSZT - (FRc[np.minimum(ex_ + 1, n), jj_] - FRc[fill_, jj_])
                    for war in ("brak", "ranga", "panika"):
                        w_ok = np.isfinite(r)
                        if war == "ranga": w_ok &= pc[T[ti_], jj_] >= 0.7
                        if war == "panika": w_ok &= sp24[np.minimum(T[ti_] + 1, n - 1)] <= -0.03
                        # jedna pozycja na monete: zachlannie po czasie decyzji
                        sel = []
                        for j in np.unique(jj_[w_ok]):
                            ii = np.nonzero(w_ok & (jj_ == j))[0]; ii = ii[np.argsort(T[ti_[ii]])]; wolne = -1
                            for i in ii:
                                if T[ti_[i]] >= wolne: sel.append(i); wolne = ex_[i] + 1
                        sel = np.array(sel, dtype=np.int64)
                        if len(sel) < 50: continue
                        rs, fs, js = r[sel], fill_[sel], jj_[sel]; nw = nowa_m[fs, js]; tr = fs < t26
                        lat = {y: rs[nw & (rok[fs] == y)] for y in (2023, 2024, 2025, 2026)}
                        rtr = rs[nw & tr]
                        nz = f"{an} d{d:.0%} V{V} H{H} {war}"
                        wyniki.append(dict(nz=nz, n=len(rs), nowe=float(nw.mean()), n_nowe_tr=len(rtr), sr_wsz_tr=rs[tr].mean() if tr.any() else np.nan,
                                           sr_nowe_tr=rtr.mean() if len(rtr) else np.nan, wr_nowe_tr=np.mean(rtr > 0) if len(rtr) else np.nan,
                                           **{f"r{y}": (lat[y].mean() if len(lat[y]) else np.nan) for y in lat},
                                           **{f"n{y}": len(lat[y]) for y in lat}))
                        NOGI[nz] = (js, fs, ex_[sel], lim[sel], rs)
        print(f"  kotwica {an} gotowa ({time.time() - t_:.0f} s, wariantow {len(wyniki)})", flush=True)
    W = pd.DataFrame(wyniki)
    W["dokl"] = W.n_nowe_tr / dni_tr * W.sr_nowe_tr
    pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
    print(f"\nWSZYSTKICH WARIANTOW: {len(W)}. Nowe nogi: sr. udzial {W.nowe.mean():.0%}")
    kwal = W[(W.sr_nowe_tr > 0.5) & (W.r2023 > 0) & (W.r2024 > 0) & (W.r2025 > 0) & (W.n_nowe_tr >= 100)].sort_values("dokl", ascending=False)
    print(f"KWALIFIKUJE SIE (trening): {len(kwal)} z {len(W)}")
    kol_ = ["nz", "n", "nowe", "n_nowe_tr", "sr_wsz_tr", "sr_nowe_tr", "wr_nowe_tr", "r2023", "r2024", "r2025", "r2026", "n2026", "dokl"]
    print(kwal[kol_].head(25).round(3).to_string(index=False))
    pa = W[W.nz.str.startswith("okragly ")].copy(); pa["los"] = pa.nz.str.replace("okragly ", "okragly_los ", regex=False)
    pa = pa.merge(W[["nz", "sr_nowe_tr", "r2026", "dokl", "n"]].rename(columns=lambda k: k + "_L"), left_on="los", right_on="nz_L")
    print("\nOKRAGLE vs FALSZYWE OKRAGLE (ta sama glebokosc): srednia nowych nog trening / 2026 / dokl / n")
    print(pa[["nz", "sr_nowe_tr", "sr_nowe_tr_L", "r2026", "r2026_L", "dokl", "dokl_L", "n", "n_L"]].round(3).to_string(index=False))
    kwal = kwal[~kwal.nz.str.startswith("okragly_los")]
    print("\nNAJLEPSZE 10 bez wymogu lat (dla orientacji):"); print(W.sort_values("dokl", ascending=False)[kol_].head(10).round(3).to_string(index=False))
    # ---------- portfel
    z.PRI["NOW"] = 7
    w0 = U.graj(Wd, P, SYS4, **EK)
    yy = lambda w: w["txdf"].groupby(idx[np.clip(w["txdf"].pl.astype(int), 0, n - 1)].year).pnl.sum()
    def wiersz(nz, w, kon=None):
        d_ = f" | KONTROLA losowe wejscie: rok {np.mean([k['cagr'] for k in kon]):+.1f}, 2026 {np.mean([(yy(k) - yy(w0)).get(2026, 0) for k in kon]):+.0f} USDT" if kon else ""
        dy = yy(w) - yy(w0)
        print(f"  {nz:<36} | {U.linia(w)} | vs C: rok {w['cagr'] - w0['cagr']:+5.1f} / WR {(w['tr'] - w0['tr']) * 100:+4.1f} / TxPD {w['txpd'] - w0['txpd']:+5.2f} / "
              f"spadek {w['dd_ch'] - w0['dd_ch']:+5.1f}{d_}\n      lata USDT vs C: " + ", ".join(f"{y} {v_:+.0f}" for y, v_ in dy.items())
              + f"   <<< 2026 (POZA WYBOREM) {dy.get(2026, 0):+.0f} USDT", flush=True)
    print(f"\n  wariant | {U.NAGL}\n  {'C = ZBR dzis':<36} | {U.linia(w0)}", flush=True)
    MID = (idx.year * 12 + idx.month).to_numpy(); MID = MID - MID.min()
    MS = {m: int(np.argmax(MID == m)) for m in np.unique(MID)}; ME = {m: int(len(MID) - 1 - np.argmax(MID[::-1] == m)) for m in np.unique(MID)}
    def nogi_now(nz, losowo=False):
        js, fs, exs, lims, rs = NOGI[nz]; out = []
        for j, f, e_, li, r in zip(js, fs, exs, lims, rs):
            if losowo:
                H = e_ - f; lo_, hi_ = MS[MID[f]], ME[MID[f]]
                f = int(rr.integers(max(lo_, od), max(min(hi_, n - H - 2), max(lo_, od) + 1))); e_ = f + H
                if e_ >= n or not (np.isfinite(c[f, j]) and np.isfinite(c[e_, j])): continue
                li = c[f, j]; r = (c[e_, j] / li - 1) * 100 - KOSZT - (FRc[min(e_ + 1, n), j] - FRc[f, j])
            lo = l[f + 1:e_ + 1, j]; lo = lo[np.isfinite(lo)]
            out.append(dict(sys="NOW", j=int(j), t1=f + 0.5, wyj=e_ + 1.0, r1=float(r), w1=50.0, t2=None, ce1=float(li),
                            m1=float(((lo.min() if len(lo) else li) / li - 1) * 100)))
        return out
    def razem(extra):
        Q = [dict(e) for e in P] + extra
        Q.sort(key=lambda e: e["t1"])
        for i, e in enumerate(Q): e["i"] = i
        return Q
    for nz in kwal.nz.head(8):
        w = U.graj(Wd, razem(nogi_now(nz)), SYS4 + ["NOW"], **EK)
        kon = [U.graj(Wd, razem(nogi_now(nz, True)), SYS4 + ["NOW"], **EK) for _ in range(2)]
        wiersz(nz, w, kon)
    if len(kwal) >= 3:
        Q = []
        for nz in kwal.nz.head(3): Q += [dict(e, sys="NOW") for e in nogi_now(nz)]
        wiersz("TOP 3 razem", U.graj(Wd, razem(Q), SYS4 + ["NOW"], **EK))
    W.to_csv(f"fabryka_{G}.csv", index=False)
    print(f"(czas {time.time() - Wd['t_']:.0f} s)")


if __name__ == "__main__":
    main()
