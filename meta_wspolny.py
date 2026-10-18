#!/usr/bin/env python3
"""JEDEN META-MODEL NA WSZYSTKIE SYSTEMY (2026-10-18). Czy model wspolny dla FNL / DOC / DEV (wypelnienia z symulacji,
200 monet z wycofanymi, 2023-01..2026-10) wie, ktore wejscia beda lepsze — i czy da sie to SPIENIEZYC:
filtrem (odrzucenie najgorzej ocenionych) albo stawka (wieksza przy wysokiej ocenie).

SYSTEMY (model A: dolek 0,05% pod limitem, koszt 0,0885%/transakcje, kazda moneta osobno, po wyjsciu od razu nowe zlecenie):
  FNL  12% pod zamknieciem swiecy 5m, wazne 4 h, trzymanie 12 h   (z pliku meta_fnl.parquet, liczone na 5m na VPS)
  DOC  16% pod zamknieciem swiecy 1h, wazne 24 h, trzymanie 24 h  (bez sygnalu doktryny — sama glebokosc)
  DEV  16% / 24 h / 48 h                                           (jw.)
CECHY tylko z OSTATNIEJ ZAMKNIETEJ godziny w chwili POSTAWIENIA zlecenia (nie wypelnienia — przeciek chwili).
PODZIAL: uczenie na wypelnieniach zamknietych przed 2024-11-29, ocena na postawionych od 2024-12-01.
PROGI biezace: kwantyle ocen wypelnien z ostatnich 60 dni przed postawieniem (przyczynowo); na start progi z uczenia.\n(wersja 1 brala progi z innego modelu -> filtr -20% odcinal ~2/3 wejsc; poprawione 18.10)
PORTFEL: osobny dla kazdego systemu, stawka bazowa 50, pulap zaangazowania 1000.
KONTROLA: te same decyzje (mnozniki / odrzucenia) rozdane losowo miedzy wypelnienia TEGO SAMEGO dnia i systemu, 200 losowan.
Porownanie: model wspolny vs osobny model dla kazdego systemu.
"""
import time
import numpy as np, pandas as pd
import lightgbm as lgb

T0 = time.time()
KOSZT, OST = 0.0885, 0.0005
POL = pd.Timestamp("2024-12-01")
EMB = POL - pd.Timedelta(days=2)
HMS = 3_600_000
LOS = 200
P = dict(n_estimators=300, learning_rate=0.03, num_leaves=15, min_child_samples=200, subsample=0.8, subsample_freq=1,
         colsample_bytree=0.8, reg_lambda=5.0, random_state=7, verbose=-1)

# ---------------- swiece godzinowe i cechy ----------------
D = pd.read_parquet("swiece_200.parquet"); D["timestamp"] = pd.to_datetime(D.timestamp)
pv = lambda k: D.pivot(index="timestamp", columns="sym", values=k).sort_index().astype("float64")
C, Hh, L, V = pv("close"), pv("high"), pv("low"), pv("volume")
idx = C.index; kol = list(C.columns); J = {s: j for j, s in enumerate(kol)}
Cf = C.ffill()
F = {}
for k in (1, 4, 24, 168):
    F[f"r{k}"] = (C / C.shift(k) - 1) * 100
F["rozst14"] = ((Hh - L) / C).rolling(14, min_periods=10).mean() * 100
F["ranga_rozst"] = F["rozst14"].rank(axis=1, pct=True)
F["nad168"] = (C / C.rolling(168, min_periods=120).mean() - 1) * 100
F["od_szczytu168"] = (C / Hh.rolling(168, min_periods=120).max() - 1) * 100
d1 = C.diff(); up = d1.clip(lower=0).ewm(alpha=1 / 14, min_periods=14).mean(); dn = (-d1.clip(upper=0)).ewm(alpha=1 / 14, min_periods=14).mean()
F["rsi14"] = 100 - 100 / (1 + up / dn.replace(0, np.nan))
qv = V * C
F["obrot_1h"] = qv / qv.rolling(168, min_periods=100).mean().shift(1)
F["obrot_24h"] = qv.rolling(24).sum() / (qv.rolling(168, min_periods=100).mean().shift(24) * 24)
F["ranga_r24"] = F["r24"].rank(axis=1, pct=True)
F["wiek_h"] = np.log1p(C.notna().cumsum())
RY = {"rynek_r24": F["r24"].median(axis=1), "rynek_r4": F["r4"].median(axis=1), "szer_spadek24": (F["r24"] < 0).mean(axis=1),
      "btc_r24": F["r24"]["BTC"] if "BTC" in kol else F["r24"].median(axis=1),
      "rynek_rozst": F["rozst14"].median(axis=1)}
FA = {k: v.to_numpy() for k, v in F.items()}
RA = {k: v.to_numpy() for k, v in RY.items()}
NAZWY = list(FA) + list(RA) + ["godz", "dzien_tyg", "sys_fnl", "sys_doc", "sys_dev"]
print(f"swiece: {len(kol)} monet, {idx[0]:%Y-%m-%d}..{idx[-1]:%Y-%m-%d}, cechy {len(NAZWY)} ({time.time() - T0:.0f} s)", flush=True)

