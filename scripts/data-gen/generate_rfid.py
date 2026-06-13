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


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://127.0.0.1:8001/v1/rfid-scans")
    parser.add_argument("--count", type=int, default=5)
    parser.add_argument("--direction", choices=["in", "out"], default="in")
    args = parser.parse_args()
    for i in range(args.count):
        payload = {
            "deviceId": "rfid-gate-001",
            "warehouseId": "wh-001",
            "sku": "SKU-APPLE-001",
            "location": "A-01-01",
            "direction": args.direction,
            "quantity": 1,
            "scannedAt": now(),
            "sequence": i + 1,
        }
        req = urllib.request.Request(
            args.url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json", "X-Device-Id": payload["deviceId"], "X-Device-Signature": "demo-signature"},
            method="POST",
        )
        with NO_PROXY_OPENER.open(req, timeout=5) as resp:
            print(resp.status, resp.read().decode("utf-8"))
        time.sleep(0.2)


if __name__ == "__main__":
    main()
