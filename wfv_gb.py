#!/usr/bin/env python3
"""WFV NA UNIWERSACH 75 / 150 / 300 "NA TAMTEN DZIEN" (2026-10-20, "zrób pełne WFV do w tej chwili wdrożonych plus hybryd
i ZBR niezależnie").

Dane: zestaw GB (zestaw_gb.py, release zestaw-gb-20102026): wszystkie kontrakty USDT Binance 2023-01..2026-09 z wycofanymi,
ceny Binance ALBO Gate (GIELDA=binance|gate), funding tej samej gieldy.
Uniwersum (UNI=75|150|300|98): co miesiac top N monet wg obrotu z POPRZEDNIEGO miesiaca, tylko monety notowane wtedy na
obu gieldach (>= 600 h swiec na kazdej). Obrot = slabsza gielda (Gate bez mnoznika -> Binance x mediana Gate/Binance).
UNI=98: dzisiejsza lista 98 przez caly okres (odniesienie — tak liczylismy dotad).
Przynaleznosc decyduje TYLKO o nowych zleceniach (sygnal / ranga liczona wsrod czlonkow); pozycja otwarta konczy sie normalnie.
Systemy jak dzis (model C): DEV 14% / 21% dokladka / 48 h (siatka), SNP 2,0 / 3,0 rozstepu / 24 h, FNL 10% pod swieca 5m /
4 h / 12 h, ONE 6% pod max zamkniec 1m z 5 min / 12 h. ZBR = wspolny portfel 20 x 5%, bezpieczniki (dzienny -8%, hamulec 15/25%),
jedna pozycja na monete, bez strefy 8% (do niej trzeba swiec 1m wszystkich monet). Hybryda: tylko na 98 (model i cechy sa
dla 98) — tu jej nie ma. Funding odejmowany od kazdej nogi. Wynik w PLN przy saldzie 10 000.
Kontrola losowa: kazde wejscie zastapione wejsciem po zamknieciu losowej godziny tego samego dnia (ta sama moneta, ten sam czas trzymania).
Okna 45 dni od startu; STANDARD = ostatnie 12 okien (12 x 45), obok wszystkie okna.
"""
import os, sys, tarfile, time
import numpy as np, pandas as pd
os.environ.setdefault("TYLKO_P5", "1")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import zbr_portfel as z
import zbr_wfv_doktryn as W
import mala_skala_5m as m5
cd = z.cd; p = cd.p
TU = os.path.dirname(os.path.abspath(__file__))
KOSZT, HMS = z.KOSZT, z.HMS
GIELDA = os.environ.get("GIELDA", "binance")
UNI = os.environ.get("UNI", "150")
SZYBKO = os.environ.get("SZYBKO") == "1"
BZ = dict(dzienny=0.08, dd=[(0.15, 0.5), (0.25, 0.25)])
H_ = {"DEV": 48, "SNP": 24, "FNL": 12, "ONE": 12}
pln = lambda x: f"{x * 10:+,.0f}".replace(",", " ")
rng = np.random.default_rng(3)


def czlonkowie():
    """{miesiac 'RRRR-MM': set(sym)} — kto moze dostac nowe zlecenie w danym miesiacu"""
    L = pd.read_csv(os.path.join(TU, "gb_lista.csv"))
    if UNI == "98":
        l98 = set(open(os.path.join(TU, "lista98.txt")).read().split())
        return None, l98
    N = int(UNI)
    vb = pd.read_parquet(os.path.join(TU, "gb_wolumen_binance.parquet")); vg = pd.read_parquet(os.path.join(TU, "gb_wolumen_gate.parquet"))
    v = vb.merge(vg, on=["sym", "m"], how="inner", suffixes=("_b", "_g"))
    v = v[(v.godzin_b >= 600) & (v.godzin_g >= 600)].copy()
    ok = np.isfinite(v.qvol_g) & (v.qvol_g > 0)
    ratio = (v[ok].qvol_g / v[ok].qvol_b).groupby(v[ok].m).median()
    v["obrot"] = np.where(ok, np.minimum(v.qvol_b, v.qvol_g), v.qvol_b * v.m.map(ratio).fillna(0.1))
    out = {}
    for m, g in v.groupby("m"):
        nast = (pd.Period(m, "M") + 1).strftime("%Y-%m")
        out[nast] = set(g.nlargest(N, "obrot").sym)
    return out, set().union(*out.values())


