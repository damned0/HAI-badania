#!/usr/bin/env python3
"""CYKLICZNOSC W KRYPTO (2026-10-23, "jest ta cyklicznosc w krypto czy nie ma?").

Dwa pytania osobno, U100 na tamten dzien, 2023-01..2026-09:
 1) RYNEK: czy w indeksie rynku (rowna waga, 1h) sa cykle — widmo zwrotow i ZMIENNOSCI (|zwrot|) dla okresow 4-720 h,
    srednie wg godziny UTC, dnia tygodnia, dnia miesiaca, miesiaca; godziny fundingu (00/08/16 UTC), wygasanie opcji
    (ostatni piatek miesiaca 08:00 UTC; kwartalne), luka CME (weekend pt 21:00 - nd 22:00 UTC).
    Istotnosc: KONTROLA permutacyjna (tasowanie dni w obrebie miesiaca, 200x) + zgodnosc znaku w kazdym roku.
 2) NASZA PRZEWAGA: wynik nog ZBR (r1, %) wg tych samych cykli — czy wypelnienia w danej fazie sa lepsze (kontrola jw.).
Cykl 4-letni (halving) — NIE do zbadania na 3,7 roku danych.
"""
import os, sys, time
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import swiat_u100 as U
NP = 200


def main():
    Wd = U.zbuduj(); S, idx, n, od, P = Wd["S"], Wd["idx"], Wd["n"], Wd["od"], Wd["P"]
    rr = np.random.default_rng(5)
    lmi = np.log(S["mi"]); r = np.diff(lmi, prepend=lmi[0]); r[:od] = np.nan
    T = pd.DataFrame({"r": r * 100, "a": np.abs(r) * 100}, index=idx).iloc[od:]
    T["h"] = T.index.hour; T["dow"] = T.index.dayofweek; T["dom"] = T.index.day; T["mies"] = T.index.month; T["rok"] = T.index.year
    T["dz"] = T.index.normalize(); T["m"] = T.index.strftime("%Y-%m")
    # widmo
    print("\n### 1A. WIDMO (moc okresu wzgledem mediany sasiednich okresow; > 3 = wyrazny cykl)")
    for nz, x in (("zwrot", T.r.fillna(0).to_numpy()), ("zmiennosc |zwrot|", (T.a - T.a.mean()).fillna(0).to_numpy())):
        f = np.fft.rfftfreq(len(x), 1.0); pw = np.abs(np.fft.rfft(x)) ** 2
        out = []
        for per in (4, 6, 8, 12, 24, 48, 84, 168, 336, 720):
            k = int(round(len(x) / per)); sas = np.r_[pw[max(k - 40, 1):k - 3], pw[k + 4:k + 41]]
            out.append(f"{per} h: {pw[k - 1:k + 2].max() / np.median(sas):.1f}")
        print(f"  {nz}: " + ", ".join(out))
    # srednie wg fazy z kontrola permutacyjna (tasowanie DNI w obrebie miesiaca zachowuje porzadek godzin w dniu)
    def faza(kol, war, nz):
        g = T.groupby(kol)[war].mean()
        dni = T.dz.unique(); mapa = T.groupby("dz")["m"].first()
        rozrzut = g.max() - g.min(); los = []
        if kol in ("h",):
            for _ in range(NP):                                  # godzina: tasuj godziny w obrebie dnia
                sh = T.groupby("dz")[war].transform(lambda s: s.sample(frac=1, random_state=int(rr.integers(1e9))).to_numpy())
                los.append(sh.groupby(T[kol]).mean().pipe(lambda q: q.max() - q.min()))
        else:
            D_ = T.groupby("dz")[war].mean(); kd = T.groupby("dz")[kol].first(); md = mapa
            for _ in range(NP):
                perm = D_.groupby(md).transform(lambda s: s.sample(frac=1, random_state=int(rr.integers(1e9))).to_numpy())
                los.append(perm.groupby(kd).mean().pipe(lambda q: q.max() - q.min()))
        p = np.mean(np.array(los) >= rozrzut)
        lata = T.groupby(["rok", kol])[war].mean().unstack()
        zgod = (np.sign(lata.sub(lata.mean(axis=1), axis=0)) == np.sign(g - g.mean())).mean().round(2)
        naj = g.idxmax(); mn = g.idxmin()
        print(f"  {nz:<34} rozrzut {rozrzut:.4f} (p = {p:.3f}) | max {naj}: {g[naj]:+.4f}, min {mn}: {g[mn]:+.4f} | zgodnosc lat dla max/min: "
              f"{zgod.get(naj, np.nan):.2f}/{zgod.get(mn, np.nan):.2f}", flush=True)
    print("\n### 1B. FAZY RYNKU (zwrot i zmiennosc godzinowa indeksu, %)")
    for kol, nz in (("h", "godzina UTC"), ("dow", "dzien tygodnia (0 = pon)"), ("dom", "dzien miesiaca"), ("mies", "miesiac")):
        faza(kol, "r", f"zwrot / {nz}"); faza(kol, "a", f"zmiennosc / {nz}")
    # zdarzenia
    print("\n### 1C. ZDARZENIA (sr. zwrot rynku w oknie, %; kontrola = te same godziny dnia w losowe dni)")
    dts = T.index
    lp = pd.Series(dts).groupby([dts.year, dts.month]).apply(lambda s: s[s.dt.dayofweek == 4].dt.normalize().max())
    expiry = pd.to_datetime(lp.values) + pd.Timedelta(hours=8)
    kw = [e for e in expiry if e.month in (3, 6, 9, 12)]
    def okno(ts, przed, po):
        out = []
        for e in ts:
            a = T.index.searchsorted(e - pd.Timedelta(hours=przed)); b = T.index.searchsorted(e + pd.Timedelta(hours=po))
            if 0 < a < b <= len(T): out.append((T.r.iloc[a:b].sum(), T.a.iloc[a:b].mean()))
        return np.array(out)
    def kontrola(ts, przed, po):
        dd = T.dz.unique(); out = []
        for _ in range(NP):
            l = [pd.Timestamp(rr.choice(dd)) + pd.Timedelta(hours=e.hour) for e in ts]
            x = okno(l, przed, po)
            out.append(x[:, 0].mean() if len(x) else np.nan)
        return np.array(out)
    for nz, ts, pr, po in (("opcje miesieczne (pt 08 UTC) -24..+24 h", expiry, 24, 24), ("opcje kwartalne -24..+24 h", kw, 24, 24),
                           ("opcje miesieczne +0..+24 h", expiry, 0, 24)):
        x = okno(ts, pr, po); k = kontrola(ts, pr, po)
        print(f"  {nz:<42} n {len(x)} | zwrot {x[:, 0].mean():+.2f}% (kontrola {np.nanmean(k):+.2f}, p = {np.mean(np.abs(k - np.nanmean(k)) >= abs(x[:, 0].mean() - np.nanmean(k))):.2f}) | "
              f"zmiennosc {x[:, 1].mean():.3f} vs srednia {T.a.mean():.3f}", flush=True)
    we = T[(T.dow == 5) | (T.dow == 6) | ((T.dow == 4) & (T.h >= 21)) | ((T.dow == 6) & (T.h < 22))]
    pon = T[(T.dow == 0) & (T.h < 12)]
    print(f"  weekend CME (pt 21 - nd 22 UTC): sr. zwrot/h {we.r.mean():+.4f}, zmiennosc {we.a.mean():.3f}; pon. 00-12 UTC zwrot/h {pon.r.mean():+.4f}, zmiennosc {pon.a.mean():.3f}; "
          f"cala proba {T.r.mean():+.4f} / {T.a.mean():.3f}")
    fh = T[T.h.isin([0, 8, 16])]; nf = T[~T.h.isin([0, 8, 16])]
    print(f"  godziny fundingu 00/08/16 UTC: zwrot {fh.r.mean():+.4f} vs reszta {nf.r.mean():+.4f}; zmiennosc {fh.a.mean():.3f} vs {nf.a.mean():.3f}")
    # 2) nasza przewaga
    print("\n### 2. NASZE WEJSCIA (r1 nogi 1, %, wg chwili wypelnienia) — czy faza cyklu zmienia wynik")
    L = pd.DataFrame([dict(sys=e["sys"], r=e["r1"], t=idx[min(int(e["t1"]), n - 1)]) for e in P])
    L["h"] = L.t.dt.hour; L["dow"] = L.t.dt.dayofweek; L["dom"] = L.t.dt.day; L["mies"] = L.t.dt.month; L["rok"] = L.t.dt.year; L["m"] = L.t.dt.strftime("%Y-%m")
    ex_d = set(pd.DatetimeIndex(expiry).normalize())
    L["expiry"] = L.t.dt.normalize().isin(ex_d)
    for kol, nz in (("h", "godzina UTC"), ("dow", "dzien tygodnia"), ("dom", "dzien miesiaca"), ("mies", "miesiac"), ("expiry", "dzien wygasania opcji")):
        g = L.groupby(kol).r.agg(["mean", "size"]); rozrzut = g["mean"].max() - g["mean"].min()
        los = [L.assign(x=L.groupby("m").r.transform(lambda s: s.sample(frac=1, random_state=int(rr.integers(1e9))).to_numpy())).groupby(kol).x.mean().pipe(lambda q: q.max() - q.min()) for _ in range(NP)]
        p = np.mean(np.array(los) >= rozrzut)
        lata = L.groupby(["rok", kol]).r.mean().unstack(); naj, mn = g["mean"].idxmax(), g["mean"].idxmin()
        zg = (np.sign(lata[naj] - lata[mn]) > 0).mean()
        print(f"  {nz:<22} rozrzut {rozrzut:.2f} pkt (p = {p:.3f}) | najlepiej {naj} ({g.loc[naj, 'mean']:+.2f}%, n {g.loc[naj, 'size']}), najgorzej {mn} "
              f"({g.loc[mn, 'mean']:+.2f}%, n {g.loc[mn, 'size']}) | lata z ta sama kolejnoscia {zg:.0%}", flush=True)
    print(f"(czas {time.time() - Wd['t_']:.0f} s)")


if __name__ == "__main__":
    main()
