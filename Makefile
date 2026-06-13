COMPOSE=docker compose

.PHONY: up down logs health demo-telemetry demo-alert demo-shadow load-rest load-mqtt fault-broker fault-db

up:
	$(COMPOSE) up --build

down:
	$(COMPOSE) down

logs:
	$(COMPOSE) logs -f

health:
	curl http://localhost:8001/health
	curl http://localhost:8002/health
	curl http://localhost:8003/health

demo-telemetry:
	python scripts/data-gen/generate_telemetry.py --count 5 --rate 2

demo-alert:
	python scripts/data-gen/generate_telemetry.py --count 3 --rate 1 --abnormal

demo-shadow:
	curl -X PATCH http://localhost:8002/v1/devices/shelf-sensor-001/desired -H "Content-Type: application/json" -d '{"firmwareVersion":"1.2.0","reportIntervalSeconds":10}'
	curl http://localhost:8002/v1/devices/shelf-sensor-001/shadow

load-rest:
	python scripts/load-test/run_rest_load.py --count 100 --rate 20

load-mqtt:
	python scripts/load-test/run_mqtt_load.py --count 100 --rate 20

fault-broker:
	bash scripts/fault-injection/broker_outage.sh

fault-db:
	bash scripts/fault-injection/db_outage.sh
