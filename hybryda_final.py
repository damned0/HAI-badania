#!/usr/bin/env python3
"""Finalne hybrydy do wdrozenia (2026-09-15, polecenie: "przetrenuj hybrydy na pod i tyle").

Te same modele, parametry, dobor cech (top-N wg waznosci, bez par o korelacji rang > 0.5) i ta sama kombinacja
co w WFV (tools/wfv_hybrydy.py — definicje IMPORTOWANE stamtad, nie kopiowane), tylko jedno "okno":
  TRENING  : wszystkie wiersze z etykieta, _t < koniec - 7 dni tygodnia referencyjnego - 7 dni embarga
  REFERENCJA: ostatnie 7 dni z etykieta (poza proba) -> rozklad wynikow do percentyla przyczynowego na starcie live
              + kontrola: AUC kazdego modelu, wynik hybrydy w gornym progu (czy nie odbiega od WFV).
Zapis (paczka): {katalog}/{etykieta}/model_{typ}.pkl  +  paczka.json (cechy, zakresy dat, md5 zbioru, wersje bibliotek,
progi tercyli reguly wzorca liczone na sygnalach hybrydy z referencji i z WFV).
Uwaga: modele NIE ida na produkcje z tego skryptu — wdrozenie osobno, po naprawie parytetu i recenzji ("kod").
"""
import argparse, hashlib, json, os, sys, time, platform
import numpy as np, pandas as pd

ap = argparse.ArgumentParser()
ap.add_argument("--przygotowany", required=True); ap.add_argument("--katalog", required=True)
ap.add_argument("--etykiety", default="1.5,1.5,6,S;1.5,1.5,6,L"); ap.add_argument("--ile", type=int, default=10)
ap.add_argument("--wiersze", type=int, default=600_000); ap.add_argument("--procesy", type=int, default=6)
ap.add_argument("--dni-ref", type=int, default=7); ap.add_argument("--embargo", type=int, default=7)
ap.add_argument("--tx", type=float, default=10.0)
A = ap.parse_args()

TOOLS = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, TOOLS)


def wh_dla(etykieta):
    """moduł wfv_hybrydy z argumentami tej etykiety (parsuje argv przy imporcie) — jedno zrodlo definicji modeli"""
    import importlib
    stary = sys.argv
    sys.argv = ["wfv_hybrydy.py", "--przygotowany", A.przygotowany, "--katalog", A.katalog, "--etykieta", etykieta,
                "--ile", str(A.ile), "--wiersze", str(A.wiersze), "--embargo", str(A.embargo)]
    try:
        if "wfv_hybrydy" in sys.modules:
            return importlib.reload(sys.modules["wfv_hybrydy"])
        import wfv_hybrydy
        return wfv_hybrydy
    finally:
        sys.argv = stary          # procesy "spawn" dziedzicza argv — musi zostac nasze


def md5(p, n=1 << 24):
    h = hashlib.md5()
    with open(p, "rb") as f:
        while True:
            b = f.read(n)
            if not b: break
            h.update(b)
    return h.hexdigest()


def trenuj(args):
    etykieta, t, cechy, kor, gr_tren, ref_od, ref_do, kat = args
    WH = wh_dla(etykieta); PZ = WH.PZ
    Z = pd.read_parquet(A.przygotowany, columns=cechy + ["symbol", "_t", WH.KOL])
    Z = Z[Z[WH.KOL].notna() & ~Z.symbol.isin(PZ.MARTWE_COINY)]
    tr = Z[Z._t < gr_tren]
    if len(tr) > A.wiersze:
        tr = tr.sample(A.wiersze, random_state=0)
    y = (tr[WH.KOL] > 0).astype(int)
    s0 = tr.sample(min(250_000, len(tr)), random_state=2)
    m0 = WH.zbuduj(t); m0.fit(WH.Xp(s0, cechy, t), (s0[WH.KOL] > 0).astype(int))
    w = WH.waznosc(m0, t, WH.Xp(s0, cechy, t), (s0[WH.KOL] > 0).astype(int))
    wyb = []
    for j in np.argsort(-w):
        if all(kor[cechy[j]][g] <= 0.5 for g in wyb):
            wyb.append(cechy[j])
        if len(wyb) == A.ile:
            break
    m = WH.zbuduj(t); m.fit(WH.Xp(tr, wyb, t), y)
    # referencja: 7 dni rozbiegu percentyla (jak w WFV) + tydzien poza proba
    R = Z[(Z._t >= ref_od - pd.Timedelta(days=7)) & (Z._t <= ref_do)][["symbol", "_t"]].copy()
    R["p"] = m.predict_proba(WH.Xp(Z.loc[R.index], wyb, t))[:, 1]
    from sklearn.metrics import roc_auc_score
    ok = Z.loc[R.index][R._t >= ref_od]
    auc = roc_auc_score((ok[WH.KOL] > 0).astype(int), R.loc[ok.index, "p"]) if ok[WH.KOL].nunique() > 1 else np.nan
    import joblib
    joblib.dump({"model": m, "cechy": wyb, "typ": t, "etykieta": etykieta, "trening_do": str(tr._t.max()),
                 "trening_od": str(tr._t.min()), "n_trening": int(len(tr))}, f"{kat}/model_{t}.pkl")
    R["model"] = t
    print(f"  {etykieta} {t}: AUC ref {auc:.3f} | trening {tr._t.min().date()}..{tr._t.max()} n={len(tr)} | {', '.join(wyb)}", flush=True)
    return R, {"typ": t, "cechy": wyb, "auc_ref": float(auc), "trening_do": str(tr._t.max()), "n_trening": int(len(tr))}


