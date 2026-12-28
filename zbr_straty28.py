#!/usr/bin/env python3
"""KONCENTRACJA STRAT (28.12, pomysl uzytkowniczki 7C + 7A). Ile pozycji robi 50/75/90% strat; jakie cechy PRZED wejsciem mialy (uczenie 2023-24,
sprawdzenie 2025-26); ile strat robi ta sama moneta w kilku koszykach i ile wejsc naraz."""
exec(open("zbr_wsp29.py").read())
btc24 = np.r_[np.full(24, np.nan), c[24:, jb] / c[:-24, jb] - 1]
def cofnij(k): return np.vstack([np.full((k, m), np.nan), c[k:] / c[:-k] - 1])
r24, r168, r720 = cofnij(24), cofnij(168), cofnij(720); rp_ = roz / c
for nm, u in UNIW.items():
    P_ = zrob(u); bieg2(nm, P_, pelny=False); TX["DEV"] = P_; W, z_, ro_ = rowno(); W["pr"] = W.usd / np.maximum(z_[W.f.to_numpy()], 1) * 100
    W["rok"] = pd.DatetimeIndex(idx)[W.f.to_numpy()].year; S = W[W.pr < 0].sort_values("pr"); cs = (S.pr.cumsum() / S.pr.sum()).to_numpy()
    print(f"\n=== {nm}: pozycji {len(W)}, stratnych {len(S)}, suma zyskow {W.pr[W.pr > 0].sum():.0f} i strat {S.pr.sum():.0f} (% salda z chwili wejscia)")
    for p_ in (0.5, 0.75, 0.9): k_ = int(np.searchsorted(cs, p_)) + 1; print(f"  {p_:.0%} strat robi {k_} pozycji = {k_/len(W):.1%} wszystkich, {k_/len(S):.1%} stratnych")
    print(W.groupby("zr").pr.agg(poz="size", wynik="sum", straty=lambda v: v[v < 0].sum(), najg="min", ogon5=lambda v: v.nsmallest(max(1, len(v)//20)).mean()).round(1).to_string())
    print("najgorsze 25:"); print(S.head(25).assign(m=lambda d: [kol[j] for j in d.j], kiedy=lambda d: [idx[f] for f in d.f])[["kiedy", "m", "zr", "pr"]].round(2).to_string(index=False))
    n_m = S.groupby("j").pr.sum().sort_values(); print(f"monety: 10 najgorszych robi {n_m.head(10).sum()/S.pr.sum():.0%} strat;", ", ".join(f"{kol[j][:-4]} {v:.1f}" for j, v in n_m.head(10).items()))
    dz = W.groupby(W.f // 24).pr.sum(); dz = dz[dz < 0].sort_values(); print(f"dni wejscia: 10 najgorszych dni robi {dz.head(10).sum()/dz.sum():.0%} strat dni stratnych")
    L_ = W[W.zr != "SHR"].sort_values("f").reset_index(drop=True); ex_, f_, j_ = L_.ex.to_numpy(), L_.f.to_numpy(), L_.j.to_numpy(); razem = np.zeros(len(L_), int); otwn = np.zeros(len(L_), int)
    for i in range(len(L_)): o_ = (f_[:i] <= f_[i]) & (ex_[:i] >= f_[i]); otwn[i] = o_.sum(); razem[i] = (o_ & (j_[:i] == j_[i])).sum()
    g_ = np.maximum(f_ - 1, 0)
    L_ = L_.assign(razem=razem, C_otwarte_longi=otwn, C_rozstep=rp_[g_, j_], C_24h=r24[g_, j_], C_7d=r168[g_, j_], C_30d=r720[g_, j_], C_btc24=btc24[g_], C_wiek=wiek[g_, j_], C_obrot_miejsce=rank[g_, j_])
    print("ta sama moneta w innym longu naraz:"); print(L_.groupby(L_.razem > 0).pr.agg(["size", "mean", "sum", "min"]).round(2).to_string())
    D_ = L_[L_.zr == "DEV"]
    for k_ in [x for x in L_.columns if x.startswith("C_")]:
        uc = D_[D_.rok <= 2024]; pr_ = np.unique(np.nanquantile(uc[k_], [.2, .4, .6, .8])); b_ = np.digitize(D_[k_], pr_); X = D_.assign(b=b_, okres=np.where(D_.rok <= 2024, "ucz", "spr"))
        T_ = X.groupby(["okres", "b"]).pr.agg(n="size", wynik="sum", sr="mean", strata=lambda v: v[v < 0].sum(), najg="min").round(2).unstack(0)
        print(f"DEV wg {k_[2:]} (progi {np.round(pr_, 3)}):"); print(T_.to_string(), flush=True)
print(f"czas {time.time()-T28:.0f}s")
