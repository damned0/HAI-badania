#!/usr/bin/env python3
"""PYTANIA DEEPSEEKA (30.12): 1) kolejnosc monet, gdy brakuje pieniedzy (z wyrocznia jako sufitem), 2) tablice warunkowe wejsc DEV, 3) czas do odbicia i czas trzymania wg szybkosci, 4) ile monet brac, gdy spadaja razem. Jedna lista na zadanie (LISTA)."""
import os
exec(open("zbr_noga2blizej30.py").read().split("\nPOD = []")[0].split('"""', 2)[2])
nm = os.environ["LISTA"]; u = {"L61": UNIW["L61"], "top60": UNIW["top60"], "top150": UNI0 & (rank <= 150)}[nm]; BRAK, CW = [], []
A1, A2 = 'ZL["brak"] = ZL.get("brak", 0) + 1; continue', 'ZL["cwiartka"] = ZL.get("cwiartka", 0) + 1'; assert SRC_Z.count(A1) == 1 and SRC_Z.count(A2) == 1
exec(SRC_Z.replace(A1, "BRAK.append((zr, int(rw.j), int(rw.f), float(rw.r1))); continue").replace(A2, "CW.append((zr, int(rw.j), int(rw.f), float(rw.r1)))"), globals())
def run(w, D_, S_=None):
    global ZE, ZF
    TX["SNP"] = SZ if S_ is None else S_; ZE = ZF = True
    try: d = bieg2(w, D_, pelny=False)
    finally:
        ZE = ZF = False
        for k_, v_ in TX0.items(): TX[k_] = v_
    d["ucz"] = round((np.exp(MIES[w][MIES[w].index.year <= 2024].mean() * 12) - 1) * 100, 1); d["spr"] = round((np.exp(MIES[w][MIES[w].index.year >= 2025].mean() * 12) - 1) * 100, 1); return d
def wyp(w, d): print(f"  {w:44s} {d['rocznie']:6.1f} / {d['spadek']:6.1f} | 23-24 {d['ucz']:6.1f} | 25-26 {d['spr']:6.1f} | wejsc DEV {d['DEV_wejsc']} ({time.time()-T28:.0f}s)", flush=True)
dev_wierny = dev_z; Z, tZ = zrobt(u, dev_z); Z = utnij(Z, tZ).reset_index(drop=True); Z["tp"] = tZ; BRAK.clear(); CW.clear(); b = run("BAZA", Z); print(f"\n##### {nm}"); wyp("BAZA", b)
# bieg2 liczy portfel 2 razy -> usuwam powtorki
bz, cw = sorted(set(BRAK)), sorted(set(CW)); print(f"brak pieniedzy: DEV {sum(q[0]=='DEV' for q in bz)}, SNP {sum(q[0]=='SNP' for q in bz)}; cwiartka stawki: DEV {sum(q[0]=='DEV' for q in cw)}, SNP {sum(q[0]=='SNP' for q in cw)}; kandydatow DEV {len(Z)}, SNP {len(SZ)}")
if bz: print(f"   godzin z brakiem {len({q[2] for q in bz})}, dni {len({q[2]//24 for q in bz})}; sr wynik pominietych DEV {np.mean([q[3] for q in bz if q[0]=='DEV'] or [np.nan]):+.2f}%, wszystkich DEV {Z.r1.mean():+.2f}%")
F6 = cechy6(Z[["j", "f", "e1"]]); _CL.clear(); gc.collect(); f = Z.f.to_numpy(int); j = Z.j.to_numpy(int); t = Z.tp.to_numpy(int); Z["zysk"] = (Z.r1 + 2 * Z.r2.fillna(0)) / 3; Z["szyb"] = F6.m8.to_numpy()
Z["gleb"] = (1 - Z.e1.to_numpy() / c[t, j]) * 100
def odsz(fi, ji): q = h[max(fi - 168, 0):fi, ji]; return np.nan if not np.isfinite(q).any() else len(q) - int(np.nanargmax(q))
Z["odszczytu"] = [odsz(a, b_) for a, b_ in zip(f, j)]; Z["spad7d"] = [(1 - e / np.nanmax(h[max(a - 168, 0):a, b_])) * 100 if np.isfinite(h[max(a - 168, 0):a, b_]).any() else np.nan for a, b_, e in zip(f, j, Z.e1)]
fs = np.sort(f); Z["ile6h"] = np.searchsorted(fs, f, "right") - np.searchsorted(fs, f - 5, "left"); Z["fund24"] = (FRc[f, j] - FRc[np.maximum(f - 24, 0), j]) * 100; Z["obrot"] = -rank[t, j]; Z["btc24"] = (c[f - 1, jb] / c[np.maximum(f - 25, 0), jb] - 1) * 100; rok = pd.DatetimeIndex(np.asarray(idx)[f]).year.to_numpy(); U_ = rok <= 2024; rb = np.random.default_rng(3)
CE = ["gleb", "szyb", "odszczytu", "spad7d", "ile6h", "fund24", "obrot", "btc24"]
print("\n=== 2) TABLICE WARUNKOWE: 5 grup wg progow z 2023-24; sr wynik na 100 USDT pelnej stawki, % na plusie, liczba ===")
for k in CE:
    x = Z[k].to_numpy(float); pr = np.unique(np.nanquantile(x[U_], [.2, .4, .6, .8])); g = np.where(np.isfinite(x), np.searchsorted(pr, x, "left"), -1); print(f"{k:10s} progi {np.round(pr, 2).tolist()}")
    for et, M in (("23-24", U_), ("25-26", ~U_)): print(f"    {et}: " + " | ".join(f"{Z.zysk[M & (g == i)].mean():+5.1f} {(Z.zysk[M & (g == i)] > 0).mean():4.0%} n{(M & (g == i)).sum()}" for i in range(len(pr) + 1)), f"| zgodnosc kolejnosci {pd.Series(x[M]).rank().corr(Z.zysk[M].reset_index(drop=True).rank()):+.3f}")
