#!/usr/bin/env python3
"""ZBR z WIERNYM DEV (2026-12-25, "Buduj historie"). Dotad test DEV (macd.py EL["DEV"]) = limit na KAZDEJ monecie z ranga rozstepu
>= 0,70, bez warunkow, pelna stawka. A zywy DEV (doktryna_atr, HAI-NT/DEV/.env) to DWIE czesci:
  SYGNAL: ranga rozstepu% >= 0,40 (PROG_ATR) + szeroka wstega OBOW. + zmiecenie dolka 24 h OBOW. + >= 2 z 4 (RSI<40, pod chmura,
          Tenkan<=Kijun, z wolumenu>1); max 3 NOWE na godzine (kolejnosc: liczba warunkow, potem rozstep%), stawka x1.
  SIATKA: moneta bez sygnalu (albo ponad limit 3/h) z ranga rozstepu >= 0,70 dostaje to samo zlecenie, stawka x0,5 (SIATKA_SKALA);
          niewypelnione zlecenie siatki NIE blokuje monety — sygnal w kolejnej godzinie je zastepuje.
Wspolne: glebokosc max(14%, 1,5 x rozstep 14 h / cena) (max 90%), dokladka na 1,5 x glebokosci x2, wazne 24 h, ZBR trzyma 60 h.
Reszta = produkcja 22.12 (zbr_sila: rotacja, SNP wierny, short NOWY, KRH, SHR 20% / DEV 35%)."""
import os, time
src = open("zbr_sila.py").read()
exec(src.split("\ndef ranga(L):")[0])
TX["DEV"] = DEV0.assign(sx=1.0)
UB = dict(UB); UB["DEV"] = UB["DEV"] + 0.10; UB["SHR"] = 0.20
T30 = time.time(); pd.set_option("display.width", 320); pd.set_option("display.max_columns", 40)
DNI = (idx[-1] - idx[start]).days
INF = 10 ** 9

def dev_wierny(K=3, prog=0.40, min_war=2, zmiec=True, wstega=True, siatka=True, sk=0.5, sygnal=True, g_ranga=0.70):
    S = UNI & np.isfinite(c) & np.isfinite(roz) & (POZ >= min_war) & (PC >= prog)
    if zmiec: S &= ZM
    if wstega: S &= SZER
    if not sygnal: S &= False
    G = UNI & np.isfinite(c) & np.isfinite(roz) & (PC >= g_ranga)
    wolna = np.zeros(m, np.int64); pend = {}; out = []; licz = {"syg": 0, "siat": 0, "zastap": 0}

    def zlec(t, j):
        c0 = c[t, j]; D = min(max(0.14, 1.5 * rp[t, j]), 0.9)
        if not np.isfinite(D) or D >= 0.9: return None, 0, 0
        l1, l2 = c0 * (1 - D), c0 * (1 - 1.5 * D)
        traf = l[t + 1:t + 25, j] <= l1 * (1 - PENL / 100)
        return (t + 1 + int(np.argmax(traf)) if traf.any() else None), l1, l2

    def rozlicz(j, f, l1, l2, sx):
        ex = min(f + HZD, n - 1); ll = l[f:ex + 1, j]; cc = c[f:ex + 1, j]; ok = np.isfinite(cc)
        if not ok.all():
            q2 = int(np.argmin(ok)); ll, cc = ll[:q2], cc[:q2]
        if len(cc) == 0: return f
        d2 = np.flatnonzero(ll <= l2 * (1 - PENL / 100)) if l2 > 0 else []
        f2 = f + int(d2[0]) if len(d2) else -1
        ex = f + len(cc) - 1; wyj = cc[-1]
        r1 = (wyj / l1 - 1) * 100 - KOSZT - float(FRc[min(ex + 1, n), j] - FRc[f, j]) * 100
        r2 = ((wyj / l2 - 1) * 100 - KOSZT - float(FRc[min(ex + 1, n), j] - FRc[f2, j]) * 100) if f2 >= 0 else np.nan
        out.append(("DEV", j, f, f2, ex, l1, l2, 2.0, wyj, r1, r2, sx)); return ex

    for t in range(start, n - 130):
        for j in [j for j, p in pend.items() if p[0] <= t or (p[0] == INF and t >= p[1])]:   # siatka: wypelniona albo wygasla
            f, ex_, l1, l2 = pend.pop(j)
            if f != INF:
                wolna[j] = rozlicz(j, f, l1, l2, sk) + 1; licz["siat"] += 1
        kand = np.flatnonzero(S[t] & (wolna <= t))
        if len(kand):
            kand = kand[np.lexsort((-RP[t, kand], -POZ[t, kand]))][:K]
        for j in kand:
            if j in pend: pend.pop(j); licz["zastap"] += 1          # sygnal zastepuje niewypelniona siatke
            f, l1, l2 = zlec(t, j)
            if f is None: wolna[j] = t + 25; continue
            wolna[j] = rozlicz(j, f, l1, l2, 1.0) + 1; licz["syg"] += 1
        if siatka:
            ks = set(kand.tolist()) if len(kand) else set()
            for j in np.flatnonzero(G[t] & (wolna <= t)):
                if j in pend or j in ks: continue
                f, l1, l2 = zlec(t, j)
                pend[j] = (INF if f is None else f, t + 25, l1, l2)
    P = pd.DataFrame(out, columns=["zr", "j", "f", "f2", "ex", "e1", "e2", "w2", "wyj", "r1", "r2", "sx"])
    P.attrs["licz"] = licz
    return P

