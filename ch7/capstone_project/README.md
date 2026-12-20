# AIoT Data Flow: Pump and Wind Turbine Assets

This example implements a small industrial telemetry path with Docker Compose:

`pump and turbine simulator -> MQTT/Mosquitto -> InfluxDB connector`

The IEC 63278 Asset Administration Shell (AAS) catalog describes the equipment
hierarchy and is imported separately into Neo4j.

* The simulator publishes measurements for two pumps and one wind turbine via MQTT.
  When a flow-rate anomaly starts on pump 1, it remains active for the next 10 samples.

Pump_ID: Unique identifier for each pump (Integer).
Temperature: Temperature reading of the pump (Float).
Vibration: Vibration intensity measurement of the pump (Float).
Pressure: Pressure level recorded in the pump (Float).
Flow_Rate: Flow rate of the fluid passing through the pump (Float).
RPM: Rotational speed of the pump in revolutions per minute (Float).

* Mosquitto receives telemetry using one topic per asset:

`acme/plant_1/line_1/{pump_1|pump_2|wind_turbine_1}/telemetry`

* Each message is a JSON array. Each measurement uses this payload shape:

```json
[{ 
"name": "pressure", 
"timestamp": "2026-09-17T15:30:00Z", 
"value": 2.4, 
"unit": "bar", 
"quality": "GOOD" 
}]
```

* The InfluxDB connector creates the configured organization and bucket if they
  do not already exist, then stores numeric values in the `industrial_telemetry`
  bucket with UNS components and measurement metadata as tags:

company/plant/line/asset/telemetry

* Neo4j imports the asset hierarchy:

```
ACME Company (Enterprise)
└── Plant_1 (Site)
    └── Line_1 (Area / Production Line)
        │
        ├── Pump_1 (Physical Asset / Equipment)
        │   ├── Identification (Submodel)
        │   │   └── Serial Number
        │   ├── Telemetry & Measures (Submodel)
        │   │   ├── temperature
        │   │   ├── vibration
        │   │   ├── pressure
        │   │   ├── flow_rate
        │   │   └── rpm
        │   ├── Operational Thresholds & Safety Rules (Submodel)
        │   │   ├── Low Pressure
        │   │   └── High Pressure
        │   ├── Maintenance (Submodel)
        │   │   ├── Next Planned Maintenance
        │   │   └── Previous Planned Interval
        │   └── Service Endpoints & Tools (Submodel)
        │       └── Live Data Endpoint (InfluxDB URL)
        │
        ├── Pump_2 (Physical Asset / Equipment)
        │   ├── Identification (Submodel)
        │   │   └── Serial Number
        │   ├── Telemetry & Measures (Submodel)
        │   │   ├── temperature
        │   │   ├── vibration
        │   │   ├── pressure
        │   │   ├── flow_rate
        │   │   └── rpm
        │   ├── Operational Thresholds & Safety Rules (Submodel)
        │   │   ├── Low Pressure
        │   │   └── High Pressure
        │   ├── Maintenance (Submodel)
        │   │   ├── Next Planned Maintenance
        │   │   └── Previous Planned Interval
        │   └── Service Endpoints & Tools (Submodel)
        │       └── Live Data Endpoint (InfluxDB URL)
        │
        └── Wind_Turbine_1 (Physical Asset / Equipment)
            ├── Identification (Submodel)
            │   └── Serial Number
            ├── Telemetry & Measures (Submodel)
            │   ├── generated_power
            │   ├── speed (RPM)
            │   ├── wind_speed
            │   ├── vibration
            │   └── oil_level
            ├── Operational Thresholds & Safety Rules (Submodel)
            │   ├── Low Speed
            │   └── High Speed
            ├── Maintenance (Submodel)
            │   ├── Next Planned Maintenance
            │   └── Previous Planned Interval
            └── Service Endpoints & Tools (Submodel)
                ├── Power-Wind Performance Curve (File / Attachment)
                └── Live Data Endpoint (InfluxDB URL)
```

The graph uses these functional levels:

`Organization -> Plant -> Line -> Equipment -> Measurement`

The MQTT topic is the UNS path `acme/plant_1/line_1/pump_1/telemetry`.

## IEC 63278 (AAS) catalog JSON

The project can also generate a machine-readable asset catalog in IEC 63278 (AAS) format and import it directly into Neo4j.

```bash
cd ch1/aiot_flow
python3 -m app.import_aas_to_neo4j app/data/aas_catalog_compact.json
```


## Run

From this directory:

```bash
cd ch1/aiot_flow
docker compose up --build
```

InfluxDB is available at http://localhost:8086 (`admin` / `adminpassword`).
Neo4j Browser is available at http://localhost:7474 (`neo4j` / `password`).
Jupyter is available at http://localhost:8888, opens at the repository root,
and uses the `JUPYTER_TOKEN` value (default: `password`). Redis is
available on `localhost:6379` and persists data in the `redis-data` volume.
Jupyter containers can connect to Redis using host `redis` and port `6379`.

Set `JUPYTER_TOKEN`, `JUPYTER_PORT`, or `REDIS_PORT` in the environment before
starting Compose to override their defaults.

To clean up
```bash
docker compose down -v --rmi all --remove-orphans
```

## Wind turbine digital twin

`app/wind_turbine_digital_twin.py` estimates generated power using
`P = 0.5 * air_density * swept_area * wind_speed^3 * power_coefficient * efficiency`,
bounded by cut-in/cut-out speed and rated power. Its generic 2 MW defaults are
demonstration assumptions; replace them with the turbine datasheet or measured
power curve for operational use. The result includes generated power and its
ratio to rated power.
