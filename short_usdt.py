#!/usr/bin/env python3
"""ODPORNOSC FILTRA SHORT: pomin short gdy dominacja USDT spada (2026-12-12, po macd v2). Baza danych wspolna z knyfy.py:
Baza wspolna z short_rynek.py:
SYSTEM NA RYNEK SPADKOWY — SHORT WLACZANY STANEM RYNKU (2026-12-04). Pomiar 8 (short_pelne): short bez warunku zarabia
tylko w bessie altow 2025-26, w 2023-24 traci. Tu short gra TYLKO gdy rynek spada (bramka stanu rynku liczona z zamknietych
swiec), na pelnych danych z martwymi (906 perp Binance 2023-01..2026-10), x1, koszt 0,2%, funding wliczony.
Wejscia:  odb1/odb2 = sprzedaz podbicia: limit zamkniecie + 1,0/2,0 rozstepu 14 h, wazny 24 h, cena musi przebic o 1%;
          wybicie7d = zamkniecie ponizej najnizszej ceny 7 dni -> wejscie po otwarciu nastepnej godziny (+0,1% poslizgu).
Bramki rynku: brak | indeks altow < srednia 720 h | indeks 30 d <= -10% | >= 70% monet pod wlasna srednia 720 h |
          indeks < sr. 168 h i < sr. 720 h.  Moneta: wszystkie | najslabsze 30% (30 d wzgledem uniwersum).
Wyjscia: po 24/72/168 h, cel brak / -10% (bez stopow — pomiar 8: kazda ochrona pogarsza). Uniwersum top 200 obrotu 30 d.
Portfel: stala stawka 200 USDT (20% z 1000), max 5 naraz, bez procentu skladanego (czytelne % rocznie); kolejnosc wg czasu."""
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
jb = kol.index("BTCUSDT")
del obr
lo7 = Ll.rolling(168, min_periods=168).min().shift(1).to_numpy()
sma168 = C.rolling(168, min_periods=150).mean().to_numpy()
del C, Hh, Ll
# indeks altow: rowna waga, zwrot godzinowy po monetach z uniwersum (bez BTC)
U2 = UNI.copy(); U2[:, jb] = False
ch = np.vstack([np.full((1, m), np.nan), c[1:] / c[:-1] - 1]); ch[~U2] = np.nan; ch = np.clip(ch, -0.5, 1.0)
ind = np.cumprod(1 + np.nan_to_num(np.nanmean(ch, axis=1)))
I = pd.Series(ind); i720 = I.rolling(720).mean().to_numpy(); i168 = I.rolling(168).mean().to_numpy(); i30 = (I / I.shift(720) - 1).to_numpy()
pod = np.where(U2, c < sma720, np.nan); szer = np.nanmean(pod, axis=1)
BR = {"brak": np.ones(n, bool), "ind<sr720": ind < i720, "ind30d<=-10%": i30 <= -0.10, "70%monet_pod720": szer >= 0.70,
      "ind<sr168&720": (ind < i168) & (ind < i720)}
rs = np.where(U2, r30, np.nan); rsr = pd.DataFrame(rs).rank(axis=1, pct=True).to_numpy()
SLABA = rsr <= 0.30
start = idx.get_loc(pd.Timestamp("2023-01-01")); KOSZT, PEN = 0.2, 1.0
lat = (idx[-1] - idx[start]).days / 365.25
for nm_, b in BR.items(): print(f"bramka {nm_}: wlaczona {100*b[start:].mean():.0f}% czasu", flush=True)
print("indeks altow po latach:", {y: round((ind[idx.year == y][-1] / ind[idx.year == y][0] - 1) * 100) for y in (2023, 2024, 2025, 2026)}, flush=True)
import time
T0 = time.time(); rng = np.random.default_rng(12)
S_ = pd.read_csv("dominacja_stable.csv", parse_dates=["dzien"]).set_index("dzien")
def usdt_dom(opozn_dni=1):
    s = S_.copy(); s.index = s.index + pd.Timedelta(days=opozn_dni); s = s.reindex(idx, method="ffill")
    dni_ = ((idx - pd.Timestamp("2023-01-01")) / pd.Timedelta(days=1)).to_numpy(); dpol = (pd.Timestamp("2024-04-20") - pd.Timestamp("2023-01-01")).days
    btc_pod = 19_247_000 + np.where(dni_ < dpol, 900 * dni_, 900 * dpol + 450 * (dni_ - dpol))
    mian = c[:, jb] * btc_pod + c[:, kol.index("ETHUSDT")] * 120.5e6 + s.stable_usd.to_numpy()
    return s.usdt_usd.to_numpy() / mian
