#!/usr/bin/env python3
"""ZBR DOKLADNIE (2026-10-19, "A mozesz juz przelicz nam to dokladnie?") — portfel tak, jak bedzie gral na gieldzie.

Na wierzchu zbr_portfel.graj (10% salda, max 10 pozycji, jedna na monete, bezpieczniki ZBR, blokada hybrydy) dochodzi:
 1. STREFA 8% na swiecach 1m (zbr_strefa.los_nogi): noga, ktorej zlecenie nie zdazylo na gielde, przepada.
 2. MIEJSCE NA GIELDZIE: w godzinie h na gieldzie stoja zlecenia monet, ktorych dolek godziny wszedl w strefe najblizszego
    zywego zlecenia ZBR (DEV 14% / SNP 2,0 rozst. / FNL 12% pod cena / hybryda), ale tylko tyle, ile jest wolnych miejsc
    (10 - otwarte pozycje), najblizsze limitowi pierwsze. Wejscie, ktorego moneta nie zmiescila sie w tej godzinie, przepada.
 3. FUNDING: prawdziwa stawka (funding.parquet, godzinowa, ulamek na 8 h) — long placi dodatnia, za kazda godzine
    trzymania rate/8. Wczesniejsze symulacje go nie mialy.
 4. Model wypelnien C (dolek 1% pod limitem doktryn, 0,75% FNL). Koszt 0,0885% od transakcji jak dotad.
Okresy: doktryny 2023-01..2026-10 (bez hybrydy, ktorej sygnaly sa od 2025-02) i pelny ZBR 2025-02..2026-08.
Wynik w PLN przy saldzie 10 000 (x10 wzgledem 1000 USDT).
"""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import zbr_strefa as ZS
z = ZS.z
STREFA = 0.08
FUND = os.path.join(os.path.dirname(os.path.abspath(__file__)), "funding.parquet")


