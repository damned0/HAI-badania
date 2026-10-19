# ===========================================
# LIMIT 5m — limit pod cena na swiecach 5-minutowych, bez sygnalu (2026-10-15, instancja FNL)
# ===========================================
"""Na kazdej monecie bez zlecenia i bez pozycji: limit = zamkniecie OSTATNIEJ ZAMKNIETEJ swiecy 5m
x (1 - GLEB). Wazny WAZNOSC_H (HAI_DOK_WAZNOSC_H, ksiega i wygaszanie dziedziczone z doktryny);
po wygasnieciu od razu nowy od swiezej ceny. Wypelnienie = dolek dowolnej swiecy 5m PO swiecy
wystawienia <= limit; wejscie po CENIE LIMITU. Wyjscie nalezy do silnika: HAI_WYJSCIE_PROSTE=1 +
HAI_MAX_TRZYMANIE_H=12. Bez filtrow, bez dokladki — dokladnie to, co zmierzono.

CO ZMIERZONE (tools/mala_skala_5m.py, sprawdz_5m.py, trafnosc_5m.py; raporty/archiwum/*_15102026):
    uklad 12% / 4 h / 12 h, 50 USDT, pulap 1000
    98 granych            +745/rok (C +540), 0,93 wejscia/d, traf. 70%, spadek -80..-110
    200 z wycofanymi      +757/rok (C +453), 1,58 wejscia/d, traf. 64%, spadek -241..-315
    model C staly 1%      +420 (odporny na knoty ledwo dotykajace limitu)
    opoznienie 5 min      bez zmian; koszt 0,25%  -6%
    zaden filtr (F+S, ranga, noz, krach) nie podnosi trafnosci bez utraty kasy
CZEGO NIE WIEMY: zero transakcji na zywo — to test do przodu.

DANE: swiece 5m pobierane wprost z Binance futures (fapi /klines, 60 swiec), pamiec po
kubelku 5-minutowym — raz na obieg silnika (LOOP_INTERVAL_SEC=300). Wspolnego pobieracza
NIE ruszamy (z niego zyja pozostale instancje).
"""
import json
import logging
import os
import time
import urllib.request
from typing import Any, Dict

import numpy as np

from .base import StrategyResult
from .doktryna_atr import AKCJA, DoktrynaATRStrategy, _dziennik, _licznik

logger = logging.getLogger(__name__)

GLEB = float(os.environ.get("HAI_L5_GLEB", "0.12"))      # ulamek ceny; zmierzone 0,12
SWIECA_MS = 300_000
URL = "https://fapi.binance.com/fapi/v1/klines?symbol={s}USDT&interval=5m&limit=60"


