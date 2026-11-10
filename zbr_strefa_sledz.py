#!/usr/bin/env python3
"""SLEDZENIE ZLECEN STOJACYCH "NA GIELDZIE" W SYMULATORZE ZBR (2026-11-10, do zbr_rezerwacja.py).

Dotad symulator widzial tylko nogi WYPELNIONE. Na zywo ZBR stawia na gieldzie kopie zlecen zrodel (DEV, SNP, FNL, HYB), gdy
cena podejdzie na 8% do limitu (STREFA), i taka kopia REZERWUJE pieniadze i miejsce, dopoki nie ucieknie (zamkniecie > limit x 1,16),
nie wygasnie albo sie nie wypelni. Tu odtwarzamy WSZYSTKIE zlecenia zrodel (takze niewypelnione) i ich zycie w strefie:
  DEV  zlecenia cd.zlecenia(siatka), limit 14% pod zamknieciem godziny, wazne do 24 h, stawka 50 (siatka 25)
  SNP  zlecenia cd.zlecenia, limit 2,0 rozstepu pod zamknieciem, wazne do 24 h, stawka 50
  FNL  limit 10% pod zamknieciem swiecy 5m, wazny 4 h, potem nowy (petla jak zbr_wfv_doktryn.nogi_fnl), stawka 50
  HYB  limit 1,0 rozstepu pod zamknieciem swiecy sygnalu, wazny 1 h, stawka 25
Strefa liczona na swiecach 5m (gdy brak pliku 5m monety — na godzinowych): wejscie na POCZATKU swiecy, ktorej dolek <= limit x 1,08
(zero opoznienia — strat minutowego spoznienia tu NIE ma, zmierzone osobno 19.10), ucieczka na koncu swiecy z zamknieciem > limit x 1,16.
Klasa Strefa = stan jednego koszyka w jednym przebiegu zbr_portfel.graj(strefa=...). Tryby:
  K  kontrola narzedzia: rezerwacja nic nie kosztuje (wynik ma wyjsc ~ jak bez sledzenia)
  B  jak na zywo: kto pierwszy wszedl w strefe, ten stoi; nowi wg odleglosci od limitu; brak pieniedzy -> dodatkowe miejsce x0,25 albo czeka
  C  B + wejscie ONE, ktoremu brakuje miejsca przez stojace zlecenia, zdejmuje NAJDALSZE od ceny (wracaja do kolejki)
  L  kontrola losowa do C: ONE zdejmuje LOSOWE stojace zlecenia
  D  C + co 5 min kolejka wg biezacej odleglosci: blizszy czekajacy wypycha najdalsze stojace (roznica > 1 pkt proc.)
"""
import os, random
from collections import Counter
import numpy as np, pandas as pd
import swiat_u100 as U
m5, z = U.m5, U.z
HMS, B = z.HMS, m5.B
STREFA, EK_M = 0.08, 0.25
LIMIT = ("DEV", "SNP", "FNL", "HYB")
END, LEAVE, ENTER = 0, 1, 2

_M5 = {}; _wcz0 = m5.wczytaj


def wczytaj(s):
    if s not in _M5:
        _M5[s] = _wcz0(s) if os.path.exists(f"{m5.SP}/m5/{s}.parquet") else None
    return _M5[s]


m5.wczytaj = wczytaj    # jedna kopia swiec 5m w pamieci (zbr_konfig czytal plik przy kazdej nodze FNL)


def _strefa_zd(lo, cl, a, b, lim):
    """swiece [a, b): lista (rodzaj, indeks swiecy); ENTER = na poczatku swiecy, LEAVE = na koncu swiecy"""
    if b <= a: return []
    w = np.flatnonzero(lo[a:b] <= lim * (1 + STREFA))
    if not len(w): return []
    p = int(w[0]); out = [(ENTER, a + p)]
    u = np.flatnonzero(cl[a:b] > lim * (1 + 2 * STREFA))
    while len(u):
        k = int(np.searchsorted(u, p))
        if k >= len(u): break
        q = int(u[k]); out.append((LEAVE, a + q))
        k2 = int(np.searchsorted(w, q + 1))
        if k2 >= len(w): break
        p = int(w[k2]); out.append((ENTER, a + p))
    return out


def klucz(e, h2b):
    s = e["sys"]
    if s == "FNL": return ("FNL", e["j"], h2b(e["tz"]))
    if s == "HYB": return ("HYB", e["j"], int(e["t1"]) - 1)
    return (s, e["j"], e["t0"])


