#!/usr/bin/env python3
"""DEV NA 61 CZY 197 MONETACH (2026-12-28). 1) listy dzisiejsze + mniejsza stawka na monetach spoza 61; 2) to samo bez bledu przetrwania (top-N wg
obrotu z tamtej chwili); 3) ile daje blad przetrwania; 4) czy 61 duzych bije losowe 61 ze 197; 5) wieksze koszty na malych; 6) okres papieru."""
exec(open("zbr_wsp28.py").read())
L61 = "BTC ETH BNB XRP SOL TRX HYPE ZEC DOGE LINK ADA XLM BCH NEAR LTC CC AVAX UNI GRAM SUI HBAR TAO SHIB QNT CRO M BTW OKB PEPE AAVE ONDO ENA VVV ASTER MNT WLFI JST MORPHO PIEVERSE DOT ICP SKY WLD ETC PUMP NIGHT POL JUP ARB RENDER KAS ALGO GT ATOM LIT INJ PI CAKE XDC STX DASH".split(); L197 = "BTC ETH BNB XRP SOL TRX HYPE ZEC DOGE LINK ADA XLM BCH NEAR LTC CC AVAX UNI GRAM SUI HBAR SHIB TAO QNT CRO BTW OKB M PEPE AAVE JST ENA ONDO MNT ASTER SKY VVV DOT MORPHO ICP PIEVERSE PUMP WLD ETC NIGHT JUP POL ARB KAS GT RENDER ALGO LIT ATOM INJ PI XDC STX CAKE DASH ZRO FIL FLR STABLE ETHFI WLFI VET RAY PYTH APT TIA FF AERO BSV KITE FET PENGU SUN CRV UB GRASS SPX LUNC XTZ SEI VIRTUAL STRK MON XPL TRUMP PENDLE LDO RUNE BP BONK KAIA SENT GRT COMP CFX SOON OP ZBCN FLOKI JASMY IOTA CARDS AR AKT ENS KMNO CAP WIF ZAMA THETA FLUID JTO DGAI S TWT Q XCN AXS BAT MANA NEO BR EVAA EIGEN A CVX SAND AWE MET O B GLM NES GMX CHZ 2Z PROS GENIUS SFP IMX SNX SYRUP PROM USELESS FARTCOIN 1INCH PONS ONE RSR SUPER ORCA ATH PLUME ICNT QTUM GALA SKR APE EGLD ZK ZRX FORM 0G SAFE W TAG ADI GAS DYDX RED CHEEMS WAL CASHCAT META CHIP ARIA ESP COW YFI ORDI LPT MINA GPS NMR ARKM BAN ALLO ZETA MAGMA VELVET MELANIA KSM".split()
def mapuj(L):
    w = []; b = []
    for s in L:
        k = next((x + "USDT" for x in (s, "1000" + s, "1000000" + s, "1M" + s) if x + "USDT" in kol), None); (w if k else b).append(k or s)
    m_ = np.zeros(m, bool); m_[[kol.index(x) for x in w]] = True; print(f"lista {len(L)}: w danych {len(w)}, brak {b}", flush=True); return m_
M61, M197 = mapuj(L61), mapuj(L197); UNI0, PC0 = UNI, PC
ZYWE = (wiek >= 720) & np.isfinite(roz) & (roz > 0)
def ustaw(u):
    global UNI, PC
    UNI = u; PC = pd.DataFrame(np.where(UNI, RP, np.nan)).rank(axis=1, pct=True).to_numpy()
def wroc():
    global UNI, PC
    UNI, PC = UNI0, PC0
def zrob(u, **k):
    ustaw(u); P_ = gen(**k); wroc(); return P_
def stawka(P_, male, x): return P_.assign(sx=P_.sx * np.where(male, x, 1.0))
def koszt(P_, male, k): return P_.assign(r1=P_.r1 - np.where(male, k, 0.0), r2=P_.r2 - np.where(male, k, 0.0))
def dodaj(w, P_, pelny=True):
    d = bieg2(w, P_, pelny=pelny); d["sr_r1"] = round(P_.r1.mean(), 2); d["kand"] = len(P_); R.append(d)
    print(f"  {w}: {d['rocznie']} / {d['spadek']} ({time.time()-T28:.0f}s)", flush=True); return d
KO28 += ["sr_r1", "kand"]; B61 = "L61"
P61, P197 = zrob(ZYWE & M61[None]), zrob(ZYWE & M197[None]); PT = {k: zrob(UNI0 & (rank <= k)) for k in (60, 100, 150, 200)}
ma = ~M61[P197.j.to_numpy()]; ro = rank[P197.f.to_numpy(), P197.j.to_numpy()]
def rk(P_): return rank[np.maximum(P_.f.to_numpy() - 24, 0), P_.j.to_numpy()]
R = []; dodaj(B61, P61); dodaj("L197", P197)
for x in (0.75, 0.5, 0.25): dodaj(f"L197, male x{x}", stawka(P197, ma, x))
dodaj("L197, wszystkie x0.5", P197.assign(sx=P197.sx * 0.5)); dodaj("L197, tylko 61 (ranga w 197)", P197[~ma].reset_index(drop=True))
dodaj("L197, tylko male", P197[ma].reset_index(drop=True))
PU = pd.concat([P61, P197[ma]], ignore_index=True); dodaj("61 wlasna ranga + male x0.5", stawka(PU, ~M61[PU.j.to_numpy()], 0.5))
print("\n=== 1) LISTY DZISIEJSZE ==="); tab28(R, B61)
rng = np.random.default_rng(7); K = []
for i in range(10):
    d = bieg2(f"los{i}", stawka(P197, rng.permutation(ma), 0.5), pelny=False); K.append((d["rocznie"], d["spadek"]))
