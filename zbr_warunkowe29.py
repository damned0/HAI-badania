#!/usr/bin/env python3
"""STREFA ZLECEN (29.12): dzis zlecenie DEV/SNP staje na gieldzie dopiero, gdy cena zejdzie do 8% nad poziom. Co przy 4/12/16/20/30% i gdy stoi od razu? Swiece 1m GATE (oficjalne
archiwum 2023-01..2026-11), poziomy skalowane do ceny Gate z chwili wystawienia, zasady staniecia/zejscia/wypelnienia jak _gielda/_dotyk/_cena_wyk w zbiorcza.py, przebicie 0,2%.
STOJACE ZLECENIA BLOKUJA PIENIADZE (jak na zywo). Krok 1 (WYBOR=zlecenia) lista zlecen, krok 2 strefa29_gate.py na miesiac, krok 3 (WYBOR=portfel). Koszty 0,2% + funding."""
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
import os, glob
WYB = os.environ.get("WYBOR", ""); STREFY = (.04, .08, .12, .16, .20, .30, 9.0); LISTY = {"L61": UNIW["L61"], "top60": UNIW["top60"], "top150": UNI0 & (rank <= 150)}
def zlec_dev(u):
    ustaw(u); G = UNI & np.isfinite(c) & np.isfinite(roz) & (PC >= .70); wroc(); out = []
    for j in range(m):
        g = np.flatnonzero(G[start:n - 130, j]) + start; df = 0
        while len(g):
            p = np.searchsorted(g, df)
            if p >= len(g): break
            t = int(g[p]); D = min(max(.14, 1.5 * rp[t, j]), .9)
            if not np.isfinite(D) or D >= .9: df = t + 1; continue
            L = c[t, j] * (1 - D); hit = np.flatnonzero(l[t + 1:t + 25, j] <= L); out.append((j, t, L, c[t, j] * (1 - 1.5 * D))); df = t + 1 + int(hit[0]) + 48 if len(hit) else t + 24
    return pd.DataFrame(out, columns=["j", "t", "l1", "l2"])
def zlec_snp():
    S = UNI0 & np.isfinite(c) & np.isfinite(roz) & (POZ >= 2) & (PC0 >= .40) & ZM & SZER; wl = np.zeros(m, np.int64); out = []
    for t in range(start, n - 130):
        k_ = np.flatnonzero(S[t] & (wl <= t))
        for j in k_[np.argsort(-RP[t, k_])][:3]:
            a, b = c[t, j] - 2 * roz[t, j], c[t, j] - 3 * roz[t, j]
            if a <= 0: wl[j] = t + 1; continue
            hit = np.flatnonzero(l[t + 1:t + 25, j] <= a); wl[j] = t + 1 + int(hit[0]) + 24 if len(hit) else t + 24; out.append((j, t, a, b))
    return pd.DataFrame(out, columns=["j", "t", "l1", "l2"])
ZD = {k_: zlec_dev(u) for k_, u in LISTY.items()}; ZS_ = zlec_snp()
if WYB == "zlecenia":
    a = pd.concat([d.assign(zr="DEV") for d in ZD.values()]).drop_duplicates(["j", "t"]); a = pd.concat([a, ZS_.assign(zr="SNP")], ignore_index=True)
    a["coin"] = [kol[int(j)][:-4] for j in a.j]; a["c0"] = c[a.t.to_numpy(), a.j.to_numpy()]; a["t0"] = ms_h[a.t.to_numpy()] // 1000 + 3600; a["mies"] = pd.to_datetime(a.t0, unit="s").dt.strftime("%Y%m"); a.to_parquet("zl.parquet", index=False)
    print({k_: len(d) for k_, d in ZD.items()}, "SNP", len(ZS_), "razem", len(a), "monet", a.coin.nunique()); raise SystemExit
