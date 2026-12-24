import sys
import unittest
from pathlib import Path
from unittest.mock import Mock, patch


CH7_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(CH7_ROOT))

from rca_tools import rank_failure_mode  # noqa: E402


class RCAToolTests(unittest.TestCase):
    def test_query_filters_equipment_type_without_asset_type_nodes(self) -> None:
        graph = Mock()
        graph.query.return_value = []

        with patch("rca_tools._graph", return_value=graph):
            rank_failure_mode.invoke(
                {
                    "telemetry_patterns": ["flow_rate:DROP"],
                    "asset_type": "CentrifugalPump",
                }
            )

        query = graph.query.call_args.args[0]
        self.assertIn("failureMode.equipmentType = $asset_type", query)
        self.assertIn("matchRel.measureTag", query)
        self.assertNotIn("AssetType", query)
        self.assertNotIn("APPLIES_TO", query)

    def test_ranks_by_fraction_of_matching_conditions(self) -> None:
        candidates = [
            {
                "assetType": "CentrifugalPump",
                "failureMode": {"code": "FM_A", "name": "Mode A"},
                "conditions": [
                    {"telemetryTag": "pressure", "code": "SPIKE"},
                    {"telemetryTag": "flow_rate", "code": "DROP"},
                    {"telemetryTag": "rpm", "code": "STABLE"},
                    {"telemetryTag": "vibration", "code": "SPIKE"},
                ],
                "rootCauses": [{"code": "CAUSE_A", "name": "Cause A"}],
                "actions": [{"code": "ACTION_A", "name": "Action A"}],
            },
            {
                "assetType": "CentrifugalPump",
                "failureMode": {"code": "FM_B", "name": "Mode B"},
                "conditions": [
                    {"telemetryTag": "pressure", "code": "SPIKE"},
                    {"telemetryTag": "vibration", "code": "HIGH_NOISE"},
                ],
                "rootCauses": [{"code": "CAUSE_B", "name": "Cause B"}],
                "actions": [{"code": "ACTION_B", "name": "Action B"}],
            },
        ]
        graph = Mock()
        graph.query.return_value = candidates

        with patch("rca_tools._graph", return_value=graph):
            result = rank_failure_mode.invoke(
                {
                    "telemetry_patterns": [
                        {"telemetryTag": "pressure", "pattern": "SPIKE"},
                        "vibration:HIGH_NOISE",
                    ],
                    "asset_type": "CentrifugalPump",
                }
            )

        self.assertEqual(result["failureMode"]["code"], "FM_B")
        self.assertEqual(result["ratePercent"], 100.0)
        self.assertEqual(result["matchedConditionCount"], 2)
        self.assertEqual(result["totalConditionCount"], 2)
        self.assertEqual(result["rootCause"]["code"], "CAUSE_B")
        self.assertEqual(result["actions"][0]["code"], "ACTION_B")
        self.assertEqual(
            graph.query.call_args.kwargs["params"]["asset_type"],
            "CentrifugalPump",
        )

    def test_returns_no_failure_mode_when_no_condition_matches(self) -> None:
        graph = Mock()
        graph.query.return_value = [
            {
                "assetType": "CentrifugalPump",
                "failureMode": {"code": "FM_A"},
                "conditions": [
                    {"telemetryTag": "pressure", "code": "SPIKE"}
                ],
                "rootCauses": [],
                "actions": [],
            }
        ]

        with patch("rca_tools._graph", return_value=graph):
            result = rank_failure_mode.invoke(
                {
                    "telemetry_patterns": ["flow_rate:DROP"],
                    "asset_type": "CentrifugalPump",
                }
            )

        self.assertIsNone(result["failureMode"])
        self.assertEqual(result["ratePercent"], 0.0)

    def test_rejects_unqualified_pattern_codes(self) -> None:
        with self.assertRaises(ValueError):
            rank_failure_mode.invoke(
                {"telemetry_patterns": ["DROP"]}
            )


if __name__ == "__main__":
    unittest.main()
