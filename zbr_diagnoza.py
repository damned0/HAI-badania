#!/usr/bin/env python3
"""DIAGNOZA (2026-12-27). 0) BLAD? cel +30% w zbr_wyjscie.py liczy takze szczyt GODZINY WYPELNIENIA (b[0] nie wyzerowane) — a szczyt tej godziny
jest zwykle SPRZED spadku do limitu. Tryby celu w godzinie wypelnienia: stare | bez0 (nigdy) | 5m (tylko szczyty swiec 5m PO swiecy wypelnienia).
1) na poprawionej bazie: cel, dokupienie i przerwa jeszcze raz z kontrola; 2) miesiace, koncentracja, wklad koszykow, najgorsze 48 h; 3) nowe reguly."""
import os, time, glob
s2 = open("zbr_ryzyko2.py").read()
exec(s2.split("\nprint(\"\\n=== B') KONTROLA")[0].split('"""', 2)[2])
TD = time.time()
PRE = open("zbr_dev_wierny.py").read(); KOD = pre[pre.index("def dev_wierny("):pre.index("\ndef metryki(")]
A_ = "b = (hh_ >= l1 * (1 + WY['TP'])) & ~traf;"; assert KOD.count(A_) == 1
exec(KOD.replace(A_, A_ + " b[0] = bool(b[0]) and godz0(j, f, l1 * (1 + WY['TP']), l1);"))
_M5 = {}
def m5(j):
    if j not in _M5:
        s = kol[j]; b_ = s[:-4] if s.endswith("USDT") else s; p_ = pliki.get(b_)
        if p_ is None: _M5[j] = None
        else: q = pd.read_parquet(p_); _M5[j] = (q.ms.to_numpy().astype(np.int64), q.high.to_numpy(float), q.low.to_numpy(float))
    return _M5[j]
TRYB0 = "stare"; L0 = {}
def godz0(j, f, cel, l1_):
    if TRYB0 == "stare": w_ = True
    elif TRYB0 == "bez0": w_ = False
    else:
        q = m5(j); w_ = False
        if q is None: L0["brak5m"] = L0.get("brak5m", 0) + 1
        else:
            a, e = np.searchsorted(q[0], ms_h[f]), np.searchsorted(q[0], ms_h[f] + 3600_000)
            k = next((x_ for x_ in range(a, e) if q[2][x_] <= l1_), None)
            if k is None: L0["brak5m"] = L0.get("brak5m", 0) + 1
            else: w_ = bool(k + 1 < e and np.nanmax(q[1][k + 1:e]) >= cel)
    L0["tak" if w_ else "nie"] = L0.get("tak" if w_ else "nie", 0) + 1
    return w_
SF = open("zbr_flash2.py").read(); SEG = "jj = P.j" + SF.split("\njj = P.j", 1)[1].split("\nr_top = ")[0]

# --- wlasne reguly wejscia/wyjscia
REG = {}; ST = {}
def reset(): ST.clear(); ST.update(blok={}, seria={}, pauza={}, zam=[], ile=0, prob=0)
def _wej(zr, j, u1, saldo, otw, g):
    if zr == "SHR": return u1
    ST["prob"] += 1; stop = False
    if REG.get("prz") and g < ST["blok"].get(j, -1): stop = True
    if REG.get("los") and KR.random() < REG["los"]: stop = True
    if REG.get("jeden") and any(q["j"] == j for q in otw.values()): stop = True
    if REG.get("seria") and g < ST["pauza"].get(zr, -1): stop = True
    if REG.get("tydz") and sum(u for t_, u in ST["zam"] if t_ > g - 168) < -REG["tydz"] * saldo: stop = True
    if stop: ST["ile"] += 1; return 0.0
    return u1
def _noga(j, u2, saldo, otw): return True
def _wyj(zr, j, usd, wk, g):
    ST["zam"].append((g, usd)); ST["zam"] = [z_ for z_ in ST["zam"] if z_[0] > g - 168]
    if zr == "SHR" or wk <= 0: return
    if REG.get("prz") and usd / wk < -REG["prz"]: ST["blok"][j] = g + 72
    if REG.get("seria"):
        ST["seria"][zr] = ST["seria"].get(zr, 0) + 1 if usd < 0 else 0
        if ST["seria"][zr] >= REG["seria"]: ST["pauza"][zr] = g + 48; ST["seria"][zr] = 0
KR = np.random.default_rng(0)
def bieg(w, Pn, maska=None, seed=0, **reg):
    global REG, KR
    REG = reg; KR = np.random.default_rng(seed); reset(); TX["DEV"] = Pn
    kw = dict(POZ0); kw.update({} if maska is None else {"maska": maska})
    mm, W = licz3(w, UBP, **kw); d = metryki(w, mm, W, Pn); d["zablok"] = ST["ile"]; d["udz_blok"] = ST["ile"] / max(ST["prob"], 1); return d