UD = usdt_dom(1); U_ = pd.Series(UD)
def spada(okno, prog=None, ud=None):
    u = U_ if ud is None else pd.Series(ud)
    with np.errstate(invalid="ignore"):
        if prog is None: return (u < u.rolling(okno).mean()).to_numpy()
        return ((u / u.shift(okno) - 1) <= prog).to_numpy()

BAZA_S = (c < lo7) & U2 & BR["ind<sr168&720"][:, None]
def short_sim(SIG, tp=5, HMAX=168):
    out = []
    for j in range(m):
        if j == jb: continue
        last = -1
        for t in np.flatnonzero(SIG[:, j]):
            if t <= last or t < start or t >= n - 30 or not np.isfinite(o[t + 1, j]): continue
            e, f = o[t + 1, j] * 0.999, t + 1
            ex = min(f + HMAX - 1, n - 1); ll, cc = l[f:ex + 1, j], c[f:ex + 1, j]; okk = np.isfinite(cc)
            if not okk.all():
                q = int(np.argmin(okk)); ll, cc = ll[:q], cc[:q]
            if len(cc) == 0: continue
            hit = ll <= e * (1 - tp / 100)
            if hit.any(): exx = f + int(np.argmax(hit)); r = tp - KOSZT
            else: exx = f + len(cc) - 1; r = (e / cc[-1] - 1) * 100 - KOSZT
            r += float(FRc[exx + 1, j] - FRc[f, j]) * 100
            out.append((t, f, exx, j, r)); last = exx
    P = pd.DataFrame(out, columns=["t", "f", "ex", "j", "r"])
    return P.assign(_l=np.random.default_rng(7).random(len(P))).sort_values(["f", "_l"]).reset_index(drop=True)
def port(P, stawka=200.0, maks=5):
    otw, wz, lata, ev = [], np.zeros(len(P), bool), {}, []
    for i, (f, ex, r) in enumerate(zip(P.f.to_numpy(), P.ex.to_numpy(), P.r.to_numpy())):
        otw = [x for x in otw if x > f]
        if len(otw) < maks:
            otw.append(ex); wz[i] = True; usd = stawka * r / 100; lata[idx[f].year] = lata.get(idx[f].year, 0) + usd; ev.append((ex, usd))
    ev.sort(); e0 = np.concatenate([[1000], 1000 + np.cumsum([x for _, x in ev])])
    Q = P[wz]
    return dict(tx=int(wz.sum()), WR=round(100 * (Q.r > 0).mean(), 1), zysk=round((e0[-1] - 1000) / lat), spadek=round((e0 / np.maximum.accumulate(e0) - 1).min() * 100, 1),
                **{f"p{y}": round(lata.get(y, 0)) for y in (2023, 2024, 2025, 2026)}, _Q=Q)
dni = (idx[-1] - idx[start]).days
def wiersz(nm, d): print(f"  {nm:48s} tx {d['tx']:5d} WR {d['WR']:5.1f} zysk/rok {d['zysk']:6d} spadek {d['spadek']:6.1f} lata {d['p2023']}/{d['p2024']}/{d['p2025']}/{d['p2026']}", flush=True)

