CREATE EXTENSION IF NOT EXISTS timescaledb;

CREATE TABLE IF NOT EXISTS telemetry_readings (
    id BIGSERIAL,
    device_id TEXT NOT NULL,
    warehouse_id TEXT NOT NULL,
    sensed_at TIMESTAMPTZ NOT NULL,
    received_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    temperature DOUBLE PRECISION,
    humidity DOUBLE PRECISION,
    weight DOUBLE PRECISION,
    sequence BIGINT,
    trace_id TEXT,
    PRIMARY KEY (id, sensed_at)
);

SELECT create_hypertable('telemetry_readings', 'sensed_at', if_not_exists => TRUE);

CREATE TABLE IF NOT EXISTS device_shadow (
    device_id TEXT PRIMARY KEY,
    reported_state JSONB NOT NULL DEFAULT '{}'::jsonb,
    desired_state JSONB NOT NULL DEFAULT '{}'::jsonb,
    version BIGINT NOT NULL DEFAULT 0,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS inventory_items (
    sku TEXT NOT NULL,
    warehouse_id TEXT NOT NULL,
    location TEXT NOT NULL DEFAULT 'unknown',
    quantity INTEGER NOT NULL DEFAULT 0,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (sku, warehouse_id, location)
);

CREATE TABLE IF NOT EXISTS alerts (
    alert_id TEXT PRIMARY KEY,
    device_id TEXT NOT NULL,
    warehouse_id TEXT NOT NULL,
    severity TEXT NOT NULL,
    type TEXT NOT NULL,
    message TEXT NOT NULL,
    sensed_at TIMESTAMPTZ,
    alerted_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    latency_ms DOUBLE PRECISION,
    trace_id TEXT
);
