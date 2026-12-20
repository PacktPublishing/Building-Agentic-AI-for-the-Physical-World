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


def _query_asset(assetid: str, relationship: str | None = None, label: str | None = None):
	"""Fetch an asset or its directly related nodes; query structure is constant."""
	if relationship is None:
		rows = _graph().query(
			"MATCH (a:Asset {assetId: $assetid}) RETURN properties(a) AS item LIMIT 1",
			params={"assetid": assetid},
		)
		return rows[0]["item"] if rows else None

	query = f"""
		MATCH (a:Asset {{assetId: $assetid}})-[:{relationship}]->(n)
		RETURN properties(n) AS item
		ORDER BY coalesce(n.name, n.id, n.twinId)
	"""
	return [row["item"] for row in _graph().query(query, params={"assetid": assetid})]

@tool
def get_asset_context(assetid: str, relationship: str = 'CONTAINS', label: str = "") -> dict | None:
    """Get an asset's properties by assetId, such as Pump_1."""
    return _query_asset(assetid, relationship, label)