print("kontrola male x0.5, ta sama liczba LOSOWYCH pozycji x0.5: rocznie", sorted(k[0] for k in K), "spadek", sorted(k[1] for k in K), flush=True)
R = []
for k in (60, 100, 150, 200): dodaj(f"top{k}", PT[k])
for k in (100, 150, 200):
    for x in (0.5, 0.25): dodaj(f"top{k}, od 61. x{x}", stawka(PT[k], rk(PT[k]) > 60, x))
print("\n=== 2) BEZ BLEDU PRZETRWANIA (top-N wg obrotu z tamtej chwili) ==="); tab28(R, "top60")
R = []; dodaj("top200", PT[200]); dodaj("top200 i na dzisiejszej 197", zrob(UNI0 & M197[None])); dodaj("top200 i NIE na 197", zrob(UNI0 & ~M197[None]))
print("\n=== 3) BLAD PRZETRWANIA ==="); tab28(R, "top200")
def grupy(nm, P_, g_):
    X = pd.DataFrame(dict(g=g_, rok=pd.DatetimeIndex(idx)[P_.f.to_numpy()].year, r=P_.r1.to_numpy()))
    X = X[X.rok <= 2026]; print(f"\n{nm}: sredni wynik 1. nogi % / mediana / trafienia / najgorszy / liczba")
    print(X.groupby(["g", "rok"]).r.agg(["mean", "median", lambda v: (v > 0).mean(), "min", "size"]).round(2).to_string(), flush=True)
grupy("L197: 61 kontra reszta", P197, np.where(ma, "male", "duze61"))
grupy("top200: wg miejsca w obrocie", PT[200], np.where(rk(PT[200]) <= 60, "a 1-60", np.where(rk(PT[200]) <= 100, "b 61-100", np.where(rk(PT[200]) <= 150, "c 101-150", "d 151-200"))))
print("\n=== 4) LOSOWE 61 Z 197 ==="); J = np.flatnonzero(M197); K = []
for i in range(20):
    q = np.zeros(m, bool); q[rng.choice(J, int(M61.sum()), replace=False)] = True; d = bieg2(f"l61_{i}", zrob(ZYWE & q[None]), pelny=False); K.append((d["rocznie"], d["spadek"]))
K = np.array(K); print("rocznie", np.sort(K[:, 0]), "mediana", np.median(K[:, 0])); print("spadek ", np.sort(K[:, 1]), "mediana", np.median(K[:, 1]), f"({time.time()-T28:.0f}s)", flush=True)
R = []; dodaj("L197", P197)
for k in (0.5, 1.0, 2.0): dodaj(f"L197, male +{k}% kosztu", koszt(P197, ma, k)); dodaj(f"L197, male x0.5 +{k}% kosztu", stawka(koszt(P197, ma, k), ma, 0.5))
R.insert(0, bieg2(B61, P61)); print("\n=== 5) WIEKSZE KOSZTY NA MALYCH ==="); tab28(R, B61)
print("\n=== 6) OKRES PAPIERU ===")
OD_ = pd.Timestamp("2026-11-28 04:00"); f0 = int(np.searchsorted(pd.DatetimeIndex(idx).asi8, pd.DatetimeIndex([OD_]).as_unit(pd.DatetimeIndex(idx).unit).asi8[0]))
kon = int(np.flatnonzero(np.isfinite(c[:, jb]))[-1]); print("okres", idx[f0], idx[kon])
def okres(w, Q, ub, prz):
    global REG
    REG = dict(prz=prz); reset(); TX["DEV"] = Q; mk_ = {k_: v_.f.to_numpy() >= f0 for k_, v_ in TX.items()}
    W_, z_, ro_, _ = portfel3(ub, maska=mk_, **POZ0); s_ = ro_[f0:kon + 1]
    print(f"{w}: saldo {s_[-1]:.1f}, najnizej {(s_ / np.maximum.accumulate(s_) - 1).min()*100:.1f}%, | " + ", ".join(f"{z} {len(g)} tx {g.usd.sum():+.1f} WR {(g.usd > 0).mean():.0%}" for z, g in W_.groupby("zr")))
okres("L61", P61, UBP, 0.10); okres("L197", P197, UBP, 0.10)
for x in (0.5, 0.25): okres(f"L197, male x{x}", stawka(P197, ma, x), UBP, 0.10)
for k in (60, 100, 150, 200): okres(f"top{k}", PT[k], UBP, 0.10)
w_ = P197.f.to_numpy() >= f0; X = P197[w_].assign(sym=[kol[int(j)][:-4] for j in P197[w_].j], czas=[idx[int(f)] for f in P197[w_].f], male=ma[w_]).sort_values("f")
print(X[["czas", "sym", "male", "r1", "r2"]].round(2).to_string(index=False)); print(f"czas {time.time()-T28:.0f}s")
