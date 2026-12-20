---
name: centrifugal-pump-bearing-issue
description: Perform evidence-based RCA for a centrifugal-pump bearing issue using patterns mapped to each telemetry measurement.
asset_types:
  - CentrifugalPump
failure_mode: Bearing issue
measurement_patterns:
  vibration:
    - GRADUAL_DRIFT
    - HIGH_NOISE
    - OSCILLATION
    - SPIKE
  temperature:
    - GRADUAL_DRIFT
    - RISE
  rpm:
    - OSCILLATION
  flow_rate:
    - DROP
  pressure:
    - DROP
---

# Centrifugal Pump Bearing Issue RCA Skill

## When to select this skill

Select this skill only for an asset whose type is `CentrifugalPump` and when
one or more observed measurement/pattern pairs match the frontmatter map.
Vibration trends/noise/oscillation are the primary indicators. A gradual
temperature rise corroborates a bearing-friction hypothesis. RPM oscillation,
or later flow/pressure drops, is supporting evidence but is not specific to a
bearing fault.

Give more weight to persistent or worsening vibration and temperature patterns
than to a single isolated spike. Consider alternatives such as misalignment,
imbalance, looseness, resonance, lubrication-system problems, sensor mounting
or sensor failure, and changing load/speed.

## RCA procedure

1. Confirm asset type and summarize the pump's intended function.
2. Build an evidence table with a separate row for each measurement/pattern
   pair, including values, units, timestamps, duration, and signal quality.
3. Compare evidence to the selection map. Identify primary vibration evidence,
   temperature corroboration, counter-evidence, and measurements not available.
4. Assess the failure mode: bearing wear, inadequate lubrication, lubricant
   contamination, or bearing damage causing friction, heat, and vibration.
5. Record observed effects separately from possible effects. Potential effects
   include increasing vibration/temperature, shaft damage, degraded pump
   availability, and eventual bearing failure.
6. Check for maintenance and operating context: lubrication history, bearing
   inspections, alignment, load, and speed. Request missing measurements rather
   than assuming them.
7. Compare bearing damage with competing mechanical and sensor hypotheses.
   Identify discriminating evidence such as a vibration spectrum, lubricant
   condition, alignment measurements, or bearing clearance.
8. Recommend authorized inspection of vibration spectrum/trend, temperature,
   lubricant condition, alignment, and bearing clearance. Specify evidence
   that could confirm or rule out the mode.

## Required response

Use the common output fields in [`../README.md`](../README.md). State that a
bearing issue is a candidate, not a confirmed diagnosis, unless inspection or
other direct evidence confirms it. Explain competing mechanical and sensor
hypotheses, uncertainty, missing data, and whether scores are provisional.
