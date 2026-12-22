#!/usr/bin/env python3
"""ZBR — TRAFNOSC KOSZYKOW NA PRODUKCJI 22.12 (DEV 60 h + rotacja). Z portfela (co faktycznie weszlo): liczba wejsc, trafnosc
(wynik > 0 po kosztach i fundingu), sredni wynik % od wkladu, PF, wejscia na dobe, po latach."""
src = open("zbr_sila.py").read()
exec(src.split("\ndef ranga(L):")[0])
TX["DEV"] = DEV0.assign(sx=1.0)
mm, W = licz3("PRODUKCJA", UB, **POZ0)
print(f"produkcja: {mm['rocznie_proc']}% / {mm['spadek_z_otwartymi']}%")
W["rok"] = idx[W.ex.to_numpy()].year; W["proc"] = W.usd / W.wklad * 100
dni = (idx[-1] - idx[start]).days
def tab(G):
    return pd.DataFrame({"wejsc": G.usd.size(), "na_dobe": (G.usd.size() / dni).round(2), "trafnosc": G.usd.apply(lambda s: round((s > 0).mean() * 100, 1)),
                         "sredni_proc": G.proc.mean().round(2), "mediana_proc": G.proc.median().round(2),
                         "sr_zysk_traf": G.proc.apply(lambda s: round(s[s > 0].mean(), 2)), "sr_strata": G.proc.apply(lambda s: round(s[s <= 0].mean(), 2)),
                         "PF": G.usd.apply(lambda s: round(s[s > 0].sum() / max(-s[s <= 0].sum(), 1e-9), 2)), "wynik_usd": G.usd.sum().round(0)})
pd.set_option("display.width", 250)
print("\n=== KOSZYKI (2023-01..2026-10) ==="); print(tab(W.groupby("zr")).to_string())
print("\n=== TRAFNOSC % PO LATACH ==="); print(W.pivot_table(index="zr", columns="rok", values="usd", aggfunc=lambda s: round((s > 0).mean() * 100, 1)).to_string())
print("\n=== SREDNI WYNIK % PO LATACH ==="); print(W.pivot_table(index="zr", columns="rok", values="proc", aggfunc="mean").round(2).to_string())
