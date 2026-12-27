#!/usr/bin/env python3
"""FLASH2 (2026-12-27): odpornosc wdrozonego dokupienia przy naglym zjezdzie (prog 13,4%, x2): cena 5/10 min pozniej,
sasiedzi progu i stawki, 100 losowan, bez 10/30 najwiekszych, polrocza, najgorszy miesiac."""


import os, time, glob
s1 = open("zbr_wyjscie.py").read()
exec(s1.split("R = []; T0 = None")[0].split("import os, time\n", 1)[1])
T5 = time.time()
d0, P = wariant("BAZA", TP=0.30); TX["DEV"] = P; UBP = dict(UB); UBP["DEV"] = UB["DEV"] + 0.20
mm0, W0 = licz3("BAZA", UBP, **POZ0); B0 = metryki("BAZA", mm0, W0, P)
print(f"baza produkcja 26.12: {B0['rocznie']}%/r spadek {B0['spadek']} (oczekiwane ~176 / -24,7), wejsc DEV {len(P)}", flush=True)
jj = P.j.to_numpy().astype(int); ff = P.f.to_numpy().astype(int); l1 = P.e1.to_numpy(); r = P.r1.to_numpy()
ms_h = pd.DatetimeIndex(idx).as_unit("ms").asi8   # idx bywa w ms (pandas 2) — nie dzielic asi8 na slepo
NM = ["CK", "CK1", "CK2", "LW1h", "LW3h", "UW1h", "LW15_3h", "SP30m", "SP2h", "WOL1h", "DYST", "SW_PRZED", "LW_OST"]
C = {k: np.full(len(P), np.nan) for k in NM}; brak = 0; nie_znal = 0
pliki = {os.path.basename(p)[:-8]: p for p in glob.glob("m5b/*.parquet")}
for s in sorted(set(kol[j] for j in jj)):
    b = s[:-4] if s.endswith("USDT") else s
    if b not in pliki: brak += 1; continue
    d = pd.read_parquet(pliki[b]); M = d.ms.to_numpy().astype(np.int64); H = d.high.to_numpy(float); L = d.low.to_numpy(float)
    Cc = d.close.to_numpy(float); V = d.qvol.to_numpy(float); O = np.concatenate([[np.nan], Cc[:-1]])
    for i in np.flatnonzero(np.array([kol[j] == s for j in jj])):
        a = np.searchsorted(M, ms_h[ff[i]]); e = np.searchsorted(M, ms_h[ff[i]] + 3600_000)
        k = next((q for q in range(a, e) if L[q] <= l1[i]), None)
        if k is None or k < 300: nie_znal += 1; continue
        rng = H[k - 48:k] - L[k - 48:k]; atr = np.nanmean(rng)
        if not atr > 0: continue
        lw = (np.fmin(O, Cc) - L)[k - 36:k] / atr; uw = (H - np.fmax(O, Cc))[k - 12:k] / atr
        C["LW1h"][i] = np.nanmax(lw[-12:]); C["LW3h"][i] = np.nanmax(lw); C["UW1h"][i] = np.nanmax(uw); C["LW_OST"][i] = lw[-1]
        q15 = [(np.nanmax(H[x:x + 3]), np.nanmin(L[x:x + 3]), O[x], Cc[x + 2]) for x in range(k - 36, k, 3)]
        C["LW15_3h"][i] = np.nanmax([(min(o_, c_) - l_) for h_, l_, o_, c_ in q15]) / (3 * atr)
        C["SP30m"][i] = Cc[k - 1] / Cc[k - 7] - 1; C["SP2h"][i] = Cc[k - 1] / Cc[k - 25] - 1
        hs = [np.nansum(V[x:x + 12]) for x in range(k - 300, k - 12, 12)]; md = np.nanmedian(hs)
        C["WOL1h"][i] = np.nansum(V[k - 12:k]) / md if md > 0 else np.nan
        C["DYST"][i] = Cc[k - 1] / l1[i] - 1; C["CK"][i] = Cc[k]; C["CK1"][i] = Cc[k + 1] if k + 1 < len(Cc) else np.nan; C["CK2"][i] = Cc[k + 2] if k + 2 < len(Cc) else np.nan; C["SW_PRZED"][i] = (H[k - 1] - L[k - 1]) / atr
print(f"cechy: monet bez 5m {brak}, wejsc bez znalezionego wypelnienia w 5m {nie_znal}, z cechami {np.isfinite(C['LW1h']).sum()} z {len(P)} ({time.time()-T5:.0f}s)", flush=True)


x = C["DYST"]; ok = np.isfinite(x) & np.isfinite(C["CK"]) & np.isfinite(C["CK1"]) & np.isfinite(C["CK2"])
def re_po(ck): return np.where(ok, ((1 + (r + KOSZT) / 100) * l1 / np.where(ok, ck, 1) - 1) * 100 - KOSZT, np.nan)
RE = {"CK": re_po(C["CK"]), "+5 min": re_po(C["CK1"]), "+10 min": re_po(C["CK2"])}
def dodaj(mk, mn, re):
    Q = P.copy(); sx = np.where(mk, 1.0 + mn, 1.0)
    Q["r1"] = np.where(mk, (r + mn * np.nan_to_num(re)) / (1.0 + mn), r); Q["sx"] = sx; Q["w2"] = Q["w2"] / sx
    return Q
