# Chapter 3: Building an Asset Context Agent with LangGraph

## Purpose

This chapter demonstrates how to build a simple LangGraph agent that retrieves and displays context about industrial assets from a Neo4j asset graph. The notebook shows how to expose graph queries as a LangChain tool, call the tool from a graph node, and inspect related assets or measurements.

## Files

- `build_context_agent_with_langraph.ipynb`: builds and runs a one-step LangGraph workflow that retrieves context for an asset and a specified relationship. The examples query measures for `Pump_1` and contained assets for `Line_1`.
- `context_tools.py`: defines the `get_asset_context` LangChain tool and its Neo4j query helper for retrieving an asset or related graph nodes.
- `requirements.txt`: lists the Python packages needed by the notebook and its tools, including LangGraph, LangChain, and the Neo4j integration.
- `README.md`: describes the chapter and its files.
