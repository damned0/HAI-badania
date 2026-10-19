#!/usr/bin/env python3
"""ZBR NA GIELDZIE: ZLECENIA WIRTUALNE + STREFA ZBLIZENIA (2026-10-19, "przy limicie blokujemy kapital i za ch... nie
wystawisz 190 zlecen po 100$, bo nie ma takiego salda").

Na zywo ZBR nie moze trzymac na Gate ~190 zlecen limit (depozyt blokowany przez zlecenia oczekujace; w krachu wypelnia sie
wszystkie naraz, ponad pulap). Plan: zlecenia trzymane u siebie, na gielde idzie limit dopiero gdy cena wejdzie w STREFE
z% nad limitem (i jest wolne miejsce pod pulapem); zdjecie, gdy cena odejdzie wyzej niz 2z nad limit (histereza).

Pytanie 1: ile wypelnien gubimy, bo cena przeleciala przez strefe do limitu za szybko (zlecenie nie zdazylo)?
  Swiece 1m Binance (data.binance.vision). Zlecenie na gieldzie od minuty PO pierwszej minucie, w ktorej dolek <= limit x (1+z)
  (wykrycie na zamknieciu minuty — ostroznie; WebSocket bylby szybszy). Wypelnienie = minuta z dolkiem <= limit x (1-ost)
  (model C), pozniejsza niz wejscie w strefe i bez wyjscia ponad 2z miedzy nimi. Gdy pierwsze dotkniecie przepadlo,
  liczy sie kolejne dotkniecie w waznosci zlecenia (zlecenie juz stoi). Wynik pozycji bez zmian (przyblizenie).
  Potem portfel ZBR jak live (10%, 10 poz., bezpieczniki) BEZ zgubionych nog -> ile kosztuje strefa z.
Pytanie 2: ile zlecen stoi NARAZ na gieldzie przy strefie z (z godzin 1h, monety, ktorych dolek godziny wszedl w strefe
  dowolnego zywego zlecenia ZBR) -> depozyt blokowany przy dzwigni x1/x3/x5/x10 (100 USDT na zlecenie).
Okres: doktryny DEV 14%/48 h, SNP 2,0, FNL 12%/12 h 2023-01..2026-10; hybryda limit 1,0/1 h tylko 2025-02..2026-08.
Wynik w PLN przy 10 000 (x10). SZYBKO=1: test dymny (kilka miesiecy).
"""
import io, os, sys, zipfile, urllib.request
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd
os.environ.setdefault("TYLKO_P5", "1")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import zbr_wfv_doktryn as W
z, cd, m5 = W.z, W.cd, W.m5
KAT = os.environ.get("M1HL", os.path.join(os.path.dirname(os.path.abspath(__file__)), "m1hl"))
URL = "https://data.binance.vision/data/futures/um/daily/klines/{s}USDT/1m/{s}USDT-1m-{d}.zip"
SYG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sygnaly_LXCpERH_srednia.parquet")
STREFY = (0.02, 0.03, 0.05, 0.08)
SZYBKO = os.environ.get("SZYBKO") == "1"
MS_H, MS_M = 3_600_000, 60_000


def pobierz(arg):
    s, d = arg
    f = f"{KAT}/{s}_{d}.parquet"
    if os.path.exists(f): return
    try:
        with urllib.request.urlopen(URL.format(s=s, d=d), timeout=60) as r: raw = r.read()
        zf = zipfile.ZipFile(io.BytesIO(raw)); x = pd.read_csv(zf.open(zf.namelist()[0]), header=None, usecols=[0, 2, 3])
        if not str(x.iloc[0, 0]).isdigit(): x = x.iloc[1:]
        x = x.astype(float); x.columns = ["czas", "high", "low"]; x.to_parquet(f, index=False)
    except Exception:
        pd.DataFrame({"czas": [], "high": [], "low": []}).to_parquet(f, index=False)


