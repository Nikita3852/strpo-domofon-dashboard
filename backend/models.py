from datetime import datetime, timezone

from sqlalchemy import Date, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class Panel(Base):
    __tablename__ = "panels"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(32), unique=True)
    vendor: Mapped[str] = mapped_column(String(64))
    firmware: Mapped[str] = mapped_column(String(32))
    district: Mapped[str] = mapped_column(String(64))
    courtyard: Mapped[str] = mapped_column(String(128))
    fake_ip: Mapped[str] = mapped_column(String(64))
    installed_on: Mapped[datetime] = mapped_column(Date)

    events: Mapped[list["Event"]] = relationship(back_populates="panel")
    assessments: Mapped[list["RiskAssessment"]] = relationship(back_populates="panel")


class Event(Base):
    __tablename__ = "events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    panel_id: Mapped[int] = mapped_column(ForeignKey("panels.id"))
    happened_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    event_type: Mapped[str] = mapped_column(String(64))
    severity: Mapped[str] = mapped_column(String(16))
    message: Mapped[str] = mapped_column(Text)

    panel: Mapped[Panel] = relationship(back_populates="events")


class RiskAssessment(Base):
    """Снимок оценки анализатора. Пишет микросервис, читает API и витрина."""

    __tablename__ = "risk_assessments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    panel_id: Mapped[int] = mapped_column(ForeignKey("panels.id"))
    assessed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    reason: Mapped[str] = mapped_column(String(64))
    score: Mapped[float] = mapped_column(Float)
    details: Mapped[str] = mapped_column(Text)

    panel: Mapped[Panel] = relationship(back_populates="assessments")


class ServiceRecord(Base):
    """Запасной реестр сервисов, если Consul недоступен (локальный режим)."""

    __tablename__ = "service_registry"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    service_id: Mapped[str] = mapped_column(String(128), unique=True)
    name: Mapped[str] = mapped_column(String(64))
    address: Mapped[str] = mapped_column(String(128))
    port: Mapped[int] = mapped_column(Integer)
    tags: Mapped[str] = mapped_column(String(256), default="")
    health: Mapped[str] = mapped_column(String(32), default="passing")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


def utcnow() -> datetime:
    return datetime.now(timezone.utc)
