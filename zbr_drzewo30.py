#!/usr/bin/env python3
"""DRZEWO STANOW DEV (30.12). Siatka ustalona Z GORY: glebokosc 1. zakupu x{.85,1,1.15,1.3}, odleglosc 2. zakupu x{.5,.75,1,1.25}, podzial stawki 1:{1,2,3}; laczna stawka na okazje STALA.
Stany: brak wypelnienia / tylko L1 zysk, strata / L1+L2 zysk, strata -> EV na zlecenie i USDT/rok (100 USDT pelnej stawki), przedzialy: Beta(1,1) oraz losowanie blokow 72 h.
Wybor WYLACZNIE na 2023-24, potem 2025-26; kazde ustawienie takze w pelnym portfelu. Ostroznie: 2. zakup w godzinie wyjscia = nie wszedl."""
exec(open("zbr_noga2blizej30.py").read().split("\nPOD = []")[0].split('"""', 2)[2])
DL_ = "D = min(max(0.14, 1.5 * rp[t, j]), 0.9)"; assert K_Z.count(DL_) == 1; AL = {"x": 1.0}; OKA = []
AO_ = "            if a <= t + 24:\n"; assert K_Z.count(AO_) == 1
exec(K_Z.replace(DL_, "D = min(AL['x'] * max(0.14, 1.5 * rp[t, j]), 0.9)").replace(AO_, AO_ + "                OKA.append((t, int(j)))\n"), globals()); dev_d = dev_wierny
GA, GM, GW = (.85, 1.0, 1.15, 1.3), (.5, .75, 1.0, 1.25), (1.0, 2.0, 3.0); SIAT = [(a, b, w) for a in GA for b in GM for w in GW]; BZ = (1.0, 1.0, 2.0); IB = SIAT.index(BZ)
ROK = pd.DatetimeIndex(idx).year.to_numpy(); OKR = {"23-24": (2023, 2024), "25-26": (2025, 2026)}; LAT = {k: np.isin(ROK[start:], v).sum() / 8766 for k, v in OKR.items()}; rb = np.random.default_rng(30)
def nz(q): return f"L1x{q[0]} L2x{q[1]} 1:{q[2]:.0f}"
def run(w, D_, pelny=False):
    global ZE, ZF
    TX["SNP"] = SZ; ZE = ZF = True
    try: d = bieg2(w, D_, pelny=pelny)
    finally:
        ZE = ZF = False
        for k_, v_ in TX0.items(): TX[k_] = v_
    return d
