import json
import logging
import threading
from typing import Callable, Optional

import paho.mqtt.client as mqtt

LOGGER = logging.getLogger(__name__)


class MQTTClient:
    """
    Lightweight wrapper around the paho client to ingest IoT sensor readings
    and dispatch pump control commands.
    """

    def __init__(
        self,
        broker_host: str,
        broker_port: int,
        sensor_topic: str,
        command_topic: str,
        on_sensor_payload: Callable[[dict], None],
    ) -> None:
        self.broker_host = broker_host
        self.broker_port = broker_port
        self.sensor_topic = sensor_topic
        self.command_topic = command_topic
        self.on_sensor_payload = on_sensor_payload

        self._client: Optional[mqtt.Client] = None
        self._thread: Optional[threading.Thread] = None
        self._is_running = False

    def start(self) -> None:
        if self._is_running:
            LOGGER.debug("MQTT client already running.")
            return

        LOGGER.info("Starting MQTT client and subscribing to %s", self.sensor_topic)
        self._client = mqtt.Client()
        self._client.on_connect = self._handle_connect
        self._client.on_message = self._handle_message

        self._client.connect(self.broker_host, self.broker_port, keepalive=60)
        self._thread = threading.Thread(target=self._client.loop_forever, daemon=True)
        self._thread.start()
        self._is_running = True

    def stop(self) -> None:
        if not self._is_running or self._client is None:
            return

        LOGGER.info("Stopping MQTT client.")
        self._client.disconnect()
        self._is_running = False

    def publish_command(self, payload: dict) -> None:
        if not self._is_running or self._client is None:
            LOGGER.warning("Attempting to publish when MQTT client not running.")
            return
        message = json.dumps(payload)
        result = self._client.publish(self.command_topic, message, qos=1, retain=False)
        if result.rc != mqtt.MQTT_ERR_SUCCESS:
            LOGGER.error("Failed to publish MQTT message: rc=%s", result.rc)

    # ------------------------------------------------------------------ #
    # Internal callbacks                                                 #
    # ------------------------------------------------------------------ #
    def _handle_connect(self, client: mqtt.Client, userdata, flags, rc) -> None:
        if rc == 0:
            LOGGER.info("Connected to MQTT broker at %s:%s", self.broker_host, self.broker_port)
            client.subscribe(self.sensor_topic, qos=1)
        else:
            LOGGER.error("MQTT connection failed with code %s", rc)

    def _handle_message(self, client: mqtt.Client, userdata, msg: mqtt.MQTTMessage) -> None:
        try:
            payload = json.loads(msg.payload.decode("utf-8"))
            LOGGER.debug("Received MQTT payload: %s", payload)
            self.on_sensor_payload(payload)
        except Exception as exc:  # pylint: disable=broad-except
            LOGGER.exception("Failed to process MQTT payload: %s", exc)


