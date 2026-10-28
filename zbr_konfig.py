#!/usr/bin/env python3
"""KONFIGURACJA DOCELOWA NA JEDNYM SALDZIE (2026-10-24, "saldo 1000$ i co 100$ zwiekszaj ekspozycje; tez 200$ i 500$").
 Koszyki jednego konta (saldo 1000 USDT na start, 2023-01..2026-09):
   C      = ZBR dzis (DEV/SNP/FNL/ONE, 4%, 40+40 miejsc x0,25, pulap = saldo, krach, bezpieczniki, dokladka FNL 18%)
   C+T    = koszyk glowny SYS4 80% (stawka 3,2%, pulap 0,8 salda) + TREND BTC/ETH 20% (po 10%, dzienne zamkniecie > SMA 50, inaczej gotowka)
   K      = koszyk glowny DEV/FNL/ONE 80% + koszyk SNP 20% (stawka 0,8%, pulap 0,2 salda)
   K+T    = glowny 60% + SNP 20% + trend 20%
 Skalowanie: stala stawka (jak dzis) albo stawka rosnie skokowo co 100 / 200 / 500 USDT salda CALEGO konta (zew = wynik
 pozostalych koszykow, 3 iteracje do zbieznosci). Trend na kontraktach: koszt 0,12% przy zmianie sygnalu + funding za trzymanie,
 wielkosc = 10% salda konta (skokowo jak reszta) ustalana przy wejsciu, liczona dziennie.
 Metryki: saldo koncowe, rocznie, najglebszy spadek salda (zrealizowane + trend dziennie), najgorszy miesiac, lata, WR/TxPD."""
import os, sys, time
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import swiat_u100 as U
m5, z = U.m5, U.z
SYS4 = U.SYS4; KOSZT, HMS, B = z.KOSZT, z.HMS, m5.B
EK = dict(ekstra=dict(E=40, m=0.25, usd=0.0))
GRAJ_EXTRA = {}    # 26.10 zapas_krach.py: dodatkowe argumenty z.graj (rezerwa_dok, rezerwa_gdy)
PRZED_GRA = None   # 25.10 wyjscia_be.py: funkcja (P, Wd) -> P, zmienia nogi po dokladce FNL, przed portfelem


