from __future__ import annotations

from typing import Any

from fastapi import FastAPI
from pydantic import BaseModel, Field

from libs.common.config import SERVICE_NAME
from libs.common.event_envelope import iso_now, make_event
from libs.common.mqtt_bus import MqttBus

TELEMETRY_TOPIC = "events.telemetry.normalized.v1"
RFID_TOPIC = "events.rfid.scan.v1"
SHADOW_REPORTED_TOPIC = "events.shadow.reported.v1"
SHADOW_DESIRED_TOPIC = "events.shadow.desired.v1"
OTA_COMMAND_TOPIC = "events.ota.command.v1"

inventory: dict[tuple[str, str, str], dict[str, Any]] = {}
shadows: dict[str, dict[str, Any]] = {}
processed_sequences: set[tuple[str, int]] = set()


class DesiredStatePatch(BaseModel):
    firmwareVersion: str | None = None
    reportIntervalSeconds: int | None = Field(default=None, ge=1, le=3600)
    thresholdProfile: str | None = None


app = FastAPI(title="Inventory Shadow Service", version="1.0.0")


def ensure_shadow(device_id: str) -> dict[str, Any]:
    return shadows.setdefault(
        device_id,
        {"deviceId": device_id, "reported": {}, "desired": {}, "version": 0, "updatedAt": iso_now()},
    )


def handle_telemetry(event: dict[str, Any]) -> None:
    payload = event.get("payload", {})
    device_id = payload.get("deviceId")
    sequence = event.get("sequence")
    if device_id and sequence is not None:
        key = (device_id, int(sequence))
        if key in processed_sequences:
            return
        processed_sequences.add(key)
    if not device_id:
        return
    shadow = ensure_shadow(device_id)
    shadow["reported"] = {
        "online": True,
        "warehouseId": payload.get("warehouseId"),
        "lastTemperature": payload.get("temperature"),
        "lastHumidity": payload.get("humidity"),
        "lastWeight": payload.get("weight"),
        "lastSeenAt": iso_now(),
        "lastSequence": sequence,
    }
    shadow["version"] += 1
    shadow["updatedAt"] = iso_now()
    bus.publish(
        SHADOW_REPORTED_TOPIC,
        make_event(
            "events.shadow.reported",
            SERVICE_NAME,
            {
                "deviceId": device_id,
                "reported": shadow["reported"],
                "version": shadow["version"],
                "updatedAt": shadow["updatedAt"],
            },
            trace_id=event.get("traceId"),
            sequence=sequence,
        ),
    )


def handle_rfid(event: dict[str, Any]) -> None:
    payload = event.get("payload", {})
    sku = payload.get("sku")
    warehouse_id = payload.get("warehouseId")
    location = payload.get("location", "unknown")
    direction = payload.get("direction")
    quantity = int(payload.get("quantity", 0))
    if not sku or not warehouse_id or quantity <= 0:
        return
    key = (sku, warehouse_id, location)
    current = inventory.setdefault(
        key,
        {"sku": sku, "warehouseId": warehouse_id, "location": location, "quantity": 0, "updatedAt": iso_now()},
    )
    current["quantity"] += quantity if direction == "in" else -quantity
    current["quantity"] = max(0, current["quantity"])
    current["updatedAt"] = iso_now()


def on_message(topic: str, event: dict[str, Any]) -> None:
    if topic == TELEMETRY_TOPIC:
        handle_telemetry(event)
    elif topic == RFID_TOPIC:
        handle_rfid(event)


bus = MqttBus(
    client_id="service-b-inventory-shadow",
    subscriptions=[TELEMETRY_TOPIC, RFID_TOPIC],
    on_message=on_message,
)


@app.on_event("startup")
async def startup() -> None:
    bus.start()


@app.on_event("shutdown")
async def shutdown() -> None:
    bus.stop()


@app.get("/health")
def health() -> dict:
    return {"service": SERVICE_NAME, "status": "ok", "mqttConnected": bus.connected, "time": iso_now()}


@app.get("/v1/inventory")
def list_inventory() -> dict:
    return {"items": list(inventory.values())}


@app.get("/v1/inventory/{sku}")
def get_inventory(sku: str) -> dict:
    return {"items": [item for item in inventory.values() if item["sku"] == sku]}


@app.get("/v1/devices/{device_id}/shadow")
def get_shadow(device_id: str) -> dict:
    return ensure_shadow(device_id)


@app.patch("/v1/devices/{device_id}/desired")
def patch_desired(device_id: str, patch: DesiredStatePatch) -> dict:
    shadow = ensure_shadow(device_id)
    incoming = patch.model_dump(exclude_none=True) if hasattr(patch, "model_dump") else patch.dict(exclude_none=True)
    shadow["desired"].update(incoming)
    shadow["version"] += 1
    shadow["updatedAt"] = iso_now()
    desired_event = make_event("events.shadow.desired", SERVICE_NAME, shadow, sequence=shadow["version"])
    bus.publish(SHADOW_DESIRED_TOPIC, desired_event)
    if "firmwareVersion" in incoming:
        ota_event = make_event(
            "events.ota.command",
            SERVICE_NAME,
            {
                "deviceId": device_id,
                "targetFirmwareVersion": incoming["firmwareVersion"],
                "strategy": "canary-batch",
                "maxBatchPercent": 10,
                "rollbackOnFailure": True,
            },
            sequence=shadow["version"],
        )
        bus.publish(OTA_COMMAND_TOPIC, ota_event)
    return shadow
