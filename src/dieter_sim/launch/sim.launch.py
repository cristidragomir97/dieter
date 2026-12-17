import os
from pathlib import Path

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, EmitEvent, OpaqueFunction, RegisterEventHandler
from launch.event_handlers import OnProcessExit
from launch.events import Shutdown
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue

from dieter_sim.viewer_options import viewer_arguments, viewer_options


def create_nodes(context):
    viewer, port, private = viewer_options(context)
    params = {name: LaunchConfiguration(name).perform(context) for name in
              ("motor_type", "drive_mode", "face_plate", "odometry")}
    params["robot_description"] = ParameterValue(Path(
        LaunchConfiguration("description_file").perform(context)
    ).read_text(), value_type=str)
    params["use_sim_time"] = True
    physics = Node(package="dieter_sim", executable="physics", parameters=[params], output="screen")
    nodes = [
        RegisterEventHandler(OnProcessExit(
            target_action=physics,
            on_exit=[EmitEvent(event=Shutdown(reason="Simulation physics exited"))],
        )),
        physics,
    ]
    if params["face_plate"] == "luxonis":
        camera_gl = os.environ.get("DIETER_CAMERA_GL", os.environ.get("MUJOCO_GL", "osmesa"))
        nodes.append(Node(package="dieter_sim", executable="camera", parameters=[params],
                          additional_env={"MUJOCO_GL": camera_gl}, output="screen"))
    if viewer == "web":
        nodes.append(Node(
            package="dieter_sim", executable="viewer", output="screen",
            parameters=[params, {"viewer_port": port, "viewer_private": private}],
        ))
    return nodes


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument("description_file"),
        DeclareLaunchArgument("motor_type", default_value="115", choices=["115", "210", "315", "37d", "brushless"]),
        DeclareLaunchArgument("drive_mode", default_value="2wd", choices=["2wd", "4wd"]),
        DeclareLaunchArgument("face_plate", default_value="luxonis", choices=["luxonis", "blank"]),
        DeclareLaunchArgument("odometry", default_value="wheel", choices=["wheel", "ground_truth"]),
    ] + viewer_arguments() + [OpaqueFunction(function=create_nodes)])
