# ===========================================
# KANDYDAT MOMENTUM — druga polowa doktryny (2026-10-08)
# ===========================================
"""Ten sam sygnal co doktryna, ODWROTNA egzekucja.

CO TO JEST: doktryna stawia limit 2,0 rozstepu PONIZEJ ceny i czeka. Wypelnia sie
w 2,9% przypadkow; pozostale 97% sygnalow wyrzucamy. Ten modul bierze czesc tych
97%: sygnaly, po ktorych cena NIE cofnela sie prawie wcale w pierwszej godzinie —
i wchodzi RYNKOWO.

DLACZEGO PODKLASA, A NIE KOPIA: warunki F+S, rozstep 14 h i percentyl przekrojowy
musza byc DOSLOWNIE tym samym kodem co w doktrynie. Skopiowane rozjechalyby sie
przy pierwszej zmianie — ten projekt ma za soba osiem takich cichych rozjazdow.
Dziedziczymy `_warunki`, `_przechodzi`, `_atr`, `_historia`, `_odniesienie_atr`.

CO ZMIERZONE (GH 37819549447, wybor na 2023-24, OCENA na 2025-26 niewidzianej
przy wyborze, dwa wszechswiaty, 9 okien, koszt rynkowy z polspreadem per moneta):
    98 granych     937 tx   1,45/dobe   WR 53,7%   +1,099/tx   9/9 okien
    133 magazyn  1 081 tx   1,68/dobe   WR 53,7%   +1,191/tx   9/9 okien
    kontrola losowa     bije w 100%
    kontrola dopasowana roznica +1,119
Kolejnosc wariantow z okresu WYBORU przewidziala kolejnosc z okresu OCENY — to
jest mocniejsze niz sam poziom, bo wyklucza, ze trafilismy przypadkiem.

CZEGO NIE WIEMY: ZERO transakcji na zywo. Cala wiedza jest z historii, wiec ta
instancja jest testem, nie wdrozeniem.

WYJSCIE nalezy do silnika: HAI_WYJSCIE_PROSTE=1 + HAI_MAX_TRZYMANIE_H=24.
"""
import json
import logging
import os
import time
from pathlib import Path
from typing import Any, Dict

import numpy as np

from .base import StrategyResult
from .doktryna_atr import AKCJA, GODZINA_MS, DoktrynaATRStrategy, _na_ms

logger = logging.getLogger(__name__)

# PROGI — dokladnie te, ktore przeszly procedure. Nie zmieniac bez powtorzenia
# pelnego testu z podzialem na okres wyboru i okres oceny.
PROG_ATR_PCT = float(os.environ.get("HAI_KAN_PROG_ATR", "0.80"))
PROG_NAD168 = float(os.environ.get("HAI_KAN_NAD168", "-10.2"))
PROG_COFKI = float(os.environ.get("HAI_KAN_COFKA", "0.05"))
MIN_ODSTEP_H = float(os.environ.get("HAI_KAN_ODSTEP_H", "1"))
WAZNOSC_H = float(os.environ.get("HAI_KAN_WAZNOSC_H", "3"))
MAX_OBSERWOWANYCH = int(os.environ.get("HAI_KAN_MAX_OBS", "120"))
PLIK = Path(os.environ.get(
    "HAI_KAN_PLIK",
    str(Path(__file__).resolve().parents[1] / "data" / "kandydat_obserwowane.json")))


