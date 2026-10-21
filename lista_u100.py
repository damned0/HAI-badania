#!/usr/bin/env python3
"""UNIWERSUM U100 (2026-10-21, "stworz uniwersum 100 monet, solidnych, notowanych na obu gieldach i z pelnym zrodlem danych").

Kryteria (wszystkie naraz, stan na koniec danych GB 2026-09 + exchangeInfo Binance z cache ZBR):
  1. kontrakt USDT-M perpetual na Binance, wiek (onboardDate) >= 24 mies. — zasada wieku ZBR (WYNIK_wfv_reguly/_progi_wieku)
  2. kontrakt USDT perpetual na Gate dzis + pelne dane godzinowe na OBU gieldach w ostatnich 6 mies. (>= 650 h/mies.)
  3. Coinalyze ma kontrakt Binance (likwidacje / OI / L-S ze zrodla, ktore zbieramy)
  4. minimalne zlecenie Gate (1 kontrakt po ostatniej cenie) tylko OZNACZONE, nie filtruje: ETH/SOL/XRP/LINK to najsolidniejsze
     monety; przy malej jednostce silnik i tak zaokragla do kontraktow (wfv_mapa: kosztuje <1 pkt nawet przy saldzie 300)
  5. bez stablecoinow, zlota i tokenow akcji
Ranking: mediana z 6 mies. obrotu = min(Binance, Gate) (Gate ~10x ciensza, wiec liczy sie slabsza noga). Top 100.
Wynik: lista_u100.txt (nazwy Binance), lista_u100.csv (z metrykami).
"""
import os, json, re
import numpy as np, pandas as pd
TU = os.path.dirname(os.path.abspath(__file__))
WIEK = "/root/ProjektHAI/HAI-NT/ZBR/data/zbr_wiek_kontraktow.json"
CZA = "/root/ProjektHAI/data_warehouse/meta/coinalyze_mapping.json"
L98 = "/root/ProjektHAI/data_warehouse/meta/symbole_binance98.json"
WYKL = {"USDC", "FDUSD", "BUSD", "TUSD", "USDP", "USDE", "PAXG", "XAUT", "XAU", "XAG", "DAI", "EUR", "BFUSD"}
KONIEC = pd.Timestamp("2026-10-01")

L = pd.read_csv(os.path.join(TU, "gb_lista.csv"))
w = json.load(open(WIEK))["onboard"]; cz = json.load(open(CZA))["mapping"]
l98 = {s.split("/")[0] for s in json.load(open(L98))["symbole"]}
vb = pd.read_parquet(os.path.join(TU, "gb_wolumen_binance.parquet")); vg = pd.read_parquet(os.path.join(TU, "gb_wolumen_gate.parquet"))
M6 = sorted(vb.m.unique())[-6:]
v = vb[vb.m.isin(M6)].merge(vg[vg.m.isin(M6)], on=["sym", "m"], how="outer", suffixes=("_b", "_g"))
D = pd.read_parquet(os.path.join(TU, "gb_1h_binance.parquet"), columns=["sym", "timestamp", "close"]); D["timestamp"] = pd.to_datetime(D.timestamp)
D = D[D.timestamp >= KONIEC - pd.DateOffset(months=12)]
ost = D.sort_values("timestamp").groupby("sym").close.last()
pref = lambda s: 10 ** len(re.match(r"^1(0+)", s).group(1)) if re.match(r"^10{3,}", s) else 1
R = []
for _, r in L.iterrows():
    s = r.sym; baza = re.sub(r"^10{3,}", "", s)
    g = v[v.sym == s]
    od = w.get(s)
    wiek = (KONIEC.timestamp() - od) / (30.44 * 86400) if od else np.nan
    cz_ok = any(x.endswith("_PERP.A") for x in cz.get(s, []) + cz.get(baza, []))
    min_g = r.gate_mnoznik * ost.get(s, np.nan) / pref(s) if r.gate_dzis else np.nan
    pelne = len(g) == 6 and (g.godzin_b >= 650).all() and (g.godzin_g >= 650).all()
    ob = np.median(np.minimum(g.qvol_b.fillna(0), g.qvol_g.fillna(0))) if len(g) else 0
    c12 = D[D.sym == s].set_index("timestamp").close
    zm12 = c12.iloc[-1] / c12.iloc[0] - 1 if len(c12) > 24 * 300 else np.nan
    dd12 = (c12 / c12.cummax() - 1).min() if len(c12) else np.nan
    R.append(dict(sym=s, gate=r.gate, wiek_mies=wiek, gate_dzis=bool(r.gate_dzis), pelne_dane=pelne, coinalyze=cz_ok,
                  min_zlecenie_gate=min_g, obrot_min_mln=ob / 1e6, obrot_b_mln=g.qvol_b.median() / 1e6 if len(g) else 0,
                  zm_12m=zm12, dd_12m=dd12, w98=s in l98, wyklucz=baza.upper() in WYKL))
X = pd.DataFrame(R)
X["ok"] = ((X.wiek_mies >= 24) & X.gate_dzis & X.pelne_dane & X.coinalyze & np.isfinite(X.min_zlecenie_gate) & ~X.wyklucz)
print(f"kandydatow w GB {len(X)} | wiek>=24 {(X.wiek_mies >= 24).sum()} | + Gate dzis {((X.wiek_mies >= 24) & X.gate_dzis).sum()} | "
      f"+ pelne dane {((X.wiek_mies >= 24) & X.gate_dzis & X.pelne_dane).sum()} | + Coinalyze "
      f"{((X.wiek_mies >= 24) & X.gate_dzis & X.pelne_dane & X.coinalyze).sum()} | + bez stable: {X.ok.sum()}")
U = X[X.ok].sort_values("obrot_min_mln", ascending=False).head(100).reset_index(drop=True)
U.index += 1
U.to_csv(os.path.join(TU, "lista_u100.csv"), index_label="ranga")
open(os.path.join(TU, "lista_u100.txt"), "w").write("\n".join(U.sym) + "\n")
pd.set_option("display.width", 220); pd.set_option("display.max_rows", 120)
print(U[["sym", "wiek_mies", "obrot_min_mln", "obrot_b_mln", "min_zlecenie_gate", "zm_12m", "dd_12m", "w98"]].round(2).to_string())
print(f"\nz obecnych 98 w U100: {U.w98.sum()} | nowe: {(~U.w98).sum()}")
z98 = X[X.w98 & ~X.sym.isin(U.sym)]
print("obecne 98, ktorych NIE ma w U100 (powod):")
for _, r in z98.iterrows():
    pw = [p for p, ok in (("wiek<24", r.wiek_mies >= 24), ("brak Gate", r.gate_dzis), ("dziury w danych", r.pelne_dane),
                          ("brak Coinalyze", r.coinalyze), ("stable", not r.wyklucz)) if not ok]
    print(f"  {r.sym:<10} {', '.join(pw) or 'poza top 100 obrotu (ranga ' + str(int((X[X.ok].obrot_min_mln > r.obrot_min_mln).sum() + 1)) + ')'}")
print("min. zlecenie Gate > 15 USDT (przy malym saldzie zaokraglenie / pominiecie):", U[U.min_zlecenie_gate > 15][["sym", "min_zlecenie_gate"]].round(1).values.tolist())
