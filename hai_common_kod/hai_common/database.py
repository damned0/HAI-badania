# ===========================================
# HAI_EPV Engine ver.10 Final — core/database.py
# Created by Hauzer | Coded & produced by Claude Sonnet 5
# ===========================================
# Funkcje: SQLAlchemy models — Position (features_json snapshot przy openie),
# SystemLog/TradingLog/AILog, engine z WAL mode (szybszy zapis concurrent).
# ===========================================
from sqlalchemy import (
    create_engine, event, Column, Integer,
    Float, String, Boolean, DateTime, Text
)
from sqlalchemy.orm import declarative_base, sessionmaker
from sqlalchemy.sql import func
from pathlib import Path
import os

# ── IZOLACJA INSTANCJI (fix 2026-07-14) ──────────────────────────────────────
# BYLO: BASE_DIR = Path(__file__).resolve().parent.parent
#
# Ten plik lezy w hai_common/hai_common/, wiec parent.parent dawal ZAWSZE
# /root/ProjektHAI/hai_common — niezaleznie od instancji. Skutek: EPV, DEV, LAB,
# LIV i TST pisaly do JEDNEJ WSPOLNEJ bazy (hai_common/data/tai.db). Pozycje sie
# mieszaly, salda byly identyczne co do grosza, statystyki per instancja nie
# mialy sensu, a czyszczenie HAI-NT/*/data/tai.db nie robilo NIC (te pliki byly
# puste - prawdziwe dane szly gdzie indziej).
#
# Przed migracja do hai_common plik lezal w HAI_EPV/core/, gdzie parent.parent
# dawalo poprawnie katalog instancji. Migracja po cichu zlamala izolacje.
#
# TERAZ: ta sama detekcja co w config.py (HAI_INSTANCE_DIR -> cwd -> parents).
from .config import BASE_DIR   # noqa: E402  (config NIE importuje database - brak cyklu)

DB_PATH  = BASE_DIR / "data" / "tai.db"
DB_PATH.parent.mkdir(parents=True, exist_ok=True)

engine = create_engine(
    f"sqlite:///{DB_PATH}",
    connect_args={"check_same_thread": False},
    pool_size=10,
    max_overflow=20,
    echo=False,
)

# WAL mode — engine loop + HTTP requesty nie blokuja sie nawzajem
@event.listens_for(engine, "connect")
def set_wal_mode(dbapi_conn, _):
    dbapi_conn.execute("PRAGMA journal_mode=WAL")
    dbapi_conn.execute("PRAGMA synchronous=NORMAL")
    dbapi_conn.execute("PRAGMA cache_size=-2000000")  # 2GB cache w RAM
    dbapi_conn.execute("PRAGMA temp_store=MEMORY")
    dbapi_conn.execute("PRAGMA mmap_size=30000000000")  # 30GB mmap
    dbapi_conn.execute("PRAGMA page_size=8192")
    dbapi_conn.execute("PRAGMA optimize")

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base         = declarative_base()


