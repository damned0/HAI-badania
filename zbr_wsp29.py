"""Wspolna czesc 28.12 (2): zbr_wsp28 + listy monet (zywa 61, 197) + pomocnicze. Uniwersa: L61 = lista zywa, top60/top200 = wg obrotu z tamtej chwili."""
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

def rowno():
    """po bieg2: przebieg portfela z biezacym TX i REG -> W, saldo zamkniete, saldo z otwartymi"""
    reset(); W_, z_, ro_, _ = portfel3(UBP, **POZ0); return W_, z_, ro_
KO28 += ["sr_r1", "kand", "naj10", "ogon5"]
def dodaj(R, w, P_, pelny=True):
    d = bieg2(w, P_, pelny=pelny); d["sr_r1"] = round(P_.r1.mean(), 2); d["kand"] = len(P_)
    TX["DEV"] = P_; W_, z_, _ = rowno(); q = np.sort((W_.usd.to_numpy() / np.maximum(z_[W_.f.to_numpy()], 1)) * 100)
    d["naj10"] = round(float(q[:10].sum()), 1); d["ogon5"] = round(float(q[:max(1, len(q) // 20)].mean()), 2)   # suma 10 najgorszych i srednia z 5% najgorszych, w % salda
    R.append(d); print(f"  {w}: {d['rocznie']} / {d['spadek']} ({time.time()-T28:.0f}s)", flush=True); return d
UNIW = {"L61": ZYWE & M61[None], "top60": UNI0 & (rank <= 60), "top200": UNI0}
