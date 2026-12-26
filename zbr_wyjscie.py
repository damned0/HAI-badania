#!/usr/bin/env python3
"""WYJSCIE DEV (2026-12-26, "Po kolei" — kierunek 2): zysk ZBR siedzi w kilkunastu wielkich odbiciach DEV -> czy inne wyjscie lepsze niz
'trzymaj 60 h i zamknij'. Baza: wierny DEV jak na produkcji od 25.12 (sama siatka x1), reszta ZBR = produkcja.
Moneta jest zajeta do wyjscia (dluzsze trzymanie = mniej nowych wejsc na tej monecie) — liczone wiernie w dev_wierny.
Warianty: czas 24-240 h; kroczacy stop (po zysku >= AKT od 1. nogi stop TRL ponizej szczytu, max 168/240 h);
realizacja zysku TP; druga noga (drabina x2) wlaczona/wylaczona. Stop liczony od szczytu do POPRZEDNIEJ swiecy (bez zagladania)."""
import os, time
s0 = open("zbr_dev_wierny.py").read()
pre = s0.split("uni_sr = ")[0].split("import os, time\n", 1)[1]
pre = pre.replace("ex = min(f + HZD, n - 1);", "ex = min(f + WY['H'], n - 1);", 1)
pre = pre.replace("        if len(cc) == 0: return f\n", """        if len(cc) == 0: return f
        WYJ = None
        if WY['AKT'] or WY['TP']:
            hh_ = h[f:f + len(cc), j]; oo_ = o[f:f + len(cc), j]
            pk = np.fmax.accumulate(np.where(np.isfinite(hh_), hh_, 0)); pkp = np.concatenate([[0.0], pk[:-1]])
            traf = np.zeros(len(cc), bool); cena = np.full(len(cc), np.nan)
            if WY['AKT']:
                st = pkp * (1 - WY['TRL']); a = (pkp >= l1 * (1 + WY['AKT'])) & (ll <= st)
                a[0] = False; traf |= a; cena = np.where(a, np.fmin(st, np.where(np.isfinite(oo_), oo_, st)), cena)
            if WY['TP']:
                b = (hh_ >= l1 * (1 + WY['TP'])) & ~traf; traf |= b; cena = np.where(b & np.isnan(cena), l1 * (1 + WY['TP']), cena)
            if traf.any():
                q_ = int(np.argmax(traf)); WYJ = float(cena[q_]); ll, cc = ll[:q_ + 1], cc[:q_ + 1]
""", 1)
pre = pre.replace("ex = f + len(cc) - 1; wyj = cc[-1]", "ex = f + len(cc) - 1; wyj = cc[-1] if WYJ is None else WYJ", 1)
assert "WY['H']" in pre and "WYJ = None" in pre and "if WYJ is None else WYJ" in pre
WY = dict(H=60, AKT=0, TRL=0, TP=0)
exec(pre)
T60 = time.time()

def wariant(w, bez_drugiej=False, **kw):
    global WY
    WY = dict(H=60, AKT=0, TRL=0, TP=0); WY.update(kw)
    P = dev_wierny(sygnal=False, sk=1.0)
    if bez_drugiej: P = P.assign(w2=0.0)
    TX["DEV"] = P; mm, W = licz3(w, UB, **POZ0); d = metryki(w, mm, W, P)
    d["DEV_r1_sr"] = round(float(P.r1.mean()), 2); d["DEV_r2_sr"] = round(float(np.nanmean(P.r2)), 2)
    d["DEV_h_med"] = float(np.median(P.ex - P.f)); return d, P

R = []; T0 = None
for w, kw in [("BAZA 60 h", {}), ("czas 24 h", dict(H=24)), ("czas 48 h", dict(H=48)), ("czas 96 h", dict(H=96)), ("czas 120 h", dict(H=120)),
              ("czas 168 h", dict(H=168)), ("czas 240 h", dict(H=240)),
              ("TP +30%", dict(TP=0.30)), ("TP +50%", dict(TP=0.50)), ("TP +100%", dict(TP=1.00)), ("bez drugiej nogi (60 h)", dict(bez_drugiej=True))] + \
             [(f"kroczacy: po +{int(a*100)}% stop {int(t*100)}% od szczytu, max {H} h", dict(H=H, AKT=a, TRL=t))
              for H in (60, 168, 240) for a in (0.20, 0.30, 0.50) for t in (0.15, 0.25, 0.35)]:
    bd = kw.pop("bez_drugiej", False)
    d, P = wariant(w, bez_drugiej=bd, **kw); R.append(d)
    if w == "BAZA 60 h": T0 = P
    print(f"  {w}: {d['rocznie']}%/r spadek {d['spadek']} ({time.time()-T60:.0f}s)", flush=True)
D_ = pd.DataFrame(R)
kol_ = ["wariant", "DEV_wejsc", "DEV_h_med", "rocznie", "spadek", "WR", "PF", "DEV_WR", "DEV_r1_sr", "DEV_r2_sr", "r2023", "r2024", "r2025", "r2026", "ucz", "spr"]
print("\n=== WYJSCIA DEV (ZBR, reszta = produkcja) — posortowane wg 2023-24 ==="); print(D_.sort_values("ucz", ascending=False)[kol_].to_string(index=False), flush=True)

# druga noga: ile daje sama
P = T0; z2 = P.f2 >= 0
print(f"\ndruga noga: wypelniona w {z2.mean()*100:.0f}% wejsc; sr r2 {np.nanmean(P.r2):+.2f}%, sr r1 gdy druga wypelniona {P.r1[z2].mean():+.2f}%, gdy nie {P.r1[~z2].mean():+.2f}%")

# odpornosc i kontrola dla 3 najlepszych na 2023-24 (bez bazy)
top = D_[D_.wariant != "BAZA 60 h"].sort_values("ucz", ascending=False).head(3).wariant.tolist()
SPEC = {}
for w, kw in [(x, None) for x in top]: pass
print("\n=== ODPORNOSC (100 losowan bez 30% wejsc) — baza i 3 najlepsze ===")
def kw_z(w):
    import re
    if w.startswith("czas"): return dict(H=int(re.findall(r"\d+", w)[0]))
    if w.startswith("TP"): return dict(TP=int(re.findall(r"\d+", w)[0]) / 100)
    if w.startswith("bez drugiej"): return dict(bez_drugiej=True)
    a, t, H = re.findall(r"\d+", w); return dict(H=int(H), AKT=int(a) / 100, TRL=int(t) / 100)
R2 = []
for w in ["BAZA 60 h"] + top:
    kw = {} if w == "BAZA 60 h" else kw_z(w); bd = kw.pop("bez_drugiej", False)
    d, P = wariant(w, bez_drugiej=bd, **kw); d.update(odp(w)); R2.append(d); print(f"  {w} ({time.time()-T60:.0f}s)", flush=True)
print(pd.DataFrame(R2)[["wariant", "rocznie", "spadek", "r2025", "r2026", "ucz", "spr", "los_p5", "los_med", "spadek_med"]].to_string(index=False))
D_.to_csv("zbr_wyjscie.csv", index=False); print(f"czas {time.time()-T60:.0f}s")
