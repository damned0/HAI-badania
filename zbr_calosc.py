#!/usr/bin/env python3
"""ZBR W CALOSCI (2026-12-19, "uszykuj i pusc") — pierwszy test CALEGO obecnego ZBR na jednym saldzie, zamiast osobnych
pomiarow czesci. Dane: pelne (906 perp Binance z martwymi, 2022-11..2026-11, x1, koszt 0,2% na transakcje, funding wliczony).

KONFIGURACJA = HAI-NT/ZBR/.env z 19.12:
  saldo 1000, skala stawek co 200 $ (ZBR_SKALA_KROK=200: stawka x floor(saldo/200)*200/1000, w gore i w dol),
  hamulec 0.15:0.5,0.25:0.25 (spadek salda od szczytu >=15% -> stawki x0,5, >=25% -> x0,25), stop dzienny 8%,
  pulap ekspozycji = saldo (bez dzwigni).
  LONG 50%: koszyk DEV 25% + koszyk SNP 25%. Noga = 40 $ x udzial 0,25 = 10 $ x skala x hamulec, dokladka (2. noga) x2 (HAI_DOK_DRABINA_MULT=2.0 w DEV i SNP). Pulap koszyka = 25% salda, nowe pozycje tylko w (1-0,3) pulapu (ZBR_REZERWA_DOK=0,3 — reszta
     dla dokladek). DEV: limit max(14%, 1,5 x rozstep 14 h) pod cena, ranga zmiennosci >= 0,7, 48 h. SNP: limit 2 rozstepy,
     dokladka 3 rozstepy, 24 h + do 24 h czekania na powrot do zera. (Przyblizenie DEV/SNP jak w macd.py / dev_zmienne.py.)
  SHORT 30%: zamkniecie 1 h < dolek 7 dni, bramka indeks altow < sr 168 h i < sr 720 h, wejscie na otwarciu nast. godziny,
     cel -5%, max 168 h, stawka 30% x baza / 5, max 5 naraz; wyjscie gdy indeks altow odbije +12% od dolka od sygnalu
     (ZBR_SHORT_ODBICIE, od 18.12). PnL shorta liczony DOKLADNIE (1 - wyjscie/wejscie) — wczesniejsze pomiary uzywaly
     (wejscie/wyjscie - 1), co lekko zawyzalo wygrane.
  TREND 20%: BTC i ETH po 10% bazy, trzymane gdy zamkniecie dnia > SMA 50 dni (decyzja na zamknieciu dnia, wejscie/wyjscie
     na otwarciu nastepnego).
  Jedna moneta naraz w jednym kierunku: long (DEV/SNP) i short nie stoja na tej samej monecie.

Warianty: A = obecny ZBR; B = bez wyjscia na odbiciu; C/D/E = tylko LONG / tylko SHORT / tylko TREND na tym samym saldzie
(ile kazda czesc robi sama). Odpornosc: 100 losowan bez 30% sygnalow kazdego zrodla.
Spadek liczony DWA razy: po zamknieciach i z otwartymi pozycjami (wycena co godzine).
UWAGA: dane koncza sie 2026-11-01 — nie nakladaja sie na papier ZBR od 28.11; to oczekiwanie, nie rozliczenie."""
import os, time
import numpy as np, pandas as pd

src = open("macd.py").read()
exec(src.split("\n# =====")[0])                                  # dane, uniwersum, indeks altow, bramki (wspolne z macd/knyfy)
T0 = time.time()
KOSZT = 0.2
with np.errstate(invalid="ignore", divide="ignore"):
    rp = roz / c
    rank_r = pd.DataFrame(np.where(UNI, rp, np.nan)).rank(axis=1, pct=True).to_numpy()
PENL = 0.2
EL = {"DEV": UNI & np.isfinite(rank_r) & (rank_r >= 0.7) & np.isfinite(c), "SNP": UNI & np.isfinite(c)}
dni = (idx[-1] - idx[start]).days


