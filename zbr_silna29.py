#!/usr/bin/env python3
"""DEV: WIEKSZA STAWKA W NAJLEPSZYCH WARUNKACH (29.12) — twardszy test kandydata z zbr_kalibr29: te same reguly na top60 / L61 / top150 (takze reguly wybrane na jednej liscie grane na innej), x1,25-2, kontrola: ta sama maska przesunieta w kolejnosci wejsc (zachowuje skupienie w czasie). Granice z 2023-24."""
exec(open("zbr_wsp29.py").read())
import gc, json
NIEK = set(json.load(open('nie_krypto_binance.json')))
_CL = {}
def zamk5(j):
    if j not in _CL:
        s = kol[j]; p_ = pliki.get(s[:-4] if s.endswith("USDT") else s); q = None if p_ is None else pd.read_parquet(p_, columns=["ms", "low", "close"])
        _CL[j] = None if q is None else (q.ms.to_numpy().astype(np.int64), None, q["low"].to_numpy(np.float32), q["close"].to_numpy(np.float32), None)
    return _CL[j]
def ogon(d, w, P_):
    TX["DEV"] = P_; reset(); W_, z_, ro_, _ = portfel3(UBP, **POZ0); E = pd.Series(ro_, index=pd.DatetimeIndex(idx)).iloc[start:]; d["najg_tydz"] = round(E.resample("W").last().pct_change().min() * 100, 1); d["calmar"] = round(d["rocznie"] / abs(d["spadek"]), 2); return d
KO28 += ["calmar", "zysk", "dd"]; rng = np.random.default_rng(8)
def zwrot(j, t, w):
    q = zamk5(int(j)); 
    if q is None: return np.nan
    k = np.searchsorted(q[0], t); return q[3][k - 1] / q[3][k - 1 - w] - 1 if k > w + 1 and t - q[0][k - 1] <= 600_000 else np.nan
def cechy6(P_):
    R_ = []
    for j, f, L in zip(P_.j.to_numpy(), P_.f.to_numpy(), P_.e1.to_numpy()):
        q = zamk5(int(j)); a, e = np.searchsorted(q[0], ms_h[f]), np.searchsorted(q[0], ms_h[f] + 3600_000); t_ = np.flatnonzero(q[2][a:e] <= L)
        if not len(t_) or a + t_[0] < 60: R_.append((np.nan,) * 6 + (-1,)); continue
        k_ = a + int(t_[0]); t = q[0][k_]; w8 = np.flatnonzero(q[3][max(k_ - 288, 0):k_] >= L * 1.08); m8 = 5.0 * (min(k_, 288) - w8[-1]) if len(w8) else 1440.0
        g4 = szer = 0.0
        R_.append((m8, g4, szer, zwrot(jb, t, 4), L / q[3][k_ - 4] - 1, pd.Timestamp(t, unit="ms").hour, k_))
    return pd.DataFrame(R_, columns=["m8", "g4", "szer", "btc20", "mon20", "godz", "k"])
KO28 += ["calmar", "zysk", "dd"]; rng = np.random.default_rng(29); print("KROK teraz:", KROK); KROK0 = KROK
TPD = {}; ZASTAP = "wolna[j] = rozlicz(j, f, l1, l2, sk) + 1"; assert KOD3.count(ZASTAP) == 1; K_A = KOD3.replace(ZASTAP, "TPD[(int(j), int(f))] = ex_ - 25; " + ZASTAP)
A1_ = K_A.index("    for t in range(start, n - 130):"); A2_ = K_A.index("    P = pd.DataFrame(out", A1_)
K_Z = K_A[:A1_] + """    for j in range(m):
        g = np.flatnonzero(G[start:n - 130, j]) + start; df = zf = 0
        while len(g):
            p = np.searchsorted(g, df)
            if p >= len(g): break
            t = int(g[p]); _, l1, l2 = zlec(t, j)
            if not l1 > 0: df = t + 1; continue
            hit = np.flatnonzero(l[t + 1:t + 25, j] <= l1); a = max(t + 1, zf)
            if a <= t + 24:
                hz = np.flatnonzero(l[a:t + 25, j] <= l1 * (1 - PENL / 100))
                if len(hz):
                    f = a + int(hz[0]); e = min(l1, o[f, j]) if a > t + 1 and f == a and np.isfinite(o[f, j]) else l1
                    TPD[(int(j), int(f))] = t; zf = rozlicz(j, f, e, l2, sk) + 1; licz["siat"] += 1
            df = t + 1 + int(hit[0]) + 48 if len(hit) else t + 24
    out.sort(key=lambda q: q[2])
""" + K_A[A2_:]
D_TEST = {}; exec(K_A, globals()); dev_a = dev_wierny; exec(K_Z, globals()); dev_z = dev_wierny
def zrobt(u, fn):
    global dev_wierny
    dev_wierny = fn; TPD.clear(); A = zrob(u); return A, np.array([TPD[(int(a), int(b))] for a, b in zip(A.j, A.f)])
