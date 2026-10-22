#!/usr/bin/env python3
"""ZBR: MIEJSCA, WKLAD ZRODEL, ROZWADNIANIE ONE/FNL, PRIORYTET (2026-10-22, "Tak zaczynaj i leć całość według swojej kolejności").

Swiat: swiat_u100.zbuduj() — wdrozony ZBR 21.10 na U100 "na tamten dzien" (odtworzenie: wfv_u100 "ZBR mapa 4%/40 + krach"
Binance +59,0 / Gate +59,4 %/rok).
KROK 1 — czy brakuje miejsca: kazda odrzucona noga z powodem (miejsca 40 / pulap = saldo / moneta zajeta / krach / pauza),
  wartosc odrzuconych nog (ich wlasny wynik), kiedy (dni paniki, skupienie); portfel bez limitu miejsc / bez limitu pieniedzy.
  Wklad zrodel: pelny zestaw vs bez DEV / SNP / FNL / ONE (2023-26) i bez HYB (okres sygnalow hybrydy 2025-02..2026-08),
  kazde samo, korelacja dziennych wynikow, nakladanie wejsc.
KROK 2 — ktore nogi ONE i FNL rozwadniaja portfel. Grupy USTALONE PRZED pomiarem, wszystkie z danych sprzed wejscia:
  szerokosc: ile roznych monet wypelnilo sie (dowolne zrodlo ZBR) w ostatniej godzinie: samotny <= 2 / kilka 3-9 / masowy >= 10
  rynek 12 h <= -4% (indeks rowna waga, zamkniete swiece) / moneta sama: zmiana 24 h monety - rynku < -10 pkt
  dubel: ta sama moneta wypelnila sie w INNYM zrodle w ostatnich 24 h / tlok: w portfelu juz >= 20 albo >= 30 pozycji
  Wariant = portfel bez nog grupy; KONTROLA = losowe wyrzucenie tego samego odsetka nog tego zrodla (5 losowan).
KROK 3 — ZBR Priority. A: dzis. B: gdy wolnego (miejsca albo pieniedzy) < K jednostek, przyjmowane tylko rodzaje zlecen
  (zrodlo; DEV siatka osobno) z wynikiem netto na pozycje >= mediana rodzajow, liczonym WYLACZNIE z nog zamknietych przed
  poczatkiem biezacego okna 45 d (WFV kroczacy). C: rodzaj = zrodlo x szerokosc (samotny / kilka / masowy).
  K = 4 i 8. KONTROLA: losowa polowa rodzajow "lepsza" w kazdym oknie (5 losowan). Rozklad: sr. USDT/tx vs TxPD.
"""
import os, sys, time
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import swiat_u100 as U
SYS4 = U.SYS4
rng0 = 22


