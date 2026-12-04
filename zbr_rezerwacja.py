#!/usr/bin/env python3
"""REZERWACJA BUDZETU PRZEZ STOJACE ZLECENIA (2026-11-10, "Tak pusc pomiary").

Na zywo (29.10-10.11): kopie FNL stojace 7-9% od limitu zajmuja budzet pierwszych wejsc ZBR i w zjezdzie calego rynku ZBR
odrzuca masowe wejscia ONE (08.11: 6 odrzuconych, wszystkie na plus). Symulator tego dotad NIE widzial (liczyl tylko nogi wypelnione).
Tu symulator dostaje sledzenie zlecen stojacych (zbr_strefa_sledz.py) i porownujemy:
  A   symulator jak dotad (odniesienie — ma odtworzyc znane liczby)
  K   kontrola narzedzia: sledzenie wlaczone, rezerwacja nic nie kosztuje (ma wyjsc ~A)
  B   jak na zywo dzis: stojace zlecenia rezerwuja pieniadze i miejsca
  C   B + wejscie ONE zdejmuje najdalsze od ceny stojace zlecenia (tylko gdy to one blokuja)
  L1..L3  kontrola losowa do C: ONE zdejmuje LOSOWE stojace zlecenia (3 ziarna)
  D   C + kolejka co 5 min wg biezacej odleglosci od ceny (blizszy czekajacy wypycha najdalsze stojace, roznica > 1 pkt proc.)
Swiaty (env SWIAT): u100 = ZBR jak live na U100 "na tamten dzien" 2023-01..2026-09 (obecny_2610: KH+T10, stop -90%, rezerwa 30%, krok 200);
                    mlode = U100 + mlode od 2025-02-20 z HYM jak live (hyb_optym: KHM+T10, HYM 0,9913 / 2,0 / 12 h rynkowo, stawka 1,0).
PROG USTALONY PRZED POMIAREM: C albo D przechodzi, gdy wobec B ma lepszy wynik (suma transakcji) ORAZ lepsza trafnosc na OBU gieldach
i w OBU polowach okresu (swiat u100), nie poglebia spadku (zrealizowanego ani z otwartymi) i bije kontrole losowa L. Swiat mlode = potwierdzenie.
Uproszczenia (wszystkie w strone "lepiej niz na zywo", jednakowe dla B/C/D): brak strat minutowego spoznienia (zmierzone 19.10),
budzet liczony per koszyk (bez lacznego limitu konta), dokladki nie rezerwuja, czekajacy w strefie wazny do ucieczki ceny (nie 180 minut).

RUNDA 2 (10.11 wieczor, "wymysl cos co nie obniza TxPD i podnosi WR"): w B (jak live) w swiecie mlode ZBR odrzuca z braku pieniedzy
~400 wejsc DEV/FNL/HYB o trafnosci ~80% i ~650 ONE o trafnosci 62%, a bierze HYM (1208 tx, 52%) i ONE samotne (41%). Warianty na bazie B:
  H1 bez HYM | H2 bez HYM i HYB | S1 bez HYM, stawka x0,5, miejsc x2 | S2 bez HYM i HYB, stawka x0,5, miejsc x2 | S3 z hybrydami, stawka x0,5, miejsc x2
  S4 bez HYM, stawka x0,7, miejsc x1,5 | O1 bez HYM, stawka ONE x0,5 | O2 / O3 bez HYM, najwyzej 6 / 10 pozycji ONE naraz
PROG RUNDY 2 (przed pomiarem): wobec B w swiecie mlode na OBU gieldach — trafnosc wyzsza o >= 2 pkt w obu polowach, TxPD >= 95% B,
zwrot w obu polowach nie nizszy, spadek (zrealizowany i z otwartymi) nie glebszy o wiecej niz 1 pkt; swiat u100: wynik roczny nie nizszy niz B.

RUNDA 3 (10.11, po rundzie 2: zaden wariant nie przeszedl progu; S3 = polowa stawki i 2x miejsc podnosi TxPD, WR i PF we wszystkich 4 swiatach,
ale w swiecie mlode trafnosc tylko +0,7..+1,8 pkt i 1. polowa slabsza). Pytanie rundy 3 — czy to efekt, czy przypadek: zaleznosc od dawki i rozbior.
  T1 stawka x0,75 miejsc x1,33 | S3 x0,5 / x2 | T2 x0,33 / x3 | T3 x0,25 / x4 | T4 SAMA stawka x0,5 (miejsc 40) | T5 SAME miejsca x2 (stawka cala)
  T6 jak S3, ale tylko koszyk glowny (SNP cala stawka)

RUNDA 4 (12.11): baza H2 (ZBR bez hybryd, jak live od 12.11). Kryterium: ZYSK — wynik roczny wobec H2 w 4 swiatach, potem spadek z otwartymi.
  P1 x0,75/x1,33 | S2 x0,5/x2 | P5 x0,6/x1,67 | P2 x0,33/x3 | P3 x0,5/x2 tylko koszyk glowny | P4 sama stawka x0,5
RUNDA 5 (12.11): rezerwa na dokladki 30% -> 15% / 0% (R1/R2 na P5, R3/R4 na H2). Kryterium: zysk w 4 swiatach.
PROG RUNDY 3 (przed pomiarem): ten sam co w rundzie 2; dodatkowo efekt uznaje za prawdziwy tylko, gdy TxPD i trafnosc rosna MONOTONICZNIE
z dawka (B < T1 < S3 < T2) w co najmniej 3 z 4 swiatow."""
import io, os, re, sys, time, contextlib
from collections import Counter
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
SWIAT = os.environ.get("SWIAT", "u100")
WAR = os.environ.get("WARIANTY", "A,K,B,C,L1,L2,L3,D").split(",")
if SWIAT == "mlode":
    import hyb_optym as HO          # ustawia OCENA_OD=2025-02-20, gdy puste
