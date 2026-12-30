#!/usr/bin/env python3
"""BLIZSZA 2. NOGA DEV - POTWIERDZENIE (30.12). Siatka odleglosci x0,25..1 i wagi 2. nogi; 60 par losowan (te same 70% wejsc); bez najlepszych 48-godzinnych zdarzen; wejscia, gdzie 2. noga i wyjscie wypadly w tej samej godzinie."""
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
ML = {"DEV": 1.0, "SNP": 1.0}; Q_ = "l2 = c0 * (1 - D), c0 * (1 - 1.5 * D)"; assert K_A.count(Q_) == 1 and K_Z.count(Q_) == 1; N_ = "l2 = c0 * (1 - D), c0 * (1 - (1 + .5 * ML['DEV']) * D)"; K_A, K_Z = K_A.replace(Q_, N_), K_Z.replace(Q_, N_)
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
            c0 = c[t, j]; l1, l2 = c0 - 2 * roz[t, j], c0 - (2 + ML['SNP']) * roz[t, j]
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

TX0 = {k_: v_ for k_, v_ in TX.items()}; SPB = json.load(open("spot_binance.json")); MI = np.array([str(x)[:7] for x in pd.DatetimeIndex(idx)]); OST = max(v[1] for v in SPB.values()); SP = np.zeros((n, m), bool)      # SP = ma spot; miesiac wejscia na liste liczony jeszcze jako "bez"
for j in range(m):
    s_ = kol[j][:-4]; v = next((SPB[x] for x in (s_, s_.removeprefix("1000000"), s_.removeprefix("1000"), s_.removeprefix("1M"), s_.removesuffix("2")) if x in SPB), None)
    if v: SP[:, j] = (MI > v[0]) & ((MI <= v[1]) | (v[1] >= OST))
pie = np.array([int(np.argmax(np.isfinite(c[:, j]))) for j in range(m)]); roczn = pd.DatetimeIndex(np.asarray(idx)[pie]).year.to_numpy(); print("monet bez spotu na koniec:", int((~SP[-1] & np.isfinite(c[-1])).sum()), "z", int(np.isfinite(c[-1]).sum()), flush=True)
def rokp(P_): return pd.DatetimeIndex(np.asarray(idx)[P_.f.to_numpy(int)]).year.to_numpy()
def bez(P_, M_=None): return ~(SP if M_ is None else M_)[P_.f.to_numpy(int) - 1, P_.j.to_numpy(int)]
def losowe(rg):
    k = np.arange(m)
    for y in np.unique(roczn): q = np.flatnonzero(roczn == y); k[q] = rg.permutation(q)
    return SP[:, k]

POD = []
for nm, u in {"L61": UNIW["L61"], "top60": UNIW["top60"], "top150": UNI0 & (rank <= 150)}.items():
    dv = {}
    for x in (1.0, .25, .35, .5, .6, .75, .9):
        ML["DEV"] = x; Z, tZ = zrobt(u, dev_z); dv[x] = utnij(Z, tZ).reset_index(drop=True); _M5.clear(); gc.collect()
    ML["DEV"] = 1.0; Z1 = dv[1.0]; assert all(len(q) == len(Z1) and (q.f.to_numpy() == Z1.f.to_numpy()).all() and (q.j.to_numpy() == Z1.j.to_numpy()).all() for q in dv.values()); R = []; b0 = f"{nm} BAZA"
    def run(w, D_, pelny=False):
        global ZE, ZF
        TX["SNP"] = SZ; ZE = ZF = True
        try: d = bieg2(w, D_, pelny=pelny)
        finally:
            ZE = ZF = False
            for k_, v_ in TX0.items(): TX[k_] = v_
        return d
    def dop(w, D_):
        d = run(f"{nm} {w}", D_, pelny=True) if w != "BAZA" else run(b0, D_, pelny=True); R.append(d); print(f"  {nm} {w}: {d['rocznie']} / {d['spadek']} | {d['r2023']} {d['r2024']} {d['r2025']} {d['r2026']} | sr 2. noga {D_.r2[D_.f2 >= 0].mean():+.1f}% trafiona {(D_.f2 >= 0).mean():.0%} ({time.time()-T28:.0f}s)", flush=True); return d
    B = dop("BAZA", Z1)
    for x in (.25, .35, .5, .6, .75, .9): dop(f"x{x}", dv[x])
    for x in (.5, .75):
        for w2 in (1.0, 1.5): dop(f"x{x} waga {w2}", dv[x].assign(w2=w2))
    dop("x1 waga 3", Z1.assign(w2=3.0))
    # ta sama godzina: 2. noga i wyjscie; ostroznie - taka 2. noga nie weszla
    for x in (1.0, .5): q = dv[x]; w_ = (q.f2 >= 0) & (q.f2 == q.ex); print(f"  2. noga w godzinie wyjscia x{x}: {w_.sum()} z {(q.f2 >= 0).sum()}, sr {q.r2[w_].mean():+.1f}%"); dop(f"x{x} bez takich", q.assign(f2=np.where(w_, -1, q.f2), r2=np.where(w_, np.nan, q.r2)))
    # zdarzenia: ktore 48-godzinne okna daja roznice (na wejsciach, w % stawki)
    g = Z1.f.to_numpy() // 48; dl = 2 * (dv[.5].r2.fillna(0) - Z1.r2.fillna(0)); G_ = dl.groupby(g).sum().sort_values(ascending=False); print(f"  {nm} roznica x0.5 na wejsciach: suma {G_.sum():.0f}, okien {len(G_)}, plus {(G_ > 0).sum()} minus {(G_ < 0).sum()}, 5 najlepszych {G_[:5].sum():.0f}, 5 najgorszych {G_[-5:].sum():.0f}; najlepsze:", [(str(idx[int(k_) * 48])[:10], round(float(v_))) for k_, v_ in G_[:5].items()])
    for ile in (3, 5, 10): t_ = ~np.isin(g, G_.index[:ile]); a, b = run("a", dv[.5][t_].reset_index(drop=True)), run("b", Z1[t_].reset_index(drop=True)); print(f"  bez {ile} najlepszych okien: x0.5 {a['rocznie']} / {a['spadek']} wobec {b['rocznie']} / {b['spadek']}", flush=True)
    rg = np.random.default_rng(31); L_ = []
    for _ in range(60):
        k_ = rg.random(len(Z1)) < .7; b = run("b", Z1[k_].reset_index(drop=True)); L_.append([(lambda a: (a["rocznie"] - b["rocznie"], a["spadek"] - b["spadek"]))(run("a", dv[x][k_].reset_index(drop=True))) for x in (.5, .75)])
    L_ = np.array(L_)
    for i_, x in enumerate((.5, .75)): v = L_[:, i_]; print(f"  {nm} pary x{x}: zysk mediana {np.median(v[:, 0]):+.1f} [5% {np.quantile(v[:, 0], .05):+.1f}, 95% {np.quantile(v[:, 0], .95):+.1f}], lepszy {(v[:, 0] > 0).sum()}/60; spadek mediana {np.median(v[:, 1]):+.1f}, mniejszy {(v[:, 1] > 0).sum()}/60 ({time.time()-T28:.0f}s)", flush=True)
    print(f"\n=== {nm} ==="); tab28(R, b0); gc.collect()
print(f"czas {time.time()-T28:.0f}s")