def krok1(Wd):
    P, S, idx, n, od = Wd["P"], Wd["S"], Wd["idx"], Wd["n"], Wd["od"]
    print(f"\n################ KROK 1: CZY BRAKUJE MIEJSCA (2023-26, DEV+SNP+FNL+ONE, 40 x 4%, pulap = saldo, krach)")
    print("wariant | " + U.NAGL)
    odrz = []
    w0 = U.graj(Wd, P, SYS4, odrz=odrz)
    print(f"  {'ZBR dzis (odtworzenie wfv_u100: B +59,0 / G +59,4)':<52} | {U.linia(w0)}", flush=True)
    for nz, kw in [("bez limitu miejsc (pieniadz zostaje)", dict(max_poz=None)),
                   ("bez limitu pieniedzy (40 miejsc zostaje)", dict(pulap_mn=100.0)),
                   ("bez obu limitow (gorna granica)", dict(max_poz=None, pulap_mn=100.0))]:
        w = U.graj(Wd, P, SYS4, **kw)
        print(f"  {nz:<52} | {U.linia(w)} | zaang. wiecej ryzyka", flush=True)
    # odrzucenia nogi 1
    wsz = [e for e in P if e["sys"] in SYS4]
    o1 = pd.DataFrame([(c_, i, pw) for c_, i, ng, pw, _ in odrz if ng == 0], columns=["czas", "i", "powod"])
    o1["sys"] = [P[i]["sys"] for i in o1.i]; o1["r1"] = [P[i]["r1"] for i in o1.i]
    odrz_i = set(o1.i)
    print("--- odrzucone pierwsze nogi wg powodu (r1 = wlasny wynik odrzuconej nogi po kosztach i fundingu)")
    print("  zrodlo | nog | przyjete (sr. r1, WR) | " + " | ".join(["moneta zajeta", "miejsca 40", "pulap=saldo", "krach", "pauza"]))
    for s in SYS4:
        nogi = [e for e in wsz if e["sys"] == s]; prz = [e["r1"] for e in nogi if e["i"] not in odrz_i]
        kom = []
        for pw in ("moneta", "miejsca", "pulap", "mnoz0", "bezp"):
            x = o1[(o1.sys == s) & (o1.powod == pw)].r1
            kom.append(f"{len(x):5d} ({x.mean():+5.2f}%, {(x > 0).mean():4.0%})" if len(x) else f"{0:5d}")
        print(f"  {s:<4} | {len(nogi):5d} | {len(prz):5d} ({np.mean(prz):+5.2f}%, {np.mean(np.array(prz) > 0):4.0%}) | " + " | ".join(kom), flush=True)
    o2 = [(c_, i) for c_, i, ng, pw, _ in odrz if ng == 1 and pw == "pulap"]
    print(f"  dokladki (noga 2) odrzucone przez pulap: {len(o2)}")
    lim = o1[o1.powod.isin(["miejsca", "pulap"])]
    if len(lim):
        godz = np.unique(lim.czas.astype(int)); dni = idx[np.minimum(godz, n - 1)].normalize().unique()
        pan = np.mean([Wd["S"]["sp24"][min(int(c_), n - 1)] <= -0.04 for c_ in lim.czas])
        dz = lim.groupby(idx[np.minimum(lim.czas.astype(int), n - 1)].normalize()).size().sort_values(ascending=False)
        print(f"  ograniczenie miejsc/pieniedzy: {len(lim)} nog w {len(godz)} godzinach ({len(godz) / (n - od):.2%} godzin), {len(dni)} dniach; "
              f"w panice (rynek 24 h <= -4%): {pan:.0%}; 10 dni z najwieksza liczba odrzucen = {dz.iloc[:10].sum() / len(lim):.0%} odrzucen: "
              + ", ".join(f"{d:%Y-%m-%d} {k}" for d, k in dz.iloc[:6].items()), flush=True)
    else:
        print("  ograniczenie miejsc/pieniedzy: ZERO odrzucen")
    # wklad zrodel
    print("--- WKLAD ZRODEL 2023-26 (te same: saldo 1000, 4%, 40, pulap = saldo, krach, koszty, funding)")
    print("wariant | " + U.NAGL + " | udzial zrodel USDT")
    sam = {}
    ud = lambda w: ", ".join(f"{k} {v:+.0f}" for k, v in w["udz"].items())
    print(f"  {'pelny DEV+SNP+FNL+ONE':<30} | {U.linia(w0)} | {ud(w0)}")
    for s in SYS4:
        w = U.graj(Wd, P, [x for x in SYS4 if x != s])
        print(f"  {'bez ' + s:<30} | {U.linia(w)} | {ud(w)} | WKLAD {s}: {w0['cagr'] - w['cagr']:+.1f} pkt/rok, "
              f"WR {(w0['tr'] - w['tr']) * 100:+.1f} pkt, TxPD {w0['txpd'] - w['txpd']:+.2f}, spadek {w0['dd_ch'] - w['dd_ch']:+.1f}", flush=True)
    for s in SYS4:
        sam[s] = U.graj(Wd, P, [s])
        print(f"  {s + ' sam (ta sama rama)':<30} | {U.linia(sam[s])}", flush=True)
    print(f"  suma 'samych' {sum(sam[s]['cagr'] for s in SYS4):+.1f} %/rok wobec razem {w0['cagr']:+.1f} "
          f"(razem < suma = zrodla dziela kapital; razem/suma = {w0['cagr'] / max(1e-9, sum(sam[s]['cagr'] for s in SYS4)):.2f})")
    # korelacja dziennych wynikow (systemy same) i nakladanie wejsc
    dz = pd.DataFrame({s: sam[s]["txdf"].assign(d=idx[np.minimum(sam[s]["txdf"].pl.astype(int), n - 1)].normalize())
                       .groupby("d").pnl.sum() for s in SYS4}).fillna(0)
    print("  korelacja dziennych wynikow (dni z jakimkolwiek wynikiem): " +
          ", ".join(f"{a}-{b} {dz[a].corr(dz[b]):+.2f}" for k, a in enumerate(SYS4) for b in SYS4[k + 1:]))
    t_j = {s: {} for s in SYS4}
    for e in wsz: t_j[e["sys"]].setdefault(e["j"], []).append(e["t1"])
    for s in SYS4:
        for j in t_j[s]: t_j[s][j] = np.sort(np.array(t_j[s][j]))
    def blisko(e, s2, h):
        a = t_j[s2].get(e["j"]);
        if a is None: return False
        k = np.searchsorted(a, e["t1"] - h); return k < len(a) and a[k] <= e["t1"] + h
    print("  nakladanie: odsetek nog X, przy ktorych Y wypelnil TE SAMA monete +-24 h (X wiersz / Y kolumna):")
    for s in SYS4:
        nog = [e for e in wsz if e["sys"] == s]
        print(f"    {s:<4} " + "  ".join(f"{s2} {np.mean([blisko(e, s2, 24) for e in nog]):4.0%}" for s2 in SYS4 if s2 != s), flush=True)
    # realny WR zrodel w portfelu
    tx = w0["txdf"]
    print("  zrodla W PORTFELU (pozycje przyjete): " + " | ".join(
        f"{s} {len(tx[tx.sys == s])} poz., WR {(tx[tx.sys == s].pnl > 0).mean():.0%}, sr. {tx[tx.sys == s].pnl.mean():+.2f} USDT" for s in SYS4))
    # HYB
    a, b = Wd["hyb_ok"]
    S5 = SYS4 + ["HYB"]
    print(f"--- WKLAD ZRODEL z HYBRYDA, okres sygnalow {idx[a]:%Y-%m-%d}..{idx[min(b, n - 1)]:%Y-%m-%d}")
    w5 = U.graj(Wd, P, S5, od=a, do_=b)
    print(f"  {'pelny + HYB':<30} | {U.linia(w5)} | {ud(w5)}")
    for s in S5:
        w = U.graj(Wd, P, [x for x in S5 if x != s], od=a, do_=b)
        print(f"  {'bez ' + s:<30} | {U.linia(w)} | WKLAD {s}: {w5['cagr'] - w['cagr']:+.1f} pkt/rok, WR {(w5['tr'] - w['tr']) * 100:+.1f} pkt, "
              f"TxPD {w5['txpd'] - w['txpd']:+.2f}, spadek {w5['dd_ch'] - w['dd_ch']:+.1f}", flush=True)
    return w0


