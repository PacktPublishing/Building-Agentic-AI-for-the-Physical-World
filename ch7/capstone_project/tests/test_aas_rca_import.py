import copy
import json
import sys
import unittest
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from app.import_aas_to_neo4j import (  # noqa: E402
    AASNeo4jImporter,
    _build_rca_import_rows,
    _build_telemetry_pattern_rows,
)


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

    def test_failure_modes_are_generic_and_asset_type_scoped(self) -> None:
        mapping_rows, match_rows = _build_rca_import_rows(
            self.document["assets"],
            self.document["assetTypes"],
        )

        self.assertEqual(len(mapping_rows), 4)
        self.assertEqual(len(match_rows), 24)
        self.assertEqual(
            {row["failureModeId"] for row in mapping_rows},
            {
                "SPORADIC_LEAK_WATER_HAMMER",
                "CAVITATION",
                "OPERATING_OUTSIDE_PUMP_CURVE",
                "DRY_RUNNING",
            },
        )
        self.assertEqual(
            {row["assetType"] for row in mapping_rows},
            {"CentrifugalPump"},
        )
        self.assertTrue(all("assetId" not in row for row in mapping_rows))
        self.assertTrue(all("assetId" not in row for row in match_rows))

        modes_by_type = {
            entry["id"]: entry["rcaMappings"]
            for entry in self.document["assetTypes"]
        }
        self.assertEqual(modes_by_type["WindTurbine"], [])

    def test_patterns_are_scoped_by_measure_type(self) -> None:
        rows = _build_telemetry_pattern_rows(self.document["assets"])
        ids_by_pair = {
            (row["measureTag"], row["pattern"]): row["id"]
            for row in rows
        }

        self.assertEqual(len(rows), 11)
        self.assertEqual(ids_by_pair[("pressure", "DROP")], "pressure:DROP")
        self.assertEqual(ids_by_pair[("flow_rate", "DROP")], "flow_rate:DROP")
        self.assertNotEqual(
            ids_by_pair[("pressure", "DROP")],
            ids_by_pair[("flow_rate", "DROP")],
        )

    def test_import_creates_type_and_rca_relationships(self) -> None:
        importer = object.__new__(AASNeo4jImporter)
        importer.database = "neo4j"
        importer.driver = RecordingDriver()

        importer.import_assets(self.document["assets"])
        importer.import_telemetry_patterns(self.document["assets"])
        importer.import_rca_mappings(
            self.document["assets"],
            self.document["assetTypes"],
        )

        queries = [query for query, _ in importer.driver.calls]
        type_query = next(query for query in queries if "INSTANCE_OF" in query)
        mapping_query = next(
            query
            for query in queries
            if "APPLIES_TO" in query
        )
        match_query = next(query for query in queries if "MATCHES" in query)

        self.assertIn("AssetType", type_query)
        self.assertIn("failureModeId", mapping_query)
        self.assertIn("assetType:AssetType", mapping_query)
        self.assertIn("assetType: row.assetType", match_query)
        self.assertNotIn("row.assetId", mapping_query)
        self.assertNotIn("row.assetId", match_query)

        match_call = next(
            call
            for call in importer.driver.calls
            if "MATCHES" in call[0]
        )
        self.assertEqual(len(match_call[1]["rows"]), 24)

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
