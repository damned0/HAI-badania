#!/usr/bin/env python3
"""TRZYMAJ STRATNA DO ZERA (2026-10-25, "jezeli po 6h jest na minusie to niech ja przytrzyma 12h lub 24h albo i 48h ...
jak zarobi na koszty lub lepiej to close" -> "Puść ... policz zobaczymy jak same coiny sie zachowuja").

Swiat i portfel jak zbr_konfig.py (U100 na tamten dzien, K+T10 = glowny 70 + SNP 20 + trend 10, stawka co 200 USDT).
Zmienia sie TYLKO wyjscie nog DEV/SNP/FNL/ONE (HYB i trend bez zmian). Wycena pozycji na zamknieciu godziny
(obie nogi z dokladka, koszt 0,0885% i funding za czas trzymania), decyzja bez zagladania w przyszlosc.
  A  od czasu zrodla: na plusie >= prog -> wyjscie jak dzis; ponizej -> trzymaj, zamknij na pierwszym zamknieciu godziny
     z wynikiem >= prog, najpozniej H godzin od wejscia (co najmniej czas zrodla)
  A sztywno  stratne po czasie zrodla trzymane zawsze do H (czy pomaga zasada "do zera", czy samo dluzsze trzymanie)
  A losowo   stratne zamykane w losowej godzinie miedzy czasem zrodla a H (5 losowan) — kontrola
  B  od 6 h: co godzine wynik >= prog -> zamknij; najpozniej czas zrodla albo 48 h
Wydruk: nogi per zrodlo (sredni wynik, trafnosc, ogon 1%, czas trzymania, ile stratnych wrocilo do progu) + portfel."""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import swiat_u100 as U
import zbr_konfig as ZK
KOSZT = U.KOSZT
ZR = ("DEV", "SNP", "FNL", "ONE")
_W = {}
_ZBUDUJ = U.zbuduj


def zbuduj_raz():
    if "w" not in _W: _W["w"] = _ZBUDUJ()
    return _W["w"]


def wariant(tryb, prog=0.0, H=48, ziarno=None, stop=None):
    def hak(Q, Wd):
        S, fund, n = Wd["S"], Wd["fund"], Wd["n"]
        cz, lo = S["cz"], S["l"]; rng = np.random.default_rng(ziarno) if ziarno is not None else None

        def wycena(e, g, z_noga2):
            p = cz[g - 1, e["j"]]
            if not np.isfinite(p): return None
            r1 = (p / e["ce1"] - 1) * 100 - KOSZT - fund(e["j"], e["t1"], g); wa = [(r1, e["w1"])]; r2 = None
            if z_noga2:
                r2 = (p / e["ce2"] - 1) * 100 - KOSZT - fund(e["j"], e["t2"], g); wa.append((r2, e["w2"]))
            return sum(r * w for r, w in wa) / sum(w for _, w in wa), r1, r2

        def zamknij(e, g, r1, r2, noga2):
            d = dict(e, wyj=float(g), r1=r1, zmiana=True)
            if noga2: d["r2"] = r2
            else: d["t2"] = None
            return d

        R = []
        for e in Q:
            if e["sys"] not in ZR or tryb == "baza": R.append(e); continue
            t1, wyj0, n2 = e["t1"], e["wyj"], e.get("t2") is not None
            if tryb in ("A", "Asztywno", "Alosowo"):
                baza = (e["r1"] * e["w1"] + (e["r2"] * e["w2"] if n2 else 0)) / (e["w1"] + (e["w2"] if n2 else 0))
                kon = min(int(np.floor(t1 + max(H, wyj0 - t1))), n)
                if baza >= prog or kon <= int(np.ceil(wyj0)): R.append(dict(e, strata_baza=baza < prog)); continue
                gs = list(range(int(np.ceil(wyj0)), kon + 1))
                if tryb == "Alosowo": gs = gs[:int(rng.integers(1, len(gs) + 1))]
                ost = None; wyszlo = False
                for g in gs:
                    w = wycena(e, g, n2)
                    if w is None: break
                    ost = (g, w)
                    if tryb == "A" and w[0] >= prog: wyszlo = True; break
                if ost is None: R.append(dict(e, strata_baza=True)); continue
                g, w = ost; d = zamknij(e, g, w[1], w[2], n2); d.update(strata_baza=True, wrocila=wyszlo); R.append(d)
            else:   # B
                kon = wyj0 if H == 0 else t1 + max(48.0, wyj0 - t1)
                d = None
                for g in range(int(np.ceil(t1 + 6)), min(int(np.floor(kon)), n) + 1):
                    if g > wyj0 and H == 0: break
                    a2 = n2 and e["t2"] <= g
                    w = wycena(e, g, a2)
                    if w is None: break
                    if w[0] >= prog: d = zamknij(e, g, w[1], w[2], a2); break
                if d is None and H != 0 and int(np.floor(kon)) > wyj0:
                    g = min(int(np.floor(kon)), n); w = wycena(e, g, n2)
                    if w is not None: d = zamknij(e, g, w[1], w[2], n2)
                R.append(d if d is not None else e)
        R = [dodaj_stop(e, lo, n, fund) if e["sys"] in ZR else e for e in R]
        nogi(R, f"{tryb} prog {prog:+.1f}% H {H}" + (f" ziarno {ziarno}" if ziarno is not None else "") + (f" stop -{stop}%" if stop else ""))
        return R

    def dodaj_stop(e, lo, n, fund):
        """25.10 bezpiecznik: low godziny <= ce1 x (1 - stop) -> wyjscie po cenie stopu - 0,5% poslizgu, od godziny po wypelnieniu.
        Bez stopu tylko zapis najglebszego zjazdu (mae, wzgledem ceny 1. nogi) do statystyk."""
        j, a, b = e["j"], int(np.ceil(e["t1"])), min(int(np.ceil(e["wyj"])), n)
        okno = lo[a:b, j] / e["ce1"] - 1 if b > a else np.array([])
        mae = float(np.nanmin(okno)) * 100 if len(okno) and np.isfinite(okno).any() else 0.0
        if not stop: return dict(e, mae=mae)
        pod = np.flatnonzero(okno <= -stop / 100)
        if not len(pod): return dict(e, mae=mae)
        g = a + int(pod[0]); cena = e["ce1"] * (1 - stop / 100) * 0.995
        n2 = e.get("t2") is not None and e["t2"] <= g + 1
        d = dict(e, wyj=float(g + 1), r1=(cena / e["ce1"] - 1) * 100 - KOSZT - fund(j, e["t1"], g + 1), stop=True, mae=mae)
        if n2: d["r2"] = (cena / e["ce2"] - 1) * 100 - KOSZT - fund(j, e["t2"], g + 1)
        else: d["t2"] = None
        return d
    return hak


