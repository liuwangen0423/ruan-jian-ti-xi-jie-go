#!/usr/bin/env python3
from __future__ import annotations

import json
import subprocess
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RESULT_PATH = ROOT / "docs" / "05_evidence" / "run-results" / "fault-injection-result.json"
NO_PROXY_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def run_cmd(args: list[str]) -> dict:
    started = time.perf_counter()
    proc = subprocess.run(args, cwd=ROOT, capture_output=True, text=True)
    return {
        "command": " ".join(args),
        "returncode": proc.returncode,
        "durationSeconds": round(time.perf_counter() - started, 2),
        "stdout": proc.stdout.strip(),
        "stderr": proc.stderr.strip(),
    }


def get_json(url: str, timeout: float = 5) -> dict:
    with NO_PROXY_OPENER.open(url, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def post_json(url: str, payload: dict, timeout: float = 5) -> dict:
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
    with NO_PROXY_OPENER.open(req, timeout=timeout) as resp:
        body = json.loads(resp.read().decode("utf-8"))
        body["httpStatus"] = resp.status
        return body


def telemetry_payload(device_id: str, sequence: int, abnormal: bool = True) -> dict:
    return {
        "deviceId": device_id,
        "warehouseId": "wh-001",
        "temperature": 45.0 if abnormal else 22.5,
        "humidity": 85.0 if abnormal else 45.1,
        "weight": 3.0 if abnormal else 80.0,
        "sensedAt": now(),
        "sequence": sequence,
    }


def wait_for(predicate, timeout_seconds: float, interval: float = 1.0):
    deadline = time.perf_counter() + timeout_seconds
    last = None
    while time.perf_counter() < deadline:
        try:
            last = predicate()
            if last:
                return True, last
        except Exception as exc:  # noqa: BLE001 - capture evidence, do not abort wait early
            last = {"error": str(exc)}
        time.sleep(interval)
    return False, last


def matching_alerts(device_id: str) -> list[dict]:
    alerts = get_json("http://127.0.0.1:8003/v1/alerts").get("items", [])
    return [a for a in alerts if a.get("deviceId") == device_id]


def wait_for_alert_count(device_id: str, expected_count: int, timeout_seconds: float = 45) -> tuple[bool, list[dict]]:
    def enough_alerts():
        matches = matching_alerts(device_id)
        return matches if len(matches) >= expected_count else None

    ok, matches = wait_for(enough_alerts, timeout_seconds, 1)
    if ok and isinstance(matches, list):
        return True, matches
    return False, matching_alerts(device_id)


def send_probe_until_alerts(prefix: str, attempts: int = 5, wait_seconds: int = 30) -> dict:
    probes = []
    for attempt in range(1, attempts + 1):
        device_id = f"{prefix}-{int(time.time())}-{attempt}"
        sequence = int(time.time() * 1000)
        probe = {
            "attempt": attempt,
            "deviceId": device_id,
            "sequence": sequence,
            "postResult": post_json("http://127.0.0.1:8001/v1/telemetry", telemetry_payload(device_id, sequence)),
        }
        ready, alerts = wait_for_alert_count(device_id, 3, wait_seconds)
        probe["matchedAlertsReady"] = ready
        probe["matchedAlertCount"] = len(alerts)
        probe["matchedAlerts"] = alerts
        probes.append(probe)
        if ready:
            return {"ready": True, "attempts": probes}
        time.sleep(2)
    return {"ready": False, "attempts": probes}


def main() -> None:
    result: dict = {
        "runAt": now(),
        "environment": {
            "workingDirectory": str(ROOT),
            "composeProject": "iot-warehouse",
            "services": ["service-a", "service-b", "service-c", "mqtt-broker", "timescaledb"],
        },
    }

    # Baseline health
    result["baselineHealth"] = {
        "serviceA": get_json("http://127.0.0.1:8001/health"),
        "serviceB": get_json("http://127.0.0.1:8002/health"),
        "serviceC": get_json("http://127.0.0.1:8003/health"),
    }

    # Scenario 1: MQTT broker outage and outbox replay
    broker_device = f"shelf-sensor-broker-fault-{int(time.time())}"
    broker_sequence = int(time.time() * 1000)
    broker: dict = {"deviceId": broker_device, "startSequence": broker_sequence}
    broker["stopBroker"] = run_cmd(["docker", "compose", "stop", "mqtt-broker"])

    def broker_down():
        h = get_json("http://127.0.0.1:8001/health")
        return h if h.get("mqttConnected") is False else None

    down_ok, down_health = wait_for(broker_down, 12, 1)
    broker["brokerDownObserved"] = down_ok
    broker["healthDuringOutageBeforeSend"] = down_health or get_json("http://127.0.0.1:8001/health")

    broker["postResultsDuringOutage"] = []
    for i in range(3):
        broker["postResultsDuringOutage"].append(
            post_json("http://127.0.0.1:8001/v1/telemetry", telemetry_payload(broker_device, broker_sequence + i))
        )
    broker["healthDuringOutageAfterSend"] = get_json("http://127.0.0.1:8001/health")
    broker["startBroker"] = run_cmd(["docker", "compose", "start", "mqtt-broker"])
    recovery_started = time.perf_counter()

    def outbox_empty():
        h = get_json("http://127.0.0.1:8001/health")
        return h if h.get("mqttConnected") is True and h.get("outboxPending") == 0 else None

    recovered, recovered_health = wait_for(outbox_empty, 45, 1)
    broker["recovered"] = recovered
    broker["recoverySeconds"] = round(time.perf_counter() - recovery_started, 2) if recovered else None
    broker["healthAfterRecovery"] = recovered_health or get_json("http://127.0.0.1:8001/health")
    broker_alerts_ready, broker_alerts = wait_for_alert_count(broker_device, 9, 60)
    broker["matchedAlertsReady"] = broker_alerts_ready
    broker["matchedAlertCount"] = len(broker_alerts)
    broker["matchedAlerts"] = broker_alerts
    broker["pass"] = (
        broker["brokerDownObserved"]
        and all(x.get("httpStatus") == 202 and x.get("accepted") is True and x.get("queuedInOutbox") is True for x in broker["postResultsDuringOutage"])
        and broker["healthDuringOutageAfterSend"].get("outboxPending", 0) >= 3
        and broker["recovered"]
        and broker["healthAfterRecovery"].get("outboxPending") == 0
        and broker["matchedAlertsReady"]
    )
    result["brokerOutage"] = broker

    # Scenario 2: TimescaleDB outage with MQTT path continuing
    db_device = f"shelf-sensor-db-fault-{int(time.time())}"
    db_sequence = int(time.time() * 1000)
    db: dict = {"deviceId": db_device, "sequence": db_sequence}
    db["stopDb"] = run_cmd(["docker", "compose", "stop", "timescaledb"])
    time.sleep(3)
    db["healthDuringDbOutageBeforeSend"] = {
        "serviceA": get_json("http://127.0.0.1:8001/health"),
        "serviceC": get_json("http://127.0.0.1:8003/health"),
    }
    db["postResultDuringDbOutage"] = post_json("http://127.0.0.1:8001/v1/telemetry", telemetry_payload(db_device, db_sequence))
    db_alerts_ready, db_alerts = wait_for_alert_count(db_device, 3, 60)
    db["matchedAlertsReadyDuringDbOutage"] = db_alerts_ready
    db["matchedAlertCountDuringDbOutage"] = len(db_alerts)
    db["matchedAlertsDuringDbOutage"] = db_alerts
    db["startDb"] = run_cmd(["docker", "compose", "start", "timescaledb"])

    def db_back():
        h1 = get_json("http://127.0.0.1:8001/health")
        h3 = get_json("http://127.0.0.1:8003/health")
        return {"serviceA": h1, "serviceC": h3} if h1.get("status") == "ok" and h3.get("status") == "ok" else None

    db_recovered, db_health_after = wait_for(db_back, 30, 1)
    db["recovered"] = db_recovered
    db["healthAfterDbRecovery"] = db_health_after or db["healthDuringDbOutageBeforeSend"]
    db["pass"] = (
        db["postResultDuringDbOutage"].get("httpStatus") == 202
        and db["postResultDuringDbOutage"].get("accepted") is True
        and db["postResultDuringDbOutage"].get("queuedInOutbox") is False
        and db["matchedAlertsReadyDuringDbOutage"]
        and db_recovered
    )
    result["dbOutage"] = db

    # Stabilization probe: after restarting infrastructure, confirm service-c is actively consuming again.
    result["postRecoveryProbe"] = send_probe_until_alerts("shelf-sensor-post-recovery-probe", attempts=5, wait_seconds=20)

    # Scenario 3: duplicate event idempotency
    dup_device = f"shelf-sensor-dup-{int(time.time())}"
    dup_sequence = int(time.time() * 1000)
    duplicate: dict = {"deviceId": dup_device, "sequence": dup_sequence}
    duplicate["postResults"] = []
    for _ in range(3):
        duplicate["postResults"].append(
            post_json("http://127.0.0.1:8001/v1/telemetry", telemetry_payload(dup_device, dup_sequence))
        )
        time.sleep(0.5)
    dup_alerts_ready, dup_alerts = wait_for_alert_count(dup_device, 3, 60)
    duplicate["matchedAlertsReady"] = dup_alerts_ready
    duplicate["matchedAlertCount"] = len(dup_alerts)
    duplicate["matchedAlerts"] = dup_alerts
    duplicate["pass"] = (
        all(x.get("httpStatus") == 202 and x.get("accepted") is True for x in duplicate["postResults"])
        and duplicate["matchedAlertsReady"]
        and duplicate["matchedAlertCount"] == 3
    )
    result["duplicateEvent"] = duplicate

    result["summary"] = {
        "brokerOutagePass": broker["pass"],
        "dbOutagePass": db["pass"],
        "duplicateEventPass": duplicate["pass"],
        "allPass": broker["pass"] and db["pass"] and duplicate["pass"],
    }
    RESULT_PATH.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result["summary"], ensure_ascii=False, indent=2))
    print(str(RESULT_PATH))


if __name__ == "__main__":
    main()
