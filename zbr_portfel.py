#!/usr/bin/env python3
"""ZBR — JEDNO SALDO, WSZYSTKIE WEJSCIA POZOSTALYCH INSTANCJI (2026-10-18, "zeby ZBR gral wszystkie pozycje pozostalych
instancji ... szukamy ustawien salda, wielkosci pozycji i ew. lewara").

98 granych monet, 2023-01..2026-10, model A (dolek 0,05% pod limitem) i C (1% pod limitem; FNL 0,75%).
Wejscia (bez portfela, kazda instancja wg wlasnych regul; portfel dopiero wspolny):
  SNP  F+S, prog rangi 0,4, K=3/godz., 2,0 + 3,0 rozstepu, 50 + 100, 24 h
  DOC  te same zlecenia, 16% + 24% ceny, 50 + 100, 24 h
  DEV  te same + siatka (ranga >= 0,70, 25 + 50), 16% + 24%, 48 h
  EPV  prog rangi 0,8, 2,0 + 3,0 rozstepu, 100 + 200, 24 h
  FNL  12% pod zamknieciem swiecy 5m, wazne 4 h, 50, 12 h
WSPOLNY PORTFEL: jedna pozycja na monete (pierwsza wypelniona; remis -> kolejnosc DEV, DOC, SNP, EPV, FNL), dokladka
(noga 2) dolacza do pozycji tej samej instancji. Stawki instancji skalowane wspolnym mnoznikiem: "stawka X%" = noga 1
zwyklej instancji to X% salda startowego (EPV x2, siatka x0,5 — proporcje zachowane). Pulap zaangazowania = min(saldo, saldo startowe) x DZWIGNIA
(przy stawce rosnacej: saldo x DZWIGNIA). Dzwignia > 1: margines izolowany na pozycje, LIKWIDACJA gdy dolek po wejsciu <= wejscie x
(1 - 1/L + 0,5%) -> strata calego marginesu nogi. Wariant "rosnie": mnoznik stawki = saldo (co 50 USDT) / saldo startowe.
Kolejnosc w godzinie: doktryna w polowie godziny wypelnienia, FNL z dokladnoscia do 5 min (przyblizenie — instancje
licza minutowo, wiec wyniki pojedynczych instancji wyjda troche inne niz w metryce; to sprawdzian narzedzia).
Miary: wynik/rok, % rocznie, spadek ZREALIZOWANY i CHWILOWY (wycena otwartych pozycji co godzine po zamknieciu), 10
najgorszych dni, likwidacje, lata, udzial instancji.
Uzycie: nice python3 zbr_portfel.py
"""
import heapq, os, sys
import numpy as np, pandas as pd
os.environ.setdefault("TYLKO_P5", "1")
sys.path.insert(0, os.path.dirname(__file__))
import co_dalej_procenty as cd
import mala_skala_5m as m5

KOSZT = 0.0885
HMS = 3_600_000
KOL = ["DEV", "DOC", "SNP", "EPV", "FNL"]
PRI = {s: i for i, s in enumerate(KOL + ["HYB"])}   # HYB = longi hybrydy LAB/LIV (zbr_hybryda.py)


