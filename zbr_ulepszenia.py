#!/usr/bin/env python3
"""ZBR ULEPSZENIA (2026-12-19, "Tak zrob") — po wdrozeniu nowego shorta (bramka +indeks 30 d <= -10%, cel 10%, stop 15%).
Baza = ZBR 25/25/30/20 z nowym shortem. Sprawdza: (1) hamulec wspolny / osobny dla koszyka / bez, (2) podzial udzialow,
(3) stop dzienny i rezerwa na dokladki, (4) laczenie najlepszych, odpornosc 100 losowan, (5) tempo wypelnien longow
po miesiacach (do porownania z papierem: od 04.12 ok. 1,9 DEV i 1,6 SNP dziennie). Kolejnosc koszykow STALA (DEV, SNP, SHR, TRD)
— w zbr_calosc/zbr_alokacja kolejnosc z set() dawala szum +-1 pkt."""
import os, time
src = open("zbr_alokacja.py").read()
exec(src.split('\npd.set_option("display.width", 260)')[0])
T2 = time.time()
TX["NOWY"] = shorty2(0.12, 10.0, 168, 15, "+ind30")
print("nowy short:", len(TX["NOWY"]), TX["NOWY"].powod.value_counts().to_dict(), flush=True)
KOL = ("DEV", "SNP", "SHR", "TRD")


