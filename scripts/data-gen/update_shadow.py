#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import urllib.request

NO_PROXY_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def patch_json(url: str, payload: dict) -> dict:
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="PATCH",
    )
    with NO_PROXY_OPENER.open(req, timeout=10) as resp:
        return json.loads(resp.read().decode("utf-8"))


def get_json(url: str) -> dict:
    with NO_PROXY_OPENER.open(url, timeout=10) as resp:
        return json.loads(resp.read().decode("utf-8"))


def main() -> None:
    parser = argparse.ArgumentParser(description="Update Device Shadow desired state without PowerShell JSON escaping issues.")
    parser.add_argument("--base-url", default="http://127.0.0.1:8002")
    parser.add_argument("--device-id", default="shelf-sensor-001")
    parser.add_argument("--firmware-version", default="1.2.0")
    parser.add_argument("--report-interval-seconds", type=int, default=10)
    parser.add_argument("--threshold-profile", default=None)
    args = parser.parse_args()

    payload = {
        "firmwareVersion": args.firmware_version,
        "reportIntervalSeconds": args.report_interval_seconds,
    }
    if args.threshold_profile:
        payload["thresholdProfile"] = args.threshold_profile

    patch_url = f"{args.base_url}/v1/devices/{args.device_id}/desired"
    shadow_url = f"{args.base_url}/v1/devices/{args.device_id}/shadow"
    updated = patch_json(patch_url, payload)
    shadow = get_json(shadow_url)

    print(json.dumps({"updated": updated, "shadow": shadow}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
