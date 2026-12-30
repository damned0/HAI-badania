#!/usr/bin/env python3
"""CZY SHORTY CHRONIA W ZLYCH REZIMACH (30.12). Caly wierny ZBR z shortami i bez (reszta = gotowka), miesiac po miesiacu, wg stanu rynku altow; wynik samego koszyka SHR. Jedna lista na zadanie (LISTA)."""
import os
exec(open("zbr_noga2blizej30.py").read().split("\nPOD = []")[0].split('"""', 2)[2])
nm = os.environ["LISTA"]; u = {"L61": UNIW["L61"], "top60": UNIW["top60"], "top150": UNI0 & (rank <= 150)}[nm]
Z, tZ = zrobt(u, dev_z); Z = utnij(Z, tZ).reset_index(drop=True); BEZ = dict(UBP); BEZ["SHR"] = 0.0; EQ, WW = {}, {}
for w, ub in (("z shortami", UBP), ("bez shortow", BEZ)):
    TX["SNP"] = SZ; TX["DEV"] = Z; ZE = ZF = True; REG = dict(prz=0.10); reset(); W_, z_, ro_, _ = portfel3(ub, **POZ0); ZE = ZF = False
    E = pd.Series(ro_, index=pd.DatetimeIndex(idx)).iloc[start:]; EQ[w] = E; WW[w] = W_; lt = (E.index[-1] - E.index[0]).days / 365.25; dd = E / E.cummax() - 1; print(f"##### {nm} {w}: {((E.iloc[-1] / START) ** (1 / lt) - 1) * 100:.1f} / {dd.min() * 100:.1f}; najgorszy tydzien {E.resample('W').last().pct_change().min() * 100:.1f}, czas ponizej -10%: {(dd < -.10).mean():.0%}")
def mies(E): M_ = E.resample("ME").last(); return (M_ / M_.shift().fillna(START) - 1) * 100
A = pd.DataFrame({k: mies(v) for k, v in EQ.items()}); I_ = pd.Series(ind, index=pd.DatetimeIndex(idx)).iloc[start:]; M_ = I_.resample("ME").last(); A["alty"] = (M_ / M_.shift().fillna(I_.iloc[0]) - 1) * 100; W_ = WW["z shortami"]; S_ = W_[W_.zr == "SHR"]; ms_ = pd.DatetimeIndex(np.asarray(idx)[np.minimum(S_.ex.to_numpy(int), n - 1)]).to_period("M"); A["SHR usd"] = S_.usd.groupby(ms_).sum().reindex(A.index.to_period("M")).fillna(0).to_numpy(); A = A[A.index < "2026-12-31"]; A["roznica"] = A["z shortami"] - A["bez shortow"]
print("\nwg miesiecznej zmiany altow (srednio na miesiac, %):")
for op, m_ in (("alty ponizej -10%", A.alty < -10), ("alty -10..+10%", (A.alty >= -10) & (A.alty <= 10)), ("alty powyzej +10%", A.alty > 10)): q = A[m_]; print(f"  {op:20s} miesiecy {len(q):2d}: z shortami {q['z shortami'].mean():+5.1f}, bez {q['bez shortow'].mean():+5.1f}, roznica {q.roznica.mean():+5.1f} (short pomogl w {(q.roznica > 0).sum()}/{len(q)}), suma SHR {q['SHR usd'].sum():+.0f} USDT")
q = A.nsmallest(10, "bez shortow"); print(f"10 najgorszych miesiecy BEZ shortow: srednio {q['bez shortow'].mean():+.1f}, z shortami {q['z shortami'].mean():+.1f}, short pomogl w {(q.roznica > 0).sum()}/10"); print(q.round(1).to_string())
print("\nlata:");
for y in (2023, 2024, 2025, 2026): q = A[A.index.year == y]; print(f"  {y}: z shortami {((1 + q['z shortami'] / 100).prod() - 1) * 100:+.0f}%, bez {((1 + q['bez shortow'] / 100).prod() - 1) * 100:+.0f}%, SHR {q['SHR usd'].sum():+.0f} USDT, alty {((1 + q.alty / 100).prod() - 1) * 100:+.0f}%")
us = S_.usd.to_numpy(); print(f"SHR: {len(us)} pozycji, na plusie {(us > 0).mean():.0%}, sr {us.mean():+.2f}, suma {us.sum():+.0f}; korelacja miesieczna z reszta {A['SHR usd'].corr(A['bez shortow']):+.2f}")
dB = EQ["bez shortow"] / EQ["bez shortow"].cummax() - 1; k = dB.idxmin(); p = EQ["bez shortow"][:k].idxmax(); print(f"najgorszy zjazd bez shortow: {p} -> {k} {dB.min() * 100:.1f}%; z shortami w tym czasie {(EQ['z shortami'][k] / EQ['z shortami'][p] - 1) * 100:+.1f}%")
# przypadek: rozrzut roznicy zysku i spadku przy losowaniu blokow 2-miesiecznych
v = np.log(1 + A[["z shortami", "bez shortow"]].to_numpy() / 100); rg = np.random.default_rng(1); L_ = []
for _ in range(5000): s = rg.integers(0, len(v) - 1, len(v) // 2); x = v[np.r_[tuple(np.arange(a, a + 2) for a in s)]].cumsum(0); L_.append([x[-1, 0] - x[-1, 1]] + [(x[:, i] - np.maximum.accumulate(np.r_[0, x[:, i]])[1:]).min() for i in (0, 1)])
L_ = np.array(L_); print(f"losowanie miesiecy: z shortami wiecej zysku w {(L_[:, 0] > 0).mean():.0%}, mniejszy spadek w {(L_[:, 1] > L_[:, 2]).mean():.0%}")