def portfel2(udz, zrodla=KOL, sk="NOWY", maska=None, wycena=False, ham_tryb="wspolny", ham=HAM, dzienny=DZIENNY, rez=REZ):
    ev = []
    for zr in [z for z in KOL if z in zrodla and udz.get(z, 0) > 0]:
        k = sk if zr == "SHR" else zr
        P = TX[k]
        if maska is not None: P = P[maska[k]]
        for rw in P.itertuples(index=False):
            ev.append((rw.f, 1, zr, rw))
            if rw.f2 >= 0: ev.append((rw.f2, 2, zr, rw))
            ev.append((rw.ex + 1, 0, zr, rw))
    ev.sort(key=lambda x: (x[0], x[1]))
    saldo, szczyt = START, START
    kw = {z: udz.get(z, 0) * START for z in KOL}; ksz = dict(kw)       # kapital koszyka (udzial startowy + wynik) i jego szczyt
    otw, ekspo, zajete = {}, {z: 0.0 for z in KOL}, {}
    dzien, s_dzien, wyn_dzien = -1, START, 0.0
    wynik = []
    def hamulec(zr):
        if ham_tryb == "brak": return 1.0
        if ham_tryb == "koszyk":
            dd = (ksz[zr] - kw[zr]) / ksz[zr] if ksz[zr] > 0 else 1.0
        else:
            dd = (szczyt - saldo) / szczyt
        return next((x for prog, x in ham if dd >= prog), 1.0)
    for g, typ, zr, rw in ev:
        key = id(rw); d_ = g // 24
        if d_ != dzien: dzien, s_dzien, wyn_dzien = d_, saldo, 0.0
        if typ == 0:
            p = otw.pop(key, None)
            if p is None: continue
            usd = p["u1"] * rw.r1 / 100 + (p["u2"] * rw.r2 / 100 if p["u2"] else 0.0)
            saldo += usd; szczyt = max(szczyt, saldo); wyn_dzien += usd
            kw[zr] += usd; ksz[zr] = max(ksz[zr], kw[zr])
            ekspo[zr] -= p["u1"] + p["u2"]
            z = zajete[rw.j]; z[1] -= 1
            if z[1] == 0: del zajete[rw.j]
            wynik.append((rw.ex, zr, usd, p["u1"] + p["u2"], p["f"], rw.j, p["u1"], p["u2"], rw)); continue
        baza = (max(saldo, 0) // KROK) * KROK; skala = baza / START; hm = hamulec(zr)
        if typ == 2:
            p = otw.get(key)
            if p is None: continue
            u2 = NOGA * udz[zr] * skala * hm * rw.w2
            if u2 > 0 and ekspo[zr] + u2 <= udz[zr] * saldo and sum(ekspo.values()) + u2 <= saldo:
                p["u2"] = u2; ekspo[zr] += u2
            continue
        if dzienny and wyn_dzien <= -dzienny * s_dzien: continue
        kier = -1 if zr == "SHR" else 1
        z = zajete.get(rw.j)
        if z and z[0] != kier: continue
        if z and zr in ("DEV", "SNP") and any(q["zr"] == zr and q["j"] == rw.j for q in otw.values()): continue
        if zr == "SHR":
            if sum(1 for q in otw.values() if q["zr"] == "SHR") >= MAKS_S: continue
            u1 = udz["SHR"] * baza / MAKS_S * hm; lim = udz["SHR"] * saldo
        elif zr == "TRD":
            u1 = udz["TRD"] / 2 * baza; lim = udz["TRD"] * saldo + 1e-6
        else:
            u1 = NOGA * udz[zr] * skala * hm; lim = udz[zr] * saldo * (1 - rez)
        if u1 <= 0 or ekspo[zr] + u1 > lim or sum(ekspo.values()) + u1 > saldo: continue
        otw[key] = {"zr": zr, "j": rw.j, "u1": u1, "u2": 0.0, "f": g}; ekspo[zr] += u1
        zajete.setdefault(rw.j, [kier, 0])[1] += 1
    W = pd.DataFrame([(a, b, c_, d, e, j) for a, b, c_, d, e, j, *_ in wynik], columns=["ex", "zr", "usd", "wklad", "f", "j"])
    zr_h = np.zeros(n + 2); np.add.at(zr_h, W.ex.to_numpy() + 1, W.usd.to_numpy())
    zamk = START + np.cumsum(zr_h)[:n]; rowno = zamk
    if wycena:
        mtm = np.zeros(n + 2)
        for ex, zr, usd, wk, f, j, u1, u2, rw in wynik:
            kier = -1 if zr == "SHR" else 1
            for u, e, od in ((u1, rw.e1, f), (u2, rw.e2, rw.f2)):
                if not u or od < 0 or od > ex: continue
                cc = c[od:ex + 1, j].astype(float); cc = np.where(np.isfinite(cc), cc, e)
                mtm[od:ex + 1] += u * kier * (cc / e - 1)
        rowno = zamk + mtm[:n]
    return W, zamk, rowno


def licz(nm, udz, **kw):
    W, zamk, rowno = portfel2(udz, **kw)
    mm, W = miary(W, zamk, rowno, nm)
    mm["ocena"] = round(mm["rocznie_proc"] / abs(mm["spadek_z_otwartymi"]), 2)
    return mm, W

pd.set_option("display.width", 260); pd.set_option("display.max_columns", 40)
U0 = {"DEV": .25, "SNP": .25, "SHR": .30, "TRD": .20}
def tabela(tyt, lista):
    print(f"\n=== {tyt} (z wycena otwartych) ===", flush=True); R = []
    for nm, u, kw in lista:
        mm, _ = licz(nm, u, wycena=True, **kw); R.append(mm)
    D = pd.DataFrame(R).drop(columns=["najg_mies"]); print(D.to_string(index=False), f"({time.time()-T2:.0f}s)", flush=True); return D

tabela("1) HAMULEC", [("wspolny 15:0,5 25:0,25 (obecny)", U0, {}), ("osobny dla koszyka", U0, {"ham_tryb": "koszyk"}),
                      ("bez hamulca", U0, {"ham_tryb": "brak"}),
                      ("wspolny lagodniejszy 20:0,5 30:0,25", U0, {"ham": [(0.30, 0.25), (0.20, 0.5)]}),
                      ("osobny, ostrzejszy 10:0,5 20:0,25", U0, {"ham_tryb": "koszyk", "ham": [(0.20, 0.25), (0.10, 0.5)]})])
AL = {"25/25/30/20 (obecny)": U0, "27,5/27,5/25/20": {"DEV": .275, "SNP": .275, "SHR": .25, "TRD": .20},
      "30/30/20/20": {"DEV": .30, "SNP": .30, "SHR": .20, "TRD": .20}, "32,5/32,5/15/20": {"DEV": .325, "SNP": .325, "SHR": .15, "TRD": .20},
      "35/35/10/20": {"DEV": .35, "SNP": .35, "SHR": .10, "TRD": .20}, "25/25/20/30": {"DEV": .25, "SNP": .25, "SHR": .20, "TRD": .30},
      "30/20/30/20 (wiecej DEV)": {"DEV": .30, "SNP": .20, "SHR": .30, "TRD": .20}, "30/30/25/15": {"DEV": .30, "SNP": .30, "SHR": .25, "TRD": .15},
      "25/25/40/10": {"DEV": .25, "SNP": .25, "SHR": .40, "TRD": .10}}
D2 = tabela("2) PODZIAL (DEV/SNP/SHORT/TREND)", [(k, v, {}) for k, v in AL.items()])
tabela("3) STOP DZIENNY i REZERWA NA DOKLADKI", [("dzienny 8%, rezerwa 30% (obecne)", U0, {}), ("bez stopu dziennego", U0, {"dzienny": None}),
       ("dzienny 5%", U0, {"dzienny": 0.05}), ("dzienny 12%", U0, {"dzienny": 0.12}), ("rezerwa 0", U0, {"rez": 0.0}),
       ("rezerwa 15%", U0, {"rez": 0.15}), ("rezerwa 50%", U0, {"rez": 0.5})])

print("\n=== 4) LACZENIE i ODPORNOSC (100 losowan bez 30% sygnalow; spadek z otwartymi z pierwszych 20) ===", flush=True)
top = list(D2.sort_values("ocena", ascending=False).wariant[:2])
KAND = [("OBECNY (25/25/30/20, hamulec wspolny)", U0, {})]
for t in top:
    KAND += [(f"{t}", AL[t], {}), (f"{t} + hamulec osobny", AL[t], {"ham_tryb": "koszyk"})]
KAND += [("obecny + hamulec osobny", U0, {"ham_tryb": "koszyk"})]
seen = set(); R = []
for nm, u, kw in KAND:
    if nm in seen: continue
    seen.add(nm); mm0, _ = licz(nm, u, wycena=True, **kw)
    rng = np.random.default_rng(19); L = []
    for i in range(100):
        mk = {k_: rng.random(len(v_)) >= 0.30 for k_, v_ in TX.items()}
        mm, _ = licz(nm, u, maska=mk, wycena=(i < 20), **kw); L.append(mm)
    L = pd.DataFrame(L); ly = L[["r2023", "r2024", "r2025", "r2026"]].to_numpy()
    R.append(dict(wariant=nm, rocznie=mm0["rocznie_proc"], spadek=mm0["spadek_z_otwartymi"], los_p5=round(np.percentile(L.rocznie_proc, 5), 1),
                  los_med=round(L.rocznie_proc.median(), 1), los_spadek_med=round(L.spadek_z_otwartymi.iloc[:20].median(), 1),
                  los_spadek_najg=round(L.spadek_z_otwartymi.iloc[:20].min(), 1), r2025_med=round(L.r2025.median(), 1),
                  lat_minus=f"{100 * (ly < 0).mean():.1f}%"))
    print(f"  {nm} ({time.time()-T2:.0f}s)", flush=True)
print(pd.DataFrame(R).to_string(index=False))

print("\n=== 5) TEMPO WYPELNIEN LONGOW (sam generator, bez limitow portfela; transakcje dziennie wg miesiaca wejscia) ===")
for zr in ("DEV", "SNP"):
    P = TX[zr]; mies = pd.Series(1, index=idx[P.f.to_numpy()]).resample("ME").sum()
    dn = mies.index.days_in_month
    print(f"  {zr}: srednio {len(P) / dni:.2f}/d | 2026 miesiacami:", {d.strftime('%Y-%m'): round(v / k_, 2) for d, v, k_ in zip(mies.index, mies.values, dn) if d.year == 2026})
WA, _, _ = portfel2(U0)
for zr in ("DEV", "SNP"):
    x = WA[WA.zr == zr]; mies = pd.Series(1, index=idx[x.f.to_numpy()]).resample("ME").sum()
    print(f"  {zr} w portfelu (po limitach): srednio {len(x) / dni:.2f}/d | 2026:", {d.strftime('%Y-%m'): round(v / d.days_in_month, 2) for d, v in mies.items() if d.year == 2026})
print(f"\nkoniec ({time.time()-T2:.0f}s)")
