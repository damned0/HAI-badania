#!/usr/bin/env python3
"""DYNAMICZNY CEL DEV (2.01.2027) na poprawionym tescie (szczyt godziny wypelnienia tylko PO wypelnieniu, 5m). Baza = staly cel +30% od 1. zakupu, 60 h.
CZESC: stale (stale cele) | ruch (cel wg rozstepu 14 h z chwili zlecenia) | czas (cel malejacy z czasem) | spadek (cel wg spadku od szczytu 7 dni do ceny zakupu).
Progi grup z wejsc 2023-24. Kontrola: te same cele rozdane losowo (czas: staly cel wylosowany z tej samej krzywej). 2. zakup w godzinie wyjscia liczony jako niewypelniony (ostroznie)."""
import os
exec(open("zbr_noga2blizej30.py").read().split("\nPOD = []")[0].split('"""', 2)[2])
nm, CZ = os.environ["LISTA"], os.environ["CZESC"]; u = {"L61": UNIW["L61"], "top60": UNIW["top60"], "top150": UNI0 & (rank <= 150)}[nm]
ST_ = "b = (hh_ >= l1 * (1 + WY['TP'])) & ~traf; traf |= b; cena = np.where(b & np.isnan(cena), l1 * (1 + WY['TP']), cena)"; assert K_Z.count(ST_) == 1
# cel to stojace zlecenie: gdy cena otwarcia godziny jest juz powyzej (bo cel zszedl w dol), sprzedaz po otwarciu
NW_ = "CP_ = l1 * (1 + CEL(int(j), int(f), float(l1), len(cc))); b = (hh_ >= CP_) & ~traf; traf |= b; OP_ = np.where(np.isfinite(oo_), oo_, 0.0).astype(float); OP_[0] = 0.0; cena = np.where(b & np.isnan(cena), np.maximum(CP_, OP_), cena)"
exec(K_Z.replace(ST_, NW_), globals()); dev_c = dev_wierny
def run(w, D_):
    global ZE, ZF
    TX["SNP"] = SZ; ZE = ZF = True
    try: d = bieg2(w, D_, pelny=False)
    finally:
        ZE = ZF = False
        for k_, v_ in TX0.items(): TX[k_] = v_
    r_ = MIES[w]; d["ucz"] = round((np.exp(r_[r_.index.year <= 2024].mean() * 12) - 1) * 100, 1); d["spr"] = round((np.exp(r_[r_.index.year >= 2025].mean() * 12) - 1) * 100, 1); return d
def gen_(cel):
    global CEL
    CEL = cel; Z_, t_ = zrobt(u, dev_c); Z_ = utnij(Z_, t_).reset_index(drop=True); Z_["r2"] = Z_.r2.astype(float); w_ = ((Z_.f2 >= 0) & (Z_.f2 == Z_.ex)).to_numpy(); Z_.loc[w_, "f2"] = -1; Z_.loc[w_, "r2"] = np.nan; Z_["tp"] = t_; Z_["zysk"] = (Z_.r1 + 2 * Z_.r2.fillna(0)) / 3; return Z_
