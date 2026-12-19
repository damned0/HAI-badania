#!/usr/bin/env python3
"""ZBR z WIERNYM SNP (2026-12-19, "Policz"). Dotad generator SNP (macd.py) = limit 2 rozstepy na KAZDEJ monecie co godzine,
bez warunkow — a zywy SNP (doktryna_atr, HAI-NT/SNP/.env) sklada zlecenie tylko gdy:
  szeroka wstega (BBW 20 > mediana 720 h) OBOWIAZKOWO + zmiecenie dolka 24 h (swiece n-2..n-4) OBOWIAZKOWO
  + >= 2 z 4: RSI14 < 40, cena pod chmura Kumo, Tenkan <= Kijun, z-score wolumenu 168 h > 1
  + ranga rozstepu% w przekroju >= 0,40; max 3 NOWE zlecenia na godzine (kolejnosc: najwiekszy rozstep%), jedno na monete,
  wazne 24 h; noga 2 na 3 rozstepach x2; 24 h od wypelnienia + do 24 h czekania na zero (jak dotad).
Definicje warunkow jak wfv_doktryny.py (odtworzone z silnika 12.10). Wolumen = obrot (wolumen x cena) — z-score prawie ten sam.
Reszta = zbr_ulepszenia (nowy short, portfel jednego salda, stala kolejnosc koszykow)."""
import os, time
src = open("zbr_ulepszenia.py").read()
exec(src.split('\npd.set_option("display.width", 260); pd.set_option("display.max_columns", 40)\nU0 =')[0])
T3 = time.time()
U0 = {"DEV": .25, "SNP": .25, "SHR": .30, "TRD": .20}
Cd, Hd, Ld, Vd = pd.DataFrame(c), pd.DataFrame(h), pd.DataFrame(l), pd.DataFrame(v)
sr20 = Cd.rolling(20).mean(); bbw = 4 * Cd.rolling(20).std() / sr20 * 100
SZER = (bbw > bbw.rolling(720, min_periods=240).median()).to_numpy()
tk = (Hd.rolling(9).max() + Ld.rolling(9).min()) / 2; kj = (Hd.rolling(26).max() + Ld.rolling(26).min()) / 2
kud = np.fmin(((tk + kj) / 2).shift(26).to_numpy(), ((Hd.rolling(52).max() + Ld.rolling(52).min()) / 2).shift(26).to_numpy())
d_ = Cd.diff(); rsi = (100 - 100 / (1 + d_.clip(lower=0).rolling(14).mean() / (-d_.clip(upper=0)).rolling(14).mean().replace(0, np.nan))).to_numpy()
vz = ((Vd - Vd.rolling(168).mean()) / Vd.rolling(168).std()).to_numpy()
mn24 = Ld.rolling(24).min().shift(1)
ZM = (((Ld < mn24) & (Cd > mn24)).astype(float).rolling(3, min_periods=1).max().shift(1).fillna(0) > 0).to_numpy()
with np.errstate(invalid="ignore"):
    POZ = (rsi < 40).astype(int) + (c < kud).astype(int) + (tk.to_numpy() <= kj.to_numpy()).astype(int) + (vz > 1.0).astype(int)
    RP = rp * 100
    PC = pd.DataFrame(np.where(UNI, RP, np.nan)).rank(axis=1, pct=True).to_numpy()
del Cd, Hd, Ld, Vd, sr20, bbw, tk, kj, d_, mn24
print(f"warunki SNP policzone ({time.time()-T3:.0f}s)", flush=True)


