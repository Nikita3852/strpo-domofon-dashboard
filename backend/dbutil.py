import os
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from models import Base

ROOT = Path(__file__).resolve().parents[1]
LOCAL_DB = ROOT / "data" / "local.db"

engine = None
SessionLocal = None


def database_url() -> str:
    if os.environ.get("DATABASE_URL"):
        return os.environ["DATABASE_URL"]
    if os.environ.get("DB_HOST"):
        user = os.environ["DB_USER"]
        password = os.environ["DB_PASSWORD"]
        host = os.environ["DB_HOST"]
        port = os.environ.get("DB_PORT", "5432")
        name = os.environ["POSTGRES_DB"]
        return f"postgresql+psycopg2://{user}:{password}@{host}:{port}/{name}"
    LOCAL_DB.parent.mkdir(parents=True, exist_ok=True)
    return f"sqlite:///{LOCAL_DB.as_posix()}"


def configure_engine(url: str | None = None):
    global engine, SessionLocal
    url = url or database_url()
    connect_args = {"check_same_thread": False} if url.startswith("sqlite") else {}
    engine = create_engine(url, future=True, echo=False, connect_args=connect_args)
    SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    return engine


def get_session():
    if SessionLocal is None:
        configure_engine()
    return SessionLocal()


def init_db() -> None:
    if engine is None:
        configure_engine()
    Base.metadata.create_all(engine)
