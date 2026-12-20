---
name: centrifugal-pump-generic-failure
description: Perform fallback RCA triage for an abnormal centrifugal pump when no specific failure-mode skill is adequately supported.
asset_types:
  - CentrifugalPump
failure_mode: Generic failure
measurement_patterns:
  flow_rate:
    - DROP
    - RISE
    - STEP_CHANGE
    - SPIKE
    - FLATLINE
    - SATURATION
    - HIGH_NOISE
    - OSCILLATION
    - GRADUAL_DRIFT
  pressure:
    - DROP
    - RISE
    - STEP_CHANGE
    - SPIKE
    - FLATLINE
    - SATURATION
    - HIGH_NOISE
    - OSCILLATION
    - GRADUAL_DRIFT
  vibration:
    - DROP
    - RISE
    - STEP_CHANGE
    - SPIKE
    - FLATLINE
    - SATURATION
    - HIGH_NOISE
    - OSCILLATION
    - GRADUAL_DRIFT
  temperature:
    - DROP
    - RISE
    - STEP_CHANGE
    - SPIKE
    - FLATLINE
    - SATURATION
    - HIGH_NOISE
    - OSCILLATION
    - GRADUAL_DRIFT
  rpm:
    - DROP
    - RISE
    - STEP_CHANGE
    - SPIKE
    - FLATLINE
    - SATURATION
    - HIGH_NOISE
    - OSCILLATION
    - GRADUAL_DRIFT
---

# Generic Centrifugal Pump RCA Skill

## When to select this skill

Select this skill only for an asset whose type is `CentrifugalPump`. This is a
fallback for abnormal patterns in the listed measurements when the evidence
does not adequately support a more specific skill, such as cavitation or a
bearing issue.

Do not select generic failure merely because the asset is a pump. `STABLE` is
not an abnormal pattern and does not trigger a failure assessment. Before
using this fallback, evaluate all compatible specific failure-mode skills.
The map is intentionally broad; it matches known non-stable patterns but does
not imply a common cause across measurements.

## RCA procedure

1. Confirm asset type, asset function, and the operational symptom that
   initiated the assessment.
2. List each abnormal measurement separately with its pattern, values, units,
   timestamps, analysis window, and sensor-quality status. Do not collapse
   independent signals into one pattern.
3. Check whether a specific failure-mode skill better explains the combined
   evidence. If so, report that skill as the primary candidate and use this
   skill only for unresolved symptoms.
4. Define the generic failure mode narrowly as “unclassified abnormal pump
   condition”; do not invent a specific component failure.
5. Separate observed effects (for example, measured flow loss) from possible
   system effects. List multiple plausible cause categories—mechanical,
   hydraulic, electrical, control, instrumentation, or process—and identify
   evidence for and against each.
6. Assess data quality and missing evidence. Request relevant alarms,
   operating state, maintenance history, and component-specific inspection.
7. Rank the cause categories only by the strength of the evidence currently
   available. Explicitly record confidence, uncertainty, and missing tests.
8. Recommend a prioritized human-led diagnostic inspection based on the
   observed signals. State which measurement or inspection would distinguish
   the competing causes. Do not issue operating commands.

## Required response

Use the common output fields in [`../README.md`](../README.md). Explicitly
label the root cause as unclassified, summarize specific skills already
considered, and report uncertainty, counter-evidence, missing data, and the
basis for the qualitative hypothesis ranking.
