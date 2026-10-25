#!/usr/bin/env python3
"""MODELE MTF (ICT/SMC) Z PDF-OW (2026-10-25, "przeczytaj i sprobuj nam z tego sklecic strategie, Mati wykreca 75-80%").

Juz zamkniete wczesniej (nie powtarzamy): SFP 1h/4h/1d (sfp.py), C2C (24.10), SFP/FVG jako filtr ZBR (smc_filtr.py).
Tu dwa PELNE modele wejscia z materialow, regula ustalona PRZED pomiarem, swiece 5m, U100 na tamten dzien:

 M1 NEXT DAY (Next day model): dzien d (00 UTC) zbiera PDL (low < low d-1) i zamyka sie W SRODKU zakresu d-1
    -> dzien d+1: wejscie na otwarciu, stop pod low d, cel 0,5 zakresu d-1 albo PDH; wyjscie po czasie koniec d+1 (24 h) / 48 h.
 M2 ZEBRANIE + CISD (Liquidity, BSL/SSL, CISD, Killzones, Dewiacja): poziom = PDL albo dolek Azji (2:00-5:00 Warszawa);
    pierwsze zejscie 5m pod poziom (zebranie SSL); noga manipulacyjna = seria spadkowych swiec 5m konczaca sie na dolku;
    CISD = zamkniecie 5m nad OTWARCIEM pierwszej swiecy tej serii (wejscie agresywne, jak autor) w ciagu 2 h od zebrania;
    nowy nizszy dolek przed CISD -> noga liczona od nowa. Stop pod dolkiem (-0,05%). Cele: 1R / 2R / 3R / dewiacja -2 i -2,5
    (gora nogi + 2 / 2,5 x noga) / PDH. Wyjscie po czasie 12 h. Warianty: zebranie w killzone (Londyn 9:00-12:30, NY 15:30-18:00
    Warszawa) albo kiedykolwiek; SMT dla BTC/ETH (BTC zbiera PDL, ETH swojego jeszcze nie — i odwrotnie).
 Lustro SHORT (PDH / szczyt Azji, BSL) liczone tylko dla informacji (short zamkniety w projekcie: [[project_hai_short_zamkniete]]).
KONTROLA: te same monety, losowe chwile z tych samych godzin (dla M2 w tych samych killzone), TA SAMA odleglosc stopu i celu w %,
5 losowan. Trafnosc bez kontroli nic nie znaczy: przy celu 1R i stopie 2R trafnosc 67% daje zero.
Koszt 0,0885% na transakcje (bez fundingu; trzymanie <= 48 h).
"""
import os, sys, time
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
KOSZT = 0.0885; B = 300_000; DZ = 288
SP = "/tmp/claude-0/-root-ProjektHAI/d0ab66b8-17c0-4ede-8590-1a5f17719aaa/scratchpad"
GIELDA = os.environ.get("GIELDA", "binance")
RNG = np.random.default_rng(25)


