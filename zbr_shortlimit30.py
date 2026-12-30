#!/usr/bin/env python3
"""SHORT: OD RAZU PO RYNKU CZY LIMITEM WYZEJ (30.12). Sygnaly produkcji (dolek 7 d w bessie + zalamanie indeksu top10), wyjscia bez zmian.
Limit = zamkniecie godziny sygnalu x (1+x), wazny 1/4/24 h, wypelnienie dopiero gdy cena przebije go o 0,2%; potem nowy limit przy nastepnym sygnale. Hybryda: brak wypelnienia -> po rynku.
Godzina wypelnienia: stop liczony (ostroznie), cel nie. 12 losowych kolejnosci monet w tej samej godzinie = miara przypadku (5 miejsc). Jedna lista na zadanie (LISTA)."""
import os
exec(open("zbr_noga2blizej30.py").read().split("\nPOD = []")[0].split('"""', 2)[2])
nm = os.environ["LISTA"]; u = {"L61": UNIW["L61"], "top60": UNIW["top60"], "top150": UNI0 & (rank <= 150)}[nm]
Z, tZ = zrobt(u, dev_z); Z = utnij(Z, tZ).reset_index(drop=True); _M5.clear(); _CL.clear(); gc.collect()
N0 = TX0["NOWY"]; TP_, SL_, ODB_, H_ = 10, 15, 0.12, 168; PB = 1.002
S_ = (c < LO7) & U2 & BRAMKI["obecna"][:, None]; SYG_ = []                       # (rodzaj, j, lista godzin)
for j in range(m):
    if j != jb: SYG_.append((0, j, np.flatnonzero(S_[:, j])))
nast = 0; ZD = []
for t in np.flatnonzero(pierwsza):
    if t < nast or t < start or t >= n - 80: continue
    kand = np.flatnonzero(U2[t] & np.isfinite(o[t + 1])); ZD += [(t, j) for j in kand[np.argsort(rank[t, kand])][:10] if j != jb]; nast = t + 72
KOL_ = ["zr", "j", "f", "f2", "ex", "e1", "e2", "w2", "wyj", "r1", "r2", "powod"]
def jedno(j, t, x, w, hyb, posl):
    """-> (wiersz albo None, godzina od ktorej wolno szukac nastepnego sygnalu, czy wypelnione limitem)"""
    if x is None: return wyjscie(j, t, t + 1, o[t + 1, j] * (1 - posl), 0, TP_, SL_, ODB_, H_), t, False
    L = c[t, j] * (1 + x); k = np.flatnonzero(h[t + 1:t + 1 + w, j] >= L * PB)
    if len(k):
        f = t + 1 + int(k[0]); e = max(L, float(o[f, j])) if k[0] == 0 else L                                # otwarcie juz powyzej limitu -> lepsza cena
        if h[f, j] >= e * (1 + SL_ / 100): wy = e * (1 + SL_ / 100) * 1.001; r = (1 - wy / e) * 100 - KOSZT; return ("SHR", j, f, -1, f, e, np.nan, 0.0, wy, r, np.nan, "stop"), f, True
        return wyjscie(j, f, f, e, 1, TP_, SL_, ODB_, H_), f, True
    f = t + 1 + w
    if hyb and f < n - 30 and np.isfinite(o[f, j]): return wyjscie(j, f - 1, f, o[f, j] * (1 - posl), 0, TP_, SL_, ODB_, H_), f, False
    return None, t + w, False
def gens(x=None, w=0, hyb=False, posl=.001):
    out, tp, licz_ = [], [], [0, 0]
    for _, j, T in SYG_:
        last = -1
        for t in T:
            if t <= last or t < start or t >= n - 30 or not np.isfinite(o[t + 1, j]): continue
            rw, do, lim = jedno(j, t, x, w, hyb, posl); licz_[0] += 1
            if rw: out.append(rw); tp.append(t); last = rw[4]; licz_[1] += lim
            elif x is not None: last = do
    P1 = pd.DataFrame(out, columns=KOL_).assign(ts=tp); P1 = P1.sort_values("f", kind="stable"); q = []; tq = []
    for t, j in ZD:
        rw, _, lim = jedno(j, t, x, w, hyb, posl); licz_[0] += 1
        if rw: q.append(rw); tq.append(t); licz_[1] += lim
    P_ = pd.concat([P1, pd.DataFrame(q, columns=KOL_).assign(ts=tq)]).sort_values("f", kind="stable").reset_index(drop=True)
    for k_ in N0.columns:
        if k_ not in P_: P_[k_] = 1.0 if k_ == "sx" else np.nan
    return P_, licz_
