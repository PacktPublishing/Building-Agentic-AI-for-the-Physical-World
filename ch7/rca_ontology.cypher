// RCA ontology for centrifugal-pump sudden flow drops.
// Run once or repeatedly: MERGE operations make the graph idempotent.

// Asset and symptom
MERGE (pump:RCAAsset {code: "CENTRIFUGAL_PUMP"})
  SET pump.name = "Centrifugal pump",
      pump.description = "Industrial centrifugal pump."

MERGE (symptom:RCASymptom {code: "SUDDEN_FLOW_DROP"})
  SET symptom.name = "Sudden intermittent flow drop",
      symptom.description = "Unexpected decrease or interruption of flow during pump operation."

MERGE (pump)-[:HAS_SYMPTOM]->(symptom);

// Evidence patterns
UNWIND [
  ["PATTERN_FLOW_DROP", "flow_rate", "DROP", "Flow decreases substantially."],
  ["PATTERN_FLOW_STEP", "flow_rate", "STEP_CHANGE", "Flow undergoes an abrupt level shift."],
  ["PATTERN_PRESSURE_DROP", "pressure", "DROP", "Discharge or suction pressure decreases."],
  ["PATTERN_PRESSURE_SPIKE", "pressure", "SPIKE", "A short pressure peak suggests a transient hydraulic event."],
  ["PATTERN_PRESSURE_CHANGE", "pressure", "STEP_CHANGE", "Pressure changes abruptly."],
  ["PATTERN_VIB_SPIKE", "vibration", "SPIKE", "Short-duration vibration peak."],
  ["PATTERN_VIB_NOISE", "vibration", "HIGH_NOISE", "Abnormally high vibration variability."],
  ["PATTERN_VIB_OSCILLATION", "vibration", "OSCILLATION", "Periodic vibration behavior."],
  ["PATTERN_TEMP_RISE", "temperature", "GRADUAL_DRIFT", "Temperature rises over time."],
  ["PATTERN_RPM_STABLE", "rpm", "STABLE", "Pump speed remains approximately constant."],
  ["PATTERN_RPM_CHANGE", "rpm", "STEP_CHANGE", "Pump speed changes abruptly."]
] AS row
MERGE (pattern:RCAEvidencePattern {code: row[0]})
  SET pattern.measurement = row[1],
      pattern.pattern = row[2],
      pattern.description = row[3];

// Hypotheses
MERGE (h_waterhammer:RCAHypothesis {code: "SPORADIC_LEAK_WATER_HAMMER"})
  SET h_waterhammer.name = "Sporadic flow loss after water hammer",
      h_waterhammer.description = "A transient pressure surge or sudden valve/pump-state change causes hydraulic transient oscillations and a recurring or intermittent loss of flow.",
      h_waterhammer.status = "candidate";

MERGE (h_cavitation:RCAHypothesis {code: "CAVITATION"})
  SET h_cavitation.name = "Cavitation",
      h_cavitation.description = "Vapor bubbles form and collapse because the available NPSH is insufficient or suction conditions are inadequate.",
      h_cavitation.status = "candidate";

MERGE (h_offcurve:RCAHypothesis {code: "OPERATING_OUTSIDE_PUMP_CURVE"})
  SET h_offcurve.name = "Operation outside the pump curve",
      h_offcurve.description = "The pump operating point is outside the permitted portion of the characteristic curve, causing inadequate or unstable delivery.",
      h_offcurve.status = "candidate";

MERGE (h_dryrun:RCAHypothesis {code: "DRY_RUNNING"})
  SET h_dryrun.name = "Dry running",
      h_dryrun.description = "Insufficient or interrupted liquid supply reaches the impeller, producing overheating and abnormal vibration.",
      h_dryrun.status = "candidate";

MATCH (symptom:RCASymptom {code: "SUDDEN_FLOW_DROP"})
MATCH (h:RCAHypothesis)
WHERE h.code IN [
  "SPORADIC_LEAK_WATER_HAMMER",
  "CAVITATION",
  "OPERATING_OUTSIDE_PUMP_CURVE",
  "DRY_RUNNING"
]
MERGE (symptom)-[:CAN_INDICATE]->(h);