def odpor(d, Pn, **reg):
    global REG
    REG = reg; TX["DEV"] = Pn; r1_ = Pn.r1.to_numpy(); top = np.argsort(-np.where(np.isfinite(r1_), r1_, -1e9))[:30]
    mk_ = {k_: np.ones(len(v_), bool) for k_, v_ in TX.items()}; mk_["DEV"][top] = False
    d["bez30"] = bieg("k", Pn, maska=mk_, **reg)["rocznie"]; rng = np.random.default_rng(23)
    d["los_p5"] = round(np.percentile([bieg("k", Pn, maska={k_: rng.random(len(v_)) >= .3 for k_, v_ in TX.items()}, **reg)["rocznie"] for _ in range(40)], 5), 1); return d
def tab(R, dod=()):
    D = pd.DataFrame(R); ko = ["wariant", "rocznie", "spadek", "WR", "PF", "DEV_wejsc", "r2023", "r2024", "r2025", "r2026", "bez30", "los_p5", "zablok"] + list(dod)
    print(D[[k_ for k_ in ko if k_ in D]].to_string(index=False), flush=True)
def baza(tryb, tp):
    global P, TRYB0, REG
    REG = {}; reset(); TRYB0 = tryb; L0.clear(); _, P = wariant("x", TP=tp); exec(SEG, globals()); return dict(L0)
def zflash(prog=0.134, mn=2.0): return dodaj(ok & (x >= prog), mn, RE["CK"])

print(f"\ndane 1h do {idx[-1]}", flush=True)
print("\n=== 0) CZY CEL ZALICZA SIE PRZED WYPELNIENIEM ===", flush=True); R = []
for tryb in ("stare", "bez0", "5m"):
    inf = baza(tryb, 0.30); g0 = (P.ex.to_numpy() == P.f.to_numpy()) & (np.abs(P.wyj / P.e1 - 1.3) < 1e-9)
    print(f"{tryb}: cel w godzinie wypelnienia {int(g0.sum())} z {len(P)} wejsc; sprawdzenia {inf}")
    for nm_, Q in (("bez dokupienia", P), ("z dokupieniem", zflash())):
        for prz in (None, 0.10):
            d = bieg(f"{tryb} | {nm_} | {'przerwa' if prz else '-'}", Q, prz=prz); R.append(odpor(d, Q, prz=prz))
tab(R)

print("\n=== 1a) CEL OD NOWA (tryb 5m, bez dokupienia i z) ===", flush=True); R = []
for tp in (0, 0.15, 0.20, 0.25, 0.30, 0.35, 0.40, 0.50):
    baza("5m", tp); d = bieg(f"cel {tp:.0%}" if tp else "bez celu", P); e = bieg("e", zflash()); d["z_dok"] = e["rocznie"]; d["z_dok_sp"] = e["spadek"]; R.append(odpor(d, P))
tab(R, ("z_dok", "z_dok_sp"))
BZ = {}
for tp in (0.30, 0):
    baza("5m", tp); print(f"\n=== 1b) DOKUPIENIE I PRZERWA OD NOWA (5m, cel {tp:.0%}) ===", flush=True); R = [odpor(bieg("bez dokupienia", P), P)]
    mk = ok & (x >= 0.134)
    for mn in (1, 2, 3):
        Q = zflash(mn=mn); d = odpor(bieg(f"dokup x{mn}", Q), Q); rng = np.random.default_rng(1); kand = np.flatnonzero(ok); K = []
        for _ in range(20):
            m_ = np.zeros(len(P), bool); m_[rng.choice(kand, int(mk.sum()), replace=False)] = True; K.append(bieg("k", dodaj(m_, mn, RE["CK"]))["rocznie"])
        d["k_med"] = np.median(K); d["bije"] = f"{sum(d['rocznie'] > k_ for k_ in K)}/20"; R.append(d)
    Q = zflash()
    for pr in (0.05, 0.10, 0.20):
        d = odpor(bieg(f"dokup x2 + przerwa {pr:.0%}", Q, prz=pr), Q, prz=pr); K = [bieg("k", Q, los=d["udz_blok"], seed=s_)["rocznie"] for s_ in range(20)]
        d["k_med"] = np.median(K); d["bije"] = f"{sum(d['rocznie'] > k_ for k_ in K)}/20"; R.append(d)
    tab(R, ("k_med", "bije"))

