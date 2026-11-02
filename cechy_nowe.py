#!/usr/bin/env python3
"""NOWE CECHY HYBRYDY (2026-11-02, "Przetrenujmy te hybrydy ... bardziej sprecyzujemy cechy"). Krok 1: czy podnosza AUC.

Wiersz (symbol, _t) = swieca otwarta o _t, ZAMKNIETA o _t+1 h (zgodnosc z x_roc_24: korelacja 0,99975 przy przesunieciu 0);
kazda cecha widzi tylko swiece do _t wlacznie. Trzy rodziny:
  nk_  krach wlasny monety: zwrot monety minus mediana rynku (883 kontrakty, z wycofanymi) 1/2/6/12 h, to samo w rozstepach,
       skok obrotu 1/6 h wobec poprzednich 168 h, odleglosc od szczytu 24 h, godziny od ostatniego szoku
  np_  pozycjonowanie (Binance metrics, 5 min -> ostatnia wartosc w godzinie): OI 1/6 h, OI spada przy spadku ceny,
       duzi gracze (top trader) i ogol: poziom, zmiana 6 h, roznica; kupujacy/sprzedajacy 1/6 h i wobec 168 h
  nh_  wyzsze interwaly: te same 32 cechy i wzory co tools/cechy_htf.py, ale co godzine (tam co 6 h)
Kontrola: python cechy_nowe.py --test  (obciecie danych w T nie zmienia cech <= T)."""
import os, sys, glob
import numpy as np, pandas as pd
import pyarrow.parquet as pq
TU = os.path.dirname(os.path.abspath(__file__))
ZBIOR = os.environ.get("HYB_ZBIOR", "/root/ProjektHAI/warehouse/meta/hybryda_1.5_1.5_6_od2023.parquet")
MET = os.environ.get("HYB_METRICS", "/root/ProjektHAI/data_warehouse/binance_metrics")
WY = os.environ.get("HYB_WY", os.path.join(TU, "cechy_nowe.parquet"))
H_LISTA = (4, 12, 24, 72, 168, 720)


def wczytaj():
    C = pq.read_table(os.path.join(TU, "gb_1h_binance.parquet"), columns=["timestamp", "high", "low", "close", "volume", "sym"],
                      filters=[("timestamp", "<", pd.Timestamp("2026-08-22"))]).to_pandas()
    C = C.drop_duplicates(["timestamp", "sym"])
    idx = pd.date_range(C.timestamp.min(), C.timestamp.max(), freq="h")
    return C, idx


def rynek(C, idx):
    P = C.pivot(index="timestamp", columns="sym", values="close").reindex(idx).astype(np.float32)
    return {k: (P / P.shift(k) - 1).median(axis=1) * 100 for k in (1, 2, 6, 12)}


def metryki(sym, idx):
    M = pd.read_parquet(os.path.join(MET, f"{sym}.parquet"))
    M["t"] = pd.to_datetime(M.create_time).dt.floor("h")            # 14:00 trafia do swiecy 14, nie 13 — bez ryzyka przeciagniecia
    return M.drop_duplicates("create_time").sort_values("create_time").groupby("t").agg(
        oi=("sum_open_interest", "last"), top_c=("count_toptrader_long_short_ratio", "last"), top_s=("sum_toptrader_long_short_ratio", "last"),
        glob=("count_long_short_ratio", "last"), tk=("sum_taker_long_short_vol_ratio", "mean")).reindex(idx).ffill(limit=3)


