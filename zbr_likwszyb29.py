#!/usr/bin/env python3
"""SZYBKOSC SPADKU A LIKWIDACJE (28.12, kod uzytkowniczki rozszerzony). Likwidacje godzinowe Coinalyze 97 monet od 29.07.2026. A) dokladnie jej miary: USD, godzina wejscia +
poprzednia, log, Pearson/Spearman, kubelki 2/5/8% w 10 min. Poprawki: tylko monety z danymi; likwidacje wzgledem obrotu i wzgledem zwyklego poziomu monety; sama godzina PRZED
wejsciem; kontrola wielkosci spadku; przedzial z losowania DNI. B) to samo na wszystkich spadkach >=8% (duzo wieksza proba). C) czy likwidacje mowia o wyniku cos ponad szybkosc."""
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
LQ = pd.read_parquet("likwidacje.parquet"); LQ["ms"] = LQ.t.astype("datetime64[ms]").astype("int64"); H0, H1 = int(LQ.ms.min()), int(LQ.ms.max()); H = 3600_000; NH = (H1 - H0) // H + 1; LL = {}
for s_, g_ in LQ.groupby("coin"): v = np.zeros(NH); v[((g_.ms.to_numpy() - H0) // H).astype(int)] = g_.liq_l.to_numpy(); LL[s_] = v
S5 = {}
def m5(j):
    if j not in S5:
        s = kol[j]; d = pd.read_parquet(pliki.get(s[:-4])); d = d[d.ms >= H0 - 3 * 86400_000].sort_values("ms"); S5[j] = (d.ms.to_numpy().astype(np.int64), d["low"].to_numpy(float), d["close"].to_numpy(float), d["qvol"].to_numpy(float) if "qvol" in d else np.full(len(d), np.nan))
    return S5[j]
def cecha(j, t, k, L):
    """t = poczatek swiecy 5m dotkniecia, k = jej numer, L = cena wejscia"""
    q, v = m5(j), LL[kol[j][:-4]]; h_ = int((t - H0) // H)
    if h_ < 24 * 15 or h_ >= NH or k < 300: return None
    w8 = np.flatnonzero(q[2][k - 288:k] >= L * 1.08); m8 = 5.0 * (288 - w8[-1]) if len(w8) else 1440.0
    a = np.searchsorted(q[0], H0 + (h_ - 1) * H); b, e = np.searchsorted(q[0], H0 + h_ * H), np.searchsorted(q[0], H0 + (h_ + 1) * H); zw = v[h_ - 337:h_ - 1].mean()
    return dict(coin=kol[j][:-4], t=t, dzien=t // 86400_000, m8=m8, sp10=(1 - L / q[2][k - 3]) * 100, sp60=(1 - L / q[2][k - 13]) * 100, liq2=v[h_] + v[h_ - 1], liq1=v[h_ - 1], liq0=v[h_], obr2=q[3][a:e].sum(), rel_obr=(v[h_] + v[h_ - 1]) / max(q[3][a:e].sum(), 1) * 100, rel_zw=(v[h_] + v[h_ - 1]) / max(2 * zw, 1), rel_zw1=v[h_ - 1] / max(zw, 1), rel_obr1=v[h_ - 1] / max(q[3][a:b].sum(), 1) * 100)
def sp_(a, b):
    q = pd.DataFrame(dict(a=np.asarray(a, float), b=np.asarray(b, float))).dropna().rank(); return q.a.corr(q.b) if len(q) > 5 else np.nan
def przedz(D, f_, n=500):
    G = [g for _, g in D.groupby("dzien")]; r_ = np.random.default_rng(1); w = [f_(pd.concat([G[i] for i in r_.integers(0, len(G), len(G))])) for _ in range(n)]; return f"[{np.nanpercentile(w, 5):+.2f}; {np.nanpercentile(w, 95):+.2f}]"
def czesc(a, b, z):
    r = lambda x: pd.Series(np.asarray(x)).rank().to_numpy(); Z_ = np.c_[np.ones(len(z)), r(z)]; res = lambda y: y - Z_ @ np.linalg.lstsq(Z_, y, rcond=None)[0]; return np.corrcoef(res(r(a)), res(r(b)))[0, 1]
def raport(nm, D):
    D = D.copy(); D["pred"] = -D.m8; print(f"\n########## {nm}: {len(D)} zdarzen, {D.coin.nunique()} monet, {D.dzien.nunique()} dni, bez zadnej likwidacji {np.mean(D.liq2 == 0):.0%}")
    if len(D) < 20: return
    lg = np.log1p(D.liq2); print(f"A) jej test: Pearson {D.sp10.corr(lg):+.3f}, Spearman {sp_(D.sp10, D.liq2):+.3f} {przedz(D, lambda x: sp_(x.sp10, x.liq2))}")
    for w, k_ in (("USD, 2 godziny", "liq2"), ("USD, tylko godzina PRZED", "liq1"), ("% obrotu, 2 godziny", "rel_obr"), ("% obrotu, tylko PRZED", "rel_obr1"), ("x zwykly poziom monety, 2 godziny", "rel_zw"), ("x zwykly poziom, tylko PRZED", "rel_zw1")):
        print(f"   {w:36s} spadek w 10 min {sp_(D.sp10, D[k_]):+.2f} {przedz(D, lambda x: sp_(x.sp10, x[k_]))} | minuty od +8% {sp_(D.pred, D[k_]):+.2f} {przedz(D, lambda x: sp_(x.pred, x[k_]))} | po odjeciu wielkosci spadku 1 h: {czesc(D.sp10, D[k_], D.sp60):+.2f}")
    A_ = ["sp10", "sp60", "liq2", "rel_obr", "rel_zw", "rel_zw1", "wyn"]; f_ = lambda g: pd.concat([g[A_].median(), pd.Series(dict(n=len(g), wyn_sr=g.wyn.mean(), traf=(g.wyn > 0).mean()))])
    print("mediany w kubelkach spadku w 10 min (jej progi):"); print(D.groupby(pd.cut(D.sp10, [-99, 2, 5, 8, 99], labels=["<2%", "2-5%", "5-8%", ">8%"]), observed=True).apply(f_).round(2).to_string())
    print("mediany wg minut od +8%:"); print(D.groupby(pd.cut(D.m8, [0, 10.01, 40.01, 9999], labels=["szybki", "sredni", "wolny"]), observed=True).apply(f_).round(2).to_string())
    print(f"C) wynik wobec: spadek 10 min {sp_(D.wyn, D.sp10):+.2f} {przedz(D, lambda x: sp_(x.wyn, x.sp10))}, likwidacje/obrot {sp_(D.wyn, D.rel_obr):+.2f} {przedz(D, lambda x: sp_(x.wyn, x.rel_obr))}, likwidacje/zwykle {sp_(D.wyn, D.rel_zw):+.2f} {przedz(D, lambda x: sp_(x.wyn, x.rel_zw))}, tylko godzina PRZED {sp_(D.wyn, D.rel_zw1):+.2f} {przedz(D, lambda x: sp_(x.wyn, x.rel_zw1))}; likwidacje/zwykle po odjeciu szybkosci {czesc(D.wyn, D.rel_zw, D.sp10):+.2f}")
    print("wynik: szybkosc x likwidacje (podzial na pol wg krotnosci zwyklego poziomu)"); print(D.assign(k=np.where(D.m8 <= 10.01, "szybki", np.where(D.m8 <= 40.01, "sredni", "wolny")), l=np.where(D.rel_zw > D.rel_zw.median(), "duze likw.", "male likw.")).groupby(["k", "l"]).wyn.agg(["mean", "median", "size"]).unstack().round(2).to_string(), flush=True)
MA = np.array([s[:-4] in LL and s[:-4] in pliki for s in kol]); print("monet z likwidacjami i swiecami:", MA.sum())
def zdarz(P_):
    O_ = []
    for j, f, L, r in zip(P_.j.to_numpy(), P_.f.to_numpy(), P_.e1.to_numpy(), P_.r1.to_numpy()):
        if not MA[j] or ms_h[f] < H0: continue
        q = m5(int(j)); a, e = np.searchsorted(q[0], ms_h[f]), np.searchsorted(q[0], ms_h[f] + H); t_ = np.flatnonzero(q[1][a:e] <= L)
        if not len(t_): continue
        d = cecha(int(j), q[0][a + t_[0]], a + int(t_[0]), L)
        if d: O_.append({**d, "wyn": r})
    return pd.DataFrame(O_)
raport("DEV, 61 monet", zdarz(zrob(UNIW["L61"]))); raport("DEV, 200 wg obrotu", zdarz(zrob(UNI0))); raport("SNP", zdarz(TX["SNP"]))
for pr in (.08, .14):
    O_ = []
    for j in np.flatnonzero(MA):
        q = m5(int(j)); mx = pd.Series(q[2]).rolling(288).max().shift(1).to_numpy(); ok_ = np.flatnonzero(q[2] <= (1 - pr) * mx); last = -10**9
        for k in ok_:
            if k - last < 288 or k + 721 >= len(q[2]): continue
            last = k; d = cecha(int(j), q[0][k], int(k), q[2][k])
            if d: O_.append({**d, "wyn": (q[2][k + 289] / q[2][k + 1] - 1) * 100})
    raport(f"B) WSZYSTKIE spadki >={pr:.0%} od szczytu 24 h, wynik = kolejne 24 h", pd.DataFrame(O_))
print(f"czas {time.time()-T28:.0f}s")
