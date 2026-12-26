#!/usr/bin/env python3
"""KSIAZKA ZLECEN (2026-12-26, "Tak rusz GH"): czy popyt w arkuszu Binance (futures bookDepth, data.binance.vision, co ~30 s od 2023-01,
skumulowana glebokosc w pasach +-0,2/1/2/3/4/5% od ceny) w godzinie PRZED wypelnieniem zlecenia DEV mowi cos o wyniku.
Baza: wierny DEV siatka x1 + cel +30% (produkcja od 26.12), reszta ZBR = produkcja. Pobierane tylko dni potrzebne wejsciom
(dzien godziny f-25 i f-1). Cechy (ostatni zapis w godzinie f-1): B1/B5 popyt 1%/5% w $, A1/A5 podaz, IMB1/IMB5 = (B-A)/(B+A),
B5_24 = B5 / B5 sprzed 24 h, B5_WOL = B5 / obrot 24 h, IMB5_ZM = IMB5 - IMB5 sprzed 24 h. Kwintyle z 2023-24, sprawdzenie 2025-26,
regula 'pomin Q1 albo Q5' wybrana na 2023-24 + kontrola losowa (30x). Wyniki godzinowe zapisane: ksiazka_h.parquet."""
import os, time, io, zipfile, urllib.request, concurrent.futures as cf
s1 = open("zbr_wyjscie.py").read()
exec(s1.split("R = []; T0 = None")[0].split("import os, time\n", 1)[1])
T90 = time.time()
d0, P = wariant("BAZA: siatka x1 + cel +30%", TP=0.30); TX["DEV"] = P
print(f"baza: {d0['rocznie']}%/r spadek {d0['spadek']} (oczekiwane ~129,2 / -19,3), wejsc DEV {len(P)}", flush=True)
jj = P.j.to_numpy().astype(int); ff = P.f.to_numpy().astype(int); r = P.r1.to_numpy()
ti = pd.DatetimeIndex(idx)
potrz = set()
for j, f in zip(jj, ff):
    for g in (f - 25, f - 1):
        if g >= 0: potrz.add((kol[j], ti[g].strftime("%Y-%m-%d")))
potrz = sorted(potrz); print(f"plikow do pobrania: {len(potrz)}", flush=True)

def pobierz(a):
    s, d = a; url = f"https://data.binance.vision/data/futures/um/daily/bookDepth/{s}/{s}-bookDepth-{d}.zip"
    for prob in range(3):
        try:
            with urllib.request.urlopen(url, timeout=60) as u: b = u.read()
            z = zipfile.ZipFile(io.BytesIO(b)); x = pd.read_csv(z.open(z.namelist()[0]))
            x["timestamp"] = pd.to_datetime(x["timestamp"]); x["h"] = x["timestamp"].dt.floor("h")
            last = x.sort_values("timestamp").groupby(["h", "percentage"]).notional.last().unstack()
            last.columns = [f"p{c:+.1f}" for c in last.columns]; last["moneta"] = s
            return last.reset_index()
        except urllib.error.HTTPError as e:
            if e.code == 404: return None
        except Exception:
            time.sleep(2)
    return None
CZ = []; brak = 0
with cf.ThreadPoolExecutor(32) as ex:
    for i, x in enumerate(ex.map(pobierz, potrz)):
        if x is None: brak += 1
        else: CZ.append(x)
        if i % 1000 == 0: print(f"  {i}/{len(potrz)} brak {brak} ({time.time()-T90:.0f}s)", flush=True)
K = pd.concat(CZ, ignore_index=True); K.to_parquet("ksiazka_h.parquet")
print(f"pobrane {len(CZ)} plikow, brak {brak}, wierszy godzinowych {len(K)} ({time.time()-T90:.0f}s)", flush=True)
K = K.set_index(["moneta", "h"]).sort_index()

def wart(s, g, kolumna):
    try: return float(K.loc[(s, ti[g].floor("h")), kolumna])
    except Exception: return np.nan
C = {k: np.full(len(P), np.nan) for k in ("B1", "B5", "A1", "A5", "IMB1", "IMB5", "B5_24", "B5_WOL", "IMB5_ZM")}
for i, (j, f) in enumerate(zip(jj, ff)):
    s = kol[j]; g = f - 1
    b1, b5, a1, a5 = (wart(s, g, k) for k in ("p-1.0", "p-5.0", "p+1.0", "p+5.0"))
    b5p, a5p = wart(s, f - 25, "p-5.0"), wart(s, f - 25, "p+5.0")
    C["B1"][i], C["B5"][i], C["A1"][i], C["A5"][i] = b1, b5, a1, a5
    C["IMB1"][i] = (b1 - a1) / (b1 + a1) if b1 + a1 > 0 else np.nan
    C["IMB5"][i] = (b5 - a5) / (b5 + a5) if b5 + a5 > 0 else np.nan
    C["B5_24"][i] = b5 / b5p if b5p > 0 else np.nan
    C["IMB5_ZM"][i] = C["IMB5"][i] - ((b5p - a5p) / (b5p + a5p) if b5p + a5p > 0 else np.nan)
    if g >= 24:
        obr = float(np.nansum(v[g - 23:g + 1, j].astype(float) * c[g - 23:g + 1, j]))
        C["B5_WOL"][i] = b5 / obr if obr > 0 else np.nan
