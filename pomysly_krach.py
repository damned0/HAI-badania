#!/usr/bin/env python3
"""TRZY POMYSLY NA WIECEJ TRANSAKCJI (2026-10-13 wieczor), silnik SNP jak tools/wiecej_transakcji.py.

  1. KRACH: 3 nowe zlecenia na godzine na co dzien, ale gdy rynek (srednia zmian monet) spadl w ostatnich 24 h
     o >= PROG, limit rosnie do KK. Kontrola: tyle samo godzin z KK wylosowanych sposrod zwyklych godzin.
  2. PONOWNE WEJSCIE: po zamknieciu pozycji z sygnalu od razu nowe zlecenie 2,0 (+ dokladka 3,0) na tej samej
     monecie, bez sygnalu, wazne 24 h (raz, ponowne nie rodzi kolejnego). Wariant: tylko po stracie.
  3. SIATKA Z MALA STAWKA: zlecenia 2,0 na monetach z ranga rozstepu >= 70% bez sygnalu, stawka 10+20 / 25+50.
Wszechswiaty: 98 granych i 200 = 98 + 102 najplynniejsze w 2. pol. 2023 (z monetami ZDJETYMI pozniej z gieldy;
po zdjeciu wyjscie po ostatniej znanej cenie). Trafnosc dodatkowych transakcji osobno (kolumna syg/dod).
"""
import heapq, sys
import numpy as np, pandas as pd
from wiecej_transakcji import warunki, KOSZT, PROG_ATR, WAZNE, SWIECE, B1, B2, SALDO, SLOTY, MODELE, NAGL, wiersz

ZESTAW200 = "/tmp/claude-0/-root-ProjektHAI/d0ab66b8-17c0-4ede-8590-1a5f17719aaa/scratchpad/pelna/swiece_200.parquet"
H = 24
G1, G2 = 2.0, 3.0              # glebokosc nogi 1 i dokladki (w rozstepach 14 h); roczny_wynik.py je przestawia


def przygotuj(Dx):
    kol = sorted(Dx.sym.unique())
    W = pd.concat([warunki(g).assign(sym=s) for s, g in Dx.groupby("sym", sort=True)], ignore_index=True)
    P = lambda k: W.pivot(index="timestamp", columns="sym", values=k).sort_index()[kol]
    CE = P("c"); idx = CE.index
    mi = (1 + CE.pct_change(fill_method=None).mean(axis=1)).cumprod().to_numpy()
    c = CE.ffill().to_numpy()                      # po zdjeciu monety: wyjscie po ostatniej znanej cenie
    l, atr, ap = P("l").to_numpy(), P("atr").to_numpy(), P("atrp").to_numpy()
    pc = P("atrp").rank(axis=1, pct=True).to_numpy(); FS = P("fs").fillna(False).astype(bool).to_numpy()
    zyje = np.isfinite(CE.to_numpy())
    sp = np.full(len(idx), np.nan); sp[24:] = (mi[24:] / mi[:-24] - 1) * 100     # zmiana rynku 24 h DO godziny t
    return dict(c=c, l=l, atr=atr, ap=ap, pc=pc, FS=FS, mi=mi, idx=idx, sp=sp, zyje=zyje, n=len(kol))


