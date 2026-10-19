# ===========================================
# HAI_EPV Engine ver.10 Final — core/risk.py
# Created by Hauzer | Coded & produced by Claude Sonnet 5
# ===========================================
# Funkcje: RiskManager (limity dzienne/pozycji, record_trade, cooldown po
# stratach), RiskResult. PnL = (exit-entry)*size_coins, leverage juz
# wliczony w size_coins (nie mnozymy ponownie).
# ===========================================
import logging
import os
from typing import Dict, List, Set, Tuple
from dataclasses import dataclass, field
from datetime import datetime, timezone, timedelta

from .config import config
from .state import state

# ── TRWALOSC STANU RYZYKA (2026-08-29) ──────────────────────────────────────
# Do dzis caly stan ryzyka zyl WYLACZNIE w pamieci procesu. Kazdy restart
# instancji zerowal:
#   _consecutive_losses  -> rozmiar pozycji wracal do pelnych 25 niezaleznie
#                           od tego, ile strat bylo przed restartem
#   _symbol_cooldown     -> blokada 120 min po SL znikala
#   _daily_pnl           -> dzienny limit -50 USDT liczyl od nowa
#   _pyramid_blocked     -> blokada piramidy po SL znikala
# Zmierzone: instancje restartowano 36 razy, a DEV wszedl 3 razy w ciagu 2h
# po stopie na tym samym symbolu (BTC po 48 min, LINK po 108).
# Walidator prowadzi te same liczniki CIAGLE przez cala symulacje — wiec live
# i walidator liczyly co innego, mimo identycznych regul.
# Sizing wg pewnosci. Domyslnie "off" — EPV/DEV zachowuja dotychczasowe
# zachowanie, wlacza sie tylko tam, gdzie ustawiona jest zmienna HAI_CONF_SIZING.
# Stale te same co w backtesterze, dobrane tak, by SREDNIA WAGA = 1.00 przy
# dnie 0.5x (inaczej mierzy sie skale ekspozycji, a nie ksztalt alokacji).
_CONF_SIZING = os.environ.get("HAI_CONF_SIZING", "off")

_STAN_PLIK = "stan_ryzyka.json"


def _sciezka_stanu():
    from pathlib import Path as _P
    try:
        from .config import BASE_DIR
        return _P(BASE_DIR) / "data" / _STAN_PLIK
    except Exception:
        return _P("/root/ProjektHAI/HAI-NT/EPV/data") / _STAN_PLIK

logger = logging.getLogger(__name__)


@dataclass
class RiskResult:
    allowed: bool
    reason: str = ""
    max_positions: int = 5
    current_positions: int = 0
    available_balance: float = 0.0
    risk_per_trade: float = 0.0


SL_COOLDOWN_MINUTES = 120  # blokada symbolu po SL

# Doktryna sekwencyjności:
#   SL bez piramidy → x0.1 (mocna redukcja — sygnał nie był potwierdzony)
#   SL z piramidą   → x0.5 (łagodniejsza — cena potwierdziła, potem zawróciła)
#   Pierwszy zysk   → reset do x1.0, odblokowanie piramidy
SIZE_SCALE_BY_LOSSES = {0: 1.0, 1: 0.10}  # 0 strat → 100%, 1+ strat → 10%
PYRAMID_SL_SCALE     = 0.50               # po SL z piramidą: 50% zamiast 10%


