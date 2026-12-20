# Chapter 3: Industrial Asset Monitoring with LangGraph

## Purpose of this chapter

This chapter focuses on building an industrial asset monitoring assistant using LangGraph, LangChain, Neo4j, and InfluxDB. The goal is to create an agent that can interpret natural-language questions about an industrial asset, retrieve its metadata and operational rules, query live telemetry, and assess whether the asset is operating within normal thresholds. In practice, this chapter demonstrates how to combine structured asset information, time-series sensor data, and LLM reasoning into a reliable decision-support workflow.

## Files in this chapter

- `README.md`: overview of the chapter, setup notes, and prompt/template example for the industrial asset agent.
- `requirements.txt`: Python dependencies required for LangChain, LangGraph, Neo4j, InfluxDB, and related tooling.
- `asset_tools.py`: utility tools for retrieving asset metadata, hierarchy, operational rules, maintenance information, and other AAS/Neo4j-backed context.
- `live_data_tools.py`: tools for querying live sensor data from InfluxDB and comparing recent measurements against thresholds.
- `build_agent_with_langraph.ipynb`: introductory notebook showing how to build a deterministic LangGraph workflow for an industrial asset assistant.
- `build_llm_agent_with_langraph.ipynb`: notebook that builds a LangGraph agent with an LLM, integrating asset metadata and live-data tools into a conversational workflow.
- `build_llm_agent_with_langraph_ICL.ipynb`: notebook that extends the agent with a more explicit in-context workflow for identifying assets, collecting measures, reading thresholds, and checking anomalies.
- `build_llm_agent_with_langraph_ICL_memory.ipynb`: notebook focused on memory-aware or context-preserving agent execution for repeated asset checks.
- `test_tool.ipynb`: quick notebook used to test the tool layer and validate agent behavior in the chapter environment.
- `data/`: sample data and reference assets used to simulate telemetry and metadata during experimentation.

