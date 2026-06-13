#!/usr/bin/env bash
set -euo pipefail

echo "[fault] stopping mqtt-broker for 10 seconds"
docker compose stop mqtt-broker
sleep 10
echo "[fault] restarting mqtt-broker"
docker compose start mqtt-broker
echo "[fault] broker outage drill completed. Check http://localhost:8001/health for outboxPending and service logs for replay."