# ------------------------------------------------ generatory transakcji (kazde zrodlo osobno, jedna pozycja na monete) ----
def longi(sys_):
    """noga 1 na limicie l1 (f), noga 2 na l2 (f2, jesli dotknieta przed wyjsciem). r1/r2 = wynik nogi w % po kosztach."""
    out = []; EM = EL[sys_]
    for j in range(m):
        E = np.flatnonzero(EM[:, j]); E = E[(E >= start) & (E < n - 130)]
        if len(E) == 0: continue
        t = int(E[0])
        while True:
            q = np.searchsorted(E, t)
            if q >= len(E): break
            t = int(E[q]); c0 = c[t, j]
            if sys_ == "DEV":
                D = min(max(0.14, 1.5 * rp[t, j]), 0.9); l1, l2, w2 = c0 * (1 - D), c0 * (1 - 1.5 * D), 2.0
                if D >= 0.9: t += 24; continue
            else:
                l1, l2, w2 = c0 - 2 * roz[t, j], c0 - 3 * roz[t, j], 2.0
            if l1 <= 0: t += 24; continue
            traf = l[t + 1:t + 25, j] <= l1 * (1 - PENL / 100)
            if not traf.any(): t += 24; continue
            f = t + 1 + int(np.argmax(traf))
            Hz = 48 if sys_ == "DEV" else 24
            ex = min(f + Hz, n - 1); ll = l[f:ex + 1, j]; cc = c[f:ex + 1, j]; ok = np.isfinite(cc)
            if not ok.all():
                q2 = int(np.argmin(ok)); ll, cc = ll[:q2], cc[:q2]
            if len(cc) == 0: t = f + 1; continue
            d2 = np.flatnonzero(ll <= l2 * (1 - PENL / 100)) if l2 > 0 else []
            f2 = f + int(d2[0]) if len(d2) else -1
            ex = f + len(cc) - 1; wyj = cc[-1]
            sr_e = (l1 + w2 * l2) / (1 + w2) if f2 >= 0 else l1
            if sys_ == "SNP" and wyj < sr_e:                          # czeka do 24 h na powrot do zera (sredniej z nog)
                hh2 = h[ex + 1:ex + 25, j]; bk = np.flatnonzero(hh2 >= sr_e)
                if len(bk): ex = ex + 1 + int(bk[0]); wyj = sr_e
                else:
                    cz = c[ex + 1:ex + 25, j]; cz = cz[np.isfinite(cz)]
                    if len(cz): ex = ex + len(cz); wyj = cz[-1]
            fu1 = float(FRc[min(ex + 1, n), j] - FRc[f, j]) * 100
            r1 = (wyj / l1 - 1) * 100 - KOSZT - fu1
            r2 = ((wyj / l2 - 1) * 100 - KOSZT - float(FRc[min(ex + 1, n), j] - FRc[f2, j]) * 100) if f2 >= 0 else np.nan
            out.append((sys_, j, f, f2, ex, l1, l2, w2, wyj, r1, r2)); t = ex + 1
    return pd.DataFrame(out, columns=["zr", "j", "f", "f2", "ex", "e1", "e2", "w2", "wyj", "r1", "r2"])


