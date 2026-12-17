"""Launch the installed robot stack from one authoritative robot description."""

import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

import xacro
import yaml
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import (
    DeclareLaunchArgument, EmitEvent, IncludeLaunchDescription, OpaqueFunction,
    RegisterEventHandler,
)
from launch.event_handlers import OnProcessExit, OnShutdown
from launch.events import Shutdown
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue

from dieter_control import controller_parameters
from dieter_sim.viewer_options import viewer_arguments, viewer_options


def share(package):
    return Path(get_package_share_directory(package))


def include(package, filename, **arguments):
    return IncludeLaunchDescription(
        PythonLaunchDescriptionSource(str(share(package) / "launch" / filename)),
        launch_arguments=arguments.items(),
    )


def configure(context):
    def value(key):
        return LaunchConfiguration(key).perform(context)

    viewer, port, private = viewer_options(context)
    cfg = {key: value(key) for key in ("motor_type", "drive_mode", "face_plate")}
    slam, nav = (value(key) == "true" for key in ("slam", "nav"))
    if nav and not slam:
        raise ValueError("nav:=true requires slam:=true in this bringup")
    if value("namespace"):
        raise ValueError("This bringup only supports the default namespace")
    odometry = value("odometry")
    truth = odometry == "ground_truth"
    xml = xacro.process_file(
        str(share("dieter_bringup_sim") / "urdf/robot.sim.xacro"), mappings=cfg,
    ).toxml()
    control_config = share("dieter_control") / "config"
    params = controller_parameters(
        ET.fromstring(xml), control_config / "controllers.yaml",
        wheel_odom_tf=not truth,
    )
    if not nav:
        manual_limits = yaml.safe_load((control_config / "manual.yaml").read_text())
        params["drive"]["ros__parameters"].update(manual_limits)
    runtime = tempfile.TemporaryDirectory(prefix="dieter-")
    directory = Path(runtime.name)
    urdf_file, control_file = directory / "dieter.urdf", directory / "controllers.yaml"
    urdf_file.write_text(xml)
    control_file.write_text(yaml.safe_dump(params))

    actions = [
        RegisterEventHandler(OnShutdown(on_shutdown=[
            OpaqueFunction(function=lambda context: runtime.cleanup()),
        ])),
        Node(package="robot_state_publisher", executable="robot_state_publisher",
             parameters=[{"robot_description": ParameterValue(xml, value_type=str), "use_sim_time": True}],
             output="screen"),
        include("dieter_sim", "sim.launch.py", description_file=str(urdf_file),
                odometry=odometry, viewer=viewer, viewer_port=str(port),
                viewer_private=str(private).lower(), **cfg),
        include("dieter_control", "control.launch.py", params_file=str(control_file),
                command_topic="cmd_vel_autonomy" if nav else "cmd_vel",
                wheel_odom_topic="wheel_odom" if truth else "odom"),
    ]
    if slam:
        def after(action, stage, following):
            def check_exit(event, context):
                if event.returncode:
                    return [EmitEvent(event=Shutdown(reason=f"{stage} readiness failed"))]
                return following
            return RegisterEventHandler(OnProcessExit(target_action=action, on_exit=check_exit))

        wait_control = Node(package="dieter_bringup_sim", executable="wait_ready",
                            arguments=["control"], output="screen")
        start_slam = include("dieter_slam", "slam.launch.py", use_sim_time="true")
        following = [start_slam]
        if nav:
            wait_map = Node(package="dieter_bringup_sim", executable="wait_ready",
                            arguments=["map"], output="screen")
            start_nav = include("dieter_nav", "nav.launch.py", use_sim_time="true")
            actions.append(after(wait_map, "map", [start_nav]))
            following.append(wait_map)
        actions.extend([after(wait_control, "control", following), wait_control])
    return actions


def generate_launch_description():
    choices = {
        "motor_type": ["115", "210", "315", "37d", "brushless"], "drive_mode": ["2wd", "4wd"],
        "face_plate": ["luxonis", "blank"],
        "world": ["test_room"], "slam": ["false", "true"], "nav": ["false", "true"],
        "odometry": ["wheel", "ground_truth"], "use_sim_time": ["true"],
    }
    return LaunchDescription([
        DeclareLaunchArgument(key, default_value=options[0], choices=options)
        for key, options in choices.items()
    ] + viewer_arguments() + [DeclareLaunchArgument("namespace", default_value=""),
                            OpaqueFunction(function=configure)])