// Candidate evidence: supportStrength is qualitative and does not replace engineering review.
MATCH (h:RCAHypothesis {code: "SPORADIC_LEAK_WATER_HAMMER"})
MATCH (p:RCAEvidencePattern)
WHERE p.code IN [
  "PATTERN_FLOW_DROP",
  "PATTERN_PRESSURE_SPIKE",
  "PATTERN_VIB_SPIKE",
  "PATTERN_RPM_STABLE"
]
CALL (h, p) {
  WITH h, p
  WHERE p.code = "PATTERN_PRESSURE_SPIKE"
  MERGE (h)-[r:SUPPORTS {
    patternCode: p.code,
    strength: "strong"
  }]->(p)
  SET r.reason = "A pressure spike is consistent with a hydraulic transient; it is the key discriminating evidence for water hammer."
  RETURN count(r) AS ignored
}
RETURN count(*) AS waterHammerRulesCreated;

MATCH (h:RCAHypothesis {code: "SPORADIC_LEAK_WATER_HAMMER"})
MATCH (p:RCAEvidencePattern)
WHERE p.code IN ["PATTERN_FLOW_DROP", "PATTERN_VIB_SPIKE", "PATTERN_RPM_STABLE"]
MERGE (h)-[r:SUPPORTS {patternCode: p.code}]->(p)
SET r.strength =
  CASE p.code
    WHEN "PATTERN_FLOW_DROP" THEN "supporting"
    WHEN "PATTERN_VIB_SPIKE" THEN "supporting"
    ELSE "context"
  END,
  r.reason =
  CASE p.code
    WHEN "PATTERN_FLOW_DROP" THEN "Flow loss associated with the transient event."
    WHEN "PATTERN_VIB_SPIKE" THEN "Transient vibration can accompany rapid hydraulic state changes."
    ELSE "Stable RPM does not explain the flow loss through a speed change."
  END;

MATCH (h:RCAHypothesis {code: "CAVITATION"})
MATCH (p:RCAEvidencePattern)
WHERE p.code IN [
  "PATTERN_FLOW_DROP",
  "PATTERN_PRESSURE_DROP",
  "PATTERN_PRESSURE_CHANGE",
  "PATTERN_VIB_NOISE",
  "PATTERN_VIB_OSCILLATION",
  "PATTERN_TEMP_RISE",
  "PATTERN_RPM_STABLE"
]
MERGE (h)-[r:SUPPORTS {patternCode: p.code}]->(p)
SET r.strength =
  CASE p.code
    WHEN "PATTERN_FLOW_DROP" THEN "strong"
    WHEN "PATTERN_PRESSURE_DROP" THEN "strong"
    WHEN "PATTERN_VIB_NOISE" THEN "supporting"
    WHEN "PATTERN_VIB_OSCILLATION" THEN "supporting"
    ELSE "context"
  END,
  r.reason =
  CASE p.code
    WHEN "PATTERN_FLOW_DROP" THEN "Reduced delivery is compatible with cavitation."
    WHEN "PATTERN_PRESSURE_DROP" THEN "Inadequate suction conditions can reduce discharge pressure."
    WHEN "PATTERN_PRESSURE_CHANGE" THEN "Hydraulic instability can accompany cavitation."
    WHEN "PATTERN_VIB_NOISE" THEN "Bubble collapse can cause broadband vibration."
    WHEN "PATTERN_VIB_OSCILLATION" THEN "Cavitation can produce periodic hydraulic vibration."
    WHEN "PATTERN_TEMP_RISE" THEN "Higher temperature can reduce NPSH margin."
    ELSE "Constant RPM makes cavitation more plausible than a speed-change-only explanation."
  END;

MATCH (h:RCAHypothesis {code: "OPERATING_OUTSIDE_PUMP_CURVE"})
MATCH (p:RCAEvidencePattern)
WHERE p.code IN [
  "PATTERN_FLOW_DROP",
  "PATTERN_PRESSURE_DROP",
  "PATTERN_PRESSURE_CHANGE",
  "PATTERN_VIB_OSCILLATION",
  "PATTERN_RPM_CHANGE",
  "PATTERN_RPM_STABLE"
]
MERGE (h)-[r:SUPPORTS {patternCode: p.code}]->(p)
SET r.strength =
  CASE p.code
    WHEN "PATTERN_FLOW_DROP" THEN "strong"
    WHEN "PATTERN_PRESSURE_CHANGE" THEN "supporting"
    WHEN "PATTERN_RPM_CHANGE" THEN "supporting"
    ELSE "context"
  END,
  r.reason =
  CASE p.code
    WHEN "PATTERN_FLOW_DROP" THEN "Delivery outside the permitted operating region can fall abruptly."
    WHEN "PATTERN_PRESSURE_DROP" THEN "The pump may move to an unfavorable operating point."
    WHEN "PATTERN_PRESSURE_CHANGE" THEN "Head/pressure instability is compatible with operation outside the stable region."
    WHEN "PATTERN_VIB_OSCILLATION" THEN "Off-curve operation can create unstable hydraulic behavior."
    WHEN "PATTERN_RPM_CHANGE" THEN "Changing speed shifts the operating point on the pump curve."
    ELSE "Constant RPM does not rule out operation outside the curve."
  END;