def zbuduj_zlecenia(Wd, hyb_syg, dozw=None):
    """hyb_syg: ramka (symbol, _t) sygnalow hybrydy (wszystkie, takze niewypelnione); dozw(j, godz) -> bool (swiat U100+mlode)."""
    S, idx, n, kol, M = Wd["S"], Wd["idx"], Wd["n"], Wd["kol"], Wd["M"]
    c, h, l, atr = S["c"], S["h"], S["l"], S["atr"]; t0 = idx[0].value // 10 ** 6
    h2b = lambda x: int(round((x * HMS + t0) / B)); b2h = lambda b: (b * B - t0) / HMS
    dz = dozw or (lambda j, g: True)
    G = {}                                                # j -> [(sys, lim, w1, klucz, ta, tb, tfill)] zlecenia godzinowe
    for Z, s_, tryb, d, H, st in ((Wd["Zd"], "DEV", "proc", 0.14, 48, (25.0, 50.0)), (Wd["Z_snp"], "SNP", "atr", 2.0, 24, (50.0, 50.0))):
        for t, j, typ, anul in Z:
            if t >= n - 24 - H - 2 or not np.isfinite(c[t, j]): continue
            if tryb == "atr":
                if not (np.isfinite(atr[t, j]) and atr[t, j] > 0): continue
                l1 = c[t, j] - d * atr[t, j]
            else: l1 = c[t, j] * (1 - d)
            if not l1 > 0: continue
            kon = min(24, anul - 1 - t)
            if kon < 1: continue
            tw1 = next((t + k for k in range(1, kon + 1) if l[t + k, j] <= l1 * 0.99), 0)
            if not dz(j, tw1 or t + 1): continue
            G.setdefault(j, []).append((s_, l1, st[0] if typ == 0 else st[1], (s_, j, t), t + 1, (tw1 + 1) if tw1 else t + kon + 1, (tw1 + 0.5) if tw1 else None))
    ro_ = pd.DataFrame(h - l).rolling(14, min_periods=10).mean().to_numpy(); J = {s: j for j, s in enumerate(kol)}
    for s, t in zip(hyb_syg.symbol, idx.get_indexer(pd.to_datetime(hyb_syg._t))):
        j = J.get(s)
        if j is None or t < 15 or t + 26 >= n or not M[t, j] or not dz(j, t + 1): continue
        e_, ro = c[t, j], ro_[t, j]
        if not (np.isfinite(e_) and np.isfinite(ro) and ro > 0): continue
        lim = e_ - ro; o_ = max(0.0005, 0.01 * (ro / e_) / 0.16); f = l[t + 1, j] <= lim * (1 - o_)
        G.setdefault(j, []).append(("HYB", lim, 25.0, ("HYB", j, t), t + 1, t + 2, (t + 1.5) if f else None))
    O = []; KL = {}; EV = {s: [] for s in LIMIT}; CL = {}; ile = Counter()

    def dodaj(s_, j, lim, w1, kl, zd, tfill, tkon):
        """zd: [(rodzaj, czas h)] rosnaco; tfill: czas wypelnienia u zrodla (h) albo None; tkon: wygasniecie (h)"""
        if tfill is not None:
            zd = [x for x in zd if x[1] < tfill - 1e-3]
            if not zd or zd[-1][0] == LEAVE: zd.append((ENTER, tfill - 1e-3))
        if not zd: ile[(s_, "poza strefa")] += 1; return
        oid = len(O); O.append((s_, j, lim, w1)); KL[kl] = oid; ile[(s_, "w strefie")] += 1
        EV[s_].extend((tt, r, oid) for r, tt in zd)
        EV[s_].append(((tfill + 1e-6) if tfill is not None else tkon, END, oid))

    for j, s in enumerate(kol):
        r = wczytaj(s)
        if r is not None:
            b0, lo, cl = r; N = len(cl); CL[j] = (b0, cl); t = 0
            while t < N - 48 - 1:                                         # FNL: petla jak nogi_fnl, ale zapisuje KAZDE zlecenie
                c0 = cl[t]
                if not np.isfinite(c0): t += 1; continue
                lim = c0 * 0.90; okno = lo[t + 1:t + 49] <= lim * (1 - 0.0075); k = int(np.argmax(okno)); f = bool(okno[k])
                tz = b2h(b0 + t + 1); kon = t + 1 + k if f else t + 48
                if 0 <= tz and int(tz) < n and M[int(tz), j] and dz(j, int(b2h(b0 + kon)) if f else int(tz)):
                    zd = [(r_, b2h(b0 + i + (r_ == LEAVE))) for r_, i in _strefa_zd(lo, cl, t + 1, kon + 1, lim)]
                    dodaj("FNL", j, lim, 50.0, ("FNL", j, b0 + t + 1), zd, b2h(b0 + kon) if f else None, b2h(b0 + t + 49))
                if not f: t += 48; continue
                t = min(t + 1 + k + 144, N - 1)
        for s_, lim, w1, kl, ta, tb, tfill in G.get(j, ()):
            if r is not None and 0 <= h2b(ta) - r[0] and h2b(tb) - r[0] <= len(r[2]):
                zd = [(r_, b2h(r[0] + i + (r_ == LEAVE))) for r_, i in _strefa_zd(r[1], r[2], h2b(ta) - r[0], h2b(tb) - r[0], lim)]
            else:
                zd = [(r_, float(i + (r_ == LEAVE))) for r_, i in _strefa_zd(l[:, j], c[:, j], ta, min(tb, n), lim)]
            dodaj(s_, j, lim, w1, kl, zd, tfill, float(tb))
    for s_ in EV: EV[s_].sort()
    print("  zlecenia zrodel: " + " | ".join(f"{s_} w strefie {ile[(s_, 'w strefie')]}, nigdy {ile[(s_, 'poza strefa')]}" for s_ in LIMIT), flush=True)
    return dict(O=O, KL=KL, EV=EV, CL=CL, h2b=h2b, t0=t0, c=c, n=n, blok=Wd["blok"], ev_k={})


