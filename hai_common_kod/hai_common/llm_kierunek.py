#!/usr/bin/env python3
"""LLM jako GLOS ZGODY z kierunkiem modeli — przygotowane pod wpiecie, DOMYSLNIE WYLACZONE (2026-09-24).

Co to robi: dla JEDNEGO kandydata, ktory juz wygral ranking modeli, LLM z zywym wyszukiwaniem sprawdza
zdarzenia wokol tokena i odpowiada, czy WSPIERAJA proponowany kierunek, czy mu PRZECZA.
Zwraca zgoda = +1 (wspieraja) / 0 (neutralnie lub brak danych) / -1 (przecza).

CZEGO TO NIE ROBI: nie wplywa na zadna decyzje, dopoki HAI_LLM_KIERUNEK != 1. Domyslnie tylko zapisuje.

OGRANICZENIE, ktore ksztaltuje caly projekt: jedno zapytanie z wyszukiwaniem trwa 5-10 min. Nie da sie
ocenic 98 coinow. Dlatego LLM dostaje WYLACZNIE finalnego kandydata (1-3 na godzine), juz po rankingu.

UCZCIWE OSTRZEZENIE (nie usuwac): "model oceniajacy wlasne sygnaly" to META-ETYKIETA. W tym projekcie
padla SZESC razy: meta_filtr na hybrydzie 4/8 okien ponad losowe, meta_ranga1 1/6, meta_pelny 2/12,
trenuj_meta_cien 0/3 progow, na zywo korelacja rang -0,028, a wersja 1 tego cienia dala NIE w 31 na 31.
Jedyny powod, dla ktorego ten wariant moze byc inny: LLM dostaje ZDARZENIA z sieci, czyli klase danych
ktorej NIE MA w zadnej z 92 cech (katalog 18.09). Jesli cokolwiek wnosi, to stamtad — nie z opinii o liczbach.
Dlatego prompt zabrania mu analizy wykresu i ceny.

Uzycie:
    from hai_common.llm_kierunek import ocena, wlaczony
    if wlaczony():
        z = ocena("PEPE", "LONG")      # -> {"zgoda": +1, "pewnosc": 0.7, "powod": "...", "typ": "unlock"}
Kazde wywolanie ladauje do data_warehouse/llm_kierunek/dziennik.parquet — takze gdy modul jest wylaczony
i wolany tylko do pomiaru.
"""
import json, logging, os, re, subprocess, time
from pathlib import Path
from typing import Dict, Optional

import numpy as np
import pandas as pd

ROOT = Path(os.environ.get("HAI_ROOT", "/root/ProjektHAI"))
BAZA = ROOT / "data_warehouse" / "llm_kierunek"
DZIENNIK = BAZA / "dziennik.parquet"
OPENCODE = os.environ.get("HAI_OPENCODE", "/root/.opencode/bin/opencode")
# opencode/* padlo 19.09 na "Insufficient account funds"; deepseek ma zweryfikowane zywe wyszukiwanie
MODEL = os.environ.get("HAI_LLM_KIERUNEK_MODEL", "deepseek/deepseek-v4-pro")
LIMIT_S = int(os.environ.get("HAI_LLM_KIERUNEK_LIMIT", "900"))
CACHE_H = 6          # ten sam symbol nie jest pytany czesciej niz raz na 6 h

log = logging.getLogger("llm_kierunek")
_CACHE: Dict[str, tuple] = {}


def wlaczony() -> bool:
    """Domyslnie WYLACZONE. Wlaczenie = zmiana produkcyjna, wymaga przegladu i zgody."""
    return os.environ.get("HAI_LLM_KIERUNEK", "0") == "1"


def _pytanie(symbol: str, strona: str) -> str:
    kier = "WZROSTU ceny" if strona.upper().startswith("L") else "SPADKU ceny"
    return (
        f"Wyszukaj w sieci aktualne informacje o tokenie {symbol} (perpetual {symbol}/USDT). "
        f"Dzis jest {pd.Timestamp.utcnow():%Y-%m-%d} UTC. "
        f"Model ilosciowy proponuje pozycje nastawiona na {kier} w najblizszych 24 godzinach. "
        "Twoje zadanie: sprawdzic, czy ZDARZENIA wokol tego tokena wspieraja ten kierunek, czy mu przecza. "
        "Bierz pod uwage WYLACZNIE zdarzenia: odblokowania/vesting podazy, listingi i delistingi, "
        "incydenty (hack, exploit, awaria sieci), zmiany tokenomiki, dzialania regulatorow, duze transfery "
        "na gieldy, partnerstwa i uruchomienia produktow. Zakres: ostatnie 7 dni i zaplanowane na najblizsze 7. "
        "NIE analizuj wykresu, ceny, wskaznikow ani nastrojow rynku — to juz zrobil model. "
        "Jesli nie znajdziesz zadnych zdarzen, odpowiedz ZGODA=0. "
        "Odpowiedz DOKLADNIE jedna linia w formacie: "
        "ZGODA=<-1|0|1> ; PEWNOSC=<0.0-1.0> ; TYP=<unlock|listing|delisting|incydent|tokenomika|regulator|"
        "transfer|produkt|brak> ; POWOD=<max 15 slow>"
    )


