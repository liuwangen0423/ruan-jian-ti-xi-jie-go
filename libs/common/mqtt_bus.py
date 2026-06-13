from __future__ import annotations

import json
import logging
from typing import Callable

import paho.mqtt.client as mqtt

from libs.common.config import MQTT_HOST, MQTT_PORT

logger = logging.getLogger(__name__)

MessageHandler = Callable[[str, dict], None]


class MqttBus:
    def __init__(self, client_id: str, subscriptions: list[str] | None = None, on_message: MessageHandler | None = None):
        self.client_id = client_id
        self.subscriptions = subscriptions or []
        self.on_message_handler = on_message
        self.connected = False
        self.client = mqtt.Client(client_id=client_id)
        self.client.on_connect = self._on_connect
        self.client.on_disconnect = self._on_disconnect
        self.client.on_message = self._on_message

    def _on_connect(self, client, userdata, flags, rc):
        self.connected = rc == 0
        logger.info("MQTT connect rc=%s subscriptions=%s", rc, self.subscriptions)
        if self.connected:
            for topic in self.subscriptions:
                client.subscribe(topic, qos=1)

    def _on_disconnect(self, client, userdata, rc):
        self.connected = False
        logger.warning("MQTT disconnected rc=%s", rc)

    def _on_message(self, client, userdata, message):
        if not self.on_message_handler:
            return
        try:
            payload = json.loads(message.payload.decode("utf-8"))
            self.on_message_handler(message.topic, payload)
        except Exception:
            logger.exception("failed to handle MQTT message topic=%s", message.topic)

    def start(self) -> None:
        try:
            self.client.connect_async(MQTT_HOST, MQTT_PORT, keepalive=30)
            self.client.loop_start()
        except Exception:
            logger.exception("failed to start MQTT client")
            self.connected = False

    def publish(self, topic: str, event: dict, qos: int = 1) -> bool:
        try:
            info = self.client.publish(topic, json.dumps(event, ensure_ascii=False), qos=qos)
            info.wait_for_publish(timeout=2)
            return info.rc == mqtt.MQTT_ERR_SUCCESS
        except Exception:
            logger.exception("failed to publish MQTT event topic=%s", topic)
            return False

    def stop(self) -> None:
        try:
            self.client.loop_stop()
            self.client.disconnect()
        except Exception:
            logger.exception("failed to stop MQTT client")