def main():
    Wd = U.zbuduj(); P, S, idx, n, fund, od, kol = Wd["P"], Wd["S"], Wd["idx"], Wd["n"], Wd["fund"], Wd["od"], Wd["kol"]
    t0 = idx[0].value // 10 ** 6; g5 = lambda x: int((x * HMS + t0) // B)
    Q = []
    for e in P:   # dokladka FNL 18% jak na zywo
        if e["sys"] == "FNL" and os.path.exists(f"{m5.SP}/m5/{kol[e['j']]}.parquet"):
            r = m5.wczytaj(kol[e["j"]])
            if r is not None:
                b0, lo, cl = r; a = g5(e["t1"]) - b0; b = g5(e["wyj"]) - b0 - 1
                if 0 <= a <= b < len(lo):
                    wy = e["ce1"] * (1 + (e["r1"] + fund(e["j"], e["t1"], e["wyj"]) + KOSZT) / 100)
                    lim2 = e["ce1"] / 0.90 * 0.82; ok = lo[a:b + 1] <= lim2 * (1 - 0.0075)
                    if ok.any():
                        k = int(np.argmax(ok)); t2 = min(((b0 + a + k + 1) * B - t0) / HMS, e["wyj"] - 1e-6)
                        e = dict(e, t2=t2, r2=(wy / lim2 - 1) * 100 - KOSZT - fund(e["j"], t2, e["wyj"]), w2=100.0, ce2=lim2, m2=e["m1"])
        Q.append(e)
    if PRZED_GRA is not None: Q = PRZED_GRA(Q, Wd)
    P = [dict(e, i=i) for i, e in enumerate(Q)]
    lat = (n - od) / 24 / 365
    print(f"  dane od {idx[0]}, ocena od {idx[od]} do {idx[n - 1]} ({lat:.2f} lat)", flush=True)
    # TREND: dzienne zamkniecia 00 UTC z godzinowych
    c = S["c"]; jb, je = list(kol).index("BTC"), list(kol).index("ETH")
    godz = np.where(idx.hour == 0)[0]                       # swieca 00:00 -> jej zamkniecie o 01:00; bierzemy zamkniecie swiecy 23:00 = c[g-1]
    dni = [g for g in godz if g >= 1]
    TR = {}
    for j in (jb, je):
        cz = np.array([c[g - 1, j] for g in dni]); sma = pd.Series(cz).rolling(50).mean().to_numpy()
        TR[j] = (cz, cz > sma)                              # sygnal znany na koncu doby d, pozycja na dobe d+1

    def trend(sal, u=0.2):   # sal(czas) -> saldo konta do wielkosci; zwraca tablice godzinowa skumulowanego wyniku trendu (USDT)
        pn = np.zeros(n)
        for j, (cz, sg) in TR.items():
            poz = 0.0
            for d in range(len(dni) - 1):
                g0, g1 = dni[d], dni[d + 1]
                if g0 < od: continue
                chce = bool(sg[d])
                if chce and poz == 0.0: poz = u / 2 * sal(g0); pn[g0] -= poz * KOSZT / 100
                elif not chce and poz > 0.0: pn[g0] -= poz * KOSZT / 100; poz = 0.0
                if poz > 0.0:
                    r_ = cz[d + 1] / cz[d] - 1 - fund(j, g0, g1) / 100
                    pn[g1 - 1] += poz * r_; poz *= 1 + r_         # pozycja plynie z cena (bez codziennego wyrownania)
        return np.cumsum(pn)

    def kum(tx):
        a = np.zeros(n)
        if len(tx): np.add.at(a, np.clip(np.ceil(tx.pl.to_numpy()).astype(int), 0, n - 1), tx.pnl.to_numpy())
        return np.cumsum(a)

    def konfig(ks, krok, z_trendem):
        ut = z_trendem if isinstance(z_trendem, float) else 0.2
        """ks: lista (systemy, udzial); krok None = stala stawka. Zwraca godzinowa krzywa zrealizowanego wyniku konta + tx."""
        kz = [np.zeros(n) for _ in ks]; kt = np.zeros(n); txs = [None] * len(ks); ko = [np.zeros(n) for _ in ks]
        for it in range(3 if (krok or z_trendem) else 1):
            razem = sum(kz) + kt
            for q, (ss, u) in enumerate(ks):
                inne = razem - kz[q]
                zf = (lambda cz_, inne=inne: inne[min(int(cz_), n - 1)]) if krok else None
                kw = dict(EK, proc=4.0 * u, pulap_mn=u, zew=zf, **GRAJ_EXTRA)
                if krok: kw.update(rosnie=True, krok=krok)
                w = U.graj(Wd, P, ss, **kw); txs[q] = w["txdf"]; kz[q] = kum(w["txdf"]); ko[q] = w.get("otwarte", np.zeros(n))
            if z_trendem:
                razem = sum(kz)
                if krok: kt = trend(lambda g: max(np.floor((1000 + razem[g] + kt[g]) / krok) * krok, 0), ut)
                else: kt = trend(lambda g: 1000.0, ut)
        return sum(kz) + kt, txs, kt, sum(ko)

    def raport(nz, krz, txs, kt, otw=None):
        sal = 1000 + krz[od:]; d_ = pd.Series(sal, index=idx[od:n]).resample("1D").last()
        dd = (d_ / d_.cummax() - 1).min() * 100
        kh = 1000 + (krz + (otw if otw is not None else 0.0))[od:]; dd_o = (kh / np.maximum.accumulate(kh) - 1).min() * 100   # 25.10 z wycena otwartych
        mies = d_.resample("ME").last(); mp = (mies / mies.shift(1).fillna(1000) - 1) * 100
        rok = (sal[-1] / 1000) ** (1 / lat) * 100 - 100
        yy = d_.resample("YE").last(); yp = (yy / yy.shift(1).fillna(1000) - 1) * 100
        tx = pd.concat([t for t in txs if t is not None]); wr = (tx.pnl > 0).mean() * 100; txpd = len(tx) / (lat * 365); pf = tx.pnl[tx.pnl > 0].sum() / max(-tx.pnl[tx.pnl < 0].sum(), 1e-9)
        print(f"  {nz:<38} | saldo {sal[-1]:8.0f} | rocznie {rok:+6.1f}% | spadek {dd:6.1f}% | najg. mies {mp.min():+6.1f}% | mies. na plus {(mp > 0).mean() * 100:3.0f}% "
              f"| z otwartymi {dd_o:6.1f}% | WR {wr:4.1f}% PF {pf:5.2f} TxPD {txpd:4.2f} | trend {kt[-1]:+7.0f} | lata " + " ".join(f"{i_.year}:{v:+.0f}%" for i_, v in yp.items()) +
              "".join(f" | {m_}: {mp[mp.index.strftime('%Y-%m') == m_].iloc[0]:+.1f}%" for m_ in os.environ.get("MIES_EXTRA", "").split(",")
                      if m_ and (mp.index.strftime('%Y-%m') == m_).any()), flush=True)

    K = {"C   (dzis)": ([(SYS4, 1.0)], False), "C+T (glowny 80 + trend 20)": ([(SYS4, 0.8)], True),
         "K   (glowny 80 + SNP 20)": ([(["DEV", "FNL", "ONE"], 0.8), (["SNP"], 0.2)], False),
         "K+T (glowny 60 + SNP 20 + trend 20)": ([(["DEV", "FNL", "ONE"], 0.6), (["SNP"], 0.2)], True),
         "C+T10 (glowny 90 + trend 10)": ([(SYS4, 0.9)], 0.1),          # 25.10 "No przelicz": trend 10% (po 5%)
         "K+T10 (glowny 70 + SNP 20 + trend 10)": ([(["DEV", "FNL", "ONE"], 0.7), (["SNP"], 0.2)], 0.1),
         "KH+T10 (glowny z HYB 70 + SNP 20 + trend 10, jak live)": ([(["DEV", "FNL", "ONE", "HYB"], 0.7), (["SNP"], 0.2)], 0.1),
         "KHM+T10 (KH+T10 + hybryda mlodych HYM w glownym)": ([(["DEV", "FNL", "ONE", "HYB", "HYM"], 0.7), (["SNP"], 0.2)], 0.1)}   # 28.10 hyb_optym.py
    if os.environ.get("KONFIGI"): K = {k: v for k, v in K.items() if k.split()[0] in os.environ["KONFIGI"].split(",")}
    for krok in [None if k == "0" else int(k) for k in os.environ.get("KROKI", "0,100,200,500").split(",")]:
        print(f"\n########## [{os.environ.get('ZBR_REGULA', 'wiek >= 24 m., top 100')}] {'STALA STAWKA (jak dzis)' if krok is None else f'STAWKA ROSNIE CO {krok} USDT SALDA'}", flush=True)
        for nz, (ks, tr_) in K.items():
            raport(nz, *konfig(ks, krok, tr_))
    print(f"(czas {time.time() - Wd['t_']:.0f} s)")


if __name__ == "__main__":
    main()
