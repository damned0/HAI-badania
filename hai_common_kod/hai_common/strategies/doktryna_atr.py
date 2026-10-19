# ===========================================
# HAI — strategies/doktryna_atr.py
# NOWA DOKTRYNA: limit ATR + filtr doktrynalny + zegar 24 h, TYLKO LONG
# Kandydat do DEV, 2026-09-28. Podstawa: NOWA_DOKTRYNA.md
# ===========================================
# Silnik zna WYLACZNIE zlecenia rynkowe — otwiera pozycje po signal.price
# natychmiast. Cala zmierzona przewaga tej strategii siedzi w CENIE LIMITU
# (wejscie rynkowe na tych samych swiecach dalo -0,1454%, limit +0,03..+1,03).
# Dlatego ta strategia prowadzi WLASNA ksiege zlecen oczekujacych w pliku JSON
# i zglasza BUY dopiero w chwili, gdy zlecenie zostanie wypelnione — z cena
# rowna cenie limitu, nie biezacej. Silnik pozostaje nietkniety.
#
# WYJSCIE nalezy do silnika: HAI_WYJSCIE_PROSTE=1 + HAI_MAX_TRZYMANIE_H=24,
# TP i SL ustawione tak wysoko, ze nigdy nie odpalaja (zmierzone 28.09:
# kazdy stop i kazdy cel pogarszal wynik).
# ===========================================
import json
import logging
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

import numpy as np

from .base import BaseStrategy, StrategyResult

logger = logging.getLogger(__name__)

# ── parametry (wszystkie zmierzone, zadnego nie dobieramy tutaj) ─────────────
GLEBOKOSC_ATR   = float(os.environ.get("HAI_DOK_GLEBOKOSC", "2.0"))
MIN_WARUNKOW    = int(os.environ.get("HAI_DOK_MIN_WARUNKOW", "3"))
# BLAD ZLAPANY NA PROBIE (28.09): pierwsza wersja ograniczala liczbe
# ROWNOCZESNYCH zlecen do 5. W pomiarze "top 3 na godzine" znaczylo TRZY NOWE
# zlecenia CO GODZINE, kazde wazne 24 h — czyli w kazdej chwili zyje ich do 72.
# Stary limit dawalby ~5 zlecen na dobe zamiast 72, czyli kilkanascie razy
# mniej transakcji niz zmierzono. Teraz limit dotyczy NOWYCH NA GODZINE,
# a liczba rownoczesnych ma tylko bezpiecznik.
NOWYCH_NA_GODZ  = int(os.environ.get("HAI_DOK_NOWYCH_NA_GODZ", "3"))
# WSTEGI OBOWIAZKOWE (2026-09-29, wariant B z tools/wstegi_obowiazkowe.py).
# Przy progu ">= 3 z 5" doktryna wystawiala zlecenia w ukladach o WASKICH
# wstegach — a te daja +0,2042 na transakcje wobec +1,1420 przy szerokich.
# Zmierzone na 290 868 wypelnieniach: wstegi obowiazkowo + >= 2 z pozostalych 4
# daje +1,1420 zamiast +0,7389, lepiej w KAZDYM z szesciu lat i na obu polowach.
# Wycofanie: HAI_DOK_WSTEGI_OBOW=0 i HAI_DOK_MIN_WARUNKOW=3.
WSTEGI_OBOW     = os.environ.get("HAI_DOK_WSTEGI_OBOW", "1") == "1"
NAZWA_WSTEG     = "szerokie wstegi"
# TRZECI FILTR, zmierzony 30.09 (tools/filtry_struktura.py, GH run 36714815632).
# Na 23 422 transakcjach sprawdzianu (dane >= 2024-03, progi z danych wczesniejszych):
#   baza        +0,8083
#   F+S         +2,3286   kontrola losowa +0,9815   bootstrap dzienny +1,3819
# Nadmiar pokrycia F i S to tylko +3,7% — filtry sa niezalezne i MNOZA przewage.
# Dodatni w kazdym roku: 2024 +3,564 | 2025 +1,151 | 2026 +2,235.
NAZWA_ZMIEC     = "zmiecenie"
ZMIEC_OBOW      = os.environ.get("HAI_DOK_ZMIECENIE_OBOW", "0") == "1"
# KAPITULACJA WOLUMENOWA (2026-10-09, tools/podnies_wr.py, GH run 37928400206).
# Wypelnienie liczy sie TYLKO wtedy, gdy swieca PIERWSZEGO dotkniecia limitu ma
# podwyzszony wolumen (z-score wobec wlasnych 168 h >= prog). Zmierzone: z>1,0
# daje WR 70,5% wobec 69,2% i sr/tx +5,122% wobec +4,745%, przy 90% transakcji
# (928->836). To filtr na swiecy WYPELNIENIA, nie na wejsciu — odsiewa slabne,
# nie-kapitulacyjne dotkniecia, nie scina ogona. Domyslnie 0 = wylaczone.
KAPITULACJA_Z   = float(os.environ.get("HAI_DOK_KAPITULACJA_Z", "0"))
# SIZING PO ODBICIU (2026-10-11, tools/sizing_recovery.py, GH run 38145267382).
# Wypełnienie, ktorego swieca ZAMKNELA sie NAD limitem (dip odbił nad poziom
# wejścia w tej samej godzinie) dostaje wieksza pozycje. Zmierzone: x3 daje
# +212% sumy przy podwojonym zysku/obsunięciu, bije losowa wage w 100% losowan,
# silniejsze i prostsze niż cvd_z6 (czysta cena, zero nowych danych). To SIZING,
# nie bramka — nie tnie transakcji. Domyslnie 0 = wylaczone.
SIZING_RECOVERY      = os.environ.get("HAI_DOK_SIZING_RECOVERY", "0") == "1"
SIZING_RECOVERY_MULT = float(os.environ.get("HAI_DOK_SIZING_RECOVERY_MULT", "3.0"))
# SIZING MŁOTEK (2026-10-11, tools/mlotek_sizing.py, GH run 38160377682).
# "Głęboki crash + close>limit" (klasyczny młotek: cena zeszła DALEKO pod limit i
# zamknęła NAD nim) to mocniejszy sygnał niż samo close>limit. Zmierzone: x5 na
# młotku + x3 na close>limit daje +19% sumy (bije losową x5 w 100% losowań),
# TxPD bez zmian. PRG = ile ATR poniżej limitu musiała zejść świeca (0,5 = 75p).
SIZING_MLOTEK       = os.environ.get("HAI_DOK_SIZING_MLOTEK", "0") == "1"
SIZING_MLOTEK_MULT  = float(os.environ.get("HAI_DOK_SIZING_MLOTEK_MULT", "5.0"))
SIZING_MLOTEK_PRG   = float(os.environ.get("HAI_DOK_SIZING_MLOTEK_PRG", "0.5"))
# SIZING SZYBKIE WYPEŁNIENIE (2026-10-12, ful_wfv.py, entry=close).
# Zlecenie wypełnione w ciągu SZYBKIE_H świec od wystawienia to mocniejszy sygnał
# niż samo close>limit — szybkie dotknięcie limitu = mocny, zdecydowany dip.
# Zmierzone (głęb. 1,5, 98, 2023+, entry=close): szybkie ×5 dokłada +113 USDT
# ponad płasko (czyste, niezależne od close>limit). Domyslnie 0 = wyłączone.
SIZING_SZYBKIE      = os.environ.get("HAI_DOK_SIZING_SZYBKIE", "0") == "1"
SIZING_SZYBKIE_MULT = float(os.environ.get("HAI_DOK_SIZING_SZYBKIE_MULT", "5.0"))
SIZING_SZYBKIE_H    = int(os.environ.get("HAI_DOK_SIZING_SZYBKIE_H", "3"))
# DRABINA (2026-10-13, tools/mnoznik_uczciwy.py + tools/drabina_silnik.py). Uczciwy nastepca
# mnoznikow x3/x5 (te byly przeciekiem chwili: decyzja z zamkniecia swiecy, cena z limitu).
# Przy wystawieniu zlecenia stoja OD RAZU dwa limity: noga 1 na GLEBOKOSC_ATR (rozmiar x1)
# i noga 2 na DRABINA_GLEB (rozmiar x DRABINA_MULT). Gleboki knot dokupuje sam, po lepszej
# cenie; rozmiar znany przed wypelnieniem. Noga 2 dolicza sie do pozycji nogi 1 (srednia
# cena) i wychodzi razem z nia. Zmierzone (98, 2,0+3,0, x2): +866 wobec +335 plasko,
# obie polowy, A i B. Gdy wlaczona, stare SIZING_* sa ignorowane. 0 = wylaczone.
DRABINA_GLEB        = float(os.environ.get("HAI_DOK_DRABINA_GLEB", "0"))
DRABINA_MULT        = float(os.environ.get("HAI_DOK_DRABINA_MULT", "2.0"))
DRABINA             = DRABINA_GLEB > GLEBOKOSC_ATR
# SIATKA (2026-10-14, tools/pomysly_krach.py + tools/roczny_wynik.py, test na DEV).
# Moneta BEZ sygnalu, ale z ranga rozstepu >= SIATKA_RANGA w przekroju, dostaje to samo
# zlecenie (noga 1 + dokladka drabiny), z rozmiarem x SIATKA_SKALA. Poza limitem
# NOWYCH_NA_GODZ. Sygnal kasuje niewypelnione zlecenie siatki na tej monecie.
# Zmierzone (98, saldo 1000, 50+100 i siatka 25+50): +466/rok wobec +376 bez siatki,
# bije siatke na losowych monetach w 100% (A/B/C); obsuniecie -164 wobec -70.
# 0 = wylaczone (sciezka jak przed zmiana).
# GLEBOKOSC W STALYM % CENY (2026-10-14, tools/glebokosc_procentowa_potw.py, test na DOC).
# Limit = cena x (1 - GLEB_PROC), dokladka = cena x (1 - 1,5 x GLEB_PROC) zamiast cena - k x rozstep 14 h.
# Zmierzone (kolejnosc wypelnien z minut 1m, 50+100, pulap 1000): 98 monet 16% -> +526/rok (C +452) wobec +324
# (C +250), 0,29 wejscia/dobe wobec 0,31, trafnosc 81,5% wobec 78,9%; 133 monety +593 wobec +367; bije te same
# glebokosci rozdane losowo w godzinie 8/8. Ranga rozstepu byla glownie zastepstwem glebokosci w %.
# 0 = wylaczone (limit w rozstepach jak przed zmiana). Dziala tez dla siatki.
GLEB_PROC           = float(os.environ.get("HAI_DOK_GLEBOKOSC_PROC", "0"))
SIATKA              = os.environ.get("HAI_DOK_SIATKA", "0") == "1"
SIATKA_RANGA        = float(os.environ.get("HAI_DOK_SIATKA_RANGA", "0.70"))
SIATKA_SKALA        = float(os.environ.get("HAI_DOK_SIATKA_SKALA", "0.5"))
# PROG ATR% PRZEKROJOWEGO (2026-09-29, wariant F z tools/prog_atr.py).
# Zmierzone na 36 845 wypelnieniach: gorne 3 kwintyle daja +1,9898 wobec +1,1554
# dla calosci, a kontrola losowa o tym samym rozmiarze +1,1967 — czyli prog WIE
# cos, a nie tylko zaweza probe. Lepsze w kazdym z szesciu lat.
# 0.40 = gorne 3 kwintyle (wariant F), 0.60 = gorne 2 (G), 0 = wylaczone (B).
PROG_ATR_PCT    = float(os.environ.get("HAI_DOK_PROG_ATR", "0"))
MAX_OCZEKUJACYCH = int(os.environ.get("HAI_DOK_MAX_OCZEK", "120"))
WAZNOSC_H       = float(os.environ.get("HAI_DOK_WAZNOSC_H", "24"))
PLIK_ZLECEN     = os.environ.get(
    "HAI_DOK_PLIK", str(Path(__file__).resolve().parents[1] / "data" / "doktryna_zlecenia.json"))
