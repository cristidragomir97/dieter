FROM ros:jazzy-ros-core AS dependencies
SHELL ["/bin/bash", "-o", "pipefail", "-c"]
RUN apt-get update && apt-get install -y --no-install-recommends \
    python3-colcon-common-extensions python3-rosdep python3-venv \
    ros-jazzy-ament-cmake ros-jazzy-ament-cmake-python \
    libgl1 libglfw3 libosmesa6 && rm -rf /var/lib/apt/lists/*
COPY docker/requirements-mujoco.txt /tmp/requirements-mujoco.txt
RUN python3 -m venv --system-site-packages /opt/dieter \
    && /opt/dieter/bin/pip install --no-cache-dir -r /tmp/requirements-mujoco.txt \
    && /opt/dieter/bin/pip check
ENV PATH=/opt/dieter/bin:$PATH MUJOCO_GL=osmesa
WORKDIR /workspace
COPY src src
RUN if [[ ! -e /etc/ros/rosdep/sources.list.d/20-default.list ]]; then rosdep init; fi \
    && rosdep update --rosdistro jazzy \
    && apt-get update \
    && rosdep install --rosdistro jazzy --from-paths src --ignore-src -r -y \
       --skip-keys "rviz2 joint_state_publisher_gui" \
    && rm -rf /var/lib/apt/lists/*

FROM dependencies AS build
RUN apt-get update && apt-get install -y --no-install-recommends make && rm -rf /var/lib/apt/lists/*
RUN source /opt/ros/jazzy/setup.bash && colcon build --merge-install --install-base /opt/dieter_ws --cmake-args -DPython3_EXECUTABLE=/opt/dieter/bin/python

FROM dependencies AS runtime
COPY --from=build /opt/dieter_ws /opt/dieter_ws
COPY docker/robot-entrypoint.sh /opt/dieter-entrypoint
WORKDIR /robot
RUN rm -rf /workspace/src
CMD ["/opt/dieter-entrypoint"]
