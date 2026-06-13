#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import statistics
import time
import urllib.request

NO_PROXY_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))
from datetime import datetime, timezone


def now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def percentile(values: list[float], p: float) -> float:
    if not values:
        return 0.0
    values = sorted(values)
    idx = min(len(values) - 1, int(len(values) * p / 100))
    return values[idx]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://127.0.0.1:8001/v1/telemetry")
    parser.add_argument("--count", type=int, default=100)
    parser.add_argument("--rate", type=float, default=20)
    args = parser.parse_args()
    latencies, failures = [], 0
    interval = 1 / args.rate if args.rate > 0 else 0
    started = time.perf_counter()
    for i in range(args.count):
        payload = {
            "deviceId": f"shelf-sensor-{i % 20:03d}",
            "warehouseId": "wh-001",
            "temperature": 22.5,
            "humidity": 45.1,
            "weight": 80.0,
            "sensedAt": now(),
            "sequence": i + 1,
        }
        req = urllib.request.Request(
            args.url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json", "X-Device-Id": payload["deviceId"], "X-Device-Signature": "demo-signature"},
            method="POST",
        )
        t0 = time.perf_counter()
        try:
            with NO_PROXY_OPENER.open(req, timeout=5) as resp:
                resp.read()
                if resp.status >= 300:
                    failures += 1
        except Exception:
            failures += 1
        latencies.append((time.perf_counter() - t0) * 1000)
        if interval:
            time.sleep(interval)
    elapsed = time.perf_counter() - started
    print(json.dumps({
        "count": args.count,
        "failures": failures,
        "throughputMsgPerSec": round(args.count / elapsed, 2),
        "avgLatencyMs": round(statistics.mean(latencies), 2) if latencies else 0,
        "p95LatencyMs": round(percentile(latencies, 95), 2),
        "p99LatencyMs": round(percentile(latencies, 99), 2),
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