# WLASNE ZRODLO HISTORII (2026-09-29). Silnik pobiera 300 swiec (engine.py: fetch_ohlcv
# tf, 300), a ta strategia potrzebuje 760 — szerokosc wstegi porownuje do mediany
# kroczacej z 720 h. Skutek byl cichy: analyze() odpadalo na pierwszym warunku w kazdym
# obiegu i nie wystawialo NICZEGO, bez sladu w logu. Zamiast podnosic pobieranie w
# silniku (plik wspolny z LAB) strategia czyta historie sama: magazyn daje glebokosc,
# /dev/shm swiezosc. Definicja cechy zostaje dokladnie ta, ktora zmierzono.
# SLOWNIK AKCJI (2026-09-29). Silnik rozpoznaje WYLACZNIE "LONG"/"SHORT",
# i to w DWOCH miejscach: worker scoringu (engine.py:165) zalicza do sygnalow
# tylko te dwie wartosci, a _process_signal (engine.py:594) tylko dla nich
# otwiera pozycje. Strategia zwracala "BUY" — przez co KAZDY kandydat trafial
# do worka "neutralnych", top5 bylo zawsze puste, analyze() nigdy nie bylo
# wolane i nic sie nie wystawialo. Log meldowal "0 signals, 98 NEUTRAL", czyli
# stan nieodrozninalny od "rynek nic nie daje".
AKCJA = "LONG"