def main():
    t0 = time.time()
    import pyarrow.parquet as pq, re, multiprocessing as mp
    zb_md5 = md5(A.przygotowany)
    for et in A.etykiety.split(";"):
        WH = wh_dla(et); PZ = WH.PZ
        kat = f"{A.katalog}/{WH.KOL}"; os.makedirs(kat, exist_ok=True)
        wk = re.compile(r"^r_\d+\.\d+_\d+\.\d+_\d+_[LS]$")
        kol = pq.read_schema(A.przygotowany).names
        kand = [k for k in kol if not wk.match(k) and not k.startswith(("_", "label_", "trade_", "cel_", "__"))
                and k not in ("timestamp", "symbol", "close") and k not in PZ.MAKRO_USUNIETE and k not in WH.RYNKOWE]
        Zs = pd.read_parquet(A.przygotowany, columns=kand + ["_t", "symbol", WH.KOL])
        Zs = Zs[~Zs.symbol.isin(PZ.MARTWE_COINY) & Zs[WH.KOL].notna()]
        ref_do = Zs._t.max(); ref_od = (ref_do - pd.Timedelta(days=A.dni_ref)).normalize()
        gr_tren = ref_od - pd.Timedelta(days=A.embargo)
        tr0 = Zs[Zs._t < gr_tren]
        cechy = [k for k in kand if pd.api.types.is_numeric_dtype(Zs[k]) and Zs[k].nunique() > 10 and tr0[k].notna().mean() > 0.5]
        kor = tr0[cechy].sample(min(200_000, len(tr0)), random_state=3).replace([np.inf, -np.inf], np.nan).rank().corr().abs().fillna(0).to_dict()
        del Zs, tr0
        print(f"\n=== {WH.KOL}: {len(cechy)} cech kandydatow | trening < {gr_tren} | referencja {ref_od} .. {ref_do} ===", flush=True)
        with mp.get_context("spawn").Pool(min(A.procesy, len(WH.TYPY))) as pool:
            wyn = pool.map(trenuj, [(et, t, cechy, kor, gr_tren, ref_od, ref_do, kat) for t in WH.TYPY])
        R = pd.concat([w[0] for w in wyn]); meta = [w[1] for w in wyn]
        R["pct"] = np.nan
        for t in WH.TYPY:
            m = R.model == t; R.loc[m, "pct"] = WH.przyczynowy_pct(R.loc[m, "_t"].values, R.loc[m, "p"].values)
        D = R.pivot_table(index=["symbol", "_t"], columns="model", values="pct").reset_index().dropna(subset=list(WH.TYPY))
        W = pd.read_parquet(A.przygotowany, columns=["symbol", "_t", "_koszt_atr", WH.KOL, "resid_ret_24h", "vwap_dev", "rsi", "momentum"]
                            + (["v2_rez_btc_24"] if "v2_rez_btc_24" in kol else []))
        D = D.merge(W, on=["symbol", "_t"], how="left")
        D["hybryda"] = D[list(WH.TYPY)].mean(axis=1)          # LXC+ERH|srednia = srednia 6 percentyli (LXC i ERH po 3)
        D["hyb_pct"] = WH.przyczynowy_pct(D._t.values, D.hybryda.values)
        q = 1 - min(0.5, A.tx / 48 / 24)
        Dr = D[D._t >= ref_od]; S = Dr[Dr.hyb_pct >= q]; ev = S[WH.KOL] - S._koszt_atr
        los = Dr[WH.KOL] - Dr._koszt_atr
        print(f"  REFERENCJA (poza proba, {Dr._t.dt.normalize().nunique()} dni): hybryda p>={q:.3f}: n={len(S)} WR {(S[WH.KOL] > 0).mean():.1%} "
              f"netto {ev.mean():+.3f} ATR | losowo {los.mean():+.3f} ATR", flush=True)
        # rozklad wynikow modeli z ostatnich 168 h referencji — start percentyla przyczynowego w live
        ost = R[R._t > ref_do - pd.Timedelta(hours=168)]
        ost[["symbol", "_t", "model", "p"]].to_parquet(f"{kat}/referencja_168h.parquet", index=False)
        D.to_parquet(f"{kat}/referencja_hybryda.parquet", index=False)
        import sklearn, lightgbm, xgboost, catboost
        paczka = dict(etykieta=et, kolumna_wyniku=WH.KOL, konfiguracja="LXC+ERH|srednia (srednia 6 percentyli przyczynowych 168 h)",
                      prog_hybrydy_pct=q, modele=meta, zbior=A.przygotowany, zbior_md5=zb_md5, trening_przed=str(gr_tren),
                      referencja=[str(ref_od), str(ref_do)], ref_n=int(len(S)), ref_wr=float((S[WH.KOL] > 0).mean()) if len(S) else None,
                      ref_netto_atr=float(ev.mean()) if len(S) else None, ref_losowo_atr=float(los.mean()),
                      wersje=dict(python=platform.python_version(), sklearn=sklearn.__version__, lightgbm=lightgbm.__version__,
                                  xgboost=xgboost.__version__, catboost=catboost.__version__, numpy=np.__version__, pandas=pd.__version__),
                      uwaga="funding w zbiorze naprawiony (D+1, jednostki) — live musi liczyc cechy ta sama sciezka (ml_trainer) "
                            "i tym samym naprawionym fundingiem; inaczej NIE wdrazac.",
                      utworzono=time.strftime("%Y-%m-%d %H:%M:%S"))
        json.dump(paczka, open(f"{kat}/paczka.json", "w"), indent=1, ensure_ascii=False)
        print(f"  zapis: {kat} ({time.time() - t0:.0f} s)", flush=True)


if __name__ == "__main__":
    main()
