#!/usr/bin/env python3
"""POMYSLY (2026-12-27): na produkcji 26.12 (DEV cel 30 + GL 0,55 + dokupienie nagly zjazd 13,4% x2):
1) KILKA WYPELNIEN NARAZ — czy wejscia DEV, gdy w poprzednich 3 h wypelnilo sie juz kilka innych, sa lepsze/gorsze; stawka x0,5/x1,5.
4) SHORT NIE W ODBICIU — pomin short, gdy indeks altow wzrosl w 24 h przed sygnalem (> 0 / 2 / 5%).
5) SHORT SZYBSZE WYJSCIE NA ODBICIU — odbicie 6/8/10% zamiast 12% (przeliczenie wyjsc tych samych wejsc)."""
import os, time
s1 = open("zbr_flash2.py").read()
exec(s1.split("for cena, re in RE.items():")[0].split('"""', 2)[2])
T6 = time.time()
mk = ok & (x >= 0.134); PROD = dodaj(mk, 2.0, RE["CK"])
def port(w, Pn):
    TX["DEV"] = Pn; mm, W = licz3(w, UBP, **POZ0); d = metryki(w, mm, W, Pn); TX["DEV"] = P; return d
B = port("PRODUKCJA", PROD); print(f"baza PRODUKCJA: {B['rocznie']}%/r spadek {B['spadek']} (oczekiwane ~209 / -24,8)", flush=True)
rk = pd.to_datetime(np.asarray(idx)[ff]).year.to_numpy(); ucz = rk <= 2024

print("\n=== 1) KILKA WYPELNIEN NARAZ (wejscia DEV) ===")
fc = np.bincount(ff, minlength=n + 5)
cum = np.concatenate([[0], np.cumsum(fc)])
NP = np.array([cum[f_] - cum[max(f_ - 3, 0)] for f_ in ff])          # wypelnienia w 3 h PRZED godzina wejscia
NT = fc[ff] - 1                                                       # inne w tej samej godzinie (opis, nie do reguly)
rp = PROD.r1.to_numpy()
def tab(nazwa, X, kub):
    print(f"{nazwa}:  kubelek | 2023-24 n sr med WR | 2025-26 n sr med WR")
    for lab, m_ in kub:
        out = []
        for u in (ucz, ~ucz):
            v = rp[m_(X) & u & np.isfinite(rp)]
            out.append(f"{len(v):5d} {np.mean(v) if len(v) else np.nan:+6.2f} {np.median(v) if len(v) else np.nan:+6.2f} {(v > 0).mean()*100 if len(v) else np.nan:3.0f}%")
        print(f"   {lab:>6} | " + " || ".join(out))
tab("inne w tej samej godzinie (tylko opis)", NT, [("0", lambda X: X == 0), ("1", lambda X: X == 1), ("2-3", lambda X: (X >= 2) & (X <= 3)), ("4+", lambda X: X >= 4)])
tab("wypelnienia w 3 h przed", NP, [("0", lambda X: X == 0), ("1-2", lambda X: (X >= 1) & (X <= 2)), ("3-5", lambda X: (X >= 3) & (X <= 5)), ("6+", lambda X: X >= 6)])
def skala(m_, mn):
    Q = PROD.copy(); Q["sx"] = Q["sx"].to_numpy() * np.where(m_, mn, 1.0); return Q
R1 = [B]
for prog in (1, 3, 6):
    for mn in (0.5, 1.5):
        m_ = NP >= prog; d = port(f"3h przed >= {prog}: x{mn:g}", skala(m_, mn)); d["ile"] = int(m_.sum())
        rng = np.random.default_rng(3); K = [port("k", skala(rng.permutation(m_), mn))["rocznie"] for _ in range(20)]
        d.update(kontr_med=round(float(np.median(K)), 1), bije_los=f"{sum(d['rocznie'] > k_ for k_ in K)}/20" if mn > 1 else f"{sum(d['rocznie'] > k_ for k_ in K)}/20")
        R1.append(d); print(f"  {d['wariant']} ({time.time()-T6:.0f}s)", flush=True)
D1 = pd.DataFrame(R1)
print(D1[[c_ for c_ in ["wariant", "ile", "rocznie", "spadek", "WR", "PF", "r2023", "r2024", "r2025", "r2026", "kontr_med", "bije_los"] if c_ in D1]].to_string(index=False))

print("\n=== SHORT w tescie ===")
SK = "NOWY" if "NOWY" in TX else "SHR"; S0 = TX[SK].copy(); print("short z TX[", SK, "]"); print(f"shortow {len(S0)}, powody {S0.powod.value_counts().to_dict()}, sr {S0.r1.mean():+.2f}% WR {(S0.r1 > 0).mean()*100:.0f}%")
gl = globals(); brak = [v for v in ("ind", "l", "h", "c", "o", "FRc") if v not in gl]
if brak:
    print("brak zmiennych do przeliczenia shorta:", brak)
