#!/usr/bin/env python3
"""TEN SAM OKRES CO PAPIER (2026-12-27): obecny ZBR w tescie na danych do 26.12.2026, start 1000 USDT 28.11. Cel liczony poprawnie (5m, po wypelnieniu).
Wypisuje transakcje testu z okresu (do porownania z papierem lokalnie) i wynik okresu; dla uklady: z celem/dokupieniem i bez."""
s9 = open("zbr_diagnoza.py").read()
exec(s9.split('\nprint(f"\\ndane 1h do')[0].split('"""', 2)[2])
OD_ = pd.Timestamp("2026-11-28 04:00"); f0 = int(np.searchsorted(pd.DatetimeIndex(idx).asi8, pd.DatetimeIndex([OD_]).as_unit(pd.DatetimeIndex(idx).unit).asi8[0]))
kon = int(np.flatnonzero(np.isfinite(c[:, kol.index("BTCUSDT")]))[-1]); print("dane do", idx[kon], "start okresu", idx[f0])
def okres(w, Q, pokaz=False, **reg):
    global REG
    REG = reg; reset(); TX["DEV"] = Q; mk_ = {k_: v_.f.to_numpy() >= f0 for k_, v_ in TX.items()}
    W_, z_, ro_, _ = portfel3(UBP, maska=mk_, **POZ0); s_ = ro_[f0:kon + 1]
    print(f"{w}: saldo z otwartymi {s_[-1]:.1f}, najnizej {(s_ / np.maximum.accumulate(s_) - 1).min()*100:.1f}%, transakcji {len(W_)} | " + ", ".join(f"{z} {len(g)} tx {g.usd.sum():+.1f} WR {(g.usd > 0).mean():.0%}" for z, g in W_.groupby("zr")))
    if pokaz:
        print("CSV_START"); print("zr,sym,wejscie,wyjscie,wklad,usd")
        for q in W_.sort_values("f").itertuples(): print(f"{q.zr},{kol[q.j][:-4]},{idx[q.f]},{idx[min(q.ex, n-1)]},{q.wklad:.1f},{q.usd:.2f}")
        print("CSV_KONIEC")
for tp in (0.30, 0):
    baza("5m", tp); Q = zflash(); T_ = P.f.to_numpy() >= f0; print(f"\ncel {tp:.0%}: wejsc DEV w okresie {T_.sum()}, z dokupieniem {(ok & (x >= .134) & T_).sum()}, bez swiec 5m {(~ok & T_).sum()}")
    okres("  bez dokupienia, bez przerwy", P); okres("  z dokupieniem i przerwa", Q, pokaz=tp == 0.30, prz=0.10)