stala = lambda x: (lambda j, f, l1, L: np.full(L, x))
NT = (n - start) // 168 + 1; ROKT = pd.DatetimeIndex(np.asarray(idx)[np.minimum(start + np.arange(NT) * 168 + 84, n - 1)]).year.to_numpy(); rb = np.random.default_rng(2); LOSY = rb.integers(0, NT, (4000, NT))
def tyg(Z_): return np.bincount((Z_.f.to_numpy(int) - start) // 168, weights=Z_.zysk.to_numpy(float), minlength=NT)
def roznica(Z_): d = tyg(Z_) - TB; b = d[LOSY].sum(1); return f"suma wejsc {Z_.zysk.sum():+6.0f} (wobec 30%: {d.sum():+5.0f} [{np.quantile(b, .025):+5.0f},{np.quantile(b, .975):+5.0f}], 23-24 {d[ROKT <= 2024].sum():+5.0f}, 25-26 {d[ROKT >= 2025].sum():+5.0f})"
def trafil(Z_): return (Z_.ex < Z_.f + 60) & (Z_.wyj > Z_.e1 * 1.02)
def wyp(w, d, Z_): print(f"  {w:34s} {d['rocznie']:6.1f} / {d['spadek']:6.1f} | 23-24 {d['ucz']:6.1f} | 25-26 {d['spr']:6.1f} | wejsc {len(Z_)}, na plusie {(Z_.zysk > 0).mean():.0%}, przed czasem {trafil(Z_).mean():.0%} | {roznica(Z_)} ({time.time()-T28:.0f}s)", flush=True)
print(f"\n##### {nm} {CZ}"); ZB = gen_(stala(.30)); TB = tyg(ZB); B = run("BAZA", ZB); wyp("BAZA staly 30%", B, ZB); _M5.clear(); gc.collect()
def spad(j, f, l1): t = TPD[(j, f)]; return 1 - l1 / np.nanmax(h[max(t - 167, 0):t + 1, j])
CECH = {"ruch": lambda j, f, l1: float(rp[TPD[(j, f)], j]), "spadek": spad}
U_ = pd.DatetimeIndex(np.asarray(idx)[ZB.f.to_numpy(int)]).year.to_numpy() <= 2024; WAR = []
if CZ == "stale": WAR = [(f"staly {x:.0%}", stala(x), None) for x in (.10, .15, .20, .25, .35, .40, .50, .60)] + [("bez celu", stala(9.0), None)]
if CZ in CECH:
    ce = CECH[CZ]; TPD.update({(int(a), int(b_)): int(t_) for a, b_, t_ in zip(ZB.j, ZB.f, ZB.tp)}); x = np.array([ce(int(a), int(b_), float(e)) for a, b_, e in zip(ZB.j, ZB.f, ZB.e1)]); pr = np.quantile(x[U_], [1/3, 2/3]); g = np.searchsorted(pr, x); me = np.median(x[U_])
    print(f"progi z 23-24: {np.round(pr * 100, 1)}%, mediana {me*100:.1f}%"); HM = np.array([np.nanmax(np.r_[l1_, h[f_ + 1:f_ + 61, j_]]) / l1_ - 1 for f_, j_, l1_ in zip(ZB.f.to_numpy(int), ZB.j.to_numpy(int), ZB.e1.to_numpy(float))])
    for i, a in enumerate(("nisko", "srodek", "wysoko")): print(f"   {a:7s}: " + " | ".join(f"{et} n{(M & (g == i)).sum()}, sr wynik {ZB.zysk[M & (g == i)].mean():+.1f}, dochodzi do +15/20/30/40/50%: " + "/".join(f"{(HM[M & (g == i)] >= q).mean():.0%}" for q in (.15, .2, .3, .4, .5)) for et, M in (("23-24", U_), ("25-26", ~U_))))
    def sch(a): a = np.array(a) / 100; return lambda j, f, l1, L: np.full(L, a[np.searchsorted(pr, ce(j, f, l1))])
    def prop(s): return lambda j, f, l1, L: np.full(L, np.clip(s * ce(j, f, l1) / me, .10, .70))
    for a in ((20, 30, 40), (20, 30, 50), (25, 30, 40), (15, 30, 50), (20, 40, 60), (30, 30, 40), (40, 30, 20)): WAR.append(("/".join(map(str, a)), sch(a), np.array(a)[g] / 100))
    for s in (.25, .30, .40): WAR.append((f"proporcjonalnie, srodek {s:.0%}", prop(s), np.clip(s * x / me, .10, .70)))
if CZ == "czas":
    def lin(a, b_): return lambda j, f, l1, L: a + (b_ - a) * np.minimum(np.arange(L) / 60, 1)
    def skok(a, hh, b_): return lambda j, f, l1, L: np.where(np.arange(L) < hh, a, b_)
    for a, b_ in ((.30, .05), (.30, .10), (.30, .20), (.40, .10), (.40, .20), (.50, .10), (.50, .20), (.60, .30), (.20, .40)): WAR.append((f"{a:.0%} -> {b_:.0%} rowno", lin(a, b_), lin(a, b_)(0, 0, 0, 61)))
    for a, hh, b_ in ((.30, 24, .15), (.30, 36, .15), (.30, 48, .10), (.30, 24, .03), (.30, 48, .03), (.40, 24, .20), (.50, 12, .30)): WAR.append((f"{a:.0%}, po {hh} h {b_:.0%}", skok(a, hh, b_), skok(a, hh, b_)(0, 0, 0, 61)))
W = []
for w, ce_, roz_ in WAR: Z_ = gen_(ce_); d = run(w, Z_); wyp(w, d, Z_); W.append((w, ce_, roz_, Z_, d)); _M5.clear(); gc.collect()
W.sort(key=lambda q: -q[4]["ucz"]); print(f"zgodnosc kolejnosci wariantow 23-24 i 25-26: {pd.Series([q[4]['ucz'] for q in W]).corr(pd.Series([q[4]['spr'] for q in W]), method='spearman'):+.2f}")
print("\n=== 2 NAJLEPSZE WG 2023-24: pary na losowych 70% wejsc i kontrola losowa ===")
for w, ce_, roz_, Z_, d in W[:2]:
    P_ = []
    for s in range(30): k = np.random.default_rng(100 + s).random((n, m)) < .7; q = lambda A: A[k[A.f.to_numpy(int), A.j.to_numpy(int)]].reset_index(drop=True); a, b_ = run("a", q(Z_)), run("b", q(ZB)); P_.append((a["rocznie"] - b_["rocznie"], a["spadek"] - b_["spadek"], a["ucz"] - b_["ucz"], a["spr"] - b_["spr"]))
    P_ = np.array(P_); print(f"  {w}: zysk wobec 30% mediana {np.median(P_[:, 0]):+.1f} [5% {np.quantile(P_[:, 0], .05):+.1f}, 95% {np.quantile(P_[:, 0], .95):+.1f}], lepszy {(P_[:, 0] > 0).sum()}/30 (23-24 {(P_[:, 2] > 0).sum()}, 25-26 {(P_[:, 3] > 0).sum()}); spadek mediana {np.median(P_[:, 1]):+.1f} ({time.time()-T28:.0f}s)", flush=True)
    if roz_ is None: continue
    so, K, t0 = np.sort(roz_), [], time.time()
    for s in range(25):
        if time.time() - t0 > 2400: break
        V = np.random.default_rng(500 + s).random((n, m)); A = gen_(lambda j, f, l1, L: np.full(L, so[int(V[f, j] * len(so))])); e = run("k", A); K.append((e["rocznie"], e["spadek"], e["ucz"], e["spr"], A.zysk.sum())); _M5.clear()
    K = np.array(K); print(f"      losowo rozdane cele ({len(K)}): mediana {np.median(K[:, 0]):.1f} / {np.median(K[:, 1]):.1f}; lepszy od {np.mean(d['rocznie'] > K[:, 0]):.0%} (23-24 {np.mean(d['ucz'] > K[:, 2]):.0%}, 25-26 {np.mean(d['spr'] > K[:, 3]):.0%}), suma wejsc lepsza od {np.mean(Z_.zysk.sum() > K[:, 4]):.0%} ({time.time()-T28:.0f}s)", flush=True)
print(f"czas {time.time()-T28:.0f}s")
