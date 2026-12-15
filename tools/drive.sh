#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
exec docker compose -f docker/compose.yml exec robot bash -ec '
  if [[ ${DIETER_NAV:-0} == 1 ]]; then
    echo "This profile gives Nav2 exclusive drive control. Start the basic profile to use the keyboard." >&2
    exit 1
  fi
  source /opt/ros/jazzy/setup.bash
  exec ros2 run teleop_twist_keyboard teleop_twist_keyboard --ros-args \
    -p stamped:=true -p use_sim_time:=true -p speed:=0.18 -p turn:=0.85 \
    -r cmd_vel:=/cmd_vel
'
