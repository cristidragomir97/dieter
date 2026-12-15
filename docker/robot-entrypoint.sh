#!/bin/bash
set -e
source /opt/ros/jazzy/setup.bash
source /opt/dieter_ws/setup.bash
slam=false
nav=false
odometry=wheel
if [[ ${DIETER_NAV:-0} == 1 ]]; then
    slam=true
    nav=true
    odometry=ground_truth
    echo "Navigation demo uses ground-truth odometry."
fi
exec ros2 launch dieter_bringup_sim robot.launch.py \
    motor_type:="${DIETER_MOTOR:-115}" drive_mode:="${DIETER_DRIVE:-2wd}" \
    face_plate:="${DIETER_FACE_PLATE:-luxonis}" viewer:="${DIETER_VIEWER:-web}" viewer_port:=8080 viewer_private:=false \
    slam:="$slam" nav:="$nav" odometry:="$odometry"
