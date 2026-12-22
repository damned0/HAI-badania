#!/usr/bin/env python3
"""ZBR — BLOKADA MONET PO POMPIE I ZRZUCIE (2026-12-22, "Licz"; przypadek BTW 19.12). Baza = PRODUKCJA od 22.12 ~12:15:
DEV 60 h + rotacja, SHR 20% / DEV 35%. Moneta 'po pompie i zrzucie' w chwili t: w ostatnich 30 dniach urosla od dolka do szczytu
o >= X% (dolek PRZED szczytem) i teraz jest >= Y% pod tym szczytem. Takie wejscia DEV / SNP / obu sa pomijane.
t = f-1 (zamkniecie godziny przed wypelnieniem — ZBR moze wtedy zdjac zlecenie) oraz f-25 (przed wystawieniem).
Wybor 2023-24, sprawdzenie 2025-26, odpornosc 100 losowan, kontrola: tyle samo wejsc usunietych losowo (30 razy)."""
import os, time
src = open("zbr_sila.py").read()
exec(src.split("\ndef ranga(L):")[0])
TX["DEV"] = DEV0.assign(sx=1.0)
UB = dict(UB); UB["DEV"] = UB["DEV"] + 0.10; UB["SHR"] = 0.20
T16 = time.time(); pd.set_option("display.width", 300); pd.set_option("display.max_columns", 40)
mm0, _ = licz3("PRODUKCJA", UB, **POZ0)
print(f"produkcja SHR20/DEV35: {mm0['rocznie_proc']}% / {mm0['spadek_z_otwartymi']}% (oczekiwane ~123,8 / -20,0)", flush=True)

def stan(P, lag):
    """dla kazdego wejscia: (pompa % od dolka do szczytu w 30 d, zrzut % od szczytu) w chwili f-lag"""
    pm = np.full(len(P), np.nan); zr_ = np.full(len(P), np.nan)
    for i, (j, f) in enumerate(zip(P.j.to_numpy(), P.f.to_numpy())):
        t = f - lag
        if t < 720: continue
        w = c[t - 720:t + 1, j].astype(float)
        if np.isnan(w).mean() > 0.2 or not np.isfinite(w[-1]): continue
        k = int(np.nanargmax(w)); mx = w[k]; mn = np.nanmin(w[:k + 1])
        pm[i] = (mx / mn - 1) * 100; zr_[i] = (1 - w[-1] / mx) * 100
    return pm, zr_
ST = {(k, lag): stan(TX[k], lag) for k in ("DEV", "SNP") for lag in (1, 25)}
print(f"stany policzone ({time.time()-T16:.0f}s)", flush=True)

def blok(k, lag, X, Y):
    pm, zr_ = ST[(k, lag)]; return np.nan_to_num(pm) >= X, np.nan_to_num(zr_) >= Y
rok = lambda P: pd.to_datetime(np.asarray(idx)[P.f.to_numpy()]).year
print("\n=== ILE WEJSC TO TRAFIA I JAK ONE WYPADAJA (noga 1, %) ===")
for k in ("DEV", "SNP"):
    r = TX[k].r1.to_numpy(); ry = rok(TX[k])
    for X in (100, 150, 200):
        for Y in (30, 40, 50):
            a, b = blok(k, 1, X, Y); m = a & b
            if m.sum() == 0: continue
            print(f"{k} X{X} Y{Y}: n {m.sum():4d} ({m.mean():.1%}) sr {r[m].mean():+.2f} traf {(r[m] > 0).mean()*100:.0f}% | reszta sr {r[~m].mean():+.2f}"
                  f" traf {(r[~m] > 0).mean()*100:.0f}% | lata: " + " ".join(f"{y}:{m[ry == y].sum()}/{r[m & (ry == y)].mean():+.1f}" for y in LATA if m[ry == y].sum()), flush=True)

def wiersz(w, mk0, los=0, kontr=0):
    mm, _ = licz3(w, UB, maska=mk0, **POZ0)
    d = dict(wariant=w, usun=int(sum((~v).sum() for v in mk0.values())), rocznie=mm["rocznie_proc"], spadek=mm["spadek_z_otwartymi"],
             **{f"r{y}": mm[f"r{y}"] for y in LATA}, ucz=round((mm["r2023"] + mm["r2024"]) / 2, 1), spr=round((mm["r2025"] + mm["r2026"]) / 2, 1))
    if los:
        rng = np.random.default_rng(19); L_ = []
        for i in range(los):
            mk = {k_: (rng.random(len(v_)) >= 0.30) & mk0[k_] for k_, v_ in TX.items()}
            L_.append(licz3(w, UB, maska=mk, wycena=(i < 20), **POZ0)[0])
        L_ = pd.DataFrame(L_)
        d.update(los_p5=round(np.percentile(L_.rocznie_proc, 5), 1), los_med=round(L_.rocznie_proc.median(), 1),
                 spadek_med=round(L_.spadek_z_otwartymi.iloc[:20].median(), 1))
    if kontr:
        rng = np.random.default_rng(7); K = []
        for i in range(kontr):
            mk = {k_: rng.permutation(v_) for k_, v_ in mk0.items()}
            K.append(licz3("k", UB, maska=mk, **POZ0)[0]["rocznie_proc"])
        d.update(kontr_med=round(float(np.median(K)), 1), bije_los=f"{sum(d['rocznie'] > x for x in K)}/{kontr}")
    return d
PELNA = {k_: np.ones(len(v_), bool) for k_, v_ in TX.items()}
def maska(gdzie, lag, X, Y):
    mk = dict(PELNA)
    for k in gdzie:
        a, b = blok(k, lag, X, Y); mk[k] = ~(a & b)
    return mk
R = [wiersz("PRODUKCJA", PELNA)]
for lag in (1, 25):
    for gdzie in (("DEV",), ("SNP",), ("DEV", "SNP")):
        for X in (100, 150, 200):
            for Y in (30, 40, 50):
                R.append(wiersz(f"t-{lag} {'+'.join(gdzie)} pompa>={X}% zrzut>={Y}%", maska(gdzie, lag, X, Y)))
    print(f"  t-{lag} gotowe ({time.time()-T16:.0f}s)", flush=True)
D = pd.DataFrame(R); print("\n=== WSZYSTKIE (bez losowan) ==="); print(D.to_string(index=False), flush=True)
top = D.iloc[1:].sort_values("ucz", ascending=False).head(3).index.tolist()
R2 = [wiersz("PRODUKCJA", PELNA, los=100)]
for i in top:
    w = D.wariant[i]; p = w.split(); lag = int(p[0][2:]); gdzie = tuple(p[1].split("+"))
    X = int(p[2].split(">=")[1][:-1]); Y = int(p[3].split(">=")[1][:-1])
    R2.append(wiersz(w, maska(gdzie, lag, X, Y), los=100, kontr=30)); print(f"  {w} ({time.time()-T16:.0f}s)", flush=True)
print("\n=== NAJLEPSZE 3 NA 2023-24: ODPORNOSC I KONTROLA ==="); print(pd.DataFrame(R2).to_string(index=False), flush=True)
print(f"czas {time.time()-T16:.0f}s")