def zlecenia(S, kg, siatka=False, los=None):
    """kg[t] = limit nowych zlecen w godzinie t. (t, j, typ): 1 = sygnal w pierwszej trojce, 0 = dodatkowe"""
    FS, pc, ap, atr, c, zyje = S["FS"], S["pc"], S["ap"], S["atr"], S["c"], S["zyje"]
    n = c.shape[0]; zaj, out, sia = {}, [], {}          # sia[j] = indeks niewypelnionego zlecenia siatki na monecie j
    for t in range(320, n - WAZNE - 72 - 2):            # to samo obciecie co wiecej_transakcji (odtworzenie +866)
        ok = np.isfinite(atr[t]) & (atr[t] > 0) & zyje[t]
        kand = np.where(FS[t] & (pc[t] >= PROG_ATR) & ok)[0]
        nowe = 0
        for j in kand[np.argsort(-ap[t][kand])]:
            if nowe >= kg[t]: break
            if zaj.get(j, -1) >= t:
                if j not in sia: continue
                i = sia.pop(j); o = out[i]; out[i] = (o[0], o[1], o[2], t)   # sygnal kasuje zlecenie siatki (jak wiecej_transakcji)
            zaj[j] = t + WAZNE; sia.pop(j, None); out.append((t, j, 1 if nowe < 3 else 0, 10 ** 9)); nowe += 1
        if siatka:
            kand_s = np.where((pc[t] >= 0.70) & ok)[0]
            if los is not None:                          # KONTROLA: tyle samo monet, ale losowych sposrod zywych
                zyw = np.where(ok)[0]; kand_s = los.choice(zyw, min(len(kand_s), len(zyw)), replace=False)
            for j in kand_s:
                if zaj.get(j, -1) >= t: continue
                zaj[j] = t + WAZNE; sia[j] = len(out); out.append((t, j, 0, 10 ** 9))
    return out


def zdarzenie(t, j, typ, S, ost, anul=10 ** 9):
    c, l, atr = S["c"], S["l"], S["atr"]
    if t >= c.shape[0] - WAZNE - H - 1 or not (np.isfinite(atr[t, j]) and atr[t, j] > 0): return None
    l1 = c[t, j] - G1 * atr[t, j]; l2 = c[t, j] - G2 * atr[t, j]
    if not l1 > 0: return None
    kon = min(WAZNE, anul - 1 - t)
    tw1 = next((t + k for k in range(1, kon + 1) if l[t + k, j] <= l1 * (1 - ost)), 0)
    if not tw1: return None
    tw2 = next((t + k for k in range(tw1 - t, kon + 1) if l[t + k, j] <= l2 * (1 - ost)), 0) if l2 > 0 else 0
    return (tw1, tw2, j, l1, l2, typ)


