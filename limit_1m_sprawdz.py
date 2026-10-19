#!/usr/bin/env python3
"""LIMIT 1m — TRZY SPRAWDZIANY PRZED PRODUKCJA (2026-10-19, "Koduj").

Limit przesuwany: d pod najwyzszym zamknieciem 1m z W minut, model C proporcjonalny, trzymanie 12 h, jedna pozycja na monete.
  1. GATE   ten sam limit liczony na swiecach 1m z Gate (archiwum download.gatedata.org) — tam bedziemy grac.
            + zgodnosc: ile wypelnien Binance ma wypelnienie na Gate na tej samej monecie w +-10 min.
  2. OPOZNIENIE  limit liczony z zamkniec starszych o 1 / 2 minuty (przestawianie spoznione o 1-2 min, gorzej niz realne sekundy);
            ostrzejsze wypelnienie (dolek 2x glebiej pod limitem).
  3. STREFA I DEPOZYT  zlecenie stoi na gieldzie tylko, gdy zamkniecie POPRZEDNIEJ minuty bylo najwyzej z nad limitem
            (z = 8% / 4% / 2%) — wypelnienie w minucie wejscia w strefe przepada (opoznienie ~1 min).
            Ile zlecen stoi naraz na wszystkich 98 monetach (srednio / 99% minut / max) -> depozyt przy 50 USDT.
"""
import gzip, io, os, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import limit_1m as L1

TU = os.path.dirname(os.path.abspath(__file__))
WAR = [(5, 0.06), (5, 0.08), (5, 0.10)]
H = 12
OD, DO = ("2026-06-01" if L1.SZYBKO else "2023-01-01"), "2026-10-01"
G0 = pd.Timestamp(OD).value // 10 ** 6
GN = int((pd.Timestamp(DO).value // 10 ** 6 - G0) // 60_000)
STREFY = (0.08, 0.04, 0.02)


def get_g(u):
    for p in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "hai-badania"}), timeout=60) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code in (400, 403, 404): return None
            time.sleep(2 + 3 * p)
        except Exception:
            time.sleep(2 + 3 * p)
    return None