print("\n=== 1) KOLEJNOSC, gdy kilka monet dotyka poziomu w tej samej godzinie ==="); gg = Z.groupby("f").size(); print(f"godzin z >1 wejsciem {(gg > 1).sum()} z {len(gg)}, wejsc w nich {gg[gg > 1].sum()} z {len(Z)}, najwiecej naraz {gg.max()}")
def kol_(x): return Z.assign(_x=-np.nan_to_num(np.asarray(x, float), nan=-1e9)).sort_values(["f", "_x"], kind="stable").drop(columns="_x").reset_index(drop=True)
wyp("WYROCZNIA (najlepszy wynik pierwszy)", run("k", kol_(Z.zysk))); wyp("ODWROTNA WYROCZNIA", run("k", kol_(-Z.zysk)))
for w_, x in (("najszybszy spadek pierwszy", -Z.szyb), ("najwolniejszy pierwszy", Z.szyb), ("najglebszy poziom pierwszy", Z.gleb), ("najplytszy pierwszy", -Z.gleb), ("najwiekszy obrot pierwszy", Z.obrot), ("najmniejszy obrot pierwszy", -Z.obrot), ("najwiekszy spadek 7 dni pierwszy", Z.spad7d), ("najnizszy funding pierwszy", -Z.fund24)): wyp(w_, run("k", kol_(x)))
L_ = np.array([[(d := run("k", kol_(rb.random(len(Z)))))["rocznie"], d["ucz"], d["spr"]] for _ in range(20)]); print(f"  losowa kolejnosc x20: mediana {np.median(L_[:, 0]):.1f}, zakres {L_[:, 0].min():.1f}..{L_[:, 0].max():.1f}")
print("\n=== 4) GDY SPADAJA RAZEM: najwyzej K nowych wejsc DEV w 6 godzin (reszta pominieta) ===")
def tnij(x, K):
    q = kol_(x); fq = q.f.to_numpy(); w_ = []; keep = np.zeros(len(q), bool)
    for i, a in enumerate(fq):
        w_ = [z for z in w_ if z > a - 6]
        if len(w_) < K: keep[i] = True; w_.append(a)
    return q[keep].reset_index(drop=True)
