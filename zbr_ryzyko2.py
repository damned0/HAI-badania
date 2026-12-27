#!/usr/bin/env python3
"""RYZYKO2 (2026-12-27): na produkcji 26.12 (209,1 / -24,8):
B') KONTROLA przerwy po stracie (>5/10/20%, 72 h): (a) losowe pomijanie tylu samo wejsc longow, (b) przerwa na LOSOWEJ innej monecie.
D) DYNAMICZNY CEL DEV wg zmiennosci monety (rozstep 14 h / cena przed wejsciem; tercyle z 2023-24).
E) LIMIT LACZNEGO ZAANGAZOWANIA (suma otwartych <= X salda) i MAKS. LICZBA otwartych pozycji.
F) PORA DNIA wejscia DEV (bloki 4 h; najgorszy wybrany na 2023-24, sprawdzony na 2025-26)."""
import os, time
s0 = open("zbr_ryzyko.py").read()
exec(s0.split('\nB = port("PRODUKCJA", PROD)')[0].split('"""', 2)[2])
T8 = time.time()
_wej0 = _wej
KTRL = None; KP = 0.0; KRNG = np.random.default_rng(0); TOT = None; NMAX = None; LZ["prob"] = 0; MONETY = sorted(set(P.j.astype(int)))
def _wej(zr, j, u1, saldo, otw, g):
    if zr != "SHR":
        LZ["prob"] += 1
        if KTRL == "pomin" and KRNG.random() < KP: LZ["cd"] += 1; return 0.0
    if TOT is not None and sum(q["u1"] + q["u2"] for q in otw.values()) + u1 > TOT * saldo: LZ["cap"] += 1; return 0.0
    if NMAX is not None and len(otw) >= NMAX: LZ["cap"] += 1; return 0.0
    return _wej0(zr, j, u1, saldo, otw, g)
_wyj0 = _wyj
def _wyj(zr, j, usd, wk, g):
    if KTRL == "moneta":
        if zr != "SHR" and wk > 0 and usd / wk < -KCD: jj_ = int(KRNG.choice(MONETY)); BLOK[jj_] = max(BLOK.get(jj_, -1), g + 72)
        return
    _wyj0(zr, j, usd, wk, g)
_wej_w = _wej
def _wej_k(zr, j, u1, saldo, otw, g):   # tryb "moneta": przerwa dziala jak w B, ale na losowej monecie
    if zr != "SHR" and g < BLOK.get(j, -1): LZ["cd"] += 1; return 0.0
    return _wej_w(zr, j, u1, saldo, otw, g)
def port2(w, Pn, ktrl=None, kp=0.0, kcd=0.1, seed=0, tot=None, nmax=None, **ust):
    global KTRL, KP, KCD, KRNG, TOT, NMAX
    KTRL, KP, KCD, TOT, NMAX = ktrl, kp, kcd, tot, nmax; KRNG = np.random.default_rng(seed)
    if ktrl == "moneta":
        globals()["_wej"], stary = _wej_k, _wej
        try: d = port(w, Pn)
        finally: globals()["_wej"] = stary
    else:
        d = port(w, Pn, **ust)
    KTRL = None; TOT = None; NMAX = None; return d
druk_ = druk
B = port2("PRODUKCJA", PROD); print(f"baza PRODUKCJA: {B['rocznie']}%/r spadek {B['spadek']} (oczekiwane ~209,1 / -24,8)", flush=True)

