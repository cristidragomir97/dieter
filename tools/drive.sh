#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
if [[ $(docker compose -f docker/compose.yml exec -T robot printenv DIETER_NAV || true) == 1 ]]; then
  echo "This profile gives Nav2 exclusive drive control. Start the basic profile to use the keyboard." >&2
  exit 1
fi
exec docker compose -f docker/compose.yml exec robot bash -c 'source /opt/ros/jazzy/setup.bash && source /opt/dieter_ws/setup.bash && exec /opt/dieter/bin/python -c "$1"' drive "$(cat tools/drive.py)"