for K in (2, 3, 5, 8, 12): wyp(f"max {K}, kto pierwszy", run("k", tnij(np.zeros(len(Z)), K))); wyp(f"max {K}, najszybsze", run("k", tnij(-Z.szyb, K)))
# numer wejscia w ostatnich 6 h znany w chwili zakupu (w tej samej godzinie: kolejnosc z listy)
nn = np.empty(len(Z)); nn[np.argsort(f, kind="stable")] = np.arange(len(f)) - np.searchsorted(fs, fs - 5, "left") + 1
for K in (5, 10): wyp(f"od {K}. wejscia w 6 h polowa stawki", run("k", Z.assign(sx=Z.sx * np.where(nn >= K, .5, 1)))); wyp(f"od {K}. wejscia w 6 h stawka x1,5", run("k", Z.assign(sx=Z.sx * np.where(nn >= K, 1.5, 1))))
print("\n=== 3) CZAS DO ODBICIA wg szybkosci (od godziny po zakupie, swiece 1 h; 60 h = koniec obserwacji) ==="); GR = np.where(Z.szyb <= 10, 0, np.where(Z.szyb <= 40, 1, np.where(Z.szyb.notna(), 2, -1))); NG = ["szybki <=10 min", "sredni", "wolny >40 min"]
def czas(cel): return np.array([next(iter(np.flatnonzero(h[a + 1:a + 61, b_] >= e * (1 + cel)) + 1), 999) for a, b_, e in zip(f, j, Z.e1)])
C_ = {x: czas(x) for x in (.03, .10, .20)}
for i, ng in enumerate(NG):
    for et, M in (("23-24", U_ & (GR == i)), ("25-26", ~U_ & (GR == i))):
        print(f"  {ng:16s} {et} n{M.sum():4d}: " + "; ".join(f"+{int(x*100)}% osiaga {np.mean(v[M] < 999):.0%}, polowa z nich do {np.median(v[M][v[M] < 999]):.0f} h, 75% do {np.quantile(v[M][v[M] < 999], .75):.0f} h" for x, v in C_.items()) + " | sr cena po h: " + ", ".join(f"{H}h {np.nanmean((c[np.minimum(f[M] + H, n - 1), j[M]] / Z.e1.to_numpy()[M] - 1) * 100):+.1f}" for H in (1, 3, 6, 12, 24, 36, 48, 60, 72, 96)))
HS = (12, 24, 36, 48, 60, 72, 96); PH = {}; dev_wierny = dev_z
for H in HS:
    TPD.clear(); A = zrob(u, H=H); tp_ = np.array([TPD[(int(a), int(b_))] for a, b_ in zip(A.j, A.f)]); A = utnij(A, tp_).reset_index(drop=True); PH[H] = A.set_index(["j", "f"]); wyp(f"trzymanie {H} h dla wszystkich", run("k", A)); _M5.clear(); gc.collect()
KOL_ = ["f2", "ex", "wyj", "r1", "r2"]; IX = pd.MultiIndex.from_arrays([j, f]); R1 = {}
for H in HS: q = PH[H].reindex(IX); R1[H] = np.where(q.r1.notna(), (q.r1 + 2 * q.r2.fillna(0)) / 3, np.nan)
print("  sr wynik wejscia (100 USDT pelnej stawki) wg szybkosci i czasu trzymania:"); NAJ = {}
for i, ng in enumerate(NG):
    a = {H: np.nanmean(R1[H][U_ & (GR == i)]) for H in HS}; b_ = {H: np.nanmean(R1[H][~U_ & (GR == i)]) for H in HS}; NAJ[i] = max(a, key=a.get); print(f"    {ng:16s} 23-24 " + " ".join(f"{H}h {v:+.2f}" for H, v in a.items()) + " | 25-26 " + " ".join(f"{H}h {v:+.2f}" for H, v in b_.items()) + f" | wybor z 23-24: {NAJ[i]} h")
def mieszaj(m_):
    q = Z.copy()
    for i, H in m_.items():
        s = PH[H].reindex(IX); M = (GR == i) & s.r1.notna().to_numpy()
        for k in KOL_: v = q[k].to_numpy().astype(float).copy(); v[M] = s[k].to_numpy()[M]; q[k] = v
    q["f2"], q["ex"] = q.f2.astype(int), q.ex.astype(int); return q
wyp(f"czas wg szybkosci wybrany na 23-24 {tuple(NAJ.values())}", run("k", mieszaj(NAJ)))
for w_, m_ in (("szybkie 24 h, reszta 60", {0: 24}), ("szybkie 36 h, reszta 60", {0: 36}), ("wolne 24 h, reszta 60", {2: 24}), ("wolne 96 h, reszta 60", {2: 96}), ("szybkie 96 h, reszta 60", {0: 96})): wyp(w_, run("k", mieszaj(m_)))
print(f"czas {time.time()-T28:.0f}s")