def cechy(Wd):
    """cechy kazdej nogi z danych sprzed wejscia"""
    P, S, n = Wd["P"], Wd["S"], Wd["n"]; c, sp12, sp24 = S["c"], S["sp12"], S["sp24"]
    wsz = sorted([e for e in P if e["sys"] in SYS4], key=lambda e: e["t1"])
    tt = np.array([e["t1"] for e in wsz]); jj = np.array([e["j"] for e in wsz])
    ost = {}                                   # (j) -> lista (t1, sys)
    for e in wsz: ost.setdefault(e["j"], []).append((e["t1"], e["sys"]))
    for e in wsz:
        k0 = np.searchsorted(tt, e["t1"] - 1.0, side="right"); k1 = np.searchsorted(tt, e["t1"], side="right")
        e["szer"] = len(set(jj[k0:k1].tolist()))
        h = min(int(e["t1"]), n - 1)
        e["ryn12"] = sp12[h]
        mon = c[h - 1, e["j"]] / c[h - 25, e["j"]] - 1 if h >= 25 else np.nan
        e["mon_rel"] = mon - sp24[h] if np.isfinite(mon) else np.nan
        e["dubel"] = any(e["t1"] - 24 <= t < e["t1"] and s != e["sys"] for t, s in ost[e["j"]])
    for e in P:
        if e["sys"] == "HYB": e.update(szer=0, ryn12=0.0, mon_rel=np.nan, dubel=False)
    gr = lambda e: "samotny" if e["szer"] <= 2 else ("kilka" if e["szer"] <= 9 else "masowy")
    for e in P: e["gsz"] = gr(e)


