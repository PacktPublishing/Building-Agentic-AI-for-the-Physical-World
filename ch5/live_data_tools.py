"""Tool LangGraph to read last data from InfluxDB."""

from __future__ import annotations

import json
import os
import re
from typing import Any

from influxdb_client import InfluxDBClient
from langchain_core.tools import tool


_INFLUX_URL = os.getenv("INFLUXDB_URL", "http://localhost:8086")
_INFLUX_TOKEN = os.getenv("INFLUXDB_TOKEN", "")
_INFLUX_ORG = os.getenv("INFLUXDB_ORG", "acme")
_INFLUX_BUCKET = os.getenv("INFLUXDB_BUCKET", "industrial_telemetry")
_INFLUX_LOOKBACK = os.getenv("INFLUXDB_LOOKBACK", "30d")
_INFLUX_WINDOW = os.getenv("INFLUXDB_WINDOW", "1m")


def _json(data: Any) -> str:
    return json.dumps(data, ensure_ascii=False, default=str)


@tool
def get_asset_live_data(
    assetid: str,
    measures: list[str] | None = None,
) -> str:
    """Reads the latest aggregated value for an asset and measurement from InfluxDB.

    Args:
        assetid: InfluxDB 'asset' tag value, for example 'pump_1'.
        measures: 'metric' tag values, for example ['pressure', 'temperature'].
                  If omitted, returns all metrics for the asset."
    """
    assetid = assetid.strip().lower()
    requested = [
        item.strip()
        for item in (measures or [])
    ]

    if not assetid:
        return _json({"error": "assetid is mandatory."})

    if not _INFLUX_TOKEN:
        return _json({
            "error": "Influxdb token missing: INFLUXDB_TOKEN.",
            "assetId": assetid,
        })

    duration_pattern = r"\d+[smhdw]"
    if not re.fullmatch(duration_pattern, _INFLUX_LOOKBACK):
        return _json({
            "error": "INFLUXDB_LOOKBACK not validated",
            "assetId": assetid,
        })

    if not re.fullmatch(duration_pattern, _INFLUX_WINDOW):
        return _json({
            "error": "INFLUXDB_WINDOW not valid",
            "assetId": assetid,
        })

    print(requested)

    # json.dumps produce string literals con escaping valido per Flux.
    asset_literal = json.dumps(assetid)
    metric_filter = ""
    if requested:
        metric_conditions = " or ".join(
            f'r["metric"] == {json.dumps(metric)}'
            for metric in requested
        )
        metric_filter = (
            f'\n  |> filter(fn: (r) => {metric_conditions})'
        )

    flux = f"""
from(bucket: {json.dumps(_INFLUX_BUCKET)})
  |> range(start: -{_INFLUX_LOOKBACK}, stop: now())
  |> filter(fn: (r) => r["_measurement"] == "telemetry")
  |> filter(fn: (r) => r["_field"] == "value")
  |> filter(fn: (r) => r["asset"] == {asset_literal}){metric_filter}
  |> aggregateWindow(every: { _INFLUX_WINDOW }, fn: mean, createEmpty: false)
  |> last()
  |> yield(name: "mean")
"""
    print(flux)
    latest: dict[str, dict[str, Any]] = {}

    try:
        with InfluxDBClient(
            url=_INFLUX_URL,
            token=_INFLUX_TOKEN,
            org=_INFLUX_ORG,
        ) as client:
            tables = client.query_api().query(query=flux, org=_INFLUX_ORG)

        for table in tables:
            for record in table.records:
                row = record.values
                metric = row.get("metric")
                if not metric:
                    continue

                metric = str(metric)
                timestamp = record.get_time()
                timestamp_text = (
                    timestamp.isoformat()
                    if timestamp is not None
                    else str(row.get("_time"))
                )

                latest[metric] = {
                    "name": metric,
                    "value": row.get("_value"),
                    "timestamp": timestamp_text,
                    "unit": row.get("unit"),
                }

    except Exception as exc:
        return _json({
            "error": f"Error on InfluxDB: {exc}",
            "assetId": assetid,
        })

    return {
        "assetId": assetid,
        "bucket": _INFLUX_BUCKET,
        "measurements": sorted(
            latest.values(),
            key=lambda item: item["name"].casefold(),
        ),
    }


LIVE_DATA_TOOLS = [get_asset_live_data]