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


def _json(data: Any) -> str:
    return json.dumps(data, ensure_ascii=False, default=str)


@tool
def get_asset_live_data_period(
    assetid: str,
    measures: list[str] | None = None,
    period: str = "15m",
) -> dict[str, Any] | str:
    """Reads measurement data points for an asset over a recent period.

    Args:
        assetid: InfluxDB 'asset' tag value, for example 'pump_1'.
        measures: 'metric' tag values, for example ['pressure', 'temperature'].
                  If omitted, returns all metrics for the asset.
        period: Lookback duration using InfluxDB duration units (s, m, h, d, w),
                for example '15m' for the last 15 minutes.
    """
    assetid = assetid.strip().lower()
    requested = [item.strip() for item in (measures or [])]

    if not assetid:
        return _json({"error": "assetid is mandatory."})

    if not _INFLUX_TOKEN:
        return _json({
            "error": "Inflcxdb token missing: INFLUXDB_TOKEN.",
            "assetId": assetid,
        })

    if not re.fullmatch(r"[1-9]\d*[smhdw]", period):
        return _json({
            "error": "period must be an InfluxDB duration such as '15m'.",
            "assetId": assetid,
        })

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
  |> range(start: -{period}, stop: now())
  |> filter(fn: (r) => r["_measurement"] == "telemetry")
  |> filter(fn: (r) => r["_field"] == "value")
  |> filter(fn: (r) => r["asset"] == {asset_literal}){metric_filter}
"""
    measurements: dict[tuple[str, str | None], dict[str, Any]] = {}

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
                unit_value = row.get("unit")
                unit = str(unit_value) if unit_value is not None else None
                key = (metric, unit)
                measurement = measurements.setdefault(
                    key,
                    {
                        "name": metric,
                        "unit": unit,
                        "dataPoints": [],
                    },
                )
                timestamp = record.get_time()
                timestamp_text = (
                    timestamp.isoformat()
                    if timestamp is not None
                    else str(row.get("_time"))
                )
                measurement["dataPoints"].append({
                    "value": row.get("_value"),
                    "timestamp": timestamp_text,
                })

    except Exception as exc:
        return _json({
            "error": f"Errore durante la lettura InfluxDB: {exc}",
            "assetId": assetid,
        })

    for measurement in measurements.values():
        measurement["dataPoints"].sort(key=lambda point: point["timestamp"])

    return {
        "assetId": assetid,
        "bucket": _INFLUX_BUCKET,
        "period": period,
        "measurements": sorted(
            measurements.values(),
            key=lambda item: (item["name"].casefold(), item["unit"] or ""),
        ),
    }


LIVE_DATA_TOOLS = [get_asset_live_data_period]