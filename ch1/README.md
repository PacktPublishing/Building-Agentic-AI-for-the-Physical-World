# Pump Edge AIoT Demo

This chapter contains two complementary industrial IoT examples focused on pump monitoring and anomaly detection.

## :orange_book: Notebooks

The `notebooks` folder contains the machine-learning workflow for analyzing industrial pump sound data. It includes a scikit-learn notebook that:

This part is useful for experimenting with the training pipeline and understanding how sound-based anomaly detection works in industrial equipment.

## :wrench: AIoT Flow

The `aiot_flow` folder contains the end-to-end IoT data pipeline built with Docker Compose. It demonstrates how telemetry from simulated pumps can be:

- published through MQTT,
- ingested by a Python service,
- stored in InfluxDB,
- mapped into an ISO/IEC 21823-3 style asset hierarchy in Neo4j.

This part focuses on the operational data flow and the IEC 63278 Asset Administration Shell (AAS) model used to represent the plant, production line, pumps, wind turbine, and measurements in a digital twin context.