def graj(Z, S, ost, stawki=None, ponowne=None, miejsca_dod=SLOTY, pulap=SALDO, surowo=False, ryzyko_silnika=False):
    """stawki[typ] = (noga1, dokladka); ponowne: None / 'zawsze' / 'po_stracie'; miejsca_dod = ile slotow moga zajac dodatkowe"""
    stawki = stawki or {1: (B1, B2), 0: (B1, B2), 2: (B1, B2)}
    c, mi, idx = S["c"], S["mi"], S["idx"]
    ryn = (lambda a, b: 0.0) if surowo else (lambda a, b: (mi[b] / mi[a] - 1) * 100)
    kol = []; sek = 0
    for t, j, typ, anul in Z:
        e = zdarzenie(t, j, typ, S, ost, anul)
        if e: heapq.heappush(kol, (e[0], sek, 0, e)); sek += 1
        if e and e[1]: heapq.heappush(kol, (e[1], sek - 1, 1, e))
    otw, wyn = {}, []; przyjete = []; pozycje = []   # pozycje: (wyjscie, moneta, wynik, stawka, typ)
    seria = [0, -1, 0.0]                                  # ryzyko_silnika: strat pod rzad, dzien ostatniego resetu (risk.py)                  # (godzina, j, limit, noga) - do kalibracji wypelnien

    def zamknij(k):
        v = otw.pop(k); wyn.append((v["wyj"], v["pnl"], v["w"], v["typ"])); pozycje.append((v["wyj"], v["j"], v["pnl"], v["w"], v["typ"]))
        seria[0] = seria[0] + 1 if v["pnl"] < 0 else 0; seria[2] += v["pnl"]
        if ponowne and v["typ"] != 2 and (ponowne == "zawsze" or v["pnl"] < 0):
            nonlocal sek
            e = zdarzenie(v["wyj"], v["j"], 2, S, ost)
            if e:
                heapq.heappush(kol, (e[0], sek, 0, e))
                if e[1]: heapq.heappush(kol, (e[1], sek, 1, e))
                sek += 1

    while kol:
        czas, oid, rodz, e = heapq.heappop(kol)
        for k in sorted([k for k, v in otw.items() if v["wyj"] <= czas], key=lambda k: otw[k]["wyj"]):
            zamknij(k)
        tw1, tw2, j, l1, l2, typ = e
        b1, b2 = stawki[typ]
        if ryzyko_silnika:
            # risk.py: reset dobowy zeruje serie; >= 5 strat pod rzad blokuje; po >= 1 stracie rozmiar x0,1 (tez dokladka)
            dz = czas // 24
            if dz != seria[1]: seria[1] = dz; seria[0] = 0; seria[2] = 0.0
            if seria[0] >= 5 or seria[2] <= -50.0 * SALDO / 1000: continue   # max_daily_loss 50 (risk.py:76), skalowane z saldem
            if seria[0] > 0: b1, b2 = b1 * 0.1, b2 * 0.1
        zajete = sum(v["w"] for v in otw.values())
        if rodz == 0:
            if typ != 1 and sum(v["typ"] != 1 for v in otw.values()) >= miejsca_dod: continue
            if len(otw) >= SLOTY or zajete + b1 > min(pulap, SALDO + sum(x[1] for x in wyn)): continue
            r1 = (c[tw1 + H, j] / l1 - 1) * 100 - ryn(tw1, tw1 + H) - KOSZT
            if not np.isfinite(r1): continue
            otw[oid] = dict(j=j, wyj=tw1 + H, w=b1, pnl=r1 / 100 * b1, typ=typ); przyjete.append((tw1, j, l1, 1))
        else:
            v = otw.get(oid)
            if v is None or tw2 >= v["wyj"] or zajete + b2 > min(pulap, SALDO + sum(x[1] for x in wyn)): continue
            r2 = (c[tw1 + H, j] / l2 - 1) * 100 - ryn(tw2, tw1 + H) - KOSZT
            if not np.isfinite(r2): continue
            v["w"] += b2; v["pnl"] += r2 / 100 * b2; przyjete.append((tw2, j, l2, 2))
    for k in sorted(otw, key=lambda k: otw[k]["wyj"]): zamknij(k)
    wyn.sort()
    a = np.array([x[1] for x in wyn]); tws = np.array([x[0] for x in wyn]); ty = np.array([x[3] for x in wyn])
    dni = (idx[-1] - idx[320]).days; kap = SALDO + np.cumsum(a); szczyt = np.maximum.accumulate(np.concatenate([[SALDO], kap]))[1:]
    lata = pd.Series(a, index=idx[np.minimum(tws, len(idx) - 1)].year).groupby(level=0).sum()
    pol = len(idx) // 2; dod = ty != 1
    return dict(pozycje=pozycje, przyjete=przyjete, pnl_lista=a.tolist(), u=a.sum(), n=len(a), dok=0, txpd=len(a) / dni, tr=(a > 0).mean(), tr_s=(a[~dod] > 0).mean(),
                tr_g=(a[dod] > 0).mean() if dod.any() else np.nan, ng=int(dod.sum()), u_dod=a[dod].sum(),
                rok=((kap[-1] / SALDO) ** (365.25 / dni) - 1) * 100 if kap[-1] > 0 else -100.0,
                o=((kap - szczyt) / szczyt).min() * 100, ou=(kap - szczyt).min(), likw=0,
                h1=a[tws < pol].sum(), h2=a[tws >= pol].sum(), lata=lata)


