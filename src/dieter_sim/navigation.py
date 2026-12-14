"""Optional LiDAR mapping and Nav2 for a small differential or skid-steer base."""

from pathlib import Path

import yaml


def start(spawn):
    cfg = yaml.safe_load(
        Path("/opt/ros/jazzy/share/nav2_bringup/params/nav2_params.yaml").read_text()
    )
    for name in [
        "controller_server",
        "behavior_server",
        "velocity_smoother",
        "collision_monitor",
        "bt_navigator",
        "docking_server",
    ]:
        if name in cfg:
            cfg[name]["ros__parameters"]["enable_stamped_cmd_vel"] = True
    for name in ["local_costmap", "global_costmap"]:
        params = cfg[name][name]["ros__parameters"]
        params["robot_radius"] = 0.28
        params["robot_base_frame"] = "base_footprint"
        params["track_unknown_space"] = True
        for layer in ["obstacle_layer", "voxel_layer"]:
            if layer in params:
                params[layer]["scan"]["topic"] = "/scan"
    p = cfg["controller_server"]["ros__parameters"]["FollowPath"]
    if "vx_max" in p:
        p["vx_max"] = 0.24
    if "max_vel_x" in p:
        p["max_vel_x"] = 0.24
    Path("/tmp/dieter-nav.yaml").write_text(yaml.safe_dump(cfg))
    spawn(
        "ros2",
        "run",
        "rtabmap_slam",
        "rtabmap",
        "--delete_db_on_start",
        "--ros-args",
        "-p",
        "database_path:=/tmp/dieter-map.db",
        "-p",
        "frame_id:=base_footprint",
        "-p",
        "subscribe_depth:=false",
        "-p",
        "subscribe_rgb:=false",
        "-p",
        "subscribe_scan:=true",
        "-p",
        'Grid/Sensor:="0"',
        "-p",
        'Reg/Strategy:="1"',
        "-p",
        'Reg/Force3DoF:="true"',
        "-p",
        'Grid/RangeMax:="8.0"',
        "-p",
        "approx_sync:=true",
        "-r",
        "scan:=/scan",
        "-r",
        "odom:=/odom",
        "-r",
        "map:=/map",
    )
    spawn(
        "ros2",
        "launch",
        "nav2_bringup",
        "navigation_launch.py",
        "use_sim_time:=false",
        "params_file:=/tmp/dieter-nav.yaml",
        "autostart:=true",
        "use_composition:=False",
    )
