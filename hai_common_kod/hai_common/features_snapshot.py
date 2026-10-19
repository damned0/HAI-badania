"""Wiersz cech z zadania godzinowego (cechy_godzinowe.py) — zrodlo cech modeli, gdy HAI_CECHY_Z_ZADANIA=1 (2026-09-15).

Zamiast features.build_features_live (druga, reczna implementacja cech, rozjechana z treningiem w ~30 cechach —
pomiar tools/parytet_100.py) silnik bierze wiersz policzony TYM SAMYM kodem co trening (ml_trainer), na
zamknietych swiecach, z derywatami i rodzinami offline swiezymi na te sama godzine.

Zasady:
  * wiersz musi dotyczyc OSTATNIEJ zamknietej swiecy 1h — inaczej brak (zadanie nie przeszlo / dziura w danych);
  * decyzje tylko w oknie HAI_CECHY_MAX_WIEK_MIN minut od zamkniecia swiecy (trening zaklada wejscie na zamknieciu);
  * brak wiersza = NEUTRAL dla symbolu (ZADNYCH wartosci neutralnych/domyslnych w miejsce cech).
Symbol silnika "PEPE/USDT:USDT" -> magazyn "PEPE" albo "1000PEPE" (nazwy Binance).
"""
import json
import logging
import os
from pathlib import Path
from typing import Dict, Optional, Tuple

import pandas as pd

logger = logging.getLogger(__name__)

KAT = Path(os.environ.get("HAI_CECHY_DIR", "/dev/shm/hai_cechy"))
MAX_WIEK_MIN = float(os.environ.get("HAI_CECHY_MAX_WIEK_MIN", "25"))
_STAN = {"mtime": None, "wiersze": {}, "meta": {}}
_LICZNIKI: Dict[str, int] = {}


def wlaczone() -> bool:
    return os.environ.get("HAI_CECHY_Z_ZADANIA", "").strip() == "1"


def _wczytaj() -> bool:
    p = KAT / "cechy.parquet"
    try:
        mt = p.stat().st_mtime
    except FileNotFoundError:
        return False
    if mt != _STAN["mtime"]:
        C = pd.read_parquet(p)
        meta = json.loads((KAT / "meta.json").read_text())
        _STAN.update(mtime=mt, meta=meta,
                     wiersze={r["symbol"]: {k: v for k, v in r.items() if k not in ("symbol", "timestamp")}
                              for r in C.to_dict("records")})
        logger.info(f"cechy z zadania: swieca {meta.get('swieca')}, {len(C)} symboli, braki {len(meta.get('braki', {}))}")
    return True


def _zlicz(powod: str):
    n = _LICZNIKI[powod] = _LICZNIKI.get(powod, 0) + 1
    if n == 1 or n % 200 == 0:
        logger.warning(f"CECHY Z ZADANIA niedostepne [{powod}] x{n}")


def wiersz(symbol: str, teraz: Optional[pd.Timestamp] = None) -> Tuple[Optional[Dict[str, float]], str]:
    """(cechy, 'ok') albo (None, powod)."""
    try:
        if not _wczytaj():
            _zlicz("brak pliku"); return None, "brak pliku"
        teraz = teraz or pd.Timestamp.now("UTC").tz_localize(None)
        swieca = pd.Timestamp(_STAN["meta"]["swieca"])
        oczek = teraz.floor("h") - pd.Timedelta(hours=1)
        if swieca != oczek:
            _zlicz("nieaktualne"); return None, f"nieaktualne (swieca {swieca}, oczekiwana {oczek})"
        wiek_min = (teraz - (swieca + pd.Timedelta(hours=1))).total_seconds() / 60
        if wiek_min > MAX_WIEK_MIN:
            return None, f"po oknie wejscia ({wiek_min:.0f} > {MAX_WIEK_MIN:.0f} min)"
        s = symbol.split("/")[0].split(":")[0].replace("_", "")
        r = _STAN["wiersze"].get(s) or _STAN["wiersze"].get("1000" + s)
        if r is None:
            _zlicz("brak symbolu"); return None, "brak symbolu w zadaniu"
        return dict(r), "ok"
    except Exception as e:
        _zlicz(f"blad {type(e).__name__}")
        return None, f"blad odczytu: {e}"
