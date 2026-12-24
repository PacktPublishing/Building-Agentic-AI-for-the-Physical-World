// Optional manual ontology import. Import the AAS assets and measures first.
// The AAS importer loads the same mappings from app/data/aas_catalog_compact.json.
// MERGE makes this script safe to run repeatedly.

UNWIND [
  {
    id: "flow_rate:DROP",
    measureTag: "flow_rate",
    code: "DROP",
    description: "Flow rate decreases substantially."
  },
  {
    id: "pressure:DROP",
    measureTag: "pressure",
    code: "DROP",
    description: "Pressure decreases substantially."
  },
  {
    id: "vibration:HIGH_NOISE",
    measureTag: "vibration",
    code: "HIGH_NOISE",
    description: "Vibration variability is abnormally high."
  },
  {
    id: "rpm:STABLE",
    measureTag: "rpm",
    code: "STABLE",
    description: "Pump speed remains approximately constant."
  },
  {
    id: "oil_level:DROP",
    measureTag: "oil_level",
    code: "DROP",
    description: "Measured oil level decreases substantially."
  }
] AS row
MERGE (pattern:TelemetryPattern {id: row.id})
SET pattern.code = row.code,
    pattern.measureTag = row.measureTag,
    pattern.name = row.measureTag + " " + toLower(replace(row.code, "_", " ")),
    pattern.description = row.description
WITH row, pattern
MATCH (asset:Asset)-[:HAS_MEASURE]->(measure:Measure)
WHERE measure.telemetryTag = row.measureTag
MERGE (measure)-[:HAS_PATTERN]->(pattern);

UNWIND [
  {
    equipmentType: "CentrifugalPump",
    failureModeId: "CAVITATION",
    failureModeName: "Cavitation",
    failureModeDescription: "Unstable vapor-bubble formation and collapse caused by insufficient suction pressure or NPSH margin.",
    rootCauseId: "INSUFFICIENT_NPSH",
    rootCauseName: "Insufficient NPSH margin",
    rootCauseDescription: "Suction restriction, low source pressure, or elevated liquid temperature reduces the available NPSH.",
    actionId: "CHECK_NPSH_MARGIN",
    actionName: "Check suction conditions and NPSH margin",
    actionDescription: "Inspect inlet valves and filters, then compare NPSH available with NPSH required."
  },
  {
    equipmentType: "CentrifugalPump",
    failureModeId: "FLOW_DROP",
    failureModeName: "Flow drop",
    failureModeDescription: "Pump delivery falls while rotational speed remains stable.",
    rootCauseId: "RESTRICTED_LIQUID_SUPPLY",
    rootCauseName: "Restricted or interrupted liquid supply",
    rootCauseDescription: "A blocked inlet, closed suction valve, or low source level restricts liquid supply.",
    actionId: "CHECK_LIQUID_SUPPLY",
    actionName: "Check liquid supply",
    actionDescription: "Verify source level, suction path, inlet filters, valve positions, and pressure readings."
  },
  {
    equipmentType: "WindTurbine",
    failureModeId: "DRIVETRAIN_VIBRATION",
    failureModeName: "Excessive drivetrain vibration",
    failureModeDescription: "Drivetrain vibration is elevated alongside a drop in measured oil level.",
    rootCauseId: "POOR_LUBRICATION_PERFORMANCE",
    rootCauseName: "Low or degraded lubricant performance",
    rootCauseDescription: "Insufficient oil level, degraded lubricant, or a lubrication-circuit fault can increase drivetrain vibration.",
    actionId: "INSPECT_TURBINE_LUBRICATION",
    actionName: "Inspect turbine lubrication",
    actionDescription: "Check oil level and condition, inspect the lubrication circuit, and review vibration trends."
  }
] AS row
MERGE (failureMode:FailureMode {id: row.failureModeId})
SET failureMode.code = row.failureModeId,
    failureMode.name = row.failureModeName,
    failureMode.description = row.failureModeDescription,
    failureMode.equipmentType = row.equipmentType
MERGE (rootCause:RootCause {id: row.rootCauseId})
SET rootCause.code = row.rootCauseId,
    rootCause.name = row.rootCauseName,
    rootCause.description = row.rootCauseDescription
MERGE (failureMode)-[:CAUSED_BY]->(rootCause)
MERGE (action:Action {id: row.actionId})
SET action.code = row.actionId,
    action.name = row.actionName,
    action.description = row.actionDescription
MERGE (rootCause)-[:RECOMMENDS_ACTION]->(action);

UNWIND [
  ["CAVITATION", "flow_rate", "DROP", "flow_rate:DROP"],
  ["CAVITATION", "pressure", "DROP", "pressure:DROP"],
  ["CAVITATION", "vibration", "HIGH_NOISE", "vibration:HIGH_NOISE"],
  ["FLOW_DROP", "flow_rate", "DROP", "flow_rate:DROP"],
  ["FLOW_DROP", "pressure", "DROP", "pressure:DROP"],
  ["FLOW_DROP", "rpm", "STABLE", "rpm:STABLE"],
  ["DRIVETRAIN_VIBRATION", "vibration", "HIGH_NOISE", "vibration:HIGH_NOISE"],
  ["DRIVETRAIN_VIBRATION", "oil_level", "DROP", "oil_level:DROP"]
] AS row
MATCH (pattern:TelemetryPattern {id: row[3]})
MATCH (failureMode:FailureMode {id: row[0]})
MERGE (pattern)-[matchRel:MATCHES]->(failureMode)
SET matchRel.measureTag = row[1];
