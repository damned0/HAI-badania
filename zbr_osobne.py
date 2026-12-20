#!/usr/bin/env python3
"""ZBR — OSOBNY KOSZYK? (2026-12-20, "Policz"). Baza: zbr_las.py (wierny SNP, nowy short, 25/25/30/20, portfel jednego salda,
OBECNIE WDROZONE: DEV pozycza 100% wolnego SNP i shorta).
POMYSL 1 — KRACH SZEROKI: godzina t (zamknieta), gdy >= B monet z uniwersum (top 200, bez BTC) stracilo >= Y w X godzin ->
  kupno K monet (najmocniej spadlych albo najwiekszych obrotem) na otwarciu t+1 (+0,1% poslizgu), trzymanie H godzin,
  opcjonalnie cel +10%. Po zdarzeniu przerwa H godzin. Bez stopow.
POMYSL 2 — TREND NA DUZYCH: codziennie o 00:00 UTC: moneta z top N obrotu 30 d (bez BTC/ETH — te ma TRD), zamkniecie dnia
  > SMA k dni -> kupno na otwarciu dnia; wyjscie gdy zamkniecie dnia < SMA. Opcja: tylko gdy BTC > SMA50 dni.
  Wariant 'z BTC/ETH' = zamiast obecnego TRD.
Nowy koszyk = 'NOW': stawka = udzial x baza / NOW_K, pulap = udzial x saldo; suma ekspozycji <= saldo (x1).
W calym ZBR: dodany NA WIERZCH (+20% / +30%; i tak nie wolno przekroczyc salda), DEV pozycza tez jego wolne miejsce."""
import os, time
src_las = open("zbr_las.py").read()
exec(src_las.split('\nprint("\\n=== SCIEZKA 1')[0])
T5 = time.time()
KOL = ("DEV", "SNP", "SHR", "TRD", "NOW")
_b = src_las.split("\ndef portfel3")[1].split("\ndef licz3")[0]
_b = _b.replace('        elif zr == "TRD":', '        elif zr == "NOW":\n            u1 = udz["NOW"] * baza / NOW_K * hm; lim = udz["NOW"] * saldo + 1e-6\n        elif zr == "TRD":', 1)
_b = _b.replace('zr in ("DEV", "SNP") and any', 'zr in ("DEV", "SNP", "NOW") and any', 1)
assert 'zr == "NOW"' in _b and '"SNP", "NOW")' in _b
exec("def portfel3" + _b)
NOW_K = 10
POZ0 = dict(pozycz=("SNP", "SHR"), b=1.0)                      # produkcja od 20.12
COLS = ["zr", "j", "f", "f2", "ex", "e1", "e2", "w2", "wyj", "r1", "r2"]
LATA = (2023, 2024, 2025, 2026)


def krach(X, Y, B, K, H, tp, wybor):
    with np.errstate(invalid="ignore", divide="ignore"):
        rX = np.vstack([np.full((X, m), np.nan), c[X:] / c[:-X] - 1])
    ok = U2 & np.isfinite(rX)
    szer = np.where(ok, rX <= -Y, False).sum(1) / np.maximum(ok.sum(1), 1)
    out = []; nast = start; zd = 0
    for t in np.flatnonzero(szer >= B):
        if t < nast or t >= n - H - 2: continue
        kand = np.flatnonzero(ok[t] & np.isfinite(o[t + 1]))
        if len(kand) < K: continue
        kl = rX[t, kand] if wybor == "spadle" else rank[t, kand]
        zd += 1
        for j in kand[np.argsort(kl)[:K]]:
            e, f = o[t + 1, j] * 1.001, t + 1
            ex = min(f + H - 1, n - 1); hh, cc = h[f:ex + 1, j], c[f:ex + 1, j]; okc = np.isfinite(cc)
            if not okc.all():
                q = int(np.argmin(okc)); hh, cc = hh[:q], cc[:q]
            if len(cc) == 0: continue
            x = np.flatnonzero(hh >= e * (1 + tp / 100)) if tp else []
            if len(x): exx, wyj = f + int(x[0]), e * (1 + tp / 100)
            else: exx, wyj = f + len(cc) - 1, cc[-1]
            r = (wyj / e - 1) * 100 - KOSZT - float(FRc[exx + 1, j] - FRc[f, j]) * 100
            out.append(("NOW", j, f, -1, exx, e, np.nan, 0.0, wyj, r, np.nan))
        nast = t + H
    return pd.DataFrame(out, columns=COLS), zd


