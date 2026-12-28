"""dokleja dop/tyg_*/ (1h, 5m, funding) do pelne/ i m5b/"""
import glob, os, pandas as pd
n = 0
for f in glob.glob("dop/tyg_*/1h/*.parquet"):
    x = pd.read_parquet(f); x["timestamp"] = pd.to_datetime(x.ms.astype("int64"), unit="ms").astype("datetime64[ms]"); x = x[["open", "high", "low", "close", "volume", "timestamp"]]; g = "pelne/1h/" + os.path.basename(f)
    if os.path.exists(g): x = pd.concat([pd.read_parquet(g)[x.columns], x]).drop_duplicates("timestamp").sort_values("timestamp")
    x.to_parquet(g, index=False); n += 1
for f in glob.glob("dop/tyg_*/funding/*.parquet"):
    x = pd.read_parquet(f); x["ms"] = x.ms.astype("int64"); g = "pelne/funding/" + os.path.basename(f)
    if os.path.exists(g): x = pd.concat([pd.read_parquet(g), x]).drop_duplicates("ms").sort_values("ms")
    x.to_parquet(g, index=False)
for f in glob.glob("dop/tyg_*/5m/*.parquet"):
    x = pd.read_parquet(f)[["ms", "high", "low", "close", "qvol"]]; x["ms"] = x.ms.astype("int64"); g = "m5b/" + os.path.basename(f)[:-12] + ".parquet"
    if os.path.exists(g): a = pd.read_parquet(g); x = pd.concat([a[x.columns], x]).drop_duplicates("ms").sort_values("ms")
    x.to_parquet(g, index=False)
b = pd.read_parquet("pelne/1h/BTCUSDT.parquet"); print("1h", n, "BTC do", b.timestamp.max(), "najwieksza dziura", b.timestamp.diff().max()); assert n > 300 and b.timestamp.diff().max() <= pd.Timedelta("2h")
