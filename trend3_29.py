#!/usr/bin/env python3
"""TRZY WSKAZNIKI TRENDU (29.12): ktore zgodne trojki mowia, ze moneta 'leci na ryj' (-10% przed +10% w 7 dni) albo 'do sufitu'. Wybor 2023-24, sprawdzian 2025-26. 100 najwiekszych krypto, co 4 h.
python trend3_29.py KATALOG"""
import sys, itertools; K = sys.argv[1]; s = open("ruch412.py").read(); exec(compile(s[:s.index("ch = np.flatnonzero")] + s[s.index("r1 = C.pct_change"):s.index("u = U.to_numpy()")], "x", "exec")); z = lambda a, n: a / a.shift(n) - 1
ch = np.flatnonzero((ix.hour % 4 == 3) & (ix >= "2023-02-15")); ch = ch[ch < len(ix) - 169]; w, k = np.nonzero(U.to_numpy()[ch]); W = lambda a: a.to_numpy("float32")[ch][w, k]; sg = lambda x, lo, hi: np.where(x > hi, 1, np.where(x < lo, -1, 0)).astype("int8")
sr = lambda n: C / C.rolling(n, min_periods=int(n * .8)).mean() - 1; sdt = r1.rolling(168, min_periods=120).std(); mx7, mn7 = H.rolling(168, min_periods=120).max(), L.rolling(168, min_periods=120).min(); ow = lambda n: O.rolling(n, min_periods=n // 2).sum()
I_ = {}
I_["srednia 7 dni"] = sg(W(sr(168)), -.01, .01); I_["srednia 20 dni"] = sg(W(sr(480)), -.02, .02); I_["srednia 50 dni"] = sg(W(sr(1200)), -.03, .03); I_["zmiana 24 h"] = sg(W(z(C, 24)), -.03, .03); I_["zmiana 7 dni"] = sg(W(z(C, 168)), -.05, .05); I_["zmiana 30 dni"] = sg(W(z(C, 720)), -.10, .10)
nd, ns = (L <= mn7.shift(1)).rolling(24).max(), (H >= mx7.shift(1)).rolling(24).max(); I_["nowy dolek/szczyt 7 dni"] = np.where(W(nd) > 0, np.where(W(ns) > 0, 0, -1), np.where(W(ns) > 0, 1, 0)).astype("int8")
I_["miejsce w pudle 7 dni"] = sg(W((C - mn7) / (mx7 - mn7)), .25, .75); I_["sila do BTC 7 dni"] = sg(W(z(C, 168).sub(z(B, 168), axis=0)), -.05, .05); I_["sila do BTC 30 dni"] = sg(W(z(C, 720).sub(z(B, 720), axis=0)), -.10, .10)
v = W(ow(24) / (ow(720) / 30)); d1 = W(z(C, 24)); I_["obrot z ruchem"] = np.where((v > 1.5) & (np.abs(d1) > .02), np.sign(d1), 0).astype("int8")
bt = (B / B.rolling(1200, min_periods=900).mean() - 1).to_numpy()[ch][w]; I_["BTC do sredniej 50 dni"] = sg(bt, -.02, .02); bs = z(I, 168).to_numpy()[ch][w]; I_["caly rynek 7 dni"] = sg(bs, -.04, .04)
sd = pd.Series(1, ix); P10 = np.zeros(len(w), "int8"); Y = {h: np.full(len(w), np.nan, "float32") for h in (24, 72, 168)}; HN, LN, CN = H.to_numpy(), L.to_numpy(), C.to_numpy()
for j in np.unique(k):
    q = np.flatnonzero(k == j); t = ch[w[q]]; c = CN[t, j]
    for h in Y: Y[h][q] = CN[t + h, j] / c - 1
    vh, vl = (np.lib.stride_tricks.sliding_window_view(a[:, j], 168) for a in (HN, LN)); a, b = vh[t + 1] >= c[:, None] * 1.1, vl[t + 1] <= c[:, None] * .9; fa, fb = np.where(a.any(1), a.argmax(1), 999), np.where(b.any(1), b.argmax(1), 999); P10[q] = np.where(fa < fb, 1, np.where(fb < fa, -1, np.where(fa < 999, -2, 0)))
rok = ix.year.to_numpy()[ch][w]; ty = ((ix[ch] - ix[0]).days.to_numpy() // 7)[w]; a, b = rok < 2025, rok >= 2025; g, d = P10 == 1, P10 == -1; print("wierszy", len(w), "| najpierw +10%:", f"{g.mean():.1%}", "najpierw -10%:", f"{d.mean():.1%}", "ani to, ani to:", f"{(P10 == 0).mean():.1%}")
def op(m): r = g[m].sum() + d[m].sum(); return (d[m].sum() / r if r else np.nan), m.sum()
print("baza: wsrod tych, co ruszyly o 10%, w dol poszlo", {n: round(op(m)[0], 3) for n, m in (("23-24", a), ("25-26", b), *((j, rok == j) for j in (2023, 2024, 2025, 2026)))})
print("\nPOJEDYNCZO: odsetek 'najpierw -10%' gdy wskaznik W DOL / SRODEK / W GORE  (23-24 | 25-26)")
for n, x in I_.items(): print(f"  {n:26}", [f"{op(a & (x == q))[0]:.0%}" for q in (-1, 0, 1)], "|", [f"{op(b & (x == q))[0]:.0%}" for q in (-1, 0, 1)], "udzial", [f"{(x == q).mean():.0%}" for q in (-1, 0, 1)], "sr. 7 dni 25-26:", [f"{np.nanmean(Y[168][b & (x == q)]):+.1%}" for q in (-1, 0, 1)])
R = []
for tr in itertools.combinations(I_, 3):
    su = sum(I_[n] for n in tr); o = {}
    for nm, q in (("D", -3), ("G", 3)): m = su == q; o[nm] = (*op(a & m), *op(b & m), m)
    if min(o["D"][1], o["G"][1], o["D"][3], o["G"][3]) < 8000: continue
    R.append((o["D"][0] - o["G"][0], tr, o))
R.sort(key=lambda x: -x[0]); print("\nTROJKI wg rozdzielenia w 2023-24 (pierwsze 15), sprawdzian 2025-26; wszystkich", len(R), "| z rozdzieleniem dodatnim w obu okresach", sum(1 for r in R if r[0] > 0 and r[2]["D"][2] > r[2]["G"][2]))
def linia(r):
    o = r[2]; x = [f"{r[1]}"]
    for nm in "DG": m = o[nm][4]; x.append(f"3x{nm}: spadek pierwszy {o[nm][0]:.0%} | {o[nm][2]:.0%} (udzial {m.mean():.0%}, lata {[f'{op(m & (rok == j))[0]:.0%}' for j in (2023, 2024, 2025, 2026)]}; sr. 24 h {np.nanmean(Y[24][m & b]):+.2%}, 72 h {np.nanmean(Y[72][m & b]):+.2%}, 7 dni {np.nanmean(Y[168][m & b]):+.2%}, tyg {len(np.unique(ty[m & b]))})")
    return "\n     ".join(x)
for r in R[:15]: print("  ", linia(r))
print("\nNajgorsze 3 (odwrotnie):"); [print("  ", linia(r)) for r in R[-3:]]
print("\nW BESSIE BTC (pod srednia 50 dni) i HOSSIE osobno, 'spadek pierwszy':")
for nm, q in (("BTC pod", -1), ("BTC blisko", 0), ("BTC nad", 1)):
    m = I_["BTC do sredniej 50 dni"] == q; print(" ", nm, "baza", f"{op(a & m)[0]:.0%} | {op(b & m)[0]:.0%}", "nowy dolek 7 d:", f"{op(a & m & (I_['nowy dolek/szczyt 7 dni'] == -1))[0]:.0%} | {op(b & m & (I_['nowy dolek/szczyt 7 dni'] == -1))[0]:.0%}", "nowy szczyt 7 d:", f"{op(a & m & (I_['nowy dolek/szczyt 7 dni'] == 1))[0]:.0%} | {op(b & m & (I_['nowy dolek/szczyt 7 dni'] == 1))[0]:.0%}")
np.savez_compressed(K + "/trend3.npz", P10=P10, rok=rok, ty=ty, **{f"i{n}": x for n, x in enumerate(I_.values())}, **{f"y{h}": y for h, y in Y.items()})
