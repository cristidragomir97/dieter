"""Derive controller configuration from the composed robot description."""

import math
from pathlib import Path

import yaml


def controller_parameters(root, template, *, wheel_odom_tf):
    joints = {joint.get("name"): joint for joint in root.findall("joint")}
    interfaces = root.findall("ros2_control/joint")
    continuous = {name for name, joint in joints.items() if joint.get("type") == "continuous"}
    if {joint.get("name") for joint in interfaces} != continuous:
        raise ValueError("Simulation interfaces do not match the continuous joints")
    wheels = {"left": [], "right": []}
    radii = set()
    track = {"left": set(), "right": set()}
    for interface in interfaces:
        name = interface.get("name")
        driven = interface.find("command_interface[@name='velocity']") is not None
        if driven != name.endswith("_wheel_joint"):
            raise ValueError(f"Wrong velocity interface for {name}")
        if not driven:
            continue
        joint = joints[name]
        side = "left" if "_left_" in name else "right"
        axis = [float(value) for value in joint.find("axis").get("xyz").split()]
        if axis != [0.0, 1.0, 0.0]:
            raise ValueError(f"Unexpected wheel axis for {name}: {axis}")
        y = float(joint.find("origin").get("xyz").split()[1])
        wheel = joint.find("child").get("link")
        cylinder = root.find(f"link[@name='{wheel}']/collision/geometry/cylinder")
        radii.add(float(cylinder.get("radius")))
        track[side].add(y)
        wheels[side].append(name)
    if len(radii) != 1 or any(len(values) != 1 for values in track.values()):
        raise ValueError("Differential drive requires matching wheels and track")
    left, right = (next(iter(track[side])) for side in ("left", "right"))
    radius = radii.pop()
    if not (math.isfinite(radius) and radius > 0 and left > 0 > right):
        raise ValueError("Invalid wheel geometry")
    cfg = yaml.safe_load(Path(template).read_text())
    cfg["drive"]["ros__parameters"].update(
        left_wheel_names=wheels["left"], right_wheel_names=wheels["right"],
        wheel_separation=left - right, wheel_radius=radius,
        enable_odom_tf=wheel_odom_tf,
    )
    return cfg