MATCH (h:RCAHypothesis {code: "DRY_RUNNING"})
MATCH (p:RCAEvidencePattern)
WHERE p.code IN [
  "PATTERN_FLOW_DROP",
  "PATTERN_FLOW_STEP",
  "PATTERN_PRESSURE_DROP",
  "PATTERN_TEMP_RISE",
  "PATTERN_VIB_NOISE",
  "PATTERN_VIB_OSCILLATION",
  "PATTERN_RPM_STABLE"
]
MERGE (h)-[r:SUPPORTS {patternCode: p.code}]->(p)
SET r.strength =
  CASE p.code
    WHEN "PATTERN_FLOW_DROP" THEN "strong"
    WHEN "PATTERN_FLOW_STEP" THEN "strong"
    WHEN "PATTERN_PRESSURE_DROP" THEN "strong"
    WHEN "PATTERN_TEMP_RISE" THEN "supporting"
    ELSE "context"
  END,
  r.reason =
  CASE p.code
    WHEN "PATTERN_FLOW_DROP" THEN "Loss of liquid delivery is a primary dry-running indicator."
    WHEN "PATTERN_FLOW_STEP" THEN "An abrupt loss of flow can indicate supply interruption."
    WHEN "PATTERN_PRESSURE_DROP" THEN "A loss of suction or liquid charge may reduce pressure."
    WHEN "PATTERN_TEMP_RISE" THEN "Temperature rise can indicate friction and absence of cooling flow."
    WHEN "PATTERN_VIB_NOISE" THEN "Abnormal vibration can result from unstable or unsupported hydraulic operation."
    WHEN "PATTERN_VIB_OSCILLATION" THEN "Hydraulic instability can accompany loss of suction."
    ELSE "Constant RPM does not explain the loss of liquid delivery."
  END;

// Explicit cause nodes connect hypotheses to mechanisms and checks.
UNWIND [
  ["CAUSE_WATER_HAMMER", "SPORADIC_LEAK_WATER_HAMMER", "Sporadic hydraulic loss initiated by water hammer", "Review valve timing, line pressure, transient events, pressure traces, and possible secondary leak locations."],
  ["CAUSE_INLET_RESTRICTION", "CAVITATION", "Insufficient suction conditions or inlet restriction", "Compare suction/discharge pressure, NPSH available and required, temperature, filters, and valve position."],
  ["CAUSE_OPERATING_POINT", "OPERATING_OUTSIDE_PUMP_CURVE", "System resistance or control demand shifts the operating point", "Compare flow, head, RPM, valve position, system curve, and pump curve at the same timestamp."],
  ["CAUSE_LOSS_OF_SUPPLY", "DRY_RUNNING", "Empty source, closed suction valve, blocked inlet, or air ingress", "Verify suction level/pressure, valve position, source availability, and absence of air ingress."]
] AS row
MERGE (cause:RCACause {code: row[0]})
  SET cause.name = row[2],
      cause.check = row[3]
WITH row, cause
MATCH (h:RCAHypothesis {code: row[1]})
MERGE (h)-[:HAS_CAUSE]->(cause);

// Counter-evidence to prevent pattern-only diagnosis.
MATCH (h:RCAHypothesis {code: "CAVITATION"})
MATCH (p:RCAEvidencePattern)
WHERE p.code IN ["PATTERN_RPM_CHANGE", "PATTERN_PRESSURE_SPIKE"]
MERGE (h)-[r:CONTRADICTS {patternCode: p.code}]->(p)
SET r.reason =
  CASE p.code
    WHEN "PATTERN_RPM_CHANGE" THEN "A contemporaneous RPM change may better explain flow and pressure loss."
    ELSE "A hydraulic pressure spike alone is less characteristic of sustained cavitation."
  END;