def wczytaj(s):
    f = f"{SP}/m5/{s}.parquet"
    if not os.path.exists(f): return None
    x = pd.read_parquet(f)
    if len(x) < 5 * DZ: return None
    b = (x.ms.to_numpy() // B).astype(np.int64); b0 = (b[0] // DZ) * DZ; n = ((b[-1] - b0) // DZ + 1) * DZ   # siatka od 00 UTC
    H = np.full(n, np.nan); L = np.full(n, np.nan); C = np.full(n, np.nan)
    H[b - b0] = x.high.to_numpy(); L[b - b0] = x.low.to_numpy(); C[b - b0] = x.close.to_numpy()
    C = pd.Series(C).ffill().to_numpy(); O = np.r_[np.nan, C[:-1]]
    ok = np.isnan(H); H[ok] = C[ok]; L[ok] = C[ok]
    return b0, O, H, L, C


def lokalne_minuty(b0, n):
    t = pd.to_datetime((b0 + np.arange(n)) * B, unit="ms", utc=True).tz_convert("Europe/Warsaw")
    return (t.hour * 60 + t.minute).to_numpy()


def symuluj(H, L, C, i0, wej, sl, tp, maks):
    """long: od swiecy i0 (pierwsza po wejsciu). Stop przed celem w tej samej swiecy. Zwraca % netto."""
    n = len(C); kon = min(i0 + maks, n)
    for k in range(i0, kon):
        if L[k] <= sl: return (sl - wej) / abs(wej) * 100 - KOSZT
        if H[k] >= tp: return (tp - wej) / abs(wej) * 100 - KOSZT
    return (C[kon - 1] - wej) / abs(wej) * 100 - KOSZT   # /abs: dziala tez na lustrze (ceny ujemne = short)


def symuluj_be(H, L, C, i0, wej, sl, R, maks):
    """polowa na 1R, stop reszty na wejscie (BE), reszta do 3R; w swiecy 1R stop jeszcze stary (ostroznie)."""
    n = len(C); kon = min(i0 + maks, n); A = abs(wej); tp1, tp2 = wej + R, wej + 3 * R
    for k in range(i0, kon):
        if L[k] <= sl: return (sl - wej) / A * 100 - KOSZT
        if H[k] >= tp1:
            for q in range(k + 1, kon):
                if L[q] <= wej: return 0.5 * R / A * 100 - KOSZT
                if H[q] >= tp2: return 0.5 * R / A * 100 + 0.5 * 3 * R / A * 100 - KOSZT
            return 0.5 * R / A * 100 + 0.5 * (C[kon - 1] - wej) / A * 100 - KOSZT
    return (C[kon - 1] - wej) / A * 100 - KOSZT


def dzienne(H, L, C):
    nd = len(C) // DZ
    return (np.nanmax(H.reshape(nd, DZ), 1), np.nanmin(L.reshape(nd, DZ), 1), C[DZ - 1::DZ][:nd], nd)


def m1(H, L, C, dozw):
    """Next day: zwraca liste (dzien, wariant, wynik, stop%, cel%)."""
    DH, DL, DC, nd = dzienne(H, L, C); out = []
    for d in range(1, nd - 2):
        if not (DL[d] < DL[d - 1] and DL[d - 1] < DC[d] < DH[d - 1]): continue
        i0 = (d + 1) * DZ
        if not dozw(i0): continue
        wej = DC[d]; sl = DL[d] - abs(DL[d]) * 0.0005; A = abs(wej)
        for nz, tp in (("0,5", (DH[d - 1] + DL[d - 1]) / 2), ("PDH", DH[d - 1])):
            if tp <= wej + A * 0.001: continue
            for mk in (DZ, 2 * DZ):
                out.append((i0, f"M1 next day cel {nz} {mk // 12} h", symuluj(H, L, C, i0, wej, sl, tp, mk), (wej - sl) / A, (tp - wej) / A))
    return out


def m2(O, H, L, C, mloc, dozw, smt=None):
    """zebranie PDL / dolka Azji + CISD 5m. smt: tablica bool (na swiece) 'druga moneta NIE zebrala swojego PDL'."""
    DH, DL, DC, nd = dzienne(H, L, C); out = []
    kz = ((mloc >= 540) & (mloc < 750)) | ((mloc >= 930) & (mloc < 1080))
    for d in range(1, nd - 1):
        a, b = d * DZ, (d + 1) * DZ
        poziomy = [("PDL", DL[d - 1], a)]
        az = np.flatnonzero((mloc[a:b] >= 120) & (mloc[a:b] < 300))
        if len(az): poziomy.append(("Azja", np.min(L[a + az]), a + az[-1] + 1))
        for nz, lv, start in poziomy:
            if not np.isfinite(lv): continue
            pod = np.flatnonzero(L[start:b] < lv)
            if not len(pod): continue
            s = start + pod[0]
            if not dozw(s): continue
            mn = s; trig = None
            for k in range(s, min(s + 24, len(C) - 1)):
                if L[k] < L[mn]: mn = k
                j = mn                                   # seria spadkowych swiec konczaca sie na dolku
                while j - 1 > a - DZ and C[j - 1] < O[j - 1]: j -= 1
                if C[mn] >= O[mn] and j == mn: j = mn    # swieca dolka wzrostowa: noga = ona sama (open)
                poz = O[j]
                if k > mn and C[k] > poz: trig = (k, poz); break
            if trig is None: continue
            k, poz = trig; wej = C[k]; dol = L[mn]; sl = dol - abs(dol) * 0.0005; R = wej - sl; noga = poz - dol; A = abs(wej)
            if not (0.0015 <= R / A <= 0.05): continue
            w_kz = bool(kz[s]); w_smt = None if smt is None else bool(smt[s])
            cele = {"0,5R": wej + 0.5 * R, "1R": wej + R, "2R": wej + 2 * R, "3R": wej + 3 * R, "dew -2": poz + 2 * noga, "dew -2,5": poz + 2.5 * noga,
                    "PDH": DH[d - 1]}
            for cn, tp in cele.items():
                if tp < wej + 0.5 * R - 1e-12: continue
                out.append((k + 1, nz, cn, w_kz, w_smt, symuluj(H, L, C, k + 1, wej, sl, tp, 144), R / A, (tp - wej) / A))
            out.append((k + 1, nz, "1R+BE", w_kz, w_smt, symuluj_be(H, L, C, k + 1, wej, sl, R, 144), R / A, None))
    return out


def kontrola(H, L, C, i0s, sl_p, tp_p, maks, pula):
    """losowe chwile z puli indeksow, ta sama odleglosc stopu/celu w %."""
    w = []
    for _ in range(5):
        for sp, tpp, mk in zip(sl_p, tp_p, maks):
            i = int(pula[RNG.integers(len(pula))]); wej = C[i - 1]
            if tpp is None: w.append(symuluj_be(H, L, C, i, wej, wej - abs(wej) * sp, abs(wej) * sp, mk))
            else: w.append(symuluj(H, L, C, i, wej, wej - abs(wej) * sp, wej + abs(wej) * tpp, mk))
    return np.array(w)


def main():
    t_ = time.time()
    if os.environ.get("BEZ_U"):
        kol = os.environ["BEZ_U"].split(","); dozw_m = None
    else:
        import swiat_u100 as U
        Wd = U.zbuduj(); kol, M, idx, od = Wd["kol"], Wd["M"], Wd["idx"], Wd["od"]; t0h = idx[0].value // 10 ** 6
        dozw_m = (M, t0h, od)
    rows = []; ctl = []
    surowe = {}
    for s in kol:
        r = wczytaj(s)
        if r is None: continue
        surowe[s] = r
    def smt_dla(s):          # druga moneta NIE zebrala jeszcze swojego PDL do tej swiecy (tylko BTC/ETH)
        inna = {"BTC": "ETH", "ETH": "BTC"}.get(s)
        if inna not in surowe or s not in surowe: return None
        b0, _, _, L, _ = surowe[s]; c0, _, _, L2, _ = surowe[inna]
        out = np.zeros(len(L), bool); nd2 = len(L2) // DZ
        DL2 = np.nanmin(L2[:nd2 * DZ].reshape(nd2, DZ), 1)
        for i in range(DZ, len(L)):
            j = i + (b0 - c0); dd = j // DZ
            if dd < 1 or j >= len(L2): continue
            out[i] = np.nanmin(L2[dd * DZ:j + 1]) >= DL2[dd - 1]
        return out
    for strona in ("LONG", "SHORT"):
        for s, (b0, O, H, L, C) in surowe.items():
            if strona == "SHORT": O, H, L, C = -O[::1], -L, -H, -C
            n = len(C); mloc = lokalne_minuty(b0, n)
            if dozw_m is None: dozw = lambda i: i > DZ
            else:
                M, t0h, od = dozw_m; jj = kol.index(s)
                def dozw(i, jj=jj, M=M, t0h=t0h, od=od, b0=b0):
                    hh = int(((b0 + i) * B - t0h) // 3_600_000)
                    return od <= hh < M.shape[0] and bool(M[hh, jj])
            ok_i = np.array([i for i in range(DZ, n - 2 * DZ, 6) if dozw(i)])
            if not len(ok_i): continue
            sg = 1 if strona == "LONG" else -1
            # M1
            e = m1(H, L, C, dozw)
            for i0, war, w, sp, tpp in e: rows.append((strona, s, i0 + b0, war, "", True, None, w))
            pula_d = ok_i[(ok_i % DZ) == 0] if len(ok_i[(ok_i % DZ) == 0]) else (ok_i // DZ) * DZ
            for war in sorted({x[1] for x in e}):
                x = [q for q in e if q[1] == war]
                k = kontrola(H, L, C, pula_d, [q[3] for q in x], [q[4] for q in x], [int(war.split()[-2]) * 12] * len(x), pula_d)
                ctl += [(strona, war, "", True, v) for v in k]
            # M2
            e = m2(O, H, L, C, mloc, dozw, smt_dla(s) if strona == "LONG" else None)
            kz = ((mloc >= 540) & (mloc < 750)) | ((mloc >= 930) & (mloc < 1080))
            pula_kz = ok_i[kz[ok_i]]
            for i0, nz, cn, wk, wsm, w, sp, tpp in e: rows.append((strona, s, i0 + b0, f"M2 {nz} cel {cn}", "KZ" if wk else "poza", True, wsm, w))
            for nz in ("PDL", "Azja"):
                for cn in ("0,5R", "1R", "2R", "3R", "dew -2", "dew -2,5", "PDH", "1R+BE"):
                    for wk in (True, False):
                        x = [q for q in e if q[1] == nz and q[2] == cn and q[3] == wk]
                        if not x: continue
                        pula = pula_kz if wk else ok_i
                        k = kontrola(H, L, C, pula, [q[6] for q in x], [q[7] for q in x], [144] * len(x), pula)
                        ctl += [(strona, f"M2 {nz} cel {cn}", "KZ" if wk else "poza", True, v) for v in k]
        print(f"  {strona}: {len(rows)} wejsc ({time.time() - t_:.0f} s)", flush=True)
    R = pd.DataFrame(rows, columns=["strona", "sym", "b", "war", "kz", "_", "smt", "w"])
    K = pd.DataFrame(ctl, columns=["strona", "war", "kz", "_", "w"])
    R["rok"] = pd.to_datetime(R.b * B, unit="ms").dt.year
    dni = (R.b.max() - R.b.min()) / DZ
    print(f"\n=== MODELE MTF, gielda {GIELDA.upper()}, {len(surowe)} monet, {dni:.0f} dni; wynik % netto na wejscie (koszt {KOSZT}%)")
    print("model | strona | killzone | N | TxPD | WR | sr. % | suma % | kontrola WR / sr. % | lepsze od kontroli | lata (sr. %)")
    for (st, war, kz), g in R.groupby(["strona", "war", "kz"]):
        kk = K[(K.strona == st) & (K.war == war) & (K.kz == kz)].w
        lata = " ".join(f"{y}:{v:+.2f}" for y, v in g.groupby("rok").w.mean().items())
        roz = g.w.mean() - (kk.mean() if len(kk) else np.nan)
        print(f"{war:<28} | {st:<5} | {kz or '-':<4} | {len(g):6d} | {len(g) / dni:5.2f} | {(g.w > 0).mean():5.1%} | {g.w.mean():+6.3f} | "
              f"{g.w.sum():+8.0f} | {(kk > 0).mean():5.1%} / {kk.mean():+6.3f} | {roz:+6.3f} | {lata}", flush=True)
    g = R[R.smt.notna()]
    if len(g):
        print("\n--- SMT (tylko BTC/ETH, LONG, M2): czy druga moneta NIE zebrala swojego PDL w chwili zebrania")
        for (war, sm), x in g.groupby(["war", "smt"]):
            print(f"  {war:<28} SMT={sm!s:<5} N {len(x):5d} WR {(x.w > 0).mean():5.1%} sr. {x.w.mean():+6.3f}")
    print(f"(czas {time.time() - t_:.0f} s)")


if __name__ == "__main__":
    main()
