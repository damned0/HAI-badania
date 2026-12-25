#!/usr/bin/env python3
"""KNOTY-01 (2026-12-25, "Tak zgadzam licz"; plan uzytkowniczki): czy cechy knotow poprawiaja ZBR po kosztach, bez pogorszenia spadku.
NA REGULACH, nie na modelach (HAI nie ma aktywnego modelu). Baza = PRODUKCJA 22.12 (DEV 35% 60 h + rotacja, SNP 25%, SHR 20%).
Interwal 1h (5m/15m w kroku 2). Cechy ze swiecy f-1 = ostatnia ZAMKNIETA przed godzina wejscia (ZBR moze wtedy zdjac zlecenie /
nie otworzyc shorta) — bez zagladania w przyszlosc. ATR(14) = srednia 14 h z true range (prawdziwy ATR, nie rozstep 14 h).
  R=H-L, UW=H-max(O,C), LW=min(O,C)-L, B=|C-O|; UR=UW/R, LR=LW/R, BR=B/R, CL=(C-L)/R, ASYM=(LW-UW)/R, UWA=UW/ATR, LWA=LW/ATR, RA=R/ATR;
  plus z 24 h: LWA24 = najwiekszy dolny knot/ATR, UWA24 = najwiekszy gorny knot/ATR. R=0 -> brak (nigdy nie usuwa wejscia).
0. DIAGNOSTYKA (samodzielna wartosc): sredni wynik wejscia w tercylach cechy, osobno 2023-24 / 2025-26 / rynek BTC 30 d w gore-w dol /
   zmiennosc BTC wysoka-niska. Tercyle z wejsc 2023-24 danego koszyka.
A BASE   produkcja.
B KNOTY  filtr: odrzuc wejscia z dolnego albo gornego tercyla cechy (osobno DEV / SNP / SHR).
C KNOTY+KONTEKST  odrzuc tylko gdy tercyl cechy ORAZ kontekst: duza/mala swieca (RA T3/T1) albo cena nisko/wysoko w pudelku 48 h.
D ABLACJA  SNP bez obowiazkowego zmiecenia; DEV z obowiazkowym zmieceniem (tak gra DEV na zywo, w tescie go nie ma);
   DEV jak na zywo (zmiecenie + szeroka wstega + >=2 z 4 warunkow).
Wybor na 2023-24, sprawdzenie 2025-26; 5 najlepszych B/C: odpornosc 100 losowan (bez 30% wejsc) + kontrola (ta sama liczba wejsc
usunieta losowo, 30 razy). Metryki: %/rok, spadek z otwartymi, TxPD, WR, PF (z portfela, po kosztach i fundingu)."""
import os, time
src = open("zbr_sila.py").read()
exec(src.split("\ndef ranga(L):")[0])
TX["DEV"] = DEV0.assign(sx=1.0)
UB = dict(UB); UB["DEV"] = UB["DEV"] + 0.10; UB["SHR"] = 0.20
T20 = time.time(); pd.set_option("display.width", 320); pd.set_option("display.max_columns", 40); pd.set_option("display.max_rows", 500)
DNI = (idx[-1] - idx[start]).days

def metryki(mm, W):
    u = W.usd.to_numpy()
    return dict(rocznie=mm["rocznie_proc"], spadek=mm["spadek_z_otwartymi"], TxPD=round(len(u) / DNI, 2), WR=round((u > 0).mean() * 100, 1),
                PF=round(u[u > 0].sum() / max(-u[u <= 0].sum(), 1e-9), 2), **{f"r{y}": mm[f"r{y}"] for y in LATA},
                ucz=round((mm["r2023"] + mm["r2024"]) / 2, 1), spr=round((mm["r2025"] + mm["r2026"]) / 2, 1))
mm0, W0 = licz3("PRODUKCJA", UB, **POZ0); B0 = metryki(mm0, W0)
print(f"produkcja: {B0} (oczekiwane ~124,1 / -20,0)", flush=True)

# ---------- cechy knotow na kazdej swiecy (macierze n x m) ----------
with np.errstate(invalid="ignore", divide="ignore"):
    R_ = h - l; UW_ = h - np.fmax(o, c); LW_ = np.fmin(o, c) - l; BD_ = np.abs(c - o)
    cp = np.vstack([np.full((1, m), np.nan, np.float32), c[:-1]])
    TR = np.fmax(R_, np.fmax(np.abs(h - cp), np.abs(l - cp)))
    ATR = pd.DataFrame(TR).rolling(14, min_periods=12).mean().to_numpy().astype(np.float32)
    Rz = np.where(R_ > 0, R_, np.nan); Az = np.where(ATR > 0, ATR, np.nan)
    CE = {"UR": UW_ / Rz, "LR": LW_ / Rz, "BR": BD_ / Rz, "CL": (c - l) / Rz, "ASYM": (LW_ - UW_) / Rz,
          "UWA": UW_ / Az, "LWA": LW_ / Az, "RA": R_ / Az}
    CE["LWA24"] = pd.DataFrame(CE["LWA"]).rolling(24, min_periods=20).max().to_numpy()
    CE["UWA24"] = pd.DataFrame(CE["UWA"]).rolling(24, min_periods=20).max().to_numpy()
    hi48 = pd.DataFrame(h).rolling(48, min_periods=46).max().to_numpy(); lo48 = pd.DataFrame(l).rolling(48, min_periods=46).min().to_numpy()
    CE["BOX"] = (c - lo48) / np.where(hi48 > lo48, hi48 - lo48, np.nan)
