from pathlib import Path

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration


def generate_launch_description():
    upstream = Path(get_package_share_directory("slam_toolbox")) / "launch/online_async_launch.py"
    params = Path(get_package_share_directory("dieter_slam")) / "config/slam_toolbox.yaml"
    arguments = {"slam_params_file": str(params), "use_sim_time": LaunchConfiguration("use_sim_time")}
    return LaunchDescription([
        DeclareLaunchArgument("use_sim_time", default_value="false", choices=["true", "false"]),
        IncludeLaunchDescription(PythonLaunchDescriptionSource(str(upstream)), launch_arguments=arguments.items()),
    ])
