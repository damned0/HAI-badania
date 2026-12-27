#!/usr/bin/env python3
"""RYZYKO (2026-12-27): na produkcji 26.12 (DEV cel 30 + GL 0,55 + dokupienie nagly zjazd 13,4% x2, short TX[NOWY]):
A) LIMIT NA JEDNA MONETE — wszystkie koszyki razem na jednej monecie <= CAP * saldo (wejscie i druga noga; za duze -> pominiete albo przyciete).
B) PRZERWA PO STRACIE — po zamknieciu longa ze strata > X% (od wkladu) brak nowych longow na tej monecie przez H godzin.
C) TRZECIA NOGA PRZY NAGLYM ZJEZDZIE — pozycje z dokupieniem: jesli cena spadnie o G% pod wypelnienie przed wyjsciem, dokup m3 x stawka.
Na zywo 28.11 WLFI: trzy koszyki naraz 175 USDT, -76 USDT."""
import os, time
s1 = open("zbr_flash2.py").read()
exec(s1.split("for cena, re in RE.items():")[0].split('"""', 2)[2])
T7 = time.time()
mk = ok & (x >= 0.134); PROD = dodaj(mk, 2.0, RE["CK"])

SRC = "def portfel3" + _e.replace(NX_A, NX_A + '        nx *= float(getattr(rw, "sx", 1.0))\n')
A_W = '        otw[key] = {"zr": zr'; A_N = "if u2 > 0 and "; A_X = "            wynik.append((rw.ex, zr, usd,"
for a_ in (A_W, A_N, A_X):
    if SRC.count(a_) != 1:
        print("KOTWICA", repr(a_), SRC.count(a_)); print(SRC); raise SystemExit(1)
SRC = (SRC.replace(A_W, '        u1 = _wej(zr, rw.j, u1, saldo, otw, g)\n        if u1 <= 0: continue\n' + A_W)
          .replace(A_N, "if u2 > 0 and _noga(rw.j, u2, saldo, otw) and ")
          .replace(A_X, '            _wyj(zr, rw.j, usd, p["u1"] + p["u2"], g)\n' + A_X))
CAP = None; PRZYTNIJ = False; CD_PROG = None; CD_H = 0; BLOK = {}; LZ = {"cap": 0, "cap_przyc": 0, "cd": 0, "noga": 0}
def _na_monecie(j, otw): return sum(q["u1"] + q["u2"] for q in otw.values() if q["j"] == j)
def _wej(zr, j, u1, saldo, otw, g):
    if CD_PROG is not None and zr != "SHR" and g < BLOK.get(j, -1): LZ["cd"] += 1; return 0.0
    if CAP is None: return u1
    wolne = CAP * saldo - _na_monecie(j, otw)
    if u1 <= wolne: return u1
    if PRZYTNIJ and wolne > 0.25 * u1: LZ["cap_przyc"] += 1; return wolne
    LZ["cap"] += 1; return 0.0
def _noga(j, u2, saldo, otw):
    if CAP is None or _na_monecie(j, otw) + u2 <= CAP * saldo: return True
    LZ["noga"] += 1; return False
def _wyj(zr, j, usd, wk, g):
    if CD_PROG is not None and zr != "SHR" and wk > 0 and usd / wk < -CD_PROG: BLOK[j] = max(BLOK.get(j, -1), g + CD_H)
exec(SRC)

r_top30 = None
def port(w, Pn, **ust):
    global CAP, PRZYTNIJ, CD_PROG, CD_H, BLOK
    CAP, PRZYTNIJ, CD_PROG, CD_H = ust.get("cap"), ust.get("przytnij", False), ust.get("cd"), ust.get("cd_h", 0)
    for k_ in LZ: LZ[k_] = 0
    BLOK = {}; TX["DEV"] = Pn; mm, W = licz3(w, UBP, **POZ0); d = metryki(w, mm, W, Pn); d.update({k_: v_ for k_, v_ in LZ.items() if v_})
    rt = np.argsort(-np.where(np.isfinite(Pn.r1.to_numpy()), Pn.r1.to_numpy(), -1e9))[:30]
    S = set(zip(Pn.j.to_numpy()[rt], Pn.f.to_numpy()[rt])); msk = {k_: np.ones(len(v_), bool) for k_, v_ in TX.items()}
    msk["DEV"] = np.array([(a, b) not in S for a, b in zip(Pn.j, Pn.f)]); BLOK = {}
    m2, _ = licz3(w, UBP, maska=msk, **POZ0); d["bez30"] = m2["rocznie_proc"]
    rng = np.random.default_rng(23); L_ = []
    for i in range(30):
        BLOK = {}; msk = {k_: rng.random(len(v_)) >= 0.30 for k_, v_ in TX.items()}
        L_.append(licz3(w, UBP, maska=msk, wycena=(i < 10), **POZ0)[0])
    L_ = pd.DataFrame(L_); d["los_p5"] = round(np.percentile(L_.rocznie_proc, 5), 1); d["los_sp_med"] = round(L_.spadek_z_otwartymi.iloc[:10].median(), 1)
    TX["DEV"] = P; CAP = None; CD_PROG = None; return d