rk = pd.to_datetime(np.asarray(idx)[ff]).year.to_numpy(); ucz = rk <= 2024
print(f"wejsc z danymi arkusza: {np.isfinite(C['B5']).sum()} z {len(P)} (2023-24: {(np.isfinite(C['B5']) & ucz).sum()}, 2025-26: {(np.isfinite(C['B5']) & ~ucz).sum()})")

print("\n=== KWINTYLE (granice z 2023-24): n / sredni % / mediana % / trafnosc % / udzial r1>=30% — 2023-24 || 2025-26 ===")
GR = {}
for k, x in C.items():
    ok = np.isfinite(x) & ucz
    if ok.sum() < 100: print(f"{k}: za malo danych"); continue
    g = np.percentile(x[ok], [20, 40, 60, 80]); GR[k] = g; b = np.where(np.isfinite(x), np.searchsorted(g, x, side="right"), -1)
    print(f"\n{k} granice {[float(f'{q:.3g}') for q in g]}")
    for e in range(5):
        cz = []
        for mk in (ucz, ~ucz):
            vv = r[mk & (b == e)]
            cz.append(f"{len(vv):4d} {np.nanmean(vv) if len(vv) else np.nan:+6.2f} {np.nanmedian(vv) if len(vv) else np.nan:+6.2f} {(vv > 0).mean()*100 if len(vv) else np.nan:3.0f}% {(vv >= 30).mean()*100 if len(vv) else np.nan:4.1f}%")
        print(f"  Q{e+1} | {cz[0]} || {cz[1]}")
    vv = r[b < 0]; print(f"  brak | {len(vv):4d} {np.nanmean(vv) if len(vv) else np.nan:+6.2f}")

print("\n=== REGULA: pomin wejscia DEV z Q1 albo Q5 cechy (wybor na 2023-24), portfel ZBR ===", flush=True)
def port(w, mk_dev, kontr=0):
    mk = {k_: np.ones(len(v_), bool) for k_, v_ in TX.items()}; mk["DEV"] = mk_dev
    mm, W = licz3(w, UB, maska=mk, **POZ0); d = metryki(w, mm, W, P[mk_dev]); d["usun"] = int((~mk_dev).sum())
    if kontr:
        rng = np.random.default_rng(7); Kk = []
        for i in range(kontr):
            m2 = dict(mk); m2["DEV"] = rng.permutation(mk_dev); Kk.append(licz3("k", UB, maska=m2, **POZ0)[0]["rocznie_proc"])
        d.update(kontr_med=round(float(np.median(Kk)), 1), kontr_p95=round(float(np.percentile(Kk, 95)), 1), bije_los=f"{sum(d['rocznie'] > x_ for x_ in Kk)}/{kontr}")
    return d
R = [port("BAZA", np.ones(len(P), bool))]; KAND = []
for k, g in GR.items():
    x = C[k]
    for q, m_ in (("Q1", np.isfinite(x) & (x < g[0])), ("Q5", np.isfinite(x) & (x >= g[3]))):
        d = port(f"bez {k} {q}", ~m_); R.append(d); KAND.append((d["ucz"], f"bez {k} {q}", ~m_))
D_ = pd.DataFrame(R).sort_values("ucz", ascending=False)
print(D_[["wariant", "usun", "rocznie", "spadek", "WR", "PF", "r2023", "r2024", "r2025", "r2026", "ucz", "spr"]].to_string(index=False))
print("\n=== 3 NAJLEPSZE NA 2023-24: kontrola losowa ===")
R2 = [R[0]] + [port(w, m_, kontr=30) for _, w, m_ in sorted(KAND, key=lambda z: -z[0])[:3]]
print(pd.DataFrame(R2)[[c_ for c_ in ["wariant", "usun", "rocznie", "spadek", "r2025", "r2026", "ucz", "spr", "kontr_med", "kontr_p95", "bije_los"] if c_ in pd.DataFrame(R2)]].to_string(index=False))
pd.DataFrame({"czas": ti[ff], "moneta": [kol[j] for j in jj], "r1": r, **C}).to_csv("zbr_ksiazka_wejscia.csv", index=False)
print(f"czas {time.time()-T90:.0f}s")
