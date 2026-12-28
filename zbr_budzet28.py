#!/usr/bin/env python3
"""BUDZET RYZYKA ZAMIAST BUDZETU KAPITALU (28.12, pomysl uzytkowniczki 3). 1) stala stawka; 2) stawka wg historycznego ryzyka monety (tylko dane sprzed
wejscia); 3) jak 2 + ile longow otwarto w ostatniej dobie. Srednia stawka ZAWSZE taka jak w bazie, liczba wejsc bez zmian. Kontrola: te same mnozniki
w losowej kolejnosci. Odwrotnosc (wiecej na ryzykownych) dla sprawdzenia kierunku."""
exec(open("zbr_wsp29.py").read())
lp = pd.DataFrame(l); mn60 = lp[::-1].rolling(60, min_periods=48).min()[::-1].shift(-1).to_numpy()
with np.errstate(all="ignore"): spad = np.clip(1 - mn60 / c, 0, 1)                 # najgorszy ruch w 60 h po t; znany dopiero po 60 h
CO = 24; z6 = spad[::CO]; Q = pd.DataFrame(z6).rolling(90, min_periods=20).quantile(0.9).shift(3).to_numpy(); RYZ_MAE = np.repeat(Q, CO, axis=0)[:n]   # 90 dni, przesuniete o 72 h
if len(RYZ_MAE) < n: RYZ_MAE = np.vstack([RYZ_MAE, np.repeat(RYZ_MAE[-1:], n - len(RYZ_MAE), axis=0)])
with np.errstate(all="ignore"): lr = np.vstack([np.full((1, m), np.nan), np.log(c[1:] / c[:-1])])
RYZ_ZM = pd.DataFrame(lr).rolling(720, min_periods=300).std().to_numpy()
MIARY = {"najgorszy ruch 60h": RYZ_MAE, "zmiennosc 30d": RYZ_ZM, "rozstep 14h": roz / c}
def mnozniki(P_, u, RZ, pot):
    g_ = np.maximum(P_.f.to_numpy() - 25, 0); j_ = P_.j.to_numpy(); med = pd.DataFrame(np.where(u, RZ, np.nan)).median(axis=1).to_numpy()
    x_ = (med[g_] / RZ[g_, j_]) ** pot; return np.clip(np.where(np.isfinite(x_), x_, 1.0), 0.33, 3.0)
def tlok(P_, a_):
    f_ = np.sort(P_.f.to_numpy()); k_ = np.searchsorted(f_, P_.f.to_numpy()) - np.searchsorted(f_, P_.f.to_numpy() - 24); return 1 / (1 + a_ * np.maximum(k_ - 2, 0))
rng = np.random.default_rng(11)
for nm, u in UNIW.items():
    P_ = zrob(u); R = []; w0 = nm + " stala stawka"; dodaj(R, w0, P_); WAR = {}
    for mi, RZ in MIARY.items():
        for pot, op in ((0.5, "lagodnie"), (1.0, "pelne"), (-0.5, "ODWROTNIE")): WAR[f"{mi}, {op}"] = mnozniki(P_, u, RZ, pot)
    for a_ in (0.1, 0.3): WAR[f"tylko tlok a={a_}"] = tlok(P_, a_)
    for mi in ("najgorszy ruch 60h", "zmiennosc 30d"): WAR[f"{mi}, pelne + tlok 0.1"] = WAR[f"{mi}, pelne"] * tlok(P_, 0.1)
    KON = []
    for w_, x_ in WAR.items():
        x_ = x_ / x_.mean(); d = dodaj(R, f"{nm} {w_}", P_.assign(sx=P_.sx * x_)); K = []
        for i in range(12): k_ = dodaj([], "k", P_.assign(sx=P_.sx * rng.permutation(x_)), pelny=False); K.append((k_["rocznie"], k_["spadek"], k_["ogon5"]))
        K = np.array(K); KON.append(dict(wariant=w_, rocznie=d["rocznie"], los_med=np.median(K[:, 0]), bije_zysk=f"{(d['rocznie'] > K[:, 0]).sum()}/12", spadek=d["spadek"], los_spadek=np.median(K[:, 1]), bije_spadek=f"{(d['spadek'] > K[:, 1]).sum()}/12",
                   ogon5=d["ogon5"], los_ogon=np.median(K[:, 2]), bije_ogon=f"{(d['ogon5'] > K[:, 2]).sum()}/12"))
    print(f"\n=== {nm} ==="); tab28(R, w0); print("kontrola losowa:"); print(pd.DataFrame(KON).to_string(index=False), flush=True)
print(f"czas {time.time()-T28:.0f}s")