B0, _ = gens(); print(f"\n##### {nm}: odtworzenie produkcji: moje {len(B0)}, wzor {len(N0)}", flush=True)
assert len(B0) == len(N0) and (B0.j.to_numpy() == N0.j.to_numpy()).all() and (B0.f.to_numpy() == N0.f.to_numpy()).all() and np.allclose(B0.r1.to_numpy(float), N0.r1.to_numpy(float), atol=1e-6), "short nie odtwarza produkcji"
print("odtworzone 1:1")
# --- na tych samych sygnalach produkcji: co by dal limit, a co przepadlo
rk = rokp(B0); rb = B0.r1.to_numpy(float); print("\nTE SAME SYGNALY (wynik % na wejscie, 23-24 | 25-26); od razu:", *(f"{rb[q_].mean():+.2f}" for q_ in (rk < 2025, rk >= 2025)))
for x in (0.0, .005, .01, .02, .03, .05):
    for w in (1, 4, 24):
        W_ = [jedno(int(j), int(t), x, w, False, .001)[0] for j, t in zip(B0.j, B0.ts)]; wp = np.array([q_ is not None for q_ in W_]); rl = np.array([q_[9] if q_ is not None else 0.0 for q_ in W_]); s_ = f"  limit +{x:.1%} {w:2d} h: weszlo {wp.mean():.0%}"
        for q_ in (rk < 2025, rk >= 2025): s_ += f" | weszly: limit {rl[wp & q_].mean():+.2f}, od razu {rb[wp & q_].mean():+.2f}; przepadle dalyby {rb[~wp & q_].mean():+.2f}; razem na sygnal {rl[q_].mean():+.2f}"
        print(s_, flush=True)
# --- caly ZBR
rok_h = pd.DatetimeIndex(idx).year.to_numpy()
def bieg1(P_, ziarno):
    """caly wierny ZBR; ziarno None = kolejnosc jak w danych, inaczej losowa kolejnosc monet w tej samej godzinie"""
    global ZE, ZF, REG
    if ziarno is not None: g = np.random.default_rng(ziarno).permutation(m); P_ = P_.iloc[np.lexsort((g[P_.j.to_numpy(int)], P_.f.to_numpy(int)))].reset_index(drop=True)
    TX["SNP"], TX["DEV"], TX["NOWY"] = SZ, Z, P_; ZE = ZF = True; REG = dict(prz=0.10); reset()
    try: W_, _, ro_, _ = portfel3(UBP, **POZ0)
    finally:
        ZE = ZF = False
        for k_, v_ in TX0.items(): TX[k_] = v_
    E = pd.Series(ro_, index=pd.DatetimeIndex(idx)).iloc[start:]; lt = (E.index[-1] - E.index[0]).days / 365.25; s = W_[W_.zr == "SHR"]; y = E.groupby(E.index.year).last(); y = (y / y.shift().fillna(START) - 1) * 100
    return dict(rok=((E.iloc[-1] / START) ** (1 / lt) - 1) * 100, sp=(E / E.cummax() - 1).min() * 100, SHR=s.usd.sum(), ile=len(s), wr=(s.usd > 0).mean() * 100, srw=(s.usd / s.wklad).mean() * 100, **{f"r{a}": y.get(a, np.nan) for a in (2023, 2024, 2025, 2026)})
WAR = [("OD RAZU (teraz)", {}), ("od razu, poslizg 0,3%", dict(posl=.003)), ("od razu, poslizg 0,5%", dict(posl=.005))] + [(f"limit +{x:.1%} {w} h", dict(x=x, w=w)) for x in (.005, .01, .02, .03) for w in (1, 4, 24)] + [(f"limit +{x:.1%} {w} h, potem rynek", dict(x=x, w=w, hyb=True)) for x in (.005, .01, .02) for w in (1, 4)]
RB = None; print("\nCALY ZBR (mediana z 12 kolejnosci monet; w nawiasie rozrzut; lepiej = ile z 12 kolejnosci lepszych od obecnego)")
for w_, a_ in WAR:
    P_, lc = gens(**a_); D_ = pd.DataFrame([bieg1(P_, z_) for z_ in range(12)]); d0 = bieg1(P_, None) if RB is None else None
    if RB is None: RB = D_; print(f"  kolejnosc jak w danych: {d0['rok']:.1f} / {d0['sp']:.1f}")
    q = D_.median(); print(f"  {w_:30s} {q.rok:6.1f} ({D_.rok.min():.0f}..{D_.rok.max():.0f}) / {q.sp:6.1f} | wobec teraz {(D_.rok - RB.rok).median():+5.1f}, lepiej {(D_.rok > RB.rok).sum()}/12, mniejszy spadek {(D_.sp > RB.sp).sum()}/12 | {q.r2023:.0f} {q.r2024:.0f} {q.r2025:.0f} {q.r2026:.0f} | shortow {q.ile:.0f}, trafnosc {q.wr:.0f}%, sr {q.srw:+.2f}%, SHR {q.SHR:+.0f} $ | limitem {lc[1]}/{lc[0]} ({time.time()-T28:.0f}s)", flush=True)
print(f"czas {time.time()-T28:.0f}s")