def utnij(A, tp): return A.assign(f2=np.where((A.f2 >= 0) & (A.f2 <= tp + 24), A.f2, -1))
SN0 = TX["SNP"].copy()
def snp(zywy):
    S = UNI0 & np.isfinite(c) & np.isfinite(roz) & (POZ >= 2) & (PC0 >= .40) & ZM & SZER; wl, zf = np.zeros(m, np.int64), np.zeros(m, np.int64); out, tp = [], []
    for t in range(start, n - 130):
        kand = np.flatnonzero(S[t] & (wl <= t))
        if not len(kand): continue
        kand = kand[np.argsort(-RP[t, kand])][:3]
        for j in kand:
            c0 = c[t, j]; l1, l2 = c0 - 2 * roz[t, j], c0 - 3 * roz[t, j]
            if l1 <= 0: wl[j] = t + (1 if zywy else 25); continue
            sg = l[t + 1:t + 25, j]; hit = np.flatnonzero(sg <= l1)
            if zywy: wl[j] = t + 1 + int(hit[0]) + 24 if len(hit) else t + 24
            a = max(t + 1, zf[j]) if zywy else t + 1; hz = np.flatnonzero(l[a:t + 25, j] <= l1 * (1 - PENL / 100)) if a <= t + 24 else []
            if not len(hz):
                if not zywy: wl[j] = t + 25
                continue
            f = a + int(hz[0]); e1 = min(l1, o[f, j]) if zywy and a > t + 1 and f == a and np.isfinite(o[f, j]) else l1
            ex = min(f + 24, n - 1); ll = l[f:ex + 1, j]; cc = c[f:ex + 1, j]; ok = np.isfinite(cc)
            if not ok.all(): q2 = int(np.argmin(ok)); ll, cc = ll[:q2], cc[:q2]
            if len(cc) == 0: zf[j] = f + 1; wl[j] = max(wl[j], f + 1); continue
            d2 = np.flatnonzero(ll <= l2 * (1 - PENL / 100)) if l2 > 0 else []; f2 = f + int(d2[0]) if len(d2) else -1
            if zywy and f2 > t + 24: f2 = -1
            ex = f + len(cc) - 1; wyj = cc[-1]; sr = 3 / (1 / e1 + 2 / l2) if zywy and f2 >= 0 else (e1 + 2 * l2) / 3 if f2 >= 0 else e1
            if wyj < sr:
                bk = np.flatnonzero(h[ex + 1:ex + 25, j] >= sr)
                if len(bk): ex = ex + 1 + int(bk[0]); wyj = sr
                else:
                    cz = c[ex + 1:ex + 25, j]; cz = cz[np.isfinite(cz)]
                    if len(cz): ex = ex + len(cz); wyj = cz[-1]
            r1 = (wyj / e1 - 1) * 100 - KOSZT - float(FRc[min(ex + 1, n), j] - FRc[f, j]) * 100; r2 = ((wyj / l2 - 1) * 100 - KOSZT - float(FRc[min(ex + 1, n), j] - FRc[f2, j]) * 100) if f2 >= 0 else np.nan
            out.append(("SNP", j, f, f2, ex, e1, l2, 2.0, wyj, r1, r2)); tp.append(t); zf[j] = ex + 1
            if not zywy: wl[j] = ex + 1
    P = pd.DataFrame(out, columns=["zr", "j", "f", "f2", "ex", "e1", "e2", "w2", "wyj", "r1", "r2"]); k_ = np.argsort(P.f.to_numpy(), kind="stable"); return P.iloc[k_].reset_index(drop=True), np.array(tp)[k_]
