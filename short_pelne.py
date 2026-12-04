#!/usr/bin/env python3
"""SHORT NA PELNYCH DANYCH Z MARTWYMI MONETAMI + OCHRONA ZYSKU (2026-12-04).
Stare testy shortu (7x, ostatni 02.10) liczone na monetach, ktore przetrwaly — bez 155 zdjetych z gieldy, czyli bez
monet, na ktorych short zarabia najwiecej. Tu: 906 perp Binance 2023-01..2026-10 (release pelne-1h-20261130), w tym martwe.
Wejscie (lustro SNP): limit SHORT = zamkniecie + 2,0 x rozstep 14 h, wazny 24 h, wypelnienie gdy szczyt >= limit.
Na monete jedno zlecenie/pozycja naraz (po wypelnieniu moneta zajeta 24 h). Uniwersum: top 200 wg obrotu 30 d, wiek >= 30 d.
Wyjscia (x1, koszt 0,2%, funding wliczony — short dostaje dodatni funding):
  cel tp (0/2/3/5%) x ochrona: brak | stop 3/5/8% od wejscia | stop na zero po +1/2/3% | zero po +2% + stop 8% |
  stop za cena (od najnizszego punktu) 2/3/5%; max 24 h.
Ostroznie: stop sprawdzany juz w swiecy wypelnienia (szczyt), luka -> wyjscie po otwarciu, poslizg 0,3%;
ochrona zysku wlacza sie dopiero od swiecy PO tej, w ktorej zysk osiagnieto; swieca z celem i stopem = STOP.
Filtry sygnalu: wszystkie | moneta pod srednia 720 h | moneta 30 d <= -30% | BTC pod srednia 720 h | "wykupiona" (warunki
lustra 28.09) | wykupiona + pod srednia 720 h.  Kontrola znakow: LONG lustrzany (limit 2,0 pod cena, 24 h, bez stopu).
Portfel: stawka 20% salda, max 5 pozycji (jak SNP), kolejnosc wg czasu wypelnienia."""
import glob, json, os, sys
import numpy as np, pandas as pd

