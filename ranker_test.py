#!/usr/bin/env python3
"""MINIMALNY TEST KLASY: czy WYUCZONY ranker bije range ATR poza proba (2026-10-08).

PO CO: odrzucilem LambdaRank na podstawie tego, ze korelacja rangowa ATR
z nadwyzka jest UJEMNA (-0,056) przy DODATNIM pieniadzu. Wlasciciel slusznie
zauwazyl, ze to dowod dla JEDNEJ cechy, a nie dla calej klasy modeli — moze
istniec kombinacja cech, ktorej ranga JEST dodatnio zwiazana z nadwyzka.

Ten test rozstrzyga to bez budowania calego HAI-X:
  cel        nadwyzka ponad srednia rynku na 24 h
  podzial    KALENDARZOWY: trening 2023-2024, test 2025-2026.
             Nigdy per symbol — podzial per symbol przeciekа (14.09: WR 74,5%
             spadlo na 61,6% po zmianie na kalendarzowy).
  modele     LGBMRanker (lambdarank — doslownie jego propozycja)
             LGBMRegressor na nadwyzce (cel ciagly, nie kolejnosc)
  miara      srednia nadwyzka monety wybranej jako top-1 i top-3 w godzinie,
             POZA PROBA. To jest miara pieniadza, nie kolejnosci — bo wlasnie
             rozjazd miedzy nimi byl powodem odrzucenia.
  odniesienie  ATR #1 i ATR top-3 na tych samych godzinach testowych
  kontrola   ten sam model uczony na etykietach POTASOWANYCH W GODZINIE.
             Jesli model bez informacji wypada tak samo, wynik jest szumem.

CZEGO TU NIE MA, i trzeba to powiedziec: rodzina "przeplyw" (OI, funding, CVD,
taker) nie jest w tym pliku, bo wejsciem sa swiece. Wszystkie cztery skladniki
przeplywu sa u nas zmierzone OSOBNO i zamkniete, wiec ich brak nie uniewaznia
testu klasy — ale to jest zalozenie, nie dowod.
"""
import sys

import numpy as np
import pandas as pd

HZ = 24
TOP = (1, 3)


def cechy_monety(g):
    """Rodziny A (wzgledny moment), B (zmiennosc), C (niezaleznosc od BTC)
    oraz proxy przeplywu z wolumenu. Wszystko ze swiec, wszystko z PRZESZLOSCI."""
    g = g.sort_values("timestamp")
    C, H, L, V = g.close, g.high, g.low, g.volume
    out = {"timestamp": g.timestamp.values, "close": C.values}
    for h in (1, 4, 12, 24, 72, 168):
        out[f"ret{h}"] = (C / C.shift(h) - 1).values * 100
    atr = H.rolling(14).max() - L.rolling(14).min()
    out["atrp"] = (atr / C * 100).values
    out["atr_rozszerz"] = (atr / atr.rolling(168).mean()).values
    out["zmiennosc24"] = C.pct_change().rolling(24).std().values * 100
    out["zmiennosc168"] = C.pct_change().rolling(168).std().values * 100
    out["poz_w_zakresie"] = ((C - L.rolling(168).min())
                             / (H.rolling(168).max() - L.rolling(168).min())).values
    out["nad_sr168"] = (C / C.rolling(168).mean() - 1).values * 100
    out["dd720"] = (C / C.rolling(720).max() - 1).values * 100
    out["wol_z"] = ((V - V.rolling(168).mean()) / V.rolling(168).std()).values
    out["wol_udzial"] = (V / V.rolling(168).sum()).values
    return pd.DataFrame(out)