class RiskManager:

    def __init__(self):
        self.max_positions: int        = config.trading.max_positions
        self.max_leverage: int         = config.trading.leverage
        self.order_size_usdt: float    = config.trading.order_size_usdt
        self.max_daily_loss: float     = float(os.environ.get("HAI_MAX_DAILY_LOSS", "50") or 50)
        self.max_total_exposure: float = config.trading.max_total_exposure
        self._daily_pnl: float         = 0.0
        self._daily_trades: int        = 0
        self._last_reset_day: str      = ""
        self._consecutive_losses: int  = 0
        self._symbol_cooldown: Dict[str, datetime] = {}  # symbol → unblock_at
        self._pyramided_positions: Set[str] = set()      # symbole z aktywną piramidą
        self._pyramid_blocked: bool = False              # blok piramidy po pyramid SL
        self._wczytaj_stan()

    # ── trwalosc stanu (2026-08-29) ─────────────────────────────────────
    def _wczytaj_stan(self):
        """Odtworz stan ryzyka po restarcie. Brak pliku = czysty start."""
        import json
        p = _sciezka_stanu()
        if not p.exists():
            return
        try:
            d = json.loads(p.read_text())
        except Exception as e:
            logger.warning(f"stan ryzyka nieczytelny ({e}) — start od zera")
            return
        self._daily_pnl = float(d.get("daily_pnl", 0.0))
        self._daily_trades = int(d.get("daily_trades", 0))
        self._last_reset_day = str(d.get("last_reset_day", ""))
        self._consecutive_losses = int(d.get("consecutive_losses", 0))
        self._pyramid_blocked = bool(d.get("pyramid_blocked", False))
        self._pyramided_positions = set(d.get("pyramided_positions", []))
        cd = {}
        for sym, iso in (d.get("symbol_cooldown") or {}).items():
            try:
                t = datetime.fromisoformat(iso)
                if t > datetime.now(timezone.utc):
                    cd[sym] = t          # przeterminowane pomijamy
            except Exception:
                continue
        self._symbol_cooldown = cd
        logger.info(f"stan ryzyka odtworzony: strat pod rzad={self._consecutive_losses}, "
                    f"dzienny PnL={self._daily_pnl:.2f}, cooldown na {len(cd)} symbolach")

    def _zapisz_stan(self):
        """Zapis po KAZDEJ zmianie stanu — plik jest maly, koszt pomijalny
        wobec ryzyka utraty licznika strat sterujacego rozmiarem pozycji."""
        import json
        p = _sciezka_stanu()
        try:
            p.parent.mkdir(parents=True, exist_ok=True)
            tmp = p.with_suffix(".tmp")
            tmp.write_text(json.dumps({
                "daily_pnl": round(self._daily_pnl, 4),
                "daily_trades": self._daily_trades,
                "last_reset_day": self._last_reset_day,
                "consecutive_losses": self._consecutive_losses,
                "pyramid_blocked": self._pyramid_blocked,
                "pyramided_positions": sorted(self._pyramided_positions),
                "symbol_cooldown": {k: v.isoformat() for k, v in self._symbol_cooldown.items()},
                "zapisano": datetime.now(timezone.utc).isoformat(),
            }, indent=1))
            tmp.replace(p)               # atomowo — restart w trakcie zapisu nie psuje pliku
        except Exception as e:
            logger.warning(f"nie zapisano stanu ryzyka: {e}")

    # — Wejście ——————————————————————————————————————————————

    def check_entry(self, symbol: str, signal_type: str,
                    price: float, mode: str = None) -> RiskResult:
        mode           = mode or config.effective_mode
        # ZAKLESZCZENIE NAPRAWIONE 2026-10-01. Reset dobowy stal NIZEJ, ZA bramka
        # strat pod rzad, wiec nigdy sie do niego nie docieralo: przy licznik >= progu
        # funkcja wychodzila wczesniej. Fix z 30.08 dodal zerowanie w _maybe_reset_daily,
        # ale umiescil je za bramka, ktora mial otwierac. Drugie wywolanie jest
        # w record_trade(), a ta odpala sie dopiero przy ZAMKNIECIU transakcji —
        # ktorej nie da sie otworzyc, bo blokada trwa. Wyjscie istnialo i bylo
        # za zamknietymi drzwiami.
        # LIV stanal tak 24.09 z licznikiem 5/5 i nie otworzyl nic przez TYDZIEN,
        # mimo ze silnik chodzil i modele dawaly glosy 0,86-0,87.
        # EPV i DEV byly na 3/5, czyli dwie straty od tego samego.
        # Reset MUSI byc pierwsza rzecza w funkcji, przed KAZDA bramka.
        self._maybe_reset_daily()
        if mode == "live" and self.is_circuit_breaker_active(mode):
            return RiskResult(allowed=False, reason="Circuit breaker active")
        if self.get_consecutive_losses() >= config.MAX_CONSECUTIVE_LOSSES:
            return RiskResult(allowed=False, reason="Max consecutive losses")
        if self.is_symbol_in_cooldown(symbol):
            until = self._symbol_cooldown.get(symbol)
            remaining = int((until - datetime.now(timezone.utc)).total_seconds() / 60) if until else 0
            return RiskResult(allowed=False, reason=f"SL cooldown {symbol}: jeszcze {remaining} min")
        open_positions = state.get_open_positions(mode)
        current_count  = len(open_positions)

        if current_count >= self.max_positions:
            return RiskResult(
                allowed=False,
                reason=f"Max pozycji: {current_count}/{self.max_positions}",
                max_positions=self.max_positions,
                current_positions=current_count,
            )

        if any(p["symbol"] == symbol for p in open_positions):
            return RiskResult(
                allowed=False,
                reason=f"Pozycja na {symbol} juz otwarta",
                current_positions=current_count,
            )

        balance = state.get_balance(mode)
        if balance < self.order_size_usdt:
            return RiskResult(
                allowed=False,
                reason=f"Za maly balans: {balance:.2f} < {self.order_size_usdt}",
                available_balance=balance,
                current_positions=current_count,
            )

        # (reset dobowy wykonany na poczatku funkcji — patrz komentarz tam)
        if self._daily_pnl <= -self.max_daily_loss:
            return RiskResult(
                allowed=False,
                reason=f"Dzienny limit strat: {self._daily_pnl:.2f} USD",
                current_positions=current_count,
            )

        total_exposure = sum(p.get("size_usdt", 0) for p in open_positions)
        if total_exposure + self.order_size_usdt > self.max_total_exposure:
            return RiskResult(
                allowed=False,
                reason=f"Max ekspozycja: {total_exposure:.2f} + {self.order_size_usdt} > {self.max_total_exposure}",
                current_positions=current_count,
            )

        return RiskResult(
            allowed=True,
            reason="OK",
            max_positions=self.max_positions,
            current_positions=current_count,
            available_balance=balance,
            risk_per_trade=self.order_size_usdt,
        )

    # ?? Wyjscie ????????????????????????????????????????????????

    def check_exit(self, symbol: str, mode: str = None) -> RiskResult:
        mode = mode or config.effective_mode
        if any(p["symbol"] == symbol for p in state.get_open_positions(mode)):
            return RiskResult(allowed=True, reason="OK")
        return RiskResult(allowed=False, reason=f"Brak pozycji dla {symbol}")

    # ?? Kalkulacje ?????????????????????????????????????????????

    def calculate_position_size(self, price: float,
                                leverage: int = None,
                                confidence: float = None,
                                min_confidence: float = None) -> Tuple[float, float]:
        """
        size_coins = (size_usdt * leverage) / price
        Leverage jest wbudowany w size_coins.
        PnL = (exit - entry) * size_coins — bez dodatkowego mnożenia.
        Rozmiar redukowany po kolejnych stratach (SIZE_SCALE_BY_LOSSES).
        """
        leverage  = leverage or self.max_leverage
        losses    = self.get_consecutive_losses()
        if os.environ.get("HAI_BEZ_SKALI_STRAT", "") == "1":
            scale = 1.0
        elif losses > 0 and self._pyramid_blocked:
            scale = PYRAMID_SL_SCALE  # x0.5 po pyramid SL (potwierdzony setup który zawrócił)
            logger.info(f"Sekwencja [PYRAMID SL]: {losses} strat → x{scale:.1f} | size_usdt={round(self.order_size_usdt * scale, 2)}")
        else:
            scale = SIZE_SCALE_BY_LOSSES.get(losses, SIZE_SCALE_BY_LOSSES[max(SIZE_SCALE_BY_LOSSES)])
            if scale < 1.0:
                logger.info(f"Sekwencja: {losses} strat → x{scale:.1f} | size_usdt={round(self.order_size_usdt * scale, 2)} (doktryna x0.1)")
        if _CONF_SIZING != "off" and confidence is not None and min_confidence is not None:
            _m = max(0.0, min(1.0, (confidence - min_confidence)
                              / max(1e-6, 1.0 - min_confidence)))
            _mn = (min(0.5 + 3.4536 * _m ** 2, 3.0) if _CONF_SIZING == "kwadrat"
                   else min(0.5 + 1.6549 * _m, 3.0))
            logger.info(f"Sizing wg pewnosci [{_CONF_SIZING}]: conf={confidence:.3f} "
                        f"margines={_m:.3f} -> x{_mn:.3f}")
            scale *= _mn
        size_usdt  = round(self.order_size_usdt * scale, 2)
        size_coins = (size_usdt * leverage) / price if price > 0 else 0.0
        return round(size_coins, 8), size_usdt

    def calculate_pnl(self, entry_price: float, exit_price: float,
                      size_coins: float, size_usdt: float = None,
                      leverage: float = None) -> Tuple[float, float]:
        """PnL pozycji. Uwaga: size_coins zawiera juz dzwignie.

        2026-10-01: ta funkcja liczyla wynik BRUTTO i nie odejmowala kosztow,
        a jednoczesnie nie byla przez nic wolana. Martwy kod zwracajacy zawyzony
        wynik to mina — ktokolwiek by go uzyl, dostalby liczbe niezgodna
        z `state.close_position`, ktore koszty nalicza. Teraz odejmuje te same
        koszty i od tej samej podstawy: WARTOSC POZYCJI (depozyt x dzwignia),
        bo prowizja na gieldzie idzie od pozycji, nie od depozytu.
        Gdy nie podano size_usdt/leverage, zwraca brutto i mowi o tym w nazwie.
        """
        pnl     = (exit_price - entry_price) * size_coins
        pnl_pct = ((exit_price - entry_price) / entry_price) * 100 if entry_price > 0 else 0.0
        if size_usdt is not None:
            nominal = float(size_usdt) * float(leverage or 1.0)
            koszt = nominal * (config.trading.fee_taker * 2
                               + config.trading.slippage_entry
                               + config.trading.slippage_exit)
            pnl -= koszt
        return round(pnl, 2), round(pnl_pct, 2)

    # ?? Dzienne statystyki ?????????????????????????????????????

    def record_trade(self, pnl: float):
        self._maybe_reset_daily()
        self._daily_pnl    += pnl
        self._daily_trades += 1
        # BUG FIX 2026-08-05: licznik kolejnych strat resetuje sie przy KAZDYM
        # ZYSKOWNYM zamknieciu (pnl>=0), nie tylko TP150. Wczesniej sizing po jednym
        # SL wpadal w x0.1 (SIZE_SCALE_BY_LOSSES[1]) i NIGDY nie wracal do pelnego
        # rozmiaru przy normalnych zyskach (TRAIL/partial) — bo reset byl tylko w
        # ponim tp150 (engine.py:270). Efekt: EPV gracy 2.5 USDT nawet po kilku
        # wygranych zrzandach, bo zadne z nich nie zdejmowalo x0.1.
        if pnl >= 0:
            self.reset_consecutive_losses()
        logger.debug(f"Trade zapisany | PnL: {pnl:.2f} | Dzienny: {self._daily_pnl:.2f} | consecutive_losses={self._consecutive_losses}")
        self._zapisz_stan()   # trwalosc po restarcie (2026-08-29)

    def _maybe_reset_daily(self):
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        if today != self._last_reset_day:
            self._daily_pnl      = 0.0
            self._daily_trades   = 0
            # FIX 2026-08-30: consecutive_losses NIE bylo tu zerowane. Licznik
            # zerowala wylacznie wygrana transakcja (record_trade), a przy
            # >= MAX_CONSECUTIVE_LOSSES check_entry nie przepuszcza zadnego
            # wejscia — wiec wygranej nie da sie juz zawrzec. Zakleszczenie.
            # Do 2026-08-2x maskowal je brak trwalosci stanu: restart czyscil
            # licznik. Po dodaniu stan_ryzyka.json blokada stala sie wieczna.
            # DEV stanal tak 30.08 o 13:44 z licznikiem 7 przy progu 5.
            # Blokada ma byc przerwa na dobe, nie wyrokiem dozywotnim.
            porzucone = self._consecutive_losses
            self._consecutive_losses = 0
            self._last_reset_day = today
            logger.info(f"Reset dzienny statystyk | {today} | "
                        f"strat pod rzad wyzerowane (bylo {porzucone})")
            # 2026-10-01: zapis stanu OD RAZU. Bez tego reset zyl tylko w pamieci
            # procesu, a plik na dysku dalej trzymal licznik na progu — przy
            # restarcie blokada wracala i trzeba bylo czekac na kolejny obieg.
            self._zapisz_stan()

    def get_daily_stats(self) -> Dict:
        self._maybe_reset_daily()
        return {
            "daily_pnl":      round(self._daily_pnl, 2),
            "daily_trades":   self._daily_trades,
            "open_positions": len(state.get_open_positions()),
            "max_positions":  self.max_positions,
            "order_size":     self.order_size_usdt,
            "max_daily_loss": self.max_daily_loss,
        }

    # — Cooldown per symbol po SL ————————————————————————————

    def record_sl(self, symbol: str, minutes: int = SL_COOLDOWN_MINUTES):
        """Rejestruje SL hit: wpisuje stratę + blokuje symbol + ustawia pyramid_blocked jeśli była piramida."""
        had_pyramid = symbol in self._pyramided_positions
        self._pyramided_positions.discard(symbol)
        if had_pyramid:
            self._pyramid_blocked = True
            logger.info(f"SL z piramidą: {symbol} → pyramid_blocked=True, next_scale=x{PYRAMID_SL_SCALE}")
        self.record_consecutive_loss()
        self._symbol_cooldown[symbol] = datetime.now(timezone.utc) + timedelta(minutes=minutes)
        logger.info(f"SL cooldown: {symbol} zablokowany na {minutes} min | "
                    f"consecutive_losses={self.get_consecutive_losses()} | pyramid_was={had_pyramid}")
        self._zapisz_stan()   # trwalosc po restarcie (2026-08-29)

    def is_symbol_in_cooldown(self, symbol: str) -> bool:
        until = self._symbol_cooldown.get(symbol)
        if until is None:
            return False
        if datetime.now(timezone.utc) >= until:
            self._symbol_cooldown.pop(symbol, None)
            return False
        return True

    def get_cooldown_status(self) -> Dict[str, str]:
        now = datetime.now(timezone.utc)
        return {
            sym: f"{int((until - now).total_seconds() / 60)} min"
            for sym, until in list(self._symbol_cooldown.items())
            if until > now
        }

    def update_settings(self, settings: Dict):
        allowed = ["max_positions", "max_leverage", "order_size_usdt",
                   "max_daily_loss", "max_total_exposure"]
        for k in allowed:
            if k in settings:
                setattr(self, k, settings[k])
                logger.info(f"Risk setting: {k} = {settings[k]}")



    def is_circuit_breaker_active(self, mode: str = "paper") -> bool:
        if mode == "paper": return False
        balance = state.get_balance(mode)
        if balance <= 0: return True
        drawdown_pct = (1 - balance / 1000.0) * 100
        return drawdown_pct >= config.MAX_DRAWDOWN_PCT

    # — Pyramid zarządzanie ————————————————————————————————————

    def record_pyramid_open(self, symbol: str):
        """Rejestruje otwarcie piramidy — potrzebne do śledzenia pyramid SL."""
        self._pyramided_positions.add(symbol)
        self._zapisz_stan()   # trwalosc po restarcie (2026-08-29)

    def clear_pyramid(self, symbol: str):
        """Czyści piramidę przy zamknięciu pozycji (TP lub ręcznie)."""
        self._pyramided_positions.discard(symbol)

    def is_pyramid_active(self, symbol: str) -> bool:
        return symbol in self._pyramided_positions

    def is_pyramid_blocked(self) -> bool:
        """Czy piramida jest zablokowana (po SL z piramidą)?"""
        return self._pyramid_blocked

    # — Straty sekwencyjne ————————————————————————————————————

    def record_consecutive_loss(self):
        self._consecutive_losses += 1
        self._zapisz_stan()   # trwalosc po restarcie (2026-08-29)

    def reset_consecutive_losses(self):
        self._consecutive_losses = 0
        self._pyramid_blocked = False  # odblokuj piramidę po pierwszym zysku
        self._zapisz_stan()   # wolane takze z engine.py, nie tylko z record_trade

    def get_consecutive_losses(self) -> int:
        return self._consecutive_losses
risk = RiskManager()
