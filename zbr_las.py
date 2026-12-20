#!/usr/bin/env python3
"""ZBR — INNE SCIEZKI (2026-12-20, "Dawaj"). Baza: zbr_snp.py (wierny SNP, nowy short, 25/25/30/20, portfel jednego salda).
SCIEZKA 1 — WOLNE PIENIADZE: SNP gra w ~18% dni, short tylko w glebokiej bessie — ich udzialy zwykle stoja. Warianty:
  DEV moze wejsc ponad swoj pulap, do b x (wolne miejsce SNP [i SHR]) — ta sama noga, wiecej miejsc; albo noga DEV x1,5 gdy
  SNP pusty. SNP/SHR maja pierwszenstwo tylko tyle, ze nie ma dzwigni (suma ekspozycji <= saldo) — liczymy, ile ich wejsc
  zablokowal brak pieniedzy.
SCIEZKA 3 — STARE POMYSLY NA SHORTA, PnL DOKLADNY (1 - wyjscie/wejscie):
  a) sprzedaz podbicia: limit = zamkniecie + k x rozstep 14 h, wazny 24 h, cena musi przebic o 1% (jak macd/short_rynek);
  b) short po pompie: zamkniecie >= +100% / +50% wzgledem 7 dni temu, wejscie na otwarciu nast. godziny, cel -20%, max 7 dni;
  c) wybicie dolka 7 d BEZ bramki rynku.
  Kazdy z/bez stopu na monecie; sam + jako koszyk SHR w calym ZBR zamiast obecnego shorta."""
import os, time
src = open("zbr_snp.py").read()
exec(src.split('\npd.set_option("display.width", 260); pd.set_option("display.max_columns", 40)\nSNP_PROSTY')[0])
TX["SNP"] = snp_wierny()
T4 = time.time(); pd.set_option("display.width", 260); pd.set_option("display.max_columns", 40)
print(f"wierny SNP: {len(TX['SNP'])} tx", flush=True)


