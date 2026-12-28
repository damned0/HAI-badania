#!/usr/bin/env python3
"""KROTSZE TRZYMANIE SHORTOW (28.12). Zmiana TYLKO wyjsc shorta (sygnaly, cel -10%, stop +15%, odbicie altow bez zmian): krotszy zegar, zegar tylko dla
stratnych, zamkniecie zyskownych po czasie, malejacy cel, stop na wejsciu po zysku, ciasniejszy stop/cel. Swiece 1h; w jednej godzinie stop przed celem."""
exec(open("zbr_wsp29.py").read())
_M5.clear(); SH = TX["NOWY"].reset_index(drop=True).copy(); print("shorty:", len(SH), SH.powod.value_counts().to_dict() if "powod" in SH else "")
def fr(f, ex, j): return float(FRc[min(ex + 1, n), j] - FRc[f, j]) * 100
def zmien(H=None, H_str=None, H_zysk=None, cele=None, be=None, sl=None):
    """H zegar; H_str: po tylu h zamknij, jesli strata (sprawdzane co godzine od H_str); H_zysk: po tylu h zamknij, jesli zysk; cele [(od_h, cel)];
    be: gdy zysk siegnal be, stop na wejsciu; sl: ciasniejszy stop"""
    r1, ex = SH.r1.to_numpy(float).copy(), SH.ex.to_numpy().copy(); ile = 0
    for i, (j, f, e_, e) in enumerate(zip(SH.j.to_numpy(), SH.f.to_numpy(), SH.ex.to_numpy(), SH.e1.to_numpy())):
        naj = e; w = None
        if not (H or sl or be or cele or H_str or H_zysk): continue
        for k in range(e_ - f):                                       # godziny PRZED dotychczasowym wyjsciem
            g = f + k; hi, lo, cl = h[g, j], l[g, j], c[g, j]
            if not np.isfinite(cl): continue
            if sl and hi >= e * (1 + sl): w = e * (1 + sl) * 1.001; break
            if be and naj <= e * (1 - be) and hi >= e: w = e * 1.001; break
            ce = next((x for od, x in reversed(cele or []) if k >= od), None)
            if ce is not None and lo <= e * (1 - ce): w = min(e * (1 - ce), h[g, j]); break
            naj = min(naj, lo)
            if (H and k + 1 >= H) or (H_str and k + 1 >= H_str and cl > e) or (H_zysk and k + 1 >= H_zysk and cl < e): w = cl; break
        if w is not None: ex[i] = g; r1[i] = (1 - w / e) * 100 - KOSZT + fr(f, g, j); ile += 1
    return SH.assign(r1=r1, ex=ex), ile
i_ = np.arange(0, len(SH), 97); q = SH.iloc[i_]; print("kontrola wzoru:", round(float(np.nanmax(np.abs((1 - q.wyj / q.e1) * 100 - KOSZT + np.array([fr(f, e, j) for f, e, j in zip(q.f, q.ex, q.j)]) - q.r1))), 6))
cz = (SH.ex - SH.f + 1).to_numpy(); print(pd.DataFrame(dict(czas=pd.cut(cz, [0, 6, 12, 24, 48, 72, 96, 120, 999]), r=SH.r1)).groupby("czas", observed=True).r.agg(["mean", lambda v: (v > 0).mean(), "size"]).round(2).to_string())
W = {"zegar 12 h": dict(H=12), "zegar 24 h": dict(H=24), "zegar 48 h": dict(H=48), "zegar 72 h": dict(H=72), "zegar 96 h": dict(H=96), "zegar 120 h": dict(H=120), "stratne po 24 h": dict(H_str=24), "stratne po 48 h": dict(H_str=48), "stratne po 72 h": dict(H_str=72), "stratne po 96 h": dict(H_str=96),
     "zyskowne po 24 h": dict(H_zysk=24), "zyskowne po 48 h": dict(H_zysk=48), "zyskowne po 96 h": dict(H_zysk=96), "cel 10, po 24 h 5": dict(cele=[(24, .05)]), "cel 10, po 48 h 5": dict(cele=[(48, .05)]), "cel 10, po 24 h 5, po 72 h 2": dict(cele=[(24, .05), (72, .02)]), "cel 7": dict(cele=[(0, .07)]), "cel 5": dict(cele=[(0, .05)]),
     "stop na wejsciu po -5%": dict(be=.05), "stop na wejsciu po -7%": dict(be=.07), "stop +10%": dict(sl=.10), "stop +8%": dict(sl=.08)}
V = {k: zmien(**v) for k, v in W.items()}; print(f"warianty gotowe {time.time()-T28:.0f}s"); rs = pd.DatetimeIndex(idx)[SH.f.to_numpy()].year; b_ = SH.r1.groupby(rs).mean()
print(pd.DataFrame({"baza": {**b_.to_dict(), "WR": (SH.r1 > 0).mean() * 100, "zmienionych": 0}, **{k: {**P.r1.groupby(rs).mean().to_dict(), "WR": (P.r1 > 0).mean() * 100, "zmienionych": i} for k, (P, i) in V.items()}}).T.round(2).to_string(), flush=True)
OD_ = pd.Timestamp("2026-11-28 04:00"); I_ = pd.DatetimeIndex(idx); f0 = int(np.searchsorted(I_.asi8, pd.DatetimeIndex([OD_]).as_unit(I_.unit).asi8[0])); kon = int(np.flatnonzero(np.isfinite(c[:, jb]))[-1])
for nm, u in {"L61": UNIW["L61"], "top60": UNIW["top60"], "top150": UNI0 & (rank <= 150)}.items():
    A = zrob(u); _M5.clear(); _G0.clear(); R = []
    for w, P in [("baza 168 h", SH)] + [(k, v[0]) for k, v in V.items()]:
        TX["NOWY"] = P; d = dodaj(R, f"{nm} {w}", A); W_, z_, ro_ = rowno(); s_ = W_[W_.zr == "SHR"]; d["SHR_tx"] = len(s_); d["SHR_WR"] = round((s_.usd > 0).mean() * 100, 1); d["calmar"] = round(d["rocznie"] / abs(d["spadek"]), 2)
        mk_ = {k_: v_.f.to_numpy() >= f0 for k_, v_ in TX.items()}; reset(); X_, *_ = portfel3(UBP, maska=mk_, **POZ0); x_ = X_[X_.zr == "SHR"]; d["SHR_grudz"] = round(x_.usd.sum(), 1); d["zam19_28"] = round(x_[x_.ex >= f0 + 21 * 24].usd.sum(), 1)
    TX["NOWY"] = SH; KO28 += [k for k in ("SHR_tx", "SHR_WR", "calmar", "SHR_grudz", "zam19_28") if k not in KO28]; print(f"\n=== {nm} ==="); tab28(R, f"{nm} baza 168 h")
print(f"czas {time.time()-T28:.0f}s")