SA, ta = snp(False); SZ, tz = snp(True); print(f"SNP: z testu {len(SN0)}, moja kopia testu {len(SA)}, zywy {len(SZ)}; 2. noga test {np.mean(SA.f2 >= 0):.0%}, zywy {np.mean(SZ.f2 >= 0):.0%}; sr 1. nogi {SN0.r1.mean():+.2f} / {SA.r1.mean():+.2f} / {SZ.r1.mean():+.2f}", flush=True)
S1 = "if u1 <= 0 or ekspo[zr] + u1 > lim: continue"; S2 = "ekspo[zr] + u2 <= "
for a_ in (S1, S2):
    if SRC.count(a_) != 1: print("KOTWICA", a_, SRC.count(a_)); print(SRC); raise SystemExit(1)
SRC_Z = SRC.replace(S1, """if ZE and zr in ("DEV", "SNP"):
            wol = min(lim - ekspo[zr], saldo * (1 - REZ) - sum(ekspo.values()))
            if u1 > wol + 1e-9:
                if u1 * .25 > wol: ZL["brak"] = ZL.get("brak", 0) + 1; continue
                u1 *= .25; nx *= .25; ZL["cwiartka"] = ZL.get("cwiartka", 0) + 1
        """ + S1).replace(S2, "(-1e9 if ZF else ekspo[zr]) + u2 <= ")
ZE = ZF = False; ZL = {}; exec(SRC_Z, globals())
KO28 += ["DEVn", "cwiartka", "brak"]
def strefa(P_):
    """gorsza granica: gdy zadna wczesniejsza swieca 5m od wystawienia nie zeszla do limitu +8%, zlecenie staje dopiero od nastepnej swiecy 5m (cena: nizsza z limitu i zamkniecia)"""
    r1, e1, zyje, zm = P_.r1.to_numpy().copy(), P_.e1.to_numpy().copy(), np.ones(len(P_), bool), 0
    for i, (j, f, L, tp) in enumerate(zip(P_.j, P_.f, P_.e1, P_.tp)):
        q = zamk5(int(j))
        if q is None: continue
        a, b, z = np.searchsorted(q[0], ms_h[int(tp) + 1]), np.searchsorted(q[0], ms_h[int(f)]), np.searchsorted(q[0], ms_h[min(int(tp) + 25, n - 1)]); t_ = np.flatnonzero(q[2][b:z] <= L)
        if not len(t_): continue
        k = b + int(t_[0])
        if k > a and q[2][a:k].min() <= L * 1.08: continue
        zm += 1; d = np.flatnonzero(q[2][k + 1:min(z, k + 13)] <= L)
        if not len(d): zyje[i] = False; continue
        e = min(L, float(q[3][k])) if d[0] == 0 else L; fund = (P_.wyj.iat[i] / L - 1) * 100 - r1[i]; e1[i] = e; r1[i] = (P_.wyj.iat[i] / e - 1) * 100 - fund
    print(f"   strefa: {len(P_)} wejsc, w jednej swiecy 5m przez cala strefe {zm}, przepada {np.sum(~zyje)}; sr wynik przepadlych {P_.r1.to_numpy()[~zyje].mean() if (~zyje).any() else 0:+.1f}%", flush=True); return P_.assign(r1=r1, e1=e1)[zyje].reset_index(drop=True)
def papier(P_, kier=1):
    """zwrot kosztu 0,2 -> 0,137 i bez fundingu"""
    f1 = kier * (P_.wyj / P_.e1 - 1) * 100 - .137; r2 = (P_.wyj / P_.e2 - 1) * 100 - .137 if "e2" in P_ else np.nan
    return P_.assign(r1=f1, r2=np.where(P_.f2 >= 0, r2, np.nan))

