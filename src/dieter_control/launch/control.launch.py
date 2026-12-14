from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, EmitEvent, RegisterEventHandler
from launch.event_handlers import OnProcessExit
from launch.events import Shutdown
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    params = LaunchConfiguration("params_file")
    manager = Node(
        package="controller_manager", executable="ros2_control_node",
        parameters=[params], output="screen",
    )
    spawner = Node(
        package="controller_manager", executable="spawner", output="screen",
        arguments=["joint_state_broadcaster", "drive", "--param-file", params,
                   "--controller-manager-timeout", "30",
                   "--switch-timeout", "15", "--service-call-timeout", "20",
                   "--controller-ros-args",
                   ["--ros-args -r drive/cmd_vel:=", LaunchConfiguration("command_topic"),
                    " -r drive/odom:=", LaunchConfiguration("wheel_odom_topic")]],
    )

    def spawner_exit(event, context):
        if event.returncode:
            return [EmitEvent(event=Shutdown(reason="Controller spawner failed"))]
        return []

    return LaunchDescription([
        DeclareLaunchArgument("params_file"),
        DeclareLaunchArgument("command_topic", default_value="cmd_vel"),
        DeclareLaunchArgument("wheel_odom_topic", default_value="odom"),
        RegisterEventHandler(OnProcessExit(target_action=spawner, on_exit=spawner_exit)),
        RegisterEventHandler(OnProcessExit(
            target_action=manager,
            on_exit=[EmitEvent(event=Shutdown(reason="Controller manager exited"))],
        )),
        manager, spawner,
    ])
