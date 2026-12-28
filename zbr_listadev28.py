#!/usr/bin/env python3
"""NA JAKICH MONETACH GRA DEV (2026-12-28). Zywy DEV: lista 61 duzych monet (kapitalizacja), ranga rozstepu liczona w tej liscie. Test: 200 monet
o najwiekszym obrocie. 1) lata 2023-26: DEV na roznych listach (listy z dnia DZISIEJSZEGO maja blad przetrwania; top-N wg obrotu nie maja);
2) okres papieru 28.11-26.12: uklad stary i obecny na liscie zywej, z lista wejsc."""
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
UN = {"TEST top200 obrot": UNI0, **{f"top{k} obrot": UNI0 & (rank <= k) for k in (150, 100, 60, 40)}, "top 61-200 obrot": UNI0 & (rank > 60),
      "LISTA ZYWA 61 (dzisiejsza)": ZYWE & M61[None], "lista 197 (dzisiejsza)": ZYWE & M197[None]}
R = []; PL = {}
for nm, u in UN.items():
    for tp in (0.30, 0):
        ustaw(u); P_ = gen(TP=tp); wroc(); w = f"{nm} | cel {tp*100:.0f}"; PL[w] = P_; d = bieg2(w, P_); d["sr_r1"] = round(P_.r1.mean(), 2); d["kand"] = len(P_); R.append(d)
        print(f"  {w}: {len(P_)} kandydatow, sr {P_.r1.mean():+.2f}%, {d['rocznie']} / {d['spadek']} ({time.time()-T28:.0f}s)", flush=True)
KO28 += ["sr_r1", "kand"]; print("\n=== 1) DEV NA ROZNYCH LISTACH (reszta ZBR bez zmian) ==="); tab28(R, "TEST top200 obrot | cel 30")
snp0 = TX["SNP"]; ustaw(ZYWE & M197[None]); TX["SNP"] = snp_wierny(); wroc()
print("\n=== 1b) SNP tez na liscie 197 (dzisiejszej) ==="); R = []
for k in ("LISTA ZYWA 61 (dzisiejsza) | cel 30", "lista 197 (dzisiejsza) | cel 30", "top60 obrot | cel 30"): d = bieg2(k + " +SNP197", PL[k]); R.append(d)
tab28(R); TX["SNP"] = snp0
print("\n=== 2) OKRES PAPIERU ===")
OD_ = pd.Timestamp("2026-11-28 04:00"); f0 = int(np.searchsorted(pd.DatetimeIndex(idx).asi8, pd.DatetimeIndex([OD_]).as_unit(pd.DatetimeIndex(idx).unit).asi8[0]))
kon = int(np.flatnonzero(np.isfinite(c[:, jb]))[-1]); print("okres", idx[f0], idx[kon])
def okres(w, Q, ub, prz):
    global REG
    REG = dict(prz=prz); reset(); TX["DEV"] = Q; mk_ = {k_: v_.f.to_numpy() >= f0 for k_, v_ in TX.items()}
    W_, z_, ro_, _ = portfel3(ub, maska=mk_, **POZ0); s_ = ro_[f0:kon + 1]
    print(f"{w}: saldo {s_[-1]:.1f}, najnizej {(s_ / np.maximum.accumulate(s_) - 1).min()*100:.1f}%, | " + ", ".join(f"{z} {len(g)} tx {g.usd.sum():+.1f} WR {(g.usd > 0).mean():.0%}" for z, g in W_.groupby("zr")))
    print("CSV_START " + w); print("sym,wejscie,wyjscie,limit,limit2,druga,wyjscie_cena,r1,sx")
    for q in Q[Q.f >= f0].sort_values("f").itertuples(): print(f"{kol[int(q.j)][:-4]},{idx[int(q.f)]},{idx[min(int(q.ex), n-1)]},{q.e1:.6g},{q.e2:.6g},{int(q.f2 >= 0)},{q.wyj:.6g},{q.r1:.2f},{q.sx}")
    print("CSV_KONIEC")
u61 = ZYWE & M61[None]; ustaw(u61); STARY = gen(sygnal=True, sk=0.5, H=48, TP=0); NOWY_ = gen(); wroc()
okres("STARY uklad DEV (48 h, sygnal+siatka x0,5), lista 61", STARY, UB, None); okres("OBECNY uklad, lista 61", NOWY_, UBP, 0.10); okres("OBECNY uklad, top200", PL["TEST top200 obrot | cel 30"], UBP, 0.10)
print(f"czas {time.time()-T28:.0f}s")