import itertools
KO28 += ["SHRn"]; f32 = lambda a: np.asarray(a, np.float32); cD = pd.DataFrame(c); zm_ = lambda q: f32(cD / cD.shift(q) - 1); sr_ = lambda q: f32(cD / cD.rolling(q, min_periods=int(q * .8)).mean() - 1)
hi7, lo7_ = pd.DataFrame(h).rolling(168, min_periods=120).max().to_numpy(), pd.DataFrame(l).rolling(168, min_periods=120).min().to_numpy(); hi2, lo2 = pd.Series(h[:, jb]).rolling(48).max().to_numpy(), pd.Series(l[:, jb]).rolling(48).min().to_numpy()
T100 = UNI0 & (rank <= 100); rr = np.vstack([np.full((1, m), np.nan, np.float32), c[1:] / c[:-1] - 1]).clip(-.5, .5); mk = np.nanmean(np.where(np.vstack([T100[:1] * False, T100[:-1]]), rr, np.nan), axis=1); IN = np.cumprod(1 + np.nan_to_num(mk)); wst = lambda a, q: np.concatenate([np.full(q, np.nan), a[q:] / a[:-q] - 1])
z7, z30 = zm_(168), zm_(720); bt = c[:, jb].astype(float); B_ = lambda a: np.repeat(f32(a)[:, None], 1, 1)
sd7 = f32(pd.DataFrame(rr).rolling(168, min_periods=120).std()); sd1 = f32(pd.DataFrame(rr).rolling(24, min_periods=20).std()); vD = pd.DataFrame(v); ob_ = f32(vD.rolling(24, min_periods=20).sum() / (vD.rolling(720, min_periods=400).sum() / 30)); del vD
F3 = np.vstack([np.full((72, m), np.nan, np.float32), FRc[72:n] - FRc[:n - 72]])
X = {"zmiana 24 h": zm_(24), "zmiana 7 dni": z7, "zmiana 30 dni": z30, "srednia 7 dni": sr_(168), "srednia 20 dni": sr_(480), "srednia 50 dni": sr_(1200), "miejsce w pudle 7 dni": f32((c - lo7_) / (hi7 - lo7_)), "sila do BTC 7 dni": f32(z7 - z7[:, [jb]]), "sila do BTC 30 dni": f32(z30 - z30[:, [jb]]),
     "zmiennosc 7 dni": sd7, "zmiennosc doba/tydzien": sd1 / sd7, "obrot doba/miesiac": ob_, "funding 3 dni": F3}
Y1 = {"BTC 24 h": wst(bt, 24), "BTC 7 dni": wst(bt, 168), "BTC do sredniej 50 dni": bt / pd.Series(bt).rolling(1200, min_periods=900).mean().to_numpy() - 1, "BTC w pudle 48 h": (bt - lo2) / (hi2 - lo2), "BTC szerokosc pudla": hi2 / lo2 - 1, "rynek 24 h": wst(IN, 24), "rynek 7 dni": wst(IN, 168), "rynek 30 dni": wst(IN, 720), "ile monet nad srednia 20 dni": np.nanmean(np.where(T100, (X["srednia 20 dni"] > 0).astype(np.float32), np.nan), axis=1), "BTC zmiennosc 7 dni": sd7[:, jb]}
CE = [*X, *Y1]
def cechy(P_): t_, j_ = P_.f.to_numpy(int) - 1, P_.j.to_numpy(int); return pd.DataFrame({**{k_: a_[t_, j_] for k_, a_ in X.items()}, **{k_: a_[t_] for k_, a_ in Y1.items()}}, index=P_.index)
def rokp(P_): return pd.DatetimeIndex(np.asarray(idx)[P_.f.to_numpy(int)]).year.to_numpy()
def stany(P_, Q_=None):
    """kazda cecha na 5 rownych czesci, granice z 2023-24"""
    C_ = cechy(P_); a_ = rokp(P_) < 2025; return {k_: np.where(C_[k_].notna(), np.searchsorted(np.nanquantile(C_[k_][a_], [.2, .4, .6, .8]), C_[k_].fillna(0)), -1) for k_ in CE}
