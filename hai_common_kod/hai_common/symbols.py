# ===========================================
# HAI_EPV Engine ver.10 Final — core/symbols.py
# Created by Hauzer | Coded & produced by Claude Sonnet 5
# ===========================================
# Funkcje: SYMBOLS (Single Source of Truth listy symboli, dane w warehouse
# 1h+4h+1d), is_supported() — zastepuje dawne rozproszone whitelisty.
# ===========================================
"""
Lista 30 symboli wspierana przez ProjektHAI.

ZASADA: symbol jest tu TYLKO jeśli ma dane w warehouse 1h+4h+1d.
Dodanie nowego symbolu = (1) pobranie historii do warehouse, (2) dodanie tu.

Format użycia:
  - z ":USDT" (Bitget swap): TRADING_SYMBOLS
  - bez ":USDT" (Binance/warehouse): WAREHOUSE_SYMBOLS
"""

# Bazowe nazwy (jak w warehouse: BTC, ETH...)
WAREHOUSE_SYMBOLS = [
    "BTC", "ETH", "SOL", "BNB", "XRP", "DOGE", "ADA", "AVAX", "LINK", "DOT",
    "LTC", "NEAR", "OP", "SUI", "ARB", "ATOM", "WIF",
    "TRX", "AAVE", "FIL", "INJ", "TIA", "FET", "APT", "ORDI", "RUNE", "ENA",
    "SHIB", "PEPE", "MATIC",
]

# Format Bitget swap (USDT perpetuals)
# v6.3: TRADING_SYMBOLS to whitelist PAPER/LIVE TRADING (6 symboli z 3/3 backtest)
# WAREHOUSE_SYMBOLS (30) zostaje dla ml_trainer i backtester
# 2026-08-02: WL50 — top 50 coinow wg sygnalow 6h (honest WFV).
# 2026-09-12: usuniete STORJ i 1000SHIB — Bitget ich nie ma ('does not have
# market symbol'), generowaly po 5931 bledow na instancje. SHIB istnieje,
# 1000SHIB nie — NIE podmieniam, bo to zmiana koszyka, nie naprawa. WL48.
PAPER_WHITELIST = [
    'BTC','ETH','DOGE','XRP','ETC','BNB','BCH','TRX','SAND',
    'AXS','FIL','LTC','NEO','AVAX','ADA','ZRX','UNI','SOL',
    'RUNE','ANKR','AAVE','MANA','CHZ','RSR','ENJ','BAND','SKL','MASK',
    'SUSHI','ONT','BAT','1INCH','ZEC','GRT','LINK','CELR','DOT','COMP',
    'ONE','KAVA','KSM','SNX','ZIL','XLM','EGLD','VET','HBAR','GALA',
]
TRADING_SYMBOLS = [f"{s}/USDT:USDT" for s in PAPER_WHITELIST]

# 2026-09-15 ("wlacz na wszystkich te, na ktorych sie uczylismy"): HAI_SYMBOLE_LISTA=uczone99 w .env instancji ->
# lista coinow, na ktorych uczono hybrydy (lista 100 bez PONS; bez USELESS — brak na Bitget), symbole Bitget z mapy
# pobieracza (PEPE/SHIB/FLOKI/LUNC jako zwykle, BONK jako 1000BONK). Plik: data_warehouse/meta/symbole_uczone_99.json.
# Brak zmiennej albo blad pliku -> WL48 jak dotad.
import os as _os, json as _json
if _os.environ.get("HAI_SYMBOLE_LISTA", "").strip() == "uczone99":
    try:
        _sy = _json.load(open("/root/ProjektHAI/data_warehouse/meta/symbole_uczone_99.json"))["symbole"]
        if len(_sy) >= 50:
            TRADING_SYMBOLS = list(_sy)
            PAPER_WHITELIST = [x.split("/")[0] for x in TRADING_SYMBOLS]
    except Exception:
        pass


# 2026-10-14 ("koduj"): HAI_SYMBOLE_LISTA=binance98 -> te same 98 coinow w nazwach Binance USDT-M
# (1000PEPE, 1000SHIB, 1000FLOKI, 1000LUNC, 1000BONK), dla DEFAULT_EXCHANGE=binance. Ta sama skala cen co magazyn.
# Plik: data_warehouse/meta/symbole_binance98.json. Brak/blad pliku -> lista jak wyzej.
if _os.environ.get("HAI_SYMBOLE_LISTA", "").strip() == "binance98":
    try:
        _sy = _json.load(open("/root/ProjektHAI/data_warehouse/meta/symbole_binance98.json"))["symbole"]
        if len(_sy) >= 50:
            TRADING_SYMBOLS = list(_sy)
            PAPER_WHITELIST = [x.split("/")[0] for x in TRADING_SYMBOLS]
    except Exception:
        pass


def to_warehouse(symbol: str) -> str:
    """BTC/USDT:USDT -> BTC | BTC/USDT -> BTC | BTC -> BTC"""
    return symbol.split("/")[0].upper()


def to_trading(symbol: str) -> str:
    """BTC -> BTC/USDT:USDT | BTC/USDT:USDT -> BTC/USDT:USDT"""
    if "/" in symbol:
        return symbol if ":" in symbol else f"{symbol}:USDT"
    return f"{symbol}/USDT:USDT"


def is_supported(symbol: str) -> bool:
    """Czy ten symbol jest w naszym TRADING whitelist (6 z 3/3)?"""
    return to_warehouse(symbol) in PAPER_WHITELIST