r_top = np.argsort(-np.where(np.isfinite(r), r, -1e9))
def licz(w, Pn, n_dok=0):
    TX["DEV"] = Pn; ub = UBP
    mm, W = licz3(w, ub, **POZ0); d = metryki(w, mm, W, Pn); d["dokup"] = n_dok
    for N in (10, 30):
        S = set(zip(Pn.j.to_numpy()[r_top[:N]], Pn.f.to_numpy()[r_top[:N]]))
        mk = {k_: np.ones(len(v_), bool) for k_, v_ in TX.items()}; mk["DEV"] = np.array([(a, b) not in S for a, b in zip(Pn.j, Pn.f)])
        m2, _ = licz3(w, ub, maska=mk, **POZ0); d[f"bez{N}"] = m2["rocznie_proc"]; d[f"bez{N}_sp"] = m2["spadek_z_otwartymi"]
    rng = np.random.default_rng(19); L_ = []
    for i in range(100):
        mk = {k_: rng.random(len(v_)) >= 0.30 for k_, v_ in TX.items()}
        L_.append(licz3(w, ub, maska=mk, wycena=(i < 20), **POZ0)[0])
    L_ = pd.DataFrame(L_); d.update(los_p5=round(np.percentile(L_.rocznie_proc, 5), 1), los_med=round(L_.rocznie_proc.median(), 1),
                                    los_spadek_med=round(L_.spadek_z_otwartymi.iloc[:20].median(), 1), los_lat_minus=int((L_[[f"r{y}" for y in LATA]] < 0).to_numpy().sum()))
    Wd = W[W.zr == "DEV"]; hp = pd.to_datetime(np.asarray(idx)[np.minimum(Wd.ex.to_numpy().astype(int), n - 1)])
    s_ = pd.Series(Wd.usd.to_numpy(), index=[f"{y}H{1 if mo <= 6 else 2}" for y, mo in zip(hp.year, hp.month)]).groupby(level=0).sum()
    d["DEV_usd_polrocza"] = " ".join(f"{k}:{v:+.0f}" for k, v in s_.items())
    zr_h = np.zeros(n + 2); np.add.at(zr_h, W.ex.to_numpy().astype(int) + 1, W.usd.to_numpy()); sal = START + np.cumsum(zr_h)[:n]
    ms = pd.Series(sal[start:], index=pd.DatetimeIndex(idx[start:n])).resample("ME").last(); mz = ms.pct_change().dropna() * 100
    d["mies_najgorszy"] = round(float(mz.min()), 1); d["mies_minus"] = int((mz < 0).sum()); d["mies"] = len(mz)
    TX["DEV"] = P; print(f"  {w} ({time.time()-T5:.0f}s)", flush=True); return d
for cena, re in RE.items():
    mk = ok & (x >= 0.134); print(f"dokupienie {cena}: n {mk.sum()} sredni {np.nanmean(re[mk]):+.2f}% WR {(re[mk] > 0).mean()*100:.0f}%")
R = [licz("BAZA (bez dokupienia)", P)]
mk = ok & (x >= 0.134)
R.append(licz("PRODUKCJA prog 13,4% x2 po zamknieciu 5m", dodaj(mk, 2.0, RE["CK"]), int(mk.sum())))
R.append(licz("  cena 5 min pozniej", dodaj(mk, 2.0, RE["+5 min"]), int(mk.sum())))
R.append(licz("  cena 10 min pozniej", dodaj(mk, 2.0, RE["+10 min"]), int(mk.sum())))
R.append(licz("  gorsza z (CK, +5, +10)", dodaj(mk, 2.0, np.fmin(np.fmin(RE["CK"], RE["+5 min"]), RE["+10 min"])), int(mk.sum())))
for pr in (0.10, 0.12, 0.16):
    m_ = ok & (x >= pr); R.append(licz(f"prog {pr:.0%} x2", dodaj(m_, 2.0, RE["CK"]), int(m_.sum())))
for mn in (1.5, 3.0):
    R.append(licz(f"prog 13,4% x{mn:g}", dodaj(mk, mn, RE["CK"]), int(mk.sum())))
D_ = pd.DataFrame(R)
print(D_[["wariant", "dokup", "rocznie", "spadek", "WR", "PF", "r2023", "r2024", "r2025", "r2026", "los_p5", "los_med", "los_spadek_med", "los_lat_minus", "bez10", "bez30", "bez30_sp", "mies_najgorszy", "mies_minus", "mies"]].to_string(index=False))
print(D_[["wariant", "DEV_usd_polrocza"]].to_string(index=False)); print(f"czas {time.time()-T5:.0f}s")
