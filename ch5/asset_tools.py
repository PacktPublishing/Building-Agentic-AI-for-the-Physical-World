"""LangGraph-ready tools for querying the Neo4j asset graph."""

import os
from functools import lru_cache

from langchain_core.tools import tool
from langchain_neo4j import Neo4jGraph


@lru_cache(maxsize=1)
def _graph():
	"""Connect lazily using the standard Neo4j environment variables."""
	return Neo4jGraph(
		url=os.getenv("NEO4J_URI", "bolt://localhost:7687"),
		username=os.getenv("NEO4J_USERNAME", "neo4j"),
		password=os.getenv("NEO4J_PASSWORD", "password"),
		database=os.getenv("NEO4J_DATABASE", "neo4j"),
	)


def _query_twin(twinid: str, relationship: str | None = None, label: str | None = None):
	"""Fetch an digital twin or its directly related nodes; query structure is constant."""
	if relationship is None:
		rows = _graph().query(
			"MATCH (a:DigitalTwin {twinId: $twinid}) RETURN properties(a) AS item LIMIT 1",
			params={"twinid": twinid},
		)
		return rows[0]["item"] if rows else None

	query = f"""
		MATCH (a:DigitalTwin {{twinId: $twinid}})-[:{relationship}]->(n:{label})
		RETURN properties(n) AS item
		ORDER BY coalesce(n.name, n.id, n.twinId)
	"""
	print("query", query)
	return [row["item"] for row in _graph().query(query, params={"twinid": twinid})]


def _query_asset(assetid: str, relationship: str | None = None, label: str | None = None):
	"""Fetch an asset or its directly related nodes; query structure is constant."""
	if relationship is None:
		rows = _graph().query(
			"MATCH (a:Asset {assetId: $assetid}) RETURN properties(a) AS item LIMIT 1",
			params={"assetid": assetid},
		)
		return rows[0]["item"] if rows else None

	query = f"""
		MATCH (a:Asset {{assetId: $assetid}})-[:{relationship}]->(n:{label})
		RETURN properties(n) AS item
		ORDER BY coalesce(n.name, n.id, n.twinId)
	"""
	print("query", query)
	return [row["item"] for row in _graph().query(query, params={"assetid": assetid})]


@tool
def get_asset(assetid: str) -> dict | None:
	"""Get an asset's properties by assetId, such as Pump_1."""
	return _query_asset(assetid)

@tool
def get_asset_hierarchy(assetid: str) -> list[dict]:
	"""Get the asset hierarchy."""
	_r = _query_asset(assetid, "CONTAINS", "Asset")
	if len(_r) > 0:
		return _r
	return _query_asset(assetid)

@tool
def get_asset_measures(assetid: str) -> list[dict]:
	"""Get measures list directly connected to an asset."""
	return _query_asset(assetid, "HAS_MEASURE", "Measure")


@tool
def get_asset_operational_rules(assetid: str) -> list[dict]:
	"""Get operational rules directly connected to an asset."""

	print("get_asset_operational_rules", assetid)
	return _query_asset(assetid, "HAS_RULE", "OperationalRule")


@tool
def get_asset_maintenance(assetid: str) -> list[dict]:
	"""Get maintenance records directly connected to an asset."""

	print("get_asset_maintenance", assetid)
	return _query_asset(assetid, "HAS_MAINTENANCE", "Maintenance")


@tool
def get_asset_digital_twin(assetid: str) -> list[dict]:
	"""Get digital twins associated with an asset."""

	print("get_asset_digital_twin", assetid)
	return _query_asset(assetid, "HAS_DIGITAL_TWIN", "DigitalTwin")

@tool
def get_measures_digital_twin(twinid: str) -> list[dict]:
	"""Get digital twins measure require by Digital Twin."""

	print("get_measures_digital_twin", twinid)
	return _query_twin(twinid, "PUBLISHES", "Measure")


@tool
def get_asset_services(assetid: str) -> list[dict]:
	"""Get services associated with an asset."""
	return _query_asset(assetid, "HAS_SERVICE", "Service")


@tool
def get_asset_context(assetid: str) -> dict:
	"""Get the asset and its measures, rules, maintenance, twins, and services."""
	return {
		"asset": _query_asset(assetid),
		"hierarchy": _query_asset(assetid, "CONTAINS", "Asset"),
		"measures": _query_asset(assetid, "HAS_MEASURE", "Measure"),
		"operational_rules": _query_asset(assetid, "HAS_RULE", "OperationalRule"),
		"maintenance": _query_asset(assetid, "HAS_MAINTENANCE", "Maintenance"),
		"digital_twins": _query_asset(assetid, "HAS_DIGITAL_TWIN", "DigitalTwin"),
		"services": _query_asset(assetid, "HAS_SERVICE", "Service"),
	}


# Use as create_react_agent(..., tools=ASSET_TOOLS).
ASSET_TOOLS = [
	get_asset,
	get_asset_hierarchy,
	get_asset_measures,
	get_asset_operational_rules,
	get_asset_maintenance,
	get_asset_digital_twin,
	get_asset_services,
	get_asset_context,
	get_measures_digital_twin
]
