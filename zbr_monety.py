#!/usr/bin/env python3
"""ZBR — WYNIK PRODUKCJI 22.12 ROZBITY NA MONETY (2026-12-24, do zakladki Moneta). Baza = PRODUKCJA: DEV 60 h + rotacja,
SHR 20% / DEV 35%. Z portfela (co faktycznie weszlo): kazde wejscie z moneta, koszykiem, czasem, wynikiem po kosztach i fundingu.
Wyjscie: zbr_monety_tx.csv (wszystkie wejscia) i zbr_monety_sum.csv (moneta x koszyk: wejsc, trafnosc, sredni %, wynik USD).
Plus sprawdzenie, czy trafnosc monety powtarza sie miedzy 2023-24 a 2025-26."""
import os, time
src = open("zbr_sila.py").read()
exec(src.split("\ndef ranga(L):")[0])
TX["DEV"] = DEV0.assign(sx=1.0)
UB = dict(UB); UB["DEV"] = UB["DEV"] + 0.10; UB["SHR"] = 0.20
mm, W = licz3("PRODUKCJA", UB, **POZ0)
print(f"produkcja SHR20/DEV35: {mm['rocznie_proc']}% / {mm['spadek_z_otwartymi']}% (oczekiwane ~124,1 / -20,0)", flush=True)
W = W.copy()
W["moneta"] = [kol[int(j)] for j in W.j]
W["wejscie"] = idx[W.f.to_numpy()]; W["wyjscie"] = idx[W.ex.to_numpy()]
W["proc"] = W.usd / W.wklad * 100
W["okres"] = np.where(W.wejscie.dt.year <= 2024, "2023-24", "2025-26")
W[["moneta", "zr", "wejscie", "wyjscie", "wklad", "usd", "proc", "okres"]].to_csv("zbr_monety_tx.csv", index=False)
G = W.groupby(["moneta", "zr"])
S = pd.DataFrame({"wejsc": G.usd.size(), "trafien": G.usd.apply(lambda s: int((s > 0).sum())),
                  "sredni_proc": G.proc.mean().round(2), "wynik_usd": G.usd.sum().round(2)}).reset_index()
S.to_csv("zbr_monety_sum.csv", index=False)
print(f"wejsc {len(W)}, monet {W.moneta.nunique()}, koszyki {W.zr.value_counts().to_dict()}")
pd.set_option("display.width", 250)
for zr_ in sorted(W.zr.unique()):
    X = W[W.zr == zr_]
    P = X.groupby(["moneta", "okres"]).usd.agg(n="size", t=lambda s: (s > 0).mean()).unstack("okres")
    ok = P.dropna()
    ok = ok[(ok[("n", "2023-24")] >= 5) & (ok[("n", "2025-26")] >= 5)]
    if len(ok) >= 10:
        k = np.corrcoef(ok[("t", "2023-24")], ok[("t", "2025-26")])[0, 1]
        print(f"{zr_}: monet z >=5 wejsciami w obu okresach {len(ok)}, korelacja trafnosci 2023-24 vs 2025-26 = {k:+.2f}")
    else:
        print(f"{zr_}: za malo monet do sprawdzenia powtarzalnosci ({len(ok)})")
    print(f"   wejsc na monete: mediana {X.groupby('moneta').size().median():.0f}, trafnosc koszyka {(X.usd > 0).mean()*100:.1f}%")