class Position(Base):
    __tablename__ = "positions"
    id            = Column(Integer, primary_key=True, autoincrement=True)
    symbol        = Column(String(20), nullable=False, index=True)
    side          = Column(String(10), nullable=False)
    mode          = Column(String(10), default="paper")
    exchange      = Column(String(20), default="bitget")
    entry_price   = Column(Float, nullable=False)
    exit_price    = Column(Float, default=0.0)
    size_coins    = Column(Float, nullable=False)
    size_usdt     = Column(Float, nullable=False)
    leverage      = Column(Integer, default=5)
    pnl           = Column(Float, default=0.0)
    pnl_pct       = Column(Float, default=0.0)
    status        = Column(String(10), default="open")
    entry_time    = Column(DateTime, server_default=func.now())
    exit_time     = Column(DateTime, nullable=True)
    strategy      = Column(String(30), default="manual")
    reason        = Column(String(200), nullable=True)
    tp_price      = Column(Float, nullable=True)
    sl_price      = Column(Float, nullable=True)
    # NEW v6.0: snapshot 16 features w momencie openu (JSON string).
    # Pozwala na deterministyczny retrening bez parsowania reason.
    features_json = Column(Text, nullable=True)
    # 2026-09-12: pewnosc wejscia zapisywana TRWALE. Wczesniej siedziala tylko
    # w `reason` ("AI-neutral | conf=0.81 | ..."), ktore przy zamknieciu pozycji
    # jest NADPISYWANE powodem wyjscia ("SL 1.1%"). Skutek: pewnosc dalo sie
    # odtworzyc wylacznie z app.log, a ten sie rotuje — analiza zaleznosci
    # pewnosc/trafnosc siegala 4 dni wstecz zamiast calej historii.
    #   confidence — laczna pewnosc zespolu (score/100), ta sama liczba co prog
    #                STRATEGY_MIN_CONFIDENCE
    #   max_vote   — najmocniejszy SUROWY glos pojedynczego modelu za ta strona,
    #                ta sama liczba co prog HAI_VOTE_MIN
    confidence    = Column(Float, nullable=True)
    max_vote      = Column(Float, nullable=True)
    # NEW 2026-08-04: partial-TP + trailing (koncept Hauzera, patrz RAPORT_EDGE.md §12).
    # 50% do TP -> zamknij 75% (partial_closed=True), 75% do TP -> aktywuj trailing na
    # resztce (trailing_active=True, peak_price sledzi szczyt), cel dla resztki 150%.
    partial_closed      = Column(Boolean, default=False)
    trailing_active     = Column(Boolean, default=False)
    peak_price          = Column(Float, nullable=True)
    realized_partial_pnl = Column(Float, default=0.0)  # USDT zbankowane z czesciowego zamkniecia
    original_size_usdt  = Column(Float, nullable=True)  # snapshot przed redukcja, do poprawnego pnl_pct


class SystemLog(Base):
    __tablename__ = "system_logs"
    id        = Column(Integer, primary_key=True, autoincrement=True)
    timestamp = Column(DateTime, server_default=func.now(), index=True)
    level     = Column(String(20), default="INFO")
    component = Column(String(30), default="core")
    message   = Column(Text, nullable=False)


class TradingLog(Base):
    __tablename__ = "trading_logs"
    id        = Column(Integer, primary_key=True, autoincrement=True)
    timestamp = Column(DateTime, server_default=func.now(), index=True)
    level     = Column(String(20), default="INFO")
    symbol    = Column(String(20), nullable=True)
    action    = Column(String(20), nullable=True)
    message   = Column(Text, nullable=False)
    pnl       = Column(Float, default=0.0)
    mode      = Column(String(10), default="paper")


class AILog(Base):
    __tablename__ = "ai_logs"
    id            = Column(Integer, primary_key=True, autoincrement=True)
    timestamp     = Column(DateTime, server_default=func.now(), index=True)
    model_name    = Column(String(50), nullable=False)
    event         = Column(String(30), default="training")
    accuracy      = Column(Float, default=0.0)
    samples_count = Column(Integer, default=0)
    message       = Column(Text, nullable=True)


def init_db():
    os.makedirs(BASE_DIR / "data", exist_ok=True)
    Base.metadata.create_all(bind=engine)
    _migrate()

def _migrate():
    """Dodaje brakujace kolumny do istniejacych baz (idempotentnie)."""
    from sqlalchemy import text
    with engine.begin() as conn:
        cols = {r[1] for r in conn.execute(text("PRAGMA table_info(positions)"))}
        if "tp_price" not in cols:
            conn.execute(text("ALTER TABLE positions ADD COLUMN tp_price Float"))
        if "sl_price" not in cols:
            conn.execute(text("ALTER TABLE positions ADD COLUMN sl_price Float"))
        # 2026-08-04: partial-TP + trailing (RAPORT_EDGE.md §12)
        if "partial_closed" not in cols:
            conn.execute(text("ALTER TABLE positions ADD COLUMN partial_closed BOOLEAN DEFAULT 0"))
        if "trailing_active" not in cols:
            conn.execute(text("ALTER TABLE positions ADD COLUMN trailing_active BOOLEAN DEFAULT 0"))
        if "peak_price" not in cols:
            conn.execute(text("ALTER TABLE positions ADD COLUMN peak_price Float"))
        if "realized_partial_pnl" not in cols:
            conn.execute(text("ALTER TABLE positions ADD COLUMN realized_partial_pnl Float DEFAULT 0.0"))
        if "original_size_usdt" not in cols:
            conn.execute(text("ALTER TABLE positions ADD COLUMN original_size_usdt Float"))


def get_session():
    return SessionLocal()
