#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import time
import urllib.request

NO_PROXY_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))
from datetime import datetime, timezone


def now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def post(url: str, payload: dict) -> None:
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "X-Device-Id": payload["deviceId"],
            "X-Device-Signature": "demo-signature",
        },
        method="POST",
    )
    with NO_PROXY_OPENER.open(req, timeout=5) as resp:
        print(resp.status, resp.read().decode("utf-8"))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://127.0.0.1:8001/v1/telemetry")
    parser.add_argument("--device-id", default="shelf-sensor-001")
    parser.add_argument("--count", type=int, default=10)
    parser.add_argument("--rate", type=float, default=5, help="messages per second")
    parser.add_argument("--start-sequence", type=int, default=None, help="defaults to current epoch milliseconds for demo-safe uniqueness")
    parser.add_argument("--abnormal", action="store_true")
    args = parser.parse_args()
    interval = 1 / args.rate if args.rate > 0 else 0
    start_sequence = args.start_sequence if args.start_sequence is not None else int(time.time() * 1000)
    for i in range(args.count):
        payload = {
            "deviceId": args.device_id,
            "warehouseId": "wh-001",
            "temperature": 45.0 if args.abnormal else 22.5,
            "humidity": 85.0 if args.abnormal else 45.1,
            "weight": 3.0 if args.abnormal else 80.0,
            "sensedAt": now(),
            "sequence": start_sequence + i,
        }
        post(args.url, payload)
        if interval:
            time.sleep(interval)


if __name__ == "__main__":
    main()
