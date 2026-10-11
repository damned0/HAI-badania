#!/usr/bin/env python3
"""OGON vs MODEL: czy model (logit) na celu P(nadwyżka 6h > +5%) bije sam ATR.

Pytanie z 11.10: zanim retrenujemy hybrydy na cel prawego ogona, sprawdź czy
model DODAJE cokolwiek ponad rangę ATR (która już przewiduje ogon 6,79x).
Miara: AUC i czestosc ogona w gornym decylu (test = drugie okno czasu, oba kierunki).
Prosty > liniowy > drzewa (25.09): używamy regresji logistycznej, nie drzew.
"""
import numpy as np, pandas as pd
from sklearn.linear_model import LogisticRegression

HZ = 6
PROG = 5.0   # nadwyżka > +5%

def wsk(g):
    g = g.sort_values("timestamp")
    H, L, C, V = g.high, g.low, g.close, g.volume
    atr = (H.rolling(14).max() - L.rolling(14).min())
    sr = C.rolling(20).mean(); od = C.rolling(20).std()
    bbw = (4*od/sr*100)
    d = C.diff(); zy = d.clip(lower=0).rolling(14).mean(); stl = (-d.clip(upper=0)).rolling(14).mean()
    rsi = 100 - 100/(1 + zy/stl.replace(0, np.nan))
    mom = (C/C.shift(24) - 1)*100
    vz = (V - V.rolling(168).mean())/V.rolling(168).std()
    return pd.DataFrame({"timestamp": g.timestamp.values, "close": C.values,
                         "atrp": (atr/C*100).values, "rsi": rsi.values,
                         "mom": mom.values, "volz": vz.values, "bbw": bbw.values})

def main():
    D = pd.read_parquet("swiece_pelne.parquet"); D["timestamp"] = pd.to_datetime(D.timestamp)
    W = pd.concat([wsk(g).assign(sym=s) for s, g in D.groupby("sym", sort=True)], ignore_index=True)
    ts = sorted(W.timestamp.unique())
    CE = W.pivot(index="timestamp", columns="sym", values="close").reindex(ts)
    AP = W.pivot(index="timestamp", columns="sym", values="atrp").reindex(ts)
    RS = W.pivot(index="timestamp", columns="sym", values="rsi").reindex(ts)
    MO = W.pivot(index="timestamp", columns="sym", values="mom").reindex(ts)
    VZ = W.pivot(index="timestamp", columns="sym", values="volz").reindex(ts)
    BB = W.pivot(index="timestamp", columns="sym", values="bbw").reindex(ts)
    syms = CE.columns.to_list(); nt = len(ts)
    C = CE.to_numpy(); Ap = AP.to_numpy(); Rs = RS.to_numpy(); Mo = MO.to_numpy(); Vz = VZ.to_numpy(); Bb = BB.to_numpy()
    R = np.full((nt, len(syms)), np.nan)
    R[:nt-HZ] = (C[HZ:]/C[:nt-HZ] - 1)*100
    NAD = R - np.nanmean(R, axis=1, keepdims=True)   # nadwyżka ponad rynek
    y = (NAD > PROG).astype(int)
    print(f"przekrój {nt:,} godzin x {len(syms)} monet", flush=True)
    print(f"bazowa częstość ogona (>+{PROG}%): {np.nanmean(y):.3%}", flush=True)

    X = np.stack([Ap, Rs, Mo, Vz, Bb], axis=-1)   # (nt, ns, 5)
    wazne = np.isfinite(X).all(axis=-1) & np.isfinite(y)
    mid = nt // 2
    years = pd.Series(ts).dt.year.to_numpy()

    def fit_eval(train_mask, test_mask, etyk):
        Xtr = X[train_mask][wazne[train_mask]]
        ytr = y[train_mask][wazne[train_mask]]
        Xte = X[test_mask][wazne[test_mask]]
        yte = y[test_mask][wazne[test_mask]]
        if len(ytr) < 1000 or len(yte) < 1000:
            print(f"  {etyk}: za mało"); return
        # (a) tylko ATR (kolumna 0)
        ma = LogisticRegression(max_iter=500, C=1.0).fit(Xtr[:, :1], ytr)
        pa = ma.predict_proba(Xte[:, :1])[:, 1]
        # (b) wszystkie 5 cech
        mb = LogisticRegression(max_iter=500, C=1.0).fit(Xtr, ytr)
        pb = mb.predict_proba(Xte)[:, 1]
        from sklearn.metrics import roc_auc_score
        auc_a = roc_auc_score(yte, pa); auc_b = roc_auc_score(yte, pb)
        # częstosc ogona w gornym decylu
        def top_dec(p):
            thr = np.quantile(p, 0.9)
            return yte[p >= thr].mean(), (p >= thr).sum()
        ta, na = top_dec(pa); tb, nb = top_dec(pb)
        print(f"  {etyk}: ATR AUC {auc_a:.4f} | top-dec {ta:.3%} (n={na})")
        print(f"          ALL AUC {auc_b:.4f} | top-dec {tb:.3%} (n={nb}) | delta AUC {auc_b-auc_a:+.4f}")

    print("\n=== MODEL vs ATR na celu P(ogon 6h > +5%) ===")
    fit_eval(np.arange(mid), np.arange(mid, nt), "tren 2023-24 -> test 2025-26")
    fit_eval(np.arange(mid, nt), np.arange(mid), "tren 2025-26 -> test 2023-24")

if __name__ == "__main__":
    main()
