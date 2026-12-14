#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
docker compose -f docker/compose.yml exec -T robot bash -c 'source /opt/ros/jazzy/setup.bash; /opt/dieter/bin/python -' <checks/ros_motion.py
mac/mujoco-viewer.sh --check
