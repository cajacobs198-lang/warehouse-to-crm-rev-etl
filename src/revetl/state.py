from datetime import datetime
from sqlalchemy import String, DateTime, JSON, create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker
import os


class Base(DeclarativeBase):
    pass


class SyncState(Base):
    __tablename__ = "sync_state"
    model_name: Mapped[str] = mapped_column(String(128), primary_key=True)
    last_run_at: Mapped[datetime] = mapped_column(DateTime)
    last_incremental_value: Mapped[str | None] = mapped_column(String(64))
    last_schema: Mapped[dict] = mapped_column(JSON, default=dict)


_engine = None
_Session = None


def session_factory():
    global _engine, _Session
    if _engine is None:
        _engine = create_engine(os.environ.get("DATABASE_URL", "sqlite:///./revetl.db"), future=True)
        Base.metadata.create_all(_engine)
        _Session = sessionmaker(_engine, expire_on_commit=False)
    return _Session