def nz(k_, q): return f"{k_} {'najnizej' if q == 0 else 'nisko' if q == 1 else 'srednio' if q == 2 else 'wysoko' if q == 3 else 'najwyzej'}"
def tabela(P_, nm):
    S_ = stany(P_); a_ = rokp(P_) < 2025; r_ = P_.r1.to_numpy(); tyg = P_.f.to_numpy() // 168; print(f"\n--- {nm}: wejsc {len(P_)} ({a_.sum()} | {(~a_).sum()}), sr wynik {r_[a_].mean():+.2f}% | {r_[~a_].mean():+.2f}%; wynik wg piatych czesci cechy 23-24 | 25-26")
    for k_ in CE:
        fa, fb = ([round(float(r_[w_ & (S_[k_] == q)].mean()), 1) if (w_ & (S_[k_] == q)).sum() > 9 else None for q in range(5)] for w_ in (a_, ~a_)); ok = [q for q in range(5) if fa[q] is not None and fb[q] is not None]; zg = np.corrcoef([fa[q] for q in ok], [fb[q] for q in ok])[0, 1] if len(ok) > 2 else np.nan; print(f"   {k_:30} {fa} | {fb} | zgodnosc {zg:+.2f}")
    W_ = []
    zb = [((k_, q),) for k_ in CE for q in range(5)] + [((k1, q1), (k2, q2)) for k1, k2 in itertools.combinations(CE, 2) for q1 in range(5) for q2 in range(5)]
    for w_ in zb:
        M_ = np.logical_and.reduce([S_[k_] == q for k_, q in w_]); x_ = M_ & a_
        if x_.sum() < max(30, .04 * a_.sum()) or len(np.unique(tyg[x_])) < 12: continue
        u_ = pd.Series(r_[x_] - r_[a_ & ~M_].mean()).groupby(tyg[x_]).sum(); t_ = u_.sum() / np.sqrt((u_ ** 2).sum()); y_ = M_ & ~a_; W_.append((t_, " + ".join(nz(*q) for q in w_), M_, r_[x_].mean(), r_[y_].mean() if y_.sum() else np.nan, x_.sum(), y_.sum(), r_[~a_ & ~M_].mean()))
    W_.sort(key=lambda q: q[0]); print("   stanow", len(W_), "| najgorsze i najlepsze w 23-24 -> 25-26 (wobec reszty)")
    for q in W_[:6] + W_[-6:][::-1]: print(f"     t {q[0]:+.1f} {q[1]}: {q[3]:+.2f}% (n {q[5]}) -> {q[4]:+.2f}% (n {q[6]}), reszta {q[7]:+.2f}%")
    n20 = lambda L_: np.nanmean([q[4] - q[7] for q in L_]); print(f"   20 najgorszych potem {n20(W_[:20]):+.2f} pkt wobec reszty, 20 najlepszych {n20(W_[-20:]):+.2f} pkt; korelacja 23-24 z 25-26 po wszystkich stanach {pd.Series([q[3] for q in W_]).rank().corr(pd.Series([q[4] for q in W_]).rank()):+.2f}", flush=True); return W_
