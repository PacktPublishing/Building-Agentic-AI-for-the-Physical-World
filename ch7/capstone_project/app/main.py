"""Compatibility entry point for the MQTT simulator and InfluxDB connector."""

import sys


def main() -> None:
    mode = sys.argv[1] if len(sys.argv) > 1 else "ingest"
    if mode == "simulate":
        from ch0.aiot_flow.app.simulator import simulate

        simulate()
    elif mode == "ingest":
        from ch0.aiot_flow.app.influxdb_connector import ingest

        ingest()
    else:
        raise SystemExit("usage: python -m app.main [simulate|ingest]")


if __name__ == "__main__":
    main()