import swiat_u100 as U
import zbr_konfig as ZK
import zbr_strefa_sledz as SL
OPIS = {"A": "A  symulator jak dotad", "K": "K  kontrola: rezerwacja bez kosztu", "B": "B  jak na zywo (rezerwacja)", "C": "C  ONE zdejmuje najdalsze",
        "D": "D  C + kolejka wg odleglosci"}
SPEC = {"H1": dict(op="H1 bez HYM", bez=("HYM",)), "H2": dict(op="H2 bez HYM i HYB", bez=("HYM", "HYB")),
        "S1": dict(op="S1 bez HYM, stawka x0,5, miejsc x2", bez=("HYM",), st=0.5, mp=2.0),
        "S2": dict(op="S2 bez HYM i HYB, st. x0,5, m. x2", bez=("HYM", "HYB"), st=0.5, mp=2.0),
        "S3": dict(op="S3 z hybrydami, st. x0,5, miejsc x2", st=0.5, mp=2.0),
        "S4": dict(op="S4 bez HYM, stawka x0,7, miejsc x1,5", bez=("HYM",), st=0.7, mp=1.5),
        "T1": dict(op="T1 stawka x0,75, miejsc x1,33", st=0.75, mp=4 / 3), "T2": dict(op="T2 stawka x0,33, miejsc x3", st=1 / 3, mp=3.0),
        "T3": dict(op="T3 stawka x0,25, miejsc x4", st=0.25, mp=4.0), "T4": dict(op="T4 SAMA stawka x0,5 (miejsc 40)", st=0.5),
        "T5": dict(op="T5 SAME miejsca x2 (stawka cala)", mp=2.0), "T6": dict(op="T6 jak S3, tylko koszyk glowny", st=0.5, mp=2.0, gl=True),
        # RUNDA 4 (12.11, ZBR gra od rana bez hybryd = H2; pytanie: ktora dawka stawki daje NAJWIECEJ PIENIEDZY):
        "P1": dict(op="P1 bez hyb, st. x0,75, m. x1,33", bez=("HYM", "HYB"), st=0.75, mp=4 / 3),
        "P2": dict(op="P2 bez hyb, st. x0,33, m. x3", bez=("HYM", "HYB"), st=1 / 3, mp=3.0),
        "P3": dict(op="P3 bez hyb, x0,5/x2 tylko koszyk glowny", bez=("HYM", "HYB"), st=0.5, mp=2.0, gl=True),
        "P4": dict(op="P4 bez hyb, st. x0,5, miejsc 40", bez=("HYM", "HYB"), st=0.5),
        "P5": dict(op="P5 bez hyb, st. x0,6, m. x1,67", bez=("HYM", "HYB"), st=0.6, mp=5 / 3),
        # RUNDA 5 (12.11): live 29.10 / 08.11 ONE odbijal od 0-3 wolnych USDT przy 19-23 wolnych miejscach — rezerwa na dokladki (30%)?
        "R1": dict(op="R1 P5 + rezerwa dokl. 15%", bez=("HYM", "HYB"), st=0.6, mp=5 / 3, rz=0.15),
        "R2": dict(op="R2 P5 + rezerwa dokl. 0%", bez=("HYM", "HYB"), st=0.6, mp=5 / 3, rz=0.0),
        "R3": dict(op="R3 H2 + rezerwa dokl. 15%", bez=("HYM", "HYB"), rz=0.15),
        "R4": dict(op="R4 H2 + rezerwa dokl. 0%", bez=("HYM", "HYB"), rz=0.0),
        "O1": dict(op="O1 bez HYM, stawka ONE x0,5", bez=("HYM",), ms={"ONE": 0.5}),
        "O2": dict(op="O2 bez HYM, ONE najwyzej 6 naraz", bez=("HYM",), kwoty={"ONE": 6}),
        "O3": dict(op="O3 bez HYM, ONE najwyzej 10 naraz", bez=("HYM",), kwoty={"ONE": 10}),
        # 04.12: ZBR od 03.12 kopiuje tylko SNP i DEV
        "Z1": dict(op="Z1 tylko SNP + DEV (jak live od 03.12)", bez=("HYM", "HYB", "FNL", "ONE")),
        "Z2": dict(op="Z2 tylko SNP", bez=("HYM", "HYB", "FNL", "ONE", "DEV"))}
