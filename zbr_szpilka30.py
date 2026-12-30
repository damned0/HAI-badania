#!/usr/bin/env python3
"""TRZY POMYSLY (30.12): A) miekka stawka wg glebokosc x szybkosc (srednie liczone TYLKO z wejsc zamknietych wczesniej), B) ogon strat a cechy znane przy zakupie, C) wrazliwosc na wypelnienia. Kontrola: te same mnozniki rozdane losowo. Jedna lista na zadanie (LISTA)."""
exec(open("zbr_ranking30.py").read().split("\nCE = [")[0].split('"""', 2)[2])
Z["r2"] = Z.r2.astype(float); w_ = ((Z.f2 >= 0) & (Z.f2 == Z.ex)).to_numpy(); Z.loc[w_, "f2"] = -1; Z.loc[w_, "r2"] = np.nan; Z["zysk"] = (Z.r1 + 2 * Z.r2.fillna(0)) / 3; b = run("BAZA", Z); wyp("BAZA OSTROZNA (2. zakup w godzinie wyjscia nie wszedl)", b)
ex = Z.ex.to_numpy(int); r1, r2 = Z.r1.to_numpy(float), Z.r2.to_numpy(float); ma2 = (Z.f2 >= 0).to_numpy(); szyb = Z.szyb.to_numpy(float); gl = Z.gleb.to_numpy(float); zy = Z.zysk.to_numpy(float)
# --- A
GK = np.where(gl <= 14.05, 0, np.where(gl <= 18, 1, 2)); SK = np.where(szyb <= 10, 0, np.where(szyb <= 40, 1, 2)); KO = GK * 3 + SK; NK = [f"{a}, {b_}" for a in ("14%", "14-18%", ">18%") for b_ in ("szybki", "sredni", "wolny")]
print("\n=== A) SREDNI WYNIK wg glebokosc x szybkosc (1. zakup / 2. zakup) ===")
for k in range(9):
    print(f"  {NK[k]:15s}" + " | ".join(f" {et}: n{(M & (KO == k)).sum():4d} {np.nanmean(r1[M & (KO == k)]) if (M & (KO == k)).any() else np.nan:+5.1f}, 2. n{(M & (KO == k) & ma2).sum():3d} {np.mean(r2[M & (KO == k) & ma2]) if (M & (KO == k) & ma2).any() else np.nan:+5.1f}" for et, M in (("23-24", U_), ("25-26", ~U_))))
def mnoz(v, maja, K0, lo, hi, od):
    """mnoznik = srednia koszyka (sciagnieta do ogolnej waga K0 wejsc) / srednia ogolna, tylko z wejsc zamknietych przed f; granice lo..hi; po podziale przez dotychczasowa srednia mnoznikow"""
    out = np.ones(len(v)); q = np.argsort(f, kind="stable"); hist = []
    for i in q:
        P_ = maja & (ex < f[i] - 1); N = P_.sum()
        if N < od: continue
        og = v[P_].mean(); g_ = P_ & (KO == KO[i]); e = (v[g_].sum() + K0 * og) / (g_.sum() + K0); out[i] = np.clip(e / og, lo, hi) if og > .5 else 1.0; hist.append(out[i]); out[i] /= np.mean(hist)
    return out
def losowe(fn, mz, ile=30):
    L_ = np.array([(lambda d: (d["rocznie"], d["spadek"], d["ucz"], d["spr"]))(run("k", fn(rb.permutation(mz)))) for _ in range(ile)]); return L_
def por(w, fn, mz):
    d = run("k", fn(mz)); wyp(w, d); L_ = losowe(fn, mz); print(f"      losowo rozdane: mediana {np.median(L_[:,0]):.1f} / {np.median(L_[:,1]):.1f}; lepszy od {np.mean(d['rocznie'] > L_[:,0]):.0%} losowan (23-24: {np.mean(d['ucz'] > L_[:,2]):.0%}, 25-26: {np.mean(d['spr'] > L_[:,3]):.0%})", flush=True)
