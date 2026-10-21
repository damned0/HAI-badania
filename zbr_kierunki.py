#!/usr/bin/env python3
"""ZBR — KIERUNKI NA WR I TxPD (+ tryb KWOTY=1: podzial 20 miejsc na zrodla) (2026-10-19, "jakies kierunki na lepszy WR i TxPD" -> "Koduj GH").

Wszystko w symulatorze "jak na gieldzie" (zbr_dokladnie): strefa 8% na swiecach 1m, kolejka do wolnego miejsca (najblizsze
limitowi pierwsze), prawdziwy funding, bezpieczniki ZBR, model wypelnien C, stala stawka. Siatka:
  zestaw monet   98 granych  |  "gate": 161 z 200 Binance, ktore DZIS sa na Gate i co najmniej jednej z Bybit/OKX/Bitget
                 (lista_gate.txt, 19.10; odpadly m.in. przemianowane MATIC/FTM/RNDR i wycofane — lekkie zludzenie przetrwania)
  glebokosc FNL  12% (dzis) | 10% | 8%            (trzymanie 12 h, waznosc 4 h)
  miejsca        10 x 10% (dzis) | 14 x 7% | 20 x 5%   (ta sama ekspozycja 1000 USDT)
Okresy: doktryny DEV 14% + SNP 2,0 + FNL, 2023-01..2026-10; pelny ZBR z hybryda (limit 1,0/1 h) 2025-02..2026-08.
Wynik w PLN przy 10 000. Pytanie: co podnosi TxPD bez spadku WR (i bez spadku pieniedzy / wzrostu spadku salda).
"""
import os, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd
os.environ.setdefault("TYLKO_P5", "1")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import zbr_strefa as ZS
W, z, cd = ZS.W, ZS.z, ZS.cd
p = cd.p
STREFA, MS_H = 0.08, ZS.MS_H
SZYBKO = os.environ.get("SZYBKO") == "1"
TU = os.path.dirname(os.path.abspath(__file__))
REZIM = os.environ.get("REZIM") == "1"
L1M = os.environ.get("L1M") == "1"
SZYBKIE = os.environ.get("SZYBKIE") == "1"
JEDEN = os.environ.get("KWOTY") == "1" or REZIM or L1M or SZYBKIE


def wczytaj(zb):
    if zb == "98":
        return cd.wczytaj("98")
    D = pd.read_parquet(os.path.join(TU, "swiece_200.parquet")); D["timestamp"] = pd.to_datetime(D.timestamp)
    if zb == "gate":                                  # 19.10 "ogranicz do tego, co jest na Gate i innych gieldach"
        D = D[D.sym.isin(open(os.path.join(TU, "lista_gate.txt")).read().split())]
    S = p.przygotuj(D); kol = sorted(D.sym.unique()); idx = S["idx"]
    P = lambda k: D.pivot(index="timestamp", columns="sym", values=k).reindex(index=idx, columns=kol).to_numpy()
    S["h"], S["v"], S["cz"] = P("high"), P("volume"), P("close")
    return D, S, kol, idx