TRYB = ["A"]; STAN = {}; ZL = {}
_GRAJ = U.graj


def graj_s(Wd, P, ss, **kw):
    sp = SPEC.get(TRYB[0], {}); t = "B" if sp else TRYB[0]
    if sp.get("gl") and len(ss) < 2: sp = {}
    mp = sp.get("mp", 1.0); MP = int(round(40 * mp))
    if "st" in sp: kw["proc"] = kw.get("proc", 4.0) * sp["st"]
    if mp != 1.0: kw["max_poz"] = MP; kw["ekstra"] = dict(kw.get("ekstra") or dict(m=0.25, usd=0.0), E=MP)
    if "ms" in sp:
        b_ = kw.get("mnoz_t", Wd["krach"]) or (lambda e, cz: 1.0); ms = sp["ms"]
        kw["mnoz_t"] = lambda e, cz: b_(e, cz) * ms.get(e["sys"], 1.0)
    if "rz" in sp: kw["rezerwa_dok"] = sp["rz"]
    if "kwoty" in sp: kw["kwoty"] = dict({s_: 10 ** 6 for s_ in ss}, **sp["kwoty"]); kw["kwoty_twarde"] = True
    tr = None if t == "A" else SL.Strefa(ZL["z"], [s_ for s_ in ss if s_ not in sp.get("bez", ())], t[0], max_poz=MP, E=MP, ziarno=int(t[1:] or 0))
    od_ = []
    w = _GRAJ(Wd, P, ss, strefa=tr, odrz=od_, **kw)
    STAN[tuple(ss)] = (w, tr, od_, P)
    return w


