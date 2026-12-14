#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
exec docker compose -f docker/compose.yml exec robot bash -c 'source /opt/ros/jazzy/setup.bash && exec /opt/dieter/bin/python -c "$1"' drive "$(cat tools/drive.py)"