def cechy(sym, o, idx, Rn):
    o = o.set_index("timestamp").sort_index().reindex(idx); h, l, c, v = o.high, o.low, o.close, o.volume
    D = pd.DataFrame(index=idx); ro = ((h - l).rolling(14, min_periods=10).mean() / c * 100).replace(0, np.nan)
    for k in (1, 2, 6, 12):
        w = (c / c.shift(k) - 1) * 100 - Rn[k]; D[f"nk_wl{k}"] = w; D[f"nk_wlr{k}"] = w / ro
    b = v.shift(1).rolling(168, min_periods=84).mean().replace(0, np.nan)
    D["nk_wol1"] = np.log1p(v / b); D["nk_wol6"] = np.log1p(v.rolling(6).mean() / b.shift(5))
    D["nk_szok"] = D.nk_wlr6 * D.nk_wol6; D["nk_od_szcz24"] = (c / h.rolling(24).max() - 1) * 100
    sz = (D.nk_wlr1 <= -2).to_numpy(); il = np.full(len(idx), 168.0); o_ = -1
    for i in range(len(idx)):
        if sz[i]: o_ = i
        if o_ >= 0: il[i] = min(i - o_, 168)
    D["nk_h_po_szoku"] = il
    M = metryki(sym, idx); oi = np.log(M.oi.replace(0, np.nan)); s6 = c / c.shift(6) - 1
    D["np_oi1"], D["np_oi6"] = oi.diff(1) * 100, oi.diff(6) * 100
    D["np_wyplukanie"] = D.np_oi6.where(s6 < 0, 0.0).where(D.np_oi6.notna())
    top_s, top_c, gl = (np.log(M[k].replace(0, np.nan)) for k in ("top_s", "top_c", "glob"))
    D["np_top_s"], D["np_top_c"], D["np_glob"] = top_s, top_c, gl
    D["np_top_ch6"], D["np_glob_ch6"], D["np_top_vs_glob"] = top_s.diff(6), gl.diff(6), top_s - gl
    tk = np.log(M.tk.replace(0, np.nan))
    D["np_tk1"], D["np_tk6"] = tk, tk.rolling(6, min_periods=4).mean()
    D["np_tk_z"] = (D.np_tk6 - tk.shift(6).rolling(168, min_periods=84).mean()) / tk.shift(6).rolling(168, min_periods=84).std().replace(0, np.nan)
    z = []
    for H in H_LISTA:
        D[f"nh_ret_{H}"] = r = (c / c.shift(H) - 1) * 100; z.append(np.sign(r))
        mx, mn = h.rolling(H, min_periods=H // 2).max(), l.rolling(H, min_periods=H // 2).min()
        D[f"nh_poz_{H}"] = (c - mn) / (mx - mn).replace(0, np.nan); D[f"nh_atr_{H}"] = (mx - mn) / c * 100
        D[f"nh_ema_{H}"] = (c / c.ewm(span=H, adjust=False).mean() - 1) * 100
        d = c.diff(H); zy = d.clip(lower=0).rolling(14 * H, min_periods=7 * H).mean(); st = (-d.clip(upper=0)).rolling(14 * H, min_periods=7 * H).mean()
        D[f"nh_rsi_{H}"] = 100 - 100 / (1 + zy / st.replace(0, np.nan))
    D["nh_zgodnosc"] = pd.concat(z, axis=1).mean(axis=1, skipna=False); D["nh_vs_ltf"] = np.sign(D.nh_ret_4) * np.sign(D.nh_ret_168)
    return D.astype(np.float32)


def test():
    C, idx = wczytaj(); T = pd.Timestamp("2025-06-15 09:00"); Rp = rynek(C, idx)
    Co = C[C.timestamp <= T]; ido = idx[idx <= T]; Ro = rynek(Co, ido); zle = 0
    for s in ("ETH", "1000BONK", "ZEC", "PUMP" if False else "HYPE"):
        a_ = cechy(s, C[C.sym == s], idx, Rp).loc[:T]; b_ = cechy(s, Co[Co.sym == s], ido, Ro)
        rz = ((a_ - b_).abs() > 1e-3 * (a_.abs() + 1e-3)) | (a_.isna() != b_.isna())
        n = rz.sum(); zle += int(n.sum()); print(s, "wierszy", len(a_), "roznic", int(n.sum()), n[n > 0].to_dict(), flush=True)
    print("TEST PRZYCZYNOWOSCI:", "OK" if zle == 0 else f"BLAD {zle}")


def main():
    if "--test" in sys.argv: return test()
    Z = pd.read_parquet(ZBIOR, columns=["symbol", "_t"]); Z["_t"] = pd.to_datetime(Z._t)
    C, idx = wczytaj(); Rn = rynek(C, idx); wy = []
    for n, (s, g) in enumerate(Z.groupby("symbol"), 1):
        D = cechy(s, C[C.sym == s], idx, Rn).reindex(g._t.values); D.insert(0, "symbol", s); D.index.name = "_t"; wy.append(D.reset_index())
        if n % 15 == 0: print(n, s, flush=True)
    W = pd.concat(wy, ignore_index=True); W.to_parquet(WY, index=False)
    print(f"zapisano {WY}: {W.shape}, MB {os.path.getsize(WY) >> 20}")
    print((W.drop(columns=["symbol", "_t"]).notna().mean().round(2)).to_string())


if __name__ == "__main__":
    main()
