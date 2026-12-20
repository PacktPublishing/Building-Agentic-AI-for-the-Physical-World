from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from typing import Any

from neo4j import GraphDatabase, Driver


ASSET_LABELS = {
    "Enterprise": "Enterprise",
    "Site": "Site",
    "Area": "Area",
    "Equipment": "Equipment",
}


class AASNeo4jImporter:
    """
    Import the compact AAS-oriented JSON structure into Neo4j.

    Expected top-level structure:

    {
        "assetAdministrationShells": [...],
        "assets": [...]
    }
    """

    def __init__(
        self,
        uri: str,
        username: str,
        password: str,
        database: str = "neo4j",
    ) -> None:
        self.database = database
        self.driver: Driver = GraphDatabase.driver(
            uri,
            auth=(username, password),
        )

    def close(self) -> None:
        self.driver.close()

    def verify_connectivity(self) -> None:
        self.driver.verify_connectivity()

    # ------------------------------------------------------------------
    # DATABASE SCHEMA
    # ------------------------------------------------------------------

    def create_constraints_and_indexes(self) -> None:
        queries = [
            """
            CREATE CONSTRAINT asset_id_unique IF NOT EXISTS
            FOR (a:Asset)
            REQUIRE a.assetId IS UNIQUE
            """,
            """
            CREATE CONSTRAINT measure_id_unique IF NOT EXISTS
            FOR (m:Measure)
            REQUIRE m.id IS UNIQUE
            """,
            """
            CREATE CONSTRAINT rule_id_unique IF NOT EXISTS
            FOR (r:OperationalRule)
            REQUIRE r.id IS UNIQUE
            """,
            """
            CREATE CONSTRAINT maintenance_id_unique IF NOT EXISTS
            FOR (m:Maintenance)
            REQUIRE m.id IS UNIQUE
            """,
            """
            CREATE CONSTRAINT digital_twin_id_unique IF NOT EXISTS
            FOR (dt:DigitalTwin)
            REQUIRE dt.twinId IS UNIQUE
            """,
            """
            CREATE CONSTRAINT service_id_unique IF NOT EXISTS
            FOR (s:Service)
            REQUIRE s.id IS UNIQUE
            """,
            """
            CREATE INDEX asset_level_index IF NOT EXISTS
            FOR (a:Asset)
            ON (a.assetLevel)
            """,
            """
            CREATE INDEX equipment_type_index IF NOT EXISTS
            FOR (a:Equipment)
            ON (a.equipmentType)
            """,
            """
            CREATE INDEX measure_name_index IF NOT EXISTS
            FOR (m:Measure)
            ON (m.name)
            """,
            """
            CREATE INDEX telemetry_tag_index IF NOT EXISTS
            FOR (m:Measure)
            ON (m.telemetryTag)
            """,
        ]

        for query in queries:
            self.driver.execute_query(
                query,
                database_=self.database,
            )

    # ------------------------------------------------------------------
    # ASSETS
    # ------------------------------------------------------------------

    def import_assets(self, assets: list[dict[str, Any]]) -> None:
        rows = []

        for asset in assets:
            asset_id = require_string(asset, "assetId")
            asset_level = require_string(asset, "assetLevel")

            if asset_level not in ASSET_LABELS:
                raise ValueError(
                    f"Unsupported asset level {asset_level!r} "
                    f"for asset {asset_id!r}"
                )

            identification = asset.get("identification", {})

            rows.append(
                {
                    "assetId": asset_id,
                    "assetLevel": asset_level,
                    "name": identification.get("name", asset_id),
                    "serialNumber": identification.get("serialNumber"),
                    "equipmentType": identification.get("equipmentType"),
                }
            )

        # First create every asset with the common Asset label.
        self.driver.execute_query(
            """
            UNWIND $rows AS row

            MERGE (a:Asset {assetId: row.assetId})

            SET a.assetLevel = row.assetLevel,
                a.name = row.name,
                a.serialNumber = row.serialNumber,
                a.equipmentType = row.equipmentType,
                a.updatedAt = datetime()
            """,
            rows=rows,
            database_=self.database,
        )

        # Add fixed labels. Labels are selected from an internal allowlist,
        # not from arbitrary JSON values.
        for level, label in ASSET_LABELS.items():
            self.driver.execute_query(
                f"""
                MATCH (a:Asset)
                WHERE a.assetLevel = $level
                SET a:{label}
                """,
                level=level,
                database_=self.database,
            )

    # ------------------------------------------------------------------
    # HIERARCHY
    # ------------------------------------------------------------------

    def import_hierarchy(self, assets: list[dict[str, Any]]) -> None:
        relationships = []

        for asset in assets:
            hierarchy = asset.get("hierarchy", {})
            child_id = asset["assetId"]
            parent_id = hierarchy.get("parent")

            if parent_id:
                relationships.append(
                    {
                        "parentId": parent_id,
                        "childId": child_id,
                    }
                )

            # Children are accepted as a fallback for nodes that only
            # declare the downward side of the hierarchy.
            for declared_child in hierarchy.get("children", []):
                relationships.append(
                    {
                        "parentId": child_id,
                        "childId": declared_child,
                    }
                )

        # Remove duplicate relationships.
        unique_relationships = list(
            {
                (row["parentId"], row["childId"]): row
                for row in relationships
            }.values()
        )

        if not unique_relationships:
            return

        self.driver.execute_query(
            """
            UNWIND $rows AS row

            MATCH (parent:Asset {assetId: row.parentId})
            MATCH (child:Asset {assetId: row.childId})

            MERGE (parent)-[r:CONTAINS]->(child)
            SET r.updatedAt = datetime()
            """,
            rows=unique_relationships,
            database_=self.database,
        )

    # ------------------------------------------------------------------
    # TELEMETRY CATALOG
    # ------------------------------------------------------------------

    def import_measures(self, assets: list[dict[str, Any]]) -> None:
        rows = []

        for asset in assets:
            asset_id = asset["assetId"]

            for measure_name, measure in asset.get(
                "telemetryCatalog", {}
            ).items():
                measure_id = f"{asset_id}:{measure_name}"

                rows.append(
                    {
                        "id": measure_id,
                        "assetId": asset_id,
                        "name": measure_name,
                        "unit": measure.get("unit"),
                        "datatype": measure.get("datatype"),
                        "telemetryTag": measure.get("telemetryTag"),
                    }
                )

        if not rows:
            return

        self.driver.execute_query(
            """
            UNWIND $rows AS row

            MATCH (asset:Asset {assetId: row.assetId})

            MERGE (measure:Measure {id: row.id})

            SET measure.name = row.name,
                measure.unit = row.unit,
                measure.datatype = row.datatype,
                measure.telemetryTag = row.telemetryTag,
                measure.updatedAt = datetime()

            MERGE (asset)-[:HAS_MEASURE]->(measure)
            """,
            rows=rows,
            database_=self.database,
        )

    # ------------------------------------------------------------------
    # OPERATIONAL RULES
    # ------------------------------------------------------------------

    def import_rules(self, assets: list[dict[str, Any]]) -> None:
        rows = []

        for asset in assets:
            asset_id = asset["assetId"]

            for rule_name, rule in asset.get(
                "operationalRules", {}
            ).items():
                rows.append(
                    {
                        "id": f"{asset_id}:{rule_name}",
                        "assetId": asset_id,
                        "name": rule_name,
                        "value": rule.get("value"),
                        "unit": rule.get("unit"),
                        "description": rule.get("description"),
                    }
                )

        if not rows:
            return

        self.driver.execute_query(
            """
            UNWIND $rows AS row

            MATCH (asset:Asset {assetId: row.assetId})

            MERGE (rule:OperationalRule {id: row.id})

            SET rule.name = row.name,
                rule.value = row.value,
                rule.unit = row.unit,
                rule.description = row.description,
                rule.updatedAt = datetime()

            MERGE (asset)-[:HAS_RULE]->(rule)
            """,
            rows=rows,
            database_=self.database,
        )

    # ------------------------------------------------------------------
    # MAINTENANCE
    # ------------------------------------------------------------------

    def import_maintenance(self, assets: list[dict[str, Any]]) -> None:
        rows = []

        for asset in assets:
            maintenance = asset.get("maintenance")

            if not maintenance:
                continue

            asset_id = asset["assetId"]

            rows.append(
                {
                    "id": f"{asset_id}:maintenance",
                    "assetId": asset_id,
                    "strategy": maintenance.get("strategy"),
                    "maintenanceIntervalDays": maintenance.get(
                        "maintenanceIntervalDays"
                    ),
                    "nextPlannedMaintenance": maintenance.get(
                        "nextPlannedMaintenance"
                    ),
                }
            )

        if not rows:
            return

        self.driver.execute_query(
            """
            UNWIND $rows AS row

            MATCH (asset:Asset {assetId: row.assetId})

            MERGE (maintenance:Maintenance {id: row.id})

            SET maintenance.strategy = row.strategy,
                maintenance.maintenanceIntervalDays =
                    row.maintenanceIntervalDays,
                maintenance.nextPlannedMaintenance =
                    CASE
                        WHEN row.nextPlannedMaintenance IS NULL
                        THEN NULL
                        ELSE date(row.nextPlannedMaintenance)
                    END,
                maintenance.updatedAt = datetime()

            MERGE (asset)-[:HAS_MAINTENANCE]->(maintenance)
            """,
            rows=rows,
            database_=self.database,
        )

    # ------------------------------------------------------------------
    # DIGITAL TWIN
    # ------------------------------------------------------------------

    def import_digital_twins(
        self,
        assets: list[dict[str, Any]],
    ) -> None:
        twin_rows = []
        published_variable_rows = []

        for asset in assets:
            twin = asset.get("digitalTwin")

            if not twin:
                continue

            asset_id = asset["assetId"]
            twin_id = twin.get("twinId")

            if not twin_id:
                raise ValueError(
                    f"Digital twin for {asset_id!r} has no twinId"
                )

            twin_rows.append(
                {
                    "assetId": asset_id,
                    "twinId": twin_id,
                    "twinType": twin.get("twinType"),
                    "twinVersion": twin.get("twinVersion"),
                    "twinEndpoint": twin.get("twinEndpoint"),
                }
            )

            for variable_name in twin.get(
                "publishedVariables", []
            ):
                published_variable_rows.append(
                    {
                        "assetId": asset_id,
                        "twinId": twin_id,
                        "measureId": f"{asset_id}:{variable_name}",
                    }
                )

        if twin_rows:
            self.driver.execute_query(
                """
                UNWIND $rows AS row

                MATCH (asset:Asset {assetId: row.assetId})

                MERGE (twin:DigitalTwin {twinId: row.twinId})

                SET twin.twinType = row.twinType,
                    twin.twinVersion = row.twinVersion,
                    twin.twinEndpoint = row.twinEndpoint,
                    twin.updatedAt = datetime()

                MERGE (asset)-[:HAS_DIGITAL_TWIN]->(twin)
                """,
                rows=twin_rows,
                database_=self.database,
            )

        if published_variable_rows:
            self.driver.execute_query(
                """
                UNWIND $rows AS row

                MATCH (twin:DigitalTwin {twinId: row.twinId})
                MATCH (measure:Measure {id: row.measureId})

                MERGE (twin)-[:PUBLISHES]->(measure)
                """,
                rows=published_variable_rows,
                database_=self.database,
            )

    # ------------------------------------------------------------------
    # SERVICES
    # ------------------------------------------------------------------

    def import_services(self, assets: list[dict[str, Any]]) -> None:
        rows = []

        service_types = {
            "liveDataEndpoint": "LiveData",
            "simulationEndpoint": "Simulation",
        }

        for asset in assets:
            asset_id = asset["assetId"]

            for json_key, service_type in service_types.items():
                endpoint = asset.get("services", {}).get(json_key)

                if endpoint:
                    rows.append(
                        {
                            "id": f"{asset_id}:{service_type}",
                            "assetId": asset_id,
                            "serviceType": service_type,
                            "endpoint": endpoint,
                        }
                    )

        if not rows:
            return

        self.driver.execute_query(
            """
            UNWIND $rows AS row

            MATCH (asset:Asset {assetId: row.assetId})

            MERGE (service:Service {id: row.id})

            SET service.serviceType = row.serviceType,
                service.endpoint = row.endpoint,
                service.updatedAt = datetime()

            MERGE (asset)-[:HAS_SERVICE]->(service)
            """,
            rows=rows,
            database_=self.database,
        )

    # ------------------------------------------------------------------
    # ORCHESTRATION
    # ------------------------------------------------------------------

    def import_document(self, document: dict[str, Any]) -> None:
        assets = document.get("assets")

        if not isinstance(assets, list):
            raise ValueError(
                "The JSON must contain a top-level 'assets' array."
            )

        self.create_constraints_and_indexes()
        self.import_assets(assets)
        self.import_hierarchy(assets)
        self.import_measures(assets)
        self.import_rules(assets)
        self.import_maintenance(assets)
        self.import_digital_twins(assets)
        self.import_services(assets)

    def print_import_summary(self) -> None:
        records, _, _ = self.driver.execute_query(
            """
            MATCH (n)
            WITH labels(n) AS labels, count(*) AS count
            RETURN labels, count
            ORDER BY labels
            """,
            database_=self.database,
        )

        print("\nImported nodes:")
        for record in records:
            print(
                f"  {record['labels']}: {record['count']}"
            )

        records, _, _ = self.driver.execute_query(
            """
            MATCH ()-[r]->()
            RETURN type(r) AS relationshipType, count(*) AS count
            ORDER BY relationshipType
            """,
            database_=self.database,
        )

        print("\nImported relationships:")
        for record in records:
            print(
                f"  {record['relationshipType']}: "
                f"{record['count']}"
            )


