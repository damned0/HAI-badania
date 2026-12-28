#!/usr/bin/env python3
"""UDZIAL I MIEJSCA SHORTOW (2026-12-28): udzial 0,1-0,4 x miejsca 3-15. Baza = ZBR dzis (0,20 / 5), bez dokupienia."""
exec(open("zbr_wsp28.py").read())
P0_ = gen(); U_ = dict(UBP); R = []; SP = []
r_ = TX["NOWY"].r1; rk = pd.DatetimeIndex(np.asarray(idx)[TX["NOWY"].f.to_numpy()]).year
print(f"short: {len(r_)} sygnalow, sr {r_.mean():+.2f}%, wg lat", r_.groupby(rk).agg(["count", "mean"]).round(2).to_dict())
def jeden(u, mk_, pelny):
    global MAKS_S
    MAKS_S = mk_; ub = dict(U_); ub["SHR"] = u; w = f"short {u:.0%} / {mk_} miejsc"; UBP.update(ub); d = bieg2(w, P0_, pelny=pelny)
    reset(); TX["DEV"] = P0_; W, z_, _, _ = portfel3(UBP, **POZ0); S = W[W.zr == "SHR"]; ps = S.usd / z_[np.maximum(S.ex.to_numpy() - 1, 0)] * 100
    d["SHR_tx"] = len(S); d["SHR_najg3dni"] = round(float(ps.groupby(S.ex // 72).sum().min()), 1); MAKS_S = 5; UBP.update(U_); return d
B0_ = "short 20% / 5 miejsc"
for u in (0.0001, 0.10, 0.20, 0.25, 0.30, 0.40):
    for mk_ in (3, 5, 8, 10, 15): R.append(jeden(u, mk_, u >= 0.10)); print(f"  {R[-1]['wariant']}: {R[-1]['rocznie']} / {R[-1]['spadek']} ({time.time()-T28:.0f}s)", flush=True)
KO28 += ["SHR_tx", "SHR_najg3dni"]; print(); tab28(R, B0_)