def shorty(M_, tp=.10, sl=.15, H_=168):
    """jak short3: wejscie na otwarciu t+1, cel, stop (stop pierwszy), koniec po H_"""
    out = []
    for j in range(m):
        if j == jb: continue
        last = -1
        for t in np.flatnonzero(M_[:, j]):
            if t <= last or t < start or t >= n - 60 or not np.isfinite(o[t + 1, j]): continue
            e, f = float(o[t + 1, j]) * .999, t + 1; ex = min(f + H_ - 1, n - 1); ll, hh, cc = l[f:ex + 1, j], h[f:ex + 1, j], c[f:ex + 1, j]; ok = np.isfinite(cc)
            if not ok.all(): q = int(np.argmin(ok)); ll, hh, cc = ll[:q], hh[:q], cc[:q]
            if not len(cc): continue
            a_, b_ = np.flatnonzero(ll <= e * (1 - tp)), np.flatnonzero(hh >= e * (1 + sl)); ka, kb = (int(a_[0]) if len(a_) else 10 ** 9), (int(b_[0]) if len(b_) else 10 ** 9)
            if kb <= ka and kb < 10 ** 9: exx = f + kb; st = e * (1 + sl); wyj = max(st, float(o[exx, j])) * 1.001 if kb > 0 and np.isfinite(o[exx, j]) else st * 1.001; pw = "stop"
            elif ka < 10 ** 9: exx = f + ka; wyj = e * (1 - tp); pw = "cel"
            else: exx = f + len(cc) - 1; wyj = float(cc[-1]); pw = "czas"
            r = (1 - wyj / e) * 100 - KOSZT + float(FRc[exx + 1, j] - FRc[f, j]) * 100; out.append(dict(zr="SHR", j=j, f=f, f2=-1, ex=exx, e1=e, e2=np.nan, w2=0.0, wyj=wyj, r1=r, r2=np.nan, powod=pw)); last = exx
    P_ = pd.DataFrame(out); Q_ = TX0["NOWY"]
    for k_ in Q_.columns:
        if k_ not in P_: P_[k_] = 1.0 if k_ == "sx" else np.nan
    return P_[list(Q_.columns)].sort_values("f", kind="stable").reset_index(drop=True)
TX0 = {k_: v_ for k_, v_ in TX.items()}; U0_ = dict(UBP); BR, BZ = X["sila do BTC 7 dni"], z30
WZ = {"C odbicie przy sredniej 50 dni": (BZ < -.10) & (BR > .05) & (np.abs(X["srednia 50 dni"]) <= .03), "B odbicie nad srednia 20 dni": (BZ < -.10) & (BR > .05) & (X["srednia 20 dni"] > .02), "E odbicie + rynek w gore": (BZ < -.10) & (BR > .05) & (f32(Y1["rynek 7 dni"])[:, None] > .04)}
WZ = {k_: shorty(v_ & T100) for k_, v_ in WZ.items()}; N0 = TX0["NOWY"]
for k_, v_ in {"obecne shorty": N0, **WZ}.items(): y_ = rokp(v_); print(k_, len(v_), f"sr {v_.r1.mean():+.2f}% WR {(v_.r1 > 0).mean():.0%}", {int(q): round(float(v_.r1[y_ == q].mean()), 2) for q in np.unique(y_)})
def lacz(*L_): return pd.concat(L_).sort_values("f", kind="stable").reset_index(drop=True)

REG_ = {"szerokie pudlo BTC (A)": [[("BTC szerokosc pudla", 4)]], "przy szczycie 7 dni + spokojna doba (B)": [[("miejsce w pudle 7 dni", 4), ("zmiennosc doba/tydzien", 0)]], "mocna 30 dni + spokojna doba (C)": [[("zmiana 30 dni", 4), ("zmiennosc doba/tydzien", 0)]],
        "ZESTAW top60 (A,B,C)": [[("BTC szerokosc pudla", 4)], [("miejsce w pudle 7 dni", 4), ("zmiennosc doba/tydzien", 0)], [("zmiana 30 dni", 4), ("zmiennosc doba/tydzien", 0)]],
        "wysoko nad srednia 50 dni (D)": [[("srednia 50 dni", 4)]], "mocna 7 dni (E)": [[("zmiana 7 dni", 4)]], "mocna 30 dni (F)": [[("zmiana 30 dni", 4)]], "przy szczycie 7 dni (G)": [[("miejsce w pudle 7 dni", 4)]],
        "ZESTAW L61 (D lub E)": [[("srednia 50 dni", 4)], [("zmiana 7 dni", 4)]], "mocna: 2 z 4 (D,E,F,G)": "2z4", "obie strony: BTC doba skrajnie w dol": [[("BTC 24 h", 0)]], "rynek doba skrajnie w dol": [[("rynek 24 h", 0)]]}
