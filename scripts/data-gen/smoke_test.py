#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import time
import urllib.request

NO_PROXY_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))
from datetime import datetime, timezone
from typing import Any


def now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def request_json(method: str, url: str, payload: dict[str, Any] | None = None, headers: dict[str, str] | None = None) -> dict[str, Any]:
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req_headers = {"Content-Type": "application/json"}
    if headers:
        req_headers.update(headers)
    req = urllib.request.Request(url, data=data, headers=req_headers, method=method)
    with NO_PROXY_OPENER.open(req, timeout=10) as resp:
        body = resp.read().decode("utf-8")
        return json.loads(body) if body else {}


def get_json(url: str) -> dict[str, Any]:
    return request_json("GET", url)


def post_json(url: str, payload: dict[str, Any], headers: dict[str, str] | None = None) -> dict[str, Any]:
    return request_json("POST", url, payload, headers)


def patch_json(url: str, payload: dict[str, Any]) -> dict[str, Any]:
    return request_json("PATCH", url, payload)


def wait_for_alerts(alert_url: str, trace_id: str, timeout_seconds: float = 10.0) -> list[dict[str, Any]]:
    deadline = time.time() + timeout_seconds
    last_items: list[dict[str, Any]] = []
    while time.time() < deadline:
        alerts = get_json(alert_url)
        last_items = alerts.get("items", [])
        matched = [item for item in last_items if item.get("traceId") == trace_id]
        if matched:
            return matched
        time.sleep(0.5)
    return [item for item in last_items if item.get("traceId") == trace_id]


def main() -> None:
    parser = argparse.ArgumentParser(description="Run an end-to-end smoke test for the IoT warehouse prototype.")
    parser.add_argument("--gateway-url", default="http://127.0.0.1:8001")
    parser.add_argument("--shadow-url", default="http://127.0.0.1:8002")
    parser.add_argument("--alert-url", default="http://127.0.0.1:8003")
    parser.add_argument("--device-id", default="shelf-sensor-001")
    parser.add_argument("--rfid-device-id", default="rfid-gate-001")
    parser.add_argument("--rfid-count", type=int, default=5)
    args = parser.parse_args()

    health = {
        "serviceA": get_json(f"{args.gateway_url}/health"),
        "serviceB": get_json(f"{args.shadow_url}/health"),
        "serviceC": get_json(f"{args.alert_url}/health"),
    }

    sequence_base = int(time.time() * 1000)
    telemetry = {
        "deviceId": args.device_id,
        "warehouseId": "wh-001",
        "temperature": 45.0,
        "humidity": 85.0,
        "weight": 3.0,
        "sensedAt": now(),
        "sequence": sequence_base,
    }
    telemetry_result = post_json(
        f"{args.gateway_url}/v1/telemetry",
        telemetry,
        {"X-Device-Id": args.device_id, "X-Device-Signature": "demo-signature"},
    )
    trace_id = telemetry_result.get("traceId", "")
    matched_alerts = wait_for_alerts(f"{args.alert_url}/v1/alerts", trace_id)

    desired_payload = {"firmwareVersion": "1.2.0", "reportIntervalSeconds": 10}
    shadow_update = patch_json(f"{args.shadow_url}/v1/devices/{args.device_id}/desired", desired_payload)
    shadow = get_json(f"{args.shadow_url}/v1/devices/{args.device_id}/shadow")

    rfid_results = []
    for index in range(args.rfid_count):
        rfid_payload = {
            "deviceId": args.rfid_device_id,
            "warehouseId": "wh-001",
            "sku": "SKU-APPLE-001",
            "location": "A-01-01",
            "direction": "in",
            "quantity": 1,
            "scannedAt": now(),
            "sequence": sequence_base + 1000 + index,
        }
        rfid_results.append(
            post_json(
                f"{args.gateway_url}/v1/rfid-scans",
                rfid_payload,
                {"X-Device-Id": args.rfid_device_id, "X-Device-Signature": "demo-signature"},
            )
        )
        time.sleep(0.1)
    time.sleep(1)
    inventory = get_json(f"{args.shadow_url}/v1/inventory")

    summary = {
        "healthPass": all(item.get("status") == "ok" and item.get("mqttConnected") is True for item in health.values()),
        "telemetryAccepted": telemetry_result.get("accepted") is True,
        "alertsGenerated": len(matched_alerts) >= 1,
        "alertLatencyPass": bool(matched_alerts) and all(float(item.get("latencyMs", 999999)) <= 5000 for item in matched_alerts),
        "shadowDesiredUpdated": shadow.get("desired", {}).get("firmwareVersion") == "1.2.0",
        "rfidAcceptedCount": sum(1 for item in rfid_results if item.get("accepted") is True),
        "inventoryHasSku": any(item.get("sku") == "SKU-APPLE-001" for item in inventory.get("items", [])),
    }

    print(json.dumps({
        "summary": summary,
        "health": health,
        "telemetryResult": telemetry_result,
        "matchedAlerts": matched_alerts,
        "shadowUpdate": shadow_update,
        "shadow": shadow,
        "rfidResults": rfid_results,
        "inventory": inventory,
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
