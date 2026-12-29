#!/usr/bin/env python3
"""EGZAMIN 2020-22 dla odbicie_short29 i trojek (dane zestaw-gb-2020, lata nietkniete przy wyborze). python odbicie_2020_29.py KATALOG_ROBOCZY [krok]"""
import sys, re, os, pandas as pd; K = sys.argv[1]; G = "/srv/hai-dane/zestaw-gb-2020/"
if not os.listdir(K + "/1h"):
    d = pd.read_parquet(G + "gb_1h_binance.parquet", columns=["timestamp", "high", "low", "close", "volume", "sym"])
    for s, x in d.groupby("sym"): x.drop(columns="sym").to_parquet(f"{K}/1h/{s.removesuffix('USDT')}USDT.parquet", index=False)
    f = pd.read_parquet(G + "gb_funding.parquet"); f = f[f.gielda == "binance"]
    for s, x in f.groupby("sym"): x[["ms", "rate"]].to_parquet(f"{K}/funding/{s.removesuffix('USDT')}USDT.parquet", index=False)
gl = open("ruch412.py").read().replace('"2022-11-01", "2026-12-26 23:00"', '"2020-01-01", "2022-12-31 23:00"'); assert "2020-01-01" in gl
s = open("odbicie_short29.py").read().replace('open("ruch412.py").read()', "gl").replace('"2023-02-15"', '"2020-03-01"').replace("(2023, 2024, 2025, 2026)", "(2020, 2021, 2022)")
s = s.replace("import sys; K = sys.argv[1]; ", ""); exec(compile(s, "odb", "exec"))