print("\n=== B') KONTROLA PRZERWY PO STRATACH (72 h) ===", flush=True)
RB = [B]
for pr in (0.05, 0.10, 0.20):
    d = port2(f"przerwa po stracie >{pr:.0%} 72h", PROD, cd=pr, cd_h=72); RB.append(d)
    TX["DEV"] = PROD; LZ["prob"] = 0; LZ["cd"] = 0; CD_PROG = pr; CD_H = 72; BLOK = {}; licz3("x", UBP, wycena=False, **POZ0); kp = LZ["cd"] / max(LZ["prob"], 1); CD_PROG = None; TX["DEV"] = P
    A = [port2("k", PROD, ktrl="pomin", kp=kp, seed=s)["rocznie"] for s in range(20)]
    M = [port2("k", PROD, ktrl="moneta", kcd=pr, seed=s)["rocznie"] for s in range(20)]
    d["kontr_pomin_med"] = round(float(np.median(A)), 1); d["bije_pomin"] = f"{sum(d['rocznie'] > a for a in A)}/20"
    d["kontr_moneta_med"] = round(float(np.median(M)), 1); d["bije_moneta"] = f"{sum(d['rocznie'] > a for a in M)}/20"
    print(f"  {d['wariant']}: {d['rocznie']} / {d['spadek']}  kontrola pomin med {d['kontr_pomin_med']} ({d['bije_pomin']}), losowa moneta med {d['kontr_moneta_med']} ({d['bije_moneta']})  ({time.time()-T8:.0f}s)", flush=True)
KOL_ += ["kontr_pomin_med", "bije_pomin", "kontr_moneta_med", "bije_moneta"]; druk(RB)

print("\n=== D) DYNAMICZNY CEL DEV WG ZMIENNOSCI ===", flush=True)
PT = {}
for tp in (0.20, 0.25, 0.30, 0.35, 0.40):
    _, PT[tp] = wariant(f"TP{tp}", TP=tp)
TX["DEV"] = P
klucz = {tp: {(int(a), int(b)): i for i, (a, b) in enumerate(zip(Q_.j, Q_.f))} for tp, Q_ in PT.items()}
zg = np.nanmax(np.abs(PT[0.30].r1.to_numpy() - P.r1.to_numpy())) if len(PT[0.30]) == len(P) else np.nan
print(f"zgodnosc TP 0,30 z produkcja: {zg}")
roz = np.array([np.nanmean((h[max(f_ - 14, 0):f_, j_] - l[max(f_ - 14, 0):f_, j_]) / c[f_ - 1, j_]) for j_, f_ in zip(jj, ff)])
rk_ = pd.to_datetime(np.asarray(idx)[ff]).year.to_numpy(); q1, q2 = np.nanpercentile(roz[rk_ <= 2024], [33.3, 66.7])
ter = np.where(roz <= q1, 0, np.where(roz <= q2, 1, 2)); print(f"tercyle rozstepu 14 h (2023-24): {q1:.4f} / {q2:.4f}; liczebnosc {np.bincount(ter).tolist()}")
for t_ in range(3):
    print(f"   tercyl {t_}: " + "  ".join(f"TP{int(tp*100)} sr {np.nanmean(PT[tp].r1.to_numpy()[[klucz[tp].get((int(a), int(b)), 0) for a, b in zip(jj[ter == t_], ff[ter == t_])]]):+.2f}%" for tp in PT))
KOLS = ["r1", "r2", "ex", "w2", "f2", "e2"]
def sklad(tps):
    Q = P.copy()
    for t_, tp in enumerate(tps):
        for i in np.flatnonzero(ter == t_):
            k_ = klucz[tp].get((int(jj[i]), int(ff[i])))
            if k_ is None: continue
            for cc_ in KOLS:
                if cc_ in Q: Q.iat[i, Q.columns.get_loc(cc_)] = PT[tp][cc_].iat[k_]
    rn = Q.r1.to_numpy(); ren = np.where(ok, ((1 + (rn + KOSZT) / 100) * l1 / np.where(ok, C["CK"], 1) - 1) * 100 - KOSZT, np.nan)
    sx = np.where(mk, 3.0, 1.0); Q["r1"] = np.where(mk, (rn + 2.0 * np.nan_to_num(ren)) / 3.0, rn); Q["sx"] = sx; Q["w2"] = Q.w2 / sx
    return Q
