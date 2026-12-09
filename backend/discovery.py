"""Регистрация сервисов: Consul, если доступен, иначе таблица service_registry."""

from __future__ import annotations

import logging
import os
from datetime import datetime, timezone

import requests

from dbutil import get_session
from models import ServiceRecord

log = logging.getLogger(__name__)


def consul_base() -> str:
    return os.environ.get("CONSUL_URL", "").rstrip("/")


def _split_address(address: str, port: int) -> tuple[str, int]:
    if ":" in address and not address.startswith("http"):
        host, _, maybe_port = address.rpartition(":")
        try:
            return host, int(maybe_port)
        except ValueError:
            return address, port
    return address, port


def register_in_consul(payload: dict) -> bool:
    base = consul_base()
    if not base:
        return False
    host, port = _split_address(payload["address"], int(payload.get("port") or 0))
    body = {
        "ID": payload["id"],
        "Name": payload.get("name") or payload["id"],
        "Address": host,
        "Port": port,
        "Tags": payload.get("tags") or [],
        "Check": {
            "TTL": "30s",
            "DeregisterCriticalServiceAfter": "2m",
        },
    }
    health = payload.get("health_url")
    if health:
        body["Check"] = {
            "HTTP": health,
            "Interval": "10s",
            "DeregisterCriticalServiceAfter": "1m",
        }
    try:
        r = requests.put(f"{base}/v1/agent/service/register", json=body, timeout=3)
        r.raise_for_status()
        return True
    except requests.RequestException as exc:
        log.warning("consul register failed: %s", exc)
        return False


def list_from_consul(tag: str | None = None) -> list[dict] | None:
    base = consul_base()
    if not base:
        return None
    try:
        r = requests.get(f"{base}/v1/agent/services", timeout=3)
        r.raise_for_status()
        services = list(r.json().values())
        items = []
        for svc in services:
            tags = svc.get("Tags") or []
            if tag and tag not in tags:
                continue
            items.append(
                {
                    "id": svc.get("ID"),
                    "name": svc.get("Service"),
                    "address": f"{svc.get('Address')}:{svc.get('Port')}",
                    "port": svc.get("Port"),
                    "tags": tags,
                    "source": "consul",
                }
            )
        return items
    except requests.RequestException as exc:
        log.warning("consul list failed: %s", exc)
        return None


def upsert_local(payload: dict) -> dict:
    session = get_session()
    try:
        rec = session.query(ServiceRecord).filter_by(service_id=payload["id"]).one_or_none()
        tags = payload.get("tags") or []
        host, port = _split_address(payload["address"], int(payload.get("port") or 0))
        if rec is None:
            rec = ServiceRecord(service_id=payload["id"])
            session.add(rec)
        rec.name = payload.get("name") or payload["id"]
        rec.address = host
        rec.port = port
        rec.tags = ",".join(tags)
        rec.health = payload.get("health") or "passing"
        rec.updated_at = datetime.now(timezone.utc)
        session.commit()
        return {
            "id": rec.service_id,
            "name": rec.name,
            "address": f"{rec.address}:{rec.port}",
            "tags": tags,
            "source": "local",
        }
    finally:
        session.close()


def list_local(tag: str | None = None) -> list[dict]:
    session = get_session()
    try:
        rows = session.query(ServiceRecord).all()
        items = []
        for rec in rows:
            tags = [t for t in (rec.tags or "").split(",") if t]
            if tag and tag not in tags:
                continue
            items.append(
                {
                    "id": rec.service_id,
                    "name": rec.name,
                    "address": f"{rec.address}:{rec.port}",
                    "port": rec.port,
                    "tags": tags,
                    "health": rec.health,
                    "source": "local",
                }
            )
        return items
    finally:
        session.close()


def register_service(payload: dict) -> dict:
    consul_ok = register_in_consul(payload)
    local = upsert_local(payload)
    local["consul"] = consul_ok
    return local


def list_services(tag: str | None = None) -> list[dict]:
    from_consul = list_from_consul(tag)
    if from_consul is not None:
        return from_consul
    return list_local(tag)