def snp_wierny(K=3, prog=0.40, min_war=2, zmiec=True, wstega=True):
    S = UNI & np.isfinite(c) & np.isfinite(roz) & (POZ >= min_war) & (PC >= prog)
    if zmiec: S &= ZM
    if wstega: S &= SZER
    wolna = np.zeros(m, np.int64); out = []; zloz = np.zeros(n, np.int32)
    for t in range(start, n - 130):
        kand = np.flatnonzero(S[t] & (wolna <= t))
        if not len(kand): continue
        kand = kand[np.argsort(-RP[t, kand])][:K]; zloz[t] = len(kand)
        for j in kand:
            c0 = c[t, j]; l1, l2, w2 = c0 - 2 * roz[t, j], c0 - 3 * roz[t, j], 2.0
            if l1 <= 0: wolna[j] = t + 25; continue
            traf = l[t + 1:t + 25, j] <= l1 * (1 - PENL / 100)
            if not traf.any(): wolna[j] = t + 25; continue
            f = t + 1 + int(np.argmax(traf))
            ex = min(f + 24, n - 1); ll = l[f:ex + 1, j]; cc = c[f:ex + 1, j]; ok = np.isfinite(cc)
            if not ok.all():
                q2 = int(np.argmin(ok)); ll, cc = ll[:q2], cc[:q2]
            if len(cc) == 0: wolna[j] = f + 1; continue
            d2 = np.flatnonzero(ll <= l2 * (1 - PENL / 100)) if l2 > 0 else []
            f2 = f + int(d2[0]) if len(d2) else -1
            ex = f + len(cc) - 1; wyj = cc[-1]
            sr_e = (l1 + w2 * l2) / (1 + w2) if f2 >= 0 else l1
            if wyj < sr_e:
                hh2 = h[ex + 1:ex + 25, j]; bk = np.flatnonzero(hh2 >= sr_e)
                if len(bk): ex = ex + 1 + int(bk[0]); wyj = sr_e
                else:
                    cz = c[ex + 1:ex + 25, j]; cz = cz[np.isfinite(cz)]
                    if len(cz): ex = ex + len(cz); wyj = cz[-1]
            r1 = (wyj / l1 - 1) * 100 - KOSZT - float(FRc[min(ex + 1, n), j] - FRc[f, j]) * 100
            r2 = ((wyj / l2 - 1) * 100 - KOSZT - float(FRc[min(ex + 1, n), j] - FRc[f2, j]) * 100) if f2 >= 0 else np.nan
            out.append(("SNP", j, f, f2, ex, l1, l2, w2, wyj, r1, r2)); wolna[j] = ex + 1
    P = pd.DataFrame(out, columns=["zr", "j", "f", "f2", "ex", "e1", "e2", "w2", "wyj", "r1", "r2"])
    P.attrs["zloz"] = zloz
    return P

pd.set_option("display.width", 260); pd.set_option("display.max_columns", 40)
SNP_PROSTY = TX["SNP"]
WAR = {"prosty (dotychczasowy test)": SNP_PROSTY}
for nm, kw in (("WIERNY (jak produkcja)", {}), ("wierny, 10 nowych/godz", {"K": 10}), ("wierny, bez limitu na godz", {"K": 999}),
               ("wierny, bez zmiecenia", {"zmiec": False}), ("wierny, min 1 z 4", {"min_war": 1}),
               ("wierny, bez progu rozstepu", {"prog": 0.0})):
    WAR[nm] = snp_wierny(**kw); print(f"  {nm}: {len(WAR[nm])} tx ({time.time()-T3:.0f}s)", flush=True)

print("\n=== 1) SAM SNP — transakcje (noga 1, po kosztach) ===")
R = []
for nm, P in WAR.items():
    r = P.r1.to_numpy(); rok = idx[P.f.to_numpy()].year
    z = P.attrs.get("zloz")
    R.append(dict(wariant=nm, tx=len(P), tx_dzien=round(len(P) / dni, 2), zlozen_dzien=(round(z[start:].sum() / dni, 1) if z is not None else "co h"),
                  WR=round(100 * (r > 0).mean(), 1), sr_proc=round(r.mean(), 3), mediana=round(np.median(r), 2),
                  dokladek_proc=round(100 * (P.f2 >= 0).mean(), 1),
                  **{f"sr{y}": round(r[rok == y].mean(), 2) for y in (2023, 2024, 2025, 2026)}))
print(pd.DataFrame(R).to_string(index=False))
P = WAR["WIERNY (jak produkcja)"]; mies = pd.Series(1, index=idx[P.f.to_numpy()]).resample("ME").sum()
print("WIERNY — transakcje dziennie, 2026:", {d.strftime('%Y-%m'): round(v_ / d.days_in_month, 2) for d, v_ in mies.items() if d.year == 2026})
z = P.attrs["zloz"]; zs = pd.Series(z, index=idx).resample("ME").sum()
print("WIERNY — zlozone zlecenia dziennie, 2026:", {d.strftime('%Y-%m'): round(v_ / d.days_in_month, 1) for d, v_ in zs.items() if d.year == 2026})
dzn = pd.Series(1, index=idx[P.f.to_numpy()]).resample("D").sum().reindex(pd.date_range(idx[start], idx[-1], freq="D"), fill_value=0)
print(f"WIERNY — dni bez zadnej transakcji: {100 * (dzn == 0).mean():.0f}%, mediana dnia {dzn.median():.0f}, "
      f"najwiecej {dzn.max()} ({dzn.idxmax():%Y-%m-%d}); okresy 16 dni z <= 3 tx: {100 * (dzn.rolling(16).sum() <= 3).mean():.0f}%")

