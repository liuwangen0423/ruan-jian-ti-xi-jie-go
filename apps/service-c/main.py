from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from fastapi import FastAPI
from pydantic import BaseModel, Field

from libs.common.config import SERVICE_NAME
from libs.common.db import db_connection
from libs.common.event_envelope import iso_now, make_event
from libs.common.mqtt_bus import MqttBus

TELEMETRY_TOPIC = "events.telemetry.normalized.v1"
ALERT_TOPIC = "events.alert.triggered.v1"
REPLENISHMENT_TOPIC = "events.replenishment.requested.v1"

alerts: list[dict[str, Any]] = []
rules = {"temperatureHigh": 35.0, "humidityHigh": 80.0, "weightLow": 5.0}
processed_sequences: set[tuple[str, int]] = set()
logger = logging.getLogger(__name__)


class RulePatch(BaseModel):
    temperatureHigh: float | None = Field(default=None, ge=-40, le=100)
    humidityHigh: float | None = Field(default=None, ge=0, le=100)
    weightLow: float | None = Field(default=None, ge=0)


app = FastAPI(title="Alert Service", version="1.0.0")


def parse_time(value: str | None) -> datetime:
    if not value:
        return datetime.now(timezone.utc)
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def insert_alert(alert: dict[str, Any]) -> None:
    try:
        with db_connection() as conn:
            if not conn:
                return
            conn.execute(
                """
                INSERT INTO alerts
                (alert_id, device_id, warehouse_id, severity, type, message, sensed_at, alerted_at, latency_ms, trace_id)
                VALUES (%s, %s, %s, %s, %s, %s, %s, now(), %s, %s)
                ON CONFLICT (alert_id) DO NOTHING
                """,
                (
                    alert["alertId"],
                    alert["deviceId"],
                    alert["warehouseId"],
                    alert["severity"],
                    alert["type"],
                    alert["message"],
                    parse_time(alert.get("sensedAt")),
                    alert["latencyMs"],
                    alert["traceId"],
                ),
            )
    except Exception:
        logger.exception("failed to insert alert; keeping in-memory alert and continuing")


def create_alert(event: dict[str, Any], alert_type: str, severity: str, message: str) -> dict[str, Any]:
    payload = event.get("payload", {})
    sensed_at = payload.get("sensedAt") or event.get("occurredAt")
    received_at = payload.get("receivedAt") or sensed_at
    alerted_at = datetime.now(timezone.utc)
    latency_ms = max(0.0, (alerted_at - parse_time(received_at)).total_seconds() * 1000)
    sensor_to_alert_ms = max(0.0, (alerted_at - parse_time(sensed_at)).total_seconds() * 1000)
    alert = {
        "alertId": str(uuid4()),
        "traceId": event.get("traceId"),
        "deviceId": payload.get("deviceId"),
        "warehouseId": payload.get("warehouseId"),
        "type": alert_type,
        "severity": severity,
        "message": message,
        "sensedAt": sensed_at,
        "platformReceivedAt": received_at,
        "alertedAt": alerted_at.isoformat().replace("+00:00", "Z"),
        "latencyMs": round(latency_ms, 2),
        "sensorToAlertLatencyMs": round(sensor_to_alert_ms, 2),
        "latencyBasis": "platformReceivedAt",
    }
    alerts.append(alert)
    return alert


def handle_telemetry(event: dict[str, Any]) -> None:
    payload = event.get("payload", {})
    device_id = payload.get("deviceId")
    sequence = event.get("sequence")
    if device_id and sequence is not None:
        key = (device_id, int(sequence))
        if key in processed_sequences:
            return
        processed_sequences.add(key)

    generated = []
    if payload.get("temperature", 0) > rules["temperatureHigh"]:
        generated.append(create_alert(event, "temperature_high", "critical", "货架温度超过安全阈值"))
    if payload.get("humidity", 0) > rules["humidityHigh"]:
        generated.append(create_alert(event, "humidity_high", "warning", "货架湿度超过阈值"))
    if payload.get("weight", 999999) < rules["weightLow"]:
        generated.append(create_alert(event, "weight_low", "warning", "货架重量低于补货阈值"))
        replenishment_event = make_event(
            "events.replenishment.requested",
            SERVICE_NAME,
            {
                "warehouseId": payload.get("warehouseId"),
                "deviceId": payload.get("deviceId"),
                "reason": "weight_low",
                "suggestedAction": "create-replenishment-task",
            },
            trace_id=event.get("traceId"),
            sequence=sequence,
        )
        bus.publish(REPLENISHMENT_TOPIC, replenishment_event)

    for alert in generated:
        bus.publish(ALERT_TOPIC, make_event("events.alert.triggered", SERVICE_NAME, alert, trace_id=event.get("traceId"), sequence=sequence))
        insert_alert(alert)


def on_message(topic: str, event: dict[str, Any]) -> None:
    if topic == TELEMETRY_TOPIC:
        handle_telemetry(event)


bus = MqttBus(client_id="service-c-alerts", subscriptions=[TELEMETRY_TOPIC], on_message=on_message)


@app.on_event("startup")
async def startup() -> None:
    bus.start()


@app.on_event("shutdown")
async def shutdown() -> None:
    bus.stop()


@app.get("/health")
def health() -> dict:
    return {"service": SERVICE_NAME, "status": "ok", "mqttConnected": bus.connected, "rules": rules, "time": iso_now()}


@app.get("/v1/alerts")
def list_alerts() -> dict:
    return {"items": alerts[-100:]}


@app.post("/v1/rules")
def update_rules(patch: RulePatch) -> dict:
    incoming = patch.model_dump(exclude_none=True) if hasattr(patch, "model_dump") else patch.dict(exclude_none=True)
    rules.update(incoming)
    return {"rules": rules}
