"""Subscribe to UNS MQTT telemetry and write measurements into InfluxDB."""

from __future__ import annotations

import json
import logging
import os
import signal
from threading import Event
import time

import paho.mqtt.client as mqtt
from influxdb_client import InfluxDBClient, Point
from influxdb_client.client.write_api import SYNCHRONOUS

LOGGER = logging.getLogger(__name__)
STOP = Event()


def ensure_bucket_and_org(influx: InfluxDBClient, org_name: str, bucket_name: str) -> str:
    organizations_api = influx.organizations_api()
    organizations = organizations_api.find_organizations(org=org_name)
    LOGGER.info("found %d organizations named %r", len(organizations), org_name)
    organization = (
        organizations[0]
        if organizations
        else organizations_api.create_organization(name=org_name)
    )
    if organization.id is None:
        raise RuntimeError(f"InfluxDB organization {org_name!r} has no ID")

    buckets_api = influx.buckets_api()
    buckets = buckets_api.find_buckets(
        org_id=organization.id,
        name=bucket_name,
    ).buckets
    LOGGER.info("found %d buckets named %r in organization %r", len(buckets), bucket_name,  org_name)
    if not buckets:
        buckets_api.create_bucket(bucket_name=bucket_name, org_id=organization.id)

    return organization.id


def ingest() -> None:
    logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))
    org_name = os.getenv("INFLUX_ORG", "acme")
    bucket = os.getenv("INFLUX_BUCKET", "industrial_telemetry")
    influx = InfluxDBClient(
        url=os.getenv("INFLUX_URL", "http://localhost:8086"),
        token=os.getenv("INFLUX_TOKEN", "acme-dev-token"),
        org=org_name,
    )
    try:
        org = ensure_bucket_and_org(influx, org_name, bucket)
    except Exception as error:
        LOGGER.error("failed to ensure bucket and organization: %s", error)
        org = org_name  # fallback to org name for write_api
        
    write_api = influx.write_api(write_options=SYNCHRONOUS)
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    host = os.getenv("MQTT_HOST", "localhost")
    port = int(os.getenv("MQTT_PORT", "1883"))
    topic_filter = os.getenv("MQTT_TOPIC", "acme/+/+/+/telemetry")

    def on_connect(mqtt_client, _userdata, _flags, reason_code, _properties) -> None:
        if reason_code == 0:
            mqtt_client.subscribe(topic_filter, qos=1)
            LOGGER.info("subscribed to %s", topic_filter)
        else:
            LOGGER.error("MQTT connection failed: %s", reason_code)

    def on_message(_client, _userdata, message) -> None:
        try:
            company, plant, line, asset, stream = message.topic.split("/")
            if stream != "telemetry":
                raise ValueError("topic must end with /telemetry")
            measurements = json.loads(message.payload)
            if not isinstance(measurements, list):
                raise ValueError("telemetry payload must be a JSON array")
            for measurement in measurements:
                point = (
                    Point("telemetry")
                    .tag("company", company)
                    .tag("plant", plant)
                    .tag("line", line)
                    .tag("asset", asset)
                    .tag("metric", str(measurement["name"]))
                    .tag("unit", str(measurement["unit"]))
                    .tag("quality", str(measurement.get("quality", "UNKNOWN")))
                    .field("value", float(measurement["value"]))
                    .time(measurement["timestamp"])
                )
                write_api.write(bucket=bucket, org=org, record=point)
            LOGGER.info("stored %d measurements from %s", len(measurements), message.topic)
        except (KeyError, TypeError, ValueError, json.JSONDecodeError) as error:
            LOGGER.error("invalid telemetry on %s: %s", message.topic, error)

    client.on_connect = on_connect
    client.on_message = on_message
    while not STOP.is_set():
        try:
            client.connect(host, port, keepalive=60)
            break
        except OSError as error:
            LOGGER.warning("MQTT unavailable: %s", error)
            STOP.wait(3)
    else:
        influx.close()
        return

    try:
        client.loop_start()
        while not STOP.wait(1):
            pass
    finally:
        client.loop_stop()
        client.disconnect()
        write_api.close()
        influx.close()


def stop(_signum, _frame) -> None:
    STOP.set()


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    time.sleep(10)  # wait for InfluxDB to be ready
    ingest()