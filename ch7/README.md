# Chapter 7: Building a Root Cause Analysis (RCA) Agent
## Hands-on Exercises: Ontology-Driven RCA, Data-Driven Pattern Discovery, and Agent Skill Orchestration

This repository contains the practical code labs and exercise suites for **Chapter 7: Building a Root Cause Analysis Agent**. The labs guide you through building a hybrid Industrial AI Agent capable of detecting, comparing, and explaining root-cause hypotheses for centrifugal pump operational anomalies.

---

## Repository & Architecture Overview

The exercises progress from structured semantic knowledge bases to empirical time-series discovery, culminating in an agentic skill framework:

1. **Exercise A (`A_ontology_rca`):** Rule and ontology-based RCA using OWL/RDF, explicit reasoning rules, and Neo4j Cypher to connect pump symptoms, hypotheses, causes, and evidence.
2. **Exercise B (`B_datadriven_pattern_discovery`):** Time-series pattern extraction using Python tools such as `adtk` and `ruptures`.
3. **Exercise C (`C_agentic_skill_library`):** A modular agent skill library that orchestrates data extraction, semantic reasoning, hypothesis comparison, and human-in-the-loop recommendations.

---

## Ontology Model and Telemetry Pattern Architecture

The exercises connect physical assets and telemetry measurements to patterns, failure modes, root causes, and recommended actions.

### Graph Ontology Schema (Neo4j / RDF Core)

```text
                       +---------------------+
                       |   :Asset (Pump)     |
                       |   id: "Pump_1"      |
                       +----------+----------+
                                  |
                           [:HAS_MEASURE]
                                  v
                       +---------------------+
                       |   :Measure          |
                       | (flow_rate, vib...) |
                       +----------+----------+
                                  |
                         [:HAS_PATTERN]
                                  v
+---------------------+  [:MATCHES]  +-------------------------+
|  :TelemetryPattern  |------------->|  :FailureMode            |
|  (e.g., DROP)       |              |  - hypothesis evidence   |
+---------------------+              +------------+------------+
                                                  |
                                           [:CAUSED_BY]
                                                  v
                                     +-------------------------+
                                     |  :RootCause             |
                                     +------------+------------+
                                                  |
                                        [:RECOMMENDS_ACTION]
                                                  v
                                     +-------------------------+
                                     |  :Action                |
                                     +-------------------------+
```

### Supported Telemetry Pattern Taxonomy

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

Patterns are evidence for investigation, not proof of a physical failure.

### Neo4j RCA ontology query

The idempotent ontology and reasoning graph for sudden centrifugal-pump flow
drops is available in [rca_ontology.cypher](./rca_ontology.cypher). It models:

* the symptom `SUDDEN_FLOW_DROP`;
* the candidate hypotheses for a sporadic loss/transient water hammer,
  cavitation, operation outside the pump curve, and dry running;
* supporting and contradictory telemetry patterns;
* physical causes and required confirmation checks.

Run the file in Neo4j Browser or through the Neo4j Python/Cypher driver. The
example explanation query at the end accepts
`$observedPatternCodes`, such as
`["PATTERN_FLOW_DROP", "PATTERN_PRESSURE_SPIKE", "PATTERN_VIB_SPIKE"]`.

## RCA Hypothesis Skills

RCA hypothesis skills are stored in [`skills/`](./skills/). Each `SKILL.md`
describes the asset types it applies to, the patterns to check for each
measurement, and a step-by-step RCA procedure for the agent.

The current pump skills are:

* [Cavitation](./skills/centrifugal-pump-cavitation/SKILL.md)
* [Bearing issue](./skills/centrifugal-pump-bearing-issue/SKILL.md)
* [Generic pump failure](./skills/centrifugal-pump-generic-failure/SKILL.md)

The agent should first filter skills by the asset's `equipmentType` (currently
`CentrifugalPump` for `Pump_1` and `Pump_2`), then compare each skill's
measurement-specific pattern map with the observed telemetry. See the [skill
selection and RCA workflow](./skills/README.md) for the selection rules,
evidence criteria, and expected result format.

---

## Exercise Suite Breakdown

### Exercise 1: Rule and Ontology-Based RCA for Centrifugal Pump Anomalies

* **Objective:** Apply explicit rules over an asset ontology to map telemetry patterns to candidate failure hypotheses and investigate a sudden drop in flow rate.
* **Tech stack:** Neo4j Python driver, Cypher, RDF/OWL semantics, and ontology-backed rule evaluation.
* **Scenario:** `Pump_1` reports intermittent flow drops accompanied by vibration anomalies while RPM may remain nominal.
* **Key tasks:**
  1. Instantiate the Neo4j pump asset ontology.
  2. Encode the RCA relationships and explicit selection rules as graph/semantic rules.
  3. Evaluate hypotheses by asset type and per-measurement pattern evidence.
  4. Compare hypotheses using supporting and contradictory evidence, uncertainty, and the tests needed to confirm or reject each one.

### Exercise 2: Data-Driven Pattern Discovery

* **Objective:** Extend manual pattern assignment with automated time-series analysis.
* **Tech stack:** `adtk`, `ruptures`, `scipy`, and `shap`.
* **Key tasks:**
  1. Process telemetry vectors using level-shift and volatility detection.
  2. Detect timestamps where flow changes occur.
  3. Use feature importance as supplementary evidence, not as a replacement for engineering validation.

### Exercise 3: Building a Skill-Based RCA Agent

* **Objective:** Orchestrate reusable skills to execute an end-to-end RCA.
* **Tech stack:** Python, Pydantic, and LangChain tools.
* **Skills included:**
  * `TelemetryPatternSkill`: Extract semantic patterns from telemetry sequences.
  * `RCA hypothesis skills`: Assess asset-compatible failure hypotheses using individual measurement patterns.
  * `RCA_ExplanationSkill`: Present evidence, uncertainty, and recommendations for human review.