def main():
    L = ZS.przygotuj((STREFA,))
    P, LOS, S, kol, idx, n, od, Z, Zd, c_, l_ = (L[k] for k in ("P", "LOS", "S", "kol", "idx", "n", "od", "Z", "Zd", "c_", "l_"))
    pln = lambda x: f"{x * 10:+,.0f}".replace(",", " ")
    BZ = dict(dzienny=0.08, dd=[(0.15, 0.5), (0.25, 0.25)])
    # --- funding: macierz godzina x moneta (ulamek na 8 h); jednostki: |rate| > 0,02 -> procent, dzielimy przez 100
    F = pd.read_parquet(FUND); F["timestamp"] = pd.to_datetime(F.timestamp)
    r = F.funding_rate.astype(float); F["r"] = np.where(r.abs() > 0.02, r / 100, r)
    FR = F.pivot_table(index="timestamp", columns="symbol", values="r").reindex(index=idx, columns=kol).ffill().fillna(0.0).to_numpy()
    FRc = np.vstack([np.zeros((1, len(kol))), np.cumsum(FR / 8.0, axis=0)])    # skumulowany koszt na godzine trzymania
    def fund(j, a, b):
        a, b = int(np.floor(a)), int(np.ceil(b)); a, b = max(a, 0), min(b, n)
        return (FRc[b, j] - FRc[a, j]) * 100 if b > a else 0.0                 # w % ceny
    print(f"  funding: srednia stawka {np.mean(FR[od:]) * 100:.4f}%/8h, srednio na pozycje: "
          + ", ".join(f"{s_} {np.mean([fund(e['j'], e['t1'], e['wyj']) for e in P if e['sys'] == s_]):.3f}%"
                      for s_ in ("DEV", "SNP", "FNL", "HYB") if any(e["sys"] == s_ for e in P)), flush=True)
    # --- najblizszy zywy limit ZBR w kazdej godzinie i monecie -> kto stoi na gieldzie
    maxlim = np.zeros((n, len(kol)))
    for Zl, lim_f in ((Zd, lambda t, j: c_[t, j] * (1 - 0.14)), (Z, lambda t, j: c_[t, j] - 2.0 * S["atr"][t, j])):
        for t, j, typ, anul in Zl:
            if t < od - 30: continue
            v = lim_f(t, j)
            if np.isfinite(v) and v > 0:
                b = min(t + 25, anul, n); maxlim[t + 1:b, j] = np.maximum(maxlim[t + 1:b, j], v)
    ref = np.vstack([np.full((1, len(kol)), np.nan), c_[:-1]])
    maxlim = np.fmax(maxlim, np.nan_to_num(ref * 0.88, nan=0.0))                   # FNL: 12% pod cena z poprzedniej godziny
    for e in P:
        if e["sys"] == "HYB":
            a = int(e["pl1"]); maxlim[a:a + 1, e["j"]] = np.maximum(maxlim[a:a + 1, e["j"]], e["ce1"])
    with np.errstate(invalid="ignore", divide="ignore"):
        dist = np.where(maxlim > 0, l_ / maxlim - 1, np.inf)
    dist = np.where(np.isfinite(dist), dist, np.inf)
    RANGA = {}                                                                   # (godzina, j) -> miejsce w kolejce (0 = najblizej)
    for h in range(od, n):
        w = np.nonzero(dist[h] <= STREFA)[0]
        if len(w):
            for rk, j in enumerate(w[np.argsort(dist[h, w])]): RANGA[(h, int(j))] = rk
    def dozwol(e, czas, n_otw):
        h = int(np.floor(czas)); rk = RANGA.get((h, e["j"]))
        if rk is None: rk = RANGA.get((h - 1, e["j"]), 0)                       # wejscie w strefe tuz przed godzina
        return rk < 10 - n_otw
    # --- warianty
    def nogi(strefa=True, funding=True):
        out = []
        for e, (r1, r2) in zip(P, LOS[STREFA]):
            if strefa and r1 is False: continue
            e2 = dict(e)
            if strefa and r2 is False: e2["t2"] = None
            if funding:
                e2["r1"] = e["r1"] - fund(e["j"], e["t1"], e["wyj"])
                if e2.get("t2") is not None: e2["r2"] = e["r2"] - fund(e["j"], e["t2"], e["wyj"])
            out.append(e2)
        return out
    a25 = int(idx.get_indexer([pd.Timestamp("2025-02-24")])[0]); b26 = int(idx.get_indexer([pd.Timestamp("2026-08-18")])[0])
    OKR = [("DOKTRYNY 2023-01..2026-10 (DEV 14% + SNP + FNL)", ["DEV", "SNP", "FNL"], od, n),
           ("PELNY ZBR 2025-02..2026-08 (+ hybryda limitem)", ["DEV", "SNP", "FNL", "HYB"], max(a25, od), b26)]
    WAR = [("jak dotad (papier: wszystko na gieldzie, bez fundingu)", dict(strefa=False, funding=False), False),
           ("+ funding", dict(strefa=False, funding=True), False),
           ("+ funding + strefa 8% (1m)", dict(strefa=True, funding=True), False),
           ("+ funding + strefa 8% + miejsce na gieldzie = DOKLADNIE", dict(strefa=True, funding=True), True)]
    for nazwa, ss, a, b in OKR:
        print(f"\n=== {nazwa}, {idx[a]:%Y-%m-%d}..{idx[b - 1]:%Y-%m-%d}, model C, 10 000 PLN", flush=True)
        for tryb, ros in (("STALA STAWKA (1 000 PLN na noge)", False), ("POLOWA PRZYROSTU SALDA", True)):
            print(f"--- {tryb}")
            for wn, kw, miejsce in WAR:
                w = z.graj(nogi(**kw), S, idx, ss, 1000, 10.0, 1, ros, a, b, max_poz=10, hyb_blok=(30, 2), bezp=BZ,
                           skala=0.5, dozwol=dozwol if miejsce else None)
                print(f"  {wn:<58} na rok {pln(w['rok']):>8} | koniec {w['kon'] * 10:>8,.0f} | WR {w['tr']:.1%} | TxPD {w['txpd']:.2f} | "
                      f"PF {w['pf']:.2f} | spadek {w['dd_ch']:5.1f}% | 10 najg. dni {pln(w['g10'])} | lata {' / '.join(pln(v) for v in w['lata'].values)}"
                      + " | " + ", ".join(f"{k} {pln(v)}" for k, v in w["udz"].items()), flush=True)
            if not ros:
                Pd = nogi(True, True)
                ok = []
                for i in range((b - a) // 1080):
                    aa, bb = a + i * 1080, a + (i + 1) * 1080
                    ok.append(z.graj(Pd, S, idx, ss, 1000, 10.0, 1, False, aa, bb, max_poz=10, hyb_blok=(30, 2), bezp=BZ,
                                     dozwol=dozwol)["kon"] - 1000)
                ok = np.array(ok)
                print(f"  DOKLADNIE w oknach 45 dni: na plus {(ok > 0).sum()}/{len(ok)}, mediana {pln(np.median(ok))}, "
                      f"najgorsze {pln(ok.min())}, najlepsze {pln(ok.max())}", flush=True)


if __name__ == "__main__":
    main()
