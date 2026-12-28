#!/usr/bin/env python3
"""WEJSCIE DEV: ZLECENIE CZEKAJACE kontra KUPNO PO RYNKU PO DOTKNIECIU (28.12, dokument uzytkowniczki) + wklad shortow + mapa zajetego kapitalu.
Rynek = zamkniecie swiecy 5m, w ktorej cena dotknela poziomu (opoznienie 0-5 min), i nastepnej (5-10 min). Te same wejscia, te same wyjscia."""
exec(open("zbr_wsp29.py").read())
_CL = {}
def zamk5(j):
    if j not in _CL:
        s = kol[j]; p_ = pliki.get(s[:-4] if s.endswith("USDT") else s); q = None if p_ is None else pd.read_parquet(p_, columns=["ms", "low", "close"]); _CL[j] = None if q is None else (q.ms.to_numpy().astype(np.int64), q.low.to_numpy(float), q.close.to_numpy(float))
    return _CL[j]
def rynek(j, f, lim, op):
    q = zamk5(int(j))
    if q is None or f < 0: return np.nan
    a, e = np.searchsorted(q[0], ms_h[f]), np.searchsorted(q[0], ms_h[f] + 3600_000); t_ = np.flatnonzero(q[1][a:e] <= lim)
    if not len(t_): return np.nan
    k_ = a + t_[0] + op; return float(q[2][k_]) if k_ < len(q[2]) else np.nan
def przelicz(P_, op):
    a = np.array([rynek(j, f, x, op) for j, f, x in zip(P_.j, P_.f, P_.e1)]); b = np.array([rynek(j, f, x, op) for j, f, x in zip(P_.j, P_.f2, P_.e2)])
    a_, b_ = np.where(np.isfinite(a), a, P_.e1), np.where(np.isfinite(b), b, P_.e2); K = KOSZT
    return P_.assign(r1=((1 + (P_.r1 + K) / 100) * P_.e1 / a_ - 1) * 100 - K, r2=((1 + (P_.r2 + K) / 100) * P_.e2 / b_ - 1) * 100 - K, e1=a_, e2=b_), (a_ / P_.e1.to_numpy() - 1) * 100