def main():
    os.makedirs(ZS.KAT, exist_ok=True)              # katalog swiec 1m (w zbr_strefa tworzy go przygotuj(), tu go nie wolamy)
    pln = lambda x: f"{x * 10:+,.0f}".replace(",", " ")
    BZ = dict(dzienny=0.08, dd=[(0.15, 0.5), (0.25, 0.25)])
    F = pd.read_parquet(os.path.join(TU, "funding.parquet")); F["timestamp"] = pd.to_datetime(F.timestamp)
    r_ = F.funding_rate.astype(float); F["r"] = np.where(r_.abs() > 0.02, r_ / 100, r_)
    sy = pd.read_parquet(ZS.SYG)
    for zb in (("98",) if (SZYBKO or JEDEN) else ("98", "gate")):
        D, S, kol, idx = wczytaj(zb); n = S["c"].shape[0]; K3 = np.full(n, 3)
        h_, l_, c_ = S["h"], S["l"], S["c"]
        Z = cd.zlecenia(S, K3); Zd = cd.zlecenia(S, K3, siatka=True)
        od = 320 if not SZYBKO else n - 24 * 120
        t0 = idx[0].value // 10 ** 6
        hms = lambda hh: t0 + int(round(hh * MS_H))
        FR = F.pivot_table(index="timestamp", columns="symbol", values="r").reindex(index=idx, columns=kol).ffill().fillna(0.0).to_numpy()
        FRc = np.vstack([np.zeros((1, len(kol))), np.cumsum(FR / 8.0, axis=0)])
        def fund(j, a, b):
            a, b = max(int(np.floor(a)), 0), min(int(np.ceil(b)), n)
            return (FRc[b, j] - FRc[a, j]) * 100 if b > a else 0.0
        # --- nogi: doktryny wspolne, FNL per glebokosc, hybryda
        baza = []
        for sys_, Zl, tryb, d, H, st in (("DEV", Zd, "proc", 0.14, 48, (25, 50)), ("SNP", Z, "atr", 2.0, 24, (50, 100))):
            for e in W.nogi_dok(S, Zl, tryb, d, H, 0.01, sys_, 50, 100, st):
                tw1 = int(np.floor(e["t1"])); e.update(pl1=e["t0"] + 1, do1=e["do"], fill1=tw1)
                if e["t2"] is not None: e.update(pl2=e["t0"] + 1, do2=e["do"], fill2=int(np.floor(e["t2"])))
                baza.append(e)
        hyb = []
        J = {s: j for j, s in enumerate(kol)}; ti = idx.get_indexer(pd.to_datetime(sy._t))
        roz = pd.DataFrame(h_ - l_).rolling(14, min_periods=10).mean().to_numpy()
        for s, t in zip(sy.symbol, ti):
            j = J.get(s)
            if j is None or t < 15 or t + 9 >= n: continue
            e, ro = c_[t, j], roz[t, j]
            if not (np.isfinite(e) and np.isfinite(ro) and ro > 0): continue
            lim = e - ro; o_ = max(0.0005, 0.01 * (ro / e) / 0.16)
            if not (l_[t + 1, j] <= lim * (1 - o_)): continue
            f = t + 1; tp, sl = lim + 1.5 * ro, lim - 1.5 * ro; wy, kk = None, 0
            if l_[f, j] <= sl: wy = sl
            else:
                for kk in range(1, 7):
                    if l_[f + kk, j] <= sl: wy = sl; break
                    if h_[f + kk, j] >= tp: wy = tp; break
            if wy is None: wy = c_[f + 6, j]; kk = 6
            if not np.isfinite(wy): continue
            hyb.append(dict(sys="HYB", j=j, t1=f + 0.5, wyj=f + kk + 1.0, r1=(wy / lim - 1) * 100 - 0.0885, ce1=lim, w1=25.0,
                            t2=None, m1=(sl / lim - 1) * 100, pl1=t + 1, do1=t + 2, fill1=f, ost=o_))
        FN = {}
        for g in (((0.10,) if (L1M or SZYBKIE) else (0.12,)) if (SZYBKO or JEDEN) else (0.12, 0.10, 0.08)):
            FN[g] = W.nogi_fnl(S, kol, idx, 0.0075, g, 144)
            for e in FN[g]: e.update(pl1=e["t1"] - 4, do1=e["t1"] + 5 / 60, fill1=e["t1"], f5=True)
        wszystkie = [e for e in baza + hyb + sum(FN.values(), []) if e["t1"] >= od]
        print(f"\n=== ZESTAW {zb}: {len(kol)} monet, nog-kandydatow {len(wszystkie)} (DEV/SNP {len(baza)}, HYB {len(hyb)}, "
              f"FNL " + ", ".join(f"{g:.0%} {len(v)}" for g, v in FN.items()) + ")", flush=True)
        # --- swiece 1m i los kazdej nogi przy strefie 8%
        potrzeba = set()
        for e in wszystkie:
            for nr in ("1", "2"):
                if f"fill{nr}" in e:
                    for hh in (e[f"fill{nr}"] - 24, e[f"fill{nr}"], e[f"do{nr}"]):
                        potrzeba.add((kol[e["j"]], f"{pd.Timestamp(hms(max(hh, 0)), unit='ms'):%Y-%m-%d}"))
        print(f"  pobieram {len(potrzeba)} dni swiec 1m...", flush=True)
        with ThreadPoolExecutor(12) as ex: list(ex.map(ZS.pobierz, sorted(potrzeba)))
        for e in wszystkie:
            s = kol[e["j"]]; o_ = e.get("ost", 0.0075 if e.get("f5") else 0.01)
            e["los1"] = ZS.los_nogi(s, e["ce1"], o_, STREFA, hms(e["pl1"]), hms(e["fill1"]), hms(e["do1"]))
            e["los2"] = (ZS.los_nogi(s, e["ce2"], o_, STREFA, hms(e["pl2"]), hms(e["fill2"]), hms(e["do2"]))
                         if e.get("t2") is not None else None)
            e["r1f"] = e["r1"] - fund(e["j"], e["t1"], e["wyj"])
            if e.get("t2") is not None: e["r2f"] = e["r2"] - fund(e["j"], e["t2"], e["wyj"])
        def gotowe(P):
            out = []
            for e in P:
                if e.get("los1") is False or e["t1"] < od: continue
                e2 = dict(e, r1=e["r1f"])
                if e.get("t2") is not None:
                    if e.get("los2") is False: e2["t2"] = None
                    else: e2["r2"] = e["r2f"]
                out.append(e2)
            return out
        # --- kolejka na gieldzie: najblizszy zywy limit w godzinie (DEV 14%, SNP 2,0, FNL g pod cena z poprzedniej godziny)
        base_lim = np.zeros((n, len(kol)))
        for Zl, lf in ((Zd, lambda t, j: c_[t, j] * 0.86), (Z, lambda t, j: c_[t, j] - 2.0 * S["atr"][t, j])):
            for t, j, typ, anul in Zl:
                if t < od - 30: continue
                v = lf(t, j)
                if np.isfinite(v) and v > 0:
                    b = min(t + 25, anul, n); base_lim[t + 1:b, j] = np.maximum(base_lim[t + 1:b, j], v)
        for e in hyb:
            a = int(e["pl1"]); base_lim[a, e["j"]] = max(base_lim[a, e["j"]], e["ce1"])
        ref = np.vstack([np.full((1, len(kol)), np.nan), c_[:-1]])
        def kolejka(g):
            ml = np.fmax(base_lim, np.nan_to_num(ref * (1 - g), nan=0.0))
            with np.errstate(invalid="ignore", divide="ignore"):
                dist = np.where(ml > 0, l_ / ml - 1, np.inf)
            dist = np.where(np.isfinite(dist), dist, np.inf)
            R = {}
            for h in range(od, n):
                w = np.nonzero(dist[h] <= STREFA)[0]
                if len(w):
                    for rk, j in enumerate(w[np.argsort(dist[h, w])]): R[(h, int(j))] = rk
            return R
        a25 = max(int(idx.get_indexer([pd.Timestamp("2025-02-24")])[0]), od)
        b26 = int(idx.get_indexer([pd.Timestamp("2026-08-18")])[0])
        if REZIM:                                         # 19.10 "policz z hybryda z podzialem rezimowym"
            R = kolejka(0.12); slots, proc = 20, 5.0
            # strefa SAMYCH doktryn (bez limitow hybrydy): ile monet w godzinie jest w 8% nad limitem DEV/SNP/FNL
            bl_dok = np.zeros((n, len(kol)))
            for Zl, lf in ((Zd, lambda t, j: c_[t, j] * 0.86), (Z, lambda t, j: c_[t, j] - 2.0 * S["atr"][t, j])):
                for t, j, typ, anul in Zl:
                    if t < od - 30: continue
                    v = lf(t, j)
                    if np.isfinite(v) and v > 0:
                        b = min(t + 25, anul, n); bl_dok[t + 1:b, j] = np.maximum(bl_dok[t + 1:b, j], v)
            ml = np.fmax(bl_dok, np.nan_to_num(ref * (1 - 0.12), nan=0.0))
            with np.errstate(invalid="ignore", divide="ignore"):
                dd_ = np.where(ml > 0, l_ / ml - 1, np.inf)
            w_strefie = (np.where(np.isfinite(dd_), dd_, np.inf) <= STREFA).sum(axis=1)
            # rezim rynku w chwili DECYZJI (godzina przed postawieniem zlecenia), indeks = srednia ZWROTOW 98 monet
            with np.errstate(invalid="ignore", divide="ignore"):
                rr = np.nanmean(c_[1:] / c_[:-1] - 1, axis=1)
            I = np.concatenate([[1.0], np.cumprod(1 + np.nan_to_num(rr))])
            r24 = np.full(n, np.nan); r168 = np.full(n, np.nan)
            r24[24:] = I[24:] / I[:-24] - 1; r168[168:] = I[168:] / I[:-168] - 1
            REZ = ["panika", "spadek", "boki", "wzrost"]
            rez = np.where(r24 < -0.04, 0, np.where(r168 < -0.05, 1, np.where(r168 > 0.05, 3, 2)))
            rh = lambda pl: int(rez[min(max(int(np.floor(pl)) - 1, 0), n - 1)])
            udz_h = {k: (rez[a25:b26] == i).mean() for i, k in enumerate(REZ)}
            print("  rezimy (indeks 98 monet; panika = 24 h < -4%, spadek/wzrost = 7 dni < -5% / > +5%), udzial godzin 2025-02..2026-08: "
                  + ", ".join(f"{k} {v:.0%}" for k, v in udz_h.items()), flush=True)
            def baza_ok(e, czas, n_otw):
                h = int(np.floor(czas)); rk = R.get((h, e["j"]))
                if rk is None: rk = R.get((h - 1, e["j"]), 0)
                return rk < slots - n_otw
            def war(rezerwa=0, spokoj=False, tylko=None):
                def f(e, czas, n_otw):
                    if not baza_ok(e, czas, n_otw): return False
                    if e["sys"] != "HYB": return True
                    h = int(np.floor(czas)) - 1
                    if rezerwa and n_otw > slots - rezerwa: return False
                    if spokoj and w_strefie[max(h, 0)] > 0: return False
                    if tylko is not None and rh(e["pl1"]) not in tylko: return False
                    return True
                return f
            Pd, Ph = gotowe(baza + FN[0.12]), gotowe(baza + FN[0.12] + hyb)
            WAR = [("bez hybrydy", Pd, war()), ("z hybryda (DZIS)", Ph, war())]
            WAR += [(f"hybryda gdy wolnych >= {k}", Ph, war(rezerwa=k)) for k in (4, 6, 8, 10)]
            WAR += [("hybryda gdy doktryny poza strefa", Ph, war(spokoj=True)),
                    ("wolnych >= 8 + poza strefa", Ph, war(rezerwa=8, spokoj=True))]
            WAR += [(f"hybryda TYLKO: {REZ[i]}", Ph, war(tylko={i})) for i in range(4)]
            WAR += [("hybryda bez paniki", Ph, war(tylko={1, 2, 3})), ("hybryda: boki + wzrost", Ph, war(tylko={2, 3}))]
            pol = (a25 + b26) // 2; wyn = {}
            for nazwa, P_, dz in WAR:
                ss = ["DEV", "SNP", "FNL", "HYB"]
                w = z.graj(P_, S, idx, ss, 1000, proc, 1, False, a25, b26, max_poz=slots, hyb_blok=(30, 2), bezp=BZ, dozwol=dz)
                hv = [z.graj(P_, S, idx, ss, 1000, proc, 1, False, a, b, max_poz=slots, hyb_blok=(30, 2), bezp=BZ, dozwol=dz)["rok"]
                      for a, b in ((a25, pol), (pol, b26))]
                wyn[nazwa] = w
                dni = (idx[b26 - 1] - idx[a25]).days / 365.25
                print(f"\n  {nazwa:<34} | WR {w['tr']:5.1%} | TxPD {w['txpd']:4.2f} | PF {w['pf']:4.2f} | na rok {pln(w['rok']):>8} | "
                      f"spadek {w['dd_ch']:5.1f}% | polowy {pln(hv[0])} / {pln(hv[1])} | HYB {pln(w['udz'].get('HYB', 0) / dni)}/rok", flush=True)
                b0 = wyn.get("bez hybrydy")
                for i, k in enumerate(REZ):
                    th = [x for x in w["tx"] if x[1] == "HYB" and rh(x[0]) == i]
                    td = [x for x in w["tx"] if x[1] != "HYB" and rh(x[0]) == i]
                    dok = sum(x[2] for x in td)
                    d0 = sum(x[2] for x in b0["tx"] if rh(x[0]) == i) if b0 is not None else dok
                    hw = np.mean([x[2] > 0 for x in th]) if th else float("nan")
                    print(f"      {k:<7} ({udz_h[k]:4.0%} czasu) | HYB {len(th) / dni:5.0f} tx/rok WR {hw:5.1%} {pln(sum(x[2] for x in th) / dni):>7}/rok"
                          f" | doktryny {len(td) / dni:4.0f} tx/rok {pln(dok / dni):>7}/rok (wypchniete przez HYB: {pln((dok - d0) / dni):>6}/rok)", flush=True)
            continue
        if L1M or SZYBKIE:                                # 19.10 "puść te, co możesz bez danych, których nie mamy"
            R = kolejka(0.10 if 0.10 in FN else 0.12); slots, proc = 20, 5.0
            g_ = 0.10 if 0.10 in FN else 0.12
            def dz(e, czas, n_otw):
                h = int(np.floor(czas)); rk = R.get((h, e["j"]))
                if rk is None: rk = R.get((h - 1, e["j"]), 0)
                return rk < slots - n_otw
            def linia(nazwa, P_, ss, a, b):
                w = z.graj(P_, S, idx, ss, 1000, proc, 1, False, a, b, max_poz=slots, hyb_blok=(30, 2), bezp=BZ, dozwol=dz)
                ok = [z.graj(P_, S, idx, ss, 1000, proc, 1, False, aa, aa + 1080, max_poz=slots, hyb_blok=(30, 2), bezp=BZ,
                             dozwol=dz)["kon"] - 1000 for aa in range(a, b - 1080 + 1, 1080)]
                print(f"  {nazwa:<44} | WR {w['tr']:5.1%} | TxPD {w['txpd']:4.2f} | PF {w['pf']:4.2f} | na rok {pln(w['rok']):>8} | "
                      f"spadek {w['dd_ch']:5.1f}% | okna+ {sum(x > 0 for x in ok)}/{len(ok)}, najg. {pln(min(ok)) if ok else '-'} | "
                      + ", ".join(f"{k} {pln(v)}" for k, v in w["udz"].items()), flush=True)
                return w
            OKR = (("doktryny 2023-26", ["DEV", "SNP", "FNL"], baza + FN[g_], od, n),
                   ("ZBR+hybryda 2025-26", ["DEV", "SNP", "FNL", "HYB"], baza + FN[g_] + hyb, a25, b26))
            if L1M:
                N1 = pd.read_parquet(os.path.join(TU, "nogi_1m.parquet"))
                st = N1.groupby(["W", "d", "H"]).agg(n=("r", "size"), sr=("r", "mean"), los=("r_los", "mean"), suma=("r", "sum"))
                pol = pd.Timestamp("2024-11-15").value // 10 ** 6
                h1 = N1[N1.ms_wej < pol].groupby(["W", "d", "H"]).r.mean(); h2 = N1[N1.ms_wej >= pol].groupby(["W", "d", "H"]).r.mean()
                st = st.join(h1.rename("p1")).join(h2.rename("p2"))
                kand = st[(st.sr > st.los) & (st.p1 > 0) & (st.p2 > 0)].sort_values("suma", ascending=False).head(4)
                if SZYBKO and not len(kand): kand = st.sort_values("suma", ascending=False).head(2)   # proba dymna
                if os.environ.get("L1M_WAR"):             # 19.10: warianty na WR i TxPD zamiast sumy (np. "5:0.10:12,15:0.08:12")
                    kand = st.loc[[tuple(f(x) for f, x in zip((int, float, int), w.split(":"))) for w in os.environ["L1M_WAR"].split(",")]]
                print(f"\n  warianty 1m do portfela (srednia > losowej i obie polowy na plus, top 4 wg sumy): {len(kand)}", flush=True)
                print(kand.round(3).to_string(), flush=True)
                z.PRI["ONE"] = 6
                for okres, ss, P, a, b in OKR:
                    print(f"\n  --- {okres}, 20 x 5%, FNL {g_:.0%}", flush=True)
                    linia("bez 1m (DZIS)", gotowe(P), ss, a, b)
                    for (W_, d_, H_), _ in kand.iterrows():
                        g = N1[(N1.W == W_) & (N1.d == d_) & (N1.H == H_)]
                        M = []
                        for s_, mw, mx, lim_, r_, m1_ in zip(g.sym, g.ms_wej, g.ms_wyj, g.lim, g.r, g.m1):
                            j = kol.index(s_) if s_ in kol else None
                            if j is None: continue
                            t1 = (mw - t0) / MS_H; wy = (mx - t0) / MS_H
                            if t1 < od or wy >= n: continue
                            M.append(dict(sys="ONE", j=j, t1=t1, wyj=wy, r1=r_ - fund(j, t1, wy), m1=m1_, w1=50.0, t2=None, ce1=lim_,
                                          pl1=t1 - W_ / 60, fill1=int(np.floor(t1)), do1=t1))
                        linia(f"+ 1m {d_:.0%} / {W_} min / {H_} h ({len(M)} nog)", gotowe(P) + M, ss + ["ONE"], a, b)
                        linia(f"  sam 1m {d_:.0%} / {W_} min / {H_} h", M, ["ONE"], a, b)
            if SZYBKIE:                                   # koncept czasu wypelnienia: wieksza stawka dla wypelnien <= 1 h od postawienia
                def ttf(e):
                    if e["sys"] in ("DEV", "SNP"): return e["t1"] - (e["t0"] + 1)
                    if e["sys"] == "FNL": return e["t1"] - e["tz"]
                    return None
                for okres, ss, P, a, b in OKR:
                    Pg = gotowe(P)
                    szyb = [i for i, e in enumerate(Pg) if (ttf(e) is not None and ttf(e) <= 1.0)]
                    ile = {s_: sum(Pg[i]["sys"] == s_ for i in szyb) for s_ in ("DEV", "SNP", "FNL")}
                    print(f"\n  --- {okres}, 20 x 5%, FNL {g_:.0%}: wypelnien <= 1 h od postawienia " + ", ".join(f"{k} {v}" for k, v in ile.items())
                          + f" z {sum(e['sys'] != 'HYB' for e in Pg)}", flush=True)
                    linia("stawka rowna (DZIS)", Pg, ss, a, b)
                    for k_ in (2.0, 3.0):
                        def pow_(idx_):
                            Q = [dict(e) for e in Pg]
                            for i in idx_:
                                Q[i]["w1"] *= k_
                                if Q[i].get("t2") is not None: Q[i]["w2"] *= k_
                            return Q
                        linia(f"szybkie x{k_:.0f}", pow_(szyb), ss, a, b)
                        los = []
                        for proba in range(10):
                            wyb = []
                            for s_ in ile:
                                pula = [i for i, e in enumerate(Pg) if e["sys"] == s_]
                                wyb += list(np.random.default_rng(proba).choice(pula, size=min(ile[s_], len(pula)), replace=False))
                            los.append(z.graj(pow_(wyb), S, idx, ss, 1000, proc, 1, False, a, b, max_poz=slots, hyb_blok=(30, 2), bezp=BZ,
                                              dozwol=dz))
                        print(f"  {'  LOSOWE x' + format(k_, '.0f') + ' (10 losowan, ta sama liczba)':<44} | na rok sr. "
                              f"{pln(np.mean([w['rok'] for w in los])):>8}, najl. {pln(max(w['rok'] for w in los))} | spadek sr. "
                              f"{np.mean([w['dd_ch'] for w in los]):5.1f}%", flush=True)
            continue
        if os.environ.get("KWOTY") == "1":                # 19.10 "starajmy sie dzielic sloty na instancje"
            R = kolejka(0.12); slots, proc = 20, 5.0
            def dozwol(e, czas, n_otw, R=R, slots=slots):
                h = int(np.floor(czas)); rk = R.get((h, e["j"]))
                if rk is None: rk = R.get((h - 1, e["j"]), 0)
                return rk < slots - n_otw
            WAR = [("bez podzialu", None, False, None, False),
                   ("rowno 7/6/7 (+0 hyb)  | 5/5/5/5", {"DEV": 7, "SNP": 6, "FNL": 7}, False, {"DEV": 5, "SNP": 5, "FNL": 5, "HYB": 5}, False),
                   ("wg TxPD 8/4/8 | 7/3/7/3", {"DEV": 8, "SNP": 4, "FNL": 8}, False, {"DEV": 7, "SNP": 3, "FNL": 7, "HYB": 3}, False),
                   ("min. 4 na zrodlo, reszta wolna", {"DEV": 4, "SNP": 4, "FNL": 4}, False, {"DEV": 4, "SNP": 4, "FNL": 4, "HYB": 4}, False),
                   ("TWARDO rowno 7/6/7 | 5/5/5/5", {"DEV": 7, "SNP": 6, "FNL": 7}, True, {"DEV": 5, "SNP": 5, "FNL": 5, "HYB": 5}, True),
                   ("TWARDO wg TxPD 8/4/8 | 7/3/7/3", {"DEV": 8, "SNP": 4, "FNL": 8}, True, {"DEV": 7, "SNP": 3, "FNL": 7, "HYB": 3}, True)]
            for nazwa, k1, t1, k2, t2 in WAR:
                for okres, ss, P, a, b, kw, tw in (("doktryny 2023-26", ["DEV", "SNP", "FNL"], baza + FN[0.12], od, n, k1, t1),
                                                    ("ZBR+hybryda 2025-26", ["DEV", "SNP", "FNL", "HYB"], baza + FN[0.12] + hyb, a25, b26, k2, t2)):
                    Pg = gotowe(P)
                    w = z.graj(Pg, S, idx, ss, 1000, proc, 1, False, a, b, max_poz=slots, hyb_blok=(30, 2), bezp=BZ, dozwol=dozwol,
                               kwoty=kw, kwoty_twarde=tw)
                    ok = [z.graj(Pg, S, idx, ss, 1000, proc, 1, False, aa, aa + 1080, max_poz=slots, hyb_blok=(30, 2), bezp=BZ,
                                 dozwol=dozwol, kwoty=kw, kwoty_twarde=tw)["kon"] - 1000 for aa in range(a, b - 1080 + 1, 1080)]
                    print(f"  [{zb}] {okres:<20} {nazwa:<34} | WR {w['tr']:5.1%} | TxPD {w['txpd']:4.2f} | PF {w['pf']:4.2f} | na rok "
                          f"{pln(w['rok']):>8} | spadek {w['dd_ch']:5.1f}% | okna+ {sum(x > 0 for x in ok)}/{len(ok)}, najg. {pln(min(ok))} | "
                          + ", ".join(f"{k} {pln(v)}" for k, v in w["udz"].items()), flush=True)
            continue
        for g, Pf in FN.items():
            R = kolejka(g)
            for slots, proc in ((10, 10.0), (14, 7.0), (20, 5.0)):
                def dozwol(e, czas, n_otw, R=R, slots=slots):
                    h = int(np.floor(czas)); rk = R.get((h, e["j"]))
                    if rk is None: rk = R.get((h - 1, e["j"]), 0)
                    return rk < slots - n_otw
                for okres, ss, P, a, b in (("doktryny 2023-26", ["DEV", "SNP", "FNL"], baza + Pf, od, n),
                                           ("ZBR+hybryda 2025-26", ["DEV", "SNP", "FNL", "HYB"], baza + Pf + hyb, a25, b26)):
                    Pg = gotowe(P)
                    w = z.graj(Pg, S, idx, ss, 1000, proc, 1, False, a, b, max_poz=slots, hyb_blok=(30, 2), bezp=BZ, dozwol=dozwol)
                    ok = [z.graj(Pg, S, idx, ss, 1000, proc, 1, False, aa, aa + 1080, max_poz=slots, hyb_blok=(30, 2), bezp=BZ,
                                 dozwol=dozwol)["kon"] - 1000 for aa in range(a, b - 1080 + 1, 1080)]
                    dzis = (zb == "98" and g == 0.12 and slots == 10)
                    print(f"  [{zb}] {okres:<20} FNL {g:.0%} | {slots:>2} x {proc:>4.1f}% | WR {w['tr']:5.1%} | TxPD {w['txpd']:4.2f} | "
                          f"PF {w['pf']:4.2f} | na rok {pln(w['rok']):>8} | spadek {w['dd_ch']:5.1f}% | okna+ {sum(x > 0 for x in ok)}/{len(ok)}, "
                          f"najg. {pln(min(ok)) if ok else '—'}" + ("   <- DZIS" if dzis else ""), flush=True)


if __name__ == "__main__":
    main()