print("\n=== 2) CALY ZBR (nowy short, 25/25/30/20) z danym SNP (z wycena otwartych) ===", flush=True)
R = []
for nm, P in WAR.items():
    TX["SNP"] = P; mm, W = licz(nm, U0, wycena=True); R.append(mm)
    W["rok"] = idx[W.ex.to_numpy()].year
    if nm.startswith("WIERNY"): WW = W
print(pd.DataFrame(R).drop(columns=["najg_mies"]).to_string(index=False))
print("\nWIERNY — wynik $ koszykow po latach:"); print(WW.pivot_table(index="zr", columns="rok", values="usd", aggfunc="sum").round(0).to_string())
print(WW.groupby("zr").usd.agg(["size", "sum", "mean"]).round(2).to_string())

TX["SNP"] = WAR["WIERNY (jak produkcja)"]
print("\n=== 3) PODZIAL przy WIERNYM SNP (z wycena otwartych) ===", flush=True)
AL2 = {"25/25/30/20 (obecny)": U0, "30/20/30/20": {"DEV": .30, "SNP": .20, "SHR": .30, "TRD": .20},
       "35/15/30/20": {"DEV": .35, "SNP": .15, "SHR": .30, "TRD": .20}, "40/10/30/20": {"DEV": .40, "SNP": .10, "SHR": .30, "TRD": .20},
       "50/0/30/20 (bez SNP)": {"DEV": .50, "SNP": 0.0, "SHR": .30, "TRD": .20}, "30/30/25/15": {"DEV": .30, "SNP": .30, "SHR": .25, "TRD": .15},
       "25/25/30/20 + SNP prosty": None}
R = []
for nm, u in AL2.items():
    if u is None:
        TX["SNP"] = SNP_PROSTY; mm, _ = licz(nm, U0, wycena=True); TX["SNP"] = WAR["WIERNY (jak produkcja)"]
    else:
        mm, _ = licz(nm, u, wycena=True)
    R.append(mm)
D3 = pd.DataFrame(R).drop(columns=["najg_mies"]); print(D3.to_string(index=False))

print("\n=== 4) ODPORNOSC (100 losowan bez 30% sygnalow; spadek z otwartymi z pierwszych 20) ===", flush=True)
top = [x for x in D3.sort_values("ocena", ascending=False).wariant if "prosty" not in x][:2]
R = []
for nm in dict.fromkeys(["25/25/30/20 (obecny)"] + top):
    u = AL2[nm]; rng = np.random.default_rng(19); L = []
    for i in range(100):
        mk = {k_: rng.random(len(v_)) >= 0.30 for k_, v_ in TX.items()}
        mm, _ = licz(nm, u, maska=mk, wycena=(i < 20)); L.append(mm)
    L = pd.DataFrame(L); ly = L[["r2023", "r2024", "r2025", "r2026"]].to_numpy()
    R.append(dict(wariant=nm, los_p5=round(np.percentile(L.rocznie_proc, 5), 1), los_med=round(L.rocznie_proc.median(), 1),
                  los_p95=round(np.percentile(L.rocznie_proc, 95), 1), spadek_med=round(L.spadek_z_otwartymi.iloc[:20].median(), 1),
                  spadek_najg=round(L.spadek_z_otwartymi.iloc[:20].min(), 1), r2025_med=round(L.r2025.median(), 1), lat_minus=f"{100 * (ly < 0).mean():.1f}%"))
    print(f"  {nm} ({time.time()-T3:.0f}s)", flush=True)
print(pd.DataFrame(R).to_string(index=False))

print("\n=== 5) CZEGO SPODZIEWAC SIE NA PAPIERZE (obecny ZBR z wiernym SNP, okna 21 dni) ===")
W, zamk, rowno = portfel2(U0, wycena=True)
Rr = pd.Series(rowno[start:], index=idx[start:]); okno = (Rr.shift(-21 * 24) / Rr - 1).dropna() * 100
print(f"  21 dni: p10 {np.percentile(okno, 10):.1f}% | p25 {np.percentile(okno, 25):.1f}% | mediana {np.median(okno):.1f}% | p75 "
      f"{np.percentile(okno, 75):.1f}% | p90 {np.percentile(okno, 90):.1f}%; na minusie {100 * (okno < 0).mean():.0f}%")
W.to_csv("zbr_snp_tx.csv", index=False)
print(f"\nkoniec ({time.time()-T3:.0f}s)")