for nm, u in UNIW.items():
    A = zrob(u); R = []; w0 = f"{nm} zlecenie czeka na gieldzie"; dodaj(R, w0, A)
    for op, o_ in ((0, "0-5 min"), (1, "5-10 min")):
        Q, s_ = przelicz(A, op); print(f"{nm} rynek {o_}: poslizg sr {s_.mean():+.2f}%, mediana {np.median(s_):+.2f}%, kwantyle 25/75/90 {np.percentile(s_, [25, 75, 90]).round(2)}; sr wynik wejscia {A.r1.mean():+.2f}% -> {Q.r1.mean():+.2f}%")
        dodaj(R, f"{nm} po rynku po {o_}", Q); w_ = s_ <= 0.5; dodaj(R, f"{nm} po {o_} tylko gdy cena dalej przy poziomie (<=0,5%)", Q[w_].reset_index(drop=True)); print(f"   zostaje {w_.mean():.0%} wejsc; te pominiete mialyby {A.r1[~w_].mean():+.2f}%, te wziete {A.r1[w_].mean():+.2f}%")
    print(f"\n=== {nm}: WEJSCIE ==="); tab28(R, w0)
    # shorty
    R = []; E_ = {}
    for sh in (0.2, 0.0):
        ub_ = dict(UBP); ub_["SHR"] = sh; w = f"{nm} short {sh:.0%}"; d = bieg2(w, A, ub=ub_); reset(); TX["DEV"] = A; W_, z_, ro_, _ = portfel3(ub_, **POZ0); s_ = pd.Series(ro_, index=pd.DatetimeIndex(idx)).iloc[start:].resample("D").last().ffill().pct_change().dropna() * 100
        E_[sh] = s_; d["dzien_sd"] = round(s_.std(), 2); d["naj5dni"] = round(s_.nsmallest(5).mean(), 1); R.append(d)
    KO28 += [k for k in ("dzien_sd", "naj5dni") if k not in KO28]; print(f"\n=== {nm}: SHORTY ==="); tab28(R, f"{nm} short 20%")
    zl = E_[0.0].nsmallest(20).index; print("20 najgorszych dni bez shortow: srednio bez", round(E_[0.0][zl].mean(), 2), "z shortami", round(E_[0.2][zl].mean(), 2))
    # kapital
    TX["DEV"] = A; bieg2(nm, A, pelny=False); W_, z_, ro_ = rowno(); z1 = np.zeros(n + 2); np.add.at(z1, W_.f.to_numpy(), W_.wklad.to_numpy()); np.add.at(z1, W_.ex.to_numpy() + 1, -W_.wklad.to_numpy())
    zaj = np.cumsum(z1)[:n] / np.maximum(z_, 1); s_ = zaj[start:]; print(f"\n=== {nm}: KAPITAL === zajete srednio {s_.mean():.0%}, mediana {np.median(s_):.0%}; godzin >80%: {(s_ > .8).mean():.1%}, >95%: {(s_ > .95).mean():.1%}")
    wz = {(zr, f, j) for zr, f, j in zip(W_.zr, W_.f, W_.j)}
    for k_ in ("DEV", "SNP", "NOWY", "NOW"):
        P_ = TX[k_]; zr = "SHR" if k_ == "NOWY" else k_; ok_ = np.array([(zr, f, j) in wz for f, j in zip(P_.f, P_.j)]); g_ = zaj[np.minimum(P_.f.to_numpy(), n - 1)]; r_ = P_.r1.to_numpy()
        print(f"  {zr}: kandydatow {len(P_)}, wzietych {ok_.mean():.0%} (sr {r_[ok_].mean():+.2f}%), pominietych sr {r_[~ok_].mean() if (~ok_).any() else np.nan:+.2f}%; pominietych przy zajetym >80%: {((~ok_) & (g_ > .8)).sum()} (sr {r_[(~ok_) & (g_ > .8)].mean() if ((~ok_) & (g_ > .8)).any() else np.nan:+.2f}%)", flush=True)
    # mechanizm strat DEV
    X = A.copy(); f_, e_, j_ = X.f.to_numpy(), X.ex.to_numpy(), X.j.to_numpy()
    mfe = np.array([np.nanmax(h[a + 1:b + 1, k]) / l1_ - 1 if b > a else 0 for a, b, k, l1_ in zip(f_, e_, j_, X.e1)]) * 100; mae = np.array([np.nanmin(l[a:b + 1, k]) / l1_ - 1 for a, b, k, l1_ in zip(f_, e_, j_, X.e1)]) * 100
    f_s = np.sort(f_); nar = np.searchsorted(f_s, f_ + 6) - np.searchsorted(f_s, f_ - 6)
    S = X.r1.to_numpy() < -5; ty = np.where(mfe < 2, "nigdy nie odbila (<2%)", np.where(mfe < 8, "slabe odbicie 2-8%", "odbila >8% i spadla")); print(f"\n=== {nm}: STRATY DEV gorsze niz -5%: {S.sum()} z {len(X)} ==="); Y = pd.DataFrame(dict(typ=ty, r=X.r1, mfe=mfe, mae=mae, razem=np.where(nar >= 5, "5+ monet w 6h", "samotnie")))[S]
    print(Y.groupby("typ").agg(n=("r", "size"), sr=("r", "mean"), suma=("r", "sum"), mae=("mae", "mean")).round(1).to_string()); print(Y.groupby("razem").agg(n=("r", "size"), sr=("r", "mean"), suma=("r", "sum")).round(1).to_string(), flush=True)
print(f"czas {time.time()-T28:.0f}s")
