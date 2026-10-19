# ===========================================
# HAI_EPV Engine ver.10 Final — core/state.py
# Created by Hauzer | Coded & produced by Claude Sonnet 5
# ===========================================
# Funkcje: open_position()/close_position() (PnL side-aware LONG/SHORT,
# snapshot cech przy openie), get_open_positions(), add_log()/get_logs()
# (system/trading/ai kategorie), zarzadzanie saldem/DB session.
# ===========================================

import json
import logging
import os
from datetime import datetime, timezone
from typing import Dict, List, Optional, Any
from sqlalchemy.orm import Session

from .database import (
    get_session, init_db, Position,
    SystemLog, TradingLog, AILog
)
from .config import config

logger = logging.getLogger(__name__)


def _ledger(action: str, pos) -> None:
    """Append-only zapis do centralnego ledgera trade'ow (audyt 2026-08-01).
    Import lokalny + pelny try/except: awaria ledgera NIGDY nie moze
    przerwac tradingu. record_* sam w sobie tez nie rzuca."""
    try:
        from . import trade_ledger
        from .config import INSTANCE
        if action == "open":
            trade_ledger.record_open(INSTANCE, pos)
        elif action == "closed":
            trade_ledger.record_closed(INSTANCE, pos)
    except Exception as e:
        logger.warning(f"ledger hook ({action}) pominiety: {e}")


