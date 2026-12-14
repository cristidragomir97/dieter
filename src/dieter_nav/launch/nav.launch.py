from pathlib import Path

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration


def generate_launch_description():
    upstream = Path(get_package_share_directory("nav2_bringup")) / "launch/navigation_launch.py"
    params = Path(get_package_share_directory("dieter_nav")) / "config/nav2.yaml"
    arguments = {"params_file": str(params), "use_sim_time": LaunchConfiguration("use_sim_time"), "autostart": "true", "use_composition": "False"}
    return LaunchDescription([
        DeclareLaunchArgument("use_sim_time", default_value="false", choices=["true", "false"]),
        IncludeLaunchDescription(PythonLaunchDescriptionSource(str(upstream)), launch_arguments=arguments.items()),
    ])