del R_, UW_, LW_, BD_, cp, TR, Rz, Az, hi48, lo48
jb = kol.index("BTCUSDT") if "BTCUSDT" in kol else None
with np.errstate(invalid="ignore", divide="ignore"):
    BTC30 = c[:, jb] / np.concatenate([np.full(720, np.nan), c[:-720, jb]]) - 1
    BTCZ = pd.Series(rp[:, jb]).rolling(168, min_periods=100).mean().to_numpy()
CECHY = ["UR", "LR", "BR", "CL", "ASYM", "UWA", "LWA", "RA", "LWA24", "UWA24"]
KOSZ = [k for k in ("DEV", "SNP", "SHR") if k in TX]
print(f"cechy policzone ({time.time()-T20:.0f}s), koszyki {KOSZ}, wejsc {[len(TX[k]) for k in KOSZ]}", flush=True)

F = {}; TERC = {}
for k in KOSZ:
    P = TX[k]; jj = P.j.to_numpy().astype(int); ff = P.f.to_numpy().astype(int) - 1
    F[k] = {nm: CE[nm][ff, jj].astype(float) for nm in CECHY + ["BOX"]}
    F[k]["_rok"] = pd.to_datetime(np.asarray(idx)[ff + 1]).year.to_numpy()
    F[k]["_btc30"] = BTC30[ff]; F[k]["_btcz"] = BTCZ[ff]
    ucz = F[k]["_rok"] <= 2024
    for nm in CECHY + ["BOX"]:
        x = F[k][nm][ucz]; x = x[np.isfinite(x)]
        TERC[(k, nm)] = np.percentile(x, [100 / 3, 200 / 3]) if len(x) > 30 else (np.nan, np.nan)
def tercyl(k, nm):
    x = F[k][nm]; a, b = TERC[(k, nm)]
    return np.where(~np.isfinite(x), 0, np.where(x <= a, 1, np.where(x >= b, 3, 2)))   # 0 = brak danych (nigdy nie odrzucany)

# ---------- 0. diagnostyka ----------
print("\n=== 0. DIAGNOSTYKA: sredni wynik wejscia (% po kosztach, noga 1) w tercylu cechy T1 / T2 / T3 [roznica T3-T1] ===")
bz_med = np.nanmedian(BTCZ[start:])
for k in KOSZ:
    r = TX[k].r1.to_numpy(); fk = F[k]
    grupy = {"2023-24": fk["_rok"] <= 2024, "2025-26": fk["_rok"] >= 2025, "BTC30d>0": fk["_btc30"] > 0, "BTC30d<0": fk["_btc30"] < 0,
             "zmienn.wys": fk["_btcz"] > bz_med, "zmienn.nis": fk["_btcz"] <= bz_med}
    print(f"\n--- {k} (wejsc {len(r)}, sredni {np.nanmean(r):+.2f}%, trafnosc {(r > 0).mean()*100:.0f}%) ---")
    for nm in CECHY:
        t = tercyl(k, nm); s = []
        for g, mk in grupy.items():
            v = [np.nanmean(r[mk & (t == q)]) if (mk & (t == q)).sum() >= 15 else np.nan for q in (1, 2, 3)]
            s.append(f"{g} {v[0]:+.1f}/{v[1]:+.1f}/{v[2]:+.1f} [{v[2]-v[0]:+.1f}]")
        zg = sum(1 for x in s if "[+" in x); print(f"{nm:6s} | " + " | ".join(s) + f" | znak T3-T1 dodatni w {zg}/6", flush=True)