def krok2(Wd, w0):
    P = Wd["P"]
    print(f"\n################ KROK 2: KTORE NOGI ONE I FNL ROZWADNIAJA PORTFEL (2023-26, rama jak krok 1)")
    print("zrodlo | grupa wyrzucona | nog w grupie (WR, sr. r1) vs reszta | " + U.NAGL + " | vs dzis: rok / WR / TxPD / spadek | LOSOWO rok (bramka lepsza x/5)")
    G = [("szerokosc: samotny (<= 2 monety / h)", lambda e, no: e["gsz"] == "samotny"),
         ("szerokosc: kilka (3-9)", lambda e, no: e["gsz"] == "kilka"),
         ("szerokosc: masowy (>= 10)", lambda e, no: e["gsz"] == "masowy"),
         ("rynek 12 h <= -4%", lambda e, no: e["ryn12"] <= -0.04),
         ("rynek 12 h > -4%", lambda e, no: not e["ryn12"] <= -0.04),
         ("moneta sama (< -10 pkt wobec rynku)", lambda e, no: e["mon_rel"] < -0.10),
         ("dubel (inne zrodlo, ta moneta, 24 h)", lambda e, no: e["dubel"]),
         ("tlok: >= 20 pozycji w portfelu", lambda e, no: no >= 20),
         ("tlok: >= 30 pozycji w portfelu", lambda e, no: no >= 30)]
    for X in ("ONE", "FNL"):
        nogi = [e for e in P if e["sys"] == X]
        print(f"  --- {X}: {len(nogi)} nog, w portfelu dzis {(w0['txdf'].sys == X).sum()} pozycji", flush=True)
        for nz, f in G:
            licz = [0, 0]
            def dz(e, czas, no, f=f, licz=licz):
                if e["sys"] != X: return True
                licz[0] += 1; t = bool(f(e, no)); licz[1] += t
                return not t
            w = U.graj(Wd, P, SYS4, dozwol=dz)
            frac = licz[1] / max(licz[0], 1)
            if "tlok" in nz:
                gw = "(zalezy od portfela)"
            else:
                r_g = np.array([e["r1"] for e in nogi if f(e, 0)]); r_r = np.array([e["r1"] for e in nogi if not f(e, 0)])
                gw = (f"{len(r_g):5d} ({(r_g > 0).mean():4.0%}, {r_g.mean():+5.2f}%) vs {len(r_r):5d} ({(r_r > 0).mean():4.0%}, {r_r.mean():+5.2f}%)"
                      if len(r_g) and len(r_r) else f"{len(r_g)}")
            wl = []
            for k in range(5):
                rr = np.random.default_rng(rng0 + k); los = {e["i"]: rr.random() < frac for e in nogi}
                wl.append(U.graj(Wd, P, SYS4, dozwol=lambda e, czas, no, los=los: not (e["sys"] == X and los[e["i"]]))["cagr"])
            print(f"  {X} | {nz:<38} | {gw} | {U.linia(w)} | {w['cagr'] - w0['cagr']:+5.1f} / {(w['tr'] - w0['tr']) * 100:+4.1f} / "
                  f"{w['txpd'] - w0['txpd']:+5.2f} / {w['dd_ch'] - w0['dd_ch']:+4.1f} | {np.mean(wl):+6.1f} ({sum(w['cagr'] > x for x in wl)}/5), "
                  f"wyrzucono {frac:.0%} prob", flush=True)


