#!/usr/bin/env python3
"""KiT (284M, trzy rynki) NA HISTORII (31.12): swiece 1h, 400 wstecz, 20 w przod (oceniamy 12), wagi wczytywane bezpiecznie (weights_only).
python kit31.py proba DANE.npz   — szybkosc i ile krokow potrzeba  |  python kit31.py licz DANE.npz CZESC ILE_CZESCI SCIEZEK KROKOW MINUT"""
import sys, os, time, json; KD = os.environ["KIT"]; sys.path.insert(0, KD + "/kod")
import numpy as np, pandas as pd, torch
from kit_v1.config import Config
from kit_v1.model import KlineDiT
from kit_v1.infer.window import prepare_inference_window
from kit_v1.infer.sampler import flow_sample
from kit_v1.infer.postprocess import denormalize_paths, paths_to_ohlcv
torch.set_num_threads(os.cpu_count()); c = torch.load(KD + "/wagi/model.pt", map_location="cpu", weights_only=True, mmap=True); cfg = Config.from_dict(c["config"]); cfg.model.attn_backend = "sdpa"; mod = KlineDiT(cfg.model); e = c["ema"]; e = e.get("shadow", e); st = dict(mod.state_dict()); obce = set(e) - set(st); st.update({k: v.float() for k, v in e.items() if k in st}); mod.load_state_dict(st); mod.eval(); Lc, Lh = cfg.data.window_for("1h"); braki = [k for k in st if k not in e]
print("parametry", round(mod.count_params() / 1e6), "mln, okno 1h", Lc, Lh, "obce", len(obce), "bez EMA", braki[:5], "rdzenie", os.cpu_count(), flush=True); del c, e, st
S, I = json.load(open(KD + "/wagi/stats.json")), json.load(open(KD + "/wagi/instruments.json")); D = np.load(sys.argv[2]); W, M, t, kol = D["W"], D["M"], D["t"], D["kol"]; LB, H = 1848, 12; DNI = np.arange("2022-01-01", "2027-06-01", dtype="datetime64[D]")
def okno(n):
    i, j, v = M[n]; i, j = int(i), int(j); a = W[n][:LB]; q = I[str(kol[j])]; df = pd.DataFrame(a, columns=["open", "high", "low", "close", "volume"]); df["datetime"] = pd.to_datetime(t[i - LB + 1:i + 1] + 3600, unit="s")      # KiT: znacznik = zamkniecie swiecy
    w = prepare_inference_window(df, "crypto", "1h", Lc, Lh, S, soft_clip_c=cfg.data.soft_clip_c, half_life_days=cfg.data.vol_ema_half_life_days, sector_id=q["sector"], inst_id=q["vocab_index"], trading_days=DNI); assert w["n_pad"] == 0 and w["future_timestamps"][0] == df.datetime.iloc[-1] + pd.Timedelta("1h") and w["future_timestamps"][-1] == df.datetime.iloc[-1] + pd.Timedelta(hours=Lh); return w
def tor(n, SC, kr, bf=True):
    w = okno(n)
    with torch.autocast("cpu", torch.bfloat16, enabled=bf): x = flow_sample(mod, w["x_ctx"], w["cond"], Lh, steps=kr, n_paths=SC, generator=torch.Generator().manual_seed(int(n)))[0]
    o = paths_to_ohlcv(denormalize_paths(x.float(), "crypto", "1h", S, c=cfg.data.soft_clip_c), w["prev_close"], w["prev_ema"], w["half_life_bars"]); p = w["prev_close"]; return {k: 100 * o[k][:, :H] / p for k in ("high", "low", "close")}
def wiersz(n, o):
    i, j, v = M[n]; f = W[n][:, :4] * 100 / W[n][LB - 1, 3]; f, h = f[LB:], f[:LB]; x = .9 * v * np.sqrt(H) * 100; bl, bh = h[-48:, 2].min(), h[-48:, 1].max(); g, d, k = o["high"].max(1), o["low"].min(1), o["close"][:, -1] - 100; z = (100 - h[-400:, 3].mean()) / h[-400:, 3].std()
    return dict(n=int(n), i=int(i), j=int(j), x=x, zl=z, r48=100 / h[-49, 3] * 100 - 100, k_med=np.median(k), k_sr=k.mean(), k_plus=(k > 0).mean(), k_long=(g >= 100 + x).mean(), k_short=(d <= 100 - x).mean(), k_pud=((g <= bh) & (d >= bl)).mean(), k_zak=np.median(g - d),
                y=f[-1, 3] - 100, y_long=float(f[:, 1].max() >= 100 + x), y_short=float(f[:, 2].min() <= 100 - x), y_pud=float(f[:, 1].max() <= bh and f[:, 2].min() >= bl), y_zak=f[:, 1].max() - f[:, 2].min())
if sys.argv[1] == "proba":
    print("pola danych w ustawieniach:", {k: getattr(cfg.data, k) for k in vars(cfg.data) if "clip" in k or "half" in k or "Lc" in k})
    for bf in (False, True):
        for SC in (4, 16): t0 = time.time(); tor(0, SC, 1, bf); t1 = time.time(); tor(0, SC, 2, bf); print("bf16" if bf else "fp32", "sciezek", SC, "krok", round(time.time() - t1, 1) / 2, "s", flush=True)
    szyb = None
    for n in range(4):
        r = {}
        for nz, kr, bf in (("32 fp32", 32, False), ("32 bf16", 32, True), ("12 bf16", 12, True), ("8 bf16", 8, True)):
            t0 = time.time(); r[nz] = wiersz(n, tor(n, 16, kr, bf)); r[nz]["s"] = time.time() - t0
        for nz, w in r.items(): print(kol[int(M[n][1])], nz, {k: round(float(w[k]), 2) for k in ("k_med", "k_sr", "k_plus", "k_long", "k_short", "k_pud", "k_zak", "y_zak", "s")}, flush=True)
else:
    C, N, SC, KR, MIN = map(int, sys.argv[3:8]); t0 = time.time(); R = []
    for q, n in enumerate(range(C, len(W), N)):
        if time.time() - t0 > MIN * 60: print("koniec czasu"); break
        R.append(wiersz(n, tor(n, SC, KR)))
        if q % 10 == 0: print(q, len(range(C, len(W), N)), round(time.time() - t0), "s", flush=True); pd.DataFrame(R).to_csv(f"kronos31_kit_{C}.csv", index=False)
    pd.DataFrame(R).to_csv(f"kronos31_kit_{C}.csv", index=False); print("gotowe", len(R))