# ---------- portfel: warianty ----------
PELNA = {k_: np.ones(len(v_), bool) for k_, v_ in TX.items()}
def wiersz(w, mk0, los=0, kontr=0):
    mm, W = licz3(w, UB, maska=mk0, **POZ0)
    d = dict(wariant=w, usun=int(sum((~v).sum() for v in mk0.values())), **metryki(mm, W))
    if los:
        rng = np.random.default_rng(19); L_ = []
        for i in range(los):
            mk = {k_: (rng.random(len(v_)) >= 0.30) & mk0[k_] for k_, v_ in TX.items()}
            L_.append(licz3(w, UB, maska=mk, wycena=(i < 20), **POZ0)[0])
        L_ = pd.DataFrame(L_)
        d.update(los_p5=round(np.percentile(L_.rocznie_proc, 5), 1), los_med=round(L_.rocznie_proc.median(), 1),
                 spadek_med=round(L_.spadek_z_otwartymi.iloc[:20].median(), 1))
    if kontr:
        rng = np.random.default_rng(7); K = []
        for i in range(kontr):
            mk = {k_: rng.permutation(v_) for k_, v_ in mk0.items()}
            K.append(licz3("k", UB, maska=mk, **POZ0)[0]["rocznie_proc"])
        d.update(kontr_med=round(float(np.median(K)), 1), bije_los=f"{sum(d['rocznie'] > x for x in K)}/{kontr}")
    return d
def mB(k, nm, q):
    mk = dict(PELNA); mk[k] = tercyl(k, nm) != q; return mk
def mC(k, nm, q, ctx, qc):
    mk = dict(PELNA); mk[k] = ~((tercyl(k, nm) == q) & (tercyl(k, ctx) == qc)); return mk
R = [dict(wariant="A PRODUKCJA", usun=0, **B0)]; SPEC = {}
for k in KOSZ:
    for nm in CECHY:
        for q in (1, 3):
            w = f"B {k} bez {nm} T{q}"; SPEC[w] = ("B", k, nm, q); R.append(wiersz(w, mB(k, nm, q)))
    print(f"  B {k} gotowe ({time.time()-T20:.0f}s)", flush=True)
for k in KOSZ:
    for nm in ("UR", "LR", "CL", "UWA", "LWA"):
        for q in (1, 3):
            for ctx, qc, opis in (("RA", 3, "duza swieca"), ("RA", 1, "mala swieca"), ("BOX", 1, "nisko w pudelku"), ("BOX", 3, "wysoko w pudelku")):
                w = f"C {k} bez {nm} T{q} gdy {opis}"; SPEC[w] = ("C", k, nm, q, ctx, qc); R.append(wiersz(w, mC(k, nm, q, ctx, qc)))
    print(f"  C {k} gotowe ({time.time()-T20:.0f}s)", flush=True)
D_ = pd.DataFrame(R)
print("\n=== B i C — WSZYSTKIE (bez losowan), posortowane wg 2023-24 ===")
print(D_.sort_values("ucz", ascending=False).to_string(index=False), flush=True)

# ---------- D ablacja ----------
print("\n=== D. ABLACJA ZMIECENIA ===", flush=True)
RD = [dict(wariant="A PRODUKCJA", usun=0, **B0)]
TXs = TX["SNP"]
TX["SNP"] = snp_wierny(zmiec=False); PEL2 = {k_: np.ones(len(v_), bool) for k_, v_ in TX.items()}
RD.append(wiersz(f"D SNP bez obowiazkowego zmiecenia ({len(TX['SNP'])} wejsc zamiast {len(TXs)})", PEL2)); TX["SNP"] = TXs
EL0 = EL["DEV"].copy(); TXd = TX["DEV"]
for nm, mask in (("DEV + obowiazkowe zmiecenie", EL0 & ZM), ("DEV jak na zywo: zmiecenie + wstega + >=2 z 4", EL0 & ZM & SZER & (POZ >= 2))):
    EL["DEV"] = mask; TX["DEV"] = longi("DEV").assign(sx=1.0); PEL2 = {k_: np.ones(len(v_), bool) for k_, v_ in TX.items()}
    RD.append(wiersz(f"D {nm} ({len(TX['DEV'])} wejsc zamiast {len(TXd)})", PEL2)); print(f"  {nm} ({time.time()-T20:.0f}s)", flush=True)
EL["DEV"] = EL0; TX["DEV"] = TXd
print(pd.DataFrame(RD).to_string(index=False), flush=True)

# ---------- najlepsze 5 B/C: odpornosc + kontrola ----------
top = D_.iloc[1:].sort_values("ucz", ascending=False).head(5).wariant.tolist()
R2 = [wiersz("A PRODUKCJA", PELNA, los=100)]
for w in top:
    s = SPEC[w]; mk = mB(*s[1:]) if s[0] == "B" else mC(*s[1:])
    R2.append(wiersz(w, mk, los=100, kontr=30)); print(f"  {w} ({time.time()-T20:.0f}s)", flush=True)
print("\n=== NAJLEPSZE 5 NA 2023-24: ODPORNOSC I KONTROLA ==="); print(pd.DataFrame(R2).to_string(index=False), flush=True)
D_.to_csv("zbr_knoty01_warianty.csv", index=False)
print(f"czas {time.time()-T20:.0f}s")