F = pd.concat([pd.read_parquet(f) for f in glob.glob("tab/**/w_*.parquet", recursive=True)], ignore_index=True); I = pd.concat([pd.read_parquet(f) for f in glob.glob("tab/**/i_*.parquet", recursive=True)], ignore_index=True); O_ = pd.concat([pd.read_parquet(f) for f in glob.glob("tab/**/o_*.parquet", recursive=True)], ignore_index=True)
MAM = set(zip(O_.zr, O_.j, O_.t)); print("zlecen z danymi Gate", len(MAM)); WF = {}
for q in F.itertuples(index=False): WF[(q.zr, q.j, q.t, round(q.X, 2), q.i)] = (q.k, q.p, q.k2, q.p2)
IV = {}
for q in I.itertuples(index=False): IV.setdefault((q.zr, q.j, q.t, round(q.X, 2)), []).append((q.a, q.b))
KZ = KOD3[KOD3.index("    def rozlicz("):KOD3.index("    for t in range(start, n - 130):")]; import textwrap
out = []; licz = {}; exec(textwrap.dedent(KZ), globals())
def fun(j, a, b): return float(FRc[min(b + 1, n), j] - FRc[a, j]) * 100
def tx(Z, zr, X):
    """transakcje ZBR + kiedy zlecenia staly; wiersze niewypelnione tylko dla blokady pieniedzy"""
    global WY
    WY = dict(H=60, AKT=0, TRL=0, TP=0.30, T1=0, P1=0); W = []; zf = {}; X = round(X, 2)
    for j, t, l1, l2 in zip(Z.j.to_numpy(), Z.t.to_numpy(), Z.l1.to_numpy(), Z.l2.to_numpy()):
        j, t = int(j), int(t)
        if (zr, j, t) not in MAM: continue
        a = max(t + 1, zf.get(j, 0)); iv = [(t + 1 + p / 60, t + 1 + q / 60) for p, q in IV.get((zr, j, t, X), [])]; iv = [(max(p, a), q) for p, q in iv if q > a]
        w = WF.get((zr, j, t, X, a - t - 1)) if a <= t + 24 else None
        if w is None:
            if iv: W.append((zr, j, int(iv[0][0]), -1, int(iv[-1][1]), l1, l2, 2., l1, np.nan, np.nan, 1., 0, -1., -1., iv))
            continue
        k, p, k2, p2 = w; f = t + 1 + int(k) // 60; e = l1 * p; f2 = t + 1 + int(k2) // 60 if k2 >= 0 else -1; e2 = l2 * p2 if k2 >= 0 else l2; ff = t + 1 + k / 60; iv = [(p_, min(q_, ff)) for p_, q_ in iv if p_ < ff]
        if zr == "DEV":
            out.clear(); ex = rozlicz(j, f, e, e2, 1.0)
            if not out: zf[j] = f + 1; continue
            wyj, r1 = out[-1][8], out[-1][9]
        else:
            ex = min(f + 24, n - 1); cc = c[f:ex + 1, j]; ok = np.isfinite(cc)
            if not ok.all(): cc = cc[:int(np.argmin(ok))]
            if not len(cc): zf[j] = f + 1; continue
            ex = f + len(cc) - 1; wyj = cc[-1]; sr = 3 / (1 / e + 2 / e2) if f2 >= 0 else e
            if wyj < sr:
                bk = np.flatnonzero(h[ex + 1:ex + 25, j] >= sr)
                if len(bk): ex = ex + 1 + int(bk[0]); wyj = sr
                else:
                    cz = c[ex + 1:ex + 25, j]; cz = cz[np.isfinite(cz)]
                    if len(cz): ex += len(cz); wyj = cz[-1]
            r1 = (wyj / e - 1) * 100 - KOSZT - fun(j, f, ex)
        if f2 > ex: f2 = -1
        r2 = (wyj / e2 - 1) * 100 - KOSZT - fun(j, f2, ex) if f2 >= 0 else np.nan
        W.append((zr, j, f, f2, ex, e, e2, 2., wyj, r1, r2, 1., 1, ff, t + 1 + k2 / 60 if f2 >= 0 else -1., iv)); zf[j] = ex + 1
    return pd.DataFrame(W, columns=["zr", "j", "f", "f2", "ex", "e1", "e2", "w2", "wyj", "r1", "r2", "sx", "fil", "ff", "ff2", "iv"])
