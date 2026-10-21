#!/usr/bin/env python3
"""ZBR SAM SIE USTAWIA DO RYNKU (2026-10-21, "jestesmy w stanie to ustawic zeby sam sie umial ustawiac do kierunku?" -> "Mierz pan").

Swiat jak wdrozony ZBR (wfv_dokladka.swiat), 2023-01..2026-09. Trzy pomysly, wszystko z PRZESZLOSCI:
  A. POKRETLO RYZYKA wg rezimu BTC (dzienny, z zamkniecia POPRZEDNIEGO dnia): HOSSA = <= 20% pod szczytem i 90 d na plusie,
     BESSA = > 20% pod szczytem, reszta BOK. Mnoznik stawki albo limit slotow (ulamek max_poz) per rezim.
  B. WYBOR SYSTEMOW wg rezimu: w bessie (i/lub boku) mniej FNL/ONE, wiecej DEV/SNP.
  C. BEZPIECZNIK NA KRACH: indeks rynku (rowna waga, monety uniwersum) spadl o >= X% w ostatnich w h (swiece ZAMKNIETE przed
     godzina wejscia) -> brak nowych nog FNL+ONE (albo wszystkich) przez P h.
KONTROLA: ten sam przebieg przesuniety w czasie o losowy odcinek (rezim: >= 90 d; blokada krachu: losowe przesuniecie maski)
— tyle samo i tak samo zgrupowanych blokad, w zlych miejscach. 5 losowan. Dwa portfele: dzis (20 x 5%, pulap 1000) i mapa (4%/40).
"""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wfv_dokladka as WD
z = WD.z
SS = ["DEV", "SNP", "FNL", "ONE"]
NLOS = int(os.environ.get("NLOS", "5"))
rng = np.random.default_rng(21)