def require_string(
    data: dict[str, Any],
    key: str,
) -> str:
    value = data.get(key)

    if not isinstance(value, str) or not value.strip():
        raise ValueError(
            f"Missing or invalid string field: {key}"
        )

    return value.strip()


def load_json(path: str | Path) -> dict[str, Any]:
    json_path = Path(path)

    with json_path.open(
        "r",
        encoding="utf-8",
    ) as file:
        document = json.load(file)

    if not isinstance(document, dict):
        raise ValueError(
            "The JSON root must be an object."
        )

    return document


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Import compact AAS JSON into Neo4j."
    )
    parser.add_argument(
        "json_file",
        help="Path to the compact AAS JSON file.",
    )
    parser.add_argument(
        "--database",
        default=os.getenv("NEO4J_DATABASE", "neo4j"),
    )

    args = parser.parse_args()

    uri = os.getenv("NEO4J_URI", "neo4j://localhost:7687")
    username = os.getenv("NEO4J_USERNAME", "neo4j")
    password = os.getenv("NEO4J_PASSWORD", "password")

    if not password:
        raise RuntimeError(
            "NEO4J_PASSWORD environment variable is required."
        )

    document = load_json(args.json_file)

    importer = AASNeo4jImporter(
        uri=uri,
        username=username,
        password=password,
        database=args.database,
    )

    try:
        importer.verify_connectivity()
        importer.import_document(document)
        importer.print_import_summary()
    finally:
        importer.close()


if __name__ == "__main__":
    main()