def gate(sym):
    mies = pd.period_range(OD[:7], "2026-09", freq="M")
    for nz in [sym] + ([sym[4:]] if sym.startswith("1000") else []):
        def jeden(m):
            b = get_g(f"https://download.gatedata.org/futures_usdt/candlesticks_1m/{m.strftime('%Y%m')}/{nz}_USDT-{m.strftime('%Y%m')}.csv.gz")
            if not b: return None
            try: d = pd.read_csv(io.BytesIO(gzip.decompress(b)), header=None, names=["t", "v", "c", "h", "l", "o"])
            except Exception: return None
            return d[["t", "l", "c"]].to_numpy(dtype=float)
        with ThreadPoolExecutor(6) as ex: cz = [c for c in ex.map(jeden, mies) if c is not None]
        if cz:
            a = np.concatenate(cz); a[:, 0] *= 1000; a = a[np.argsort(a[:, 0], kind="stable")]
            a = a[np.concatenate([[True], np.diff(a[:, 0]) > 0])]
            m0 = int(a[0, 0]); N = int((a[-1, 0] - m0) // 60_000) + 1
            lo = np.full(N, np.nan); cl = np.full(N, np.nan); k = ((a[:, 0] - m0) // 60_000).astype(int)
            lo[k] = a[:, 1]; cl[k] = a[:, 2]
            return m0, lo, cl
    return None


def nogi(m0, lo, cl, W, d, lag=0, z=None, ostk=1.0, licz=None):
    """lista (ms_wejscia, wynik %) + opcjonalnie dodaje do licz[] liczbe minut, w ktorych zlecenie stoi na gieldzie"""
    N = len(cl); clf = pd.Series(cl).ffill().to_numpy()
    ref = pd.Series(clf).rolling(W, min_periods=1).max().shift(1 + lag).to_numpy()
    ost = 0.01 * d / 0.16 * ostk; lim = ref * (1 - d)
    with np.errstate(invalid="ignore"):
        hit = lo <= lim * (1 - ost)
        if z is not None:
            stoi = np.concatenate([[False], clf[:-1] <= lim[1:] * (1 + z)])
            hit &= stoi
            if licz is not None:
                g = (m0 - G0) // 60_000 + np.flatnonzero(stoi)
                g = g[(g >= 0) & (g < GN)]; np.add.at(licz, g, 1)
    kand = np.flatnonzero(hit); out = []; i = 0; wolne = 0; Hm = H * 60
    while i < len(kand):
        m = kand[i]
        if m < wolne: i = np.searchsorted(kand, wolne); continue
        if m + Hm >= N: break
        out.append((m0 + m * 60_000, (clf[m + Hm] / lim[m] - 1) * 100 - L1.KOSZT))
        wolne = m + Hm + 1; i += 1
    return out


def main():
    t_ = time.time()
    kol = open(os.path.join(TU, "lista98.txt")).read().split()
    if L1.SZYBKO: kol = kol[:6]
    W_ = {}                                            # (wariant, opcja) -> lista (sym, ms, r)
    LICZ = {(w, z): np.zeros(GN, dtype=np.int32) for w in WAR for z in STREFY}
    na_gate = 0
    for s in kol:
        b = L1.swiece(s); g = gate(s)
        na_gate += g is not None
        for W, d in WAR:
            w = (W, d)
            if b is not None:
                m0, lo, cl = b
                for op, kw in (("Binance", {}), ("Binance, przestawianie o 1 min pozniej", dict(lag=1)),
                               ("Binance, przestawianie o 2 min pozniej", dict(lag=2)), ("Binance, dolek 2x glebiej", dict(ostk=2.0))):
                    W_.setdefault((w, op), []).extend((s, ms, r) for ms, r in nogi(m0, lo, cl, W, d, **kw))
                for z in STREFY:
                    W_.setdefault((w, f"Binance, strefa {z:.0%} + 1 min opoznienia"), []).extend(
                        (s, ms, r) for ms, r in nogi(m0, lo, cl, W, d, z=z, licz=LICZ[(w, z)]))
            if g is not None:
                m0, lo, cl = g
                for op, kw in (("GATE", {}), ("GATE, strefa 2% + 1 min opoznienia", dict(z=0.02)),
                               ("GATE, przestawianie o 1 min pozniej", dict(lag=1))):
                    W_.setdefault((w, op), []).extend((s, ms, r) for ms, r in nogi(m0, lo, cl, W, d, **kw))
        print(f"  {s}: Binance {'tak' if b is not None else 'BRAK'}, Gate {'tak' if g is not None else 'BRAK'}", flush=True)
    dni = (pd.Timestamp(DO) - pd.Timestamp(OD)).days
    pol = pd.Timestamp("2024-11-15").value // 10 ** 6
    print(f"\n=== LIMIT 1m — sprawdziany: {len(kol)} monet (na Gate {na_gate}), {OD}..{DO}, trzymanie {H} h, czas {time.time() - t_:.0f} s")
    for w in WAR:
        print(f"\n  --- zjazd {w[1]:.0%} w {w[0]} min")
        print(f"   {'wariant':<44} | wejsc/d | na plus | srednio | mediana | 1. / 2. polowa | lata (suma pkt %)")
        for (ww, op), L in W_.items():
            if ww != w or not L: continue
            D = pd.DataFrame(L, columns=["sym", "ms", "r"]); r = D.r
            lata = D.groupby(pd.to_datetime(D.ms, unit="ms").dt.year).r.sum()
            print(f"   {op:<44} | {len(D) / dni:6.2f}  | {np.mean(r > 0):6.1%}  | {r.mean():+6.2f}% | {r.median():+6.2f}% | "
                  f"{D[D.ms < pol].r.mean():+5.2f}% / {D[D.ms >= pol].r.mean():+5.2f}% | " + " ".join(f"{k}:{v:+.0f}" for k, v in lata.items()), flush=True)
        B = pd.DataFrame(W_.get((w, "Binance"), []), columns=["sym", "ms", "r"])
        G = pd.DataFrame(W_.get((w, "GATE"), []), columns=["sym", "ms", "r"])
        if len(B) and len(G):
            Bg = B[B.sym.isin(set(G.sym))]
            jest = [np.any(np.abs(G.ms[G.sym == s_].to_numpy() - ms) <= 600_000) for s_, ms in zip(Bg.sym, Bg.ms)]
            jest = np.array(jest)
            print(f"   zgodnosc: z {len(Bg)} wypelnien Binance (monety obecne na Gate) {jest.mean():.1%} ma wypelnienie na Gate w +-10 min; "
                  f"te z Gate: sr. {Bg.r[jest].mean():+.2f}% , bez Gate: sr. {Bg.r[~jest].mean():+.2f}%", flush=True)
        for z in STREFY:
            c = LICZ[(w, z)]
            print(f"   strefa {z:.0%}: zlecen stojacych naraz na 98 monetach: srednio {c.mean():5.1f}, 99% minut <= {np.percentile(c, 99):3.0f}, "
                  f"max {c.max():3d}  -> depozyt przy 50 USDT i x1: sr. {c.mean() * 50:6.0f} / 99% {np.percentile(c, 99) * 50:5.0f} / max {c.max() * 50:5.0f} USDT",
                  flush=True)


if __name__ == "__main__":
    main()