def main():
    D = pd.read_parquet("swiece_pelne.parquet")
    D["timestamp"] = pd.to_datetime(D.timestamp)
    D = D[D.grana]
    W = pd.concat([cechy_monety(g).assign(sym=s) for s, g in D.groupby("sym", sort=True)],
                  ignore_index=True)
    print(f"cechy policzone: {len(W):,} wierszy", flush=True)

    # --- przekroj: cel i cechy WZGLEDNE
    CE = W.pivot(index="timestamp", columns="sym", values="close").sort_index()
    R = (CE.shift(-HZ) / CE - 1) * 100
    NAD = R.sub(R.mean(axis=1), axis=0)
    cel = NAD.stack().rename("y").reset_index()
    W = W.merge(cel, on=["timestamp", "sym"], how="inner")

    # beta i korelacja z BTC — rodzina C
    btc = CE["BTC"].pct_change() if "BTC" in CE else CE.pct_change().mean(axis=1)
    rb = btc.rename("rb").reset_index()
    W = W.merge(rb, on="timestamp", how="left")

    SUR = [c for c in W.columns if c not in ("timestamp", "sym", "close", "y", "rb")]
    # cechy WZGLEDNE: odejmujemy mediane przekroju w tej godzinie
    for c in SUR:
        W[c + "_w"] = W[c] - W.groupby("timestamp")[c].transform("median")
    CECHY = SUR + [c + "_w" for c in SUR]
    W = W.replace([np.inf, -np.inf], np.nan).dropna(subset=CECHY + ["y"])
    W["rok"] = W.timestamp.dt.year
    print(f"po czyszczeniu: {len(W):,} wierszy, {len(CECHY)} cech", flush=True)

    tr = W[W.rok <= 2024].sort_values("timestamp")
    te = W[W.rok >= 2025].sort_values("timestamp")
    print(f"trening {len(tr):,} ({tr.timestamp.min():%Y-%m}..{tr.timestamp.max():%Y-%m})  "
          f"test {len(te):,} ({te.timestamp.min():%Y-%m}..{te.timestamp.max():%Y-%m})",
          flush=True)

    import lightgbm as lgb

    def ocen(nazwa, wynik_te):
        """Dla kazdej godziny testowej bierzemy top-K po `wynik_te` i patrzymy
        na PRAWDZIWA nadwyzke. To miara pieniadza, nie kolejnosci."""
        d = te.assign(s=wynik_te)
        linie = []
        for k in TOP:
            wyb = d.sort_values(["timestamp", "s"], ascending=[True, False]) \
                   .groupby("timestamp").head(k)
            linie.append(f"top-{k} {wyb.y.mean():+.4f}% (n={len(wyb):,})")
        print(f"  {nazwa:<40} " + "   ".join(linie), flush=True)
        return d

    gr_tr = tr.groupby("timestamp").size().to_numpy()
    # etykieta rangowa 0-4 wewnatrz godziny (lambdarank wymaga calkowitych)
    tr_lab = tr.groupby("timestamp").y.rank(pct=True).mul(4.999).astype(int)

    print("\n" + "=" * 92, flush=True)
    print("WYNIKI POZA PROBA (2025-2026) — srednia nadwyzka wybranej monety", flush=True)
    print("=" * 92, flush=True)
    ocen("ODNIESIENIE: ATR #1 / top-3", te.atrp.to_numpy())
    ocen("ODNIESIENIE: losowo", np.random.default_rng(0).random(len(te)))

    rk = lgb.LGBMRanker(objective="lambdarank", n_estimators=300, learning_rate=0.05,
                        num_leaves=63, min_child_samples=200, verbose=-1, n_jobs=2)
    rk.fit(tr[CECHY], tr_lab, group=gr_tr)
    ocen("LGBMRanker (lambdarank)", rk.predict(te[CECHY]))

    rg = lgb.LGBMRegressor(n_estimators=300, learning_rate=0.05, num_leaves=63,
                           min_child_samples=200, verbose=-1, n_jobs=2)
    rg.fit(tr[CECHY], tr.y)
    ocen("LGBMRegressor na nadwyzce", rg.predict(te[CECHY]))

    print("\n  KONTROLA: te same modele na etykietach POTASOWANYCH W GODZINIE", flush=True)
    rng = np.random.default_rng(5)
    y_mix = tr.groupby("timestamp").y.transform(
        lambda x: x.to_numpy()[rng.permutation(len(x))])
    lab_mix = y_mix.groupby(tr.timestamp).rank(pct=True).mul(4.999).astype(int)
    rk2 = lgb.LGBMRanker(objective="lambdarank", n_estimators=300, learning_rate=0.05,
                         num_leaves=63, min_child_samples=200, verbose=-1, n_jobs=2)
    rk2.fit(tr[CECHY], lab_mix, group=gr_tr)
    ocen("  kontrola: ranker na szumie", rk2.predict(te[CECHY]))
    rg2 = lgb.LGBMRegressor(n_estimators=300, learning_rate=0.05, num_leaves=63,
                            min_child_samples=200, verbose=-1, n_jobs=2)
    rg2.fit(tr[CECHY], y_mix)
    ocen("  kontrola: regresja na szumie", rg2.predict(te[CECHY]))

    print("\n  najwazniejsze cechy regresji:", flush=True)
    imp = pd.Series(rg.feature_importances_, index=CECHY).nlargest(8)
    for k, v in imp.items():
        print(f"     {k:<22} {int(v)}", flush=True)


if __name__ == "__main__":
    main()