D = os.environ.get("PELNE", "pelne")
KOSZT, POSL, GLEB, WAZ, H = 0.2, 0.3, 2.0, 24, 24
PEN = float(os.environ.get("PEN", "1.0"))   # 04.12: cena musi przebic limit o PEN% (samo dotkniecie szczytem = falszywe wypelnienia)
sy = json.load(open(f"{D}/symbole.json")); MARTWE = set(sy["martwe"])
pliki = sorted(glob.glob(f"{D}/1h/*.parquet"))
idx = pd.date_range("2022-11-01", "2026-11-01", freq="h"); n = len(idx); t0 = idx[0].value // 10 ** 6
kol = [os.path.basename(f)[:-8] for f in pliki]; m = len(kol)
A = {k: np.full((n, m), np.nan, np.float32) for k in ("o", "h", "l", "c", "v")}
FR = np.zeros((n + 1, m), np.float32)
for j, f in enumerate(pliki):
    d = pd.read_parquet(f).drop_duplicates("timestamp").set_index("timestamp").reindex(idx)
    for k, s in (("o", "open"), ("h", "high"), ("l", "low"), ("c", "close")): A[k][:, j] = d[s].to_numpy()
    A["v"][:, j] = (d.volume * d.close).to_numpy()
    ff = f"{D}/funding/{kol[j]}.parquet"
    if os.path.exists(ff):
        F = pd.read_parquet(ff); hh = ((F.ms.to_numpy() - t0) // 3_600_000).astype(np.int64); ok = (hh >= 0) & (hh < n)
        np.add.at(FR[:, j], hh[ok], F.rate.to_numpy()[ok].astype(np.float32))
FRc = np.vstack([np.zeros((1, m), np.float32), np.cumsum(FR[:n], axis=0)])
o, h, l, c, v = A["o"], A["h"], A["l"], A["c"], A["v"]
print(f"monet {m} (martwych w danych {len(MARTWE & set(kol))}), godzin {n}", flush=True)

# cechy (wszystko z zamknietych swiec <= t)
C = pd.DataFrame(c); Hh = pd.DataFrame(h); Ll = pd.DataFrame(l)
roz = (Hh.rolling(14, min_periods=14).max() - Ll.rolling(14, min_periods=14).min()).to_numpy()
sma720 = C.rolling(720, min_periods=500).mean().to_numpy()
r30 = (C / C.shift(720) - 1).to_numpy()
obr = pd.DataFrame(v).rolling(720, min_periods=500).sum()
wiek = pd.DataFrame(np.isfinite(c)).cumsum().to_numpy()
rank = obr.rank(axis=1, ascending=False).to_numpy()
UNI = (rank <= 200) & (wiek >= 720) & np.isfinite(roz) & (roz > 0)
jb = kol.index("BTCUSDT"); btc_pod = c[:, jb] < sma720[:, jb]
# "wykupiona" jak lustro 28.09 (short_lustro.py)
sr = C.rolling(20).mean(); od = C.rolling(20).std(); bbw = 4 * od / sr
bmed = bbw.rolling(720, min_periods=240).median()
tk = (Hh.rolling(9).max() + Ll.rolling(9).min()) / 2; kj = (Hh.rolling(26).max() + Ll.rolling(26).min()) / 2
kug = np.fmax(((tk + kj) / 2).shift(26).to_numpy(), ((Hh.rolling(52).max() + Ll.rolling(52).min()) / 2).shift(26).to_numpy())
dd = C.diff(); zy = dd.clip(lower=0).rolling(14).mean(); st = (-dd.clip(upper=0)).rolling(14).mean()
rsi = (100 - 100 / (1 + zy / st.replace(0, np.nan))).to_numpy()
V = pd.DataFrame(v); vz = ((V - V.rolling(168).mean()) / V.rolling(168).std()).to_numpy()
mx24 = Hh.rolling(24).max().shift(1)
zmn = (((Hh > mx24) & (C < mx24)).astype(float).rolling(3, min_periods=1).max().shift(1).fillna(0) > 0).to_numpy()
poz4 = (rsi > 60).astype(int) + (c > kug).astype(int) + (tk >= kj).to_numpy().astype(int) + (vz > 1.0).astype(int)
WYK = (bbw > bmed).to_numpy() & (poz4 >= 2) & zmn
del C, Hh, Ll, sr, od, bbw, bmed, tk, kj, dd, zy, st, V, mx24, obr

start = idx.get_loc(pd.Timestamp("2023-01-01"))
OCH = [("brak", {}), ("stop3", dict(s=3)), ("stop5", dict(s=5)), ("stop8", dict(s=8)), ("zero@1", dict(be=1)),
       ("zero@2", dict(be=2)), ("zero@3", dict(be=3)), ("zero@2+stop8", dict(be=2, s=8)), ("za_cena2", dict(tr=2)),
       ("za_cena3", dict(tr=3)), ("za_cena5", dict(tr=5))]
WAR = [(tp, nm, kw) for tp in (0, 2, 3, 5) for nm, kw in OCH]

def wyjdz(e, f, j, kier):
    """e cena wejscia, f swieca wypelnienia; zwraca (wynik %[war], trafil_cel[war], dolek_przeciw, ex)."""
    ex = min(f + H, n - 1)
    sl = slice(f + 1, ex + 1)
    oo, hh, ll, cc = o[sl, j], h[sl, j], l[sl, j], c[sl, j]
    ok = np.isfinite(cc)
    if not ok.all():                      # moneta zdjeta w trakcie: wyjscie po ostatnim znanym zamknieciu
        k = int(np.argmin(ok)); oo, hh, ll, cc = oo[:k], hh[:k], ll[:k], cc[:k]
        if len(cc) == 0: return None
    zys = lambda p: (e / p - 1) * 100 if kier < 0 else (p / e - 1) * 100
    przeciw = (np.maximum(hh.max(), h[f, j]) / e - 1) * 100 if kier < 0 else (np.minimum(ll.min(), l[f, j]) / e - 1) * 100
    fund = float(FRc[min(f + len(cc) + 1, n), j] - FRc[f + 1, j]) * 100 * (1 if kier < 0 else -1)
    if kier > 0: return [zys(cc[-1]) - KOSZT + fund], [False], przeciw, f + len(cc)
    best = np.minimum.accumulate(ll)          # najnizszy punkt do swiecy k wlacznie
    K = len(cc); INF = 10 ** 9
    pierw = lambda b: int(np.argmax(b)) if b.any() else INF
    tr_baza = np.concatenate([[e], best[:-1]])
    R, T = [], []
    for tp, nm, kw in WAR:
        s, be, tr = kw.get("s"), kw.get("be"), kw.get("tr")
        if s and h[f, j] >= e * (1 + s / 100): R.append(-s - POSL - KOSZT + fund); T.append(False); continue
        lev = np.full(K, np.inf)
        if s: lev = np.minimum(lev, e * (1 + s / 100))
        if tr: lev = np.minimum(lev, tr_baza * (1 + tr / 100))
        if be:
            a = pierw(ll <= e * (1 - be / 100))
            if a < K - 1: lev[a + 1:] = np.minimum(lev[a + 1:], e * (1 - 0.003))
        ks = pierw(hh >= lev); kt = pierw(ll <= e * (1 - tp / 100)) if tp else INF
        if ks <= kt and ks < INF: r, traf = zys(max(lev[ks], oo[ks])) - POSL, False
        elif kt < INF: r, traf = float(tp), True
        else: r, traf = zys(cc[-1]), False
        R.append(r - KOSZT + fund); T.append(traf)
    return R, T, przeciw, f + len(cc)

def sygnaly(kier):
    out = []
    for j in range(m):
        if kol[j] in ("BTCUSDT",): continue
        t = start
        while t < n - WAZ - 2:
            if not UNI[t, j] or not np.isfinite(c[t, j]): t += 1; continue
            lim = c[t, j] + GLEB * roz[t, j] if kier < 0 else c[t, j] - GLEB * roz[t, j]
            if not lim > 0: t += 1; continue
            okno = h[t + 1:t + WAZ + 1, j] if kier < 0 else l[t + 1:t + WAZ + 1, j]
            traf = (okno >= lim * (1 + PEN / 100)) if kier < 0 else (okno <= lim * (1 - PEN / 100))
            if not traf.any(): t += WAZ; continue
            f = t + 1 + int(np.argmax(traf))
            w = wyjdz(lim, f, j, kier)
            if w is not None:
                R, T, prz, ex = w
                out.append(dict(t=t, f=f, ex=ex, j=j, sym=kol[j], martwa=kol[j] in MARTWE, rok=idx[f].year, R=R, T=T, prz=prz,
                                pod720=bool(c[t, j] < sma720[t, j]), r30m30=bool(r30[t, j] <= -0.3), btc_pod=bool(btc_pod[t]),
                                wyk=bool(WYK[t, j])))
            t = f + H
    return pd.DataFrame(out)

def portfel(P, r, stawka=0.20, maks=5):
    """P posortowane wg f; r wyniki %; zwraca (koniec salda, max spadek %, wzietych, {rok: % wzrostu salda w roku})."""
    sal, otw, wz, szczyt, mdd = 1000.0, [], 0, 1000.0, 0.0
    pocz, rok_ak, lata = {}, None, {}
    for f, ex, rr, rok in zip(P.f.to_numpy(), P.ex.to_numpy(), r, P.rok.to_numpy()):
        zost = []
        for (e2, kw, r2) in otw:
            if e2 <= f: sal += kw * r2 / 100
            else: zost.append((e2, kw, r2))
        otw = zost; szczyt = max(szczyt, sal); mdd = min(mdd, (sal / szczyt - 1) * 100)
        if rok != rok_ak:
            if rok_ak is not None: lata[rok_ak] = (sal / pocz[rok_ak] - 1) * 100
            pocz[rok] = sal; rok_ak = rok
        if len(otw) < maks and sal > 0: otw.append((ex, sal * stawka, rr)); wz += 1
    for (e2, kw, r2) in otw: sal += kw * r2 / 100
    if rok_ak is not None: lata[rok_ak] = (sal / pocz[rok_ak] - 1) * 100
    return sal, mdd, wz, lata

lat = (idx[-1] - idx[start]).days / 365.25
print(f"przebicie limitu {PEN}%", flush=True)
pd.set_option("display.width", 260); pd.set_option("display.max_rows", 600)

L_ = sygnaly(+1)
if len(L_):
    r = np.array([x[0] for x in L_.R])
    print(f"\n=== KONTROLA LONG lustrzany (bez filtrow, 24 h): {len(L_)} tx, WR {100*(r>0).mean():.1f}%, sr {r.mean():+.2f}%, "
          f"PF {r[r>0].sum()/-r[r<0].sum():.2f}", flush=True)
S_ = sygnaly(-1); S_ = S_.sort_values("f").reset_index(drop=True)
print(f"\nSHORT sygnalow: {len(S_)} (martwe monety: {S_.martwa.sum()})", flush=True)
RM = np.array(S_["R"].tolist()); TM = np.array(S_["T"].tolist())
FIL = {"wszystkie": np.ones(len(S_), bool), "pod720": S_.pod720.to_numpy(), "30d<=-30%": S_.r30m30.to_numpy(),
       "BTC_pod720": S_.btc_pod.to_numpy(), "wykupiona": S_.wyk.to_numpy(), "wyk+pod720": (S_.wyk & S_.pod720).to_numpy()}
wiersze = []
for fn, msk in FIL.items():
    P = S_[msk]
    if len(P) < 30: continue
    rk = P.rok.to_numpy()
    for i, (tp, nm, kw) in enumerate(WAR):
        r = RM[msk, i]; zy, st = r[r > 0].sum(), -r[r < 0].sum()
        sal, mdd, wz, lata = portfel(P, r)
        wiersze.append(dict(filtr=fn, cel=tp, ochrona=nm, tx=len(r), tyg=round(len(r) / lat / 52.18, 1),
                            WR=round(100 * (r > 0).mean(), 1), traf_cel=round(100 * TM[msk, i].mean(), 1) if tp else np.nan,
                            sr=round(r.mean(), 2), PF=round(zy / st, 2) if st else np.nan,
                            sr_zywe=round(r[~P.martwa.to_numpy()].mean(), 2), sr_martwe=round(r[P.martwa.to_numpy()].mean(), 2) if P.martwa.any() else np.nan,
                            **{f"WR{y}": round(100 * (r[rk == y] > 0).mean(), 0) for y in (2023, 2024, 2025, 2026)},
                            wziete=wz, rocznie=round(((sal / 1000) ** (1 / lat) - 1) * 100, 1) if sal > 0 else -100,
                            spadek=round(mdd, 1), **{f"p{y}": round(lata.get(y, np.nan), 0) for y in (2023, 2024, 2025, 2026)}))
R = pd.DataFrame(wiersze); R.to_csv(f"short_pelne_pen{PEN}.csv", index=False)
S_.drop(columns=["R", "T"]).assign(r_brak=RM[:, 0]).to_csv(f"short_pelne_tx_pen{PEN}.csv", index=False)
print("\n=== SHORT: wszystkie warianty ===\n" + R.to_string(index=False))
print("\n=== najlepsze 25 wg zysku rocznie (portfel 20%/max 5) ===\n" + R.nlargest(25, "rocznie").to_string(index=False))
print("\n=== najlepsze 25 wg PF (>= 1 tx/tydz) ===\n" + R[R.tyg >= 1].nlargest(25, "PF").to_string(index=False))
print("\nDolek przeciw pozycji (szczyt po wejsciu), short wszystkie: mediana %+.1f%%, 9/10 %+.1f%%, 99/100 %+.1f%%, max %+.1f%%" %
      (S_.prz.median(), S_.prz.quantile(.9), S_.prz.quantile(.99), S_.prz.max()))