SIG_S = (c < lo7) & U2 & BR["ind<sr168&720"][:, None]
def shorty(odb=None, tp=5.0, HMAX=168):
    out = []
    for j in range(m):
        if j == jb: continue
        last = -1
        for t in np.flatnonzero(SIG_S[:, j]):
            if t <= last or t < start or t >= n - 30 or not np.isfinite(o[t + 1, j]): continue
            e, f = o[t + 1, j] * 0.999, t + 1
            ex = min(f + HMAX - 1, n - 1); ll, cc = l[f:ex + 1, j], c[f:ex + 1, j]; ok = np.isfinite(cc)
            if not ok.all():
                q = int(np.argmin(ok)); ll, cc = ll[:q], cc[:q]
            if len(cc) == 0: continue
            hit = np.flatnonzero(ll <= e * (1 - tp / 100))
            k_tp = int(hit[0]) if len(hit) else 10 ** 9
            k_od = 10 ** 9
            if odb:
                seg = ind[f:f + len(cc)]; lo = np.minimum.accumulate(np.concatenate([[ind[t]], seg]))[1:]
                s_ = np.flatnonzero(seg >= lo * (1 + odb))
                if len(s_) and f + int(s_[0]) + 1 < n and np.isfinite(o[f + int(s_[0]) + 1, j]): k_od = int(s_[0]) + 1
            if k_tp < 10 ** 9 and k_tp < k_od:
                exx = f + k_tp; wyj = e * (1 - tp / 100); pow_ = "cel"
            elif k_od < 10 ** 9 and k_od < len(cc):
                exx = f + k_od; wyj = o[exx, j]; pow_ = "odbicie"
            else:
                exx = f + len(cc) - 1; wyj = cc[-1]; pow_ = "czas"
            r = (1 - wyj / e) * 100 - KOSZT + float(FRc[exx + 1, j] - FRc[f, j]) * 100
            out.append(("SHR", j, f, -1, exx, e, np.nan, 0.0, wyj, r, np.nan, pow_)); last = exx
    return pd.DataFrame(out, columns=["zr", "j", "f", "f2", "ex", "e1", "e2", "w2", "wyj", "r1", "r2", "powod"])


def trend():
    """BTC/ETH: trzymaj gdy zamkniecie dnia > SMA 50 dni; decyzja o 00:00 UTC z zamknietego dnia."""
    out = []
    for coin in ("BTCUSDT", "ETHUSDT"):
        j = kol.index(coin); s = pd.Series(c[:, j], index=idx)
        dz = s.resample("1D").last(); sma = dz.rolling(50).mean(); nad = (dz > sma).shift(1).fillna(False)  # stan na poczatek dnia
        dni_ = dz.index[dz.index >= idx[start]]
        tr = None
        for d in dni_:
            g = idx.get_loc(d)
            if nad.loc[d] and tr is None: tr = g
            elif not nad.loc[d] and tr is not None:
                out.append((j, tr, g)); tr = None
        if tr is not None: out.append((j, tr, n - 1))
    R = []
    for j, f, ex in out:
        e, wyj = o[f, j], o[ex, j] if np.isfinite(o[ex, j]) else c[ex - 1, j]
        r = (wyj / e - 1) * 100 - KOSZT - float(FRc[ex, j] - FRc[f, j]) * 100
        R.append(("TRD", j, f, -1, ex, e, np.nan, 0.0, wyj, r, np.nan))
    return pd.DataFrame(R, columns=["zr", "j", "f", "f2", "ex", "e1", "e2", "w2", "wyj", "r1", "r2"])


print("generuje transakcje...", flush=True)
TX = {"DEV": longi("DEV"), "SNP": longi("SNP")}
print(f"  DEV {len(TX['DEV'])}, SNP {len(TX['SNP'])} ({time.time()-T0:.0f}s)", flush=True)
TX["SHR12"] = shorty(0.12); TX["SHR"] = shorty(None); TX["TRD"] = trend()
print(f"  SHORT z odbiciem {len(TX['SHR12'])} (powody {TX['SHR12'].powod.value_counts().to_dict()}), bez {len(TX['SHR'])}, "
      f"TREND {len(TX['TRD'])} ({time.time()-T0:.0f}s)", flush=True)


# ------------------------------------------------ portfel: jedno saldo, koszyki, pulapy, skala, hamulec, stop dzienny -------
UDZ = {"DEV": 0.25, "SNP": 0.25, "SHR": 0.30, "TRD": 0.20}
NOGA, REZ, KROK, START, MAKS_S, DZIENNY = 40.0, 0.3, 200.0, 1000.0, 5, 0.08
HAM = [(0.25, 0.25), (0.15, 0.5)]

