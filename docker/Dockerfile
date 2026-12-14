FROM ros:jazzy-ros-core AS core
RUN apt-get update && apt-get install -y --no-install-recommends \
    python3-venv python3-yaml libgl1 libglfw3 libosmesa6 ros-jazzy-xacro \
    ros-jazzy-robot-state-publisher ros-jazzy-controller-manager \
    ros-jazzy-joint-state-broadcaster ros-jazzy-diff-drive-controller \
    ros-jazzy-joint-state-topic-hardware-interface && rm -rf /var/lib/apt/lists/*
RUN python3 -m venv --system-site-packages /opt/dieter && /opt/dieter/bin/pip install --no-cache-dir mujoco==3.13.0 numpy==1.26.4
WORKDIR /robot
ENV PYTHONPATH=/robot/src MUJOCO_GL=osmesa
CMD ["/opt/dieter/bin/python","-m","dieter_sim.run"]
FROM core AS navigation
RUN apt-get update && apt-get install -y --no-install-recommends ros-jazzy-nav2-bringup ros-jazzy-slam-toolbox && rm -rf /var/lib/apt/lists/*
COPY src src
COPY tools tools
FROM core AS runtime
COPY src src
COPY tools tools