MATCH (h:RCAHypothesis {code: "OPERATING_OUTSIDE_PUMP_CURVE"})
MATCH (p:RCAEvidencePattern {code: "PATTERN_PRESSURE_SPIKE"})
MERGE (h)-[r:CONTRADICTS {patternCode: p.code}]->(p)
SET r.reason = "A short pressure spike suggests a transient event rather than a sustained operating-point shift.";

MATCH (h:RCAHypothesis {code: "DRY_RUNNING"})
MATCH (p:RCAEvidencePattern {code: "PATTERN_PRESSURE_SPIKE"})
MERGE (h)-[r:CONTRADICTS {patternCode: p.code}]->(p)
SET r.reason = "A sustained pressure loss or flat suction signal is more discriminating than a single pressure spike.";

// Discriminating observations and confirmations
MERGE (check:RCACheck {code: "CHECK_TRANSIENT_PRESSURE_TRACE"})
  SET check.name = "Inspect high-resolution pressure trace",
      check.action = "Compare pressure spikes with valve/pump events and flow losses.";

MERGE (check_cav:RCACheck {code: "CHECK_NPSH_MARGIN"})
  SET check_cav.name = "Evaluate NPSH margin",
      check_cav.action = "Compare NPSH available with NPSH required and verify suction conditions.";

MERGE (check_curve:RCACheck {code: "CHECK_PUMP_OPERATING_POINT"})
  SET check_curve.name = "Plot operating point",
      check_curve.action = "Compare flow, head, RPM, valve position, and pump/system curves.";

MERGE (check_dry:RCACheck {code: "CHECK_SUCTION_SUPPLY"})
  SET check_dry.name = "Verify suction supply",
      check_dry.action = "Check source level, suction valve, inlet blockage, air ingress, and suction pressure.";

MATCH (h:RCAHypothesis {code: "SPORADIC_LEAK_WATER_HAMMER"})
MATCH (check:RCACheck {code: "CHECK_TRANSIENT_PRESSURE_TRACE"})
MERGE (h)-[:REQUIRES_CHECK]->(check);

MATCH (h:RCAHypothesis {code: "CAVITATION"})
MATCH (check:RCACheck {code: "CHECK_NPSH_MARGIN"})
MERGE (h)-[:REQUIRES_CHECK]->(check);

MATCH (h:RCAHypothesis {code: "OPERATING_OUTSIDE_PUMP_CURVE"})
MATCH (check:RCACheck {code: "CHECK_PUMP_OPERATING_POINT"})
MERGE (h)-[:REQUIRES_CHECK]->(check);

MATCH (h:RCAHypothesis {code: "DRY_RUNNING"})
MATCH (check:RCACheck {code: "CHECK_SUCTION_SUPPLY"})
MERGE (h)-[:REQUIRES_CHECK]->(check);

// Example explanation query after the telemetry engine has assigned pattern nodes.
// Replace $assetCode and $observedPatternCodes with real telemetry findings.
/*
MATCH (symptom:RCASymptom {code: "SUDDEN_FLOW_DROP"})-[:CAN_INDICATE]->(h:RCAHypothesis)
MATCH (h)-[r:SUPPORTS]->(p:RCAEvidencePattern)
WHERE p.code IN $observedPatternCodes
OPTIONAL MATCH (h)-[c:CONTRADICTS]->(cp:RCAEvidencePattern)
WHERE cp.code IN $observedPatternCodes
OPTIONAL MATCH (h)-[:HAS_CAUSE]->(cause:RCACause)
OPTIONAL MATCH (h)-[:REQUIRES_CHECK]->(check:RCACheck)
WITH h,
     collect(DISTINCT {pattern: p.code, strength: r.strength, reason: r.reason}) AS supporting,
     collect(DISTINCT {pattern: cp.code, reason: c.reason}) AS contradicting,
     collect(DISTINCT cause {.*}) AS causes,
     collect(DISTINCT check {.*}) AS checks
RETURN h.code AS hypothesis,
       h.name AS name,
       supporting,
       contradicting,
       causes,
       checks
ORDER BY
  size([e IN supporting WHERE e.strength = "strong"]) DESC,
  size(supporting) DESC,
  size(contradicting) ASC;
*/
