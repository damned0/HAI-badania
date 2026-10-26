#!/usr/bin/env python3
"""KOSZYK MLODYCH MONET (2026-10-26, punkt 4: "efekt BTW" — LAB/LIV zarabiaja glownie na mlodej monecie spoza U100).

Uniwersum mlodych na tamten dzien: top 150 obrotu (min(Binance, Gate), poprzedni miesiac) z kontraktem mlodszym niz 24 mies.
(wfv_reguly PROGI=3 "_mlode"); wariant "6-24" bez monet mlodszych niz 6 mies. (wiek od gb_lista.pierwszy).
Te same zrodla co ZBR (DEV/SNP/FNL/ONE, te same parametry), osobny koszyk o udziale U salda (stawka 4% x U, pulap U x saldo),
bezpieczniki jak ZBR; wariant "krach wszystkim": pauza krachu (rynek 12 h <= -8%) dla WSZYSTKICH zrodel koszyka, nie tylko FNL/ONE.
Odniesienie: glowny ZBR na U100 (DEV/SNP/FNL/ONE, rezerwa 30% na dokladki). Laczne = glowny x (1-U) + mlode (przyblizenie bez
skladania stawki). Metryki: rocznie, spadek zrealizowany, spadek z otwartymi, najgorszy miesiac, WR, TxPD, lata, korelacja miesieczna."""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wfv_reguly as R_
import swiat_u100 as U
_ORIG = R_.reguly
UDZ = [float(x) for x in os.environ.get("MLODE_UDZIALY", "0.05,0.1").split(",")]


def reguly_mlode(D):
    stare = os.environ.get("PROGI"); os.environ["PROGI"] = "3"
    try: r = _ORIG(D)
    finally: os.environ["PROGI"] = stare or ""
    L = pd.read_csv(os.path.join(U.TU, "gb_lista.csv")); pierwszy = dict(zip(L.sym, L.pierwszy))
    wiek = lambda s, m: (pd.Period(m, "M") - pd.Period(pierwszy.get(s, m), "M")).n
    r["_mlode 6-24"] = {m: {s for s in ss if wiek(s, m) >= 6} for m, ss in r["_mlode"].items()}
    return r


def mies(w, Wd, U_):
    tx = w["txdf"]; idx, n = Wd["idx"], Wd["n"]
    s = pd.Series(tx.pnl.to_numpy(), index=idx[np.clip(np.ceil(tx.pl.to_numpy()).astype(int), 0, n - 1)])
    return s.groupby(s.index.to_period("M")).sum()


def opis(nz, w, m, saldo0, lat):
    kon = saldo0 + m.sum(); rok = (kon / saldo0) ** (1 / lat) * 100 - 100 if kon > 0 else -100
    kum = saldo0 + m.cumsum(); mp = m / kum.shift(1).fillna(saldo0) * 100
    lata = m.groupby(m.index.year).sum()
    print(f"  {nz:<44} | wynik {m.sum():+8.0f} USDT ({rok:+6.1f}%/rok od {saldo0:.0f}) | spadek zreal. {w['dd_r']:6.1f}% / z otwartymi {w['dd_ch']:6.1f}% "
          f"| najg. mies {mp.min():+6.1f}% | WR {w['tr']:5.1%} TxPD {w['txpd']:4.2f} | lata " + " ".join(f"{y}:{v:+.0f}" for y, v in lata.items()), flush=True)


def main():
    t_ = __import__("time").time()
    Wm = U.zbuduj()                                     # glowny U100
    lat = (Wm["n"] - Wm["od"]) / 24 / 365
    os.environ.setdefault("MIES_EXTRA", "")
    gm = U.graj(Wm, [dict(e, i=i) for i, e in enumerate(Wm["P"])], U.SYS4, ekstra=dict(E=40, m=0.25, usd=0.0), rezerwa_dok=0.3)
    Mm = mies(gm, Wm, 1.0)
    print("\n=== GLOWNY ZBR (U100, DEV/SNP/FNL/ONE, rezerwa 30%), saldo 1000:", flush=True); opis("glowny", gm, Mm, 1000, lat)
    R_.reguly = reguly_mlode
    for reg in ("_mlode", "_mlode 6-24"):
        Wy = U.zbuduj(regula=reg)
        P = [dict(e, i=i) for i, e in enumerate(Wy["P"])]
        mon = sorted({Wy["kol"][e["j"]] for e in Wy["P"]})
        print(f"\n=== KOSZYK MLODYCH [{reg}]: monet z nogami {len(mon)} (np. {', '.join(mon[:12])})", flush=True)
        for s in U.SYS4 + ["HYB"]:
            r = np.array([e["r1"] for e in Wy["P"] if e["sys"] == s])
            if len(r): print(f"     nogi {s}: {len(r)}, sr. {r.mean():+.2f}%, WR {(r > 0).mean():.1%}, ogon 1% {np.percentile(r, 1):+.1f}%", flush=True)
        krach_all = lambda e, czas: 0.0 if Wy["blok"][min(max(int(czas), 0), Wy["n"] - 1)] else 1.0
        for nz, ss, kw in (("jak glowny", U.SYS4, {}), ("krach wszystkim", U.SYS4, dict(mnoz_t=krach_all)),
                           ("tylko hybryda", ["HYB"], {}), ("SNP+FNL+hybryda", ["SNP", "FNL", "HYB"], {})):
            w = U.graj(Wy, P, ss, ekstra=dict(E=40, m=0.25, usd=0.0), rezerwa_dok=0.3, **kw)
            My = mies(w, Wy, 1.0)
            opis(f"mlode samo (saldo 1000) — {nz}", w, My, 1000, lat)
            kor = pd.concat([Mm, My], axis=1).fillna(0).corr().iloc[0, 1]
            for u in UDZ:
                L_ = Mm.mul(1 - u).add(My.mul(u), fill_value=0)
                kon = 1000 + L_.sum(); rok = (kon / 1000) ** (1 / lat) * 100 - 100
                kum = 1000 + L_.cumsum(); mp = L_ / kum.shift(1).fillna(1000) * 100
                print(f"     LACZNIE glowny {1 - u:.0%} + mlode {u:.0%} [{nz}]: {rok:+6.1f}%/rok (glowny sam {((1000 + Mm.sum()) / 1000) ** (1 / lat) * 100 - 100:+.1f}%), "
                      f"najg. mies {mp.min():+.1f}% (glowny {(Mm / (1000 + Mm.cumsum()).shift(1).fillna(1000) * 100).min():+.1f}%), korelacja mies. {kor:+.2f}", flush=True)
    print(f"(czas {__import__('time').time() - t_:.0f} s)")


if __name__ == "__main__":
    main()