# ILE SWIEC POTRZEBUJE STRATEGIA (720 h mediany wstegi + 26 przesuniecia chmury).
# NIE jest to `min_history`! Silnik odrzuca symbol JESZCZE PRZED wywolaniem
# strategii, jesli ma mniej swiec niz min_history — a on dostarcza tylko 300.
# Przy min_history=760 worker meldowal "0 signals, 0 NEUTRAL", czyli nie ocenil
# ANI JEDNEJ monety, i strategia nigdy nie dochodzila do glosu.
# Historie strategia czyta sama z magazynu, wiec bramka silnika ma byc niska.
MIN_SWIEC = 760
MAGAZYN_1H = Path(os.environ.get("HAI_WH", "/root/ProjektHAI/data_warehouse")) / "ohlcv/binance/1h"
SHM_1H     = Path(os.environ.get("HAI_SHM_OHLCV", "/dev/shm/hai_ohlcv"))


def _na_ms(x):
    """Znacznik(i) czasu na MILISEKUNDY, niezaleznie od jednostki zrodla.

    BLAD Z 30.09.2026: kod dzielil znacznik przez godzine w NANOSEKUNDACH
    (3_600_000_000_000), zakladajac ze `pd.to_datetime(...).astype("int64")`
    zawsze daje ns. Pandas 2.x ZACHOWUJE rozdzielczosc milisekundowa, wiec
    wynik byl zawsze 0. Od tego zalezalo zerowanie licznika nowych zlecen na
    godzine — licznik doszedl do 3 i zamarzl, a DEV i EPV przestaly wystawiac
    cokolwiek na 18 godzin. Zamrozilo tez `_odniesienie_atr` (to samo klucze).

    Dlatego NIE zakladamy juz jednostki w zadnym miejscu: rozpoznajemy ja
    z rzedu wielkosci i sprowadzamy wszystko do ms w JEDNYM miejscu.
    """
    a = np.asarray(x, dtype=np.float64)
    m = np.nanmax(np.abs(a)) if a.size else 0.0
    if m > 1e17:        # nanosekundy
        a = a / 1e6
    elif m > 1e14:      # mikrosekundy
        a = a / 1e3
    elif m > 1e11:      # milisekundy — docelowa jednostka
        pass
    elif m > 0:         # sekundy
        a = a * 1e3
    return a if np.ndim(x) else float(a)


GODZINA_MS = 3_600_000



def _dziennik(zdarzenie, symbol, dane=None):
    """Dziennik NIGDY nie moze przerwac handlu — stad osobna, cicha oslona."""
    try:
        from ..dziennik import zapisz
        zapisz(zdarzenie, symbol, dane)
    except Exception:
        pass


def _licznik(nazwa, udane=True, szczegol=None):
    try:
        from ..telemetria import licz
        licz(nazwa, udane=udane, szczegol=szczegol)
    except Exception:
        pass


