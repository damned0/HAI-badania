"""Liczniki CICHYCH PORAZEK — rzeczy, ktore nie przestaja dzialac (2026-10-08).

Po co: 08.10 zlapalismy w jeden dzien dwa bledy, ktore nie zatrzymaly niczego.
`calculate_atr` rzucal wyjatek przy KAZDYM wypelnieniu doktryny i gubilismy
zdjecie cech — handel szedl dalej, bo zlecenie bylo juz wypelnione. Wczesniej
tak samo przepadlo `features_json`. Obu nie zlapalaby zasada "blad krytyczny
=> STOP", bo zaden NIE BYL w sciezce krytycznej i nic nie padalo.

Dlatego nie budujemy wylacznika, tylko LICZNIK. Zasada jest jedna: kazde miejsce,
w ktorym przelykamy wyjatek, musi zostawic slad w liczbie, a ta liczba musi byc
widoczna bez czytania logow.

Dwie rzeczy, ktorych ten modul NIE robi, celowo:
  * nie rzuca wyjatkow — awaria telemetrii nie moze zatrzymac handlu,
  * nie zatrzymuje niczego — do tego sluzy bramka startu (tools/bramka_startu.py).

Zapis: {BASE_DIR}/data/telemetria.json, atomowo przez plik tymczasowy.
Podglad: venv/bin/python tools/zdrowie.py
"""
import json
import logging
import os
import threading
import time
from pathlib import Path

logger = logging.getLogger(__name__)
_BLOKADA = threading.Lock()
_STAN = {}
_OSTATNI_ZAPIS = 0.0
ZAPIS_CO_S = 20.0          # nie bijemy w dysk przy kazdym liczniku


def _plik():
    try:
        from .config import BASE_DIR
        return Path(BASE_DIR) / "data" / "telemetria.json"
    except Exception:
        return Path("/tmp/telemetria.json")


def _wczytaj():
    global _STAN
    if _STAN:
        return
    try:
        p = _plik()
        _STAN = json.loads(p.read_text()) if p.exists() else {}
    except Exception:
        _STAN = {}


def _zapisz(wymus=False):
    global _OSTATNI_ZAPIS
    teraz = time.time()
    if not wymus and teraz - _OSTATNI_ZAPIS < ZAPIS_CO_S:
        return
    try:
        p = _plik()
        p.parent.mkdir(parents=True, exist_ok=True)
        tmp = p.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(_STAN, indent=1, sort_keys=True))
        tmp.replace(p)
        _OSTATNI_ZAPIS = teraz
    except Exception as e:
        logger.debug(f"telemetria: nie zapisalem ({e})")


def licz(nazwa: str, udane: bool = True, szczegol: str = None):
    """Zapisz jedno zdarzenie. NIGDY nie rzuca — telemetria nie psuje handlu."""
    try:
        with _BLOKADA:
            _wczytaj()
            w = _STAN.setdefault(nazwa, {"ok": 0, "blad": 0, "ostatni_blad": None,
                                         "ostatnio": None})
            w["ok" if udane else "blad"] += 1
            w["ostatnio"] = time.strftime("%Y-%m-%d %H:%M:%S")
            if not udane:
                w["ostatni_blad"] = (szczegol or "")[:300]
                w["ostatni_blad_czas"] = w["ostatnio"]
            _zapisz(wymus=not udane)      # blad zapisujemy natychmiast
    except Exception:
        pass


def stan() -> dict:
    try:
        with _BLOKADA:
            _wczytaj()
            return json.loads(json.dumps(_STAN))
    except Exception:
        return {}


def zeruj():
    """Tylko do recznego uzytku po naprawie — kasuje liczniki."""
    global _STAN
    with _BLOKADA:
        _STAN = {}
        _zapisz(wymus=True)