def metryki(w, mm, W, P):
    u = W.usd.to_numpy(); Wd = W[W.zr == "DEV"]; ud = Wd.usd.to_numpy()
    return dict(wariant=w, DEV_syg=len(P), rocznie=mm["rocznie_proc"], spadek=mm["spadek_z_otwartymi"], TxPD=round(len(u) / DNI, 2),
                WR=round((u > 0).mean() * 100, 1), PF=round(u[u > 0].sum() / max(-u[u <= 0].sum(), 1e-9), 2),
                DEV_wejsc=len(ud), DEV_naDobe=round(len(ud) / DNI, 2), DEV_WR=round((ud > 0).mean() * 100, 1) if len(ud) else np.nan,
                DEV_sr=round(float((Wd.usd / Wd.wklad).mean() * 100), 2) if len(ud) else np.nan,
                **{f"r{y}": mm[f"r{y}"] for y in LATA}, ucz=round((mm["r2023"] + mm["r2024"]) / 2, 1), spr=round((mm["r2025"] + mm["r2026"]) / 2, 1))

def odp(w, los=100):
    rng = np.random.default_rng(19); L_ = []
    for i in range(los):
        mk = {k_: rng.random(len(v_)) >= 0.30 for k_, v_ in TX.items()}
        L_.append(licz3(w, UB, maska=mk, wycena=(i < 20), **POZ0)[0])
    L_ = pd.DataFrame(L_)
    return dict(los_p5=round(np.percentile(L_.rocznie_proc, 5), 1), los_med=round(L_.rocznie_proc.median(), 1),
                spadek_med=round(L_.spadek_z_otwartymi.iloc[:20].median(), 1))

uni_sr = float(UNI[start:].sum(axis=1).mean())
print(f"uniwersum testu: srednio {uni_sr:.0f} monet na godzine (zywy DEV: lista gate100 = 100 monet)", flush=True)
if os.environ.get("WYBOR") == "siatka":
    WAR = [("A TEST DEV (dotychczasowy: siatka x1, bez sygnalu)", None),
           ("D1 wierny: tylko siatka x1", {"sygnal": False, "sk": 1.0}),
           ("D2 wierny: tylko siatka x1, ranga >= 0,60", {"sygnal": False, "sk": 1.0, "g_ranga": 0.60}),
           ("D3 wierny: tylko siatka x1, ranga >= 0,80", {"sygnal": False, "sk": 1.0, "g_ranga": 0.80}),
           ("B WIERNY DEV (sygnal x1 + siatka x0,5)", {})]
else: WAR = None
if WAR is None: WAR = [("A TEST DEV (dotychczasowy: siatka x1, bez sygnalu)", None),
       ("B WIERNY DEV (sygnal x1 + siatka x0,5)", {}),
       ("C wierny: tylko sygnal", {"siatka": False}),
       ("D wierny: tylko siatka x0,5", {"sygnal": False}),
       ("E wierny: sygnal x1 + siatka x1", {"sk": 1.0}),
       ("F wierny bez zmiecenia (sygnal x1 + siatka x0,5)", {"zmiec": False}),
       ("G wierny bez zmiecenia i wstegi", {"zmiec": False, "wstega": False}),
       ("H wierny, sygnal min 1 z 4", {"min_war": 1})]
R = []; DEVS = {}
for w, kw in WAR:
    P = TX["DEV"] if kw is None else dev_wierny(**kw)
    if kw is not None: print(f"  {w}: {len(P)} wejsc DEV {P.attrs.get('licz')} ({time.time()-T30:.0f}s)", flush=True)
    TXd = TX["DEV"]; TX["DEV"] = P; DEVS[w] = P
    mm, W = licz3(w, UB, **POZ0); d = metryki(w, mm, W, P)
    if w[0] in "AB" or w.startswith("D1"): d.update(odp(w))
    R.append(d); TX["DEV"] = TXd
    print(f"  {w}: {d['rocznie']}%/r spadek {d['spadek']} DEV {d['DEV_naDobe']}/dobe WR {d['DEV_WR']} ({time.time()-T30:.0f}s)", flush=True)
print("\n=== ZBR Z ROZNYMI WERSJAMI DEV (reszta = produkcja 22.12) ==="); print(pd.DataFrame(R).to_string(index=False), flush=True)
B = DEVS["B WIERNY DEV (sygnal x1 + siatka x0,5)"]
if "D1 wierny: tylko siatka x1" in DEVS:
    D1 = DEVS["D1 wierny: tylko siatka x1"]; A_ = DEVS["A TEST DEV (dotychczasowy: siatka x1, bez sygnalu)"]
    wsp = len(set(zip(A_.j, A_.f)) & set(zip(D1.j, D1.f)))
    print(f"zgodnosc wejsc A vs D1: wspolnych {wsp} z {len(A_)} (A) i {len(D1)} (D1); sredni r1 A {A_.r1.mean():+.2f} D1 {D1.r1.mean():+.2f}")
B.assign(czas=idx[B.f.to_numpy()], moneta=[kol[int(j)] for j in B.j]).to_csv("zbr_dev_wierny_wejscia.csv", index=False)
print("\n=== WIERNY DEV: wejsc na dobe po latach (wszystkie sygnaly, przed portfelem) ===")
rk = pd.to_datetime(np.asarray(idx)[B.f.to_numpy()]).year
print(pd.DataFrame({"syg_x1": pd.Series(rk[B.sx.to_numpy() == 1.0]).value_counts().sort_index(),
                    "siatka": pd.Series(rk[B.sx.to_numpy() != 1.0]).value_counts().sort_index()}).to_string())
print(f"czas {time.time()-T30:.0f}s")
