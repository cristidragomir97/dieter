"""Generate ros2_control hardware and controller parameters from the same wheel joints."""

import xml.etree.ElementTree as ET
from pathlib import Path

import yaml


def setup(root, nav=False):
    el = ET.SubElement
    ctrl = el(root, "ros2_control", name="DieterSim", type="system")
    hw = el(ctrl, "hardware")
    el(hw, "plugin").text = "joint_state_topic_hardware_interface/JointStateTopicSystem"
    el(hw, "param", name="trigger_joint_command_threshold").text = "-1"
    wheels = {"left": [], "right": []}
    for j in root.findall("joint"):
        if j.get("type") != "continuous":
            continue
        name = j.get("name")
        target = el(ctrl, "joint", name=name)
        if name.endswith("_wheel_joint"):
            side = "left" if "left" in name else "right"
            wheels[side].append(name)
            el(target, "command_interface", name="velocity")
        for k in ("position", "velocity"):
            el(
                el(target, "state_interface", name=k), "param", name="initial_value"
            ).text = "0.0"
    wheel = root.find("link[@name='front_left_wheel']/collision/geometry/cylinder")
    y = root.find("joint[@name='front_left_wheel_joint']/origin").get("xyz").split()[1]
    drive = {
        "left_wheel_names": wheels["left"],
        "right_wheel_names": wheels["right"],
        "wheel_separation": 2 * float(y),
        "wheel_radius": float(wheel.get("radius")),
        "base_frame_id": "base_footprint",
        "odom_frame_id": "odom",
        "publish_rate": 50.0,
        "enable_odom_tf": not nav,
        "cmd_vel_timeout": 0.4,
    }
    cfg = {
        "controller_manager": {
            "ros__parameters": {
                "update_rate": 100,
                "joint_state_broadcaster": {
                    "type": "joint_state_broadcaster/JointStateBroadcaster"
                },
                "drive": {"type": "diff_drive_controller/DiffDriveController"},
            }
        },
        "drive": {"ros__parameters": drive},
    }
    Path("/tmp/dieter-control.yaml").write_text(yaml.safe_dump(cfg))
    Path("/tmp/dieter.urdf").write_text(ET.tostring(root, encoding="unicode"))