class StateManager:
    """Centralny zarzadca stanu ProjektHAI"""

    def __init__(self):
        init_db()
        self._session: Optional[Session] = None

    @property
    def session(self) -> Session:
        if self._session is None:
            self._session = get_session()
        return self._session

    def _exec(self, func, *args, **kwargs):
        """Bezpieczne wykonanie operacji na bazie z zamknieciem sesji"""
        try:
            result = func(*args, **kwargs)
            self.session.commit()
            return result
        except Exception as e:
            self.session.rollback()
            logger.error(f"DB error: {e}")
            raise
        finally:
            self.close()

    def close(self):
        if self._session:
            self._session.close()
            self._session = None

    # ============================================
    # POZYCJE
    # ============================================

    def open_position(
        self, symbol: str, side: str, entry_price: float,
        size_coins: float, size_usdt: float, leverage: int = None,
        strategy: str = "manual", reason: str = None,
        mode: str = None,
        features_dict: Optional[Dict[str, float]] = None,
        tp_price: float = None, sl_price: float = None,
        confidence: float = None, max_vote: float = None,
    ) -> int:
        """Otworz pozycje + zapisz snapshot features (jesli podany).

        Args:
            features_dict: 16-elementowy dict z core.features.build_features_live().
                          Bedzie zapisany jako JSON do Position.features_json.
                          Pozwala na deterministyczny retrening modeli.
        """
        # 2026-10-09: dzwignia z KONFIGURACJI, nie wpisana na sztywno.
        # Bylo `leverage: int = 5`, a engine.py nie przekazywal jej wcale.
        # Skutek: pozycja byla WIELKOSCI jak przy dzwigni 1 (risk.py czyta
        # config), ale do bazy wpadala etykieta 5 — a close_position liczy
        # koszt jako rozmiar x etykieta. Koszt 5x ZAWYZONY: 0,275 USDT zamiast
        # 0,055 na pozycji 25 USDT (1,10% zamiast 0,22%) przy przewadze 2,13%.
        # Zjadalo 41% zysku doktryny na papierze.
        if leverage is None:
            try:
                leverage = int(config.trading.leverage)
            except Exception:
                leverage = 1
                logger.warning("open_position: brak dzwigni w konfiguracji — biore 1")
        mode = mode or config.effective_mode
        features_json = None
        if features_dict:
            try:
                features_json = json.dumps(features_dict, sort_keys=True)
            except Exception as e:
                logger.warning(f"open_position: nie udalo sie zserializowac features: {e}")

        pos = Position(
            symbol=symbol, side=side, mode=mode,
            exchange=config.DEFAULT_EXCHANGE,
            entry_price=entry_price, size_coins=size_coins,
            size_usdt=size_usdt, leverage=leverage,
            status="open", strategy=strategy, reason=reason,
            features_json=features_json,
            confidence=confidence, max_vote=max_vote,
            tp_price=tp_price, sl_price=sl_price,
        )
        self.session.add(pos)
        self.session.commit()
        self.session.refresh(pos)
        _ledger("open", pos)

        # REJESTRATOR LOTU (2026-10-08). To jedyne miejsce, przez ktore przechodzi
        # KAZDA transakcja, wiec tu zapisujemy stan, ktorego za miesiac nie da sie
        # odtworzyc z biezacych danych — przede wszystkim SKROT KONFIGURACJI.
        # Powod: 07.10 pozycja ENA chodzila na innych parametrach niz plik .env,
        # bo .env zmieniono 7 h po jej otwarciu. Bez wersji nie da sie powiedziec,
        # czym transakcja zostala podjeta.
        try:
            from .dziennik import zapisz as _dz
            from .telemetria import licz as _licz
            _dz("WYPELNIENIE", symbol, {
                "strona": side, "cena_wejscia": entry_price,
                "rozmiar_usdt": size_usdt, "rozmiar_coins": size_coins,
                "dzwignia": leverage, "tryb": mode, "strategia": strategy,
                "powod": reason, "tp": tp_price, "sl": sl_price,
                "pewnosc": confidence, "glosy": max_vote,
                "cech_w_zdjeciu": len(features_dict) if features_dict else 0,
                "pozycja_id": pos.id})
            # cicha porazka, ktora kosztowala nas tydzien: wypelnienie BEZ cech
            _licz("zdjecie_cech_przy_wejsciu", udane=bool(features_dict),
                  szczegol=None if features_dict else f"{symbol}: brak cech przy wejsciu")
        except Exception:
            pass

        currency = "USDT" if mode == "live" else "vUSDT"
        self.add_log("trading", "SIGNAL", symbol=symbol,
                     action="OPEN", mode=mode,
                     message=f"OPEN {side} {symbol} @ {entry_price} | Size: {size_usdt} {currency}")

        from .events import bus, Events
        bus.emit(Events.POSITION_OPENED, {
            "symbol": symbol, "side": side, "entry": entry_price,
            "size_usdt": size_usdt, "mode": mode
        })
        return pos.id

    def pyramid_add(self, symbol: str, add_size_coins: float, add_size_usdt: float,
                    current_price: float, mode: str = None) -> bool:
        """Dokłada do istniejącej pozycji (pyramid). Aktualizuje avg entry i rozmiar."""
        mode = mode or config.effective_mode
        pos = (
            self.session.query(Position)
            .filter(Position.symbol == symbol)
            .filter(Position.status == "open")
            .filter(Position.mode == mode)
            .first()
        )
        if not pos:
            return False
        total_coins = pos.size_coins + add_size_coins
        avg_entry = (pos.entry_price * pos.size_coins + current_price * add_size_coins) / total_coins
        pos.size_coins = round(total_coins, 8)
        pos.size_usdt = round(pos.size_usdt + add_size_usdt, 2)
        pos.entry_price = round(avg_entry, 8)
        pos.reason = (pos.reason or "") + f" | PYR@{current_price:.4f}"
        self.session.commit()
        _ledger("open", pos)  # refresh snapshotu opens po pyramidzie
        currency = "USDT" if mode == "live" else "vUSDT"
        self.add_log("trading", "SIGNAL", symbol=symbol,
                     action="PYRAMID", mode=mode,
                     message=f"PYRAMID {symbol} +{add_size_usdt:.1f}{currency} @ {current_price} | avg_entry={avg_entry:.6f}")
        from .events import bus, Events
        bus.emit(Events.POSITION_OPENED, {
            "symbol": symbol, "side": pos.side, "entry": current_price,
            "size_usdt": add_size_usdt, "mode": mode, "pyramid": True,
        })
        return True

    def partial_close_position(
        self, symbol: str, exit_price: float, close_fraction: float,
        mode: str = None, reason: str = None
    ) -> Optional[Dict]:
        """Czesciowe zamkniecie pozycji (partial-TP, RAPORT_EDGE.md §12, koncept Hauzera).
        Redukuje size_coins/size_usdt o close_fraction, bankuje PnL tej czesci do
        realized_partial_pnl. Pozycja zostaje 'open' z mniejszym rozmiarem — finalny
        pnl (USDT) doliczy sie w close_position() gdy resztka zostanie zamknieta."""
        mode = mode or config.effective_mode
        pos = (
            self.session.query(Position)
            .filter(Position.symbol == symbol)
            .filter(Position.status == "open")
            .filter(Position.mode == mode)
            .first()
        )
        if not pos:
            return None

        if pos.original_size_usdt is None:
            pos.original_size_usdt = pos.size_usdt

        close_coins = pos.size_coins * close_fraction
        close_usdt = pos.size_usdt * close_fraction

        if pos.side == "SHORT":
            pnl = (pos.entry_price - exit_price) * close_coins
        else:
            pnl = (exit_price - pos.entry_price) * close_coins

        try:
            # NAPRAWA 2026-09-27: koszt od WARTOSCI zamykanej czesci (z dzwignia), nie od depozytu.
            # close_usdt zostaje nietknięte — jest uzywane dalej do zapisu rozmiaru (linie ~214-227).
            _lev = float(pos.leverage) if pos.leverage else 1.0
            _nom = close_usdt * _lev
            fee = _nom * config.trading.fee_taker * 2
            slip = _nom * (config.trading.slippage_entry + config.trading.slippage_exit)
            pnl -= (fee + slip)
        except Exception as e:
            logger.warning(f"partial_close_position: nie policzono kosztow ({e})")

        # ZMIANA 2026-08-27 (na zyczenie uzytkownika): zamknieta czesc staje sie
        # OSOBNYM wierszem zamkniętym, a nie liczba w polu realized_partial_pnl.
        #
        # Powod: przy starym modelu jeden wiersz opisywal dwie rozne transakcje.
        # `pnl` dotyczyl calej pozycji, `size_usdt` juz tylko resztki, wiec kazdy
        # iloraz byl bez sensu — panel pokazywal dla XRP "50.4%" (3.18 / 6.31),
        # podczas gdy realny zwrot z wkladu 25.25 USDT wynosil 12.6%. Zdarzalo sie
        # tez, ze wiersz mial dodatni pnl i ujemny pnl_pct naraz (zysk z czesciowki,
        # strata na resztce) — dwie prawdziwe liczby o dwoch roznych rzeczach.
        #
        # Teraz: kazda noga to wlasny wpis z wlasnym wkladem, wlasnym wynikiem
        # i wlasnym procentem. Saldo = suma pnl pozycji zamknietych, bez wyjatkow.
        _ruch = ((pos.entry_price - exit_price) / pos.entry_price * 100
                 if pos.side == "SHORT"
                 else (exit_price - pos.entry_price) / pos.entry_price * 100)
        noga = Position(
            symbol=pos.symbol, side=pos.side, mode=pos.mode, exchange=pos.exchange,
            entry_price=pos.entry_price, exit_price=exit_price,
            size_coins=round(close_coins, 8), size_usdt=round(close_usdt, 2),
            original_size_usdt=round(close_usdt, 2),
            leverage=pos.leverage, pnl=round(pnl, 2), pnl_pct=round(_ruch, 2),
            status="closed", entry_time=pos.entry_time, exit_time=datetime.utcnow(),
            strategy=pos.strategy, tp_price=pos.tp_price, sl_price=pos.sl_price,
            features_json=pos.features_json, partial_closed=False,
            confidence=pos.confidence, max_vote=pos.max_vote,
            realized_partial_pnl=0.0,
            reason=f"CZESCIOWE {close_fraction*100:.0f}% | {reason or ''}"[:200],
        )
        self.session.add(noga)

        pos.size_coins = round(pos.size_coins - close_coins, 8)
        pos.size_usdt = round(pos.size_usdt - close_usdt, 2)
        # NIE kumulujemy juz w realized_partial_pnl — noga ma wlasny wiersz.
        # Zostawienie tu wartosci policzyloby ja drugi raz: w close_position
        # (linia z final_pnl) oraz w get_balance dla pozycji otwartych.
        pos.realized_partial_pnl = 0.0
        pos.original_size_usdt = round(pos.size_usdt, 2)   # wklad RESZTKI, nie calosci
        pos.partial_closed = True
        if pos.peak_price is None:
            pos.peak_price = exit_price
        self.session.commit()
        _ledger("open", pos)  # refresh snapshotu resztki pozycji (rozmiar sie zmienil)

        currency = "USDT" if mode == "live" else "vUSDT"
        self.add_log("trading", "SIGNAL", symbol=symbol,
                     action="PARTIAL_CLOSE", mode=mode, pnl=round(pnl, 2),
                     message=f"PARTIAL_CLOSE {symbol} @ {exit_price} | {close_fraction*100:.0f}% | "
                             f"PnL: {pnl:.2f} {currency} | reszta: {pos.size_usdt:.1f}{currency} | {reason or ''}")

        from .events import bus, Events
        bus.emit(Events.POSITION_CLOSED, {
            "symbol": symbol, "pnl": round(pnl, 2), "mode": mode, "partial": True,
        })
        return {"symbol": symbol, "exit": exit_price, "pnl": round(pnl, 2),
                "close_fraction": close_fraction, "remaining_coins": pos.size_coins,
                "remaining_usdt": pos.size_usdt}

    def close_position(
        self, symbol: str, exit_price: float,
        mode: str = None, reason: str = None
    ) -> Optional[Dict]:
        mode = mode or config.effective_mode
        pos = (
            self.session.query(Position)
            .filter(Position.symbol == symbol)
            .filter(Position.status == "open")
            .filter(Position.mode == mode)
            .first()
        )
        if not pos:
            return None

        # FIX v5: poprawny PnL z obsluga SHORT + bez podwojnego leverage
        # size_coins juz zawiera leverage (risk.py)
        if pos.side == "SHORT":
            pnl = (pos.entry_price - exit_price) * pos.size_coins
            pnl_pct = ((pos.entry_price - exit_price) / pos.entry_price) * 100
        else:  # LONG
            pnl = (exit_price - pos.entry_price) * pos.size_coins
            pnl_pct = ((exit_price - pos.entry_price) / pos.entry_price) * 100

        # KOSZTY wstawione do pnl pozycji (2026-08-02): fee taker x2 (open+close)
        # + slippage wejscia + slippage wyjscia.
        #
        # NAPRAWA 2026-09-27: notional to WARTOSC POZYCJI, czyli size_usdt * leverage,
        # a nie sam depozyt. size_coins juz zawiera leverage (risk.py:219), wiec pnl jest
        # liczony od pozycji z dzwignia — koszt musi byc od tej samej podstawy.
        # Przy dzwigni 5 stara wersja naliczala 20% rzeczywistego kosztu; na 1620 pozycjach
        # zanizenie wynioslo 447 USDT (bilans -166 zamiast prawdziwego -597).
        # Na realnej gieldzie prowizja idzie od wartosci pozycji, nie od depozytu.
        try:
            _lev = float(pos.leverage) if pos.leverage else 1.0
            if not pos.leverage:
                logger.warning(f"close_position {pos.symbol}: brak leverage — koszt liczony bez dzwigni")
            notional = float(pos.size_usdt) * _lev
            fee = notional * config.trading.fee_taker * 2
            slip = notional * (config.trading.slippage_entry + config.trading.slippage_exit)
            cost = fee + slip
            pnl -= cost
        except Exception as e:
            logger.warning(f"close_position: nie policzono kosztow ({e}) — pnl bez kosztow")

        # 2026-08-04: jesli byl wczesniej partial-close, dolicz zbankowany PnL
        # do finalnego USDT-pnl tej pozycji (pnl_pct zostaje jako czysty % ruchu
        # ceny resztki — nie mieszamy semantyki, bo pnl_pct jest uzywany gdzie
        # indziej jako niezalezna od sizingu miara ruchu ceny, patrz WFV stats).
        final_pnl = pnl + (pos.realized_partial_pnl or 0.0)

        pos.exit_price = exit_price
        pos.pnl = round(final_pnl, 2)
        pos.pnl_pct = round(pnl_pct, 2)
        pos.status = "closed"
        pos.exit_time = datetime.now(timezone.utc)
        pos.reason = reason
        self.session.commit()
        _ledger("closed", pos)

        # REJESTRATOR LOTU, domkniecie (2026-10-08). Dziennik notowal dotad
        # ZLOZENIE, WYPELNIENIE i WYGASNIECIE, ale NIE WYJSCIE — czyli widzielismy,
        # po co weszlismy, a nie widzielismy, z czym wyszlismy i dlaczego. Bez tego
        # nie da sie odpowiedziec "czy ta transakcja wyszla zegarem, czy stopem".
        try:
            from .dziennik import zapisz as _dz
            from .telemetria import licz as _licz
            _dz("ZAMKNIECIE", symbol, {
                "cena_wejscia": pos.entry_price, "cena_wyjscia": exit_price,
                "pnl_usdt": round(final_pnl, 2), "pnl_pct": round(pnl_pct, 2),
                "rozmiar_usdt": pos.size_usdt, "dzwignia": pos.leverage,
                "strategia": pos.strategy, "powod_wyjscia": reason,
                "wejscie": str(pos.entry_time), "wyjscie": str(pos.exit_time),
                "godzin_w_pozycji": (
                    round((pos.exit_time - pos.entry_time).total_seconds() / 3600, 2)
                    if pos.entry_time and pos.exit_time else None),
                "tryb": mode, "pozycja_id": pos.id})
            _licz("zamkniecie_pozycji", udane=True)
        except Exception:
            pass

        currency = "USDT" if mode == "live" else "vUSDT"
        self.add_log("trading", "SIGNAL", symbol=symbol,
                     action="CLOSE", mode=mode, pnl=round(final_pnl, 2),
                     message=f"CLOSE {symbol} @ {exit_price} | PnL: {final_pnl:.2f} {currency} ({pnl_pct:.1f}%)")

        from .events import bus, Events
        bus.emit(Events.POSITION_CLOSED, {
            "symbol": symbol, "pnl": round(final_pnl, 2),
            "pnl_pct": round(pnl_pct, 2), "mode": mode
        })
        return {"symbol": symbol, "entry": pos.entry_price,
                "exit": exit_price, "pnl": round(final_pnl, 2),
                "pnl_pct": round(pnl_pct, 2)}

    def update_position_meta(self, symbol: str, mode: str = None, **fields) -> bool:
        """Aktualizuje pola pomocnicze (trailing_active, peak_price) na otwartej
        pozycji bez jej zamykania. Uzywane przez _tp_sl_monitor (partial-TP +
        trailing, RAPORT_EDGE.md §12). Whitelist pol — zero dowolnego setattr."""
        mode = mode or config.effective_mode
        pos = (
            self.session.query(Position)
            .filter(Position.symbol == symbol)
            .filter(Position.status == "open")
            .filter(Position.mode == mode)
            .first()
        )
        if not pos:
            return False
        allowed = {"trailing_active", "peak_price"}
        for k, v in fields.items():
            if k in allowed:
                setattr(pos, k, v)
        self.session.commit()
        return True

    def close_all_positions(self, current_prices: Dict[str, float],
                            mode: str = None) -> List[Dict]:
        mode = mode or config.effective_mode
        results = []
        for pos in self.get_open_positions(mode):
            symbol = pos["symbol"]
            if symbol in current_prices:
                result = self.close_position(symbol, current_prices[symbol], mode, "close_all")
                if result:
                    results.append(result)
        return results

    def emergency_close_live(self, current_prices: Dict[str, float]):
        results = self.close_all_positions(current_prices, mode="live")
        config.ai.trade_enabled = False
        self.add_log("system", "WARNING", component="emergency",
                     message="Awaryjne zamkniecie LIVE | AI TRADE OFF")
        from .events import bus, Events
        bus.emit(Events.PANIC_MODE, {"reason": "emergency_close_live"})
        return results

    def emergency_full_stop(self, current_prices: Dict[str, float]):
        self.close_all_positions(current_prices, mode="live")
        self.close_all_positions(current_prices, mode="paper")
        config.TRADE_ENABLED = False
        config.AI_ENABLED = False
        config.AI_TRADE_ENABLED = False
        config.AI_LEARN_ENABLED = False
        self.add_log("system", "CRITICAL", component="emergency",
                     message="AWARYJNY STOP | Wszystko OFF")
        from .events import bus, Events
        bus.emit(Events.PANIC_MODE, {"reason": "emergency_full_stop"})
        return {"status": "full_stop"}

    def get_open_positions(self, mode: str = None) -> List[Dict]:
        query = self.session.query(Position).filter(Position.status == "open")
        if mode:
            query = query.filter(Position.mode == mode)
        return [{
            "symbol": p.symbol, "side": p.side, "entry_price": p.entry_price,
            "buy_price": p.entry_price, "open_price": p.entry_price,
            "size_coins": p.size_coins, "size_usdt": p.size_usdt,
            "leverage": p.leverage,
            "entry_time": p.entry_time.isoformat() if p.entry_time else None,
            "strategy": p.strategy, "pnl_pct": p.pnl_pct, "mode": p.mode,
            "tp_price": p.tp_price, "sl_price": p.sl_price,
            "partial_closed": bool(p.partial_closed), "trailing_active": bool(p.trailing_active),
            "peak_price": p.peak_price, "original_size_usdt": p.original_size_usdt,
            # wklad = depozyt faktycznie zaangazowany w TEJ pozycji. Po czesciowym
            # zamknieciu jest to resztka, bo zamknieta noga ma juz wlasny wiersz.
            "wklad_usdt": round(p.original_size_usdt or p.size_usdt or 0.0, 2),
            "notional_usdt": round((p.size_usdt or 0.0) * (p.leverage or 1), 2),
            "reason": p.reason,
        } for p in query.all()]

    def get_closed_pnl(self, limit: int = 20, mode: str = None) -> List[Dict]:
        query = self.session.query(Position).filter(Position.status == "closed")
        if mode:
            query = query.filter(Position.mode == mode)
        query = query.order_by(Position.exit_time.desc()).limit(limit)
        return [{
            "symbol": p.symbol, "side": p.side,
            # cena otwarcia / kupna = entry_price; cena zamknięcia / sprzedaży = exit_price
            "entry": p.entry_price, "exit": p.exit_price,
            "buy_price": p.entry_price, "sell_price": p.exit_price,
            "open_price": p.entry_price, "close_price": p.exit_price,
            # FIX 2026-08-27. Panel liczyl procent jako pnl/size_usdt. Dla pozycji
            # po czesciowym zamknieciu `size_usdt` to RESZTKA, a `pnl` dotyczy
            # calosci — AAVE pokazywalo 65.4% (4.13/6.31) zamiast 16.4% (4.13/25.25).
            # Mianownikiem musi byc pierwotny wklad. Dla wierszy bez czesciowki
            # original_size_usdt bywa NULL i wtedy size_usdt JEST wkladem.
            "size_usdt": p.size_usdt, "size_coins": p.size_coins, "leverage": p.leverage,
            "wklad_usdt": round(p.original_size_usdt or p.size_usdt or 0.0, 2),
            "zwrot_wkladu_pct": round(100 * (p.pnl or 0.0) /
                                      (p.original_size_usdt or p.size_usdt), 2)
                                if (p.original_size_usdt or p.size_usdt) else 0.0,
            "ruch_ceny_pct": p.pnl_pct,
            "notional_usdt": round((p.original_size_usdt or p.size_usdt or 0.0) * (p.leverage or 1), 2),
            "reason": p.reason,
            "powod_krotki": (p.reason or "").split("|")[0].split()[0] if p.reason else "",
            "pnl": p.pnl, "pnl_pct": p.pnl_pct, "mode": p.mode,
            "entry_time": p.entry_time.isoformat() if p.entry_time else None,
            "exit_time": p.exit_time.isoformat() if p.exit_time else None,
        } for p in query.all()]

    # ============================================
    # LOGI
    # ============================================

    def add_log(self, log_type: str, level: str, **kwargs):
        try:
            if log_type == "system":
                log = SystemLog(level=level, component=kwargs.get("component", "core"),
                                message=kwargs.get("message", ""))
            elif log_type == "trading":
                log = TradingLog(level=level, symbol=kwargs.get("symbol"),
                                 action=kwargs.get("action"),
                                 mode=kwargs.get("mode", config.effective_mode),
                                 message=kwargs.get("message", ""),
                                 pnl=kwargs.get("pnl", 0.0))
            elif log_type == "ai":
                # AILog nie ma kolumny 'level' - zeby filtr ERROR dzialal w
                # przekroju przez wszystkie kategorie (TRAINING/WFV/BACKTEST/
                # SCREENING/MODEL_LOAD), prefiksujemy tresc centralnie tutaj
                # zamiast w kazdym call-site osobno (audyt 2026-07-04).
                msg = kwargs.get("message", "")
                if level == "ERROR" and not msg.startswith("[ERROR]"):
                    msg = f"[ERROR] {msg}"
                log = AILog(model_name=kwargs.get("model_name", "unknown"),
                            event=kwargs.get("event", "training"),
                            accuracy=kwargs.get("accuracy", 0.0),
                            samples_count=kwargs.get("samples_count", 0),
                            message=msg)
            else:
                return
            self.session.add(log)
            self.session.commit()
        except Exception as e:
            self.session.rollback()
            logger.error(f"Log error: {e}")

    def get_logs(self, log_type: str = "system", limit: int = 50) -> List[Dict]:
        """FIX v6.0: AILog nie ma pola 'level' - mapujemy z 'event'."""
        try:
            if log_type == "system":
                query = self.session.query(SystemLog).order_by(SystemLog.timestamp.desc())
                logs = query.limit(limit).all()
                return list(reversed([{
                    "timestamp": l.timestamp.isoformat() if l.timestamp else None,
                    "level": l.level, "message": l.message,
                } for l in logs]))
            elif log_type == "trading":
                query = self.session.query(TradingLog).order_by(TradingLog.timestamp.desc())
                logs = query.limit(limit).all()
                return list(reversed([{
                    "timestamp": l.timestamp.isoformat() if l.timestamp else None,
                    "level": l.level, "message": l.message,
                    "symbol": l.symbol, "action": l.action,
                    "pnl": l.pnl, "mode": l.mode,
                } for l in logs]))
            elif log_type == "ai":
                query = self.session.query(AILog).order_by(AILog.timestamp.desc())
                logs = query.limit(limit).all()
                # FIX v6.0: AILog ma 'event' zamiast 'level'
                return list(reversed([{
                    "timestamp": l.timestamp.isoformat() if l.timestamp else None,
                    "level": (l.event or "INFO").upper(),  # mapowanie event -> level
                    "model_name": l.model_name,
                    "event": l.event,
                    "accuracy": l.accuracy,
                    "samples_count": l.samples_count,
                    "message": l.message,
                } for l in logs]))
            else:
                return []
        except Exception as e:
            logger.error(f"Get logs error ({log_type}): {e}")
            return []

    # ============================================
    # BALANS
    # ============================================

    def get_balance(self, mode: str = None) -> float:
        """Saldo paper = kapital startowy + suma PnL zamknietych pozycji.
        Kapital startowy byl ZASZYTY (500.0) w dwoch miejscach — teraz z env
        PAPER_START_BALANCE (2026-07-14, reset stanu instancji na 200 USD)."""
        mode = mode or config.effective_mode
        start = float(os.environ.get("PAPER_START_BALANCE", "200"))
        # TODO: dla live pobierac z exchange.get_balance()
        try:
            zamkniete = self.session.query(Position).filter(
                Position.mode == mode, Position.status == "closed"
            ).all()
            # `pnl` pozycji zamknietej zawiera JUZ wynik czesciowego zamkniecia —
            # sprawdzone na danych: XRP pnl 3.18 = realized_partial 2.20 + 0.99
            # z resztki. Wiec dla zamknietych NIE dodajemy realized_partial_pnl,
            # bo policzylibysmy je dwa razy.
            total = sum(p.pnl or 0.0 for p in zamkniete)

            # FIX 2026-08-27: pozycje OTWARTE po czesciowym zamknieciu maja juz
            # ZBANKOWANY zysk w realized_partial_pnl — to gotowka, nie wynik
            # niezrealizowany. Saldo jej nie widzialo, bo liczylo wylacznie
            # pozycje zamkniete. Zmierzone na DEV: 8.16 USDT ukryte na 6 pozycjach,
            # saldo pokazywalo 499.10 zamiast 507.26.
            otwarte = self.session.query(Position).filter(
                Position.mode == mode, Position.status == "open"
            ).all()
            # Po zmianie modelu (2026-08-27) nowe pozycje maja tu 0 — kazda noga
            # jest osobnym wierszem zamknietym i wchodzi do sumy powyzej. Ale
            # wiersze SPRZED tej zmiany nadal trzymaja zbankowana kwote w tym
            # polu, wiec dodajemy je, zeby stare saldo sie nie rozjechalo.
            # Dla nowych to dodanie zera — bez skutku, bez podwojnego liczenia.
            total += sum(p.realized_partial_pnl or 0.0 for p in otwarte)
            return start + total
        except Exception as e:
            logger.error(f"Balance error: {e}")
            return start

    def get_paper_balance(self) -> float:
        return self.get_balance("paper")

    def get_live_balance(self) -> float:
        return self.get_balance("live")

    def get_setting(self, key: str, default: str = "0") -> str:
        return str(default)


state = StateManager()