def swiat():
    if SWIAT == "mlode":
        HO.R_.reguly = HO.reguly_um; U.zbuduj = HO.zb; Wd = HO.zb(); od = Wd["od"]
        U.z.PRI.setdefault("HYM", max(U.z.PRI.values()) + 1)
        N = [e for e in HO.nogi_hym(Wd, 0.9913, 2.0, 12, 0.0, 0, 50.0) if e["t1"] >= od]
        u100 = HO.ZB["u100"]; mies = Wd["idx"].strftime("%Y-%m"); kol = Wd["kol"]; n = Wd["n"]
        w_u = lambda j, g: kol[j] in u100.get(mies[min(int(g), n - 1)], ())
        ZK.PRZED_GRA = lambda Q, Wd_: [e for e in Q if w_u(e["j"], e["t1"])] + N
        os.environ["KONFIGI"] = "KHM+T10"
        syg = pd.read_parquet(os.path.join(U.TU, "sygnaly_LXCpERH_srednia.parquet"))
        print(f"  swiat MLODE: HYM jak live, nog {len(N)}; odniesienie 29.10 (KHM+T10, HYM NAJLEPSZE stawka 1,0 bez pauzy): "
              f"Binance saldo 1538 / +30,7% / WR 53,3% / PF 1,19 / TxPD 4,89; Gate 1340 / +19,9% / WR 53,1% / PF 1,11 / TxPD 5,17", flush=True)
        return Wd, syg, w_u
    import obecny_2610 as OB, hyb_siatka as HS, wyjscia_be as WB
    U.zbuduj = OB.zb; Wd = OB.zb()
    H0 = [e for e in HS.nogi_hyb(Wd, 0.9913, 1.0) if e["t1"] >= Wd["od"]]
    st = WB.wariant("baza", 0.0, 0, None, 90)
    ZK.PRZED_GRA = lambda Q, Wd_: st([e for e in Q if e["sys"] != "HYB"] + H0, Wd_)
    os.environ["KONFIGI"] = "KH+T10"
    print(f"  swiat U100: ZBR jak live (obecny_2610, stop -90%), nog HYB {len(H0)}", flush=True)
    return Wd, HS.H[HS.H.hyb_pct >= 0.9913], None


def _pf(x): return x[x > 0].sum() / max(-x[x < 0].sum(), 1e-9)