def main():
    t_ = time.time()
    MIES, wszyscy = czlonkowie()
    D = pd.read_parquet(os.path.join(TU, f"gb_1h_{GIELDA}.parquet")); D["timestamp"] = pd.to_datetime(D.timestamp)
    D = D[D.sym.isin(wszyscy)]
    if SZYBKO: D = D[D.timestamp >= "2025-06-01"]
    D["grana"] = True
    S = p.przygotuj(D); kol = sorted(D.sym.unique()); idx = S["idx"]; n = S["c"].shape[0]
    P_ = lambda k: D.pivot_table(index="timestamp", columns="sym", values=k).reindex(index=idx, columns=kol).to_numpy()
    S["h"], S["v"], S["cz"] = P_("high"), P_("volume"), P_("close")
    # maska czlonkostwa (godzina x moneta)
    mies_h = idx.strftime("%Y-%m")
    if MIES is None: M = np.ones((n, len(kol)), bool)
    else:
        M = np.zeros((n, len(kol)), bool); J = {s: j for j, s in enumerate(kol)}
        for m in np.unique(mies_h):
            rows = np.flatnonzero(mies_h == m)
            for s in MIES.get(m, ()):
                if s in J: M[rows, J[s]] = True
    S["FS"] = S["FS"] & M; S["zyje"] = S["zyje"] & M
    S["pc"] = pd.DataFrame(np.where(M, S["ap"], np.nan)).rank(axis=1, pct=True).to_numpy()
    czl = M.sum(axis=1)
    print(f"=== WFV GB: gielda {GIELDA.upper()}, uniwersum {UNI}, {idx[0]:%Y-%m-%d}..{idx[-1]:%Y-%m-%d}, monet w danych {len(kol)}, "
          f"czlonkow naraz srednio {czl[czl > 0].mean():.0f} (czas {time.time() - t_:.0f} s)", flush=True)
    # funding tej gieldy: suma stawek zdarzen w godzinach
    F = pd.read_parquet(os.path.join(TU, "gb_funding.parquet")); F = F[(F.gielda == GIELDA) & F.sym.isin(kol)]
    t0 = idx[0].value // 10 ** 6
    FE = np.zeros((n + 1, len(kol))); J = {s: j for j, s in enumerate(kol)}
    hh = ((F.ms.to_numpy() - t0) // HMS).astype(np.int64); ok = (hh >= 0) & (hh < n)
    np.add.at(FE, (hh[ok], F.sym[ok].map(J).to_numpy()), F.rate.to_numpy()[ok])
    FRc = np.vstack([np.zeros((1, len(kol))), np.cumsum(FE[:n], axis=0)])
    fund = lambda j, a, b: (FRc[min(int(np.ceil(b)), n), j] - FRc[max(int(np.floor(a)), 0), j]) * 100
    # --- nogi
    K3 = np.full(n, 3); Z = cd.zlecenia(S, K3); Zd = cd.zlecenia(S, K3, siatka=True)
    P = (W.nogi_dok(S, Zd, "proc", 0.14, 48, 0.01, "DEV", 50, 100, (25, 50)) +
         W.nogi_dok(S, Z, "atr", 2.0, 24, 0.01, "SNP", 50, 100, (50, 100)))
    os.makedirs(f"{m5.SP}/m5", exist_ok=True)
    fn = W.nogi_fnl(S, kol, idx, 0.0075, 0.10, 144)
    P += [e for e in fn if 0 <= int(e["tz"]) < n and M[int(e["tz"]), e["j"]]]
    N1 = pd.read_parquet(os.path.join(TU, f"gb_m1_{GIELDA}.parquet")); N1 = N1[(N1.d == 0.06) & N1.sym.isin(kol)]
    for s_, mw, mx, lim_, r_, m1_ in zip(N1.sym, N1.ms_wej, N1.ms_wyj, N1.lim, N1.r, N1.m1):
        t1 = (mw - t0) / HMS; j = J[s_]; h0 = int(t1)
        if not (0 <= h0 < n - 13) or not M[h0, j]: continue
        P.append(dict(sys="ONE", j=j, t1=t1, wyj=(mx - t0) / HMS, r1=r_, w1=50.0, t2=None, ce1=lim_, m1=m1_))   # wynik dokladny z 1m
    z.PRI["ONE"] = 6
    # funding + kontrola losowa
    c = S["c"]
    for e in P:
        e["r1"] -= fund(e["j"], e["t1"], e["wyj"])
        if e.get("t2") is not None: e["r2"] -= fund(e["j"], e["t2"], e["wyj"])
        h0 = int(e["t1"]); d0 = h0 - (idx[h0].hour if h0 < n else 0); rt = int(d0 + rng.integers(0, 24)); H = H_[e["sys"]]
        e["los"] = ((c[rt + H, e["j"]] / c[rt, e["j"]] - 1) * 100 - KOSZT) if 0 <= rt and rt + H < n and np.isfinite(c[rt, e["j"]]) else np.nan
        # druga kontrola: wejscie PO RYNKU na zamknieciu godziny wypelnienia (bez rabatu limitu) — ile daje sama cena limitu
        e["rynek"] = ((c[h0 + H, e["j"]] / c[h0, e["j"]] - 1) * 100 - KOSZT) if h0 + H < n and np.isfinite(c[h0, e["j"]]) else np.nan
    od = 320 if not SZYBKO else 30
    P = [e for e in P if e["t1"] >= od]
    pol = int(idx.searchsorted(pd.Timestamp("2024-11-15")))
    dl = 45 * 24
    okna = [(od + i * dl, min(od + (i + 1) * dl, n)) for i in range((n - od) // dl)]
    print("--- KAZDE WEJSCIE OSOBNO (po kosztach i fundingu): ile, srednio, WR, polowy | LOSOWA godzina tego samego dnia (moze byc PRZED zjazdem) | po rynku w godzinie wypelnienia", flush=True)
    dni = (idx[-1] - idx[od]).days
    for s in H_:
        x = [e for e in P if e["sys"] == s]
        if not x: print(f"  {s}: brak wejsc"); continue
        r = np.array([e["r1"] for e in x]); lo = np.array([e["los"] for e in x]); t = np.array([e["t1"] for e in x])
        print(f"  {s:<4} {len(x):6d} wejsc ({len(x) / dni:5.2f}/d) | sr. {r.mean():+5.2f}% WR {(r > 0).mean():5.1%} | polowy "
              f"{r[t < pol].mean():+5.2f} / {r[t >= pol].mean():+5.2f} | LOSOWE sr. {np.nanmean(lo):+5.2f}% WR {np.nanmean(lo > 0):5.1%} "
              f"| PO RYNKU w godzinie wypelnienia sr. {np.nanmean([e['rynek'] for e in x]):+5.2f}%", flush=True)

    def linia(nazwa, ss, Pl=P):
        w = z.graj(Pl, S, idx, ss, 1000, 5.0, 1, False, od, None, max_poz=20, bezp=BZ)
        tx = pd.DataFrame(w["tx"], columns=["pl", "sys", "pnl"])
        ok_ = [tx[(tx.pl >= a) & (tx.pl < b)].pnl.sum() for a, b in okna]; o12 = ok_[-12:]
        print(f"  {nazwa:<26} | na rok {pln(w['rok']):>8} | WR {w['tr']:5.1%} | TxPD {w['txpd']:4.2f} | PF {w['pf']:4.2f} | spadek {w['dd_ch']:5.1f}% | "
              f"10 najg. dni {pln(w['g10']):>7} | 12x45: okna+ {sum(x > 0 for x in o12)}/{len(o12)} najg. {pln(min(o12)) if o12 else '-':>7} suma {pln(sum(o12)):>8} | "
              f"wszystkie okna+ {sum(x > 0 for x in ok_)}/{len(ok_)} najg. {pln(min(ok_)) if ok_ else '-':>7} | polowy "
              f"{pln(tx[tx.pl < pol].pnl.sum())} / {pln(tx[tx.pl >= pol].pnl.sum())} | lata " +
              " ".join(f"{k}:{pln(v)}" for k, v in w["lata"].items()), flush=True)
        return w
    print("--- PORTFEL 20 x 5% (kazdy system sam, potem ZBR)", flush=True)
    for s in H_: linia(f"sam {s}", [s])
    linia("ZBR dzis (DEV+SNP+FNL)", ["DEV", "SNP", "FNL"])
    linia("ZBR + ONE 6%", ["DEV", "SNP", "FNL", "ONE"])
    Pl = [dict(e, r1=e["los"], t2=None) for e in P if np.isfinite(e["los"])]
    linia("LOSOWE: ZBR + ONE", ["DEV", "SNP", "FNL", "ONE"], Pl)
    print(f"(czas {time.time() - t_:.0f} s)")


if __name__ == "__main__":
    main()