baza("5m", 0.30); Q = zflash(); Z = dict(prz=0.10); B = odpor(bieg("ZBR DZIS (poprawiony)", Q, **Z), Q, **Z)
print("\n=== 2) DIAGNOZA OBECNEGO ZBR (5m) ===", flush=True)
REG = Z; reset(); TX["DEV"] = Q; W_, zamk_, rowno_, _ = portfel3(UBP, **POZ0)
E = pd.Series(rowno_, index=pd.DatetimeIndex(idx)).iloc[start:]; M_ = E.resample("ME").last(); mz = (M_ / M_.shift().fillna(START) - 1) * 100
print("miesiace %:", {str(k_)[:7]: round(v_, 1) for k_, v_ in mz.items()})
print(f"mediana {mz.median():.1f}%, na minusie {(mz < 0).mean():.0%}, miesiecy <= +1,6%: {(mz <= 1.6).mean():.0%}, najgorszy {mz.min():.1f}%, najlepszy {mz.max():.1f}%")
E30 = (E / E.shift(720) - 1).dropna() * 100; print("okna 30 dni:", E30.describe(percentiles=[.05, .25, .5, .75, .95]).round(1).to_dict(), f"<= +1,6%: {(E30 <= 1.6).mean():.0%}")
E48 = (E / E.shift(48) - 1).dropna() * 100
for _ in range(5): t_ = E48.idxmin(); print(f"   najgorsze 48 h do {t_}: {E48.min():.1f}%"); E48 = E48[(E48.index < t_ - pd.Timedelta("7D")) | (E48.index > t_ + pd.Timedelta("7D"))]
W_["ps"] = W_.usd / zamk_[np.maximum(W_.ex.to_numpy() - 1, 0)] * 100; s_ = np.sort(W_.ps.to_numpy())[::-1]
print("wynik transakcji jako % salda (bez skladania): suma", round(s_.sum(), 1), {f"top{k_}": round(s_[:k_].sum(), 1) for k_ in (1, 5, 30)}, "| koszyki:", W_.groupby("zr").ps.agg(["count", "sum"]).round(1).to_dict())
W_["dzien"] = W_.ex // 24; print("suma % salda z 10 najlepszych DNI:", round(W_.groupby("dzien").ps.sum().nlargest(10).sum(), 1))
R = [B]
for k_ in ("DEV", "SNP", "KRH", "TRD", "NOWY"):
    if k_ not in TX: continue
    TX["DEV"] = Q; mk_ = {a: np.ones(len(v_), bool) for a, v_ in TX.items()}; mk_[k_][:] = False; R.append(bieg(f"bez {'shortow' if k_ == 'NOWY' else k_}", Q, maska=mk_, **Z))
R.append(bieg("bez drugiej nogi DEV", Q.assign(w2=0.0), **Z)); tab(R)

print("\n=== 3) NOWE REGULY ===", flush=True); R = [B]
for nm_, rg in (("jeden koszyk na monete", dict(jeden=True)), ("pauza koszyka 48h po 3 stratach", dict(seria=3)), ("pauza koszyka 48h po 5 stratach", dict(seria=5)),
                ("stop po -5% w 7 dni", dict(tydz=.05)), ("stop po -8% w 7 dni", dict(tydz=.08))):
    r_ = {**Z, **rg}; d = odpor(bieg(nm_, Q, **r_), Q, **r_); u = max(d["udz_blok"] - B["udz_blok"], 0); K = [bieg("k", Q, los=u, seed=s_, **Z)["rocznie"] for s_ in range(20)]
    d["k_med"] = np.median(K); d["bije"] = f"{sum(d['rocznie'] > k_ for k_ in K)}/20"; R.append(d)
rz = np.array([np.nanmean((h[max(f_ - 14, 0):f_, j_] - l[max(f_ - 14, 0):f_, j_]) / c[f_ - 1, j_]) for j_, f_ in zip(jj, ff)]); lata = pd.DatetimeIndex(np.asarray(idx)[ff]).year
mn_ = np.nan_to_num(np.clip(np.nanmedian(rz[lata <= 2024]) / rz, .5, 2.0), nan=1.0)
for nm_, m_ in (("mniej na zmiennych", mn_), ("wiecej na zmiennych", 1 / mn_)):
    m_ = m_ / m_.mean(); Q2 = Q.assign(sx=Q.sx * m_); d = odpor(bieg("stawka: " + nm_, Q2, **Z), Q2, **Z); rng = np.random.default_rng(2)
    K = [bieg("k", Q.assign(sx=Q.sx * rng.permutation(m_)), **Z)["rocznie"] for _ in range(20)]; d["k_med"] = np.median(K); d["bije"] = f"{sum(d['rocznie'] > k_ for k_ in K)}/20"; R.append(d)
tab(R, ("k_med", "bije")); print(f"czas {time.time()-TD:.0f}s")