def nogi_doktryny(S, Z, tryb, d, H, ost, sys_, st1, st2, st_dod):
    """lista pozycji-kandydatow: dict(sys, j, t1, t2 (czas nogi 2 albo None), wyj, r1, r2, m1, m2 (min dolek po nodze, % od wejscia), w1, w2)"""
    c, l, atr = S["c"], S["l"], S["atr"]; n = c.shape[0]; out = []
    for t, j, typ, anul in Z:
        if t >= n - 24 - H - 2 or not np.isfinite(c[t, j]): continue
        if tryb == "atr":
            if not (np.isfinite(atr[t, j]) and atr[t, j] > 0): continue
            l1, l2 = c[t, j] - 2.0 * atr[t, j], c[t, j] - 3.0 * atr[t, j]
        else:
            l1, l2 = c[t, j] * (1 - d), c[t, j] * (1 - 1.5 * d)
        if not l1 > 0: continue
        kon = min(24, anul - 1 - t)
        tw1 = next((t + k for k in range(1, kon + 1) if l[t + k, j] <= l1 * (1 - ost)), 0)
        if not tw1: continue
        tw2 = next((t + k for k in range(tw1 - t, kon + 1) if l2 > 0 and l[t + k, j] <= l2 * (1 - ost)), 0)
        ex = tw1 + H
        r1 = (c[ex, j] / l1 - 1) * 100 - KOSZT
        if not np.isfinite(r1): continue
        lo = l[tw1 + 1:ex + 1, j]; lo = lo[np.isfinite(lo)]
        m1 = (min(lo.min() if len(lo) else l1, l1 * (1 - ost)) / l1 - 1) * 100
        w1, w2 = (st_dod if typ == 0 else (st1, st2))
        e = dict(sys=sys_, j=j, t1=tw1 + 0.5, wyj=ex + 1.0, r1=r1, m1=m1, w1=w1, t2=None, ce1=l1)
        if tw2 and tw2 < ex:
            lo2 = l[tw2 + 1:ex + 1, j]; lo2 = lo2[np.isfinite(lo2)]
            e.update(t2=tw2 + 0.5 + (0.01 if tw2 == tw1 else 0), r2=(c[ex, j] / l2 - 1) * 100 - KOSZT, w2=w2, ce2=l2,
                     m2=(min(lo2.min() if len(lo2) else l2, l2 * (1 - ost)) / l2 - 1) * 100)
        out.append(e)
    return out


def nogi_fnl(S, kol, idx, ost):
    t0 = idx[0].value // 10 ** 6; out = []; n = S["c"].shape[0]
    for j, s in enumerate(kol):
        if not os.path.exists(f"{m5.SP}/m5/{s}.parquet"): continue
        r = m5.wczytaj(s)
        if r is None: continue
        b0, lo, cl = r; N = len(cl); t = 0
        while t < N - 48 - 1:
            c0 = cl[t]
            if not np.isfinite(c0): t += 1; continue
            lim = c0 * 0.88; okno = lo[t + 1:t + 49] <= lim * (1 - ost); k = int(np.argmax(okno))
            if not okno[k]: t += 48; continue
            tf = t + 1 + k; ex = min(tf + 144, N - 1)
            r_ = (cl[ex] / lim - 1) * 100 - KOSZT; po = lo[tf + 1:ex + 1]; po = po[np.isfinite(po)]
            tfh = ((b0 + tf) * m5.B - t0) / HMS; exh = ((b0 + ex + 1) * m5.B - t0) / HMS
            if np.isfinite(r_) and 0 <= tfh and exh < n:
                out.append(dict(sys="FNL", j=j, t1=tfh, wyj=exh, r1=r_, w1=50.0, t2=None, ce1=lim,
                                m1=(min(po.min() if len(po) else lim, lim * (1 - ost)) / lim - 1) * 100))
            t = ex
    return out


def _kontrakty(w, cv):
    if not np.isfinite(cv) or cv <= 0: return w          # moneta bez kontraktu na Gate dzis (wycofana) — bez zaokraglenia
    return round(w / cv) * cv