def portfel3(udz, sk="NOWY", maska=None, wycena=True, pozycz=(), b=0.0, noga_x=1.0):
    """portfel2 + pozyczanie wolnego miejsca innych koszykow przez DEV i licznik zablokowanych wejsc."""
    ev = []
    for zr in [z for z in KOL if udz.get(z, 0) > 0]:
        k = sk if zr == "SHR" else zr; P = TX[k]
        if maska is not None: P = P[maska[k]]
        for rw in P.itertuples(index=False):
            ev.append((rw.f, 1, zr, rw))
            if rw.f2 >= 0: ev.append((rw.f2, 2, zr, rw))
            ev.append((rw.ex + 1, 0, zr, rw))
    ev.sort(key=lambda x: (x[0], x[1]))
    saldo, szczyt = START, START
    otw, ekspo, zajete = {}, {z: 0.0 for z in KOL}, {}
    dzien, s_dzien, wyn_dzien = -1, START, 0.0
    wynik = []; blok = {z: 0 for z in KOL}; sygn = {z: 0 for z in KOL}; poz_n = 0
    for g, typ, zr, rw in ev:
        key = id(rw); d_ = g // 24
        if d_ != dzien: dzien, s_dzien, wyn_dzien = d_, saldo, 0.0
        if typ == 0:
            p = otw.pop(key, None)
            if p is None: continue
            usd = p["u1"] * rw.r1 / 100 + (p["u2"] * rw.r2 / 100 if p["u2"] else 0.0)
            saldo += usd; szczyt = max(szczyt, saldo); wyn_dzien += usd
            ekspo[zr] -= p["u1"] + p["u2"]
            z = zajete[rw.j]; z[1] -= 1
            if z[1] == 0: del zajete[rw.j]
            wynik.append((rw.ex, zr, usd, p["u1"] + p["u2"], p["f"], rw.j, p["u1"], p["u2"], rw)); continue
        baza = (max(saldo, 0) // KROK) * KROK; skala = baza / START
        hm = next((x for prog, x in HAM if (szczyt - saldo) / szczyt >= prog), 1.0)
        wolne_inne = sum(max(0.0, udz.get(z, 0) * saldo - ekspo[z]) for z in pozycz) if zr == "DEV" else 0.0
        if typ == 2:
            p = otw.get(key)
            if p is None: continue
            u2 = NOGA * udz[zr] * skala * hm * rw.w2 * p["nx"]
            if u2 > 0 and ekspo[zr] + u2 <= udz[zr] * saldo + b * wolne_inne and sum(ekspo.values()) + u2 <= saldo:
                p["u2"] = u2; ekspo[zr] += u2
            continue
        sygn[zr] += 1
        if wyn_dzien <= -DZIENNY * s_dzien: continue
        kier = -1 if zr == "SHR" else 1
        z = zajete.get(rw.j)
        if z and z[0] != kier: continue
        if z and zr in ("DEV", "SNP") and any(q["zr"] == zr and q["j"] == rw.j for q in otw.values()): continue
        nx = 1.0
        if zr == "SHR":
            if sum(1 for q in otw.values() if q["zr"] == "SHR") >= MAKS_S: continue
            u1 = udz["SHR"] * baza / MAKS_S * hm; lim = udz["SHR"] * saldo
        elif zr == "TRD":
            u1 = udz["TRD"] / 2 * baza; lim = udz["TRD"] * saldo + 1e-6
        else:
            if zr == "DEV" and noga_x != 1.0 and ekspo["SNP"] <= 1e-9: nx = noga_x
            u1 = NOGA * udz[zr] * skala * hm * nx; lim = udz[zr] * saldo * (1 - REZ) + (b * wolne_inne if zr == "DEV" else 0.0)
        if u1 <= 0 or ekspo[zr] + u1 > lim: continue
        if sum(ekspo.values()) + u1 > saldo: blok[zr] += 1; continue          # brak pieniedzy (bez dzwigni)
        if zr == "DEV" and ekspo["DEV"] + u1 > udz["DEV"] * saldo * (1 - REZ): poz_n += 1
        otw[key] = {"zr": zr, "j": rw.j, "u1": u1, "u2": 0.0, "f": g, "nx": nx}; ekspo[zr] += u1
        zajete.setdefault(rw.j, [kier, 0])[1] += 1
    W = pd.DataFrame([(a, b_, c_, d, e, j) for a, b_, c_, d, e, j, *_ in wynik], columns=["ex", "zr", "usd", "wklad", "f", "j"])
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
    return W, zamk, rowno, dict(blok=blok, sygn=sygn, dev_na_pozyczce=poz_n)


def licz3(nm, udz, **kw):
    W, zamk, rowno, info = portfel3(udz, **kw)
    mm, W = miary(W, zamk, rowno, nm)
    mm["ocena"] = round(mm["rocznie_proc"] / abs(mm["spadek_z_otwartymi"]), 2)
    mm["SNP_zablok"] = info["blok"]["SNP"]; mm["SHR_zablok"] = info["blok"]["SHR"]; mm["DEV_pozycz"] = info["dev_na_pozyczce"]
    return mm, W

print("\n=== SCIEZKA 1: WOLNE PIENIADZE SNP/SHORTA DLA DEV (25/25/30/20, z wycena otwartych) ===", flush=True)
S1 = [("obecny", {}), ("DEV + 50% wolnego SNP", {"pozycz": ("SNP",), "b": 0.5}), ("DEV + 100% wolnego SNP", {"pozycz": ("SNP",), "b": 1.0}),
      ("DEV + 50% wolnego SNP i shorta", {"pozycz": ("SNP", "SHR"), "b": 0.5}), ("DEV + 100% wolnego SNP i shorta", {"pozycz": ("SNP", "SHR"), "b": 1.0}),
      ("noga DEV x1,5 gdy SNP pusty", {"noga_x": 1.5}), ("noga DEV x1,5 gdy SNP pusty + 100% wolnego SNP", {"noga_x": 1.5, "pozycz": ("SNP",), "b": 1.0})]
R = []; WS = {}
for nm, kw in S1:
    mm, W = licz3(nm, U0, **kw); R.append(mm); WS[nm] = (kw, W)
    print(f"  {nm}: {mm['rocznie_proc']}% / {mm['spadek_z_otwartymi']}% ({time.time()-T4:.0f}s)", flush=True)
D1 = pd.DataFrame(R).drop(columns=["najg_mies"]); print(D1.to_string(index=False))
for nm in ("obecny", D1[D1.wariant != "obecny"].sort_values("ocena", ascending=False).wariant.iloc[0]):
    W = WS[nm][1]; W["rok"] = idx[W.ex.to_numpy()].year
    print(f"\n{nm} — wynik $ koszykow po latach:"); print(W.pivot_table(index="zr", columns="rok", values="usd", aggfunc="sum").round(0).to_string())


# ---------------------------------------------- sciezka 3: generator shortow ------------------------------------------------
def short_gen(S, tryb="otwarcie", k=1.0, tp=None, H=168, sl=None, pen=1.0, nazwa=""):
    """S: maska sygnalu (n x m). tryb 'otwarcie' = wejscie na otwarciu nast. godziny (-0,1%); 'limit' = limit c + k*roz,
    wazny 24 h, wypelnienie gdy szczyt >= limit x (1 + pen%). Wyjscia: cel tp%, stop sl% (w tej samej godzinie co cel -> stop),
    czas H. PnL dokladny."""
    out = []; BIG = 10 ** 9
    for j in range(m):
        if j == jb: continue
        T = np.flatnonzero(S[:, j]); T = T[(T >= start) & (T < n - H - 30)]
        nast = -1
        for t in T:
            if t < nast: continue
            if tryb == "otwarcie":
                if not np.isfinite(o[t + 1, j]): continue
                e, f = o[t + 1, j] * 0.999, t + 1
            else:
                if not (np.isfinite(roz[t, j]) and roz[t, j] > 0 and np.isfinite(c[t, j])): continue
                L = c[t, j] + k * roz[t, j]
                hh = h[t + 1:t + 25, j]; tr = np.flatnonzero(hh >= L * (1 + pen / 100))
                if not len(tr): nast = t + 25; continue
                e, f = L, t + 1 + int(tr[0])
            ex = min(f + H - 1, n - 1); ll, hh, cc = l[f:ex + 1, j], h[f:ex + 1, j], c[f:ex + 1, j]; ok = np.isfinite(cc)
            if not ok.all():
                q = int(np.argmin(ok)); ll, hh, cc = ll[:q], hh[:q], cc[:q]
            if len(cc) == 0: nast = f + 1; continue
            k_tp = BIG; k_sl = BIG
            if tp:
                x = np.flatnonzero(ll <= e * (1 - tp / 100)); k_tp = int(x[0]) if len(x) else BIG
            if sl:
                x = np.flatnonzero(hh >= e * (1 + sl / 100)); k_sl = int(x[0]) if len(x) else BIG
            if k_sl < BIG and k_sl <= k_tp:
                exx = f + k_sl; st = e * (1 + sl / 100)
                wyj = (max(st, o[exx, j]) if k_sl > 0 and np.isfinite(o[exx, j]) else st) * 1.001; pw = "stop"
            elif k_tp < BIG:
                exx = f + k_tp; wyj = e * (1 - tp / 100); pw = "cel"
            else:
                exx = f + len(cc) - 1; wyj = cc[-1]; pw = "czas"
            r = (1 - wyj / e) * 100 - KOSZT + float(FRc[exx + 1, j] - FRc[f, j]) * 100
            out.append(("SHR", j, f, -1, exx, e, np.nan, 0.0, wyj, r, np.nan, pw)); nast = exx + 1
    return pd.DataFrame(out, columns=["zr", "j", "f", "f2", "ex", "e1", "e2", "w2", "wyj", "r1", "r2", "powod"])

print("\n=== SCIEZKA 3: STARE POMYSLY NA SHORTA, PnL DOKLADNY ===", flush=True)
BESSA = BR["ind<sr168&720"][:, None]
WSZ = U2 & np.isfinite(c)
with np.errstate(invalid="ignore", divide="ignore"):
    c7 = np.vstack([np.full((168, m), np.nan), c[:-168]]); pom = c / c7 - 1
GEN = []
for kk in (1.0, 2.0):
    for brn, BM in (("bez bramki", WSZ), ("bessa", WSZ & BESSA)):
        for H, tp in ((24, None), (72, 10.0), (168, 10.0)):
            for sl in (None, 15):
                GEN.append((f"podbicie {kk:.0f}roz {brn} {H}h cel{tp or 0:.0f} stop{sl or 0}", BM, dict(tryb="limit", k=kk, tp=tp, H=H, sl=sl)))
for prog in (1.0, 0.5):
    for sl in (None, 30, 50):
        GEN.append((f"pompa +{prog:.0%} cel20 7d stop{sl or 0}", U2 & (pom >= prog), dict(tp=20.0, H=168, sl=sl)))
for sl in (None, 15):
    GEN.append((f"wybicie 7d bez bramki cel10 168h stop{sl or 0}", (c < lo7) & U2, dict(tp=10.0, H=168, sl=sl)))
R = []
for nm, S_, kw in GEN:
    P = short_gen(S_, **kw)
    if len(P) < 30: print(f"  {nm}: za malo ({len(P)})"); continue
    TX[nm] = P; r = P.r1.to_numpy(); rok = idx[P.f.to_numpy()].year
    m1, _ = licz3(nm, {"DEV": 0, "SNP": 0, "SHR": .30, "TRD": 0}, sk=nm, wycena=False)
    R.append(dict(wariant=nm, tx=len(P), tx_dzien=round(len(P) / dni, 2), WR=round(100 * (r > 0).mean(), 1), sr_proc=round(r.mean(), 3),
                  p1=round(np.percentile(r, 1), 1), najg=round(r.min(), 1), **{f"sr{y}": round(r[rok == y].mean(), 2) for y in (2023, 2024, 2025, 2026)},
                  lat_plus=int(sum(r[rok == y].mean() > 0 for y in (2023, 2024, 2025, 2026))), sam_rocznie=m1["rocznie_proc"], sam_spadek=m1["spadek_zamk"]))
    print(f"  {nm}: {len(P)} tx, sr {r.mean():.3f}% ({time.time()-T4:.0f}s)", flush=True)
TX["NOWY_ref"] = TX["NOWY"]; r = TX["NOWY"].r1.to_numpy(); rok = idx[TX["NOWY"].f.to_numpy()].year
m1, _ = licz3("NOWY", {"DEV": 0, "SNP": 0, "SHR": .30, "TRD": 0}, sk="NOWY", wycena=False)
R.append(dict(wariant="(odniesienie) OBECNY short ZBR", tx=len(r), tx_dzien=round(len(r) / dni, 2), WR=round(100 * (r > 0).mean(), 1), sr_proc=round(r.mean(), 3),
              p1=round(np.percentile(r, 1), 1), najg=round(r.min(), 1), **{f"sr{y}": round(r[rok == y].mean(), 2) for y in (2023, 2024, 2025, 2026)},
              lat_plus=int(sum(r[rok == y].mean() > 0 for y in (2023, 2024, 2025, 2026))), sam_rocznie=m1["rocznie_proc"], sam_spadek=m1["spadek_zamk"]))
D3 = pd.DataFrame(R).sort_values("sam_rocznie", ascending=False); print(D3.to_string(index=False))

print("\n=== SCIEZKA 3 w CALYM ZBR: najlepsze 4 (wg sam_rocznie, min. 3 lata na plus) zamiast obecnego shorta (z wycena) ===", flush=True)
kand = [x for x in D3[(D3.lat_plus >= 3) & ~D3.wariant.str.startswith("(odn")].wariant][:4]
R = []
mm, _ = licz3("OBECNY short", U0); R.append(mm)
for nm in kand:
    mm, _ = licz3(nm, U0, sk=nm); R.append(mm)
print(pd.DataFrame(R).drop(columns=["najg_mies"]).to_string(index=False))

print("\n=== ODPORNOSC: obecny vs najlepszy z kazdej sciezki (100 losowan, -30% sygnalow) ===", flush=True)
best1 = D1[D1.wariant != "obecny"].sort_values("ocena", ascending=False).wariant.iloc[0]
TST = [("obecny", {}), (best1, WS[best1][0])] + ([(kand[0], {"sk": kand[0]})] if kand else [])
R = []
for nm, kw in TST:
    rng = np.random.default_rng(19); L = []
    for i in range(100):
        mk = {k_: rng.random(len(v_)) >= 0.30 for k_, v_ in TX.items()}
        mm, _ = licz3(nm, U0, maska=mk, wycena=(i < 20), **kw); L.append(mm)
    L = pd.DataFrame(L); ly = L[["r2023", "r2024", "r2025", "r2026"]].to_numpy()
    R.append(dict(wariant=nm, los_p5=round(np.percentile(L.rocznie_proc, 5), 1), los_med=round(L.rocznie_proc.median(), 1),
                  spadek_med=round(L.spadek_z_otwartymi.iloc[:20].median(), 1), spadek_najg=round(L.spadek_z_otwartymi.iloc[:20].min(), 1),
                  r2025_med=round(L.r2025.median(), 1), lat_minus=f"{100 * (ly < 0).mean():.1f}%"))
    print(f"  {nm} ({time.time()-T4:.0f}s)", flush=True)
print(pd.DataFrame(R).to_string(index=False))
print(f"\nkoniec ({time.time()-T4:.0f}s)")