_M1 = {}
def minuty(s, od_ms, do_ms):
    """(czas, high, low) minut z przedzialu [od, do)"""
    dni = pd.date_range(pd.Timestamp(od_ms, unit="ms").normalize(), pd.Timestamp(do_ms - 1, unit="ms").normalize(), freq="D")
    cz = []
    for d in dni:
        k = (s, f"{d:%Y-%m-%d}")
        if k not in _M1:
            f = f"{KAT}/{k[0]}_{k[1]}.parquet"
            _M1[k] = pd.read_parquet(f).to_numpy() if os.path.exists(f) else np.empty((0, 3))
        cz.append(_M1[k])
    a = np.concatenate(cz) if cz else np.empty((0, 3))
    a = a[(a[:, 0] >= od_ms) & (a[:, 0] < do_ms)] if len(a) else a
    return a


def los_nogi(s, limit, ost, z_, pl_ms, fill_ms, do_ms):
    """True = noga wypelniona przy strefie z_, False = zgubiona, None = brak danych 1m (liczymy jak wypelniona)"""
    a = minuty(s, max(pl_ms, fill_ms - 24 * MS_H), do_ms)
    if not len(a): return None
    t, hi, lo = a[:, 0], a[:, 1], a[:, 2]
    thr, wej, wyj = limit * (1 - ost), limit * (1 + z_), limit * (1 + 2 * z_)
    dot = np.nonzero((lo <= thr) & (t >= fill_ms - MS_H))[0]          # dotkniecia od godziny (5m: swiecy) wypelnienia
    if not len(dot): return None
    stoi = False                                                       # czy zlecenie stoi na gieldzie na poczatku minuty i
    for i in range(len(t)):
        if stoi and lo[i] <= thr and t[i] >= fill_ms - MS_H:
            return True
        if hi[i] > wyj: stoi = False                                   # cena odeszla — zlecenie zdjete (koniec minuty)
        if lo[i] <= wej: stoi = True                                   # weszla w strefe — wysylamy (od nastepnej minuty)
    return False


