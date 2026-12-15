#!/bin/bash
set -e

if [[ ${MUJOCO_GL:-osmesa} == egl ]]; then
    exec /opt/dieter-zink-env /opt/dieter-camera-node "$@"
fi
exec /opt/dieter-camera-node "$@"