def nogi(R, nz):
    print(f"  -- nogi [{nz}]: zrodlo | n | sr. wynik % | trafnosc | ogon 1% | sr. czas h | stratne po czasie zrodla / wrocily do progu | stop | zjazd zyskownych p95/p99/p99,5/min | zjazd stratnych p50/p90", flush=True)
    for s in ZR:
        E = [e for e in R if e["sys"] == s]
        if not E: continue
        r = np.array([(e["r1"] * e["w1"] + (e["r2"] * e["w2"] if e.get("t2") is not None else 0)) /
                      (e["w1"] + (e["w2"] if e.get("t2") is not None else 0)) for e in E])
        cz = np.array([e["wyj"] - e["t1"] for e in E]); sb = sum(bool(e.get("strata_baza")) for e in E); wr = sum(bool(e.get("wrocila")) for e in E)
        mae = np.array([e.get("mae", np.nan) for e in E]); zy = mae[(r > 0) & np.isfinite(mae)]; st_ = mae[(r <= 0) & np.isfinite(mae)]
        q = lambda x, p: np.percentile(x, p) if len(x) else float("nan")
        print(f"     {s:<4} | {len(E):5d} | {r.mean():+6.2f} | {(r > 0).mean():5.1%} | {np.percentile(r, 1):+7.2f} | {cz.mean():5.1f} | "
              f"{sb} / {wr}" + (f" ({wr / sb:.0%})" if sb else "") + f" | {sum(bool(e.get('stop')) for e in E)} | "
              f"{q(zy, 5):+6.1f} / {q(zy, 1):+6.1f} / {q(zy, 0.5):+6.1f} / {(zy.min() if len(zy) else float('nan')):+6.1f} | {q(st_, 50):+6.1f} / {q(st_, 10):+6.1f}", flush=True)


def main():
    U.zbuduj = zbuduj_raz
    os.environ.setdefault("KROKI", "200"); os.environ.setdefault("KONFIGI", "K+T10"); os.environ.setdefault("MIES_EXTRA", "2025-10,2022-06,2022-11")
    if os.environ.get("WARIANTY") == "stop":   # 25.10 "trzymaly do 48h ... i ustaw bezpiecznik sl"
        W = [("baza", 0.0, 0, None, None), ("A", 0.0, 48, None, None)]
        W += [(t, 0.0, h, None, x) for x in [int(v) for v in os.environ.get("STOPY", "20,25,30,35,40,50").split(",")] for t, h in (("baza", 0), ("A", 48))]
        for tryb, p, h, z_, x in W:
            print(f"\n================ WARIANT {tryb} prog {p:+.1f}% H {h if h else 'czas zrodla'} stop {('-' + str(x) + '%') if x else 'brak'}", flush=True)
            ZK.PRZED_GRA = wariant(tryb, p, h, z_, x)
            ZK.main()
        return
    W = [("baza", 0.0, 0, None)]
    W += [("A", p, h, None) for h in (24, 48, 72) for p in (0.0, 0.5, 1.0)]
    W += [("Asztywno", 0.0, h, None) for h in (24, 48, 72)]
    W += [("Alosowo", 0.0, h, z_) for h in (24, 48) for z_ in range(5)]
    W += [("B", p, h, None) for h in (0, 48) for p in (0.0, 0.5, 1.0)]
    for tryb, p, h, z_ in W:
        print(f"\n================ WARIANT {tryb} prog {p:+.1f}% H {h if h else 'czas zrodla'}" + (f" ziarno {z_}" if z_ is not None else ""), flush=True)
        ZK.PRZED_GRA = wariant(tryb, p, h, z_)
        ZK.main()


if __name__ == "__main__":
    main()