for tp in (5, 10):
    print(f"\n######## CEL -{tp}% ########", flush=True)
    PB = short_sim(BAZA_S, tp); B = port(PB); wiersz("BAZA (jak dzis)", B)
    MF = spada(168); PF = short_sim(BAZA_S & ~MF[:, None], tp); F = port(PF); wiersz("FILTR: pomin gdy USDT.D < sr 168 h", F)
    print(f"  filtr wylaczony (short dozwolony) {100*np.nanmean(~MF[start:]):.0f}% czasu", flush=True)
    # 1) sasiedztwo parametrow
    print("\n 1) SASIEDZTWO PARAMETROW (czy dziala tylko jedna liczba?)", flush=True)
    for ok_ in (48, 72, 120, 240, 336, 504, 720): wiersz(f"pomin gdy USDT.D < sr {ok_} h", port(short_sim(BAZA_S & ~spada(ok_)[:, None], tp)))
    for ok_, pr in ((168, 0.0), (168, -0.01), (168, -0.02), (72, -0.01), (336, -0.02)):
        wiersz(f"pomin gdy USDT.D zmiana {ok_} h <= {pr:+.0%}", port(short_sim(BAZA_S & ~spada(ok_, pr)[:, None], tp)))
    # 2) opoznienie danych
    print("\n 2) OPOZNIENIE DANYCH o stablecoinach", flush=True)
    for od in (2, 3, 7):
        wiersz(f"dane opoznione {od} dni", port(short_sim(BAZA_S & ~spada(168, None, usdt_dom(od))[:, None], tp)))
    # 3) inne stawki / limity
    print("\n 3) INNA LICZBA POZYCJI NARAZ", flush=True)
    for mk in (3, 8, 12):
        wiersz(f"BAZA max {mk}", port(PB, maks=mk)); wiersz(f"FILTR max {mk}", port(PF, maks=mk))
    # 4) losowe pominiecie 30% sygnalow + wyzsze koszty (parami)
    print("\n 4) 200 x LOSOWO 30% SYGNALOW MNIEJ + KOSZTY", flush=True)
    for dk in (0.0, 0.1, 0.2):
        wb, wf = [], []
        for _ in range(200):
            kb = rng.random(len(PB)) > 0.3; kf = rng.random(len(PF)) > 0.3
            b = port(PB[kb].assign(r=PB.r[kb] - dk)); f_ = port(PF[kf].assign(r=PF.r[kf] - dk)); wb.append(b); wf.append(f_)
        zb = np.array([x["zysk"] for x in wb]); zf = np.array([x["zysk"] for x in wf])
        sb = np.array([x["spadek"] for x in wb]); sf = np.array([x["spadek"] for x in wf])
        minrok_f = np.array([min(x[f"p{y}"] for y in (2023, 2024, 2025, 2026)) for x in wf])
        print(f"  koszt +{dk:.1f}%: zysk/rok baza mediana {np.median(zb):.0f}, filtr {np.median(zf):.0f}; filtr lepszy w {100*(zf>zb).mean():.0f}% losowan; "
              f"spadek baza {np.median(sb):.1f} filtr {np.median(sf):.1f}; filtr: rok na minusie w {100*(minrok_f<0).mean():.0f}% losowan", flush=True)
    # 5) placebo: ta sama maska przesunieta w czasie o 60-600 dni (ta sama ilosc i 'blokowosc' wylaczen, ale bez zwiazku z rynkiem)
    print("\n 5) PLACEBO: maska przesunieta w czasie (100 razy)", flush=True)
    pz = []
    for _ in range(100):
        sh = int(rng.integers(60 * 24, 600 * 24)); Mp = np.roll(MF, sh)
        pz.append(port(short_sim(BAZA_S & ~Mp[:, None], tp))["zysk"])
    pz = np.array(pz)
    print(f"  placebo zysk/rok: mediana {np.median(pz):.0f}, 90% przedzial {np.percentile(pz,5):.0f}..{np.percentile(pz,95):.0f}; "
          f"prawdziwy filtr {F['zysk']} lepszy niz {100*(F['zysk']>pz).mean():.0f}% placebo; baza {B['zysk']}", flush=True)
    # 6) kwartaly
    print("\n 6) KWARTALY (zysk $ baza vs filtr)", flush=True)
    def kw(d):
        Q = d["_Q"]; k = pd.PeriodIndex(idx[Q.ex.to_numpy()], freq="Q"); return (Q.r * 2).groupby(k).sum()
    K = pd.DataFrame({"baza": kw(B), "filtr": kw(F)}).fillna(0).round(0)
    K["roznica"] = K.filtr - K.baza; print(K.to_string(), flush=True)
    print(f"  filtr lepszy w {(K.roznica>0).sum()} z {len(K)} kwartalow, gorszy w {(K.roznica<0).sum()}", flush=True)
    # 7) jakie shorty filtr wycina
    W = PB.merge(PF[["t", "j"]].assign(zost=1), on=["t", "j"], how="left"); wyc = W[W.zost.isna()]
    print(f"\n 7) WYCIETE shorty: {len(wyc)} z {len(PB)}; ich WR {100*(wyc.r>0).mean():.1f}%, srednio {wyc.r.mean():+.2f}%; "
          f"pozostale WR {100*(W[W.zost.notna()].r>0).mean():.1f}%, srednio {W[W.zost.notna()].r.mean():+.2f}%", flush=True)
print(f"\nstan TERAZ (ostatnia godzina danych 2026-10-31): USDT.D {'spada' if MF[-1] else 'nie spada'}")
print(f"czas {time.time()-T0:.0f}s")