def main():
    D = pd.read_parquet(SWIECE); D["timestamp"] = pd.to_datetime(D.timestamp)
    A = pd.read_parquet(ZESTAW200); A["timestamp"] = pd.to_datetime(A.timestamp)
    wsz = [("98 GRANYCH", D[D.grana]), (f"200 MONET BINANCE ({A[~A.grana].sym.nunique()} dobranych)", A)]
    if len(sys.argv) > 1 and sys.argv[1] == "200": wsz = wsz[1:]
    if len(sys.argv) > 1 and sys.argv[1] == "98": wsz = wsz[:1]
    tylko_siatka = len(sys.argv) > 2 and sys.argv[2] == "siatka"
    rng = np.random.default_rng(13)
    for nazwa, Dx in wsz:
        S = przygotuj(Dx); n = S["c"].shape[0]; sp = S["sp"]
        print(f"\n{'=' * 150}\n{nazwa}: {S['n']} monet, {S['idx'][320]:%Y-%m-%d}..{S['idx'][-1]:%Y-%m-%d}, SNP 50@2,0+100@3,0, "
              f"saldo/pulap 1000, wynik WOBEC RYNKU\n{'=' * 150}", flush=True)
        print(NAGL.replace("traf. syg/siat(n)", "traf. syg/dod.(n)") + "   USDT z dod.", flush=True)
        baza = np.full(n, 3)
        for mn, ost in MODELE:
            def pok(opis, w):
                wiersz(opis, mn, w)
                if w["ng"]: print(f"{'':>40}w tym dodatkowe: {w['ng']} transakcji, {w['u_dod']:+.1f} USDT", flush=True)
            Z3 = zlecenia(S, baza)
            pok("TERAZ: K=3", graj(Z3, S, ost))
            for prog in (() if tylko_siatka else (-3.0, -5.0)):
                kr = np.nan_to_num(sp, nan=0.0) <= prog
                for KK in (10, 20):
                    kg = np.where(kr, KK, 3)
                    pok(f"1. krach {prog:+.0f}% ({kr[320:].mean():.0%} godz.) K={KK}", graj(zlecenia(S, kg), S, ost))
                    wyn = []
                    for _ in range(3):
                        los = np.zeros(n, bool); pula = np.where(~kr)[0]; pula = pula[pula >= 320]
                        los[rng.choice(pula, kr[320:].sum(), replace=False)] = True
                        wyn.append(graj(zlecenia(S, np.where(los, KK, 3)), S, ost)["u"])
                    print(f"  {'   kontrola: losowe godziny':<37}srednio {np.mean(wyn):+.1f} USDT  ({' '.join(f'{x:+.0f}' for x in wyn)})", flush=True)
            if not tylko_siatka:
                pok("2. ponowne wejscie zawsze", graj(Z3, S, ost, ponowne="zawsze"))
                pok("2. ponowne wejscie po stracie", graj(Z3, S, ost, ponowne="po_stracie"))
            Zs = zlecenia(S, baza, siatka=True)
            for b in ((10.0, 20.0), (25.0, 50.0), (B1, B2)):
                pok(f"3. siatka {b[0]:.0f}+{b[1]:.0f} obok sygnalu", graj(Zs, S, ost, stawki={1: (B1, B2), 0: b, 2: (B1, B2)}))
                for m in (5, 10):
                    pok(f"3. siatka {b[0]:.0f}+{b[1]:.0f}, max {m} miejsc", graj(Zs, S, ost, stawki={1: (B1, B2), 0: b, 2: (B1, B2)}, miejsca_dod=m))
            print(flush=True)



def kontrola_krachu(los_n=10):
    """Tryb 'kontrola': 200 monet, krach -2/-3/-4% x K 10/20, 10 losowan godzin, wynik w kazdym roku i w polowach."""
    A = pd.read_parquet(ZESTAW200); A["timestamp"] = pd.to_datetime(A.timestamp)
    S = przygotuj(A); n = S["c"].shape[0]; sp = np.nan_to_num(S["sp"], nan=0.0)
    rng = np.random.default_rng(1013)
    print(f"200 MONET: krach vs {los_n} losowan tych samych liczb godzin; wynik wobec rynku USDT", flush=True)
    for mn, ost in MODELE:
        b = graj(zlecenia(S, np.full(n, 3)), S, ost)
        print(f"\n[{mn}] TERAZ K=3: {b['u']:+.0f}  pol {b['h1']:+.0f}/{b['h2']:+.0f}  lata " + " ".join(f"{k}:{v:+.0f}" for k, v in b["lata"].items()), flush=True)
        for prog in (-2.0, -3.0, -4.0):
            kr = sp <= prog; pula = np.where(~kr)[0]; pula = pula[pula >= 320]; ile = kr[320:].sum()
            for KK in (10, 20):
                w = graj(zlecenia(S, np.where(kr, KK, 3)), S, ost)
                L = []
                for _ in range(los_n):
                    los = np.zeros(n, bool); los[rng.choice(pula, ile, replace=False)] = True
                    L.append(graj(zlecenia(S, np.where(los, KK, 3)), S, ost))
                lu = np.array([x["u"] for x in L])
                lat = " ".join(f"{k}:{v - b['lata'].get(k, 0):+.0f}/{np.mean([x['lata'].get(k, 0) for x in L]) - b['lata'].get(k, 0):+.0f}"
                               for k, v in w["lata"].items())
                print(f"  krach {prog:+.0f}% ({kr[320:].mean():.0%} godz.) K={KK:<3} {w['u']:+7.0f} (traf. {w['tr']:.1%}, dod. {w['tr_g']:.0%}, n {w['n']}, obs. {w['ou']:+.0f})"
                      f" | losowe sr {lu.mean():+.0f} min {lu.min():+.0f} max {lu.max():+.0f} | bije {(w['u'] > lu).mean():.0%}"
                      f" | pol {w['h1'] - b['h1']:+.0f}/{w['h2'] - b['h2']:+.0f} | lata (krach/losowe wobec TERAZ) {lat}", flush=True)


