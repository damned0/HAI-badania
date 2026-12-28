#!/usr/bin/env python3
"""WIERNOSC TESTU (29.12): zasada po zasadzie, test kontra kod zywego HAI (zbiorcza.py, doktryna_atr.py, risk/engine). Kazda roznica osobno i wszystkie razem.
a) 2. noga DEV do 24 h od WYSTAWIENIA; b) to samo SNP; c) DEV: zlecenia stawia osobna instancja, ktora po wlasnym wypelnieniu milczy 48 h (ZBR po +30% nie dostaje od razu nowego);
niewypelnione odnawia po 24, nie 25 h; d) SNP tak samo (24 h) i kolejnosc wg liczby warunkow; e) pierwsze nogi DEV/SNP mieszcza sie w 70% CALEGO salda (nie tylko koszyka), a gdy brak miejsca
wchodza za 1/4 stawki; f) 2. noga nie patrzy na pulap koszyka; g) strefa 8%: zlecenie staje dopiero po zblizeniu (granica gorsza, 5 min). Osobno koszty papieru (0,137%, bez fundingu)."""
exec(open("zbr_wsp29.py").read())
import gc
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
        kand = kand[np.lexsort((-RP[t, kand], -POZ[t, kand])) if zywy else np.argsort(-RP[t, kand])][:3]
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
for nm, u in {"L61": UNIW["L61"], "top60": UNIW["top60"], "top150": UNI0 & (rank <= 150)}.items():
    A, tA = zrobt(u, dev_a); Z, tZ = zrobt(u, dev_z); _M5.clear(); gc.collect(); A = A.assign(tp=tA); Z = Z.assign(tp=tZ); R = []; w0 = f"{nm} STARY TEST"
    kl = lambda P_: set(zip(P_.j.tolist(), P_.f.tolist())); print(f"\n##### {nm}: wejsc DEV test {len(A)}, zywy {len(Z)}, wspolnych {len(kl(A) & kl(Z))}; sr 1. nogi {A.r1.mean():+.2f} / {Z.r1.mean():+.2f}; tylko w tescie {A.r1[[k not in kl(Z) for k in zip(A.j.tolist(), A.f.tolist())]].mean():+.2f}, tylko zywy {Z.r1[[k not in kl(A) for k in zip(Z.j.tolist(), Z.f.tolist())]].mean():+.2f}", flush=True)
    def d_(w, P_, S_=None, ze=False, zf_=False, pap=False):
        global ZE, ZF
        ZE, ZF = ze, zf_; z0 = {k_: v_ for k_, v_ in TX.items()}; TX["SNP"] = SN0 if S_ is None else S_
        if pap:
            TX["SNP"] = papier(TX["SNP"]); P_ = papier(P_)
            for k_ in ("NOW", "TRD"): TX[k_] = papier(TX[k_])
            q = TX["NOWY"]; TX["NOWY"] = q.assign(r1=(1 - q.wyj / q.e1) * 100 - .137)
        ZL.clear(); d = dodaj(R, f"{nm} {w}", P_); ile = dict(ZL); d["DEVn"] = len(P_); d["calmar"] = round(d["rocznie"] / abs(d["spadek"]), 2)
        ZL.clear(); TX["DEV"] = P_; W_, _, _ = rowno(); d["cwiartka"], d["brak"] = ZL.get("cwiartka", 0), ZL.get("brak", 0)
        for k_, v_ in z0.items(): TX[k_] = v_
        ZE = ZF = False; return d
    AU, ZU = utnij(A, tA), utnij(Z, tZ); SAU = SA.assign(f2=np.where((SA.f2 >= 0) & (SA.f2 <= ta + 24), SA.f2, -1))
    d_("STARY TEST", A); d_("a) 2. noga DEV 24 h", AU); d_("b) 2. noga SNP 24 h", A, SAU); d_("c) DEV osobna instancja", Z); d_("d) SNP osobna instancja (z b)", A, SZ); d_("e) 70% calosci + 1/4 stawki", A, ze=True); d_("f) 2. noga bez pulapu koszyka", A, zf_=True)
    d_("a+b+c+d", ZU, SZ); d_("WIERNY a-f", ZU, SZ, True, True); ZS = strefa(ZU); d_("WIERNY + strefa (gorsza granica)", ZS, SZ, True, True); d_("WIERNY, koszty jak na papierze", ZU, SZ, True, True, True); d_("WIERNY + strefa, koszty jak na papierze", ZS, SZ, True, True, True); _CL.clear(); gc.collect()
    print(f"\n=== {nm} ==="); tab28(R, w0)
print(f"czas {time.time()-T28:.0f}s")
