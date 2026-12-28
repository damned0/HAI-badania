"""Wspolna czesc 28.12: glowka zbr_diagnoza (poprawiony cel) + generator DEV z poprawnym szczytem w godzinie wypelnienia (5m, PO swiecy
wypelnienia; brak 5m -> cena limitu) takze dla kroczacego stopu, + wczesne/warunkowe wyjscie (T1,P1), + bieg z miesiacami i bootstrapem."""
s9 = open("zbr_diagnoza.py").read()
exec(s9.split('\nprint(f"\\ndane 1h do')[0].split('"""', 2)[2])
KOD3 = pre[pre.index("def dev_wierny("):pre.index("\ndef metryki(")]
for a_, b_ in (("hh_ = h[f:f + len(cc), j];", "hh_ = h[f:f + len(cc), j].astype(float).copy(); hh_[0] = g0max(j, f, l1);"),
               ("        WYJ = None\n", "        WYJ = None\n        if WY.get('T1') and len(cc) > WY['T1'] and cc[WY['T1']] < l1 * (1 + WY['P1']): ll, cc = ll[:WY['T1'] + 1], cc[:WY['T1'] + 1]\n")):
    assert KOD3.count(a_) == 1, a_; KOD3 = KOD3.replace(a_, b_)
exec(KOD3)
_G0 = {}
def g0max(j, f, l1_):
    k_ = (int(j), int(f), round(float(l1_), 12))
    if k_ not in _G0:
        q = m5(j); w_ = float(l1_)
        if q is not None:
            a, e = np.searchsorted(q[0], ms_h[f]), np.searchsorted(q[0], ms_h[f] + 3600_000)
            i_ = next((x_ for x_ in range(a, e) if q[2][x_] <= l1_), None)
            if i_ is not None and i_ + 1 < e: w_ = max(w_, float(np.nanmax(q[1][i_ + 1:e])))
        _G0[k_] = w_
    return _G0[k_]
def gen(sygnal=False, sk=1.0, **kw):
    global WY
    WY = dict(H=60, AKT=0, TRL=0, TP=0.30, T1=0, P1=0); WY.update(kw); return dev_wierny(sygnal=sygnal, sk=sk)
MIES = {}
def bieg2(w, Pn, ub=None, prz=0.10, pelny=True):
    global REG, KR
    ub = UBP if ub is None else ub; REG = dict(prz=prz); reset(); TX["DEV"] = Pn
    mm, W = licz3(w, ub, **POZ0); d = metryki(w, mm, W, Pn); reset(); _, z_, ro_, _ = portfel3(ub, **POZ0)
    E = pd.Series(ro_, index=pd.DatetimeIndex(idx)).iloc[start:]; M_ = E.resample("ME").last(); MIES[w] = np.log(M_ / M_.shift().fillna(START))
    d["najg48"] = round(float((E / E.shift(48) - 1).min() * 100), 1); d["mies_med"] = round(float((np.exp(MIES[w].median()) - 1) * 100), 1); d["mies_minus"] = round(float((MIES[w] < 0).mean() * 100))
    d["DEV_usd"] = round(W[W.zr == "DEV"].usd.sum()); d["SHR_usd"] = round(W[W.zr == "SHR"].usd.sum())
    return (odpor(d, Pn, prz=prz) if pelny else d)
def lepszy(w, b, od=None):
    """bootstrap miesiecy (pary): udzial losowan, w ktorych wariant ma wyzszy sredni log-wynik niz baza."""
    r_ = (MIES[w] - MIES[b]); r_ = r_[r_.index.year >= od] if od else r_; rng = np.random.default_rng(5); v_ = r_.to_numpy()
    if np.allclose(v_, 0): return 50
    return round(float((v_[rng.integers(0, len(v_), (10000, len(v_)))].mean(1) > 0).mean() * 100))
KO28 = ["wariant", "rocznie", "spadek", "WR", "PF", "DEV_wejsc", "r2023", "r2024", "r2025", "r2026", "ucz", "spr", "bez30", "los_p5", "najg48", "mies_med", "mies_minus", "DEV_usd", "SHR_usd", "lepszy", "lepszy2526"]
def tab28(R, b=None):
    for d in R:
        if b: d["lepszy"] = lepszy(d["wariant"], b); d["lepszy2526"] = lepszy(d["wariant"], b, 2025)
    D = pd.DataFrame(R); print(D[[k_ for k_ in KO28 if k_ in D]].to_string(index=False), flush=True); return D
T28 = time.time(); print(f"dane do {idx[-1]}, start {idx[start]}, udzialy {UBP}", flush=True)