def przygotuj(strefy=STREFY):
    """nogi-kandydaci z czasem wystawienia/waznosci + los kazdej nogi przy strefach (wspolne z zbr_dokladnie.py)"""
    os.makedirs(KAT, exist_ok=True)
    D, S, kol, idx = cd.wczytaj("98"); n = S["c"].shape[0]; K3 = np.full(n, 3); h_, l_, c_ = S["h"], S["l"], S["c"]
    Z = cd.zlecenia(S, K3); Zd = cd.zlecenia(S, K3, siatka=True)
    ost, ostf = 0.01, 0.0075
    t0 = idx[0].value // 10 ** 6
    hms = lambda hh: t0 + int(round(hh * MS_H))
    od = 320 if not SZYBKO else n - 24 * 120
    # --- nogi z czasem wystawienia i waznosci (doktryny: decyzja na zamknieciu t -> zlecenie od t+1, 24 h)
    P = []
    for sys_, Zl, tryb, d, H, st in (("DEV", Zd, "proc", 0.14, 48, (25, 50)), ("SNP", Z, "atr", 2.0, 24, (50, 100))):
        nog = W.nogi_dok(S, Zl, tryb, d, H, ost, sys_, 50, 100, st)
        for e in nog:                                                  # t0 = godzina decyzji, zlecenie zyje t0+1 .. koniec
            tw1 = int(np.floor(e["t1"]))
            e.update(pl1=e["t0"] + 1, do1=e["do"], fill1=tw1)
            if e["t2"] is not None:
                tw2 = int(np.floor(e["t2"])); e.update(pl2=e["t0"] + 1, do2=e["do"], fill2=tw2)
        P += nog
    nf = W.nogi_fnl(S, kol, idx, ostf, 0.12, 144)
    for e in nf:                                                       # FNL: swieca 5m wypelnienia, zlecenie zylo <= 4 h
        e.update(pl1=e["t1"] - 4, do1=e["t1"] + 5 / 60, fill1=e["t1"], f5=True)
    P += nf
    # hybryda (2025-02..2026-08): limit 1,0 rozstepu pod zamknieciem swiecy sygnalu, wazny 1 h
    d_ = pd.read_parquet(SYG); J = {s: j for j, s in enumerate(kol)}; ti = idx.get_indexer(pd.to_datetime(d_._t))
    roz = pd.DataFrame(h_ - l_).rolling(14, min_periods=10).mean().to_numpy()
    for s, t in zip(d_.symbol, ti):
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
        P.append(dict(sys="HYB", j=j, t1=f + 0.5, wyj=f + kk + 1.0, r1=(wy / lim - 1) * 100 - 0.0885, ce1=lim, w1=25.0, t2=None,
                      m1=(sl / lim - 1) * 100, pl1=t + 1, do1=t + 2, fill1=f, ost=o_))
    P = [e for e in P if e["t1"] >= od]
    print(f"=== ZBR NA GIELDZIE — strefa zblizenia, {len(P)} nog-kandydatow (przed pulapem), {idx[od]:%Y-%m-%d}..{idx[-1]:%Y-%m-%d}", flush=True)
    # --- swiece 1m potrzebne do nog (dzien wypelnienia + poprzedni)
    potrzeba = set()
    for e in P:
        for nr in ("1", "2"):
            if f"fill{nr}" not in e: continue
            for hh in (e[f"fill{nr}"] - 24, e[f"fill{nr}"], e[f"do{nr}"]):
                potrzeba.add((kol[e["j"]], f"{pd.Timestamp(hms(max(hh, 0)), unit='ms'):%Y-%m-%d}"))
    print(f"  pobieram {len(potrzeba)} dni swiec 1m...", flush=True)
    with ThreadPoolExecutor(12) as ex: list(ex.map(pobierz, sorted(potrzeba)))
    # --- los kazdej nogi przy kazdej strefie
    LOS = {zz: [] for zz in strefy}; brak = 0
    for e in P:
        s = kol[e["j"]]; o_ = e.get("ost", ostf if e.get("f5") else ost)
        for zz in strefy:
            r1 = los_nogi(s, e["ce1"], o_, zz, hms(e["pl1"]), hms(e["fill1"]), hms(e["do1"]))
            r2 = (los_nogi(s, e["ce2"], o_, zz, hms(e["pl2"]), hms(e["fill2"]), hms(e["do2"])) if e.get("t2") is not None else None)
            LOS[zz].append((r1, r2))
        brak += LOS[strefy[0]][-1][0] is None
    print(f"  brak danych 1m dla {brak}/{len(P)} nog (liczone jak wypelnione)\n", flush=True)
    return dict(P=P, LOS=LOS, S=S, kol=kol, idx=idx, n=n, od=od, Z=Z, Zd=Zd, c_=c_, l_=l_, h_=h_)


