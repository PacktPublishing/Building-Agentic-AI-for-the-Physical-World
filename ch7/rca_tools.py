"""Root-cause ranking over the Neo4j telemetry-pattern ontology."""

from __future__ import annotations

from typing import Any

from langchain_core.tools import tool

from asset_tools import _graph


_FAILURE_MODE_QUERY = """
MATCH (failureMode:FailureMode)-[:APPLIES_TO]->(assetType:AssetType)
WHERE $asset_type IS NULL OR assetType.id = $asset_type
OPTIONAL MATCH (pattern:TelemetryPattern)-[matchRel:MATCHES]->(failureMode)
WHERE matchRel.assetType = assetType.id
WITH failureMode, assetType,
     collect(DISTINCT CASE
         WHEN pattern IS NULL THEN null
         ELSE {
             id: pattern.id,
             telemetryTag: matchRel.measureTag,
             code: pattern.code
         }
     END) AS conditions
OPTIONAL MATCH (failureMode)-[:CAUSED_BY]->(rootCause:RootCause)
OPTIONAL MATCH (rootCause)-[:RECOMMENDS_ACTION]->(action:Action)
RETURN properties(failureMode) AS failureMode,
       assetType.id AS assetType,
       conditions,
       collect(DISTINCT properties(rootCause)) AS rootCauses,
       collect(DISTINCT properties(action)) AS actions
"""


def _normalize_telemetry_patterns(
    telemetry_patterns: list[dict[str, str] | str],
) -> set[tuple[str, str]]:
    if not isinstance(telemetry_patterns, list):
        raise ValueError("'telemetry_patterns' must be a list.")

    normalized = set()
    for item in telemetry_patterns:
        measure_tag: str | None = None
        pattern_code: str | None = None

        if isinstance(item, str):
            if ":" not in item:
                raise ValueError(
                    "Pattern strings must use 'telemetryTag:PATTERN' "
                    "to disambiguate measure types."
                )
            measure_tag, pattern_code = item.split(":", 1)
        elif isinstance(item, dict):
            raw_id = item.get("id")
            if isinstance(raw_id, str) and ":" in raw_id:
                id_tag, id_pattern = raw_id.split(":", 1)
            else:
                id_tag, id_pattern = None, None

            measure_tag = (
                item.get("telemetryTag")
                or item.get("measureTag")
                or item.get("measurement")
                or id_tag
            )
            pattern_code = (
                item.get("pattern")
                or item.get("code")
                or id_pattern
            )
        else:
            raise ValueError(
                "Each telemetry pattern must be a qualified string or object."
            )

        if not isinstance(measure_tag, str) or not measure_tag.strip():
            raise ValueError(
                "Each telemetry pattern must include a telemetryTag."
            )
        if not isinstance(pattern_code, str) or not pattern_code.strip():
            raise ValueError("Each telemetry pattern must include a code.")

        normalized.add((measure_tag.strip(), pattern_code.strip()))

    return normalized


def _rank_candidates(
    observed_patterns: set[tuple[str, str]],
    candidates: list[dict[str, Any]],
) -> dict[str, Any]:
    ranked = []

    for candidate in candidates:
        conditions = {
            (condition["telemetryTag"], condition["code"])
            for condition in candidate.get("conditions", [])
            if isinstance(condition, dict)
            and isinstance(condition.get("telemetryTag"), str)
            and isinstance(condition.get("code"), str)
        }
        if not conditions:
            continue

        matched = sorted(conditions & observed_patterns)
        if not matched:
            continue

        rate_percent = round(len(matched) / len(conditions) * 100, 2)
        failure_mode = candidate["failureMode"]
        root_causes = sorted(
            (
                cause
                for cause in candidate.get("rootCauses", [])
                if isinstance(cause, dict)
            ),
            key=lambda cause: cause.get("code", ""),
        )
        actions = sorted(
            (
                action
                for action in candidate.get("actions", [])
                if isinstance(action, dict)
            ),
            key=lambda action: action.get("code", ""),
        )

        ranked.append(
            {
                "assetType": candidate["assetType"],
                "failureMode": failure_mode,
                "ratePercent": rate_percent,
                "matchedConditionCount": len(matched),
                "totalConditionCount": len(conditions),
                "matchedPatterns": [
                    {"telemetryTag": tag, "pattern": code}
                    for tag, code in matched
                ],
                "rootCause": root_causes[0] if root_causes else None,
                "actions": actions,
            }
        )

    if not ranked:
        return {
            "assetType": None,
            "failureMode": None,
            "ratePercent": 0.0,
            "matchedConditionCount": 0,
            "totalConditionCount": 0,
            "matchedPatterns": [],
            "rootCause": None,
            "actions": [],
        }

    ranked.sort(
        key=lambda result: (
            -result["ratePercent"],
            -result["matchedConditionCount"],
            result["assetType"],
            result["failureMode"].get("code", ""),
        )
    )
    return ranked[0]


@tool
def rank_failure_mode(
    telemetry_patterns: list[dict[str, str] | str],
    asset_type: str | None = None,
) -> dict[str, Any]:
    """Return the best-matching failure mode, root cause, and actions.

    Patterns must be measure-qualified, for example
    ``{"telemetryTag": "pressure", "pattern": "SPIKE"}`` or
    ``"pressure:SPIKE"``. ``asset_type`` can restrict matching to an
    equipment type such as ``CentrifugalPump`` or ``WindTurbine``.

    The returned rate is the percentage of that failure mode's configured
    measure-pattern conditions present in the input.
    """
    observed_patterns = _normalize_telemetry_patterns(telemetry_patterns)
    if asset_type is not None and (
        not isinstance(asset_type, str) or not asset_type.strip()
    ):
        raise ValueError("'asset_type' must be a non-empty string or None.")

    if not observed_patterns:
        return _rank_candidates(observed_patterns, [])

    candidates = _graph().query(
        _FAILURE_MODE_QUERY,
        params={
            "asset_type": asset_type.strip() if asset_type else None,
        },
    )
    return _rank_candidates(observed_patterns, candidates)


RCA_TOOLS = [rank_failure_mode]