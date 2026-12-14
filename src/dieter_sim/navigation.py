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
    # Keep the distribution's solver settings, tune scan matching for this 6 m room.
    slam = yaml.safe_load(
        Path(
            "/opt/ros/jazzy/share/slam_toolbox/config/mapper_params_online_async.yaml"
        ).read_text()
    )
    slam["slam_toolbox"]["ros__parameters"].update(
        base_frame="base_footprint",
        odom_frame="odom",
        map_frame="map",
        scan_topic="/scan",
        use_sim_time=False,
        mode="mapping",
        minimum_travel_distance=0.08,
        minimum_travel_heading=0.09,
        minimum_time_interval=0.10,
        map_update_interval=1.0,
        transform_publish_period=0.05,
        max_laser_range=12.0,
        resolution=0.05,
        transform_timeout=0.3,
    )
    Path("/tmp/dieter-slam.yaml").write_text(yaml.safe_dump(slam))
    spawn(
        "ros2",
        "launch",
        "slam_toolbox",
        "online_async_launch.py",
        "use_sim_time:=false",
        "slam_params_file:=/tmp/dieter-slam.yaml",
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
