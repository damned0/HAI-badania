#!/usr/bin/env python3
"""CO DALEJ PO POMPIE (2026-12-12) — uzytkowniczka gra PIEVERSE (+59%/7 d). Wszystkie monety, podzial na duze / male wahania. Baza danych wspolna z knyfy.py:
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
# Zdarzenie: zamkniecie godziny t, zmiana 7 d (c[t]/c[t-168]-1) >= PROG; jedno zdarzenie na monete na 7 dni (pierwsza godzina).
# Wahania = rozstep 14 h / cena w chwili t (ta sama miara co HAI). Wszystko co dalej liczone od zamkniecia c[t] (przyszlosc tylko do pomiaru).
r7 = np.vstack([np.full((168, m), np.nan, np.float32), c[168:] / c[:-168] - 1])
with np.errstate(invalid="ignore", divide="ignore"):
    rp = roz / c
hi7 = pd.DataFrame(h).rolling(168, min_periods=168).max().to_numpy()          # szczyt z 7 dni (wlacznie z t)
WSZ = (wiek >= 720) & np.isfinite(c)
H = (24, 72, 168)
def zdarzenia(prog, maska):
    out = []
    for j in range(m):
        if j == jb: continue
        kand = np.flatnonzero((r7[:, j] >= prog) & maska[:, j])
        kand = kand[(kand >= start) & (kand < n - 170)]
        last = -10**9
        for t in kand:
            if t - last < 168: continue
            last = t; e = c[t, j]
            fut_c = c[t + 1:t + 169, j]; fut_h = h[t + 1:t + 169, j]; fut_l = l[t + 1:t + 169, j]
            if not np.isfinite(fut_c).all(): continue                         # moneta zdjeta w trakcie -> osobno policzone nizej
            rec = dict(j=j, t=t, rok=idx[t].year, r7=r7[t, j], wah=rp[t, j] * 100, pod_szczytem=(1 - e / hi7[t, j]) * 100)
            for hh in H: rec[f"po{hh}h"] = (fut_c[hh - 1] / e - 1) * 100
            rec["max_w_dol"] = (fut_l.min() / e - 1) * 100; rec["max_w_gore"] = (fut_h.max() / e - 1) * 100
            rec["nowy_szczyt"] = fut_h.max() > hi7[t, j]
            q = np.flatnonzero(fut_h > hi7[t, j]); rec["h_do_szczytu"] = q[0] + 1 if len(q) else np.nan
            out.append(rec)
    return pd.DataFrame(out)
def opis(D, nm):
    if len(D) < 15: return None
    w = dict(grupa=nm, zdarzen=len(D), monet=D.j.nunique())
    for hh in H:
        w[f"po{hh}h_med"] = round(D[f"po{hh}h"].median(), 1); w[f"po{hh}h_wzrost%"] = round(100 * (D[f"po{hh}h"] > 0).mean())
    w["nowy_szczyt_7d%"] = round(100 * D.nowy_szczyt.mean())
    for p_ in (10, 20, 30, 50): w[f"spadek>={p_}%"] = round(100 * (D.max_w_dol <= -p_).mean())
    w["max_dol_med"] = round(D.max_w_dol.median(), 1); w["max_gora_med"] = round(D.max_w_gore.median(), 1)
    w["short5%_trafia"] = round(100 * (D.max_w_dol <= -5).mean())
    return w
pd.set_option("display.width", 320); pd.set_option("display.max_columns", 40); pd.set_option("display.max_rows", 500)
# ======== 12.12 v2: SHORT PO POMPIE ========
# Wejscie: otwarcie nastepnej godziny po zdarzeniu (-0,1% poslizgu), cel -X%, max 7 dni, BEZ stopu, koszt 0,2%, funding wliczony (short dostaje dodatni).
# "pod kreska" = najwyzsza cena (przeciw shortowi) zanim cel zostal trafiony / do wyjscia.
pod_sz = (1 - c / hi7) * 100
def short_po(prog, maska, tp):
    out = []
    for j in range(m):
        if j == jb: continue
        kand = np.flatnonzero((r7[:, j] >= prog) & maska[:, j]); kand = kand[(kand >= start) & (kand < n - 170)]
        last = -10**9
        for t in kand:
            if t - last < 168: continue
            if not np.isfinite(o[t + 1, j]): continue
            last = t; e = o[t + 1, j] * 0.999; f = t + 1
            hh_, ll, cc = h[f:f + 168, j], l[f:f + 168, j], c[f:f + 168, j]; ok_ = np.isfinite(cc)
            zdj = not ok_.all()
            if zdj:
                q = int(np.argmin(ok_)); hh_, ll, cc = hh_[:q], ll[:q], cc[:q]
            if len(cc) == 0: continue
            hit = ll <= e * (1 - tp / 100)
            if hit.any():
                q = int(np.argmax(hit)); r = tp - KOSZT; ex = f + q; adv = (hh_[:q + 1].max() / e - 1) * 100; godz = q + 1
            else:
                ex = f + len(cc) - 1; r = (e / cc[-1] - 1) * 100 - KOSZT; adv = (hh_.max() / e - 1) * 100; godz = np.nan
                if zdj: r = (e / cc[-1] - 1) * 100 - KOSZT          # zdjeta z gieldy: rozliczenie po ostatniej cenie
            r += float(FRc[ex + 1, j] - FRc[f, j]) * 100
            out.append(dict(j=j, t=t, rok=idx[t].year, wah=rp[t, j] * 100, r=r, traf=hit.any(), adv=adv, godz=godz))
    return pd.DataFrame(out)
def opis_s(D, nm, tp):
    if len(D) < 15: return None
    r = D.r.to_numpy()
    return dict(grupa=nm, cel=f"-{tp}%", zdarzen=len(D), do_celu=round(100 * D.traf.mean()), na_plus=round(100 * (r > 0).mean()),
                sr=round(r.mean(), 2), med=round(np.median(r), 2), najg=round(r.min(), 1), gorsze_10proc=round(np.percentile(r, 10), 1),
                strata_gt20=round(100 * (r < -20).mean(), 1), strata_gt50=round(100 * (r < -50).mean(), 1),
                pod_kreska_med=round(D.adv.median(), 1), pod_kreska_9na10=round(D.adv.quantile(0.9), 1),
                godz_do_celu_med=round(D.godz.median(), 0), PF=round(r[r > 0].sum() / max(-r[r < 0].sum(), 1e-9), 2),
                **{f"sr{y}": round(D[D.rok == y].r.mean(), 1) if (D.rok == y).any() else np.nan for y in (2023, 2024, 2025, 2026)})
with np.errstate(invalid="ignore"):
    JAK_PIE = WSZ & (rp >= 0.10) & (pod_sz >= 3) & (pod_sz <= 12)
    JAK_PIE_MALE = WSZ & (rp < 0.10) & (pod_sz >= 3) & (pod_sz <= 12)
WS = []
for prog in (0.30, 0.50, 1.00):
    for tp in (5, 10, 20):
        Dw = short_po(prog, WSZ, tp)
        if len(Dw) < 15: continue
        mw = Dw.wah.median()
        Dp = short_po(prog, JAK_PIE, tp); Dm = short_po(prog, JAK_PIE_MALE, tp)
        for nm, D in (("WSZYSTKIE", Dw), (f"MALE wahania (<{mw:.0f}%)", Dw[Dw.wah < mw]), (f"DUZE wahania (>={mw:.0f}%)", Dw[Dw.wah >= mw]),
                      ("jak PIEVERSE (wah>=10%, 3-12% pod szczytem)", Dp), ("wah<10%, 3-12% pod szczytem", Dm)):
            x = opis_s(D, nm, tp) if len(D) else None
            if x: WS.append(dict(pompa=f"+{prog:.0%}", **x))
        print(f"pompa {prog:.0%} cel {tp} gotowe", flush=True)
S = pd.DataFrame(WS); S.to_csv("pompy_short.csv", index=False)
for p_ in S.pompa.unique():
    print(f"\n===== SHORT po pompie {p_} w 7 dni (wejscie od razu, max 7 dni, bez stopu) =====\n" + S[S.pompa == p_].drop(columns="pompa").to_string(index=False))
