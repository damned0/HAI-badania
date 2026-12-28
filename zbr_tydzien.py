#!/usr/bin/env python3
"""TYDZIEN (28.12): test ZBR w OBECNYM ukladzie na okresie od OD do konca danych — do porownania z papierem (tools/raport_tygodniowy.py na serwerze).
Zapis: tydzien.json: transakcje, saldo z 1000, dane do."""
import json as _json, os as _os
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
OD_ = pd.Timestamp(_os.environ.get("OD", "2026-12-28 12:00")); I_ = pd.DatetimeIndex(idx)
kon = int(np.flatnonzero(np.isfinite(c[:, jb]))[-1]); f0 = int(np.searchsorted(I_.asi8, pd.DatetimeIndex([OD_]).as_unit(I_.unit).asi8[0])); assert f0 < kon, (idx[kon], OD_)
ustaw(ZYWE & M61[None]); P_ = gen(TP=0.30, H=60); ustaw(ZYWE & M197[None]); TX["SNP"] = snp_wierny(); wroc()
REG = dict(prz=0.10); reset(); TX["DEV"] = P_; mk_ = {k_: v_.f.to_numpy() >= f0 for k_, v_ in TX.items()}
W_, z_, ro_, _ = portfel3(UBP, maska=mk_, **POZ0); s_ = ro_[f0:kon + 1]
T_ = [dict(z={"NOW": "KRH"}.get(r.zr, r.zr), m=kol[int(r.j)][:-4], wej=str(idx[int(r.f)]), wyj=str(idx[min(int(r.ex), kon)]), otwarta=bool(r.ex >= kon - 1), usd=round(float(r.usd), 3), wklad=round(float(r.wklad), 2)) for r in W_.sort_values("f").itertuples()]
D_ = dict(od=str(idx[f0]), do=str(idx[kon]), saldo=round(float(s_[-1]), 2), spadek=round(float((s_ / np.maximum.accumulate(s_) - 1).min() * 100), 2), lista_dev=sorted(L61), tx=T_)
open("tydzien.json", "w").write(_json.dumps(D_)); print(_json.dumps({k_: v_ for k_, v_ in D_.items() if k_ != "lista_dev"}, indent=0)[:6000])