def portfel(zrodla, short_kl="SHR12", maska=None, wycena=True):
    """zrodla: podzbior {"DEV","SNP","SHR","TRD"}. maska: {klucz: bool array} — losowanie sygnalow."""
    ev = []
    for zr in zrodla:
        k = short_kl if zr == "SHR" else zr
        P = TX[k]
        if maska is not None: P = P[maska[k]]
        for i, rw in enumerate(P.itertuples(index=False)):
            ev.append((rw.f, 1, zr, rw));
            if rw.f2 >= 0: ev.append((rw.f2, 2, zr, rw))
            ev.append((rw.ex + 1, 0, zr, rw))                         # zamkniecie na koncu godziny ex (przed wejsciami z ex+1)
    ev.sort(key=lambda x: (x[0], x[1]))
    saldo, szczyt = START, START
    otw = {}                                                          # id -> dict(zr, j, usd1, usd2, ...)
    ekspo = {z: 0.0 for z in UDZ}; zajete = {}                        # moneta -> kierunek (+1 long / -1 short) i licznik
    dzien, s_dzien, wyn_dzien = -1, START, 0.0
    wynik = []                                                        # (ex, zr, usd, r_wazone, nogi)
    for g, typ, zr, rw in ev:
        key = id(rw)
        d_ = g // 24
        if d_ != dzien: dzien, s_dzien, wyn_dzien = d_, saldo, 0.0
        if typ == 0:
            p = otw.pop(key, None)
            if p is None: continue
            usd = p["u1"] * rw.r1 / 100 + (p["u2"] * rw.r2 / 100 if p["u2"] else 0.0)
            saldo += usd; szczyt = max(szczyt, saldo); wyn_dzien += usd
            ekspo[zr] -= p["u1"] + p["u2"]
            z = zajete[rw.j]; z[1] -= 1
            if z[1] == 0: del zajete[rw.j]
            wynik.append((rw.ex, zr, usd, p["u1"] + p["u2"], p["f"], rw.j, p["u1"], p["u2"], rw))
            continue
        baza = (max(saldo, 0) // KROK) * KROK
        skala = baza / START
        ham = next((x for prog, x in HAM if (szczyt - saldo) / szczyt >= prog), 1.0)
        if typ == 2:                                                  # dokladka do otwartej pozycji
            p = otw.get(key)
            if p is None: continue
            u2 = NOGA * UDZ[zr] * skala * ham * rw.w2
            if u2 > 0 and ekspo[zr] + u2 <= UDZ[zr] * saldo and sum(ekspo.values()) + u2 <= saldo:
                p["u2"] = u2; ekspo[zr] += u2
            continue
        if wyn_dzien <= -DZIENNY * s_dzien: continue                  # stop dzienny: bez nowych wejsc do konca doby
        kier = -1 if zr == "SHR" else 1
        z = zajete.get(rw.j)
        if z and z[0] != kier: continue                               # moneta zajeta w drugim kierunku
        if z and zr in ("DEV", "SNP") and any(q["zr"] == zr and q["j"] == rw.j for q in otw.values()): continue
        if zr == "SHR":
            if sum(1 for q in otw.values() if q["zr"] == "SHR") >= MAKS_S: continue
            u1 = UDZ["SHR"] * baza / MAKS_S * ham; lim = UDZ["SHR"] * saldo
        elif zr == "TRD":
            u1 = UDZ["TRD"] / 2 * baza; lim = UDZ["TRD"] * saldo + 1e-6
        else:
            u1 = NOGA * UDZ[zr] * skala * ham; lim = UDZ[zr] * saldo * (1 - REZ)
        if u1 <= 0 or ekspo[zr] + u1 > lim or sum(ekspo.values()) + u1 > saldo: continue
        otw[key] = {"zr": zr, "j": rw.j, "u1": u1, "u2": 0.0, "f": g}; ekspo[zr] += u1
        zajete.setdefault(rw.j, [kier, 0])[1] += 1
    W = pd.DataFrame([(a, b, c_, d, e, j) for a, b, c_, d, e, j, *_ in wynik], columns=["ex", "zr", "usd", "wklad", "f", "j"])
    # krzywa salda po zamknieciach (godzinowo) i z wycena otwartych
    zr_h = np.zeros(n + 2); np.add.at(zr_h, W.ex.to_numpy() + 1, W.usd.to_numpy())
    zamk = START + np.cumsum(zr_h)[:n]
    if wycena:
        mtm = np.zeros(n + 2)
        for ex, zr, usd, wk, f, j, u1, u2, rw in wynik:              # niezrealizowane: dodane w trakcie, zdjete przy zamknieciu
            kier = -1 if zr == "SHR" else 1
            for u, e, od in ((u1, rw.e1, f), (u2, rw.e2, rw.f2)):
                if not u or od < 0 or od > ex: continue
                cc = c[od:ex + 1, j].astype(float); cc = np.where(np.isfinite(cc), cc, e)
                mtm[od:ex + 1] += u * kier * (cc / e - 1)
        rowno = zamk + mtm[:n]
        # w godzinie ex+1 wynik jest juz w zamk, a mtm wygasl — spojnie
    else:
        rowno = zamk
    return W, zamk, rowno


def miary(W, zamk, rowno, nazwa):
    s = slice(start, n)
    z, r = zamk[s], rowno[s]
    dd_z = (z / np.maximum.accumulate(z) - 1).min() * 100; dd_r = (r / np.maximum.accumulate(r) - 1).min() * 100
    lat = (idx[-1] - idx[start]).days / 365.25
    kon = z[-1]; cagr = ((kon / START) ** (1 / lat) - 1) * 100
    S = pd.Series(r, index=idx[s])
    rok = S.resample("YE").last(); rok0 = pd.concat([pd.Series([START], index=[idx[start] - pd.Timedelta(hours=1)]), rok])
    lata = (rok0.pct_change().dropna() * 100).round(1); lata.index = lata.index.year
    mies = S.resample("ME").last(); mies = pd.concat([pd.Series([START]), mies.reset_index(drop=True)]).pct_change().dropna() * 100
    out = dict(wariant=nazwa, tx=len(W), TxPD=round(len(W) / dni, 2), WR=round(100 * (W.usd > 0).mean(), 1),
               PF=round(W.usd[W.usd > 0].sum() / max(-W.usd[W.usd < 0].sum(), 1e-9), 2),
               saldo_koniec=round(kon), rocznie_proc=round(cagr, 1), spadek_zamk=round(dd_z, 1), spadek_z_otwartymi=round(dd_r, 1),
               najg_mies=round(mies.min(), 1), mies_minus=f"{int((mies < 0).sum())}/{len(mies)}",
               **{f"r{y}": lata.get(y, np.nan) for y in (2023, 2024, 2025, 2026)})
    return out, W


pd.set_option("display.width", 250); pd.set_option("display.max_columns", 40)
WAR = [("A) OBECNY ZBR (LONG 50 + SHORT 30 z odbiciem 12% + TREND 20)", {"DEV", "SNP", "SHR", "TRD"}, "SHR12"),
       ("B) jak A, ale short BEZ wyjscia na odbiciu", {"DEV", "SNP", "SHR", "TRD"}, "SHR"),
       ("C) tylko LONG (DEV+SNP), reszta gotowka", {"DEV", "SNP"}, "SHR12"),
       ("D) tylko SHORT (z odbiciem), reszta gotowka", {"SHR"}, "SHR12"),
       ("E) tylko TREND, reszta gotowka", {"TRD"}, "SHR12"),
       ("F) LONG + SHORT, bez TREND", {"DEV", "SNP", "SHR"}, "SHR12")]
rows, WA = [], None
for nm, zr, sk in WAR:
    W, zamk, rowno = portfel(zr, sk)
    mm, W = miary(W, zamk, rowno, nm); rows.append(mm)
    if nm.startswith("A)"): WA, zA, rA = W, zamk, rowno
    print(f"  {nm}: rocznie {mm['rocznie_proc']}% spadek {mm['spadek_z_otwartymi']}% ({time.time()-T0:.0f}s)", flush=True)
print("\n=== 1) WARIANTY (saldo 1000, 2023-01..2026-11, x1, po kosztach i fundingu; 'rocznie' = sredni roczny przyrost salda) ===")
print(pd.DataFrame(rows).to_string(index=False))

print("\n=== 2) OBECNY ZBR — wklad koszykow ===")
WA["rok"] = idx[WA.ex.to_numpy()].year
k = WA.groupby("zr").agg(tx=("usd", "size"), WR=("usd", lambda s: round(100 * (s > 0).mean(), 1)), wynik_usd=("usd", "sum"),
                         sr_usd=("usd", "mean"), najg_usd=("usd", "min"), sr_wklad=("wklad", "mean")).round(2)
k["TxPD"] = (k.tx / dni).round(2)
print(k.to_string())
print("\nwynik $ koszykow po latach:")
print(WA.pivot_table(index="zr", columns="rok", values="usd", aggfunc="sum").round(0).to_string())

print("\n=== 3) OBECNY ZBR — miesiace (zmiana salda z otwartymi, %) ===")
S = pd.Series(rA[start:], index=idx[start:]).resample("ME").last()
M = (pd.concat([pd.Series([START]), S.reset_index(drop=True)]).pct_change().dropna() * 100).round(1); M.index = S.index.strftime("%Y-%m")
print(pd.DataFrame({"mies": M.index, "proc": M.values}).set_index("mies").T.to_string())
SY = pd.Series(zA[start:], index=idx[start:]).resample("ME").last().round(0)
print("saldo na koniec miesiaca (po zamknieciach):", SY.iloc[::3].to_dict())

print("\n=== 4) ODPORNOSC: 100 losowan bez 30% sygnalow kazdego zrodla (obecny ZBR) ===", flush=True)
rng = np.random.default_rng(19)
L = []
for i in range(100):
    mk = {k_: rng.random(len(v_)) >= 0.30 for k_, v_ in TX.items()}
    W, zamk, rowno = portfel({"DEV", "SNP", "SHR", "TRD"}, "SHR12", maska=mk, wycena=(i < 30))
    mm, _ = miary(W, zamk, rowno, f"los{i}"); L.append(mm)
L = pd.DataFrame(L)
for kk in ("rocznie_proc", "spadek_zamk", "spadek_z_otwartymi", "najg_mies", "r2023", "r2024", "r2025", "r2026"):
    x = L[kk].dropna() if kk != "spadek_z_otwartymi" else L[kk].iloc[:30]
    print(f"  {kk:20s} p5 {np.percentile(x, 5):7.1f} | mediana {np.median(x):7.1f} | p95 {np.percentile(x, 95):7.1f}")
ly = L[["r2023", "r2024", "r2025", "r2026"]].to_numpy()
print(f"  lat na minusie: {100 * (ly < 0).mean():.1f}% (z {ly.size}); losowan z jakimkolwiek rokiem na minusie: {100 * (ly < 0).any(axis=1).mean():.0f}%")

print("\n=== 5) CZEGO SPODZIEWAC SIE NA PAPIERZE (obecny ZBR, rozklad 21-dniowych okien jak od 28.11 na papierze) ===")
R = pd.Series(rA[start:], index=idx[start:])
okno = (R.shift(-21 * 24) / R - 1).dropna() * 100
print(f"  zmiana salda w 21 dni: p10 {np.percentile(okno, 10):.1f}% | p25 {np.percentile(okno, 25):.1f}% | mediana {np.median(okno):.1f}% | "
      f"p75 {np.percentile(okno, 75):.1f}% | p90 {np.percentile(okno, 90):.1f}%; na minusie {100 * (okno < 0).mean():.0f}% okien")
WA.to_csv("zbr_calosc_tx.csv", index=False)
pd.DataFrame({"czas": idx[start:], "saldo_zamk": zA[start:], "saldo_z_otwartymi": rA[start:]}).iloc[::24].to_csv("zbr_calosc_saldo.csv", index=False)
print(f"\nkoniec ({time.time()-T0:.0f}s)")