class DoktrynaATRStrategy(BaseStrategy):
    """Limit GLEBOKOSC_ATR ponizej ceny, filtr >= MIN_WARUNKOW z 5, zegar 24 h, tylko LONG."""

    def __init__(self):
        super().__init__()
        self.name = "doktryna_atr"
        self.version = "1.0.0"
        # bramka SILNIKA — niska celowo, patrz komentarz przy MIN_SWIEC
        self.min_history = 30
        # WSZYSTKIE symbole musza trafiac do analyze(): te z zyjacym zleceniem po to,
        # zeby ktos zauwazyl ich wypelnienie, a reszta po to, zeby bylo z czego
        # wybierac nowe. Przy top_n=25 i 70 oczekujacych zlecen nowe nigdy by nie
        # powstaly, a czesc oczekujacych nie bylaby sprawdzana.
        self.top_n = 200
        self.min_confidence = 0.0   # bramka pewnosci nie dotyczy tej strategii
        self._zlecenia: Dict[str, Dict] = {}
        self._wczytane = False
        self._godzina: float = -1.0      # znacznik biezacej swiecy godzinowej
        self._nowych: int = 0            # ile nowych zlecen juz w tej godzinie
        self._zlecenia_mt: float = 0.0    # czas pliku ksiegi, po nim wykrywamy zmiane
        # ATR% PRZEKROJOWY. Kwintyl wymaga porownania WSZYSTKICH monet w tej samej
        # godzinie, a strategia jest wolana per moneta. Rozwiazanie: zbieramy ATR%
        # w biezacej godzinie i jako odniesienia uzywamy rozkladu z godziny
        # POPRZEDNIEJ — rozklad zmienia sie wolno, a dzieki temu pierwsza oceniana
        # moneta ma to samo odniesienie co ostatnia. W pierwszej godzinie po starcie
        # odniesienia nie ma i prog jest NIEAKTYWNY (przepuszcza wszystko).
        self._atr_odn: np.ndarray = None
        self._atr_godz: float = -1.0     # znacznik godziny odniesienia ATR
        self._atr_n: int = 0             # ile monet mialo odniesienie przy budowie
        self._hist: Dict[str, tuple] = {}   # symbol -> (znacznik ostatniej swiecy, dane)
        self._siatka_godz: float = -1.0     # godzina, w ktorej pamiec objela cala liste (siatka)

    # ── ksiega zlecen ────────────────────────────────────────────────────────
    def _wczytaj(self):
        """Wczytuje ksiege PONOWNIE, gdy plik sie zmienil.

        BYLO: raz na zycie procesu. Skutek (zmierzony 09.10): scoring liczy
        OSOBNY proces, ktory zyje tyle co instancja (20 h) i mial ksiege z
        chwili swojego startu. Wyjatek "score 1000 dla zyjacego zlecenia"
        przypinal wiec DUCHY, a prawdziwych zlecen nie widzial:
            11 monet z ocena 1000 BEZ zlecenia
            24 monety ZE zleceniem bez oceny 1000
        Wygasniecia to przezywaly, bo `_sprzataj` czysci cala ksiege przy
        dowolnej analizowanej monecie. Wypelnienia NIE — sprawdza sie je per
        moneta. Uciekl 1 na 60: TAO, limit 253,38, dolek 252,58 45 minut przed
        wygasnieciem, cena potem 276.
        """
        try:
            mt = Path(PLIK_ZLECEN).stat().st_mtime
        except Exception:
            mt = 0.0
        if self._wczytane and mt == self._zlecenia_mt:
            return
        self._wczytane = True
        self._zlecenia_mt = mt
        if not mt:
            self._zlecenia = {}
            return
        try:
            self._zlecenia = json.loads(Path(PLIK_ZLECEN).read_text())
        except Exception as e:
            logger.error(f"doktryna: nie wczytano ksiegi zlecen ({e}) — start z pusta")
            self._zlecenia = {}

    def _zapisz(self):
        try:
            p = Path(PLIK_ZLECEN)
            p.parent.mkdir(parents=True, exist_ok=True)
            tmp = p.with_suffix(".tmp")
            tmp.write_text(json.dumps(self._zlecenia))
            tmp.replace(p)          # podmiana atomowa — plik nigdy nie jest polowiczny
            self._zlecenia_mt = p.stat().st_mtime   # nie wczytuj wlasnego zapisu
        except Exception as e:
            logger.error(f"doktryna: nie zapisano ksiegi zlecen ({e})")

    def _sprzataj(self, teraz: float):
        wygasle = [s for s, z in self._zlecenia.items()
                   if teraz - z["wystawione"] > WAZNOSC_H * 3600]
        for s in wygasle:
            logger.info(f"doktryna: WYGASLO {s} @ {self._zlecenia[s]['limit']:.6f}")
            _dziennik("WYGASNIECIE", s, {
                "limit": self._zlecenia[s]["limit"],
                "cena_przy_wystawieniu": self._zlecenia[s].get("cena_przy_wystawieniu"),
                "warunkow": self._zlecenia[s].get("warunkow"),
                "zylo_h": round((teraz - self._zlecenia[s]["wystawione"]) / 3600, 2)})
            _licznik("zlecenie_wygaslo", udane=True)
            del self._zlecenia[s]
        return bool(wygasle)

    # ── wskazniki ────────────────────────────────────────────────────────────
    @staticmethod
    def _warunki(c: np.ndarray, h: np.ndarray, l: np.ndarray, v: np.ndarray) -> Dict[str, bool]:
        """Piatka filtrow zmierzona 28.09. Wszystko z PRZESZLOSCI, stan znany teraz."""
        W = {}
        # RSI(14)
        d = np.diff(c[-15:])
        zy = np.where(d > 0, d, 0.0).mean()
        st = np.where(d < 0, -d, 0.0).mean()
        rsi = 100.0 if st < 1e-12 else 100 - 100 / (1 + zy / st)
        W["RSI<40"] = bool(rsi < 40)
        # chmura Kumo — dolna krawedz. Senkou A/B sa przesuniete 26 swiec DO PRZODU,
        # czyli chmura NAD biezaca cena pochodzi z danych sprzed 26 swiec. Legalne.
        i = -27
        tk26 = (h[i - 8:i + 1].max() + l[i - 8:i + 1].min()) / 2
        kj26 = (h[i - 25:i + 1].max() + l[i - 25:i + 1].min()) / 2
        sa = (tk26 + kj26) / 2
        sb = (h[i - 51:i + 1].max() + l[i - 51:i + 1].min()) / 2
        W["pod chmura"] = bool(c[-1] < min(sa, sb))
        # Tenkan / Kijun — stan biezacy
        tk = (h[-9:].max() + l[-9:].min()) / 2
        kj = (h[-26:].max() + l[-26:].min()) / 2
        W["Tenkan<=Kijun"] = bool(tk <= kj)
        # z-score wolumenu 168 h
        vv = v[-168:]
        # ddof=1 — pandas .std() dzieli przez n-1. Przy progu BEZWZGLEDNYM 1,0
        # ta roznica realnie przesuwa granice (zmierzone: 2 rozjazdy na 7 500).
        sd = vv.std(ddof=1)
        W["wolumen z>1"] = bool(sd > 1e-12 and (v[-1] - vv.mean()) / sd > 1.0)
        # szerokosc wstegi wobec MEDIANY KROCZACEJ 720 h (nie z calej historii —
        # to byl przeciek zlapany 28.09 w pierwszej wersji pomiaru)
        # wektorowo przez sumy skumulowane — petla po ~740 oknach kosztowala
        # ~0,1 s na symbol, czyli 10 s na obieg przy 98 monetach
        okno = 20
        cs = np.cumsum(np.insert(c, 0, 0.0))
        cs2 = np.cumsum(np.insert(c * c, 0, 0.0))
        s1 = cs[okno:] - cs[:-okno]
        s2 = cs2[okno:] - cs2[:-okno]
        sr = s1 / okno
        war = np.sqrt(np.maximum((s2 - s1 * s1 / okno) / (okno - 1), 0.0))   # ddof=1
        bbw = np.where(sr > 0, 4 * war / sr * 100, np.nan)
        bbw = bbw[-720:]
        W["szerokie wstegi"] = bool(np.isfinite(bbw[-1]) and
                                    bbw[-1] > np.nanmedian(bbw))
        # ZMIECENIE dolka 24 h. Odwzorowanie pomiaru co do znaku:
        #     mn24 = low.rolling(24).min().shift(1)
        #     sw   = (low < mn24) & (close > mn24)
        #     zdarzenie = sw.rolling(3, min_periods=1).max().shift(1)
        # PODWOJNE przesuniecie oznacza, ze biezaca swieca NIE jest brana pod
        # uwage — patrzymy na swiece n-2, n-3, n-4. To jest celowe: w chwili
        # decyzji biezaca swieca jeszcze trwa, a pomiar liczyl na zamknietych.
        # NIE wchodzi do licznika "n z 5" — jest osobna bramka, jak wstegi.
        zm = False
        nn = len(l)
        if nn >= 30:
            for j in (nn - 2, nn - 3, nn - 4):
                mn = l[j - 24:j].min()
                if l[j] < mn and c[j] > mn:
                    zm = True
                    break
        W[NAZWA_ZMIEC] = zm
        return W

    def _odniesienie_atr(self, godz: float):
        """Rozklad ATR% WSZYSTKICH monet w pamieci podrecznej, przeliczany raz na godzine.

        Pierwsza wersja zbierala ATR% w trakcie obiegu i przenosila na odniesienie
        DOPIERO przy zmianie godziny — przez co prog byl nieaktywny przez pierwsza
        godzine po kazdym restarcie, a w tescie nie aktywowal sie wcale.
        Tu odniesienie powstaje wprost z `self._hist`, ktora strategia i tak trzyma
        dla wszystkich symboli: zero rozgrzewania, ten sam rozklad dla pierwszej
        i ostatniej ocenianej monety w obiegu.
        """
        # Przelicz takze wtedy, gdy pamiec podreczna URPSLA — przy pierwszym obiegu
        # po starcie odniesienie powstawaloby z kilkunastu monet zamiast ze 98,
        # a percentyl z 23 monet to nie ten sam prog co ze 98.
        if (self._atr_odn is not None and godz == self._atr_godz
                and len(self._hist) <= self._atr_n * 1.2):
            return self._atr_odn
        w = []
        for _zn, d in self._hist.values():
            try:
                a = self._atr(d[1], d[2]) / float(d[0][-1]) * 100
                if np.isfinite(a) and a > 0:
                    w.append(a)
            except Exception:
                continue
        self._atr_odn = np.asarray(w, dtype=np.float64) if w else None
        self._atr_godz = godz
        self._atr_n = len(self._hist)
        return self._atr_odn

    def _atr_ok(self, atr_pct: float, godz: float) -> bool:
        """Czy ATR% monety jest w gornej czesci przekroju. Bez odniesienia: TAK."""
        if PROG_ATR_PCT <= 0:
            return True
        odn = self._odniesienie_atr(godz)
        if odn is None or len(odn) < 20:
            return True
        return bool((odn < atr_pct).mean() >= PROG_ATR_PCT)

    def _ranga(self, atr_pct: float, godz: float, pelna: bool = False):
        """Ranga rozstepu monety w przekroju (jak rank(pct=True) w pomiarze). Bez odniesienia: None.

        pelna=True (proces glowny): analyze() widzi tylko kandydatow, wiec pamiec podreczna
        zawiera glownie monety ruchliwe i ranga wychodzilaby za niska. Raz na godzine
        doczytujemy historie CALEJ listy, zeby przekroj byl ten sam co w workerze."""
        if pelna and godz != self._siatka_godz:
            self._siatka_godz = godz
            try:
                from ..symbols import TRADING_SYMBOLS
                for s in TRADING_SYMBOLS:
                    self._historia(s)
            except Exception as e:
                logger.debug(f"doktryna siatka: lista symboli ({e})")
        odn = self._odniesienie_atr(godz)
        if odn is None or len(odn) < 20:
            return None
        return float((odn <= atr_pct).mean())

    def _siatka(self, symbol, c, h, l, ts_all, cena, teraz, z_siatka) -> StrategyResult:
        """Zlecenie siatki (moneta bez sygnalu). Istniejace niewypelnione zostaje do wygasniecia."""
        if z_siatka:
            return StrategyResult(indicators={"oczekuje": float(z_siatka["limit"])})
        atr = self._atr(h, l)
        if atr <= 0 or cena <= 0:
            return StrategyResult()
        godz = float(ts_all[-1] // GODZINA_MS)
        r = self._ranga(atr / cena * 100, godz, pelna=True)
        if r is None or r < SIATKA_RANGA:
            return StrategyResult()
        limit, _limit2 = self._limity(cena, atr)
        if limit <= 0:
            return StrategyResult()
        self._zlecenia[symbol] = {"limit": limit, "wystawione": teraz, "warunkow": 0,
                                  "cena_przy_wystawieniu": cena, "siatka": True,
                                  "swieca": float(ts_all[-1]), "swieca_idx": len(ts_all) - 1}
        if _limit2 is not None:
            self._zlecenia[symbol]["limit2"] = _limit2
        self._zapisz()
        _dziennik("ZLOZENIE_SIATKI", symbol, {
            "swieca_silnika": float(ts_all[-1]), "limit": limit, "cena": cena, "atr": atr,
            "atr_pct": atr / cena * 100, "ranga": round(r, 3), "glebokosc_atr": GLEBOKOSC_ATR,
            "skala": SIATKA_SKALA, "oczekujacych_po": len(self._zlecenia)})
        _licznik("zlecenie_siatki_zlozone", udane=True)
        logger.info(f"doktryna: SIATKA {symbol} limit {limit:.6f} "
                    f"({(f"{GLEB_PROC:.0%}" if GLEB_PROC > 0 else f"{GLEBOKOSC_ATR}ATR")} pod {cena:.6f}), ranga {r:.2f}, rozmiar x{SIATKA_SKALA}")
        return StrategyResult(indicators={"wystawione_siatka": limit})

    @staticmethod
    def _przechodzi(W: Dict[str, bool]):
        """(ile spelnionych z 5, czy przechodzi filtr).

        Tryb WSTEGI_OBOW: szeroka wstega jest warunkiem koniecznym, a prog
        dotyczy POZOSTALYCH czterech. Tryb klasyczny: prog z calej piatki.
        """
        # zmiecenie jest OSOBNA bramka i nie liczy sie do "n z 5" — inaczej
        # dodanie szostego warunku po cichu rozluzniloby prog MIN_WARUNKOW
        poz = {k: v for k, v in W.items() if k != NAZWA_ZMIEC}
        n5 = int(sum(poz.values()))
        if ZMIEC_OBOW and not W.get(NAZWA_ZMIEC):
            return n5, False
        if WSTEGI_OBOW:
            if not poz.get(NAZWA_WSTEG):
                return n5, False
            return n5, int(sum(v for k, v in poz.items() if k != NAZWA_WSTEG)) >= MIN_WARUNKOW
        return n5, n5 >= MIN_WARUNKOW

    @staticmethod
    def _znaczniki(ts, n: int):
        """Znaczniki swiec na float. Pobieracz daje ms epoch, ale bywa i tekst."""
        if ts is None or len(ts) != n:
            return None
        try:
            return _na_ms(np.asarray(ts, dtype=np.float64))
        except (TypeError, ValueError):
            try:
                import pandas as _pd
                return _na_ms(_pd.to_datetime(_pd.Series(list(ts)))
                              .astype("int64").to_numpy(np.float64))
            except Exception:
                return None

    @staticmethod
    def _atr(h: np.ndarray, l: np.ndarray) -> float:
        """Ta sama definicja co w pomiarze: zakres 14 h, nie klasyczny ATR."""
        return float(h[-14:].max() - l[-14:].min())

    @staticmethod
    def _limity(cena: float, atr: float):
        """(limit nogi 1, limit dokladki albo None). W rozstepach albo w stalym % ceny (GLEB_PROC > 0)."""
        if GLEB_PROC > 0:
            l1, l2 = cena * (1 - GLEB_PROC), cena * (1 - 1.5 * GLEB_PROC)
        else:
            l1, l2 = cena - GLEBOKOSC_ATR * atr, cena - DRABINA_GLEB * atr
        return l1, (l2 if DRABINA and l2 > 0 else None)

    @staticmethod
    def _moneta(symbol: str) -> str:
        """Nazwa pliku w magazynie dla symbolu silnika.

        Wlasne ucinanie po ukosniku chybialo na czterech monetach: silnik uzywa
        'PEPE/USDT:USDT', a Binance ma tylko kontrakt '1000PEPE' — tak samo
        FLOKI, LUNC i SHIB. Te cztery nigdy nie zostalyby ocenione (cicho).
        features.nazwa_magazynu jest opisana w kodzie jako JEDNO miejsce tego
        mapowania, wiec uzywamy jej zamiast powielac trzecia wersje.
        """
        try:
            from ..features import nazwa_magazynu
            n = nazwa_magazynu(symbol)
            if n:
                return str(n).upper()
        except Exception:
            pass
        return str(symbol).split("/")[0].split(":")[0].strip().upper()

    def _historia(self, symbol: str):
        """Magazyn (glebokosc) + /dev/shm (swiezosc). Zwraca (c, h, l, v, ts) albo None.

        Cache po znaczniku NAJNOWSZEJ swiecy: dopoki nie ma nowej, nie czytamy
        parquetu ponownie. Przy 98 symbolach co obieg to roznica miedzy ~20 s a ~0,2 s.
        """
        coin = self._moneta(symbol)
        shm = SHM_1H / f"binance__{coin}_USDT-USDT__1h.json"
        nowe = None
        if shm.exists():
            try:
                nowe = json.loads(shm.read_text()).get("c") or None
            except Exception:
                nowe = None
        znacznik = float(nowe[-1][0]) if nowe else 0.0
        stare = self._hist.get(coin)
        if stare and stare[0] == znacznik:
            return stare[1]
        f = MAGAZYN_1H / f"{coin}.parquet"
        if not f.exists():
            return None
        try:
            import pandas as pd
            o = pd.read_parquet(f, columns=["timestamp", "high", "low", "close", "volume"])
            o["timestamp"] = pd.to_datetime(o.timestamp).dt.tz_localize(None)
            o = o.drop_duplicates("timestamp").sort_values("timestamp").tail(1200)
            if nowe:
                n = pd.DataFrame(nowe, columns=["timestamp", "open", "high", "low",
                                                "close", "volume"])
                n["timestamp"] = pd.to_datetime(n.timestamp, unit="ms")
                o = pd.concat([o, n[["timestamp", "high", "low", "close", "volume"]]],
                              ignore_index=True)
                o = o.drop_duplicates("timestamp", keep="last").sort_values("timestamp")
            if len(o) < MIN_SWIEC:          # wlasciwy wymog strategii
                return None
            d = (o.close.to_numpy(float), o.high.to_numpy(float), o.low.to_numpy(float),
                 o.volume.to_numpy(float),
                 _na_ms(o.timestamp.astype("int64").to_numpy(float)))
        except Exception as e:
            logger.debug(f"doktryna historia {coin}: {e}")
            return None
        self._hist[coin] = (znacznik, d)
        return d

    def score_symbol(self, symbol, prices_1h, prices_4h=None, prices_1d=None,
                     volumes=None, **kwargs):
        self._wczytaj()
        # symbol z zyjacym zleceniem MUSI trafic do analyze(), inaczej nikt nie
        # zauwazy jego wypelnienia — stad sztucznie wysoka ocena
        if symbol in self._zlecenia:
            return 1000.0, AKCJA
        d = self._historia(symbol)
        if d is None:
            return 0.0, "NEUTRAL"
        try:
            W = self._warunki(d[0], d[1], d[2], d[3])
        except Exception as e:
            logger.debug(f"doktryna score {symbol}: {e}")
            return 0.0, "NEUTRAL"
        atr_pct = self._atr(d[1], d[2]) / float(d[0][-1]) * 100 if d[0][-1] else 0.0
        godz = float(d[4][-1] // GODZINA_MS)
        n, ok = self._przechodzi(W)
        if ok and not self._atr_ok(atr_pct, godz):
            ok = False
        if not ok and SIATKA:
            # kandydat siatki tez musi trafic do analyze(); score ponizej kazdego sygnalu
            r = self._ranga(atr_pct, godz)
            if r is not None and r >= SIATKA_RANGA:
                return 0.5, AKCJA
        return (float(n), AKCJA) if ok else (float(n), "NEUTRAL")

    # ── decyzja ──────────────────────────────────────────────────────────────
    def analyze(self, symbol, prices, volumes=None, **kwargs) -> StrategyResult:
        self._wczytaj()
        teraz = time.time()
        if self._sprzataj(teraz):
            self._zapisz()

        d = self._historia(symbol)
        if d is None:
            return StrategyResult()
        c, h, l, v, ts_all = d
        cena = float(c[-1])

        # 1) mamy zlecenie oczekujace — czy zostalo wypelnione?
        z = self._zlecenia.get(symbol)
        z_siatka = None
        if z and z.get("siatka") and not z.get("noga2") and not kwargs.get("in_position"):
            # niewypelnione zlecenie siatki nie blokuje monety: jesli w tej godzinie przyjdzie
            # sygnal, zastapi je (jak w pomiarze); inaczej czeka dalej w _siatka()
            po = ts_all > float(z["swieca"])
            if not (po.any() and float(l[po].min()) <= float(z["limit"])):
                z_siatka, z = z, None
        if z and z.get("noga2"):
            return self._dokladka(symbol, z, l, ts_all, cena, teraz, kwargs.get("in_position"))
        if z:
            # pozycja juz otwarta — zlecenie traci sens, kasujemy
            if kwargs.get("in_position"):
                del self._zlecenia[symbol]
                self._zapisz()
                return StrategyResult()
            limit = float(z["limit"])
            # BLAD ZLAPANY PRZED WDROZENIEM: poprzednia wersja liczyla, ile GODZIN
            # minelo, i brala tyle ostatnich swiec. Swieca sprzed n godzin mogla
            # sie zaczac ZANIM zlecenie istnialo — wypelnialaby na dolku, ktorego
            # w chwili wystawienia jeszcze nie bylo. Pomiar skanowal t+1..t+24,
            # wiec tutaj tez: wylacznie swiece PO swiecy wystawienia.
            po = ts_all > float(z["swieca"])
            if not po.any():
                return StrategyResult(indicators={"oczekuje": limit})
            dolek = float(l[po].min())
            if dolek <= limit:
                # indeks swiecy PIERWSZEGO dotkniecia (do kapitulacji i sizingu)
                k_fill = int(np.nonzero(po & (l <= limit))[0][0])
                # KAPITULACJA: swieca PIERWSZEGO dotkniecia musi miec podwyzszony
                # wolumen. Slabe dotkniecie = brak kapitulacji, kasujemy zlecenie
                # bez wejscia (to samo, co filtr w pomiarze: takie wypelnienia
                # w ogole nie wchodzily do wyniku).
                if KAPITULACJA_Z > 0:
                    seg = v[max(0, k_fill - 168):k_fill]
                    sd = float(np.std(seg)) if len(seg) > 1 else 0.0
                    zz = ((float(v[k_fill]) - float(np.mean(seg))) / sd) if sd > 1e-12 else 0.0
                    if zz < KAPITULACJA_Z:
                        del self._zlecenia[symbol]
                        self._zapisz()
                        _dziennik("ODRZUT_BEZ_KAPITULACJI", symbol, {
                            "limit": limit, "dolek": dolek, "zz": round(zz, 3),
                            "prog": KAPITULACJA_Z})
                        _licznik("zlecenie_odrzut_kapitulacja", udane=True)
                        logger.info(f"doktryna: ODRZUT {symbol} @ {limit:.6f} "
                                    f"(z-vol {zz:.2f} < {KAPITULACJA_Z}, brak kapitulacji)")
                        return StrategyResult(indicators={"odrzut": "brak kapitulacji"})
                # SIZING po odbiciu: swieca dotkniecia zamknela sie NAD limitem
                # (dip odbił w tej samej godzinie) -> wieksza pozycja.
                # MŁOTEK: jesli do tego cena zeszla DALEKO pod limit (gleboki crash
                # + odbicie = klasyczny mlotek) -> jeszcze wieksza (x5).
                size_mult = 1.0
                odbicie = float(c[k_fill]) > limit
                if DRABINA:
                    return self._wypelnienie_drabiny(symbol, z, limit, dolek, l, po, cena, teraz)
                # priorytet jak w backteście "wszystko": młotek > szybkie > close>limit
                if SIZING_MLOTEK and odbicie:
                    atr_sygnal = (float(z.get("cena_przy_wystawieniu", limit)) - limit) / GLEBOKOSC_ATR
                    pen_atr = ((limit - float(l[k_fill])) / atr_sygnal) if atr_sygnal > 0 else 0.0
                    if pen_atr > SIZING_MLOTEK_PRG:
                        size_mult = SIZING_MLOTEK_MULT
                if size_mult == 1.0 and SIZING_SZYBKIE:
                    zapelnione_h = k_fill - int(z.get("swieca_idx", k_fill))
                    if 0 < zapelnione_h <= SIZING_SZYBKIE_H:
                        size_mult = SIZING_SZYBKIE_MULT
                if size_mult == 1.0 and SIZING_RECOVERY and odbicie:
                    size_mult = SIZING_RECOVERY_MULT
                if z.get("siatka"):
                    size_mult *= SIATKA_SKALA
                del self._zlecenia[symbol]
                self._zapisz()
                logger.info(f"doktryna: WYPELNIONE {symbol} @ {limit:.6f} "
                            f"(dolek {dolek:.6f}, rynek {cena:.6f})"
                            + (f", size_mult {size_mult:.1f}" if (SIZING_RECOVERY or SIZING_MLOTEK or SIZING_SZYBKIE) else ""))
                _dziennik("WYPELNIENIE_LIMITU", symbol, {
                    "limit": limit, "dolek": dolek, "cena_rynkowa": cena,
                    "cena_przy_wystawieniu": z.get("cena_przy_wystawieniu"),
                    "warunkow": z.get("warunkow"),
                    "glebokosc_atr": GLEBOKOSC_ATR,
                    "zylo_h": round((teraz - z["wystawione"]) / 3600, 2),
                    "close_przy_wypelnieniu": float(c[k_fill]), "size_mult": size_mult})
                _licznik("zlecenie_wypelnione", udane=True)
                return StrategyResult(
                    signal=self.create_signal(
                        AKCJA, symbol,
                        reason=f"doktryna: limit {GLEBOKOSC_ATR}ATR wypelniony @ {limit:.6f}",
                        confidence=float(z.get("warunkow", MIN_WARUNKOW)) / 5.0,
                        price=limit,            # <<< CENA LIMITU, nie rynkowa
                        indicators={"limit": limit, "warunkow": z.get("warunkow"),
                                    "rynek_przy_wypelnieniu": cena,
                                    "size_mult": size_mult}),
                    indicators={"limit": limit})
            return StrategyResult(indicators={"oczekuje": limit})

        # 2) nie mamy zlecenia — czy wystawic nowe?
        if kwargs.get("in_position"):
            return StrategyResult()
        if len(self._zlecenia) >= MAX_OCZEKUJACYCH:
            return StrategyResult()         # bezpiecznik, nie regula
        # licznik nowych zlecen w BIEZACEJ godzinie. Silnik wola analyze() w
        # kolejnosci malejacej oceny, wiec pierwsze trafiaja najlepiej ocenione
        # symbole — to odpowiednik "top N na godzine" z pomiaru.
        # BLAD ZLAPANY NA PROBIE (29.09): licznik byl kluczowany SUROWYM znacznikiem
        # ostatniej swiecy, a ten rozni sie miedzy monetami — czesc ma swieza swiece,
        # czesc zalega. Kazda zmiana zerowala licznik i limit przeciekal: przy progu 3
        # wystawialo 5. Teraz kubelek GODZINOWY, wspolny dla wszystkich symboli.
        godz = float(ts_all[-1] // GODZINA_MS)   # ts_all zawsze w ms (_na_ms)
        if godz != self._godzina:
            self._godzina = godz
            self._nowych = 0
        if self._nowych >= NOWYCH_NA_GODZ:
            if SIATKA:
                return self._siatka(symbol, c, h, l, ts_all, cena, teraz, z_siatka)
            return StrategyResult()
        try:
            W = self._warunki(c, h, l, v)
        except Exception as e:
            logger.debug(f"doktryna analyze {symbol}: {e}")
            return StrategyResult()
        n, ok = self._przechodzi(W)
        if not ok:
            if SIATKA:
                return self._siatka(symbol, c, h, l, ts_all, cena, teraz, z_siatka)
            return StrategyResult()
        atr = self._atr(h, l)
        if atr <= 0:
            return StrategyResult()
        if not self._atr_ok(atr / cena * 100, float(ts_all[-1] // GODZINA_MS)):
            if SIATKA:
                return self._siatka(symbol, c, h, l, ts_all, cena, teraz, z_siatka)
            return StrategyResult(indicators={"odrzut": "ATR ponizej progu przekrojowego"})
        limit, _limit2 = self._limity(cena, atr)
        if limit <= 0:
            return StrategyResult()
        if z_siatka:
            _dziennik("SIATKA_SKASOWANA_PRZEZ_SYGNAL", symbol, {
                "limit_siatki": float(z_siatka["limit"]), "nowy_limit": limit,
                "zylo_h": round((teraz - z_siatka["wystawione"]) / 3600, 2)})
            logger.info(f"doktryna: SIATKA {symbol} skasowana — sygnal zastepuje zlecenie")
        self._zlecenia[symbol] = {"limit": limit, "wystawione": teraz, "warunkow": n,
                                  "cena_przy_wystawieniu": cena,
                                  "swieca": float(ts_all[-1]),   # granica dla wypelnien
                                  "swieca_idx": len(ts_all) - 1}  # indeks swiecy wystawienia (sizing szybkie)
        if _limit2 is not None:
            self._zlecenia[symbol]["limit2"] = _limit2
        self._nowych += 1
        self._zapisz()
        _dziennik("ZLOZENIE", symbol, {
            # ZNACZNIK SWIECY, ktorej uzyl SILNIK. Replay znalazl 08.10 rozjazd
            # ~0,6% miedzy limitem silnika a limitem z zamknietych swiec
            # magazynu. Hipoteza: silnik liczy rozstep na swiecy jeszcze
            # NIEZAMKNIETEJ z /dev/shm. Zapisanie znacznika rozstrzyga to na
            # PRAWDZIWYCH danych — bez wpuszczania przyszlosci do backtestu,
            # co byloby lekarstwem gorszym od choroby.
            "swieca_silnika": float(ts_all[-1]),
            "limit": limit, "cena": cena, "atr": atr,
            "atr_pct": (atr / cena * 100) if cena else None,
            "warunkow": n, "glebokosc_atr": GLEBOKOSC_ATR,
            "oczekujacych_po": len(self._zlecenia),
            "nowych_w_tej_godzinie": self._nowych})
        _licznik("zlecenie_zlozone", udane=True)
        logger.info(f"doktryna: WYSTAWIONE {symbol} limit {limit:.6f} "
                    f"({(f"{GLEB_PROC:.0%}" if GLEB_PROC > 0 else f"{GLEBOKOSC_ATR}ATR")} pod {cena:.6f}), warunkow {n}/5: "
                    f"{[k for k, val in W.items() if val]}")
        return StrategyResult(indicators={"wystawione": limit, "warunkow": n})

    def _wypelnienie_drabiny(self, symbol, z, limit, dolek, l, po, cena, teraz) -> StrategyResult:
        """Noga 1 wypelniona. Jesli cena w tych samych swiecach przebila tez limit nogi 2,
        obie nogi wchodza naraz (srednia cena wazona monetami). Inaczej noga 2 zostaje
        jako zlecenie-dokladka do konca waznosci zlecenia (ten sam `wystawione`)."""
        limit2 = z.get("limit2")
        obie = limit2 is not None and float(l[po].min()) <= float(limit2)
        if obie:
            mult = 1.0 + DRABINA_MULT
            # 1 czesc USDT po limit + MULT czesci po limit2 -> cena srednia z monet
            cena_wej = mult / (1.0 / limit + DRABINA_MULT / float(limit2))
            del self._zlecenia[symbol]
        else:
            mult, cena_wej = 1.0, limit
        if z.get("siatka"):
            mult *= SIATKA_SKALA
        if not obie:
            if limit2 is not None:
                self._zlecenia[symbol] = dict(z, noga2=True, limit1=limit, limit=float(limit2))
            else:
                del self._zlecenia[symbol]
        self._zapisz()
        logger.info(f"doktryna: WYPELNIONE {symbol} @ {cena_wej:.6f} (noga 1 {limit:.6f}"
                    + (f" + noga 2 {float(limit2):.6f} naraz" if obie else
                       (f", dokladka czeka na {float(limit2):.6f}" if limit2 is not None else "")) + ")")
        _dziennik("WYPELNIENIE_LIMITU", symbol, {
            "limit": limit, "limit2": limit2, "obie_nogi": obie, "cena_wejscia": cena_wej,
            "dolek": dolek, "cena_rynkowa": cena,
            "cena_przy_wystawieniu": z.get("cena_przy_wystawieniu"), "warunkow": z.get("warunkow"),
            "glebokosc_atr": GLEBOKOSC_ATR, "drabina_gleb": DRABINA_GLEB,
            "zylo_h": round((teraz - z["wystawione"]) / 3600, 2), "size_mult": mult,
            "siatka": bool(z.get("siatka"))})
        _licznik("zlecenie_wypelnione", udane=True)
        return StrategyResult(
            signal=self.create_signal(
                AKCJA, symbol,
                reason=("doktryna[siatka]" if z.get("siatka") else "doktryna")
                       + (f": drabina {GLEBOKOSC_ATR}+{DRABINA_GLEB}ATR obie nogi @ {cena_wej:.6f}" if obie
                          else f": limit {GLEBOKOSC_ATR}ATR wypelniony @ {limit:.6f}"),
                confidence=float(z.get("warunkow", MIN_WARUNKOW)) / 5.0,
                price=cena_wej,
                indicators={"limit": limit, "limit2": limit2, "warunkow": z.get("warunkow"),
                            "rynek_przy_wypelnieniu": cena, "size_mult": mult}),
            indicators={"limit": limit})

    def _dokladka(self, symbol, z, l, ts_all, cena, teraz, in_position) -> StrategyResult:
        """Noga 2 czeka. Bez otwartej pozycji (noga 1 odrzucona przez ryzyko albo juz
        zamknieta) dokladka traci sens. Wypelnienie: swieca PO swiecy wystawienia z dolkiem
        <= limit2 (noga 1 lezy wyzej, wiec cena i tak musiala ja minac)."""
        limit2 = float(z["limit"])
        if not in_position:
            del self._zlecenia[symbol]
            self._zapisz()
            _dziennik("DOKLADKA_BEZ_POZYCJI", symbol, {"limit2": limit2})
            return StrategyResult()
        po = ts_all > float(z["swieca"])
        if not po.any() or float(l[po].min()) > limit2:
            return StrategyResult(indicators={"oczekuje_dokladka": limit2})
        del self._zlecenia[symbol]
        self._zapisz()
        mult = DRABINA_MULT * (SIATKA_SKALA if z.get("siatka") else 1.0)
        logger.info(f"doktryna: DOKLADKA {symbol} @ {limit2:.6f} x{mult:.1f} (rynek {cena:.6f})")
        _dziennik("WYPELNIENIE_DOKLADKI", symbol, {
            "limit2": limit2, "limit1": z.get("limit1"), "dolek": float(l[po].min()),
            "cena_rynkowa": cena, "zylo_h": round((teraz - z["wystawione"]) / 3600, 2),
            "size_mult": mult, "siatka": bool(z.get("siatka"))})
        _licznik("dokladka_wypelniona", udane=True)
        return StrategyResult(
            signal=self.create_signal(
                AKCJA, symbol, reason=("doktryna[siatka]" if z.get("siatka") else "doktryna")
                                      + f": dokladka {DRABINA_GLEB}ATR @ {limit2:.6f}",
                confidence=float(z.get("warunkow", MIN_WARUNKOW)) / 5.0, price=limit2,
                indicators={"dokladka": True, "limit2": limit2, "size_mult": mult}),
            indicators={"limit2": limit2})

    def get_parameters(self) -> Dict[str, Any]:
        return {"glebokosc_atr": GLEBOKOSC_ATR, "min_warunkow": MIN_WARUNKOW,
                "wstegi_obowiazkowe": WSTEGI_OBOW, "zmiecenie_obowiazkowe": ZMIEC_OBOW, "prog_atr_pct": PROG_ATR_PCT,
                "kapitalacja_z": KAPITULACJA_Z,
                "sizing_recovery": SIZING_RECOVERY, "sizing_recovery_mult": SIZING_RECOVERY_MULT,
                "sizing_mlotek": SIZING_MLOTEK, "sizing_mlotek_mult": SIZING_MLOTEK_MULT, "sizing_mlotek_prg": SIZING_MLOTEK_PRG,
                "sizing_szybkie": SIZING_SZYBKIE, "sizing_szybkie_mult": SIZING_SZYBKIE_MULT, "sizing_szybkie_h": SIZING_SZYBKIE_H,
                "atr_odniesienie_n": 0 if self._atr_odn is None else len(self._atr_odn),
                "drabina_gleb": DRABINA_GLEB if DRABINA else 0, "drabina_mult": DRABINA_MULT,
                "siatka": SIATKA, "siatka_ranga": SIATKA_RANGA, "siatka_skala": SIATKA_SKALA, "glebokosc_proc": GLEB_PROC,
                "nowych_na_godz": NOWYCH_NA_GODZ, "max_oczekujacych": MAX_OCZEKUJACYCH,
                "waznosc_h": WAZNOSC_H, "oczekujacych_teraz": len(self._zlecenia),
                "nowych_w_tej_godzinie": self._nowych}

    def set_parameters(self, params: Dict[str, Any]):
        logger.warning("doktryna_atr: parametry sa zamrozone (test do przodu) — "
                       "zmiana wylacznie przez zmienne srodowiskowe")


from .registry import register_strategy

register_strategy("doktryna_atr", DoktrynaATRStrategy)
