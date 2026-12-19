#!/usr/bin/env python3
"""ZBR — ALOKACJA 30% SHORTA i POPRAWIONE SHORTY (2026-12-19, "Testuj"). Ciag dalszy zbr_calosc.py (te same dane,
generatory DEV/SNP/TREND i portfel jednego salda). PnL shorta DOKLADNY (1 - wyjscie/wejscie).
1) Siatka shortow: stop na monecie (brak/15/25%), cel (5/10%), czas (72/168 h), bramka (obecna / +indeks 30 d <= -10% /
   +moneta w 30% najslabszych z 30 d), zawsze z wyjsciem na odbiciu altow +12%. Kazdy wariant: same transakcje + sam short
   na saldzie 1000 (30%) + caly ZBR z tym shortem.
2) Przesuniecie 30% shorta: do longow / do trendu / pol na pol / gotowka / najlepszy short. Odpornosc 100 losowan dla czolowki."""
import os, time
src = open("zbr_calosc.py").read()
exec(src.split("\npd.set_option(")[0])
T1 = time.time()


def shorty2(odb=0.12, tp=5.0, HMAX=168, sl=None, bram="obecna"):
    G = BR["ind<sr168&720"].copy()
    if bram == "+ind30": G &= BR["ind30d<=-10%"]
    S = (c < lo7) & U2 & G[:, None]
    if bram == "+slaba": S &= SLABA
    out = []
    for j in range(m):
        if j == jb: continue
        last = -1
        for t in np.flatnonzero(S[:, j]):
            if t <= last or t < start or t >= n - 30 or not np.isfinite(o[t + 1, j]): continue
            e, f = o[t + 1, j] * 0.999, t + 1
            ex = min(f + HMAX - 1, n - 1); ll, hh, cc = l[f:ex + 1, j], h[f:ex + 1, j], c[f:ex + 1, j]; ok = np.isfinite(cc)
            if not ok.all():
                q = int(np.argmin(ok)); ll, hh, cc = ll[:q], hh[:q], cc[:q]
            if len(cc) == 0: continue
            BIG = 10 ** 9
            hit = np.flatnonzero(ll <= e * (1 - tp / 100)); k_tp = int(hit[0]) if len(hit) else BIG
            k_sl = BIG
            if sl:
                hs = np.flatnonzero(hh >= e * (1 + sl / 100)); k_sl = int(hs[0]) if len(hs) else BIG
            k_od = BIG
            if odb:
                seg = ind[f:f + len(cc)]; lo_ = np.minimum.accumulate(np.concatenate([[ind[t]], seg]))[1:]
                s_ = np.flatnonzero(seg >= lo_ * (1 + odb))
                if len(s_) and f + int(s_[0]) + 1 < n and np.isfinite(o[f + int(s_[0]) + 1, j]): k_od = int(s_[0]) + 1
            k = min(k_tp, k_sl, k_od)
            if k_sl < BIG and k_sl <= k_tp and k_sl <= k_od - 1:       # stop (w tej samej godzinie co cel = zakladamy gorzej)
                exx = f + k_sl; st = e * (1 + sl / 100)
                wyj = max(st, o[exx, j]) * 1.001 if k_sl > 0 and np.isfinite(o[exx, j]) else st * 1.001; pow_ = "stop"
            elif k_tp < BIG and k_tp < k_od:
                exx = f + k_tp; wyj = e * (1 - tp / 100); pow_ = "cel"
            elif k_od < len(cc):
                exx = f + k_od; wyj = o[exx, j]; pow_ = "odbicie"
            else:
                exx = f + len(cc) - 1; wyj = cc[-1]; pow_ = "czas"
            r = (1 - wyj / e) * 100 - KOSZT + float(FRc[exx + 1, j] - FRc[f, j]) * 100
            out.append(("SHR", j, f, -1, exx, e, np.nan, 0.0, wyj, r, np.nan, pow_)); last = exx
    return pd.DataFrame(out, columns=["zr", "j", "f", "f2", "ex", "e1", "e2", "w2", "wyj", "r1", "r2", "powod"])