f_cala = lambda x: Z.assign(sx=Z.sx * x); f_2 = lambda x: Z.assign(w2=2.0 * x)
print("\n=== A) MIEKKA STAWKA liczona na biezaco z przeszlosci ===")
for K0, lo, hi, op in ((30, .5, 1.5, "0,5-1,5"), (30, .75, 1.25, "0,75-1,25")): por(f"cala stawka {op}", f_cala, mnoz(zy, np.ones(len(Z), bool), K0, lo, hi, 60)); por(f"tylko 2. zakup {op}", f_2, mnoz(np.nan_to_num(r2), ma2, K0 / 2, lo, hi, 25))
# --- B
print("\n=== B) OGON STRAT ==="); st = np.sort(np.minimum(zy, 0)); ss = st.cumsum() / st.sum(); print(f"  najgorsze 7% pozycji = {ss[max(int(len(zy) * .07) - 1, 0)]:.0%} wszystkich strat; polowe strat robi {np.searchsorted(ss, .5) + 1} z {len(zy)}")
pg = np.quantile(zy, .07); OG = zy <= pg; Z["ile6hp"] = np.searchsorted(fs, f - 1, "right") - np.searchsorted(fs, f - 6, "left"); Z["zmien"] = rp[t, j] * 100; Z["wiek"] = wiek[t, j]; print(f"  duza strata = wynik ponizej {pg:.1f} USDT na 100 USDT pelnej stawki: 23-24 {OG[U_].mean():.1%}, 25-26 {OG[~U_].mean():.1%}; z 2. zakupem {OG[ma2].mean():.1%}, bez {OG[~ma2].mean():.1%}")
bl = f // 72
def auc(x, y): r_ = pd.Series(x).rank().to_numpy(); a = y.sum(); return (r_[y].sum() - a * (a + 1) / 2) / max(a * (len(y) - a), 1)
CB = {"glebokosc": gl, "szybkosc (minuty)": szyb, "ile monet wczesniej 6h": Z.ile6hp.to_numpy(float), "BTC 24h": Z.btc24.to_numpy(float), "spadek 7 dni": Z.spad7d.to_numpy(float), "funding 24h": Z.fund24.to_numpy(float), "obrot": Z.obrot.to_numpy(float), "zmiennosc 14h": Z.zmien.to_numpy(float), "wiek monety": Z.wiek.to_numpy(float)}; ZN = {}
for k, x in CB.items():
    T_ = []
    for et, M in (("23-24", U_), ("25-26", ~U_)):
        M = M & np.isfinite(x); ub = np.unique(bl[M]); gd = {q: np.flatnonzero(M & (bl == q)) for q in ub}; B_ = []
        for _ in range(300): i = np.concatenate([gd[q] for q in rb.choice(ub, len(ub))]); B_.append(auc(x[i], OG[i]))
        a = auc(x[M], OG[M]); pr = np.quantile(x[M], [.2, .8]); T_.append(f"{et}: {a:.2f} [{np.nanquantile(B_, .05):.2f}-{np.nanquantile(B_, .95):.2f}] duzych strat w dolnych 20% {OG[M & (x <= pr[0])].mean():.0%}, w gornych {OG[M & (x >= pr[1])].mean():.0%}"); ZN.setdefault(k, a)
    print(f"  {k:24s} " + " | ".join(T_))
print("  (0,50 = zadnego zwiazku)\n--- zmniejszenie 2. zakupu w najgorszych 20% (kierunek i prog z 2023-24)")
for k in ("glebokosc", "szybkosc (minuty)", "ile monet wczesniej 6h", "zmiennosc 14h", "spadek 7 dni"):
    x = np.nan_to_num(CB[k], nan=np.nanmedian(CB[k])); gora = ZN[k] > .5; pr = np.quantile(x[U_], .8 if gora else .2); zl_ = x >= pr if gora else x <= pr; por(f"2. zakup x0,5 gdy {k} {'>=' if gora else '<='} {pr:.1f} ({zl_.mean():.0%})", f_2, np.where(zl_, .5, 1.0))
por("bez 2. zakupu, gdy spadek wolny (>40 min)", f_2, np.where(SK == 2, 0.0, 1.0)); por("cala stawka x0,5, gdy wolny", f_cala, np.where(SK == 2, .5, 1.0)); wyp("2. zakup x0,5 zawsze", run("k", f_2(np.full(len(Z), .5)))); wyp("bez 2. zakupu wcale", run("k", f_2(np.zeros(len(Z)))))
# --- C
print("\n=== C) WYPELNIENIA (DEV) ===")
for x in (.3, .5, 1.0, 2.0): wyp(f"kazdy zakup drozej o {x}%", run("k", Z.assign(r1=Z.r1 - x, r2=Z.r2 - x)))
SZ_ = szyb <= 10
for u_ in (.1, .25, .5):
    for w, m_ in (("dowolnych", np.ones(len(Z), bool)), ("szybkich szpilek", SZ_)): L_ = np.array([(lambda d: (d["rocznie"], d["spadek"]))(run("k", Z[~(m_ & (rb.random(len(Z)) < u_))].reset_index(drop=True))) for _ in range(12)]); print(f"  gubimy {u_:.0%} {w}: mediana {np.median(L_[:,0]):.1f} / {np.median(L_[:,1]):.1f} (zakres {L_[:,0].min():.0f}..{L_[:,0].max():.0f})", flush=True)
P0 = PENL
for p_ in (0.0, .2, .5, 1.0, 2.0): PENL = p_; TPD.clear(); A = zrob(u); tp_ = np.array([TPD[(int(a), int(b_))] for a, b_ in zip(A.j, A.f)]); wyp(f"cena musi zejsc {p_}% ponizej zlecenia", run("k", utnij(A, tp_).reset_index(drop=True))); _M5.clear(); gc.collect()
PENL = P0; print(f"czas {time.time()-T28:.0f}s")
