#!/usr/bin/env python3
"""ZAPAS KAPITALU NA KRACH (2026-10-26, wniosek z wzmacniacz.py: najlepsze nogi przychodza w krachu, gdy pulap jest pelny).

Portfel K+T10 (glowny 70 + SNP 20 + trend 10, stawka co 200). Pierwsze nogi wchodza tylko do (1 - R) x pulap koszyka;
po rezerwe R moga siegnac: dokladki (jak dotad w z.graj) oraz pierwsze nogi spelniajace warunek:
  krach   rynek 12 h <= -8% w ostatnich 24 h (ta sama flaga co pauza FNL/ONE)
  model   gorna tercja prognoz modelu z wzmacniacz.py (WFV rosnace od 2024-01, wczesniej model nie istnieje)
  oba     krach albo model
  losowo  tyle samo nog co "model" w kazdym oknie, wybranych losowo (kontrola dla "model")
R = 10 / 20 / 30%. Odniesienie: bez rezerwy."""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import swiat_u100 as U
import zbr_konfig as ZK
import wzmacniacz as WZ
REZ = [float(x) for x in os.environ.get("ZAPAS_REZERWY", "0.1,0.2,0.3").split(",")]


def main():
    import lightgbm as lgb
    U.zbuduj = WZ.zb
    Wd = WZ.zb(); idx, n = Wd["idx"], Wd["n"]; blok = Wd["blok"]
    os.environ.setdefault("KROKI", "200"); os.environ["KONFIGI"] = "K+T10"; os.environ.setdefault("MIES_EXTRA", "2025-10")
    hold = {}

    def hak_cechy(Q, Wd_):
        if "Q" not in hold:
            E = [e for e in Q if e["sys"] in WZ.ZR]; X = WZ.cechy(Wd_, E)
            hold["Q"] = [(e, x) for e, x in zip(E, X) if x is not None]
        return Q
    ZK.PRZED_GRA = hak_cechy; ZK.GRAJ_EXTRA = {}
    print("\n================ ODNIESIENIE: bez rezerwy", flush=True); ZK.main()
    ZK.PRZED_GRA = None
    Q = hold["Q"]
    X = pd.DataFrame([x for _, x in Q]); y = np.array([WZ.wynik(e) for e, _ in Q]); t = np.array([e["t1"] for e, _ in Q])
    tt = idx[np.clip(t.astype(int), 0, len(idx) - 1)]
    starty = pd.date_range(WZ.OD_TEST, tt.max(), freq="6MS"); pred = np.full(len(y), np.nan); prog = np.full(len(y), np.nan); okno = np.full(len(y), -1)
    for k, st in enumerate(starty):
        kon = starty[k + 1] if k + 1 < len(starty) else tt.max() + pd.Timedelta(hours=1)
        tr = tt < st - pd.Timedelta(days=7); te = (tt >= st) & (tt < kon)
        if tr.sum() < 1000 or te.sum() == 0: continue
        yc = np.clip(y[tr], np.percentile(y[tr], 2), np.percentile(y[tr], 98))
        m = lgb.LGBMRegressor(n_estimators=300, learning_rate=0.03, num_leaves=15, min_child_samples=80, subsample=0.8,
                              subsample_freq=1, colsample_bytree=0.8, reg_lambda=5.0, verbose=-1, random_state=k)
        m.fit(X[tr], yc); pred[te] = m.predict(X[te]); prog[te] = np.percentile(m.predict(X[tr]), 67); okno[te] = k
    te = okno >= 0; g = te & (pred >= prog)
    klucz = lambda e: (e["sys"], e["j"], round(e["t1"], 4))
    MOD = {klucz(e) for (e, _), w in zip(Q, g) if w}
    rng = np.random.default_rng(13); LOS = set()
    for k in np.unique(okno[te]):
        ii = np.flatnonzero(okno == k); LOS |= {klucz(Q[i][0]) for i in rng.choice(ii, int((g & (okno == k)).sum()), replace=False)}
    kr = lambda e, czas: bool(blok[min(max(int(czas), 0), n - 1)])
    WAR = {"krach": kr, "model": lambda e, c: klucz(e) in MOD, "oba": lambda e, c: kr(e, c) or klucz(e) in MOD,
           "losowo": lambda e, c: klucz(e) in LOS}
    print(f"\nnog z modelu w gornej tercji {len(MOD)}, losowych {len(LOS)}; godzin z flaga krachu {blok.mean():.1%}", flush=True)
    for r in REZ:
        print(f"\n================ REZERWA {r:.0%} bez odblokowania (tylko dokladki)", flush=True)
        ZK.GRAJ_EXTRA = dict(rezerwa_dok=r); ZK.main()
        for nz, f in WAR.items():
            print(f"\n================ REZERWA {r:.0%} odblokowuje: {nz}", flush=True)
            ZK.GRAJ_EXTRA = dict(rezerwa_dok=r, rezerwa_gdy=f); ZK.main()


if __name__ == "__main__":
    main()
