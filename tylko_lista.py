#!/usr/bin/env python3
"""29.12: test gral shorty/KRH/SNP takze na akcjach i surowcach z Binance (COIN, AMZN...), ktorych ZBR nie gra. Podmienia w glowicach (short_pelne.py, macd.py) ranking obrotu:
  tylko_lista.py krypto   bez kontraktow niekrypto (nie_krypto_binance.json + indeksy)     tylko_lista.py zywa   tylko zywa lista 197 (L197 z zbr_wsp29.py)"""
import re, sys
A = "rank = obr.rank(axis=1, ascending=False).to_numpy()"
if sys.argv[1] == "krypto": W = "[i_ for i_, k_ in enumerate(kol) if k_ in set(__import__('json').load(open('nie_krypto_binance.json'))) | {'DEFIUSDT', 'BTCDOMUSDT', 'ALLUSDT'}]"
else:
    L = re.search(r'L197 = "([^"]+)"', open("zbr_wsp29.py").read()).group(1).split(); assert len(L) == 197
    L = [x_ for x_ in L if x_ not in ("META", "ADI")]        # 29.12: na Gate to akcje, zdjete z zywej listy
    W = f"[i_ for i_, k_ in enumerate(kol) if k_[:-4] not in {{p_ + x_ for x_ in {L!r} for p_ in ('', '1000', '1000000', '1M')}}]"
for f in ("short_pelne.py", "macd.py"):
    s = open(f).read(); assert s.count(A) == 1, f
    open(f, "w").write(s.replace(A, f"obr.loc[:, {W}] = np.nan; print('poza lista', int((~np.isfinite(obr.to_numpy())).all(0).sum()), 'z', len(kol), flush=True)\n" + A))
