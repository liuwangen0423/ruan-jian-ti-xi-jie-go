from __future__ import annotations

import asyncio
import logging
from datetime import datetime
from uuid import uuid4

from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

from libs.common.config import OUTBOX_PATH, SERVICE_NAME
from libs.common.db import db_connection
from libs.common.event_envelope import iso_now, make_event
from libs.common.mqtt_bus import MqttBus
from libs.common.outbox import JsonlOutbox
from libs.common.security import validate_device_signature

TELEMETRY_TOPIC = "events.telemetry.normalized.v1"
RFID_TOPIC = "events.rfid.scan.v1"

app = FastAPI(title="Device Gateway Service", version="1.0.0")
bus = MqttBus(client_id="service-a-device-gateway")
outbox = JsonlOutbox(OUTBOX_PATH)
logger = logging.getLogger(__name__)


class TelemetryIn(BaseModel):
    deviceId: str
    warehouseId: str
    temperature: float = Field(ge=-40, le=100)
    humidity: float = Field(ge=0, le=100)
    weight: float = Field(ge=0)
    sensedAt: datetime
    sequence: int = Field(ge=0)


class RfidScanIn(BaseModel):
    deviceId: str
    warehouseId: str
    sku: str
    location: str = "unknown"
    direction: str = Field(pattern="^(in|out)$")
    quantity: int = Field(gt=0)
    scannedAt: datetime
    sequence: int = Field(ge=0)


def dump_model(model: BaseModel) -> dict:
    return model.model_dump(mode="json") if hasattr(model, "model_dump") else model.dict()


def publish_or_spool(topic: str, event: dict) -> bool:
    if bus.connected and bus.publish(topic, event):
        return True
    outbox.append(topic, event)
    return False


def insert_telemetry(payload: TelemetryIn, trace_id: str) -> None:
    try:
        with db_connection() as conn:
            if not conn:
                return
            conn.execute(
                """
                INSERT INTO telemetry_readings
                (device_id, warehouse_id, sensed_at, received_at, temperature, humidity, weight, sequence, trace_id)
                VALUES (%s, %s, %s, now(), %s, %s, %s, %s, %s)
                """,
                (
                    payload.deviceId,
                    payload.warehouseId,
                    payload.sensedAt,
                    payload.temperature,
                    payload.humidity,
                    payload.weight,
                    payload.sequence,
                    trace_id,
                ),
            )
    except Exception:
        logger.exception("failed to insert telemetry; continuing because MQTT/outbox is the delivery source of truth")


async def flush_outbox_loop() -> None:
    while True:
        await asyncio.sleep(3)
        if not bus.connected or outbox.pending_count() == 0:
            continue
        items = outbox.drain(limit=100)
        failed = []
        for index, item in enumerate(items):
            if not bus.publish(item["topic"], item["event"]):
                failed = items[index:]
                break
        outbox.requeue_front(failed)


@app.on_event("startup")
async def startup() -> None:
    bus.start()
    asyncio.create_task(flush_outbox_loop())


@app.on_event("shutdown")
async def shutdown() -> None:
    bus.stop()


@app.get("/health")
def health() -> dict:
    return {
        "service": SERVICE_NAME,
        "status": "ok",
        "mqttConnected": bus.connected,
        "outboxPending": outbox.pending_count(),
        "time": iso_now(),
    }


@app.post("/v1/telemetry", status_code=202)
def ingest_telemetry(
    payload: TelemetryIn,
    x_device_id: str = Header(default="", alias="X-Device-Id"),
    x_device_signature: str | None = Header(default=None, alias="X-Device-Signature"),
) -> dict:
    if x_device_id != payload.deviceId:
        raise HTTPException(status_code=400, detail="X-Device-Id must match payload.deviceId")
    if not validate_device_signature(payload.deviceId, x_device_signature, payload.sequence):
        raise HTTPException(status_code=401, detail="invalid device signature")

    trace_id = str(uuid4())
    body = dump_model(payload)
    body["receivedAt"] = iso_now()
    event = make_event(
        "events.telemetry.normalized",
        SERVICE_NAME,
        body,
        trace_id=trace_id,
        sequence=payload.sequence,
        occurred_at=payload.sensedAt.isoformat().replace("+00:00", "Z"),
    )
    delivered = publish_or_spool(TELEMETRY_TOPIC, event)
    insert_telemetry(payload, trace_id)
    return {"accepted": True, "traceId": trace_id, "queuedInOutbox": not delivered, "topic": TELEMETRY_TOPIC}


@app.post("/v1/rfid-scans", status_code=202)
def ingest_rfid(
    payload: RfidScanIn,
    x_device_id: str = Header(default="", alias="X-Device-Id"),
    x_device_signature: str | None = Header(default=None, alias="X-Device-Signature"),
) -> dict:
    if x_device_id != payload.deviceId:
        raise HTTPException(status_code=400, detail="X-Device-Id must match payload.deviceId")
    if not validate_device_signature(payload.deviceId, x_device_signature, payload.sequence):
        raise HTTPException(status_code=401, detail="invalid device signature")
    trace_id = str(uuid4())
    event = make_event(
        "events.rfid.scan",
        SERVICE_NAME,
        dump_model(payload),
        trace_id=trace_id,
        sequence=payload.sequence,
        occurred_at=payload.scannedAt.isoformat().replace("+00:00", "Z"),
    )
    delivered = publish_or_spool(RFID_TOPIC, event)
    return {"accepted": True, "traceId": trace_id, "queuedInOutbox": not delivered, "topic": RFID_TOPIC}