else:
    def wyjscie(j, f, e, odb, tp=10.0, sl=15.0, HMAX=168):
        ex = min(f + HMAX - 1, n - 1); ll, hh, cc = l[f:ex + 1, j], h[f:ex + 1, j], c[f:ex + 1, j]; okk = np.isfinite(cc)
        if not okk.all():
            q = int(np.argmin(okk)); ll, hh, cc = ll[:q], hh[:q], cc[:q]
        if len(cc) == 0: return None
        BIG = 10 ** 9; t = f - 1
        hit = np.flatnonzero(ll <= e * (1 - tp / 100)); k_tp = int(hit[0]) if len(hit) else BIG
        hs = np.flatnonzero(hh >= e * (1 + sl / 100)); k_sl = int(hs[0]) if len(hs) else BIG
        k_od = BIG
        seg = ind[f:f + len(cc)]; lo_ = np.minimum.accumulate(np.concatenate([[ind[t]], seg]))[1:]
        s_ = np.flatnonzero(seg >= lo_ * (1 + odb))
        if len(s_) and f + int(s_[0]) + 1 < n and np.isfinite(o[f + int(s_[0]) + 1, j]): k_od = int(s_[0]) + 1
        if k_sl < BIG and k_sl <= k_tp and k_sl <= k_od - 1:
            exx = f + k_sl; st = e * (1 + sl / 100); wyj = max(st, o[exx, j]) * 1.001 if k_sl > 0 and np.isfinite(o[exx, j]) else st * 1.001; pw = "stop"
        elif k_tp < BIG and k_tp < k_od: exx = f + k_tp; wyj = e * (1 - tp / 100); pw = "cel"
        elif k_od < len(cc): exx = f + k_od; wyj = o[exx, j]; pw = "odbicie"
        else: exx = f + len(cc) - 1; wyj = cc[-1]; pw = "czas"
        return exx, wyj, (1 - wyj / e) * 100 - KOSZT + float(FRc[exx + 1, j] - FRc[f, j]) * 100, pw
    def przelicz(odb):
        Q = S0.copy(); E = [wyjscie(int(a), int(b), float(e_), odb) for a, b, e_ in zip(S0.j, S0.f, S0.e1)]
        Q["ex"] = [x_[0] for x_ in E]; Q["wyj"] = [x_[1] for x_ in E]; Q["r1"] = [x_[2] for x_ in E]; Q["powod"] = [x_[3] for x_ in E]; return Q
    Z = przelicz(0.12); zg = np.nanmax(np.abs(Z.r1.to_numpy() - S0.r1.to_numpy()))
    print(f"zgodnosc przeliczenia z odbiciem 12% (cel 10, stop 15): max roznica {zg:.4f} pkt — {'TO PRODUKCJA' if zg < 0.01 else 'INNY SHORT NIZ PRODUKCJA (porownania wzgledne)'}")
    def port_s(w, Sn):
        TX[SK] = Sn; d = port(w, PROD); TX[SK] = S0; return d
    fs = S0.f.to_numpy().astype(int); wz24 = ind[fs - 1] / ind[np.maximum(fs - 25, 0)] - 1
    print("shorty wg wzrostu altow w 24 h przed:")
    for lab, m_ in (("<= -5%", wz24 <= -0.05), ("-5..0%", (wz24 > -0.05) & (wz24 <= 0)), ("0..+2%", (wz24 > 0) & (wz24 <= 0.02)), ("> +2%", wz24 > 0.02)):
        v = S0.r1.to_numpy()[m_]; print(f"   {lab:>7}: n {len(v):4d} sr {np.mean(v) if len(v) else np.nan:+6.2f}% WR {(v > 0).mean()*100 if len(v) else 0:3.0f}%")
    R2 = [B]
    for thr in (0.0, 0.02, 0.05):
        m_ = wz24 > thr; d = port_s(f"4) pomin short gdy alty 24h > {thr:+.0%}", S0[~m_]); d["pominiete"] = int(m_.sum())
        rng = np.random.default_rng(5); K = [port_s("k", S0[~rng.permutation(m_)])["rocznie"] for _ in range(20)]
        d.update(kontr_med=round(float(np.median(K)), 1), bije_los=f"{sum(d['rocznie'] > k_ for k_ in K)}/20"); R2.append(d)
        print(f"  {d['wariant']} ({time.time()-T6:.0f}s)", flush=True)
    for odb in (0.06, 0.08, 0.10):
        Q = przelicz(odb); d = port_s(f"5) odbicie {odb:.0%}", Q); d["sr_short"] = round(Q.r1.mean(), 2); R2.append(d)
        print(f"  {d['wariant']} sr shorta {Q.r1.mean():+.2f}% ({time.time()-T6:.0f}s)", flush=True)
    d = port_s("bez shortow (koszyk pusty)", S0.iloc[:0]); R2.append(d)
    D2 = pd.DataFrame(R2)
    print(D2[[c_ for c_ in ["wariant", "pominiete", "sr_short", "rocznie", "spadek", "WR", "PF", "r2023", "r2024", "r2025", "r2026", "kontr_med", "bije_los"] if c_ in D2]].to_string(index=False))
print(f"czas {time.time()-T6:.0f}s")
