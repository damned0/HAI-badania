#!/usr/bin/env python3
"""OGON DEV (2026-12-26, "Po kolei" — kierunek 1): co poprzedza WIELKIE odbicia DEV i czy na nich DOKLADAC (wieksza stawka), zamiast obcinac.
Baza: wierny DEV jak na produkcji od 25.12 (sama siatka x1, dev_wierny(sygnal=False, sk=1.0)), reszta ZBR = produkcja.
Cechy znane przed wypelnieniem (swieca f-1 zamknieta): spadek monety 24 h / 72 h / 7 d, odleglosc od szczytu 30 d, wolumen 24 h vs mediana 7 d,
funding 72 h, BTC 24 h / 7 d, szerokosc krachu (udzial monet z UNI -10% w 24 h), ranga rozstepu, wiek monety w danych, godzina/dzien.
Duze = r1 >= 30%. Kwintyle (granice z 2023-24): udzial duzych, sredni i mediana wynik, 2023-24 || 2025-26.
DOKLADKA: stawka x2 (albo x3) gdy cecha w gornym/dolnym kwintylu; wybor na 2023-24, sprawdzenie 2025-26, kontrola: losowe x2 na tylu samo wejsciach (30x)."""
import os, time
s0 = open("zbr_dev_wierny.py").read()
exec(s0.split("uni_sr = ")[0].split("import os, time\n", 1)[1])
T50 = time.time()
P = dev_wierny(sygnal=False, sk=1.0); TX["DEV"] = P
jj = P.j.to_numpy().astype(int); ff = np.maximum(P.f.to_numpy().astype(int) - 1, 0); r = P.r1.to_numpy()
tt = pd.to_datetime(np.asarray(idx)[P.f.to_numpy().astype(int)]); rk = tt.year.to_numpy(); ucz = rk <= 2024
jb = kol.index("BTCUSDT")
with np.errstate(invalid="ignore", divide="ignore"):
    r24 = c[24:] / c[:-24] - 1
    okk = UNI[24:] & np.isfinite(r24)
    SZ = np.concatenate([np.full(24, np.nan), np.where(okk, r24 <= -0.10, False).sum(1) / np.maximum(okk.sum(1), 1)]); del r24, okk
pierwsza = np.array([int(np.argmax(np.isfinite(c[:, j]))) if np.isfinite(c[:, j]).any() else n for j in range(m)])
def zw(j, f, k):
    return c[f, j] / c[f - k, j] - 1 if f >= k and c[f - k, j] > 0 else np.nan
C = {nm: np.full(len(P), np.nan) for nm in ("SP24", "SP72", "SP7D", "OD_SZCZ30", "WOL24", "FUND72", "BTC24", "BTC7D", "SZEROKOSC", "RANGA", "WIEK_DNI", "GODZ", "DZIEN")}
for i, (j, f) in enumerate(zip(jj, ff)):
    if f < 721: continue
    C["SP24"][i] = zw(j, f, 24); C["SP72"][i] = zw(j, f, 72); C["SP7D"][i] = zw(j, f, 168)
    hi = np.nanmax(h[f - 719:f + 1, j]); C["OD_SZCZ30"][i] = c[f, j] / hi - 1 if hi > 0 else np.nan
    vv = v[f - 167:f + 1, j].astype(float); vd = np.nansum(vv[-24:]); md = np.nanmedian([np.nansum(vv[k:k + 24]) for k in range(0, 144, 24)])
    C["WOL24"][i] = vd / md if md > 0 else np.nan
    C["FUND72"][i] = float(FRc[f + 1, j] - FRc[f - 71, j]) * 100
    C["BTC24"][i] = zw(jb, f, 24); C["BTC7D"][i] = zw(jb, f, 168); C["SZEROKOSC"][i] = SZ[f]
    C["RANGA"][i] = PC[f, j]; C["WIEK_DNI"][i] = (f - pierwsza[j]) / 24
C["GODZ"] = tt.hour.to_numpy().astype(float); C["DZIEN"] = tt.dayofweek.to_numpy().astype(float)
C["DRUGA_NOGA"] = (P.f2.to_numpy() >= 0).astype(float)
print(f"DEV wierny (siatka x1): {len(P)} wejsc, duzych (r1>=30%) {(r >= 30).sum()} ({(r >= 30).mean()*100:.1f}%), cechy {time.time()-T50:.0f}s", flush=True)

print("\n=== 40 NAJWIEKSZYCH WEJSC DEV ===")
top = np.argsort(-np.where(np.isfinite(r), r, -1e9))[:40]
T = pd.DataFrame({"czas": tt[top].strftime("%Y-%m-%d %H"), "moneta": [kol[jj[i]] for i in top], "r1": r[top].round(1),
                  "druga": C["DRUGA_NOGA"][top].astype(int), **{k: np.round(C[k][top], 3) for k in ("SP24", "SP7D", "OD_SZCZ30", "WOL24", "FUND72", "BTC24", "BTC7D", "SZEROKOSC", "WIEK_DNI")}})