class Strefa:
    brud = False

    def __init__(self, ZL, ss, tryb, max_poz=40, E=40, ziarno=0):
        self.ZL, self.O, self.KL, self.CL, self.h2b = ZL, ZL["O"], ZL["KL"], ZL["CL"], ZL["h2b"]
        k = tuple(s for s in LIMIT if s in ss); self.lim = set(k)
        if k not in ZL["ev_k"]: ZL["ev_k"][k] = sorted(x for s in k for x in ZL["EV"][s])
        self.ev = ZL["ev_k"][k]; self.p = 0; self.tryb = tryb; self.max_poz, self.E = max_poz, E
        self.wstr, self.stoi, self.moneta = {}, {}, {}
        self.usd, self.nz, self.ne = 0.0, 0, 0
        self.wolne, self.m, self.zaj, self.npoz, self.nek, self.hb = -1e18, 1.0, {}, 0, 0, False
        self.t, self.h, self.bl, self.b5 = None, -1, False, -1
        self.stat = Counter(); self.odrz = []; self.calka = 0.0; self.t_start = None
        self.rng = random.Random(ziarno)
        if ("minr", k) not in ZL["ev_k"]: ZL["ev_k"][("minr", k)] = min((o[3] for o in self.O if o[0] in self.lim), default=25.0) * EK_M
        self.minr = ZL["ev_k"][("minr", k)]

    def _dyst(self, oid, t):
        _, j, lim, _ = self.O[oid]; r = self.CL.get(j)
        if r is not None:
            i = int((t * HMS + self.ZL["t0"] + 1) // B) - 1 - r[0]
            if 0 <= i < len(r[1]) and np.isfinite(r[1][i]): return float(r[1][i]) / lim - 1
        g = min(max(int(t) - 1, 0), self.ZL["n"] - 1); v = self.ZL["c"][g, j]
        return float(v) / lim - 1 if np.isfinite(v) else 9.0

    def _mozna(self, oid):
        s, j = self.O[oid][0], self.O[oid][1]
        if j in self.zaj: return "moneta zajeta"
        if j in self.moneta: return "inne zlecenie stoi"
        if s == "FNL" and self.bl: return "pauza krachu"
        if s == "HYB" and self.hb: return "blokada hybrydy"
        return None

    def _przyjmij(self, oid):
        if self._mozna(oid) is not None: return False
        s, j, _, w1 = self.O[oid]
        if self.tryb == "K": usd, ek = 0.0, False
        else:
            r = w1 * self.m; wol = self.wolne - self.usd
            if self.npoz + self.nz < self.max_poz and r <= wol + 1e-9: usd, ek = r, False
            elif self.nek + self.ne < self.E and r * EK_M <= wol + 1e-9: usd, ek = r * EK_M, True
            else: return False
            self.usd += usd; self.nz += not ek; self.ne += ek
        self.wstr.pop(oid, None); self.stoi[oid] = (usd, ek); self.moneta[j] = oid
        self.stat[("na gielde", s)] += 1; self.stat[("na gielde x0,25", s)] += ek
        return True

    def _zdejmij(self, oid, wroc=False):
        usd, ek = self.stoi.pop(oid); self.moneta.pop(self.O[oid][1], None)
        if self.tryb != "K": self.usd -= usd; self.nz -= not ek; self.ne -= ek
        if wroc: self.wstr[oid] = 1

    def _kolejka(self, t):
        if not self.wstr: return
        if self.tryb != "K" and self.wolne - self.usd < self.minr * self.m - 1e-9: return
        naj = {}
        for oid in self.wstr:
            if self._mozna(oid) is None:
                j = self.O[oid][1]
                if j not in naj or self.O[oid][2] > self.O[naj[j]][2]: naj[j] = oid
        for _, oid in sorted((self._dyst(o, t), o) for o in naj.values()): self._przyjmij(oid)

    def _godz(self, t):
        g = int(t)
        if g == self.h: return
        self.h = g; bl = bool(self.ZL["blok"][min(max(g, 0), self.ZL["n"] - 1)])
        if bl and not self.bl:
            self.bl = True
            for oid in [o for o in self.stoi if self.O[o][0] == "FNL"]: self._zdejmij(oid, wroc=True)
            self._kolejka(t)
        elif not bl and self.bl:
            self.bl = False; self._kolejka(t)

    def _przetasuj(self, t):
        b = int(t * 12 + 1e-6)
        if b == self.b5: return
        self.b5 = b
        if not self.wstr or not self.stoi: return
        naj = {}
        for oid in self.wstr:
            if self._mozna(oid) is None:
                j = self.O[oid][1]
                if j not in naj or self.O[oid][2] > self.O[naj[j]][2]: naj[j] = oid
        if not naj: return
        kand = sorted((self._dyst(o, t), o) for o in naj.values())
        stoja = sorted(((self._dyst(o, t), o) for o in self.stoi), reverse=True)
        for d, o in kand:
            if self._przyjmij(o): continue
            ok = False
            while stoja and stoja[0][0] > d + 0.01:
                _, f = stoja.pop(0)
                if f not in self.stoi: continue
                self._zdejmij(f, wroc=True); self.stat["zamiany"] += 1
                if self._przyjmij(o): ok = True; break
            if not ok: break
        self._kolejka(t)

    def do(self, t, wolne, m, zaj, npoz, nek, hb):
        if self.t is None: self.t = self.t_start = t
        zm = wolne > self.wolne + 1e-9 or npoz < self.npoz or hb != self.hb or self.brud; self.brud = False
        self.wolne, self.m, self.zaj, self.npoz, self.nek, self.hb = wolne, m, zaj, npoz, nek, hb
        if zm: self._kolejka(self.t)
        ev, p, n_ = self.ev, self.p, len(self.ev)
        while p < n_ and ev[p][0] <= t:
            tau, typ, oid = ev[p]; p += 1
            if tau > self.t: self.calka += self.usd * (tau - self.t); self.t = tau
            self._godz(tau)
            if typ == ENTER:
                self.wstr[oid] = 1; self._przyjmij(oid)
            else:
                self.wstr.pop(oid, None)
                if oid in self.stoi:
                    self._zdejmij(oid); self._kolejka(tau)
            if self.tryb == "D": self._przetasuj(tau)
        self.p = p
        if t > self.t: self.calka += self.usd * (t - self.t); self.t = t
        self._godz(t)
        if self.tryb == "D": self._przetasuj(t)

    def _ustap(self, w, wolne, czas):
        """ONE nie miesci sie przez stojace zlecenia: zdejmij najdalsze (L: losowe), az wejdzie pelna stawka; gdy pozycje same
        nie pozwalaja na pelna — az wejdzie x0,25; gdy i to niemozliwe, nic nie zdejmuj."""
        cel = w if w <= wolne + 1e-9 else (w * EK_M if w * EK_M <= wolne + 1e-9 else None)
        if cel is None: return
        kand = list(self.stoi)
        if self.tryb == "L": self.rng.shuffle(kand)
        else: kand.sort(key=lambda o: -self._dyst(o, czas))
        for o in kand:
            if cel <= wolne - self.usd + 1e-9 and (cel < w or self.npoz + self.nz < self.max_poz): break
            self._zdejmij(o, wroc=True); self.stat["zdjete przez ONE"] += 1
        self.stat["ONE z ustapieniem"] += 1

    def noga(self, e, czas, w, wolne):
        s = e["sys"]
        if w <= 0: return True, None, self.usd, self.nz, self.ne          # krach: portfel sam odrzuci (mnoz0)
        if s in self.lim:
            oid = self.KL.get(klucz(e, self.h2b))
            if oid is not None and oid in self.stoi:
                usd, ek = self.stoi[oid]; self._zdejmij(oid); self.stat[("wypelnione", s)] += 1
                self.brud = True      # portfel moze te noge odrzucic (pulap) -> moneta wolna, czekajace na niej zlecenia trzeba ustawic od nowa
                return True, (ek if self.tryb != "K" else None), self.usd, self.nz, self.ne
            if oid is None: p = "brak zlecenia (blad narzedzia)"
            elif oid not in self.wstr: p = "poza strefa (blad narzedzia)"
            else: p = self._mozna(oid) or "brak miejsca / pieniedzy"
            self.stat[("odrzucone", s, p)] += 1; self.odrz.append((czas, s, p, e["r1"]))
            return False, None, 0.0, 0, 0
        if s == "ONE" and self.tryb in "CLD" and self.stoi and (w > wolne - self.usd + 1e-9 or self.npoz + self.nz >= self.max_poz):
            self._ustap(w, wolne, czas)
        return True, None, self.usd, self.nz, self.ne
