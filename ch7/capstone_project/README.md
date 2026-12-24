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

The machine-readable IEC 63278 (AAS) catalog also contains the `assetTypes`
RCA mappings. The importer creates `AssetType`, `TelemetryPattern`,
`FailureMode`, `RootCause`, and `Action` nodes and the relationships queried by
[`rca_tools.py`](../rca_tools.py). Its `MERGE` statements make repeated imports
idempotent.

```bash
cd ch7/capstone_project
python3 -m app.import_aas_to_neo4j app/data/aas_catalog_compact.json
```

The same import runs automatically as the `aas-importer` service during
`docker compose up --build`.
For a manual Cypher import, first load the AAS assets and measures, then run
[`rca_ontology.cypher`](./rca_ontology.cypher) in Neo4j Browser.


## Run

From this directory:

```bash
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

# RCA Ontology Based


equipmentType -> telemetryTag -> TelemetryPattern → FailureMode → RootCause → Action


The pattern engine classifies numeric telemetry sequences into semantic labels:

| Pattern Category | Code Identifier | Example interpretation |
| :--- | :--- | :--- |
| Transient | `STEP_CHANGE`, `DROP`, `RISE` | Sudden or substantial level shift |
| Transient | `SPIKE` | Short-duration extreme outlier |
| Trend | `GRADUAL_DRIFT` | Sustained statistically significant trend |
| Variability | `HIGH_NOISE` | High variability relative to the signal level |
| Signal quality | `FLATLINE` | Signal has negligible variation |
| Frequency | `OSCILLATION` | Dominant periodic component |
| Range | `SATURATION` | Repeated values at an observed maximum or minimum |
| Baseline | `STABLE` | No specific abnormal pattern was detected |

The AAS catalog defines `Pump_1` and `Pump_2` as `CentrifugalPump`, and
`Wind_Turbine_1` as `WindTurbine`. The following three RCA paths use only
telemetry tags present in that catalog. Pattern evidence indicates a candidate
cause and should be confirmed before taking corrective action.

| equipmentType (equipment) | TelemetryTag (TelemetryPattern) | FailureMode | RootCause | Action |
| :--- | :--- | :--- | :--- | :--- |
| `CentrifugalPump` (`Pump_1`, `Pump_2`) | `flow_rate:DROP`, `pressure:DROP`, `vibration:HIGH_NOISE` | Cavitation | Insufficient NPSH margin, often due to restricted suction or elevated fluid temperature | Check suction conditions and NPSH available vs. required; inspect inlet filters and valves. |
| `CentrifugalPump` (`Pump_1`, `Pump_2`) | `flow_rate:DROP`, `pressure:DROP`, `rpm:STABLE` | Flow drop | Restricted or interrupted liquid supply, such as a blocked inlet, closed valve, or low source level | Verify source level, suction path, valves, and pressure readings; distinguish from cavitation before intervention. |
| `WindTurbine` (`Wind_Turbine_1`) | `vibration:HIGH_NOISE`, `oil_level:DROP` | Excessive drivetrain vibration associated with poor lubrication performance | Low or degraded lubricant, or a fault in the lubrication circuit | Check oil level and condition, inspect the lubrication circuit, and review vibration trends. |

The wind-turbine catalog provides `oil_level`, not a direct oil-quality or
viscosity measurement. Confirm lubricant degradation with an oil inspection or
analysis rather than inferring it from vibration and level alone.

The [pump RCA notebook](../A_rca_agent_with_langgraph.ipynb) reads the pump's
`equipmentType` from Neo4j and uses synthetic flow and pressure drops to
exercise the `Flow drop` mapping.