def maska(P_, w_):
    S_ = stany(P_)
    if w_ == "2z4": return sum((S_[k_] == 4).astype(int) for k_ in ("srednia 50 dni", "zmiana 7 dni", "zmiana 30 dni", "miejsce w pudle 7 dni")) >= 2
    return np.logical_or.reduce([np.logical_and.reduce([S_[k_] == q for k_, q in x_]) for x_ in w_])
PODS = []
for nm, u in {"top60": UNIW["top60"], "L61": UNIW["L61"], "top150": UNI0 & (rank <= 150)}.items():
    Z, tZ = zrobt(u, dev_z); _M5.clear(); gc.collect(); ZU = utnij(Z, tZ).reset_index(drop=True); R = []; b0 = f"{nm} BAZA"; a_ = rokp(ZU) < 2025; r_ = ZU.r1.to_numpy(); sx_ = ZU.sx.to_numpy(float)
    def run(w, D_=ZU, pelny=False):
        global ZE, ZF
        TX["SNP"] = SZ; ZE = ZF = True
        try: d = bieg2(w, D_, pelny=pelny)
        finally:
            ZE = ZF = False
            for k_, v_ in TX0.items(): TX[k_] = v_
        return d
    B = run(b0); R.append(B); print(f"\n################ {nm} BAZA {B['rocznie']} / {B['spadek']} | {B['r2023']} {B['r2024']} {B['r2025']} {B['r2026']}", flush=True)
    for w_, k_ in REG_.items():
        M_ = maska(ZU, k_); gr = lambda q: ZU.assign(sx=sx_ * np.where(q, 1.5, 1.0)); d = run(f"{nm} {w_} x1,5", gr(M_)); R.append(d); rg = np.random.default_rng(6)
        L_ = pd.DataFrame([run("los", gr(np.roll(M_, int(s_)))) for s_ in rg.integers(len(M_) // 20, len(M_) - len(M_) // 20, 30)]); oos = lambda x: np.log1p(x.r2025 / 100) + np.log1p(x.r2026 / 100); od = np.log1p(d["r2025"] / 100) + np.log1p(d["r2026"] / 100)
        inne = [run(f"{nm} {w_} x{x_}", ZU.assign(sx=sx_ * np.where(M_, x_, 1.0))) for x_ in (1.25, 2.0)]; f_ = lambda q: f"{r_[q].mean():+.1f}% (n {q.sum()})" if q.sum() else "-"
        print(f"  {w_} [{M_.mean():.0%} wejsc]: wynik wejsc 23-24 {f_(M_ & a_)} wobec {f_(~M_ & a_)}, 25-26 {f_(M_ & ~a_)} wobec {f_(~M_ & ~a_)}\n      x1,5: {d['rocznie']} / {d['spadek']} | {d['r2023']} {d['r2024']} {d['r2025']} {d['r2026']}; x1,25: {inne[0]['rocznie']} / {inne[0]['spadek']}; x2: {inne[1]['rocznie']} / {inne[1]['spadek']}; losowo mediana {L_.rocznie.median():.1f} / {L_.spadek.median():.1f}, bije {(d['rocznie'] > L_.rocznie).sum()}/30, w samych 25-26 {(od > oos(L_)).sum()}/30 ({time.time()-T28:.0f}s)", flush=True)
        PODS.append((w_, nm, round(d["rocznie"] - B["rocznie"], 1), round(d["spadek"] - B["spadek"], 1), round(d["rocznie"] - L_.rocznie.median(), 1), int((d["rocznie"] > L_.rocznie).sum()), int((od > oos(L_)).sum())))
    print(f"\n=== {nm} ==="); tab28(R, b0); gc.collect()
Q_ = pd.DataFrame(PODS, columns=["regula", "lista", "zysk_pkt", "spadek_pkt", "ponad_los", "bije30", "bije30_2526"]); print("\nPODSUMOWANIE"); print(Q_.pivot(index="regula", columns="lista").to_string()); print(f"czas {time.time()-T28:.0f}s")
