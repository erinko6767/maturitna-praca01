"""
REŠTAURÁCIA U ERIKA – Konfigurácia SQLite databázy (database.py)
Zabezpečuje pripojenie k súboru restaurant.db, zapnutie kontroly cudzích
kľúčov (PRAGMA foreign_keys=ON) a správu databázových relácií.
"""

from pathlib import Path
from typing import Generator
import logging

from sqlalchemy import create_engine, event
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, declarative_base, sessionmaker

logger = logging.getLogger("u_erika.database")

BASE_DIR: Path = Path(__file__).resolve().parent
DATABASE_PATH: Path = BASE_DIR / "restaurant.db"
SQLALCHEMY_DATABASE_URL: str = f"sqlite:///{DATABASE_PATH}"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    echo=False,
)


@event.listens_for(engine, "connect")
def _enable_sqlite_foreign_keys(dbapi_connection, _connection_record) -> None:
    """Zapne kontrolu cudzích kľúčov pri každom pripojení k SQLite."""
    cursor = dbapi_connection.cursor()
    try:
        cursor.execute("PRAGMA foreign_keys=ON")
    finally:
        cursor.close()


SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db() -> Generator[Session, None, None]:
    """Poskytuje databázovú reláciu pre FastAPI endpointy."""
    db: Session = SessionLocal()
    try:
        yield db
    except SQLAlchemyError as exc:
        db.rollback()
        logger.error("Databázová chyba: %s", exc)
        raise
    finally:
        db.close()


def init_db_tables() -> None:
    """Vytvorí všetky tabuľky v restaurant.db, ak ešte neexistujú."""
    Base.metadata.create_all(bind=engine)