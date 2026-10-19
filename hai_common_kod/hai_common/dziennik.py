"""REJESTRATOR LOTU — pelny stan systemu przy kazdej transakcji (2026-10-08).

Po co: `positions.features_json` istnieje od dawna i dla KAZDEJ transakcji
doktryny byl pusty (sprawdzone na ENA 07.10: dlugosc 0, confidence i max_vote
NULL). Kolumna byla, nagrywania nie bylo. Ale nawet pelna nie odpowiedzialaby na
pytanie "czym ta transakcja zostala podjeta", bo nie trzyma WERSJI.

Trzy dowody z jednego dnia, ze wersja jest wazniejsza od cech:
  * .env EPV/DEV zmienione 07.10 18:45, instancje wstaly 17 s pozniej,
  * pozycja ENA z 11:07 chodzila na STARYCH parametrach (dzwignia 5, 50 USDT),
  * moj wlasny wniosek o slotach policzylem dla konfiguracji, ktora nie chodzi
    (symulacja bez HAI_DOK_NOWYCH_NA_GODZ=1).

Dlatego kazdy wiersz niesie SKROT KONFIGURACJI. Jesli ktos zmieni .env i nie
zrestartuje, albo zmieni glebokosc limitu w pol tygodnia, skrot to pokaze.

Zapis: append-only JSONL, jeden plik na dobe, pod data_warehouse/ledger/dziennik/.
Append-only i jeden plik na dobe, bo tak sie nie da nadpisac historii przez
pomylke — ta lekcja kosztowala nas dane likwidacji 07.10.

NIGDY nie rzuca wyjatkow. Awaria dziennika nie moze zatrzymac handlu.
"""
import hashlib
import json
import logging
import os
import time
from pathlib import Path

logger = logging.getLogger(__name__)

KAT = Path(os.environ.get("HAI_DZIENNIK_DIR",
                          "/root/ProjektHAI/data_warehouse/ledger/dziennik"))
# te zmienne decyduja, CZYM system handluje — ich skrot identyfikuje konfiguracje
KLUCZOWE = ("DEFAULT_STRATEGY", "MAX_POSITIONS", "ORDER_SIZE_USDT", "LEVERAGE",
            "MAX_TOTAL_EXPOSURE", "MODE", "HAI_SYMBOLE_LISTA",
            "HAI_DOK_GLEBOKOSC", "HAI_DOK_PROG_ATR", "HAI_DOK_MIN_WARUNKOW",
            "HAI_DOK_WAZNOSC_H", "HAI_DOK_NOWYCH_NA_GODZ", "HAI_DOK_MAX_OCZEK",
            "HAI_DOK_WSTEGI_OBOW", "HAI_DOK_ZMIECENIE_OBOW",
            "HAI_RANKING_ATR", "HAI_CECHY_Z_ZADANIA")
_SKROT = None


def konfiguracja() -> dict:
    """Wartosci, ktore realnie decyduja o handlu — czytane z os.environ PO
    load_dotenv, czyli to, co widzi silnik, a nie to, co stoi w pliku."""
    return {k: os.environ.get(k) for k in KLUCZOWE if os.environ.get(k) is not None}


def skrot_konfiguracji() -> str:
    global _SKROT
    if _SKROT is None:
        try:
            s = json.dumps(konfiguracja(), sort_keys=True)
            _SKROT = hashlib.sha256(s.encode()).hexdigest()[:12]
        except Exception:
            _SKROT = "?"
    return _SKROT


def _wersja_kodu() -> str:
    """Skrot commita, zeby dalo sie powiedziec NA JAKIM KODZIE to chodzilo."""
    try:
        p = Path("/root/ProjektHAI/.git/HEAD")
        t = p.read_text().strip()
        if t.startswith("ref:"):
            t = (p.parent / t.split()[1]).read_text().strip()
        return t[:12]
    except Exception:
        return "?"


def zapisz(zdarzenie: str, symbol: str, dane: dict = None):
    """Jeden wiersz dziennika. NIGDY nie rzuca.

    zdarzenie: ZLOZENIE | WYPELNIENIE | WYGASNIECIE | ZAMKNIECIE
    """
    try:
        from .config import INSTANCE
    except Exception:
        INSTANCE = os.environ.get("HAI_INSTANCE", "?")
    try:
        w = {"czas": time.strftime("%Y-%m-%dT%H:%M:%S"),
             "instancja": INSTANCE,
             "zdarzenie": zdarzenie,
             "symbol": symbol,
             "skrot_konfiguracji": skrot_konfiguracji(),
             "wersja_kodu": _wersja_kodu(),
             "konfiguracja": konfiguracja()}
        if dane:
            w.update({k: v for k, v in dane.items() if k not in w})
        KAT.mkdir(parents=True, exist_ok=True)
        p = KAT / f"{INSTANCE}_{time.strftime('%Y%m%d')}.jsonl"
        with open(p, "a") as f:
            f.write(json.dumps(w, default=str, ensure_ascii=False) + "\n")
    except Exception as e:
        logger.debug(f"dziennik: nie zapisalem {zdarzenie} {symbol}: {e}")