UDZ0 = dict(UDZ)
def uruchom(udz, zrodla, sk, maska=None, wycena=True, nazwa=""):
    global UDZ
    UDZ.clear(); UDZ.update(udz)
    W, zamk, rowno = portfel(zrodla, sk, maska=maska, wycena=wycena)
    mm, W = miary(W, zamk, rowno, nazwa)
    UDZ.clear(); UDZ.update(UDZ0)
    return mm, W

pd.set_option("display.width", 260); pd.set_option("display.max_columns", 40)
print("\n=== 1) SIATKA SHORTOW (PnL dokladny; zawsze z wyjsciem na odbiciu +12%) ===", flush=True)
rows = []
for bram in ("obecna", "+ind30", "+slaba"):
    for sl in (None, 15, 25):
        for tp in (5.0, 10.0):
            for H in (72, 168):
                k = f"S_{bram}_sl{sl or 0}_tp{tp:.0f}_h{H}"
                TX[k] = P = shorty2(0.12, tp, H, sl, bram)
                if len(P) < 30: continue
                r = P.r1.to_numpy(); P["rok"] = idx[P.ex.to_numpy()].year
                lata = P.groupby("rok").r1.mean().round(2).to_dict()
                m1, _ = uruchom(UDZ0, {"SHR"}, k, wycena=False)
                m2, _ = uruchom(UDZ0, {"DEV", "SNP", "SHR", "TRD"}, k, wycena=False)
                rows.append(dict(wariant=k, tx=len(P), WR=round(100 * (r > 0).mean(), 1), sr_proc=round(r.mean(), 3),
                                 p1=round(np.percentile(r, 1), 1), najg=round(r.min(), 1),
                                 **{f"sr{y}": lata.get(y, np.nan) for y in (2023, 2024, 2025, 2026)},
                                 sam_rocznie=m1["rocznie_proc"], sam_spadek=m1["spadek_zamk"],
                                 ZBR_rocznie=m2["rocznie_proc"], ZBR_spadek=m2["spadek_zamk"], ZBR_r2025=m2["r2025"]))
                print(f"  {k}: tx {len(P)} sr {r.mean():.3f}% | sam {m1['rocznie_proc']}% | ZBR {m2['rocznie_proc']}% "
                      f"({time.time()-T1:.0f}s)", flush=True)
S1 = pd.DataFrame(rows).sort_values("sam_rocznie", ascending=False)
print(S1.to_string(index=False))
print("\nwyniki poprzedniej wersji (obecny short, ta sama siatka bram=obecna sl0 tp5 h168) do kontroli zgodnosci z zbr_calosc:",
      S1[S1.wariant == "S_obecna_sl0_tp5_h168"][["tx", "sr_proc", "sam_rocznie", "ZBR_rocznie"]].to_dict("records"))
best = S1.iloc[0].wariant
print("najlepszy short (sam na saldzie):", best, "| powody wyjscia:", TX[best].powod.value_counts().to_dict())