Z0 = sklad((0.30, 0.30, 0.30)); print(f"kontrola skladania (30/30/30) max roznica r1 z PROD: {np.nanmax(np.abs(Z0.r1.to_numpy() - PROD.r1.to_numpy())):.4f}")
RD = [B]
for tps in ((0.20, 0.30, 0.40), (0.40, 0.30, 0.20), (0.25, 0.30, 0.35), (0.35, 0.30, 0.25), (0.20, 0.25, 0.30), (0.30, 0.35, 0.40), (0.20, 0.30, 0.30), (0.30, 0.30, 0.40)):
    d = port2("cel wg zmiennosci " + "/".join(f"{int(t*100)}" for t in tps), sklad(tps)); RD.append(d)
    print(f"  {d['wariant']}: {d['rocznie']} / {d['spadek']} ({time.time()-T8:.0f}s)", flush=True)
druk(RD)

print("\n=== E) LIMIT LACZNEGO ZAANGAZOWANIA I LICZBY POZYCJI ===", flush=True)
TX["DEV"] = PROD; W_, zamk_, _, _ = portfel3(UBP, wycena=False, **POZ0); TX["DEV"] = P
ev_ = np.zeros(n + 2); np.add.at(ev_, W_.f.to_numpy(), W_.wklad.to_numpy()); np.add.at(ev_, W_.ex.to_numpy() + 1, -W_.wklad.to_numpy())
zaang = np.cumsum(ev_)[:n] / zamk_; print("zaangazowanie (% salda) w produkcji:", pd.Series(zaang * 100).describe(percentiles=[.5, .9, .99]).round(1).to_dict())
RE_ = [B]
for tot in (0.5, 0.6, 0.7, 0.8, 0.9):
    d = port2(f"zaangazowanie <= {tot:.0%}", PROD, tot=tot); RE_.append(d); print(f"  {d['wariant']}: {d['rocznie']} / {d['spadek']}", flush=True)
for nm_ in (8, 12, 16, 20, 30):
    d = port2(f"max {nm_} pozycji", PROD, nmax=nm_); RE_.append(d); print(f"  {d['wariant']}: {d['rocznie']} / {d['spadek']}", flush=True)
druk(RE_)

print("\n=== F) PORA DNIA WEJSCIA DEV (UTC) ===", flush=True)
godz = pd.DatetimeIndex(np.asarray(idx)[ff]).hour.to_numpy(); blk = godz // 4; rp = PROD.r1.to_numpy(); ucz = rk_ <= 2024
for b_ in range(6):
    o_ = []
    for u in (ucz, ~ucz):
        v = rp[(blk == b_) & u & np.isfinite(rp)]; o_.append(f"n {len(v):4d} sr {np.mean(v):+6.2f}% WR {(v > 0).mean()*100:3.0f}%")
    print(f"   {b_*4:02d}-{b_*4+3:02d}: 2023-24 {o_[0]} | 2025-26 {o_[1]}")
sr_u = [np.nanmean(rp[(blk == b_) & ucz]) for b_ in range(6)]; naj = int(np.argmin(sr_u)); print(f"najgorszy blok na 2023-24: {naj*4:02d}-{naj*4+3:02d}")
RF = [B]
for nm_, m_ in ((f"bez wejsc DEV {naj*4:02d}-{naj*4+3:02d}", blk == naj), ("bez wejsc DEV w 2 najgorszych blokach", np.isin(blk, np.argsort(sr_u)[:2]))):
    d = port2(nm_, PROD[~m_].reset_index(drop=True)); d["pominiete"] = int(m_.sum())
    rng = np.random.default_rng(7); K = [port2("k", PROD[~rng.permutation(m_)].reset_index(drop=True))["rocznie"] for _ in range(20)]
    d["kontr_med"] = round(float(np.median(K)), 1); d["bije_los"] = f"{sum(d['rocznie'] > k_ for k_ in K)}/20"; RF.append(d)
    print(f"  {d['wariant']}: {d['rocznie']} / {d['spadek']} kontrola {d['kontr_med']} ({d['bije_los']})", flush=True)
KOL_ += ["pominiete", "kontr_med", "bije_los"]; druk(RF)
print(f"czas {time.time()-T8:.0f}s")