class Limit5mStrategy(DoktrynaATRStrategy):
    """Limit GLEB pod zamknieciem swiecy 5m, wazny WAZNOSC_H, wejscie po cenie limitu."""

    def __init__(self):
        super().__init__()
        self.name = "limit_5m"
        self.version = "1.0.0"
        self.top_n = 200
        self._m5: Dict[str, tuple] = {}     # moneta -> (kubelek 5m pobrania, (ts, low, close) zamkniete, dolek biezacej)

    # ---------- swiece 5m ----------
    def _swiece(self, symbol: str):
        """(ts otwarcia, low, close) ZAMKNIETYCH swiec 5m + dolek swiecy biezacej (moze byc None)."""
        coin = self._moneta(symbol)
        teraz_ms = time.time() * 1000
        # 19.10 SUPER KOLEKTOR (hai_common/kolektor.py): 5m skladane z 1m WebSocketu w RAM — bez 98 zapytan co 5 min,
        # ktore razem z kolektorem przeplywu o :30 dawaly 429 od Binance. Brak/stare/dziura -> REST jak dotad.
        try:
            from ..dane_kolektora import swiece_5m
            k5 = swiece_5m(coin)
        except Exception:
            k5 = None
        if k5:
            return k5
        _licznik("limit5m_kolektor_brak", udane=False, szczegol=coin)
        kub = int(teraz_ms // SWIECA_MS)
        st = self._m5.get(coin)
        if st and st[0] == kub:
            return st[1], st[2]
        try:
            with urllib.request.urlopen(urllib.request.Request(URL.format(s=coin), headers={"User-Agent": "hai-fnl"}),
                                        timeout=8) as r:
                k = json.loads(r.read())
        except Exception as e:
            _licznik("limit5m_pobranie", udane=False, szczegol=f"{coin}: {e}")
            logger.debug(f"limit_5m: brak swiec 5m {coin}: {e}")
            return (st[1], st[2]) if st else (None, None)
        if not k:
            return None, None
        ts = np.array([float(x[0]) for x in k]); lo = np.array([float(x[3]) for x in k]); cl = np.array([float(x[4]) for x in k])
        zamk = ts + SWIECA_MS <= teraz_ms          # ostatnia swieca z API jest zwykle jeszcze otwarta
        biez = float(lo[~zamk].min()) if (~zamk).any() else None
        d = (ts[zamk], lo[zamk], cl[zamk])
        self._m5[coin] = (kub, d, biez)
        return d, biez

    # ---------- ocena: wszystkie monety maja trafic do analyze() ----------
    def score_symbol(self, symbol, prices_1h, prices_4h=None, prices_1d=None, volumes=None, **kwargs):
        self._wczytaj()
        return (1000.0 if symbol in self._zlecenia else 1.0), AKCJA

    # ---------- decyzja ----------
    def analyze(self, symbol, prices, volumes=None, **kwargs) -> StrategyResult:
        self._wczytaj()
        teraz = time.time()
        if self._sprzataj(teraz):
            self._zapisz()
        z = self._zlecenia.get(symbol)
        if kwargs.get("in_position"):
            if z:                                   # pozycja otwarta — zlecenie traci sens
                del self._zlecenia[symbol]
                self._zapisz()
            return StrategyResult()
        d, biez = self._swiece(symbol)
        if d is None or len(d[0]) == 0:
            return StrategyResult()
        ts, lo, cl = d

        if z:
            limit = float(z["limit"])
            po = ts > float(z["swieca"])           # TYLKO swiece po swiecy wystawienia
            dolki = list(lo[po]) + ([biez] if biez is not None else [])
            if not dolki or min(dolki) > limit:
                return StrategyResult(indicators={"oczekuje": limit})
            dolek = float(min(dolki))
            del self._zlecenia[symbol]
            self._zapisz()
            logger.info(f"limit_5m: WYPELNIONE {symbol} @ {limit:.6f} (dolek {dolek:.6f}, "
                        f"zylo {(teraz - z['wystawione']) / 60:.0f} min)")
            _dziennik("WYPELNIENIE_LIMITU", symbol, {
                "limit": limit, "dolek": dolek, "cena_przy_wystawieniu": z.get("cena_przy_wystawieniu"),
                "glebokosc_proc": GLEB, "zylo_h": round((teraz - z["wystawione"]) / 3600, 2), "strategia": "limit_5m"})
            _licznik("zlecenie_wypelnione", udane=True)
            return StrategyResult(
                signal=self.create_signal(
                    AKCJA, symbol, reason=f"limit_5m: {GLEB:.0%} pod swieca 5m wypelniony @ {limit:.6f}",
                    confidence=1.0, price=limit,     # <<< CENA LIMITU, nie rynkowa
                    indicators={"limit": limit, "rynek_przy_wypelnieniu": float(cl[-1]), "size_mult": 1.0}),
                indicators={"limit": limit})

        # brak zlecenia i pozycji — nowe od ostatniej ZAMKNIETEJ swiecy
        if len(self._zlecenia) >= 200:
            return StrategyResult()
        cena = float(cl[-1])
        if not cena > 0:
            return StrategyResult()
        limit = cena * (1 - GLEB)
        self._zlecenia[symbol] = {"limit": limit, "wystawione": teraz, "cena_przy_wystawieniu": cena,
                                  "swieca": float(ts[-1]), "warunkow": 0}
        self._zapisz()
        _dziennik("ZLOZENIE", symbol, {"limit": limit, "cena": cena, "swieca_5m": float(ts[-1]),
                                       "glebokosc_proc": GLEB, "strategia": "limit_5m"})
        _licznik("zlecenie_zlozone", udane=True)
        logger.info(f"limit_5m: WYSTAWIONE {symbol} limit {limit:.6f} ({GLEB:.0%} pod {cena:.6f}, swieca 5m)")
        return StrategyResult(indicators={"wystawione": limit})

    def get_parameters(self) -> Dict[str, Any]:
        from .doktryna_atr import WAZNOSC_H
        return {"glebokosc_proc": GLEB, "waznosc_h": WAZNOSC_H, "oczekujacych": len(self._zlecenia)}

    def set_parameters(self, params: Dict[str, Any]):
        logger.warning("limit_5m: parametry ustawia .env (HAI_L5_GLEB, HAI_DOK_WAZNOSC_H) — zmierzone 0,12 / 4 h")


from .registry import register_strategy  # noqa: E402

register_strategy("limit_5m", Limit5mStrategy)
