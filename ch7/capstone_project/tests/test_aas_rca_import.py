import copy
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import Mock, patch


PROJECT_ROOT = Path(__file__).resolve().parents[1]
CH7_ROOT = PROJECT_ROOT.parent
sys.path.insert(0, str(CH7_ROOT))
sys.path.insert(0, str(PROJECT_ROOT))

from app.import_aas_to_neo4j import (  # noqa: E402
    AASNeo4jImporter,
    _build_rca_import_rows,
    _build_telemetry_pattern_rows,
)
from rca_tools import rank_failure_mode  # noqa: E402


CATALOG_PATH = PROJECT_ROOT / "app" / "data" / "aas_catalog_compact.json"


class RecordingDriver:
    def __init__(self) -> None:
        self.calls = []

    def execute_query(self, query: str, **kwargs: object) -> None:
        self.calls.append((query, kwargs))


class AASRCAImportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.document = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))

    def test_failure_modes_are_scoped_to_their_equipment_types(self) -> None:
        mapping_rows, match_rows = _build_rca_import_rows(
            self.document["assets"],
            self.document["assetTypes"],
        )

        self.assertEqual(len(mapping_rows), 3)
        self.assertEqual(len(match_rows), 8)
        self.assertEqual(
            {row["failureModeId"] for row in mapping_rows},
            {
                "CAVITATION",
                "FLOW_DROP",
                "DRIVETRAIN_VIBRATION",
            },
        )
        self.assertEqual(
            {row["equipmentType"] for row in mapping_rows},
            {"CentrifugalPump", "WindTurbine"},
        )
        self.assertTrue(all("assetId" not in row for row in mapping_rows))
        self.assertTrue(all("assetId" not in row for row in match_rows))

        modes_by_type = {
            entry["id"]: entry["rcaMappings"]
            for entry in self.document["assetTypes"]
        }
        self.assertEqual(
            {mode["failureModeId"] for mode in modes_by_type["CentrifugalPump"]},
            {"CAVITATION", "FLOW_DROP"},
        )
        self.assertEqual(
            {mode["failureModeId"] for mode in modes_by_type["WindTurbine"]},
            {"DRIVETRAIN_VIBRATION"},
        )

    def test_patterns_are_scoped_by_measure_type(self) -> None:
        rows = _build_telemetry_pattern_rows(
            self.document["assets"],
            self.document["assetTypes"],
        )
        ids_by_pair = {
            (row["measureTag"], row["code"]): row["id"]
            for row in rows
        }

        self.assertEqual(len(rows), 5)
        self.assertEqual(ids_by_pair[("pressure", "DROP")], "pressure:DROP")
        self.assertEqual(ids_by_pair[("flow_rate", "DROP")], "flow_rate:DROP")
        self.assertNotEqual(
            ids_by_pair[("pressure", "DROP")],
            ids_by_pair[("flow_rate", "DROP")],
        )

    def test_import_creates_six_type_rca_relationships(self) -> None:
        importer = object.__new__(AASNeo4jImporter)
        importer.database = "neo4j"
        importer.driver = RecordingDriver()

        importer.import_assets(self.document["assets"])
        importer.import_measures(self.document["assets"])
        importer.import_telemetry_patterns(
            self.document["assets"],
            self.document["assetTypes"],
        )
        importer.import_rca_mappings(
            self.document["assets"],
            self.document["assetTypes"],
        )

        queries = [query for query, _ in importer.driver.calls]
        mapping_query = next(
            query
            for query in queries
            if "failureMode.equipmentType" in query
        )
        match_query = next(query for query in queries if "MATCHES" in query)

        self.assertIn("failureModeId", mapping_query)
        self.assertIn("row.equipmentType", mapping_query)
        self.assertIn("matchRel.measureTag", match_query)
        self.assertNotIn("row.assetId", mapping_query)
        self.assertNotIn("row.assetId", match_query)
        self.assertFalse(any("AssetType" in query for query in queries))
        self.assertFalse(any("INSTANCE_OF" in query for query in queries))
        self.assertFalse(any("APPLIES_TO" in query for query in queries))

        match_call = next(
            call
            for call in importer.driver.calls
            if "MATCHES" in call[0]
        )
        self.assertEqual(len(match_call[1]["rows"]), 8)

    def test_import_document_imports_rca_ontology(self) -> None:
        importer = object.__new__(AASNeo4jImporter)
        importer.database = "neo4j"
        importer.driver = RecordingDriver()

        importer.import_document(self.document)

        queries = [query for query, _ in importer.driver.calls]
        self.assertTrue(
            any("failureMode.equipmentType" in query for query in queries)
        )
        self.assertTrue(any("MATCHES" in query for query in queries))

    def test_pump_flow_drop_patterns_rank_against_imported_ontology(self) -> None:
        mapping_rows, match_rows = _build_rca_import_rows(
            self.document["assets"],
            self.document["assetTypes"],
        )
        candidates = []
        for mapping in mapping_rows:
            conditions = [
                {
                    "telemetryTag": row["measureTag"],
                    "code": row["patternCode"],
                }
                for row in match_rows
                if row["failureModeId"] == mapping["failureModeId"]
            ]
            candidates.append(
                {
                    "assetType": mapping["equipmentType"],
                    "failureMode": {
                        "code": mapping["failureModeId"],
                        "name": mapping["failureModeName"],
                    },
                    "conditions": conditions,
                    "rootCauses": [
                        {
                            "code": mapping["rootCauseId"],
                            "name": mapping["rootCauseName"],
                        }
                    ],
                    "actions": [
                        {
                            "code": mapping["actionId"],
                            "name": mapping["actionName"],
                        }
                    ],
                }
            )

        graph = Mock()
        graph.query.return_value = candidates
        with patch("rca_tools._graph", return_value=graph):
            result = rank_failure_mode.invoke(
                {
                    "telemetry_patterns": [
                        "flow_rate:DROP",
                        "pressure:DROP",
                        "rpm:STABLE",
                    ],
                    "asset_type": "CentrifugalPump",
                }
            )

        self.assertEqual(result["failureMode"]["code"], "FLOW_DROP")
        self.assertEqual(result["ratePercent"], 100.0)
        self.assertEqual(result["rootCause"]["code"], "RESTRICTED_LIQUID_SUPPLY")

    def test_rejects_patterns_not_supported_by_measure_type(self) -> None:
        document = copy.deepcopy(self.document)
        document["assetTypes"][0]["rcaMappings"][0]["measurePatterns"][
            "unknown_signal"
        ] = ["DROP"]

        with self.assertRaisesRegex(ValueError, "Unknown telemetryTag"):
            _build_rca_import_rows(
                document["assets"],
                document["assetTypes"],
            )


if __name__ == "__main__":
    unittest.main()
