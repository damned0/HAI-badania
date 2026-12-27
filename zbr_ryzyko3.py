#!/usr/bin/env python3
"""RYZYKO3 (2026-12-27): RAZEM przerwa po stracie (>10%, 72 h, longi) + cel DEV +40% na zmiennych monetach (reszta +30%).
Zmienna moneta = sredni rozstep godzinowy z 14 h przed wejsciem / cena > prog (tercyl z 2023-24 = 2,81%; tez 60. i 75. centyl).
Kontrola celu: +40% na LOSOWEJ trzeciej czesci wejsc (20 losowan)."""
import os, time
s2 = open("zbr_ryzyko2.py").read()
exec(s2.split("\nprint(\"\\n=== B') KONTROLA")[0].split('"""', 2)[2])
d_ = s2.split('print("\\n=== D) DYNAMICZNY CEL DEV WG ZMIENNOSCI ===", flush=True)')[1].split("\nRD = [B]")[0]
exec(d_)
T9 = time.time()
TER0 = ter.copy(); rk_ = pd.to_datetime(np.asarray(idx)[ff]).year.to_numpy()
R = [B]
def run(w, tps=None, cd=False, ter_=None):
    global ter
    ter = TER0 if ter_ is None else ter_
    Q = PROD if tps is None else sklad(tps)
    d = port2(w, Q, cd=0.10, cd_h=72) if cd else port2(w, Q); ter = TER0; return d
d = run("przerwa >10% 72h", cd=True); R.append(d)
for w, cd in (("cel 30/30/40", False), ("RAZEM przerwa + cel 30/30/40", True)):
    d = run(w, (0.30, 0.30, 0.40), cd)
    rng = np.random.default_rng(11); K = [run("k", (0.30, 0.30, 0.40), cd, rng.permutation(TER0))["rocznie"] for _ in range(20)]
    d["kontr_med"] = round(float(np.median(K)), 1); d["bije_los"] = f"{sum(d['rocznie'] > k_ for k_ in K)}/20"; R.append(d)
    print(f"  {w}: {d['rocznie']} / {d['spadek']}  kontrola {d['kontr_med']} ({d['bije_los']})  ({time.time()-T9:.0f}s)", flush=True)
d = run("RAZEM przerwa + cel 20/30/40", (0.20, 0.30, 0.40), True); R.append(d)
for pc in (60, 75):
    q_ = np.nanpercentile(roz[rk_ <= 2024], pc); t2 = np.where(roz > q_, 2, 1)
    d = run(f"RAZEM przerwa + cel 40 powyzej {pc}. centyla ({q_*100:.2f}%)", (0.30, 0.30, 0.40), True, t2); d["udz_40"] = round(float((t2 == 2).mean()), 2); R.append(d)
    print(f"  {d['wariant']}: {d['rocznie']} / {d['spadek']}", flush=True)
KOL_ += ["kontr_med", "bije_los", "udz_40"]; druk(R)
print(f"prog tercyla (2023-24): {q2*100:.2f}% sredniego rozstepu godzinowego z 14 h; udzial wejsc DEV powyzej: 2023-24 {(roz[rk_<=2024] > q2).mean():.2f}, 2025-26 {(roz[rk_>2024] > q2).mean():.2f}")
print(f"czas {time.time()-T9:.0f}s")
