#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import time
from datetime import datetime, timezone
from uuid import uuid4

import paho.mqtt.client as mqtt


def now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=1883)
    parser.add_argument("--topic", default="events.telemetry.normalized.v1")
    parser.add_argument("--count", type=int, default=100)
    parser.add_argument("--rate", type=float, default=20)
    args = parser.parse_args()
    client = mqtt.Client(client_id="load-test-publisher")
    client.connect(args.host, args.port, 30)
    client.loop_start()
    interval = 1 / args.rate if args.rate > 0 else 0
    started = time.perf_counter()
    for i in range(args.count):
        event = {
            "eventId": str(uuid4()),
            "eventType": "events.telemetry.normalized",
            "version": "1.0",
            "traceId": str(uuid4()),
            "source": "load-test",
            "occurredAt": now(),
            "sequence": i + 1,
            "payload": {
                "deviceId": f"shelf-sensor-{i % 100:03d}",
                "warehouseId": "wh-001",
                "temperature": 22.5,
                "humidity": 45.1,
                "weight": 80.0,
                "sensedAt": now(),
            },
        }
        client.publish(args.topic, json.dumps(event), qos=1)
        if interval:
            time.sleep(interval)
    elapsed = time.perf_counter() - started
    client.loop_stop()
    client.disconnect()
    print(json.dumps({"count": args.count, "throughputMsgPerSec": round(args.count / elapsed, 2)}, indent=2))


if __name__ == "__main__":
    main()
