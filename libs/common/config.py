import os


def env(name: str, default: str) -> str:
    return os.getenv(name, default)


SERVICE_NAME = env("SERVICE_NAME", "warehouse-service")
MQTT_HOST = env("MQTT_HOST", "localhost")
MQTT_PORT = int(env("MQTT_PORT", "1883"))
DATABASE_URL = env("DATABASE_URL", "")
OUTBOX_PATH = env("OUTBOX_PATH", "runtime/outbox.jsonl")
DEMO_DEVICE_SECRET = env("DEMO_DEVICE_SECRET", "demo-secret")