# ---------------- wypelnienia ----------------
def godzinowe(d, W, Hd, nazwa):
    lo_all, cl_all = L.to_numpy(), Cf.to_numpy(); ms = idx.as_unit("ms").asi8; out = []
    for j in range(len(kol)):
        lo, cl = lo_all[:, j], cl_all[:, j]; n = len(cl); t = int(np.argmax(np.isfinite(C.iloc[:, j].to_numpy())))
        while t < n - W - 1:
            c0 = cl[t]
            if not np.isfinite(c0): t += 1; continue
            lim = c0 * (1 - d); okno = lo[t + 1:t + W + 1] <= lim * (1 - OST)
            k = int(np.argmax(okno))
            if not okno[k]: t += W; continue
            tf = t + 1 + k; ex = tf + Hd
            if ex >= n: break
            out.append((kol[j], ms[t] + HMS, ms[tf], ms[ex] + HMS, (cl[ex] / lim - 1) * 100 - KOSZT, t))
            t = ex
    E = pd.DataFrame(out, columns=["sym", "t_post", "t_fill", "t_exit", "ret", "h"]); E["sys"] = nazwa
    return E

E1 = pd.read_parquet("meta_fnl.parquet")[["sym", "t_post", "t_fill", "t_exit", "ret"]]
E1 = E1[E1.sym.isin(J)].copy(); E1["sys"] = "FNL"
pos = idx.get_indexer(pd.to_datetime((E1.t_post // HMS) * HMS - HMS, unit="ms"))   # ostatnia ZAMKNIETA godzina
E1["h"] = pos; E1 = E1[E1.h >= 0]
E = pd.concat([E1, godzinowe(0.16, 24, 24, "DOC"), godzinowe(0.16, 24, 48, "DEV")], ignore_index=True)
E["j"] = E.sym.map(J)
X = np.column_stack([FA[k][E.h.to_numpy(), E.j.to_numpy()] for k in FA] + [RA[k][E.h.to_numpy()] for k in RA] +
                    [idx[E.h.to_numpy()].hour.to_numpy(), idx[E.h.to_numpy()].dayofweek.to_numpy(),
                     (E.sys == "FNL").to_numpy(), (E.sys == "DOC").to_numpy(), (E.sys == "DEV").to_numpy()]).astype("float64")
E["tp"] = pd.to_datetime(E.t_post, unit="ms"); E["te"] = pd.to_datetime(E.t_exit, unit="ms"); E["dzien"] = E.tp.dt.normalize()
y = E.ret.clip(-30, 30).to_numpy()
tr = (E.te < EMB).to_numpy(); te = (E.tp >= POL).to_numpy()
print(f"wypelnienia: " + ", ".join(f"{s} {int((E.sys == s).sum())} (ucz. {int(((E.sys == s) & tr).sum())}, ocena {int(((E.sys == s) & te).sum())})"
                                   for s in ("FNL", "DOC", "DEV")) + f" ({time.time() - T0:.0f} s)\n", flush=True)


# ---------------- model i progi ----------------
def ucz(maska):
    m = lgb.LGBMRegressor(**P); m.fit(X[maska], y[maska]); return m


def progi_i_wynik(maska_sys):
    """model na uczeniu (maska_sys & tr), progi z modelu na pierwszych 80% uczenia -> ostatnie 20%; zwraca score na ocenie i progi"""
    i_tr = np.nonzero(maska_sys & tr)[0]; i_tr = i_tr[np.argsort(E.t_post.to_numpy()[i_tr])]
    cut = int(len(i_tr) * 0.8); a = np.zeros(len(E), bool); a[i_tr[:cut]] = True
    m80 = ucz(a); s20 = m80.predict(X[i_tr[cut:]])
    sys20 = E.sys.to_numpy()[i_tr[cut:]]
    pr = {s: np.quantile(s20[sys20 == s], [0.2, 1 / 3, 0.4, 2 / 3]) for s in np.unique(sys20)}
    m = ucz(maska_sys & tr); sc = np.full(len(E), np.nan); sc[te] = m.predict(X[te])
    return sc, pr, m


# ---------------- portfel ----------------
def portfel(tf, tx, r, mult):
    o = np.argsort(tf, kind="stable"); otw = []; zaang = 0.0; wyn = []
    import heapq
    for i in o:
        while otw and otw[0][0] <= tf[i]:
            _, st_ = heapq.heappop(otw); zaang -= st_
        st = 50.0 * mult[i]
        if st <= 0 or zaang + st > 1000 + 1e-9: continue
        heapq.heappush(otw, (tx[i], st)); zaang += st; wyn.append((tx[i], r[i] / 100 * st))
    wyn.sort(); a = np.array([w[1] for w in wyn]); t = pd.to_datetime([w[0] for w in wyn], unit="ms")
    kap = np.cumsum(a); dd = (kap - np.maximum.accumulate(np.concatenate([[0.0], kap]))[1:]).min()
    dni = (t.max() - POL).days
    lata = pd.Series(a, index=t.year).groupby(level=0).sum()
    return dict(rok=a.sum() / dni * 365.25, txpd=len(a) / dni, tr=(a > 0).mean(), pf=a[a > 0].sum() / max(1e-9, -a[a < 0].sum()),
                dd=dd, lata=lata)


def opis(w):
    return (f"na rok {w['rok']:+6.0f}, wejsc/d {w['txpd']:4.2f}, traf. {w['tr']:5.1%}, PF {w['pf']:4.2f}, spadek {w['dd']:+5.0f}, "
            f"lata {' / '.join(f'{k}: {v:+.0f}' for k, v in w['lata'].items())}")


def progi_biezace(sc, tp, tf, q0):
    """PROGI PRZYCZYNOWE: dla zlecenia postawionego w chwili tp — kwantyle ocen wypelnien z ostatnich 60 dni,
    ktore wypelnily sie PRZED tp (ich ocena i fakt wypelnienia sa wtedy znane). Za malo (<30) -> progi z uczenia."""
    o = np.argsort(tf); tfs, scs = tf[o], sc[o]; Q = np.empty((len(sc), 4))
    for i in range(len(sc)):
        a = np.searchsorted(tfs, tp[i] - 60 * 86_400_000); b = np.searchsorted(tfs, tp[i])
        Q[i] = np.quantile(scs[a:b], [0.2, 1 / 3, 0.4, 2 / 3]) if b - a >= 30 else q0
    return Q


def warianty(sc, Q):
    return {"FILTR -20%": np.where(sc < Q[:, 0], 0.0, 1.0),
            "FILTR -40%": np.where(sc < Q[:, 2], 0.0, 1.0),
            "STAWKA 0,5/1/2": np.where(sc < Q[:, 1], 0.5, np.where(sc > Q[:, 3], 2.0, 1.0)),
            "STAWKA x2 gora": np.where(sc > Q[:, 3], 2.0, 1.0)}


def ocena(sc_all, pr, etyk):
    rng = np.random.default_rng(11)
    print(f"=== {etyk}")
    for s in ("FNL", "DOC", "DEV"):
        m = te & (E.sys == s).to_numpy(); Es = E[m]; sc = sc_all[m]
        tf, tx, r = Es.t_fill.to_numpy(), Es.t_exit.to_numpy(), Es.ret.to_numpy()
        rho = pd.Series(sc).corr(pd.Series(r), method="spearman")
        ter = pd.qcut(pd.Series(sc).rank(method="first"), 3, labels=False).to_numpy()
        print(f"--- {s}: {m.sum()} wypelnien w ocenie | zgodnosc rang ocena~wynik {rho:+.3f} | sr wynik tercyli dol/srodek/gora "
              f"{r[ter == 0].mean():+.2f} / {r[ter == 1].mean():+.2f} / {r[ter == 2].mean():+.2f}% | traf. {np.mean(r[ter == 0] > 0):.0%} / {np.mean(r[ter == 2] > 0):.0%}")
        w0 = portfel(tf, tx, r, np.ones(len(r)))
        print(f"  BAZA (wszystko, 50)      {opis(w0)}")
        grupy = pd.Series(np.arange(len(r))).groupby(Es.dzien.to_numpy()).apply(lambda x: x.to_numpy()).tolist()
        Q = progi_biezace(sc, Es.t_post.to_numpy(), tf, pr[s])
        for nazwa, mult in warianty(sc, Q).items():
            if nazwa.startswith("FILTR"): print(f"    ({nazwa}: odrzucone {np.mean(mult == 0):.0%} wypelnien)")
            w = portfel(tf, tx, r, mult); L_ = []
            for _ in range(LOS):
                mm = mult.copy()
                for g in grupy:
                    if len(g) > 1: mm[g] = mult[rng.permutation(g)]
                L_.append(portfel(tf, tx, r, mm)["rok"])
            L_ = np.array(L_)
            print(f"  {nazwa:<24} {opis(w)} | losowo sr {L_.mean():+.0f} -> pobite {np.mean(w['rok'] > L_):.0%} | wobec bazy {w['rok'] - w0['rok']:+.0f}", flush=True)
    print(f"({time.time() - T0:.0f} s)\n", flush=True)


sc_w, pr_w, m_w = progi_i_wynik(np.ones(len(E), bool))
ocena(sc_w, pr_w, "MODEL WSPOLNY (jeden na FNL + DOC + DEV)")
imp = pd.Series(m_w.booster_.feature_importance("gain"), index=NAZWY).sort_values(ascending=False)
print("najwazniejsze cechy modelu wspolnego (udzial w zysku podzialow): " + ", ".join(f"{k} {v / imp.sum():.0%}" for k, v in imp.head(10).items()) + "\n")
sc_o = np.full(len(E), np.nan); pr_o = {}
for s in ("FNL", "DOC", "DEV"):
    ms_ = (E.sys == s).to_numpy(); sc_s, pr_s, _ = progi_i_wynik(ms_); sc_o[ms_ & te] = sc_s[ms_ & te]; pr_o[s] = pr_s[s]
ocena(sc_o, pr_o, "MODELE OSOBNE (jeden na kazdy system) — porownanie")
print(f"koniec ({time.time() - T0:.0f} s)")