def _parsuj(out: str) -> Dict:
    """Tolerancyjny: szuka tokenow w CALYM tekscie. Pierwsza wersja wymagala jednej linii z ZGODA=
    i przy odpowiedzi DeepSeeka (dluga, z rozumowaniem) nie lapala nic — test 24.09 zwrocil same zera."""
    w = {"zgoda": 0, "pewnosc": np.nan, "typ": None, "powod": ""}
    if not out:
        return w
    t = out.replace("\n", " ")
    m = re.search(r"ZGODA\s*[=:]\s*(-?\d)", t, re.I)
    if m:
        w["zgoda"] = max(-1, min(1, int(m.group(1))))
    else:                                     # bez etykiety: szukamy jednoznacznego slowa
        if re.search(r"\bWSPIERA\w*\b", t, re.I): w["zgoda"] = 1
        elif re.search(r"\bPRZECZ\w*|\bSPRZECZ\w*", t, re.I): w["zgoda"] = -1
    m = re.search(r"PEWNOSC\s*[=:]\s*([01]?[.,]?\d*)", t, re.I)
    if m:
        try: w["pewnosc"] = float(m.group(1).replace(",", "."))
        except Exception: pass
    m = re.search(r"TYP\s*[=:]\s*([a-zA-Zą-żĄ-Ż_]+)", t, re.I)
    if m: w["typ"] = m.group(1).lower()[:20]
    m = re.search(r"POWOD\s*[=:]\s*([^;\n]{0,200})", t, re.I)
    if m: w["powod"] = m.group(1).strip()[:200]
    elif not w["powod"]: w["powod"] = t.strip()[-160:]      # awaryjnie ogon odpowiedzi
    return w


def _zapisz(wiersz: Dict) -> None:
    BAZA.mkdir(parents=True, exist_ok=True)
    D = pd.read_parquet(DZIENNIK) if DZIENNIK.exists() else pd.DataFrame()
    D = pd.concat([D, pd.DataFrame([wiersz])], ignore_index=True)
    tmp = DZIENNIK.with_suffix(".tmp"); D.to_parquet(tmp, index=False); os.replace(tmp, DZIENNIK)


def ocena(symbol: str, strona: str, t: Optional[pd.Timestamp] = None) -> Dict:
    """Zwraca {'zgoda': -1|0|+1, 'pewnosc', 'typ', 'powod'}. Blad lub timeout -> zgoda 0 (neutralnie)."""
    t = t or pd.Timestamp.utcnow().floor("h").tz_localize(None)
    klucz = f"{symbol}|{strona}"
    if klucz in _CACHE and (time.time() - _CACHE[klucz][0]) < CACHE_H * 3600:
        return _CACHE[klucz][1]
    w = {"zgoda": 0, "pewnosc": np.nan, "typ": None, "powod": ""}
    t0 = time.time()
    try:
        r = subprocess.run([OPENCODE, "run", _pytanie(symbol, strona), "-m", MODEL],
                           capture_output=True, text=True, timeout=LIMIT_S)
        out = (r.stdout or "").strip()
        if r.returncode != 0 or not out:
            log.warning(f"LLM pusto (rc={r.returncode}): {(r.stderr or '')[:160]!r}")
        else:
            w = _parsuj(out)
            w["surowe"] = out[-400:]
    except Exception as e:
        log.warning(f"LLM blad: {type(e).__name__}: {str(e)[:150]}")
    w["symbol"] = symbol; w["strona"] = strona; w["t"] = t
    w["model_llm"] = MODEL; w["trwalo_s"] = round(time.time() - t0, 1)
    w["wlaczony"] = wlaczony()
    try:
        _zapisz(dict(w))
    except Exception as e:
        log.warning(f"zapis dziennika: {type(e).__name__}")
    _CACHE[klucz] = (time.time(), w)
    return w


if __name__ == "__main__":
    import sys
    sym = sys.argv[1] if len(sys.argv) > 1 else "PEPE"
    strona = sys.argv[2] if len(sys.argv) > 2 else "LONG"
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    print(f"wlaczony w produkcji: {wlaczony()}  (HAI_LLM_KIERUNEK={os.environ.get('HAI_LLM_KIERUNEK','0')})")
    print(f"model: {MODEL}, limit {LIMIT_S}s, cache {CACHE_H}h")
    w = ocena(sym, strona)
    print(json.dumps({k: (str(v) if isinstance(v, pd.Timestamp) else v) for k, v in w.items()},
                     ensure_ascii=False, indent=1))