print(T.to_string(index=False))
print("\nmediany: duze vs reszta (2023-26)")
duz = r >= 30
for k in C:
    a, b = C[k][duz], C[k][~duz]
    print(f"  {k:10s} duze {np.nanmedian(a):+8.3f}   reszta {np.nanmedian(b):+8.3f}")

print("\n=== KWINTYLE (granice z 2023-24): n / udzial duzych % / sredni % / mediana % — 2023-24 || 2025-26 ===")
GR = {}
for k in C:
    if k in ("GODZ", "DZIEN", "DRUGA_NOGA"): continue
    x = C[k]; g = np.nanpercentile(x[ucz], [20, 40, 60, 80]); GR[k] = g
    b = np.where(np.isfinite(x), np.searchsorted(g, x, side="right"), -1)
    print(f"\n{k} granice {np.round(g, 3).tolist()}")
    for e in range(5):
        cz = []
        for mk in (ucz, ~ucz):
            vv = r[mk & (b == e)]
            cz.append(f"{len(vv):4d} {(vv >= 30).mean()*100 if len(vv) else np.nan:5.1f}% {np.nanmean(vv) if len(vv) else np.nan:+6.2f} {np.nanmedian(vv) if len(vv) else np.nan:+6.2f}")
        print(f"  Q{e+1} | {cz[0]} || {cz[1]}")
for k in ("DRUGA_NOGA",):
    for val in (0, 1):
        cz = [f"{(r[mk & (C[k] == val)] >= 30).mean()*100:5.1f}% {np.nanmean(r[mk & (C[k] == val)]):+6.2f} n {int((mk & (C[k] == val)).sum())}" for mk in (ucz, ~ucz)]
        print(f"{k}={val} | {cz[0]} || {cz[1]}")

print("\n=== DOKLADKA: stawka x2 na wejsciach w kwintylu Q1 albo Q5 cechy (wybor na 2023-24) ===", flush=True)
PEL = {k_: np.ones(len(v_), bool) for k_, v_ in TX.items()}
def port(w, sx):
    TX["DEV"] = P.assign(sx=sx); mm, W = licz3(w, UB, **POZ0); d = metryki(w, mm, W, P); TX["DEV"] = P; return d
B0 = port("BAZA siatka x1", np.ones(len(P))); R = [B0]; KAND = []
for k, g in GR.items():
    x = C[k]
    for q, mk in (("Q1", np.isfinite(x) & (x < g[0])), ("Q5", np.isfinite(x) & (x >= g[3]))):
        d = port(f"x2 gdy {k} {q}", np.where(mk, 2.0, 1.0)); d["dokl"] = int(mk.sum()); R.append(d); KAND.append((d["ucz"], k, q, mk))
    print(f"  {k} ({time.time()-T50:.0f}s)", flush=True)
mk = C["DRUGA_NOGA"] == 1   # tylko informacyjnie: druga noga znana dopiero po wypelnieniu (nie do uzycia jako warunek wejscia)
D_ = pd.DataFrame(R).sort_values("ucz", ascending=False)
print(D_[["wariant", "dokl", "rocznie", "spadek", "WR", "PF", "DEV_sr", "r2023", "r2024", "r2025", "r2026", "ucz", "spr"]].to_string(index=False), flush=True)

print("\n=== 4 NAJLEPSZE NA 2023-24: x2 i x3, kontrola losowa (30x) ===")
R2 = [B0]
for _, k, q, mk in sorted(KAND, key=lambda z: -z[0])[:4]:
    for mn in (2.0, 3.0):
        d = port(f"x{mn:.0f} gdy {k} {q}", np.where(mk, mn, 1.0)); d["dokl"] = int(mk.sum())
        if mn == 2.0:
            rng = np.random.default_rng(7); K = []
            for i in range(30):
                K.append(port("k", np.where(rng.permutation(mk), 2.0, 1.0))["rocznie"])
            d.update(kontr_med=round(float(np.median(K)), 1), kontr_p95=round(float(np.percentile(K, 95)), 1), bije_los=f"{sum(d['rocznie'] > x_ for x_ in K)}/30")
        R2.append(d); print(f"  {d['wariant']} ({time.time()-T50:.0f}s)", flush=True)
print(pd.DataFrame(R2)[[c_ for c_ in ["wariant", "dokl", "rocznie", "spadek", "WR", "PF", "r2023", "r2024", "r2025", "r2026", "ucz", "spr", "kontr_med", "kontr_p95", "bije_los"] if c_ in pd.DataFrame(R2)]].to_string(index=False))
pd.DataFrame({"czas": tt, "moneta": [kol[j] for j in jj], "r1": r, **C}).to_csv("zbr_ogon_wejscia.csv", index=False)
print(f"czas {time.time()-T50:.0f}s")