def podsumuj(nz, Wd, tekst, pm):
    idx, n = Wd["idx"], Wd["n"]
    ln = next(l_ for l_ in tekst.splitlines() if "| saldo" in l_)
    f = lambda wz: float(re.search(wz, ln).group(1))
    R = dict(nz=nz, saldo=f(r"saldo\s+(-?[\d.]+)"), rok=f(r"rocznie\s+([+-][\d.]+)%"), dd=f(r"spadek\s+(-?[\d.]+)%"), ddo=f(r"z otwartymi\s+(-?[\d.]+)%"),
             wr=f(r"WR\s+([\d.]+)%"), pf=f(r"PF\s+([\d.]+)"), txpd=f(r"TxPD\s+([\d.]+)"))
    tx = pd.concat([v[0]["txdf"] for v in STAN.values()]); a, b = tx[tx.pl < pm], tx[tx.pl >= pm]
    R.update(p1=a.pnl.sum(), w1=(a.pnl > 0).mean() * 100, n1=len(a), f1=_pf(a.pnl), p2=b.pnl.sum(), w2=(b.pnl > 0).mean() * 100, n2=len(b), f2=_pf(b.pnl))
    g = sorted(tx.pnl)[:max(len(tx) // 100, 1)]; R["ogon"] = float(np.mean(g))
    R["z1"] = R["p1"] / 10.0; R["z2"] = R["p2"] / (1000.0 + R["p1"]) * 100      # zwrot polowy w % salda z jej poczatku (bez trendu) — USDT 2. polowy zalezy od salda po 1.
    print(f"\n---------------- {nz}\n{ln.strip()}", flush=True)
    print(f"  polowy (bez trendu, podzial {idx[min(pm, n - 1)]:%Y-%m-%d}): 1. {R['p1']:+7.0f} USDT, {R['n1']} tx, WR {R['w1']:.1f}%, PF {R['f1']:.2f} | "
          f"2. {R['p2']:+7.0f} USDT, {R['n2']} tx, WR {R['w2']:.1f}%, PF {R['f2']:.2f} | srednia z 1% najgorszych tx {R['ogon']:+.1f} USDT")
    _rk = idx[np.clip(tx.pl.astype(int).to_numpy(), 0, n - 1)].year
    print("  lata: " + " | ".join(f"{y}: {g_.pnl.sum():+.0f} USDT, {len(g_)} tx, WR {(g_.pnl > 0).mean():.0%}" for y, g_ in tx.groupby(_rk)))
    print("  zrodla: " + " | ".join(f"{s} {len(g_)} tx WR {(g_.pnl > 0).mean():.0%} {g_.pnl.sum():+.0f}" for s, g_ in tx.groupby("sys")))
    for ss, (w, tr, od_, P) in STAN.items():
        o = pd.DataFrame([(cz, P[i]["sys"], pw, P[i]["r1"]) for cz, i, ng, pw, _ in od_ if ng == 0], columns=["t", "sys", "pow", "r"])
        if len(o):
            print(f"  koszyk {'+'.join(ss)}: odrzucone pierwsze nogi (zrodlo / powod: ile, ich trafnosc u zrodla, sr. wynik %):")
            for (s, pw), g_ in o.groupby(["sys", "pow"]):
                if len(g_) >= 5: print(f"      {s:<4} {pw:<8} {len(g_):6d}  {(g_.r > 0).mean():5.1%}  {g_.r.mean():+5.2f}")
            one = o[(o.sys == "ONE") & o["pow"].isin(["pulap", "miejsca"])]
            if len(one):
                dni = (idx[n - 1] - idx[Wd["od"]]).days
                print(f"      ONE odrzucone z braku miejsca/pieniedzy: {len(one)} w {one.t.astype(int).floordiv(24).nunique()} dniach z {dni} "
                      f"({one.t.astype(int).floordiv(24).nunique() / dni:.0%} dni)")
        if tr is not None:
            s_ = tr.stat; lata = max((tr.t - tr.t_start) / 24 / 365, 1e-9)
            print("      zlecenia: " + " | ".join(f"{z_} na gielde {s_[('na gielde', z_)]} (x0,25: {s_[('na gielde x0,25', z_)]}), wypelnione {s_[('wypelnione', z_)]}"
                                                 f" = {s_[('wypelnione', z_)] / max(s_[('na gielde', z_)], 1):.1%}" for z_ in SL.LIMIT if s_[("na gielde", z_)]))
            print(f"      srednio zarezerwowane {tr.calka / max(tr.t - tr.t_start, 1e-9):.0f} USDT | ONE z ustapieniem {s_['ONE z ustapieniem']} "
                  f"(zdjetych zlecen {s_['zdjete przez ONE']}) | zamian w kolejce {s_['zamiany']} ({s_['zamiany'] / lata / 365:.1f}/dzien)")
            od2 = pd.DataFrame(tr.odrz, columns=["t", "sys", "pow", "r"])
            for (s, pw), g_ in (od2.groupby(["sys", "pow"]) if len(od2) else ()):
                print(f"      strefa: {s:<4} {pw:<32} {len(g_):6d}  trafnosc {(g_.r > 0).mean():5.1%}  sr. {g_.r.mean():+5.2f}%")
    return R


def main():
    t_ = time.time()
    print(f"=== REZERWACJA ZLECEN: swiat {SWIAT}, gielda {U.GIELDA}, warianty {','.join(WAR)}", flush=True)
    Wd, syg, dozw = swiat(); od, n = Wd["od"], Wd["n"]
    os.environ.setdefault("KROKI", "200"); os.environ.setdefault("MIES_EXTRA", "2025-10"); ZK.GRAJ_EXTRA = dict(rezerwa_dok=0.3)
    ZL["z"] = SL.zbuduj_zlecenia(Wd, syg, dozw)
    print(f"  (swiat i zlecenia gotowe po {time.time() - t_:.0f} s)", flush=True)
    U.graj = graj_s
    pm = Wd["pol"] if od < Wd["pol"] < n else (od + n) // 2
    W = {}; PG0 = ZK.PRZED_GRA
    for wr in WAR:
        TRYB[0] = wr; STAN.clear(); buf = io.StringIO(); t1 = time.time()
        ZK.PRZED_GRA = lambda Q, Wd_, bez=SPEC.get(wr, {}).get("bez", ()): [e for e in PG0(Q, Wd_) if e["sys"] not in bez]
        with contextlib.redirect_stdout(buf): ZK.main()
        W[wr] = podsumuj(OPIS.get(wr) or SPEC.get(wr, {}).get("op") or f"{wr} kontrola: ONE zdejmuje LOSOWE (ziarno {wr[1:]})", Wd, buf.getvalue(), pm)
        print(f"  (czas wariantu {time.time() - t1:.0f} s)", flush=True)
    print(f"\n================ ZESTAWIENIE [{SWIAT} / {U.GIELDA}]")
    print("  wariant                              | saldo | rocznie | spadek | z otw. |   WR  |  PF  | TxPD | 1. pol. USDT / WR | 2. pol. USDT / WR | 1% najg. | zwrot 1./2. pol. (% salda z poczatku polowy)")
    for wr, R in W.items():
        print(f"  {R['nz'][:36]:<36} | {R['saldo']:5.0f} | {R['rok']:+6.1f}% | {R['dd']:5.1f}% | {R['ddo']:5.1f}% | {R['wr']:4.1f}% | {R['pf']:4.2f} | {R['txpd']:4.2f} | "
              f"{R['p1']:+7.0f} / {R['w1']:4.1f}% | {R['p2']:+7.0f} / {R['w2']:4.1f}% | {R['ogon']:+6.1f} | {R['z1']:+6.1f}% / {R['z2']:+6.1f}%")
    if "B" in W:
        b = W["B"]; los = [W[k] for k in W if k[0] == "L"]
        for k in ("C", "D"):
            if k not in W: continue
            r = W[k]
            ok = [r["z1"] > b["z1"], r["z2"] > b["z2"], r["w1"] > b["w1"], r["w2"] > b["w2"], r["dd"] >= b["dd"] - 0.05, r["ddo"] >= b["ddo"] - 0.05]
            lo = all(r["p1"] + r["p2"] > x["p1"] + x["p2"] for x in los) if los else None
            print(f"  PROG {k} wobec B na tej gieldzie: wynik (zwrot %) 1./2. pol. {'TAK' if ok[0] else 'nie'}/{'TAK' if ok[1] else 'nie'}, trafnosc 1./2. pol. "
                  f"{'TAK' if ok[2] else 'nie'}/{'TAK' if ok[3] else 'nie'}, spadek nie glebszy {'TAK' if ok[4] else 'nie'} (z otwartymi {'TAK' if ok[5] else 'nie'}), "
                  f"bije losowe {'-' if lo is None else ('TAK' if lo else 'nie')} -> {'PRZECHODZI' if all(ok) and lo is not False else 'NIE PRZECHODZI'}")
        tn = lambda x: "TAK" if x else "nie"
        for k, r in W.items():
            if k not in SPEC: continue
            ok = [r["w1"] >= b["w1"] + 2, r["w2"] >= b["w2"] + 2, r["txpd"] >= 0.95 * b["txpd"], r["z1"] >= b["z1"], r["z2"] >= b["z2"],
                  r["dd"] >= b["dd"] - 1.0, r["ddo"] >= b["ddo"] - 1.0]
            print(f"  PROG 2 {k} wobec B: trafnosc +2 pkt 1./2. pol. {tn(ok[0])}/{tn(ok[1])} ({r['w1'] - b['w1']:+.1f} / {r['w2'] - b['w2']:+.1f}), TxPD >= 95% {tn(ok[2])} "
                  f"({r['txpd']:.2f} vs {b['txpd']:.2f}), zwrot 1./2. pol. {tn(ok[3])}/{tn(ok[4])}, spadek {tn(ok[5])} (z otwartymi {tn(ok[6])}), "
                  f"rocznie {r['rok']:+.1f}% vs {b['rok']:+.1f}% -> {'PRZECHODZI' if all(ok) else 'NIE PRZECHODZI'}")
    print(f"(czas {time.time() - t_:.0f} s)")


if __name__ == "__main__":
    main()
