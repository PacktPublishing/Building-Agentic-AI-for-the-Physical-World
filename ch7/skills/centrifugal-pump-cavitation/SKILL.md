---
name: centrifugal-pump-cavitation
description: Perform evidence-based RCA for cavitation when the asset type is CentrifugalPump and its per-measure telemetry patterns match this skill.
asset_types:
  - CentrifugalPump
failure_mode: Cavitation
measurement_patterns:
  flow_rate:
    - DROP
    - STEP_CHANGE
  pressure:
    - DROP
    - STEP_CHANGE
  vibration:
    - HIGH_NOISE
    - SPIKE
    - OSCILLATION
  temperature:
    - GRADUAL_DRIFT
    - RISE
  rpm:
    - STABLE
---

# Centrifugal Pump Cavitation RCA Skill

## When to select this skill

Select this skill only for an asset whose type is `CentrifugalPump` and when
one or more observed measurement/pattern pairs match the frontmatter map.
`flow_rate` and `pressure` drops or step changes are primary indicators.
`vibration` noise, spikes, or oscillation provide corroborating evidence.
Nominal `rpm` can support a hydraulic explanation when flow or pressure falls
without a corresponding speed reduction. Temperature drift is secondary
evidence only.

A single matching pattern is not enough to confirm cavitation. Stronger
support comes from a flow or discharge-pressure reduction accompanied by
abnormal vibration/noise and an operating context consistent with inadequate
suction conditions. Consider alternative explanations such as a closed valve,
blocked filter, sensor fault, or speed change.

## RCA procedure

1. Confirm asset type and summarize the pump's intended function.
2. List the observed patterns by measurement, with timestamps, values, units,
   window, and signal-quality caveats. Do not merge patterns from different
   measurements into one generic label.
3. Compare the evidence with the selection map. Distinguish primary,
   corroborating, contradictory, and missing evidence.
4. Assess the failure mode: vapor-bubble formation and collapse caused by
   insufficient net positive suction head (NPSH), inlet restriction, excessive
   fluid temperature, or unsuitable operating conditions.
5. Record effects separately from observations. Potential effects include
   reduced flow/head, noise, vibration, impeller erosion, and loss of pump
   performance; mark unobserved effects as potential.
6. Identify existing controls and checks. Request suction/discharge pressure,
   NPSH available versus required, fluid temperature, valve/filter condition,
   and operating point when those data are absent.
7. Compare cavitation with the alternative causes from step 2 and identify
   discriminating evidence for each hypothesis. Do not assign a numerical
   risk score unless a separate, explicitly approved process requires it.
8. Recommend human-reviewed checks of suction pressure and NPSH margin,
   inlet restrictions, fluid temperature, and operating point. State what
   evidence would confirm or reject the hypothesis.

## Required response

Use the common output fields in [`../README.md`](../README.md). State
“cavitation is a candidate, not confirmed” unless direct engineering evidence
confirms it. Include alternative causes, confidence rationale, data gaps, and
the basis for the relative support assigned to cavitation and alternatives.