def main():
    P, S, idx, n, od, okna, pol, t_ = WD.swiat()
    kol = S["kol"]; mi = S["mi"]
    btc = pd.Series(S["c"][:, kol.index("BTC")], index=idx).ffill()
    d = btc.resample("D").last(); szc = d.cummax(); zm90 = d / d.shift(90) - 1
    rz = pd.Series(np.where(d / szc - 1 < -0.20, 2, np.where(zm90 > 0, 0, 1)), index=d.index).shift(1).fillna(1)   # 0 hossa 1 bok 2 bessa
    REZ = rz.reindex(idx.normalize()).to_numpy().astype(int)
    print(f"=== ZBR SAM SIE USTAWIA: gielda {WD.GIELDA.upper()}, {idx[od]:%Y-%m-%d}..{idx[-1]:%Y-%m-%d}; godzin HOSSA {np.mean(REZ[od:] == 0):.0%}, "
          f"BOK {np.mean(REZ[od:] == 1):.0%}, BESSA {np.mean(REZ[od:] == 2):.0%}", flush=True)
    paz = (int(idx.searchsorted(pd.Timestamp("2025-10-01"))), int(idx.searchsorted(pd.Timestamp("2025-11-01"))))
    PORT = [("DZIS", dict(proc=5.0, max_poz=20, pulap_saldo=False)), ("MAPA", dict(proc=4.0, max_poz=40, pulap_saldo=True))]

    def gra(kw, mnoz=None, dozw=None):
        w = z.graj(P, S, idx, SS, 1000, kw["proc"], 1, False, od, None, max_poz=kw["max_poz"], bezp=WD.BZ,
                   pulap_saldo=kw["pulap_saldo"], mnoz_t=mnoz, dozwol=dozw)
        tx = pd.DataFrame(w["tx"], columns=["pl", "sys", "pnl"])
        o = [tx[(tx.pl >= a) & (tx.pl < b)].pnl.sum() for a, b in okna]
        w.update(najg=min(o) / 10, ok=sum(x > 0 for x in o), no=len(o), p1=tx[tx.pl < pol].pnl.sum() / 10, p2=tx[tx.pl >= pol].pnl.sum() / 10,
                 paz=tx[(tx.pl >= paz[0]) & (tx.pl < paz[1])].pnl.sum() / 10)
        return w

    hh = lambda czas: min(max(int(czas), 0), n - 1)
    # --- warianty: (nazwa, rodzaj, fabryka(REZ albo maska) -> (mnoz, dozw))
    def rez_mnoz(m3, systemy=None):            # m3 = mnozniki (hossa, bok, bessa); systemy = dla ktorych (None = wszystkie)
        def fab(R):
            return (lambda e, czas: m3[R[hh(czas)]] if (systemy is None or e["sys"] in systemy) else 1.0), None
        return fab
    def rez_sys(mapa):                         # mapa: {rezim: {sys: mnoznik}}
        def fab(R):
            return (lambda e, czas: mapa.get(R[hh(czas)], {}).get(e["sys"], 1.0)), None
        return fab
    def rez_sloty(fr, mp):
        def fab(R):
            return None, (lambda e, czas, nz: nz < int(round(mp * fr[R[hh(czas)]])))
        return fab
    lmi = np.log(mi)
    def krach(wh, thr, ph, cel):
        sp = np.full(n, 0.0); sp[wh + 1:] = np.exp(lmi[wh:-1] - lmi[:-wh - 1]) - 1     # zmiana do zamkniecia godziny h-1
        trig = sp <= -thr / 100
        bl = pd.Series(trig.astype(float)).rolling(ph, min_periods=1).max().to_numpy() > 0
        return bl, cel
    WAR = []
    for m3 in ((1.25, 1, 0.75), (1.5, 1, 0.5), (1, 1, 0.5), (1.25, 1, 1), (1, 0.75, 0.75)):
        WAR.append((f"A stawka H/B/Be x{m3[0]}/{m3[1]}/{m3[2]}", "rez", rez_mnoz(m3)))
    WAR.append(("B bessa: FNL/ONE x0", "rez", rez_sys({2: {"FNL": 0, "ONE": 0}})))
    WAR.append(("B bessa: FNL/ONE x0,5", "rez", rez_sys({2: {"FNL": 0.5, "ONE": 0.5}})))
    WAR.append(("B bok+bessa: FNL/ONE x0,5", "rez", rez_sys({1: {"FNL": 0.5, "ONE": 0.5}, 2: {"FNL": 0.5, "ONE": 0.5}})))
    WAR.append(("B bessa: DEV/SNP x1,5, FNL/ONE x0,5", "rez", rez_sys({2: {"FNL": 0.5, "ONE": 0.5, "DEV": 1.5, "SNP": 1.5}})))
    KR = []
    for wh, thr in ((4, 3), (4, 5), (12, 5), (12, 8), (24, 6), (24, 10)):
        for ph in (12, 24, 48):
            for cel in ("FNL+ONE", "wszystkie"):
                KR.append((f"C krach rynek {wh:2d} h <= -{thr}%, pauza {ph:2d} h, {cel}", wh, thr, ph, cel))
    for pn, kw in PORT:
        b = gra(kw)
        print(f"\n##### PORTFEL {pn}: BAZA rocznie {b['cagr']:+.1f}% | WR {b['tr']:.1%} | TxPD {b['txpd']:.2f} | PF {b['pf']:.2f} | spadek {b['dd_ch']:.1f}% | "
              f"najg. 45 d {b['najg']:+.1f}% | okna+ {b['ok']}/{b['no']} | polowy {b['p1']:+.0f} / {b['p2']:+.0f} | pazdz. 2025 {b['paz']:+.1f}%", flush=True)
        print("wariant | rocznie % | vs baza | WR | TxPD | PF | spadek % | najg. 45 d | okna+ | polowy vs baza | pazdz. 2025 | KONTROLA: rocznie / spadek | bije los. (zysk) | lepszy spadek niz los.")
        W2 = list(WAR) + [("A sloty H/B/Be 100/75/50%", "rez", rez_sloty((1, 0.75, 0.5), kw["max_poz"])),
                          ("A sloty H/B/Be 100/100/60%", "rez", rez_sloty((1, 1, 0.6), kw["max_poz"]))]
        def linia(nz, w, L):
            print(f"  {nz:<52} | {w['cagr']:+6.1f} | {w['cagr'] - b['cagr']:+5.1f} | {w['tr']:.1%} | {w['txpd']:.2f} | {w['pf']:.2f} | {w['dd_ch']:6.1f} | "
                  f"{w['najg']:+5.1f} | {w['ok']}/{w['no']} | {w['p1'] - b['p1']:+5.0f} / {w['p2'] - b['p2']:+5.0f} | {w['paz']:+6.1f} | "
                  f"{np.mean([x['cagr'] for x in L]):+6.1f} / {np.mean([x['dd_ch'] for x in L]):6.1f} | {sum(w['cagr'] > x['cagr'] for x in L)}/{len(L)} | "
                  f"{sum(w['dd_ch'] > x['dd_ch'] for x in L)}/{len(L)}", flush=True)
        for nz, _, fab in W2:
            mn_, dz_ = fab(REZ); w = gra(kw, mn_, dz_)
            L = []
            for _ in range(NLOS):
                sh = int(rng.integers(90 * 24, n - 90 * 24)); mn2, dz2 = fab(np.roll(REZ, sh)); L.append(gra(kw, mn2, dz2))
            linia(nz, w, L)
        for nz, wh, thr, ph, cel in KR:
            bl, _ = krach(wh, thr, ph, cel)
            tgt = ("FNL", "ONE") if cel == "FNL+ONE" else tuple(SS)
            fm = lambda B_: (lambda e, czas: 0.0 if (B_[hh(czas)] and e["sys"] in tgt) else 1.0)
            w = gra(kw, fm(bl)); w["udz_bl"] = bl[od:].mean()
            L = [gra(kw, fm(np.roll(bl, int(rng.integers(30 * 24, n - 30 * 24))))) for _ in range(NLOS)]
            linia(nz + f" [{w['udz_bl']:.0%} h]", w, L)
    print(f"(czas {__import__('time').time() - t_:.0f} s)")


if __name__ == "__main__":
    main()
