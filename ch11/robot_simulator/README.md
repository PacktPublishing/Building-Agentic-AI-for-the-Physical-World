# Gazebo Classic and MCP server for a robot

This chapter provides a Docker Compose setup for running a Gazebo Classic 11
simulation with ROS 2 and connecting it to a Gazebo MCP server. The MCP tools can
inspect and control a simulation through the ROS 2 services exposed by
`gazebo_ros`.

## Components

- `compose.yaml` defines the Gazebo and MCP services.
- `Dockerfile` builds a shared image from the OSRF ROS 2 Humble desktop image,
  installs Gazebo Classic 11 and its ROS 2 integration, and installs the
  selected MCP server.
- `world.sdf` contains a ground plane, sun, and a simple static wheeled robot
  model. Extend it with your Gazebo Classic-compatible robot; the MCP server
  can also spawn models through the ROS 2 integration.

The Docker Hub `gazebo:11` image is Gazebo Classic, but it does not include the
ROS 2 integration needed by this MCP server. The Compose setup therefore uses
the OSRF-maintained `osrf/ros:humble-desktop` image and installs Gazebo Classic
11 through the ROS 2 package repository. This keeps Gazebo, `gazebo_ros`, and
the MCP server on a compatible ROS 2 distribution.

The MCP server used here is
[`kvgork/gazebo-mcp`](https://github.com/kvgork/gazebo-mcp). It is a community
project, not an official Gazebo/Open Robotics server. Gazebo does not currently
publish an official MCP server. This example selects its Gazebo Classic adapter;
upstream marks that adapter as deprecated, so consider migrating to modern
Gazebo for new projects.

## Requirements

- Linux with Docker Engine and Docker Compose v2.
- A working host X display (X11 or XWayland) for the Gazebo GUI.
- A ROS 2 Humble-compatible robot/world model.

The services use the host network so ROS 2 DDS discovery works between
containers. This configuration is intended for Linux; Docker Desktop networking
may require a different ROS 2 discovery setup.

## Start the simulation

Build the image and start both services:

```bash
xhost +
docker compose up --build
```

The Gazebo GUI uses the host `DISPLAY` and `XAUTHORITY` settings. If either
variable is unset, the Compose file defaults to display `:0` and
`$HOME/.Xauthority`.

The MCP endpoint is available locally at `http://localhost:8931/mcp`. The MCP
server is bound to loopback because its HTTP transport has no authentication.
Do not change the bind address or expose the endpoint to an untrusted network
without adding an authenticated proxy.

Useful commands:

```bash
docker compose logs -f
docker compose exec gazebo bash -lc \
  'source /opt/ros/humble/setup.bash && ros2 service list'
docker compose down
```

The Gazebo service health check waits for the ROS 2 `/spawn_entity` service,
which is provided by the `gazebo_ros` integration. If the check does not become
healthy, inspect the Gazebo logs and confirm that the world loads and the ROS 2
plugin starts.

The MCP server exposes the tools provided by the upstream project, rather than
the custom `move_robot` and `capture_image` tools from the earlier example.
Available tools and their parameters may change between upstream releases; see
the server's [README](https://github.com/kvgork/gazebo-mcp) for current details.

## Safety

MCP tools can control the simulated robot and modify simulation state. Keep the
service bound to localhost, connect only trusted MCP clients, and use simulation
worlds rather than physical robots.