def main():
    L = przygotuj()
    P, LOS, S, kol, idx, n, od, Z, Zd, c_, l_ = (L[k] for k in ("P", "LOS", "S", "kol", "idx", "n", "od", "Z", "Zd", "c_", "l_"))
    pln = lambda x: f"{x * 10:+,.0f}".replace(",", " ")
    BZ = dict(dzienny=0.08, dd=[(0.15, 0.5), (0.25, 0.25)])
    print("--- PYTANIE 1: zgubione wypelnienia (wszystkie nogi-kandydaci, przed pulapem)")
    for zz in STREFY:
        for zr in ("DEV", "SNP", "FNL", "HYB"):
            ii = [k for k, e in enumerate(P) if e["sys"] == zr]
            if not ii: continue
            r1 = [LOS[zz][k][0] for k in ii]; zg = [k for k in ii if LOS[zz][k][0] is False]
            wz = np.array([P[k]["r1"] for k in zg]) if zg else np.array([0.0])
            wsz = np.array([P[k]["r1"] for k in ii])
            print(f"  strefa {zz:.0%} {zr}: zgubione {len(zg)}/{len(ii)} ({len(zg) / len(ii):.1%}); sr. wynik zgubionych {wz.mean():+.2f}% "
                  f"wobec wszystkich {wsz.mean():+.2f}% (zgubione to {'NAJLEPSZE' if wz.mean() > wsz.mean() else 'slabsze'} knoty)", flush=True)
    print("--- portfel ZBR jak live (10%, 10 poz., bezpieczniki), model C, bez zgubionych nog")
    okna = [("doktryny 2023-26", ["DEV", "SNP", "FNL"], od, n), ("ZBR z hybryda 2025-02..2026-08", ["DEV", "SNP", "FNL", "HYB"],
             int(idx.get_indexer([pd.Timestamp("2025-02-24")])[0]), int(idx.get_indexer([pd.Timestamp("2026-08-18")])[0]))]
    for nazwa, ss, a, b in okna:
        if a < od: a = od
        w0 = z.graj(P, S, idx, ss, 1000, 10.0, 1, False, a, b, max_poz=10, hyb_blok=(30, 2), bezp=BZ)
        print(f"  [{nazwa}] bez strefy (wszystko na gieldzie): na rok {pln(w0['rok'])} | WR {w0['tr']:.1%} TxPD {w0['txpd']:.2f} | spadek {w0['dd_ch']:.1f}%", flush=True)
        for zz in STREFY:
            Pz = []
            for e, (r1, r2) in zip(P, LOS[zz]):
                if r1 is False: continue
                e2 = dict(e)
                if r2 is False: e2["t2"] = None
                Pz.append(e2)
            w = z.graj(Pz, S, idx, ss, 1000, 10.0, 1, False, a, b, max_poz=10, hyb_blok=(30, 2), bezp=BZ)
            print(f"  [{nazwa}] strefa {zz:.0%}: na rok {pln(w['rok'])} ({(w['rok'] / w0['rok'] - 1) * 100:+.0f}%) | WR {w['tr']:.1%} "
                  f"TxPD {w['txpd']:.2f} | spadek {w['dd_ch']:.1f}% | lata {' / '.join(pln(v) for v in w['lata'].values)}", flush=True)
    # --- PYTANIE 2: ile zlecen naraz na gieldzie (z godzin 1h)
    print("\n--- PYTANIE 2: zlecenia stojace NARAZ na gieldzie (monety, ktorych dolek godziny wszedl w strefe zywego zlecenia ZBR)")
    zywe = []                                                          # (j, od godz, do godz, limit)
    for t, j, typ, anul in Zd:
        if t < od or not np.isfinite(c_[t, j]): continue
        zywe.append((j, t + 1, min(t + 25, anul, n), c_[t, j] * (1 - 0.14)))
    for t, j, typ, anul in Z:
        if t < od or not (np.isfinite(c_[t, j]) and np.isfinite(S["atr"][t, j])): continue
        zywe.append((j, t + 1, min(t + 25, anul, n), c_[t, j] - 2.0 * S["atr"][t, j]))
    for zz in STREFY:
        M = np.zeros((n, len(kol)), bool)
        for j, a, b, lim in zywe:
            if b > a: M[a:b, j] |= l_[a:b, j] <= lim * (1 + zz)
        ref = np.vstack([np.full((1, len(kol)), np.nan), c_[:-1]])     # FNL: limit 12% pod cena ~ z poprzedniej godziny
        M |= np.nan_to_num(l_ <= ref * 0.88 * (1 + zz), nan=False).astype(bool)
        cnt = M[od:].sum(1)
        q = np.percentile(cnt, [50, 90, 99]); mx = cnt.max()
        print(f"  strefa {zz:.0%}: zlecen naraz mediana {q[0]:.0f}, 90% godzin <= {q[1]:.0f}, 99% <= {q[2]:.0f}, max {mx} "
              f"({idx[od + int(cnt.argmax())]:%Y-%m-%d %H}h) | depozyt na zlecenia (100 USDT) przy max: x1 {mx * 100:.0f}, "
              f"x3 {mx * 100 / 3:.0f}, x5 {mx * 100 / 5:.0f}, x10 {mx * 10:.0f} USDT; w 99% godzin x5 <= {q[2] * 20:.0f} USDT", flush=True)


if __name__ == "__main__":
    main()