DZ = pd.DataFrame(c, index=idx).resample("1D").last()
DNI = DZ.index[DZ.index >= idx[start]]; GD = np.array([idx.get_loc(d) for d in DNI])
bez = {kol.index("BTCUSDT"), kol.index("ETHUSDT")}
def trend_szer(N, k, filtr_btc, z_btc_eth=False):
    sma = DZ.rolling(k, min_periods=k).mean(); nad = (DZ > sma).shift(1).fillna(False).loc[DNI].to_numpy()
    bt = DZ[jb]; btn = (bt > bt.rolling(50).mean()).shift(1).fillna(False).loc[DNI].to_numpy()
    rk = rank[GD - 1]; wiek_ok = UNI[GD - 1]
    out = []
    for j in range(m):
        if j in bez and not z_btc_eth: continue
        el = nad[:, j] & (rk[:, j] <= N) & (wiek_ok[:, j] | (j in bez))
        if filtr_btc: el = el & btn
        tr = None
        for q in range(len(DNI)):
            g = GD[q]
            if tr is None:
                if el[q] and np.isfinite(o[g, j]): tr = g
            elif not nad[q, j] or not np.isfinite(o[g, j]):
                ex = g if np.isfinite(o[g, j]) else tr + int(np.flatnonzero(np.isfinite(c[tr:g, j]))[-1])
                wyj = o[g, j] if np.isfinite(o[g, j]) else c[ex, j]
                out.append((j, tr, ex, wyj)); tr = None
        if tr is not None: out.append((j, tr, n - 1, c[n - 1, j]))
    R = []
    for j, f, ex, wyj in out:
        e = o[f, j]
        if not (np.isfinite(e) and np.isfinite(wyj)) or ex <= f: continue
        r = (wyj / e - 1) * 100 - KOSZT - float(FRc[ex, j] - FRc[f, j]) * 100
        R.append(("NOW", j, f, -1, ex - 1, e, np.nan, 0.0, wyj, r, np.nan))
    return pd.DataFrame(R, columns=COLS)


def opis(nm, P, kk, extra=None):
    global NOW_K
    r = P.r1.to_numpy(); rok = idx[P.f.to_numpy()].year; NOW_K = kk; TX["NOW"] = P
    m1, _ = licz3(nm, {"NOW": 1.0}, wycena=False)
    d = dict(wariant=nm, tx=len(P), WR=round(100 * (r > 0).mean(), 1), sr_proc=round(r.mean(), 2), najg=round(r.min(), 1),
             **{f"sr{y}": round(r[rok == y].mean(), 2) if (rok == y).any() else np.nan for y in LATA},
             lat_plus=int(sum((rok == y).any() and r[rok == y].mean() > 0 for y in LATA)),
             sam_rocznie=m1["rocznie_proc"], sam_spadek=m1["spadek_zamk"])
    if extra: d.update(extra)
    return d


V = {}
print("\n=== POMYSL 1: KRACH SZEROKI — sam koszyk (100% salda, stawka saldo/K) ===", flush=True)
R = []
for X in (4, 12, 24):
    for Y in (0.08, 0.12, 0.20):
        for B in (0.5, 0.7):
            for wyb in ("spadle", "duze"):
                for K in (5, 10):
                    for H in (24, 72):
                        for tp in (None, 10.0):
                            nm = f"krach {X}h -{Y:.0%} {B:.0%}monet {wyb} K{K} {H}h cel{tp or 0:.0f}"
                            P, zd = krach(X, Y, B, K, H, tp, wyb)
                            if zd < 5: continue
                            V[nm] = (P, K); R.append(opis(nm, P, K, {"zdarzen": zd}))
    print(f"  okno {X}h gotowe ({time.time()-T5:.0f}s)", flush=True)
D1 = pd.DataFrame(R).sort_values("sam_rocznie", ascending=False)
print(f"wariantow {len(D1)}; z >=3 latami na plus: {(D1.lat_plus >= 3).sum()}; srednia na tx > 0: {(D1.sr_proc > 0).mean():.0%}")
print(D1.head(30).to_string(index=False))
print("\nmediana sr_proc wg parametru:")
D1["okno"] = D1.wariant.str.split().str[1]; D1["wyb"] = D1.wariant.str.split().str[4]; D1["H"] = D1.wariant.str.split().str[6]
for kol_ in ("okno", "wyb", "H"):
    print(D1.groupby(kol_)[["sr_proc", "sam_rocznie"]].median().round(2).to_string())

