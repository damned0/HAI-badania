#!/usr/bin/env python3
"""TEST NA NAJGORSZE STRATY, nie na srednia (28.12, analiza zewnetrzna). Limity na monete (wszystkie koszyki / tylko DEV / tylko w krachu), maks liczba
pozycji, stop tygodniowy, pauza koszyka po 3 stratach, tryb krach (bez DEV i SNP), bez DEV / bez SNP, cel 20-35. Miary ogona: naj10 (suma 10
najgorszych, % salda), ogon5, spadek, najg48, Calmar, najgorszy tydzien i miesiac."""
exec(open("zbr_wsp29.py").read())
with np.errstate(all="ignore"): r1h = np.vstack([np.full((1, m), np.nan), c[1:] / c[:-1] - 1]); r4h = np.vstack([np.full((4, m), np.nan), c[4:] / c[:-4] - 1]); U_ = UNI0 & np.isfinite(c); nU = np.maximum(U_.sum(1), 1)
KR1 = np.nansum((r1h < -0.05) & U_, 1) / nU > 0.5; KR4 = np.nansum((r4h < -0.08) & U_, 1) / nU > 0.5
def okno(K_, k_): return pd.Series(K_.astype(float)).rolling(k_, min_periods=1).max().to_numpy() > 0
print("godzin krachu: 1h>50% monet -5%:", int(KR1[start:].sum()), " 4h>50% monet -8%:", int(KR4[start:].sum()))
_wej0 = _wej; LIM = {}
def _wej(zr, j, u1, saldo, otw, g):
    if zr != "SHR":
        g0 = max(g - 1, 0)
        if LIM.get("krach") is not None and zr in ("DEV", "SNP") and LIM["krach"][g if LIM.get("tasama") else g0]: return 0.0
        cap = LIM.get("cap")
        if cap and (LIM.get("cap_zr") in (None, zr)) and (LIM.get("cap_kr") is None or LIM["cap_kr"][g0]) and u1 + sum(q["u1"] + q["u2"] for q in otw.values() if q["j"] == j) > cap * saldo: return 0.0
    if LIM.get("maks") and len(otw) >= LIM["maks"]: return 0.0
    return _wej0(zr, j, u1, saldo, otw, g)
_noga0 = _noga
def _noga(j, u2, saldo, otw):
    cap = LIM.get("cap")
    if cap and LIM.get("cap_kr") is None and u2 + sum(q["u1"] + q["u2"] for q in otw.values() if q["j"] == j) > cap * saldo: return False
    return _noga0(j, u2, saldo, otw)
def licz(R, w, P_, ub=None, reg=None, **lim):
    global REG
    LIM.clear(); LIM.update(lim); reg = dict(prz=0.10, **(reg or {})); ub = UBP if ub is None else ub; REG = reg; reset(); TX["DEV"] = P_
    mm, W0 = licz3(w, ub, **POZ0); d = metryki(w, mm, W0, P_); reset(); W_, z_, ro_, _ = portfel3(ub, **POZ0); E = pd.Series(ro_, index=pd.DatetimeIndex(idx)).iloc[start:]
    M_ = E.resample("ME").last(); MIES[w] = np.log(M_ / M_.shift().fillna(START)); tg = E.resample("W").last().pct_change(); q = np.sort(W_.usd.to_numpy() / np.maximum(z_[W_.f.to_numpy()], 1) * 100)
    d.update(calmar=round(d["rocznie"] / abs(d["spadek"]), 2), naj1=round(q[0], 1), naj10=round(q[:10].sum(), 1), ogon5=round(q[:max(1, len(q) // 20)].mean(), 2), najg48=round(float((E / E.shift(48) - 1).min() * 100), 1), najg_tydz=round(tg.min() * 100, 1), najg_mies=round((np.exp(MIES[w].min()) - 1) * 100, 1), pozycji=len(W_))
    R.append(d); LIM.clear(); return d
KOL_ = ["wariant", "rocznie", "spadek", "calmar", "naj1", "naj10", "ogon5", "najg48", "najg_tydz", "najg_mies", "r2023", "r2024", "r2025", "r2026", "pozycji", "lepszy"]
for nm, u in UNIW.items():
    A = zrob(u); R = []; w0 = "baza"; licz(R, w0, A)
    for cp in (0.06, 0.08, 0.10, 0.12, 0.15): licz(R, f"limit na monete {cp:.0%}", A, cap=cp)
    for cp in (0.06, 0.10): licz(R, f"limit na monete {cp:.0%} tylko DEV", A, cap=cp, cap_zr="DEV"); licz(R, f"limit na monete {cp:.0%} tylko w krachu", A, cap=cp, cap_kr=okno(KR4, 24))
    for k_ in (10, 15, 20, 30): licz(R, f"maks {k_} pozycji", A, maks=k_)
    for x_ in (0.05, 0.08): licz(R, f"stop tygodniowy -{x_:.0%}", A, reg=dict(tydz=x_))
    licz(R, "pauza koszyka 48h po 3 stratach", A, reg=dict(seria=3))
    for kn, K_ in (("1h", KR1), ("4h", KR4)):
        for o_ in (2, 24): licz(R, f"tryb krach {kn}, {o_}h po, bez DEV i SNP", A, krach=okno(K_, o_))
    licz(R, "tryb krach 4h lacznie z godzina krachu", A, krach=okno(KR4, 2), tasama=True)
    for z_ in ("DEV", "SNP", "TRD", "NOW", "SHR"): ub_ = dict(UBP); ub_[z_] = 0.0; licz(R, f"BEZ {z_}", A, ub=ub_)
    for tp in (0.10, 0.15, 0.20, 0.25, 0.35, 0.50): ustaw(u); B_ = gen(TP=tp); wroc(); licz(R, f"cel +{tp:.0%}", B_)
    for d in R: d["lepszy"] = lepszy(d["wariant"], w0)
    print(f"\n=== {nm} ==="); print(pd.DataFrame(R)[KOL_].to_string(index=False), flush=True)
print(f"czas {time.time()-T28:.0f}s")