class KandydatMomentumStrategy(DoktrynaATRStrategy):
    """Sygnal doktryny + brak cofki w pierwszej godzinie -> wejscie RYNKOWE."""

    def __init__(self):
        super().__init__()
        self.name = "kandydat_momentum"
        self.top_n = 200          # jak doktryna: obserwowane musza trafic do analyze()
        self._obs: Dict[str, Dict] = {}
        self._obs_wczytane = False
        self._obs_mt = 0.0        # znacznik czasu pliku, po ktorym wykrywamy zmiane

    # ---------- pamiec obserwowanych (przezywa restart, jak ksiega doktryny) ----
    def _obs_load(self):
        """Wczytuje obserwowane PONOWNIE, gdy plik sie zmienil.

        Dlaczego nie raz na proces: ocene symboli (`score_symbol`) liczy OSOBNY
        proces roboczy, a dopisuje do listy proces glowny (`analyze`). Przy
        wczytaniu raz na zycie procesu roboczy widzi liste z chwili swojego
        startu — czyli pusta — wiec nie zwraca 1000 dla obserwowanej monety,
        moneta nie trafia na szczyt listy i DECYZJA NIGDY NIE JEST WOLANA.
        Wpis dozywa waznosci i cicho przepada. Zmierzone na zywo 08.10: jedna
        obserwacja, zero rozstrzygniec przez 45 minut.
        """
        try:
            mt = PLIK.stat().st_mtime
        except Exception:
            mt = 0.0
        if self._obs_wczytane and mt == self._obs_mt:
            return
        self._obs_wczytane = True
        self._obs_mt = mt
        if not mt:
            self._obs = {}
            return
        try:
            self._obs = json.loads(PLIK.read_text())
        except Exception as e:
            logger.warning(f"kandydat: nie wczytalem obserwowanych ({e})")
            self._licz("kandydat_wczytanie", udane=False, szczegol=str(e))
            self._obs = {}

    def _obs_save(self):
        try:
            PLIK.parent.mkdir(parents=True, exist_ok=True)
            tmp = PLIK.with_suffix(".json.tmp")
            tmp.write_text(json.dumps(self._obs))
            tmp.replace(PLIK)
            self._obs_mt = PLIK.stat().st_mtime   # zeby nie wczytywac tego, co
                                                  # samemu wlasnie zapisalem
        except Exception as e:
            logger.debug(f"kandydat: nie zapisalem obserwowanych ({e})")

    def _obs_sprzataj(self, teraz: float) -> bool:
        stare = [s for s, z in self._obs.items()
                 if teraz - z["kiedy"] > WAZNOSC_H * 3600]
        for s in stare:
            logger.info(f"kandydat: PRZEPADLO {s} (bez rozstrzygniecia w "
                        f"{WAZNOSC_H} h)")
            self._licz("kandydat_przepadlo")
            del self._obs[s]
        return bool(stare)

    @staticmethod
    def _licz(nazwa, udane=True, szczegol=None):
        try:
            from ..telemetria import licz
            licz(nazwa, udane=udane, szczegol=szczegol)
        except Exception:
            pass

    @staticmethod
    def _dz(zdarzenie, symbol, dane=None):
        try:
            from ..dziennik import zapisz
            zapisz(zdarzenie, symbol, dane)
        except Exception:
            pass

    # ---------- bramki wlasne kandydata ----------
    def _atr_percentyl_ok(self, atr_pct: float, godz: float):
        """Ten sam rozklad przekrojowy co doktryna, ale WYZSZY prog (0,80 zamiast
        0,40). Zwraca (czy przechodzi, udzial monet o nizszym ATR%)."""
        odn = self._odniesienie_atr(godz)
        if odn is None or len(odn) < 20:
            return False, None          # bez odniesienia NIE wchodzimy — inaczej
        u = float((odn < atr_pct).mean())   # kandydat dzialalby bez swojej bramki
        return u >= PROG_ATR_PCT, u

    @staticmethod
    def _nad_sr168(c: np.ndarray):
        if len(c) < 168:
            return None
        sr = float(np.mean(c[-168:]))
        return (float(c[-1]) / sr - 1) * 100 if sr > 0 else None

    # ---------- ocena: obserwowane musza trafic do analyze() ----------
    def score_symbol(self, symbol, prices_1h, prices_4h=None, prices_1d=None,
                     volumes=None, **kwargs):
        self._wczytaj()
        self._obs_load()
        if self._moneta(symbol) in self._obs:
            return 1000.0, AKCJA        # jak w doktrynie: zeby doszlo do analyze
        return super().score_symbol(symbol, prices_1h, prices_4h, prices_1d,
                                    volumes, **kwargs)

    # ---------- decyzja ----------
    def analyze(self, symbol, prices, volumes=None, **kwargs) -> StrategyResult:
        self._wczytaj()
        self._obs_load()
        teraz = time.time()
        if self._obs_sprzataj(teraz):
            self._obs_save()

        d = self._historia(symbol)
        if d is None:
            return StrategyResult()
        c, h, l, v, ts = d
        if len(c) < 200:
            return StrategyResult()
        moneta = self._moneta(symbol)
        cena = float(c[-1])
        godz = float(ts[-1] // GODZINA_MS)

        # ---- ETAP 2: moneta jest obserwowana, rozstrzygamy
        z = self._obs.get(moneta)
        if z is not None:
            if godz <= z["godz"]:
                return StrategyResult(indicators={"obserwuje": z["cena"]})
            if (godz - z["godz"]) < MIN_ODSTEP_H:
                return StrategyResult(indicators={"obserwuje": z["cena"]})
            prog = z["cena"] - PROG_COFKI * z["atr"]
            dolek = float(l[-1])
            del self._obs[moneta]
            self._obs_save()
            if dolek > prog:
                logger.info(f"kandydat: WCHODZE RYNKOWO {symbol} @ {cena:.6f} "
                            f"(dolek {dolek:.6f} > prog {prog:.6f}, "
                            f"odniesienie {z['cena']:.6f})")
                self._licz("kandydat_wejscie")
                self._dz("KANDYDAT_WEJSCIE", symbol, {
                    "cena": cena, "cena_odniesienia": z["cena"], "dolek": dolek,
                    "prog_cofki": prog, "atr": z["atr"], "atr_pct": z.get("atr_pct"),
                    "nad168": z.get("nad168"), "percentyl_atr": z.get("percentyl"),
                    "swieca_silnika": float(ts[-1])})
                return StrategyResult(signal=self.create_signal(
                    AKCJA, symbol,
                    reason=(f"kandydat: brak cofki {PROG_COFKI} rozstepu, "
                            f"wejscie rynkowe @ {cena:.6f}"),
                    confidence=0.6, price=cena))
            logger.info(f"kandydat: ODRZUT {symbol} (cofka: dolek {dolek:.6f} "
                        f"<= prog {prog:.6f})")
            self._licz("kandydat_odrzut_cofka")
            self._dz("KANDYDAT_ODRZUT", symbol, {
                "cena_odniesienia": z["cena"], "dolek": dolek, "prog_cofki": prog})
            return StrategyResult(indicators={"odrzut": "cofka w 1. godzinie"})

        # ---- ETAP 1: czy warto obserwowac
        if kwargs.get("in_position"):
            return StrategyResult()
        if len(self._obs) >= MAX_OBSERWOWANYCH:
            return StrategyResult()         # bezpiecznik, nie regula
        try:
            W = self._warunki(c, h, l, v)
        except Exception as e:
            logger.debug(f"kandydat warunki {symbol}: {e}")
            return StrategyResult()
        n, ok = self._przechodzi(W)
        if not ok:
            return StrategyResult()
        atr = self._atr(h, l)
        if atr <= 0 or cena <= 0:
            return StrategyResult()
        ok_atr, udzial = self._atr_percentyl_ok(atr / cena * 100, godz)
        if not ok_atr:
            return StrategyResult(indicators={"odrzut": "ATR ponizej progu 0,80"})
        nad = self._nad_sr168(c)
        if nad is None or nad > PROG_NAD168:
            return StrategyResult(indicators={"odrzut": f"nad_sr168 {nad}"})

        self._obs[moneta] = {"cena": cena, "atr": atr, "godz": godz,
                             "kiedy": teraz, "warunkow": n,
                             "atr_pct": atr / cena * 100, "nad168": nad,
                             "percentyl": udzial}
        self._obs_save()
        logger.info(f"kandydat: OBSERWUJE {symbol} @ {cena:.6f} "
                    f"(warunkow {n}/5, ATR% {atr/cena*100:.2f} w {udzial:.0%} "
                    f"przekroju, nad_sr168 {nad:.1f})")
        self._licz("kandydat_obserwuje")
        self._dz("KANDYDAT_OBSERWUJE", symbol, {
            "cena": cena, "atr": atr, "atr_pct": atr / cena * 100,
            "percentyl_atr": udzial, "nad168": nad, "warunkow": n,
            "swieca_silnika": float(ts[-1])})
        return StrategyResult(indicators={"obserwuje": cena})

    def get_parameters(self) -> Dict[str, Any]:
        return {"prog_atr_percentyl": PROG_ATR_PCT, "prog_nad168": PROG_NAD168,
                "prog_cofki": PROG_COFKI, "waznosc_h": WAZNOSC_H,
                "obserwowanych_teraz": len(self._obs),
                "max_obserwowanych": MAX_OBSERWOWANYCH}

    def set_parameters(self, params: Dict[str, Any]):
        logger.warning("kandydat: progi sa ZAMROZONE na wartosciach, ktore "
                       "przeszly procedure kontrolna — zmiana wymaga powtorzenia "
                       "testu z osobnym okresem oceny")


from .registry import register_strategy  # noqa: E402

register_strategy("kandydat_momentum", KandydatMomentumStrategy)
