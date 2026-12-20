"""Publish simulated pump and wind-turbine telemetry over MQTT."""

from __future__ import annotations

import json
import logging
import os
import random
import signal
from datetime import datetime, timezone
from threading import Event

import paho.mqtt.client as mqtt

from ch0.aiot_flow.app.wind_turbine_digital_twin import calculate_wind_power
from ch0.aiot_flow.app.pump_digital_twin import calculate_pump_output_flow
LOGGER = logging.getLogger(__name__)
STOP = Event()


FLOW_RATE_ANOMALY_PROBABILITY = 0.1
FLOW_RATE_ANOMALY_OFFSET = (15.0, 10.0)
FLOW_RATE_ANOMALY_DURATION_SAMPLES = 10


class AnomalyState:
    """Keep an anomaly active for a fixed number of samples after it starts."""

    def __init__(self, duration_samples: int) -> None:
        if duration_samples < 1:
            raise ValueError("duration_samples must be at least 1")
        self._duration_samples = duration_samples
        self._remaining_samples = 0

    def should_inject(self, probability: float) -> bool:
        if self._remaining_samples:
            self._remaining_samples -= 1
            return True
        if random.random() < probability:
            self._remaining_samples = self._duration_samples
            return True
        return False


FLOW_RATE_ANOMALY_STATE = AnomalyState(FLOW_RATE_ANOMALY_DURATION_SAMPLES)


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _measurement(name: str, value: float, unit: str, timestamp: str) -> dict:
    return {
        "name": name,
        "timestamp": timestamp,
        "value": round(value, 3),
        "unit": unit,
        "quality": "GOOD",
    }


def build_pump_payload(pump_id: int, anomalous=False) -> list[dict]:
    """Build pump measurements, occasionally adding a negative flow-rate anomaly."""
    timestamp = now_iso()
    measurements = []

    PUMP_METRICS = {
        "temperature": ("degC", 65.0, 4.0),
        "vibration": ("mm/s", 2.0, 0.5),
        "pressure": ("bar", 2.4, 0.2),
        "flow_rate": ("m3/h", 24.0, 2.0),
        "rpm": ("rpm", 1450.0, 35.0),
    }

    temperature = random.gauss(PUMP_METRICS["temperature"][1], PUMP_METRICS["temperature"][2])
    pressure = random.gauss(PUMP_METRICS["pressure"][1], PUMP_METRICS["pressure"][2])
    rpm = random.gauss(PUMP_METRICS["rpm"][1], PUMP_METRICS["rpm"][2])
    flow_rate = calculate_pump_output_flow(
        temperature_c=temperature,
        pressure_bar=pressure,
        rpm=rpm,
        displacement_cm3_per_rev=15.0,
        leakage_coefficient=0.05,
    )

    # anomalous
    if anomalous and FLOW_RATE_ANOMALY_STATE.should_inject(FLOW_RATE_ANOMALY_PROBABILITY):
        LOGGER.warning("==>Anomalous flow rate for pump %d: %.2f -> " ,pump_id, flow_rate)
        flow_rate -= abs(random.gauss(*FLOW_RATE_ANOMALY_OFFSET))
       

    measurements.append(_measurement("temperature", temperature, "degC", timestamp))
    measurements.append(_measurement("pressure", pressure, "bar", timestamp))
    measurements.append(_measurement("rpm", rpm, "rpm", timestamp))
    measurements.append(_measurement("flow_rate", flow_rate, "m3/h", timestamp))
    return measurements


def build_wind_turbine_payload(turbine_id: int) -> list[dict]:
    """Build the documented turbine telemetry using the wind-power twin."""
    timestamp = now_iso()
    wind_speed = max(0.0, random.gauss(12.0, 2.0))
    power = calculate_wind_power(wind_speed)
    return [
        _measurement("generated_power", power["generated_power_kw"], "kW", timestamp),
        _measurement("speed", random.gauss(15.0, 1.5), "rpm", timestamp),
        _measurement("vibration", random.gauss(3.0, 0.6), "mm/s", timestamp),
        _measurement("oil_level", random.gauss(85.0, 4.0), "%", timestamp),
        _measurement("wind_speed", wind_speed, "m/s", timestamp),
    ]


def connect_mqtt(host: str, port: int) -> mqtt.Client:
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    while not STOP.is_set():
        try:
            client.connect(host, port, keepalive=60)
            return client
        except OSError as error:
            LOGGER.warning("MQTT unavailable: %s", error)
            STOP.wait(3)
    raise RuntimeError("stopped before MQTT connection")


def simulate() -> None:
    logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))
    client = connect_mqtt(os.getenv("MQTT_HOST", "localhost"), int(os.getenv("MQTT_PORT", "1883")))
    client.loop_start()
    root = os.getenv("MQTT_TOPIC_ROOT", "acme/plant_1/line_1")
    interval = float(os.getenv("SIMULATOR_INTERVAL_SECONDS", "60"))
    LOGGER.info("publishing two pumps and one wind turbine below %s", root)
    try:
        while not STOP.is_set():
            samples = [
                (f"{root}/pump_1/telemetry", build_pump_payload(1, True)),
                (f"{root}/pump_2/telemetry", build_pump_payload(2, False)),
                (f"{root}/wind_turbine_1/telemetry", build_wind_turbine_payload(1)),
            ]
            for topic, payload in samples:
                result = client.publish(topic, json.dumps(payload), qos=1)
                if result.rc != mqtt.MQTT_ERR_SUCCESS:
                    LOGGER.warning("failed to publish telemetry to %s", topic)
            STOP.wait(interval)
    finally:
        client.loop_stop()
        client.disconnect()


def stop(_signum, _frame) -> None:
    STOP.set()


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    simulate()