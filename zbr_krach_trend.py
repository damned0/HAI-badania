#!/usr/bin/env python3
"""KOSZYK KRACHU A TREND (2026-12-20, "Tak sprawdz"). Baza: zbr_dokladka.py (dokladka 24 h jak produkcja, pozyczanie).
Pytanie: czy krach w trendzie wzrostowym odbija lepiej niz krach w bessie? Stan rynku w godzinie sygnalu t (zamknieta swieca):
  A) indeks altow nad / pod srednia 720 h (30 dni);  B) BTC nad / pod srednia 50 dni (1200 h);
  C) indeks altow 30 d > 0 / <= 0;  D) bramka shorta (indeks < sr 168 h i < sr 720 h) — gdy short gra.
Dla kazdego stanu: transakcje krachu (sr, WR, lata) i caly ZBR z krachem tylko w danym stanie."""
import os, time
src_d = open("zbr_dokladka.py").read()
exec(src_d.split('\nprint("\\n=== 1)')[0])
T7 = time.time()
TX["DEV"], TX["SNP"] = GEN["24H"]["DEV"], GEN["24H"]["SNP"]
with np.errstate(invalid="ignore"):
    btc = pd.Series(c[:, jb]); b1200 = btc.rolling(1200, min_periods=1000).mean().to_numpy()
STANY = {"alty nad sr 30 d": ind > i720, "BTC nad sr 50 d": c[:, jb] > b1200, "alty 30 d na plus": i30 > 0,
         "bramka shorta (bessa)": BR["ind<sr168&720"]}
kr = ["krach 12h -12% 50%monet spadle K10 72h cel0", "krach 24h -12% 50%monet spadle K10 72h cel0",
      "krach 12h -12% 50%monet spadle K5 72h cel0", "krach 24h -12% 50%monet spadle K5 72h cel0"]
V = {}
for nm in kr:
    p_ = nm.split(); V[nm] = (krach(int(p_[1][:-1]), 0.12, 0.5, int(p_[5][1:]), 72, None, "spadle")[0], int(p_[5][1:]))

print("\n=== 1) TRANSAKCJE KRACHU WG STANU RYNKU W CHWILI SYGNALU ===")
R = []
for nm, (P, K) in V.items():
    t = P.f.to_numpy() - 1; r = P.r1.to_numpy(); rok = idx[P.f.to_numpy()].year
    ev = pd.Series(r).groupby(P.f.to_numpy()).mean()
    for sn, S in STANY.items():
        for tak in (True, False):
            mk = (S[t] == tak)
            if mk.sum() == 0: continue
            e_ = ev[S[ev.index.to_numpy() - 1] == tak]
            R.append(dict(wariant=nm.replace(" 50%monet spadle", "").replace(" cel0", ""), stan=sn, tak=tak, zdarzen=len(e_), tx=int(mk.sum()),
                          WR=round(100 * (r[mk] > 0).mean(), 1), sr_proc=round(r[mk].mean(), 2), najg_zdarz=round(e_.min(), 1),
                          zdarz_na_minus=f"{int((e_ < 0).sum())}/{len(e_)}",
                          **{f"sr{y}": round(r[mk & (rok == y)].mean(), 2) if (mk & (rok == y)).any() else np.nan for y in LATA}))
D1 = pd.DataFrame(R); print(D1.to_string(index=False))
print("\nzdarzenia (wariant 24h K10): data, wynik sr %, stany")
P, K = V[kr[1]]; ev = pd.Series(P.r1.to_numpy()).groupby(P.f.to_numpy()).mean()
for f_, w in ev.items():
    print(f"  {idx[f_ - 1]:%Y-%m-%d %H}h  {w:+6.1f}%  " + "  ".join(f"{sn}={'T' if S[f_ - 1] else 'n'}" for sn, S in STANY.items()))

print("\n=== 2) CALY ZBR (dokladka 24 h, pozyczanie): krach zawsze vs tylko w danym stanie (+20%) ===", flush=True)
PUSTE = TX["TRD"].iloc[:0].assign(zr="NOW")
TX["NOW"] = PUSTE
R = []; WYN = {}
mm, _ = licz3("ZBR obecny", U0, **POZ0); R.append(mm); WYN["ZBR obecny"] = (None, None)
for nm in kr[:2]:
    P, K = V[nm]
    for sn, S in [("zawsze", None)] + [(f"{s} = {t}", (s, t)) for s in STANY for t in (True, False)]:
        Q = P if S is None else P[STANY[S[0]][P.f.to_numpy() - 1] == S[1]]
        if len(Q) < 10: continue
        lab = f"+20% {nm.split()[1]} K{K} | {sn}"; TX["NOW"], NOW_K = Q, K
        mm, _ = licz3(lab, dict(U0, NOW=0.2), pozycz=("SNP", "SHR", "NOW"), b=1.0); R.append(mm); WYN[lab] = (Q, K)
        print(f"  {lab}: {mm['rocznie_proc']}% / {mm['spadek_z_otwartymi']}% ({time.time()-T7:.0f}s)", flush=True)
D2 = pd.DataFrame(R).drop(columns=["najg_mies"]); print(D2.to_string(index=False))

print("\n=== 3) ODPORNOSC (100 losowan bez 30% sygnalow) — obecny, krach zawsze, 2 najlepsze z filtrem ===", flush=True)
TST = ["ZBR obecny"] + [x for x in D2.wariant if x.endswith("| zawsze")]
TST += [x for x in D2[D2.wariant.str.contains("=")].sort_values("ocena", ascending=False).wariant][:2]
R = []
for lab in dict.fromkeys(TST):
    Q, K = WYN[lab]
    if Q is None: TX["NOW"] = PUSTE; ud, kw = U0, POZ0
    else: TX["NOW"], NOW_K = Q, K; ud, kw = dict(U0, NOW=0.2), dict(pozycz=("SNP", "SHR", "NOW"), b=1.0)
    rng = np.random.default_rng(19); L = []
    for i in range(100):
        mk = {k_: rng.random(len(v_)) >= 0.30 for k_, v_ in TX.items()}
        mm, _ = licz3(lab, ud, maska=mk, wycena=(i < 20), **kw); L.append(mm)
    L = pd.DataFrame(L); ly = L[["r2023", "r2024", "r2025", "r2026"]].to_numpy()
    R.append(dict(wariant=lab, los_p5=round(np.percentile(L.rocznie_proc, 5), 1), los_med=round(L.rocznie_proc.median(), 1),
                  spadek_med=round(L.spadek_z_otwartymi.iloc[:20].median(), 1), spadek_najg=round(L.spadek_z_otwartymi.iloc[:20].min(), 1),
                  lat_minus=f"{100 * (ly < 0).mean():.1f}%"))
    print(f"  {lab} ({time.time()-T7:.0f}s)", flush=True)
print(pd.DataFrame(R).to_string(index=False))
print(f"\nkoniec ({time.time()-T7:.0f}s)")