KOL_ = ["wariant", "rocznie", "spadek", "WR", "PF", "r2023", "r2024", "r2025", "r2026", "bez30", "los_p5", "los_sp_med", "cap", "cap_przyc", "noga", "cd"]
def druk(R): D = pd.DataFrame(R); print(D[[c_ for c_ in KOL_ if c_ in D]].to_string(index=False), flush=True)

B = port("PRODUKCJA", PROD); print(f"baza PRODUKCJA: {B['rocznie']}%/r spadek {B['spadek']} (oczekiwane ~209 / -24,8)", flush=True)
if abs(B["rocznie"] - 209.1) > 3: print("UWAGA: baza nie odtwarza produkcji — porownania tylko wzgledne")

# opis: jak duzo naraz siedzi na jednej monecie w produkcji
TX["DEV"] = PROD; W_, zamk_, _, _ = portfel3(UBP, wycena=False, **POZ0); TX["DEV"] = P
W_["s"] = zamk_[np.minimum(W_.f.to_numpy(), n - 1)]
print("\n=== OPIS: najwieksze wklady na jednej monecie (suma wejsc z tej samej godziny, % salda) ===")
W_["proc"] = W_.wklad / W_.s * 100
print(W_.proc.describe(percentiles=[.5, .9, .99]).round(2).to_string())
W_["strata"] = W_.usd / W_.wklad * 100
for lo, hi in ((0, 4), (4, 6), (6, 8), (8, 100)):
    v = W_[(W_.proc > lo) & (W_.proc <= hi)]; print(f"   wklad {lo}-{hi}% salda: n {len(v):5d}  wynik sr {v.strata.mean():+6.2f}%  suma {v.usd.sum():+9.1f}")

print("\n=== A) LIMIT NA JEDNA MONETE ===", flush=True)
RA = [B]
for cap in (0.05, 0.06, 0.08, 0.10, 0.12, 0.15):
    for prz in (False, True):
        d = port(f"limit {cap:.0%}{' przyciete' if prz else ''}", PROD, cap=cap, przytnij=prz); RA.append(d)
        print(f"  {d['wariant']}: {d['rocznie']} / {d['spadek']} ({time.time()-T7:.0f}s)", flush=True)
druk(RA)

print("\n=== B) PRZERWA PO STRACIE NA MONECIE (tylko longi) ===", flush=True)
RB = [B]
for pr in (0.05, 0.10, 0.20):
    for hh in (72, 168, 336):
        d = port(f"strata>{pr:.0%} przerwa {hh}h", PROD, cd=pr, cd_h=hh); RB.append(d)
        print(f"  {d['wariant']}: {d['rocznie']} / {d['spadek']} ({time.time()-T7:.0f}s)", flush=True)
druk(RB)

print("\n=== C) TRZECIA NOGA PRZY NAGLYM ZJEZDZIE ===", flush=True)
jjP = PROD.j.to_numpy().astype(int); ffP = PROD.f.to_numpy().astype(int); exP = PROD.ex.to_numpy().astype(int); e1P = PROD.e1.to_numpy()
wyjc = e1P * (1 + (r + KOSZT) / 100)       # cena wyjscia pozycji (z wyniku nogi 1)
RC = [B]
for G in (0.08, 0.12, 0.20):
    traf = np.zeros(len(PROD), bool); r3 = np.zeros(len(PROD))
    for i in np.flatnonzero(mk & np.isfinite(r)):
        a, b = ffP[i] + 1, min(ffP[i] + 24, exP[i] - 1)
        if b < a: continue
        lo = l[a:b + 1, jjP[i]]; cel = l1[i] * (1 - G)
        if np.nanmin(lo) <= cel: traf[i] = True; r3[i] = (wyjc[i] / cel - 1) * 100 - KOSZT
    print(f"  G {G:.0%}: trzecia noga w {traf.sum()} z {(mk & np.isfinite(r)).sum()} pozycji z dokupieniem, sr wynik nogi {r3[traf].mean() if traf.any() else np.nan:+.2f}%  WR {(r3[traf] > 0).mean()*100 if traf.any() else 0:.0f}%")
    for m3 in (1.0, 2.0):
        Q = PROD.copy(); sx0 = Q.sx.to_numpy(); r10 = Q.r1.to_numpy()
        add = np.where(traf, m3, 0.0); Q["r1"] = np.where(traf, (r10 * sx0 + m3 * r3) / (sx0 + add), r10); Q["sx"] = sx0 + add; Q["w2"] = Q.w2.to_numpy() * sx0 / (sx0 + add)
        d = port(f"3. noga -{G:.0%} x{m3:g}", Q); d["noga3"] = int(traf.sum()); RC.append(d)
        print(f"  {d['wariant']}: {d['rocznie']} / {d['spadek']} ({time.time()-T7:.0f}s)", flush=True)
KOL_.append("noga3"); druk(RC)
print(f"czas {time.time()-T7:.0f}s")
