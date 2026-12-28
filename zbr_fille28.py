#!/usr/bin/env python3
"""JAKOSC WYPELNIEN DEV (28.12, pomysl uzytkowniczki 4). A = obecna regula (przebicie limitu o 0,2%, koszt 0,2%). B = spread i poslizg (przebicie 0,5%,
gorsze wyjscie, wiecej na malo plynnych). C = ostrozne: kolejka i krotkie dotkniecie na swiecach 5m, czesciowe wypelnienie wg glebokosci przebicia.
C liczone na TYCH SAMYCH zleceniach co A. Swiece Binance (na zywo Gate)."""
exec(open("zbr_wsp29.py").read())
def koszt(P_, k):
    k = np.broadcast_to(k, len(P_)); return P_.assign(r1=P_.r1 - k, r2=P_.r2 - k)
def mal(P_): r_ = rank[np.maximum(P_.f.to_numpy() - 24, 0), P_.j.to_numpy()]; return np.where(r_ <= 30, 0.1, np.where(r_ <= 100, 0.25, 0.5))   # dodatkowy poslizg w obie strony razem, %
def slad(P_, pole="f", lim="e1"):
    """godzina wypelnienia i nastepna: przebicie limitu (%) i liczba swiec 5m z dolkiem ponizej limitu o 0,2%"""
    D, K = np.full(len(P_), np.nan), np.full(len(P_), np.nan)
    for i, (j, f, l1) in enumerate(zip(P_.j.to_numpy(), P_[pole].to_numpy(), P_[lim].to_numpy())):
        if f < 0: continue
        q = m5(int(j))
        if q is None: continue
        a, e = np.searchsorted(q[0], ms_h[f]), np.searchsorted(q[0], ms_h[f] + 2 * 3600_000); lo = q[2][a:e]
        if len(lo) < 12 or lo.min() > l1: continue
        D[i] = (1 - lo.min() / l1) * 100; K[i] = (lo <= l1 * 0.998).sum()
    return D, K
for nm, u in UNIW.items():
    R = []; A = zrob(u); w0 = nm + " A obecna"; dodaj(R, w0, A)
    pen0 = PENL
    for p_ in (0.5, 1.0):
        PENL = p_; B = zrob(u); dodaj(R, f"{nm} B przebicie {p_}%", B); dodaj(R, f"{nm} B przebicie {p_}% + poslizg wg plynnosci", koszt(B, mal(B)))
        dodaj(R, f"{nm} B przebicie {p_}% + poslizg x2", koszt(B, 2 * mal(B)))
    PENL = pen0; dodaj(R, f"{nm} B sam poslizg wg plynnosci", koszt(A, mal(A))); dodaj(R, f"{nm} B sam poslizg x2", koszt(A, 2 * mal(A)))
    D, K = slad(A); D2, K2 = slad(A, "f2", "e2"); ma5 = np.isfinite(D); print(f"{nm}: wejsc {len(A)}, ze sladem 5m {ma5.mean():.0%}; przebicie % kwantyle 5/10/25/50: {np.nanpercentile(D, [5, 10, 25, 50]).round(2)}; swiec 5m ponizej: {np.nanpercentile(K, [5, 10, 25, 50])}")
    for t_ in (0, 1, 2, 3, 6): q_ = K[ma5] <= t_; print(f"   do {t_} swiec ponizej: {q_.mean():.1%} wejsc, sredni wynik {A.r1.to_numpy()[ma5][q_].mean() if q_.any() else np.nan:+.2f}% wobec {A.r1.to_numpy()[ma5][~q_].mean():+.2f}%")
    def noga2(P_, ok2): return P_.assign(f2=np.where((P_.f2 >= 0) & ~ok2, -1, P_.f2))
    for t_ in (2, 3, 6):
        ok1 = ~ma5 | (K >= t_); ok2 = ~np.isfinite(K2) | (K2 >= t_); dodaj(R, f"{nm} C min {t_} swiec 5m", noga2(A, ok2)[ok1].reset_index(drop=True))
    cz = np.where(ma5, np.clip(D / 1.0, 0.0, 1.0), 1.0); cz = np.where(cz < 0.2, 0, cz)
    C_ = A.assign(sx=A.sx * cz)[cz > 0].reset_index(drop=True); dodaj(R, f"{nm} C czesciowe (pelne od przebicia 1%)", C_); dodaj(R, f"{nm} C czesciowe + poslizg wg plynnosci", koszt(C_, mal(C_)))
    ok1 = ~ma5 | (K >= 3); C3 = noga2(A, ~np.isfinite(K2) | (K2 >= 3)).assign(sx=A.sx * cz)[ok1 & (cz > 0)].reset_index(drop=True); dodaj(R, f"{nm} C wszystko naraz (3 swiece, czesciowe, poslizg x2)", koszt(C3, 2 * mal(C3)))
    print(f"\n=== {nm} ==="); tab28(R, w0)
print(f"czas {time.time()-T28:.0f}s")
