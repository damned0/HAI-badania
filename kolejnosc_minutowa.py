#!/usr/bin/env python3
"""KTO NAPRAWDE BYL PIERWSZY W GODZINIE WYPELNIENIA (2026-10-14, dogrywka do ogon_i_osie.py czesc 2).

Na swiecach godzinowych kilka wypelnien w tej samej godzinie ma remis, a symulacja rozstrzygala go kolejnoscia
zlozenia zlecen. Przy pulapie 1000 odpada ~20% wypelnien, wiec remis decyduje o wyniku: przydzial po randze
rozstepu dal +520 zamiast +376. Tu remis rozstrzyga PRAWDZIWA minuta pierwszego dotkniecia limitu (1m Binance,
data.binance.vision), czyli "kto pierwszy, ten lepszy" — tak, jak dzialaloby to na gieldzie.
Model A, saldo/pulap 1000, 98 granych, surowo. SNP i SNP+siatka.
"""
import inspect, io, os, zipfile, urllib.request
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd
import pomysly_krach as p

KAT = "/tmp/claude-0/-root-ProjektHAI/d0ab66b8-17c0-4ede-8590-1a5f17719aaa/scratchpad/m1"
URL = "https://data.binance.vision/data/futures/um/daily/klines/{s}USDT/1m/{s}USDT-1m-{d}.zip"
OST = 0.0005
ZD = []          # zdarzenia: (godzina, j, limit, noga)
MIN = {}         # (godzina, j, noga) -> minuta pierwszego dotkniecia (0..59), brak = 30

ORYG = p.zdarzenie


def zdarzenie(t, j, typ, S, ost, anul=10 ** 9):
    e = ORYG(t, j, typ, S, ost, anul)
    if e:
        ZD.append((e[0], j, e[3], 1))
        if e[1]: ZD.append((e[1], j, e[4], 2))
    return e


p.zdarzenie = zdarzenie
src = inspect.getsource(p.graj)
for a, b in (("heapq.heappush(kol, (e[0], sek, 0, e))", "heapq.heappush(kol, (e[0] + MIN.get((e[0], e[2], 1), 30) / 60.0, sek, 0, e))"),
             ("heapq.heappush(kol, (e[1], sek - 1, 1, e))", "heapq.heappush(kol, (e[1] + MIN.get((e[1], e[2], 2), 30) / 60.0, sek - 1, 1, e))")):
    assert src.count(a) >= 1, a
    src = src.replace(a, b)
p.MIN = MIN
ORYG_GRAJ = p.graj
exec(src, p.__dict__)
GRAJ_MIN = p.graj


def pobierz_dzien(arg):
    s, d = arg
    f = f"{KAT}/{s}_{d}.parquet"
    if os.path.exists(f): return
    try:
        with urllib.request.urlopen(URL.format(s=s, d=d), timeout=60) as r: raw = r.read()
        z = zipfile.ZipFile(io.BytesIO(raw)); x = pd.read_csv(z.open(z.namelist()[0]), header=None, usecols=[0, 3])
        if not str(x.iloc[0, 0]).isdigit(): x = x.iloc[1:]
        x = x.astype(float); x.columns = ["czas", "low"]; x.to_parquet(f, index=False)
    except Exception as e:
        pd.DataFrame({"czas": [], "low": []}).to_parquet(f, index=False)


def main():
    os.makedirs(KAT, exist_ok=True)
    D = pd.read_parquet(p.SWIECE); D["timestamp"] = pd.to_datetime(D.timestamp); D = D[D.grana]
    S = p.przygotuj(D); n = S["c"].shape[0]; idx = S["idx"]; kol = sorted(D.sym.unique()); dni = (idx[-1] - idx[320]).days
    Z = p.zlecenia(S, np.full(n, 3)); Zs = p.zlecenia(S, np.full(n, 3), siatka=True)
    ST = {1: (50.0, 100.0), 0: (50.0, 100.0), 2: (50.0, 100.0)}; STs = dict(ST); STs[0] = (25.0, 50.0)
    # zbierz zdarzenia (oba zestawy zlecen) i pobierz 1m dla ich dni
    p.graj(Zs, S, OST, stawki=STs, surowo=True); p.graj(Z, S, OST, stawki=ST, surowo=True)
    ev = list(set(ZD))
    dni_pob = sorted({(kol[j], f"{idx[h]:%Y-%m-%d}") for h, j, _, _ in ev})
    print(f"zdarzen wypelnienia {len(ev)}, plikow 1m do pobrania {len(dni_pob)}", flush=True)
    with ThreadPoolExecutor(8) as ex: list(ex.map(pobierz_dzien, dni_pob))
    brak = 0; m1 = {}
    for h, j, lim, noga in ev:
        s, d = kol[j], f"{idx[h]:%Y-%m-%d}"
        if (s, d) not in m1: m1[(s, d)] = pd.read_parquet(f"{KAT}/{s}_{d}.parquet")
        x = m1[(s, d)]; a = idx[h].value // 10 ** 6
        x = x[(x.czas >= a) & (x.czas < a + 3600_000)]
        hit = x[x.low <= lim * (1 - OST)]
        if len(hit): MIN[(h, j, noga)] = int((hit.czas.iloc[0] - a) // 60_000)
        else: brak += 1
    print(f"minuta znaleziona dla {len(MIN)} z {len(ev)} zdarzen (brak 1m albo brak dotkniecia w 1m: {brak} -> minuta 30)\n", flush=True)

    def opis(w):
        a = np.array(w["pnl_lista"])
        dz = pd.Series([x[2] for x in w["pozycje"]], index=idx[np.minimum([x[0] for x in w["pozycje"]], n - 1)].normalize())
        g10 = dz.groupby(level=0).sum().sort_values().iloc[:10].sum()
        lt = "/".join(f"{v:+.0f}" for v in w["lata"].values)
        return (f"na rok {w['u'] / dni * 365.25:>+5.0f}, traf. {w['tr']:.1%}, wejsc/d {w['txpd']:.2f}, PF {a[a > 0].sum() / max(1e-9, -a[a < 0].sum()):.2f}, "
                f"10 najg. dni {g10:+.0f}, spadek {w['ou']:+.0f}, lata {lt}")

    ap = S["ap"]
    for nazwa, ZZ, st in (("SNP", Z, ST), ("SNP+siatka", Zs, STs)):
        print(f"{nazwa}:")
        p.graj = ORYG_GRAJ
        print(f"  remis po kolejnosci zlozenia (dotychczas)  {opis(p.graj(ZZ, S, OST, stawki=st, surowo=True))}", flush=True)
        print(f"  remis po randze rozstepu                   {opis(p.graj(sorted(ZZ, key=lambda z: -ap[z[0], z[1]]), S, OST, stawki=st, surowo=True))}", flush=True)
        p.graj = GRAJ_MIN
        print(f"  KTO PIERWSZY (minuta 1m) = rzeczywistosc   {opis(p.graj(ZZ, S, OST, stawki=st, surowo=True))}", flush=True)
        print(f"  minuta, a przy tej samej minucie ranga     {opis(p.graj(sorted(ZZ, key=lambda z: -ap[z[0], z[1]]), S, OST, stawki=st, surowo=True))}", flush=True)


if __name__ == "__main__":
    main()