def zl(P_, w): return (P_.r1.to_numpy() + w * np.nan_to_num(P_.r2.to_numpy())) / (1 + w)      # USDT przy 100 USDT pelnej stawki
def stawki(P_, w): return P_.assign(w2=w, sx=3.0 / (1 + w))
def rocz(w, lata): r_ = MIES[w]; r_ = r_[np.isin(r_.index.year, lata)]; return (np.exp(r_.mean() * 12) - 1) * 100
def ost(q): w_ = (q.f2 >= 0) & (q.f2 == q.ex); return q.assign(f2=np.where(w_, -1, q.f2), r2=np.where(w_, np.nan, q.r2))
def beta(k, N): v = rb.beta(1 + k, 1 + N - k, 20000); return (k + 1) / (N + 2) * 100, np.quantile(v, .025) * 100, np.quantile(v, .975) * 100
WYN, BLK, ZACH = [], {}, {}
for nm, u in {"L61": UNIW["L61"], "top60": UNIW["top60"], "top150": UNI0 & (rank <= 150)}.items():
    nb = n // 72 + 1; X = {k: np.zeros((nb, len(SIAT))) for k in OKR}
    for a in GA:
        for b in GM:
            AL["x"], ML["DEV"] = a, b; OKA.clear(); Z, tZ = zrobt(u, dev_d); Z = utnij(Z, tZ).reset_index(drop=True); _M5.clear(); gc.collect(); ok_t = np.array([q[0] for q in OKA]); O_ = ost(Z)
            if (a, b) == (1.0, 1.0): d = run("spr", Z); print(f"SPRAWDZENIE {nm}: {d['rocznie']} / {d['spadek']} (ma byc 64,4/-12,5 | 64,5/-17,5 | 73,3/-23,5)", flush=True)
            for w in GW:
                i = SIAT.index((a, b, w)); S_ = stawki(O_, w); key = f"{nm} {nz(SIAT[i])}"; d = run(key, S_); p = zl(O_, w); g = O_.f.to_numpy(int); L2_ = (O_.f2 >= 0).to_numpy(); ZACH[nm, SIAT[i]] = (S_, stawki(Z, w))
                r_ = dict(lista=nm, L1=a, L2=b, w=w, port=d["rocznie"], spadek=d["spadek"], p2324=rocz(key, (2023, 2024)), p2526=rocz(key, (2025, 2026)), **{y: d[y] for y in ("r2023", "r2024", "r2025", "r2026")})
                for k, lt in OKR.items():
                    M_ = np.isin(ROK[g], lt); N = int(np.isin(ROK[ok_t], lt).sum()); q = p[M_]; z2 = L2_[M_]; W_ = q > 0; np.add.at(X[k][:, i], g[M_] // 72, q)
                    r_.update({f"zlec {k}": N, f"wyp {k}": len(q), f"pL2 {k}": z2.mean() * 100, f"wr1 {k}": W_[~z2].mean() * 100, f"wr12 {k}": W_[z2].mean() * 100, f"WR {k}": W_.mean() * 100, f"nW {k}": int(W_.sum()), f"wygr {k}": q[W_].mean(), f"str {k}": q[~W_].mean(),
                               f"ev1 {k}": q[~z2].mean(), f"ev12 {k}": q[z2].mean(), f"EV {k}": q.sum() / N, f"usd {k}": q.sum() / LAT[k]})
                WYN.append(r_)
        print(f"  {nm} L1x{a} gotowe ({time.time()-T28:.0f}s)", flush=True)
    BLK[nm] = X
W = pd.DataFrame(WYN); W.to_csv("zbr_drzewo30_wyniki.csv", index=False)
print("\n=== DRZEWO DLA OBECNYCH USTAWIEN ===")
for nm in BLK:
    r_ = W[(W.lista == nm) & (W.L1 == 1) & (W.L2 == 1) & (W.w == 2)].iloc[0]; i = IB
    for k in OKR:
        N, F = r_[f"zlec {k}"], r_[f"wyp {k}"]; a1 = beta(F, N); a2 = beta(round(r_[f"pL2 {k}"] * F / 100), F); a3 = beta(r_[f"nW {k}"], F); O_ = ZACH[nm, BZ][0]; g = O_.f.to_numpy(int); M_ = np.isin(ROK[g], OKR[k]); q = zl(O_, 2.0)[M_] > 0; z = (O_.f2 >= 0).to_numpy()[M_]; bl = g[M_] // 72
        T_ = pd.DataFrame(dict(b=bl, w=q, z=z, n=1)).groupby("b").sum().to_numpy(); B_ = rb.multinomial(len(T_), np.ones(len(T_)) / len(T_), 4000) @ T_
        print(f"{nm} {k}: zlecen {N}, wypelnione {a1[0]:.1f}% [{a1[1]:.1f}-{a1[2]:.1f}]; 2. zakup {a2[0]:.1f}% Beta [{a2[1]:.1f}-{a2[2]:.1f}] bloki [{np.quantile(B_[:,1]/B_[:,2],.025)*100:.1f}-{np.quantile(B_[:,1]/B_[:,2],.975)*100:.1f}]; WR {a3[0]:.1f}% Beta [{a3[1]:.1f}-{a3[2]:.1f}] bloki [{np.quantile(B_[:,0]/B_[:,2],.025)*100:.1f}-{np.quantile(B_[:,0]/B_[:,2],.975)*100:.1f}]; WR tylko L1 {r_[f'wr1 {k}']:.0f}%, L1+L2 {r_[f'wr12 {k}']:.0f}%; sr tylko L1 {r_[f'ev1 {k}']:+.2f}, L1+L2 {r_[f'ev12 {k}']:+.2f}; wygrana {r_[f'wygr {k}']:+.1f} strata {r_[f'str {k}']:+.1f}; EV/zlecenie {r_[f'EV {k}']:+.3f}; USDT/rok {r_[f'usd {k}']:.0f}")
def boot(nm, k, i): X = BLK[nm][k]; X = X[X.any(1)]; B_ = rb.multinomial(len(X), np.ones(len(X)) / len(X), 5000) @ (X[:, i] - X[:, IB]); return (B_ > 0).mean() * 100
B0 = W[(W.L1 == 1) & (W.L2 == 1) & (W.w == 2)].set_index("lista")
for k in OKR: W[f"dU {k}"] = [(a / B0.loc[q, f"usd {k}"] - 1) * 100 for a, q in zip(W[f"usd {k}"], W.lista)]; W[f"dWR {k}"] = [a - B0.loc[q, f"WR {k}"] for a, q in zip(W[f"WR {k}"], W.lista)]
for k in ("p2324", "p2526", "port", "spadek"): W["d" + k] = [a - B0.loc[q, k] for a, q in zip(W[k], W.lista)]
W["lepszy 23-24"] = [boot(q, "23-24", SIAT.index((a, b, w))) for q, a, b, w in zip(W.lista, W.L1, W.L2, W.w)]; W["lepszy 25-26"] = [boot(q, "25-26", SIAT.index((a, b, w))) for q, a, b, w in zip(W.lista, W.L1, W.L2, W.w)]
W.to_csv("zbr_drzewo30_wyniki.csv", index=False)
KW = ["dU 23-24", "dU 25-26", "dWR 23-24", "dWR 25-26", "lepszy 23-24", "lepszy 25-26", "port", "spadek", "dp2324", "dp2526", "dport"]
for nm in BLK: print(f"\n=== {nm}: 48 ustawien (dU = zmiana USDT/rok drzewa w %, dp = zmiana %/r portfela w pkt) ==="); print(W[W.lista == nm][["L1", "L2", "w"] + KW].round(1).to_string(index=False))
S = W.groupby(["L1", "L2", "w"])[KW].mean(); print("\n=== SREDNIO Z TRZECH LIST ==="); print(S.round(1).sort_values("dU 23-24", ascending=False).to_string())
print("\n=== CZY WYBOR Z 2023-24 DZIALA W 2025-26 (zgodnosc kolejnosci 48 ustawien) ===")
for nm in list(BLK) + ["srednio"]:
    q = S if nm == "srednio" else W[W.lista == nm]; print(f"{nm}: drzewo {q['dU 23-24'].rank().corr(q['dU 25-26'].rank()):+.2f}, portfel {q['dp2324'].rank().corr(q['dp2526'].rank()):+.2f}, drzewo a portfel 23-24 {q['dU 23-24'].rank().corr(q['dp2324'].rank()):+.2f}, 25-26 {q['dU 25-26'].rank().corr(q['dp2526'].rank()):+.2f}")
MW = W.groupby(["L1", "L2", "w"])["dWR 23-24"].min().reindex(S.index); D_OK = S[MW >= -2]
ZW = {"drzewo 23-24": D_OK["dU 23-24"].idxmax(), "portfel 23-24": D_OK["dp2324"].idxmax(), "drzewo bez warunku WR": S["dU 23-24"].idxmax(), "odwrotnie: drzewo 25-26": S["dU 25-26"].idxmax(), "odwrotnie: portfel 25-26": S["dp2526"].idxmax(), "slad 30.12 (L2x0.5)": (1.0, .5, 2.0)}
for op, q in ZW.items():
    print(f"\n>>> {op}: {nz(q)}")
    for nm in BLK: r_ = W[(W.lista == nm) & (W.L1 == q[0]) & (W.L2 == q[1]) & (W.w == q[2])].iloc[0]; print(f"   {nm}: drzewo {r_['dU 23-24']:+.1f}% / {r_['dU 25-26']:+.1f}% (P lepszy {r_['lepszy 23-24']:.0f} / {r_['lepszy 25-26']:.0f}), WR {r_['dWR 23-24']:+.1f} / {r_['dWR 25-26']:+.1f} pkt, portfel {r_['port']} / {r_['spadek']} wobec {B0.loc[nm, 'port']} / {B0.loc[nm, 'spadek']}; 23-24 {r_['dp2324']:+.1f}, 25-26 {r_['dp2526']:+.1f} pkt")
print("\n=== PARY LOSOWE 70% WEJSC (mieszane wejscia = inne przy innym L1, wiec losowane sa bloki 72 h) ===")
for q in dict.fromkeys(ZW.values()):
    if q == BZ: continue
    for nm in BLK:
        A_, Az = ZACH[nm, q]; B_, Bz = ZACH[nm, BZ]; rg = np.random.default_rng(33); L_ = []
        for _ in range(40): bl = rg.random(n // 72 + 1) < .7; x, y = (run("p", Q_[bl[Q_.f.to_numpy(int) // 72]].reset_index(drop=True)) for Q_ in (A_, B_)); L_.append((x["rocznie"] - y["rocznie"], x["spadek"] - y["spadek"]))
        L_ = np.array(L_); x, y = run("p", Az), run("p", Bz); print(f"{nm} {nz(q)}: lepszy {(L_[:, 0] > 0).sum()}/40, mediana {np.median(L_[:, 0]):+.1f} pkt, spadek {np.median(L_[:, 1]):+.1f}; liczenie zwykle (nieostrozne) {x['rocznie']} / {x['spadek']} wobec {y['rocznie']} / {y['spadek']} ({time.time()-T28:.0f}s)", flush=True)
print(f"czas {time.time()-T28:.0f}s")
