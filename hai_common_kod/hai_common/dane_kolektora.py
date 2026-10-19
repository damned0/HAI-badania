# ===========================================
# Czytanie danych super kolektora (hai_common/kolektor.py) — 2026-10-19
# ===========================================
# BEZPIECZNIK: brak pliku, plik starszy niz max_wiek_s albo dziura w minutach -> None, a instancja pyta gielde jak dotad
# (i liczy to w telemetrii). Awaria kolektora = stare zachowanie, nie slepa instancja.
import json
import os
import time
from pathlib import Path
from typing import Optional

import numpy as np

KAT = Path(os.environ.get("HAI_KOLEKTOR_KAT", "/dev/shm/hai_kolektor")) / "1m"
M1 = 60_000
M5 = 300_000


def _czytaj(moneta: str, max_wiek_s: float):
    try:
        d = json.loads((KAT / f"{moneta}.json").read_text())
    except Exception:
        return None
    if time.time() * 1000 - float(d.get("akt") or 0) > max_wiek_s * 1000 or not d.get("t"):
        return None
    return d


def swiece_1m(moneta: str, max_wiek_s: float = 90) -> Optional[list]:
    """[(t, low, close)] zamkniete 1m + biezaca (dolek na zywo) na koncu; None = uzyj REST.
    Zwraca None takze, gdy brakuje ktorejkolwiek z ostatnich 180 minut (dziura -> lepiej zapytac gielde)."""
    d = _czytaj(moneta, max_wiek_s)
    if d is None:
        return None
    t = d["t"][-180:]
    if any(b - a != M1 for a, b in zip(t, t[1:])):
        return None
    out = list(zip(t, d["l"][-180:], d["c"][-180:]))
    b = d.get("biez")
    if b and b[0] == t[-1] + M1:
        out.append((b[0], b[3], b[4]))
    elif b is None and time.time() * 1000 - t[-1] > 3 * M1:   # brak biezacej i ostatnia zamknieta za stara
        return None
    return out


def swiece_5m(moneta: str, max_wiek_s: float = 90):
    """((ts otwarcia 5m, low, close) zamknietych jako tablice numpy, dolek biezacej 5m albo None) — to samo, co limit_5m
    bral z /fapi/v1/klines 5m. Swieca 5m zamknieta tylko, gdy ma wszystkie 5 minut; None = uzyj REST."""
    d = _czytaj(moneta, max_wiek_s)
    if d is None:
        return None
    t = np.asarray(d["t"], dtype=np.int64); lo = np.asarray(d["l"], float); cl = np.asarray(d["c"], float)
    teraz = int(time.time() * 1000)
    b = d.get("biez")
    kub = t // M5 * M5
    zts, zlo, zcl = [], [], []
    for k in np.unique(kub):
        if k + M5 > teraz:
            continue                                          # biezaca 5m — nizej
        w = kub == k
        if w.sum() != 5:
            if k + M5 > teraz - 15_000:                       # swieza 5m, ostatnia minuta jeszcze nie domknieta w strumieniu
                continue
            if k + M5 > teraz - 6 * 3_600_000:                # dziura w ostatnich 6 h -> nie ufamy
                return None
            continue
        zts.append(k); zlo.append(lo[w].min()); zcl.append(cl[w][-1])
    if not zts:
        return None
    biez_k = teraz // M5 * M5
    bl = [x for x, kk in zip(lo, kub) if kk == biez_k]
    if b and b[0] // M5 * M5 == biez_k:
        bl.append(b[3])
    return (np.array(zts, dtype=float), np.array(zlo), np.array(zcl)), (min(bl) if bl else None)