def krok3(Wd, w0):
    P, okna, n = Wd["P"], Wd["okna"], Wd["n"]
    print(f"\n################ KROK 3: ZBR PRIORITY (WFV kroczacy, ranking tylko z nog zamknietych przed oknem)")
    rpoz = lambda e: (e["w1"] * e["r1"] + e["w2"] * e["r2"]) / (e["w1"] + e["w2"]) if e.get("t2") is not None else e["r1"]
    rodzB = lambda e: e["sys"] + ("_siatka" if e["sys"] == "DEV" and e["w1"] == 25 else "")
    rodzC = lambda e: rodzB(e) + "_" + e["gsz"]
    wsz = [e for e in P if e["sys"] in SYS4]
    st = [o[0] for o in okna]
    def ranking(rodz):
        R = []
        for a in st:
            df = pd.DataFrame([(rodz(e), rpoz(e)) for e in wsz if e["wyj"] < a], columns=["r", "w"])
            sc = df.groupby("r").w.agg(["mean", "size"]); sc = sc[sc["size"] >= 30]["mean"]
            R.append(None if len(sc) < 3 else set(sc[sc >= sc.median()].index) | (set(map(rodz, wsz)) - set(sc.index)))
        return R
    def okno(czas): return max(0, min(len(st) - 1, int(np.searchsorted(st, czas, side="right")) - 1))
    jedn = 40.0
    print("wariant | " + U.NAGL + " | vs dzis: rok / WR / TxPD / spadek / sr. USDT na tx | odrzucone przez priorytet | LOSOWO rok (x/5)")
    print(f"  {'A dzis':<34} | {U.linia(w0)}")
    for nzr, rodz in (("B zrodlo", rodzB), ("C zrodlo x szerokosc", rodzC)):
        R = ranking(rodz)
        ost = next((r for r in reversed(R) if r is not None), None)
        print(f"  {nzr}: rodzaje 'lepsze' w ostatnim oknie: {sorted(ost) if ost else '-'}", flush=True)
        wsz_r = sorted(set(map(rodz, wsz)))
        for K in (4, 8):
            def wol(e, czas, no, wu, R=R, rodz=rodz, K=K):
                if min(40 - no, wu / jedn) >= K: return True
                r = R[okno(czas)]
                return r is None or rodz(e) in r
            odrz = []
            w = U.graj(Wd, P, SYS4, wolne=wol, odrz=odrz)
            nod = sum(1 for o in odrz if o[3] == "wolne")
            wl = []
            for k in range(5):
                rr = np.random.default_rng(rng0 + 10 + k)
                RL = [None if r is None else set(rr.choice(wsz_r, size=max(1, len(wsz_r) // 2), replace=False)) for r in R]
                def wl_(e, czas, no, wu, RL=RL, rodz=rodz, K=K):
                    if min(40 - no, wu / jedn) >= K: return True
                    r = RL[okno(czas)]
                    return r is None or rodz(e) in r
                wl.append(U.graj(Wd, P, SYS4, wolne=wl_)["cagr"])
            print(f"  {nzr + f', K = {K}':<34} | {U.linia(w)} | {w['cagr'] - w0['cagr']:+5.1f} / {(w['tr'] - w0['tr']) * 100:+4.1f} / "
                  f"{w['txpd'] - w0['txpd']:+5.2f} / {w['dd_ch'] - w0['dd_ch']:+4.1f} / {w['sr_tx'] - w0['sr_tx']:+5.2f} | {nod} | "
                  f"{np.mean(wl):+6.1f} ({sum(w['cagr'] > x for x in wl)}/5)", flush=True)


def main():
    Wd = U.zbuduj()
    cechy(Wd)
    w0 = krok1(Wd)
    krok2(Wd, w0)
    krok3(Wd, w0)
    print(f"(czas {time.time() - Wd['t_']:.0f} s)")


if __name__ == "__main__":
    main()