print("\n=== 2) PRZESUNIECIE 30% SHORTA (saldo 1000, x1, z wycena otwartych) ===", flush=True)
AL = [("A) obecny 25/25/30S/20T", {"DEV": .25, "SNP": .25, "SHR": .30, "TRD": .20}, {"DEV", "SNP", "SHR", "TRD"}, "SHR12"),
      ("C) longi 25/25, trend 20, 30 gotowka", {"DEV": .25, "SNP": .25, "SHR": .30, "TRD": .20}, {"DEV", "SNP", "TRD"}, "SHR12"),
      ("G) longi 40/40, trend 20", {"DEV": .40, "SNP": .40, "SHR": 0, "TRD": .20}, {"DEV", "SNP", "TRD"}, "SHR12"),
      ("H) longi 25/25, trend 50", {"DEV": .25, "SNP": .25, "SHR": 0, "TRD": .50}, {"DEV", "SNP", "TRD"}, "SHR12"),
      ("I) longi 32,5/32,5, trend 35", {"DEV": .325, "SNP": .325, "SHR": 0, "TRD": .35}, {"DEV", "SNP", "TRD"}, "SHR12"),
      ("J) DEV 45, SNP 25, trend 30", {"DEV": .45, "SNP": .25, "SHR": 0, "TRD": .30}, {"DEV", "SNP", "TRD"}, "SHR12"),
      ("K) DEV 40, SNP 30, trend 30", {"DEV": .40, "SNP": .30, "SHR": 0, "TRD": .30}, {"DEV", "SNP", "TRD"}, "SHR12"),
      ("L) obecne udzialy, najlepszy short", {"DEV": .25, "SNP": .25, "SHR": .30, "TRD": .20}, {"DEV", "SNP", "SHR", "TRD"}, best),
      ("M) longi 32,5/32,5, najl. short 15, trend 20", {"DEV": .325, "SNP": .325, "SHR": .15, "TRD": .20}, {"DEV", "SNP", "SHR", "TRD"}, best)]
rows, WS = [], {}
for nm, u, zr, sk in AL:
    mm, W = uruchom(u, zr, sk, nazwa=nm); rows.append(mm); WS[nm] = W
    print(f"  {nm}: rocznie {mm['rocznie_proc']}% spadek {mm['spadek_z_otwartymi']}% ({time.time()-T1:.0f}s)", flush=True)
A2 = pd.DataFrame(rows); print(A2.to_string(index=False))
for nm in ("G) longi 40/40, trend 20", "I) longi 32,5/32,5, trend 35"):
    W = WS[nm]; W["rok"] = idx[W.ex.to_numpy()].year
    print(f"\n{nm} — wynik $ koszykow po latach:"); print(W.pivot_table(index="zr", columns="rok", values="usd", aggfunc="sum").round(0).to_string())

print("\n=== 3) ODPORNOSC: 100 losowan bez 30% sygnalow (A i 3 najlepsze wg rocznie/|spadek|) ===", flush=True)
A2["ocena"] = A2.rocznie_proc / A2.spadek_z_otwartymi.abs()
top = ["A) obecny 25/25/30S/20T"] + [x for x in A2.sort_values("ocena", ascending=False).wariant if not x.startswith("A)")][:3]
spec = {nm: (u, zr, sk) for nm, u, zr, sk in AL}
for nm in top:
    u, zr, sk = spec[nm]; rng = np.random.default_rng(19); L = []
    for i in range(100):
        mk = {k_: rng.random(len(v_)) >= 0.30 for k_, v_ in TX.items()}
        mm, _ = uruchom(u, zr, sk, maska=mk, wycena=(i < 20)); L.append(mm)
    L = pd.DataFrame(L); ly = L[["r2023", "r2024", "r2025", "r2026"]].to_numpy()
    print(f"  {nm}: rocznie p5 {np.percentile(L.rocznie_proc, 5):.1f} / mediana {L.rocznie_proc.median():.1f} / p95 "
          f"{np.percentile(L.rocznie_proc, 95):.1f} | spadek z otwartymi mediana {L.spadek_z_otwartymi.iloc[:20].median():.1f} "
          f"(najgorszy {L.spadek_z_otwartymi.iloc[:20].min():.1f}) | r2025 mediana {L.r2025.median():.1f} | lat na minusie "
          f"{100 * (ly < 0).mean():.1f}% ({time.time()-T1:.0f}s)", flush=True)
S1.to_csv("zbr_alokacja_shorty.csv", index=False); A2.to_csv("zbr_alokacja_warianty.csv", index=False)
print(f"\nkoniec ({time.time()-T1:.0f}s)")