BLOKADA = True; STAT = {}
def portfelX(udz, sk="NOWY", maska=None, wycena=True, pozycz=(), b=0.0, noga_x=1.0):
    ev = []; STAT.clear(); STAT.update(cwiartka=0, brak=0, rez_max=0.0, rez_calka=0.0)
    for zr in [z for z in KOL if udz.get(z, 0) > 0]:
        k = sk if zr == "SHR" else zr; P = TX[k]
        if maska is not None: P = P[maska[k]]
        for rw in P.itertuples(index=False):
            iv = getattr(rw, "iv", None)
            if iv is not None and BLOKADA:
                for p, q in iv: ev.append((p, 3, zr, rw)); ev.append((q, 1.5 if rw.fil and q >= rw.ff else 0.5, zr, rw))
            if not getattr(rw, "fil", 1): continue
            ev.append((getattr(rw, "ff", rw.f), 1, zr, rw))
            if rw.f2 >= 0: ev.append((getattr(rw, "ff2", rw.f2), 2, zr, rw))
            ev.append((rw.ex + 1, 0, zr, rw))
    ev.sort(key=lambda x: (x[0], x[1])); saldo = szczyt = START; otw, ekspo, zajete, rez = {}, {z: 0.0 for z in KOL}, {}, {}
    dzien, s_dzien, wyn_dzien = -1, START, 0.0; wynik = []; blok = {z: 0 for z in KOL}; g0 = start
    for g, typ, zr, rw in ev:
        key = id(rw); d_ = int(g) // 24; sr_ = sum(q[0] for q in rez.values()); STAT["rez_calka"] += sr_ * max(g - g0, 0) / max(saldo, 1); STAT["rez_max"] = max(STAT["rez_max"], sr_ / max(saldo, 1)); g0 = max(g, g0)
        if d_ != dzien: dzien, s_dzien, wyn_dzien = d_, saldo, 0.0
        if typ in (.5, 1.5): rez.pop(key, None); continue
        if typ == 0:
            p = otw.pop(key, None)
            if p is None: continue
            usd = p["u1"] * rw.r1 / 100 + (p["u2"] * rw.r2 / 100 if p["u2"] else 0.0); saldo += usd; szczyt = max(szczyt, saldo); wyn_dzien += usd; ekspo[zr] -= p["u1"] + p["u2"]
            z = zajete[rw.j]; z[1] -= 1
            if z[1] == 0: del zajete[rw.j]
            _wyj(zr, rw.j, usd, p["u1"] + p["u2"], g); wynik.append((rw.ex, zr, usd, p["u1"] + p["u2"], rw.f, rw.j, p["u1"], p["u2"], rw)); continue
        baza = (max(saldo, 0) // KROK) * KROK; skala = baza / START; hm = next((x for prog, x in HAM if (szczyt - saldo) / szczyt >= prog), 1.0); suma = sum(ekspo.values())
        if typ == 2:
            p = otw.get(key)
            if p is None: continue
            u2 = NOGA * udz[zr] * skala * hm * rw.w2 * p["nx"]
            if u2 > 0 and suma + u2 <= saldo: p["u2"] = u2; ekspo[zr] += u2
            continue
        z = zajete.get(rw.j); kier = -1 if zr == "SHR" else 1
        if z and z[0] != kier or z and zr in ("DEV", "SNP", "NOW") and any(q["zr"] == zr and q["j"] == rw.j for q in otw.values()) or wyn_dzien <= -DZIENNY * s_dzien: rez.pop(key, None); continue
        nx = 1.0
        if zr in ("DEV", "SNP"):
            if typ == 3 and REG.get("prz") and g < ST["blok"].get(rw.j, -1): continue
            rez.pop(key, None); nx = (float(MNZ[zr][int(g) - 1]) if zr in MNZ else 1.0) * float(getattr(rw, "sx", 1.0)); rz = {z_: sum(q[0] for q in rez.values() if q[1] == z_) for z_ in ("DEV", "SNP")}
            inne = sum(max(0.0, udz.get(z_, 0) * saldo - ekspo[z_] - rz.get(z_, 0.0)) for z_ in pozycz) if zr == "DEV" else 0.0
            u1 = NOGA * udz[zr] * skala * hm * nx; wol = min(udz[zr] * saldo * (1 - REZ) + b * inne - ekspo[zr] - rz[zr], saldo * (1 - REZ) - suma - rz["DEV"] - rz["SNP"])
            if u1 > wol + 1e-9:
                if u1 * .25 > wol: STAT["brak"] += typ == 1; continue
                u1 *= .25; nx *= .25; STAT["cwiartka"] += typ == 1
            if typ == 3: rez[key] = (u1, zr); continue
        elif zr == "SHR":
            if any(q["zr"] == "SHR" and q["j"] == rw.j for q in otw.values()) or sum(1 for q in otw.values() if q["zr"] == "SHR") >= MAKS_S: continue
            u1 = udz["SHR"] * baza / MAKS_S * hm
            if ekspo["SHR"] + u1 > udz["SHR"] * saldo: continue
        else:
            u1 = udz["TRD"] / 2 * baza if zr == "TRD" else udz["NOW"] * baza / NOW_K * hm
            if ekspo[zr] + u1 > udz[zr] * saldo + 1e-6: continue
        if u1 <= 0 or suma + u1 > saldo: blok[zr] += 1; continue
        u1 = _wej(zr, rw.j, u1, saldo, otw, g)
        if u1 <= 0: continue
        otw[key] = {"zr": zr, "j": rw.j, "u1": u1, "u2": 0.0, "f": rw.f, "nx": nx}; ekspo[zr] += u1; zajete.setdefault(rw.j, [kier, 0])[1] += 1
    W = pd.DataFrame([(a, b_, c_, d, e, j) for a, b_, c_, d, e, j, *_ in wynik], columns=["ex", "zr", "usd", "wklad", "f", "j"]); zr_h = np.zeros(n + 2); np.add.at(zr_h, W.ex.to_numpy() + 1, W.usd.to_numpy()); zamk = START + np.cumsum(zr_h)[:n]; rowno = zamk
    if wycena:
        mtm = np.zeros(n + 2)
        for ex, zr, usd, wk, f, j, u1, u2, rw in wynik:
            kier = -1 if zr == "SHR" else 1
            for u, e, od in ((u1, rw.e1, f), (u2, rw.e2, rw.f2)):
                if not u or od < 0 or od > ex: continue
                cc = c[od:ex + 1, j].astype(float); cc = np.where(np.isfinite(cc), cc, e); mtm[od:ex + 1] += u * kier * (cc / e - 1)
        rowno = zamk + mtm[:n]
    STAT["rez_sr"] = STAT["rez_calka"] / max(n - start, 1); return W, zamk, rowno, dict(blok=blok, sygn=blok, dev_na_pozyczce=0)
portfel3 = portfelX; KO28 += ["wej_DEV", "wej_SNP", "sr_DEV", "sr_SNP", "rez_sr", "rez_max", "cwiartka", "brak"]; SN0 = TX["SNP"].copy()
def gorzej(P_, s_):
    """wejscie drozsze o s_ % (poslizg po uruchomieniu zlecenia warunkowego), obie nogi"""
    return P_.assign(e1=P_.e1 * (1 + s_ / 100), e2=P_.e2 * (1 + s_ / 100), r1=P_.r1 - s_, r2=P_.r2 - s_)
KO28 += ["ponad_baze"]; rgx = np.random.default_rng(12)
for nm in LISTY:
    R = []; w0 = f"{nm} DZIS: strefa 8%, blokuje"; XT = {}
    for X in (.08, 9.0): XT[X] = (tx(ZD[nm], "DEV", X), tx(ZS_, "SNP", X)); _M5.clear(); gc.collect()
    def war(w, X, bl, s_, D_=None, S_=None):
        global BLOKADA
        BLOKADA = bl; Dd, Ss = (XT[X] if D_ is None else (D_, S_)); Dd, Ss = gorzej(Dd, s_), gorzej(Ss, s_); TX["SNP"] = Ss; d = dodaj(R, w, Dd); d["calmar"] = round(d["rocznie"] / abs(d["spadek"]), 2); TX["DEV"] = Dd; rowno(); d.update({k_: round(float(v), 3) for k_, v in STAT.items() if k_ != "rez_calka"}); d["ponad_baze"] = round(d["rocznie"] - R[0]["rocznie"], 1); return d
    war(w0, .08, True, 0.0); war(f"{nm} dzis bez blokowania", .08, False, 0.0)
    for s_ in (0.0, .1, .2, .3, .5, 1.0): war(f"{nm} WARUNKOWE, poslizg {s_}%", 9.0, False, s_)
    for u_ in (.05, .10):                                                         # czesc zlecen nie wchodzi (gielda odrzuci / nie zdazy) — 5 losowan
        q = []
        for _ in range(5):
            A_, B_ = (x.assign(fil=np.where(rgx.random(len(x)) < u_, 0, x.fil)) for x in XT[9.0]); q.append(war(f"{nm} WARUNKOWE 0,2%, {u_:.0%} nie wchodzi #{_}", 9.0, False, .2, A_, B_))
    TX["SNP"] = SN0; print(f"\n=== {nm} ==="); tab28(R, w0)
print(f"czas {time.time()-T28:.0f}s")
