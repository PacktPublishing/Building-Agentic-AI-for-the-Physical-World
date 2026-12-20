FROM osrf/ros:humble-desktop-full

# Previene il blocco dei prompt interattivi durante l'installazione
ENV DEBIAN_FRONTEND=noninteractive

# Installa Gazebo Harmonic e i bridge ufficiali ROS 2 <-> Gazebo
RUN apt-get update && apt-get install -y \
    ros-humble-ros-gz \
    ros-humble-geometry-msgs \
    ros-humble-nav2-msgs \
    x11-apps \
    && rm -rf /var/lib/apt/lists/*

# Configura le variabili d'ambiente per il display grafico (X11)
ENV DISPLAY=:1
ENV QT_X11_NO_MITSHM=1

# Crea un workspace per i tuoi pacchetti robotici
WORKDIR /ros2_ws

# Comando di avvio di default: lancia una simulazione demo con Gazebo
CMD ["ros2", "launch", "ros_gz_sim_demos", "camera.launch.py"]
