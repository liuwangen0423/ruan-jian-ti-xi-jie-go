#!/usr/bin/env bash
set -euo pipefail

echo "[fault] stopping timescaledb for 10 seconds"
docker compose stop timescaledb
sleep 10
echo "[fault] restarting timescaledb"
docker compose start timescaledb
echo "[fault] database outage drill completed. Services should remain healthy and resume writes when DB is back."