def graj(P, S, idx, systemy, saldo0, proc, L, rosnie, od=320, do_=None, max_poz=None, hyb_blok=None, skala=1.0, bezp=None, dozwol=None, kwoty=None, kwoty_twarde=False, pulap_saldo=False, rezerwa_dok=0.0, kontrakt=None, mnoz_t=None, odrz=None, wolne=None, pulap_mn=1.0, obok=None, ekstra=None, slad=None, przerwa=None, krok=50, zew=None, rezerwa_gdy=None, strefa=None):
    """kwoty (19.10, "dzielic sloty na instancje"): {zrodlo: zarezerwowane miejsca}. Miekkie: zrodlo zawsze moze zajac
    swoje zarezerwowane miejsce, a wolne ponad sumy rezerwacji bierze kto pierwszy. Twarde: najwyzej swoja kwota."""
    """bezp (19.10, bezpieczniki): dict, wszystkie klucze opcjonalne, kwoty jako ulamek salda STARTOWEGO:
      po_stracie=x   stawka x (np. 0,1) po stracie, do pierwszej wygranej albo polnocy UTC (jak risk.py)
      dzienny=f      zrealizowana strata dnia <= -f -> zero nowych wejsc do polnocy UTC
      seria=n, seria_h=h  n strat pod rzad -> pauza h godzin (h=None: do polnocy UTC, jak risk.py)
      dd=[(p, m), ...]    spadek salda zrealizowanego od szczytu >= p -> stawka x m (najglebszy prog wygrywa)
      tydz=f, tydz_h=h    strata z ostatnich 7 dni <= -f -> pauza h godzin"""
    """max_poz = limit pozycji naraz (ZBR live 10); hyb_blok = (prog USDT na 1000 salda startowego, x odrobienia) —
    blokada wejsc HYB po stracie od szczytu, zdjeta gdy doktryny od blokady zarobia x razy tyle (19.10, jak w ZBR);
    skala = jaka czesc przyrostu salda przechodzi na stawke przy rosnie=True (1 = cala, 0,5 = polowa)."""
    """kontrakt (20.10, "mapa od salda 300-2000"): tablica USDT kontraktu Gate na jednostke ceny per moneta (mnoznik / prefiks 1000);
    noga = zaokraglona do pelnych kontraktow (najblizej), 0 kontraktow -> noga pominieta (za mala jak na minimum gieldy); brak mnoznika -> bez zaokraglenia."""
    """mnoz_t (21.10, "sam sie umial ustawiac"): funkcja (noga, czas) -> mnoznik stawki nogi 1 i 2 (0 = noga pominieta)."""
    """odrz (22.10, "jak czesto limit miejsc ograniczal wejscia"): lista, do ktorej trafia kazda odrzucona noga jako
    (czas, i, noga, powod, w) — powod: moneta / miejsca / pulap / bezp (pauza) / hyb_blok / dozwol / wolne / mnoz0.
    wolne (22.10, ZBR Priority): funkcja (noga, czas, otwartych, wolne_usdt) -> False = odrzuc nowa noge 1.
    pulap_mn: mnoznik pulapu (np. 100 = bez ograniczenia pieniedzy, do pomiaru utraconych wejsc)."""
    """obok (22.10, "SNP przed DEV na tej samej monecie"): zbior zrodel, ktore moga otworzyc pozycje na monecie zajetej przez INNE
    zrodlo (i odwrotnie) — wciaz najwyzej jedna pozycja danego zrodla na monete.
    ekstra (22.10, "wiecej miejsc tylko w krachu, za mniejsza stawke"): dict(E, m, usd, war=None) — gdy brak miejsca (max_poz) albo
    pieniedzy (pulap), noga 1 moze wejsc jako jedna z E dodatkowych pozycji ze stawka x m (dokladka tez x m), pulap dla niej
    podniesiony o usd; war(noga, czas) -> False = bez dodatkowych miejsc w tej chwili.
    slad (22.10, "czy dodatkowe miejsca wychodza ponad saldo"): lista, dopisywane (czas, zaangazowanie, saldo zrealizowane) po kazdym
    otwarciu, dokladce i zamknieciu.
    przerwa (22.10, DeepSeek "cooldown"): godziny po zamknieciu pozycji na monecie, w ktorych nie wchodzimy na nia ponownie."""
    """krok (24.10, "co 100$ zwiekszaj ekspozycje"): przy rosnie=True stawka rosnie skokowo co krok USDT salda (domyslnie 50 jak dotad).
    zew (24.10, jedno saldo z kilkoma koszykami): funkcja czas -> zrealizowany wynik USDT POZOSTALYCH koszykow tego samego konta;
    dodawany do salda przy liczeniu stawki (rosnie) i pulapu, zeby koszyk skalowal sie od salda calego konta."""
    """strefa (10.11, zbr_rezerwacja.py: "zlecenia stojace na gieldzie rezerwuja budzet"): obiekt sledzacy zlecenia limit zrodel.
    strefa.do(czas, wolne_usdt, mnoznik_stawki, zaj_monety, pozycji, pozycji_dodatkowych, hybryda_zablokowana) — wolany przed kazdym
    zamknieciem i kazdym zdarzeniem; strefa.noga(noga, czas, w, wolne_usdt) -> (ok, ek albo None, zarezerwowane USDT, stojacych
    zwyklych, stojacych dodatkowych): ok False = noga odrzucona (powod "strefa"); rezerwacje licza sie do pulapu i miejsc. None = jak dotad."""
    """wspolny portfel; proc = stawka nogi 1 zwyklej instancji w % salda startowego; od/do_ = okno w godzinach (wejscia w oknie)"""
    do_ = do_ or S["c"].shape[0]
    mn0 = proc / 100 * saldo0 / 50.0
    ev = []
    for i, e in enumerate(P):
        if e["sys"] not in systemy or not od <= e["t1"] < do_: continue
        pr = PRI[e["sys"]]
        ev.append((e["t1"], pr, 0, i))
        if e["t2"] is not None: ev.append((e["t2"], pr, 1, i))
    ev.sort()
    # PULAP: stala stawka -> jak w instancjach, pulap = saldo STARTOWE x L (nizej, gdy saldo spadnie);
    # rosnaca -> pulap = biezace saldo x L (rosnie razem ze stawka). Wersja 1 miala pulap rosnacy zawsze = zawyzone o 60-90%.
    # pulap_saldo (20.10, "saldo 500 i co 50 albo do slotu albo dokladki"): stala jednostka (stawka sie NIE skaluje), a pulap =
    # biezace saldo zrealizowane x L — przybywa / ubywa jednostek razem z saldem; pozycje i dokladki biora z jednej puli.
    pulap = (lambda s_: max(s_, 0) * L * pulap_mn) if (rosnie or pulap_saldo) else (lambda s_: min(s_, saldo0) * L * pulap_mn)
    _o = (lambda *a: odrz.append(a)) if odrz is not None else (lambda *a: None)
    ek_n = [0]; ost_wyj = {}
    otw = {}; zaj_monety = {}; real = 0.0; zaang = 0.0; zamk = []; poz = []; wyj = []; likw = 0
    hb = dict(hyb=0.0, szczyt=0.0, dok=0.0, blok=None, blokad=0, odrzut=0)
    bz = dict(dzien=-1, dpnl=0.0, seria=0, pauza_do=-1.0, szczyt=saldo0, ost7=[], odrzut=0, pauz=0)

    def _st(t_):
        s_ = saldo0 + real + (zew(t_) if zew else 0.0)
        m_ = mn0 * ((1 + skala * (np.floor(max(s_, 0) / krok) * krok / saldo0 - 1)) if rosnie else 1.0)
        if bezp:
            sp_ = 1 - (saldo0 + real) / bz["szczyt"]
            for p_, x_ in sorted(bezp.get("dd", []), reverse=True):
                if sp_ >= p_: m_ *= x_; break
        strefa.do(t_, pulap(s_) * (1 - rezerwa_dok) - zaang, m_, zaj_monety, len(otw), ek_n[0], hb["blok"] is not None)

    for czas, pr, noga, i in ev:
        while wyj and wyj[0][0] <= czas:
            if strefa is not None: _st(wyj[0][0])
            _, k = heapq.heappop(wyj); v = otw.pop(k); real += v["pnl"]; zaang -= v["w"]; zaj_monety.pop(v["kl"], None); ek_n[0] -= v.get("ek", 0)
            zamk.append((v["wyj"], v["pnl"], v["sys"])); poz.append(v)
            if slad is not None: slad.append((v["wyj"], zaang, saldo0 + real))
            if przerwa: ost_wyj[v["j"]] = max(ost_wyj.get(v["j"], -1e9), v["wyj"])
            if bezp:
                d_ = int(v["wyj"] // 24)
                if d_ != bz["dzien"]:
                    bz["dzien"] = d_; bz["dpnl"] = 0.0; bz["seria"] = 0 if bezp.get("seria_h") is None else bz["seria"]
                    bz["sd"] = saldo0 + real - v["pnl"] + (zew(v["wyj"]) if zew else 0.0)   # saldo z poczatku doby (jak ZBR live)
                bz["dpnl"] += v["pnl"]; bz["seria"] = bz["seria"] + 1 if v["pnl"] < 0 else 0
                bz["szczyt"] = max(bz["szczyt"], saldo0 + real)
                bz["ost7"].append((v["wyj"], v["pnl"])); bz["ost7"] = [x for x in bz["ost7"] if x[0] > v["wyj"] - 168]
                # rosnie=True (24.10): prog od salda z poczatku doby jak w ZBR live; stala stawka zostaje od salda startowego (stare wyniki)
                if bezp.get("dzienny") and bz["dpnl"] <= -bezp["dzienny"] * (bz.get("sd", saldo0) if rosnie else saldo0):
                    bz["pauza_do"] = max(bz["pauza_do"], (d_ + 1) * 24.0)
                if bezp.get("seria") and bz["seria"] >= bezp["seria"]:
                    h_ = bezp.get("seria_h"); nowa = (d_ + 1) * 24.0 if h_ is None else v["wyj"] + h_
                    if nowa > bz["pauza_do"]: bz["pauza_do"] = nowa; bz["pauz"] += 1
                    if h_ is not None: bz["seria"] = 0
                if bezp.get("tydz") and sum(x[1] for x in bz["ost7"]) <= -bezp["tydz"] * saldo0:
                    nowa = v["wyj"] + bezp.get("tydz_h", 24)
                    if nowa > bz["pauza_do"]: bz["pauza_do"] = nowa; bz["pauz"] += 1
            if hyb_blok:
                if v["sys"] == "HYB":
                    hb["hyb"] += v["pnl"]; hb["szczyt"] = max(hb["szczyt"], hb["hyb"])
                    st_ = hb["szczyt"] - hb["hyb"]
                    if hb["blok"] is None and st_ >= hyb_blok[0] * saldo0 / 1000:
                        hb["blok"] = (hb["dok"], hyb_blok[1] * st_); hb["blokad"] += 1
                else:
                    hb["dok"] += v["pnl"]
                    if hb["blok"] and hb["dok"] - hb["blok"][0] >= hb["blok"][1]:
                        hb["blok"] = None; hb["szczyt"] = hb["hyb"]
        if strefa is not None: _st(czas)
        e = P[i]
        saldo = saldo0 + real + (zew(czas) if zew else 0.0)
        mn = mn0 * ((1 + skala * (np.floor(max(saldo, 0) / krok) * krok / saldo0 - 1)) if rosnie else 1.0)
        prog_lik = -(100.0 / L - 0.5)
        if bezp:
            if int(czas // 24) != bz["dzien"] and bezp.get("seria_h") is None:
                bz["seria"] = 0                     # reset dobowy licznika (risk.py), takze bez zamkniec tego dnia
            if noga == 0 and czas < bz["pauza_do"]:
                bz["odrzut"] += 1; _o(czas, i, 0, "bezp", 0.0); continue
            if bezp.get("po_stracie") and bz["seria"] > 0 and int(czas // 24) == bz["dzien"]:
                mn *= bezp["po_stracie"]
            spad = 1 - (saldo0 + real) / bz["szczyt"]
            for p_, m_ in sorted(bezp.get("dd", []), reverse=True):
                if spad >= p_: mn *= m_; break
        if noga == 0:
            kl = (e["j"], e["sys"]) if obok and e["sys"] in obok else e["j"]
            if kl in zaj_monety: _o(czas, i, 0, "moneta", 0.0); continue
            if przerwa and czas - ost_wyj.get(e["j"], -1e9) < przerwa: _o(czas, i, 0, "przerwa", 0.0); continue
            st_ek, st_usd, st_n, st_ne = None, 0.0, 0, 0
            if strefa is not None:
                ok_, st_ek, st_usd, st_n, st_ne = strefa.noga(e, czas, e["w1"] * mn * (mnoz_t(e, czas) if mnoz_t is not None else 1.0),
                                                              pulap(saldo) * (1 - rezerwa_dok) - zaang)
                if not ok_: _o(czas, i, 0, "strefa", 0.0); continue
            ek_mozna = bool(ekstra) and ek_n[0] + st_ne < ekstra["E"] and (ekstra.get("war") is None or ekstra["war"](e, czas))
            jest_ek = bool(st_ek) and ek_mozna
            if not jest_ek and max_poz and len(otw) + st_n >= max_poz:
                if not ek_mozna: _o(czas, i, 0, "miejsca", 0.0); continue
                jest_ek = True
            if kwoty:
                ile = {}
                for v_ in otw.values(): ile[v_["sys"]] = ile.get(v_["sys"], 0) + 1
                wl = ile.get(e["sys"], 0); r_ = kwoty.get(e["sys"], 0)
                if kwoty_twarde:
                    if wl >= r_: continue
                else:
                    wolne_ogolne = max_poz - sum(max(ile.get(k_, 0), kwoty.get(k_, 0)) for k_ in set(ile) | set(kwoty))
                    if not (wl < r_ or wolne_ogolne > 0): continue
            if dozwol is not None and not dozwol(e, czas, len(otw)): _o(czas, i, 0, "dozwol", 0.0); continue
            if e["sys"] == "HYB" and hb["blok"] is not None: hb["odrzut"] += 1; _o(czas, i, 0, "hyb_blok", 0.0); continue
            if wolne is not None and not wolne(e, czas, len(otw), pulap(saldo) - zaang): _o(czas, i, 0, "wolne", 0.0); continue
            w = e["w1"] * mn
            if mnoz_t is not None: w *= mnoz_t(e, czas)
            if kontrakt is not None:
                w0 = w; w = _kontrakty(w, kontrakt[e["j"]] * e["ce1"])
                if w <= 0 and w0 > 0: hb["kmin"] = hb.get("kmin", 0) + 1
            # rezerwa_dok (20.10): ulamek pulapu trzymany WYLACZNIE na dokladki — pierwsze nogi wchodza do (1 - rezerwa) x pulap
            if w <= 0: _o(czas, i, 0, "mnoz0", 0.0); continue
            rez = 0.0 if (rezerwa_gdy is not None and rezerwa_gdy(e, czas)) else rezerwa_dok   # 26.10 zapas na krach: kto moze siegnac po rezerwe
            if not jest_ek and ek_mozna and zaang + st_usd + w > pulap(saldo) * (1 - rez) + 1e-9: jest_ek = True
            if jest_ek: w *= ekstra["m"]
            if zaang + st_usd + w > pulap(saldo) * (1 - rez) + (ekstra["usd"] if jest_ek else 0.0) + 1e-9: _o(czas, i, 0, "pulap", w); continue
            lik = L > 1 and e["m1"] <= prog_lik
            pnl = (-w / L - w * KOSZT / 100) if lik else e["r1"] / 100 * w
            likw += lik
            otw[i] = dict(j=e["j"], sys=e["sys"], w=w, pnl=pnl, wyj=e["wyj"], t1=e["t1"], pl=e.get("pl1", e["t1"]), nogi=[(e["t1"], e["ce1"], w, lik)])
            otw[i].update(kl=kl, ek=int(jest_ek), mek=ekstra["m"] if jest_ek else 1.0); ek_n[0] += int(jest_ek)
            zaj_monety[kl] = i; zaang += w; heapq.heappush(wyj, (e["wyj"], i))
            if slad is not None: slad.append((czas, zaang, saldo0 + real))
        else:
            v = otw.get(i)
            if v is None: continue
            w = e["w2"] * mn * v.get("mek", 1.0)
            if mnoz_t is not None:
                w *= mnoz_t(e, czas)
                if w <= 0: continue
            if kontrakt is not None:
                w = _kontrakty(w, kontrakt[e["j"]] * e["ce2"])
                if w <= 0: hb["kmin2"] = hb.get("kmin2", 0) + 1; continue
            if zaang + w > pulap(saldo) + (ekstra["usd"] if v.get("ek") else 0.0) + 1e-9: _o(czas, i, 1, "pulap", w); continue
            lik = L > 1 and e["m2"] <= prog_lik
            v["pnl"] += (-w / L - w * KOSZT / 100) if lik else e["r2"] / 100 * w
            likw += lik; v["w"] += w; zaang += w; v["nogi"].append((e["t2"], e["ce2"], w, lik))
            if slad is not None: slad.append((czas, zaang, saldo0 + real))
    while wyj:
        _, k = heapq.heappop(wyj); v = otw.pop(k); real += v["pnl"]; zamk.append((v["wyj"], v["pnl"], v["sys"])); poz.append(v)
    zamk.sort()
    a = np.array([z[1] for z in zamk]); tz = np.array([z[0] for z in zamk]); sy = np.array([z[2] for z in zamk])
    if not len(a):                                   # okno bez zadnej transakcji (WFV, 19.10)
        return dict(rok=0.0, cagr=0.0, kon=float(saldo0), txpd=0.0, tr=0.0, pf=0.0, dd_r=0.0, dd_ch=0.0, g10=0.0, likw=0,
                    lata=pd.Series(dtype=float), udz={s: 0.0 for s in systemy}, hb=hb, bz=bz, tx=[])
    n = S["c"].shape[0]; c = S["c"]
    # krzywa godzinowa: zrealizowane + wycena otwartych po zamknieciu godziny
    rz = np.zeros(n + 2); np.add.at(rz, np.minimum(np.ceil(tz).astype(int), n + 1), a); rz = np.cumsum(rz)[:n]
    nz = np.zeros(n)
    for v in poz:
        h0, h1 = int(np.ceil(v["t1"])), int(np.floor(v["wyj"])) - 1
        if h1 < h0: continue
        cc = c[h0:h1 + 1, v["j"]]
        for (tn, ce, w, lik) in v["nogi"]:
            if lik: continue
            hh = max(h0, int(np.ceil(tn)))
            if hh > h1: continue
            nz[hh:h1 + 1] += np.nan_to_num(w * (c[hh:h1 + 1, v["j"]] / ce - 1))
    kap_h = saldo0 + rz + nz
    kap_h = kap_h[od:do_]
    dd_ch = ((kap_h / np.maximum.accumulate(kap_h)) - 1).min() * 100
    kap_r = saldo0 + np.cumsum(a); szc = np.maximum.accumulate(np.concatenate([[saldo0], kap_r]))[1:]
    dni = (idx[do_ - 1] - idx[od]).days
    dz = pd.Series(a, index=idx[np.minimum(tz.astype(int), n - 1)].normalize()).groupby(level=0).sum()
    lata = pd.Series(a, index=idx[np.minimum(tz.astype(int), n - 1)].year).groupby(level=0).sum()
    udz = {s: a[sy == s].sum() for s in systemy}
    kon = saldo0 + a.sum()
    return dict(rok=a.sum() / dni * 365.25, cagr=((kon / saldo0) ** (365.25 / dni) - 1) * 100 if kon > 0 else -100,
                kon=kon, txpd=len(a) / dni, tr=(a > 0).mean(), pf=a[a > 0].sum() / max(1e-9, -a[a < 0].sum()),
                dd_r=((kap_r - szc) / szc).min() * 100, dd_ch=dd_ch, g10=dz.sort_values().iloc[:10].sum(), likw=likw,
                lata=lata, udz=udz, hb=hb, bz=bz, tx=[(v["pl"], v["sys"], v["pnl"]) for v in poz], otwarte=nz)


def opis(w, saldo0):
    return (f"na rok {w['rok']:+7.0f} ({w['cagr']:+5.0f}%/rok, koniec {w['kon']:8.0f}), wejsc/d {w['txpd']:4.2f}, traf. {w['tr']:5.1%}, "
            f"PF {w['pf']:4.2f}, spadek zreal. {w['dd_r']:5.1f}% / chwilowy {w['dd_ch']:5.1f}%, 10 najg. dni {w['g10']:+6.0f}, "
            f"likw. {w['likw']}, lata {' / '.join(f'{v:+.0f}' for v in w['lata'].values)}")


def main():
    D, S, kol, idx = cd.wczytaj("98"); n = S["c"].shape[0]; K3 = np.full(n, 3)
    print(f"=== ZBR: 98 monet, {idx[320]:%Y-%m-%d}..{idx[-1]:%Y-%m-%d}\n", flush=True)
    Z = cd.zlecenia(S, K3); Ze = cd.zlecenia(S, K3, prog=0.8); Zd = cd.zlecenia(S, K3, siatka=True)
    for mn, ost, ostf in (("A", 0.0005, 0.0005), ("C", 0.01, 0.0075)):
        P = (nogi_doktryny(S, Zd, "proc", 0.16, 48, ost, "DEV", 50, 100, (25, 50)) +
             nogi_doktryny(S, Z, "proc", 0.16, 24, ost, "DOC", 50, 100, (50, 100)) +
             nogi_doktryny(S, Z, "atr", None, 24, ost, "SNP", 50, 100, (50, 100)) +
             nogi_doktryny(S, Ze, "atr", None, 24, ost, "EPV", 100, 200, (100, 200)) +
             nogi_fnl(S, kol, idx, ostf))
        print(f"################ MODEL {mn}: kandydatow " + ", ".join(f"{s} {sum(e['sys'] == s for e in P)}" for s in KOL), flush=True)
        print("--- SPRAWDZIAN: kazda instancja sama, saldo 1000, stawka 5% (jak dzis), bez dzwigni "
              "(metryka: SNP +324 / DOC +499 / DEV +875 / EPV +417 / FNL +745; tu bez kolejnosci minutowej)")
        for s in KOL:
            print(f"  {s:<5} {opis(graj(P, S, idx, [s], 1000, 5.0, 1, False), 1000)}", flush=True)
        print("--- ZESTAWY, saldo 1000, stawka 5%, bez dzwigni")
        ZEST = {"wszystkie 5": KOL, "bez DOC (DOC ~ DEV)": ["DEV", "SNP", "EPV", "FNL"], "DEV + FNL": ["DEV", "FNL"],
                "DEV + FNL + EPV": ["DEV", "FNL", "EPV"]}
        for nz, ss in ZEST.items():
            w = graj(P, S, idx, ss, 1000, 5.0, 1, False)
            print(f"  {nz:<22} {opis(w, 1000)} | udzial " + ", ".join(f"{k} {v:+.0f}" for k, v in w["udz"].items()), flush=True)
        print("--- SIATKA USTAWIEN dla 'wszystkie 5' (saldo 1000; saldo 500 = polowa USDT, te same %)")
        for rosnie in (False, True):
            for proc in (2.5, 5.0, 7.5, 10.0):
                for L in (1, 2, 3):
                    w = graj(P, S, idx, KOL, 1000, proc, L, rosnie)
                    print(f"  {'rosnie' if rosnie else 'stala '} stawka {proc:4.1f}% dzwignia x{L}: {opis(w, 1000)}", flush=True)
        print()


if __name__ == "__main__":
    main()