print("\n=== POMYSL 2: TREND NA DUZYCH — sam koszyk (100% salda, stawka saldo/N) ===", flush=True)
R = []
for N in (10, 20, 30):
    for k in (20, 50, 100):
        for fb in (False, True):
            nm = f"trend top{N} SMA{k}{' +BTC>SMA50' if fb else ''}"
            P = trend_szer(N, k, fb); V[nm] = (P, N); R.append(opis(nm, P, N))
    print(f"  top{N} gotowe ({time.time()-T5:.0f}s)", flush=True)
for N in (10, 20):
    nm = f"trend top{N} z BTC/ETH SMA50"; P = trend_szer(N, 50, False, True); V[nm] = (P, N); R.append(opis(nm, P, N))
P = TX["TRD"].copy(); P["zr"] = "NOW"; V["(odn) obecny TRD BTC+ETH"] = (P, 2); R.append(opis("(odn) obecny TRD BTC+ETH", P, 2))
D2 = pd.DataFrame(R).sort_values("sam_rocznie", ascending=False); print(D2.to_string(index=False))

print("\n=== W CALYM ZBR (z pozyczaniem jak produkcja, z wycena otwartych) ===", flush=True)
k1 = [x for x in D1[(D1.lat_plus >= 3) & (D1.sr_proc > 0)].wariant][:4]
k2 = [x for x in D2[(D2.lat_plus >= 3) & ~D2.wariant.str.startswith("(odn") & ~D2.wariant.str.contains("BTC/ETH")].wariant][:3]
k3 = [x for x in D2[D2.wariant.str.contains("BTC/ETH")].wariant]
R = []; TX["NOW"] = TX["TRD"].iloc[:0].assign(zr="NOW")
mm, _ = licz3("OBECNY ZBR (pozyczanie)", U0, **POZ0); R.append(mm); print(f"  obecny {mm['rocznie_proc']}% / {mm['spadek_z_otwartymi']}%", flush=True)
PL = []
for nm in k1 + k2:
    for ud in (0.2, 0.3):
        PL.append((f"+{ud:.0%} {nm}", nm, dict(U0, NOW=ud), dict(pozycz=("SNP", "SHR", "NOW"), b=1.0)))
for nm in k3:
    PL.append((f"zamiast TRD: {nm}", nm, dict(U0, TRD=0.0, NOW=0.2), POZ0))
WYN = {}
for lab, nm, ud, kw in PL:
    TX["NOW"], NOW_K = V[nm]
    mm, _ = licz3(lab, ud, **kw); R.append(mm); WYN[lab] = (nm, ud, kw)
    print(f"  {lab}: {mm['rocznie_proc']}% / {mm['spadek_z_otwartymi']}% ({time.time()-T5:.0f}s)", flush=True)
D3 = pd.DataFrame(R).drop(columns=["najg_mies"]); print(D3.to_string(index=False))

print("\n=== ODPORNOSC: obecny vs 3 najlepsze (wg ocena) — 100 losowan bez 30% sygnalow kazdego koszyka ===", flush=True)
top = [x for x in D3[D3.wariant != "OBECNY ZBR (pozyczanie)"].sort_values("ocena", ascending=False).wariant][:3]
R = []
for lab in ["OBECNY ZBR (pozyczanie)"] + top:
    if lab in WYN:
        nm, ud, kw = WYN[lab]; TX["NOW"], NOW_K = V[nm]
    else:
        ud, kw = U0, POZ0; TX["NOW"] = TX["TRD"].iloc[:0].assign(zr="NOW")
    rng = np.random.default_rng(19); L = []
    for i in range(100):
        mk = {k_: rng.random(len(v_)) >= 0.30 for k_, v_ in TX.items()}
        mm, _ = licz3(lab, ud, maska=mk, wycena=(i < 20), **kw); L.append(mm)
    L = pd.DataFrame(L); ly = L[["r2023", "r2024", "r2025", "r2026"]].to_numpy()
    R.append(dict(wariant=lab, los_p5=round(np.percentile(L.rocznie_proc, 5), 1), los_med=round(L.rocznie_proc.median(), 1),
                  spadek_med=round(L.spadek_z_otwartymi.iloc[:20].median(), 1), spadek_najg=round(L.spadek_z_otwartymi.iloc[:20].min(), 1),
                  lat_minus=f"{100 * (ly < 0).mean():.1f}%"))
    print(f"  {lab} ({time.time()-T5:.0f}s)", flush=True)
print(pd.DataFrame(R).to_string(index=False))
print(f"\nkoniec ({time.time()-T5:.0f}s)")