def kontrola_siatki(los_n=10):
    """Tryb 'siatka_los': siatka na monetach z ranga >= 70% wobec siatki na LOSOWYCH monetach (ta sama liczba co godzine)."""
    D = pd.read_parquet(SWIECE); D["timestamp"] = pd.to_datetime(D.timestamp)
    A = pd.read_parquet(ZESTAW200); A["timestamp"] = pd.to_datetime(A.timestamp)
    rng = np.random.default_rng(1014)
    for nazwa, Dx, warianty in (("98 GRANYCH", D[D.grana], (((25.0, 50.0), SLOTY), ((B1, B2), SLOTY))),
                                ("200 MONET", A, (((B1, B2), 5),))):
        S = przygotuj(Dx); n = S["c"].shape[0]; baza = np.full(n, 3)
        print(f"\n{nazwa}: siatka ranga>=70% wobec {los_n} losowan siatki na losowych monetach; wynik wobec rynku USDT", flush=True)
        Zs = zlecenia(S, baza, siatka=True)
        ZL = [zlecenia(S, baza, siatka=True, los=rng) for _ in range(los_n)]
        for mn, ost in MODELE:
            b0 = graj(zlecenia(S, baza), S, ost)["u"]
            for st, m in warianty:
                stw = {1: (B1, B2), 0: st, 2: (B1, B2)}
                w = graj(Zs, S, ost, stawki=stw, miejsca_dod=m)
                L = [graj(z, S, ost, stawki=stw, miejsca_dod=m) for z in ZL]
                lu = np.array([x["u"] for x in L]); ld = np.array([x["u_dod"] for x in L])
                sr = lambda x: x["u_dod"] / max(x["ng"], 1)
                print(f"  [{mn}] siatka {st[0]:.0f}+{st[1]:.0f} max {m:>2} miejsc | bez siatki {b0:+.0f} | ranga>=70%: {w['u']:+.0f} "
                      f"(siatka {w['ng']} tx, {w['u_dod']:+.0f}, {sr(w):+.2f}/tx, traf. {w['tr_g']:.0%}) | losowe: sr {lu.mean():+.0f} "
                      f"min {lu.min():+.0f} max {lu.max():+.0f} (siatka sr {np.mean([x['ng'] for x in L]):.0f} tx, {ld.mean():+.0f}, "
                      f"{np.mean([sr(x) for x in L]):+.2f}/tx, traf. {np.mean([x['tr_g'] for x in L]):.0%}) | bije {(w['u'] > lu).mean():.0%}", flush=True)


if __name__ == "__main__" and len(sys.argv) > 1 and sys.argv[1] == "siatka_los":
    kontrola_siatki(); sys.exit()


if __name__ == "__main__" and len(sys.argv) > 1 and sys.argv[1] == "kontrola":
    kontrola_krachu(); sys.exit()


if __name__ == "__main__":
    main()
