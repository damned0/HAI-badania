#!/usr/bin/env python3
"""ZBR + KOSZYK HYBRYDY NA MLODYCH (2026-10-28, "No licz").
hyb_mlode.py: hybryda na mlodych monetach z wejsciem rynkowym PF 1,11 (jedyny wariant hybrydy na plus po kosztach).
Tu: ile to wnosi do konta. Glowny = ZBR na U100 (DEV/SNP/FNL/ONE + HYB limitem jak live, rezerwa 30% na dokladki, saldo 1000).
Koszyk = hybryda rynkowo na mlodych (swiat _mlode na tamten dzien, prog 0,9913, cel/stop 1,5 rozst. / 6 h, koszt+funding),
grany osobno od saldo 1000 z blokada hybrydy jak live; stawka 0,5 jednostki (jak HYB w ZBR) albo 1,0.
Laczne = glowny x (1-U) + koszyk x U (przyblizenie: dwa koszyki jednego konta bez wspolnego skladania), U = 0/10/20/30%.
Okres: sygnaly hybrydy 2025-02-20..2026-08-13. Metryki: rocznie, spadek dzienny, najgorszy miesiac, miesiace na plus,
kwartaly, korelacja miesieczna, koszyk sam (WR, PF, TxPD, spadek)."""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import swiat_u100 as U
import wfv_reguly as R_
import mlode as ML
import hyb_mlode as HM
UDZ = [float(x) for x in os.environ.get("KOSZYK_UDZIALY", "0.1,0.2,0.3").split(",")]


def dzienny(w, Wd):
    tx = w["txdf"]; idx, n = Wd["idx"], Wd["n"]
    s = pd.Series(tx.pnl.to_numpy(), index=idx[np.clip(np.ceil(tx.pl.to_numpy()).astype(int), 0, n - 1)])
    return s.groupby(s.index.floor("D")).sum()


def opis(nz, d, dni, lat, tx=None):
    d = d.reindex(dni, fill_value=0.0); sal = 1000 + d.cumsum()
    rok = (sal.iloc[-1] / 1000) ** (1 / lat) * 100 - 100; dd = (sal / sal.cummax() - 1).min() * 100
    m = sal.resample("ME").last(); mp = (m / m.shift(1).fillna(1000) - 1) * 100
    q = sal.resample("QE").last(); qp = (q / q.shift(1).fillna(1000) - 1) * 100
    ex = ""
    if tx is not None and len(tx):
        p = tx.pnl; ex = f" | WR {(p > 0).mean():5.1%} PF {p[p > 0].sum() / max(-p[p < 0].sum(), 1e-9):4.2f} TxPD {len(p) / len(dni):4.2f}"
    print(f"  {nz:<46} | wynik {sal.iloc[-1] - 1000:+7.0f} | rocznie {rok:+6.1f}% | spadek {dd:6.1f}% | najg. mies {mp.min():+5.1f}% | "
          f"mies. na plus {(mp > 0).mean():4.0%}{ex} | kw: " + " ".join(f"{i_.year}Q{i_.quarter}:{v:+.1f}" for i_, v in qp.items()), flush=True)
    return mp


def main():
    Wm = U.zbuduj(); im = Wm["idx"]
    t0, t1 = pd.to_datetime(HM.H._t.min()), pd.to_datetime(HM.H._t.max())
    od_m, do_m = int(im.searchsorted(t0)), int(im.searchsorted(t1))
    dni = pd.date_range(t0.floor("D"), t1.floor("D"), freq="D"); lat = len(dni) / 365
    Pm = [dict(e, i=i) for i, e in enumerate(Wm["P"])]
    gm = U.graj(Wm, Pm, U.SYS4 + ["HYB"], od=od_m, do_=do_m, ekstra=dict(E=40, m=0.25, usd=0.0), rezerwa_dok=0.3)
    Dm = dzienny(gm, Wm)
    print(f"\n=== OKRES {t0:%Y-%m-%d}..{t1:%Y-%m-%d} ({lat:.2f} roku) [{U.GIELDA}]", flush=True)
    mm = opis("GLOWNY ZBR (U100 + HYB limitem, rezerwa 30%)", Dm, dni, lat, gm["txdf"])
    R_.reguly = ML.reguly_mlode
    Wy = U.zbuduj(regula="_mlode"); iy, J, M = Wy["idx"], {s: j for j, s in enumerate(Wy["kol"])}, Wy["M"]
    ro_ = pd.DataFrame(Wy["S"]["h"] - Wy["S"]["l"]).rolling(14, min_periods=10).mean().to_numpy()
    B = HM.H[HM.H.hyb_pct >= HM.PROG]; ti = iy.get_indexer(pd.to_datetime(B._t))
    for w1 in [float(x) for x in os.environ.get("KOSZYK_STAWKI", "25,50,100").split(",")]:
        N = []
        for s, t in zip(B.symbol, ti):
            j = J.get(s)
            if j is None or t < 0 or not M[t, j]: continue
            x = HM.noga(Wy, j, t, 0.0, ro_, pelna=True)
            if x is None: continue
            N.append(dict(sys="HYB", j=j, t1=t + 1.0, wyj=x[1], r1=x[0], ce1=x[2], w1=w1, t2=None, m1=x[3], i=len(N)))
        od_y, do_y = int(iy.searchsorted(t0)), int(iy.searchsorted(t1))
        gy = U.graj(Wy, N, ["HYB"], od=od_y, do_=do_y, ekstra=None, rezerwa_dok=0.0, hyb_blok=None)   # 28.10: blokada HYB czeka na zysk doktryn — w osobnym koszyku nigdy by sie nie zdjela
        Dy = dzienny(gy, Wy)
        print(f"\n--- KOSZYK hybryda mlode rynkowo, stawka {w1 / 50:.1f} jednostki (nog {len(N)}):", flush=True)
        my = opis("koszyk sam (saldo 1000)", Dy, dni, lat, gy["txdf"])
        kor = pd.concat([mm, my], axis=1).fillna(0).corr().iloc[0, 1]
        print(f"     korelacja miesieczna z glownym {kor:+.2f}", flush=True)
        for u in UDZ:
            opis(f"LACZNIE glowny {1 - u:.0%} + koszyk {u:.0%}", Dm.mul(1 - u).add(Dy.mul(u), fill_value=0), dni, lat)
        opis("NA WOLNYM KAPITALE: glowny 100% + koszyk obok", Dm.add(Dy, fill_value=0), dni, lat)   # 28.10: ZBR i tak stoi z gotowka poza krachami


if __name__ == "__main__":
    main()
