# RCA Hypothesis Skill Selection and Workflow

Each child directory contains one `SKILL.md` for a failure mode. Its YAML
frontmatter declares the compatible `asset_types` and a `measurement_patterns`
map. Select and use skills as follows:

1. Read the asset's `equipmentType` from the asset catalog or graph. For
   `Pump_1` and `Pump_2`, the type is `CentrifugalPump`.
2. Load only skills whose `asset_types` contain that exact type. Do not select
   a skill because the asset ID happens to contain the word "pump".
3. For each compatible skill, compare each observed measurement independently
   with its `measurement_patterns` entry. The measurement names are telemetry
   tags such as `flow_rate`, `pressure`, `vibration`, `temperature`, and `rpm`.
4. Treat matches as candidate evidence, not diagnoses. Increase confidence
   only when multiple independent measurements and the operating context
   support the same failure mode. Record counter-evidence and missing signals.
5. If no specific mode has sufficient support, use the generic failure skill
   as a triage fallback. Do not use it to turn missing evidence into a confirmed
   root cause.
6. For every candidate, complete the RCA fields below and distinguish observed
   facts from engineering interpretation.

## RCA output required from the agent

Return one record per candidate failure mode with:

* **Asset and function:** asset ID, asset type, and the function being assessed.
* **Failure mode:** what can fail and how the failure presents.
* **Observed effects:** local, system, and operational consequences supported
  by telemetry, alarms, or inspections.
* **Candidate causes:** plausible mechanisms supported by the evidence, with
  alternatives and competing hypotheses.
* **Evidence by measurement:** measurement name, observed pattern, time window,
  values/units, and whether it supports or contradicts the mode.
* **Current controls and evidence gaps:** alarms, inspections, sensors, missing
  data, or sensor-quality concerns.
* **Hypothesis comparison:** summarize which evidence supports or contradicts
  each candidate, and rank candidates only qualitatively (for example, high,
  medium, or low support).
* **Recommended action:** an inspection or mitigation for an authorized human
  to review, plus the evidence that would confirm or reject the hypothesis.
* **Confidence and uncertainty:** explain what is known, inferred, and unknown.

Never claim a failure is confirmed from a pattern label alone. Do not issue
automatic operating commands or bypass site procedures; route safety-critical
recommendations to authorized personnel.

## Skills

* [Centrifugal-pump cavitation](./centrifugal-pump-cavitation/SKILL.md)
* [Centrifugal-pump bearing issue](./centrifugal-pump-bearing-issue/SKILL.md)
* [Centrifugal-pump generic failure](./centrifugal-pump-generic-failure/SKILL.md)
