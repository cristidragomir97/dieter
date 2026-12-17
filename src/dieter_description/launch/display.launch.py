import xacro
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, OpaqueFunction
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare

options = {
    "motor_type": ["115", "210", "315", "37d", "brushless"],
    "drive_mode": ["2wd", "4wd"],
    "face_plate": ["luxonis", "blank"],
}


def display(context):
    root = FindPackageShare("dieter_description").perform(context)
    args = {k: LaunchConfiguration(k).perform(context) for k in options}
    xml = xacro.process_file(root + "/urdf/robot.urdf.xacro", mappings=args).toxml()
    return [
        Node(
            package="robot_state_publisher",
            executable="robot_state_publisher",
            parameters=[{"robot_description": xml}],
        ),
        Node(
            package="joint_state_publisher_gui", executable="joint_state_publisher_gui"
        ),
        Node(
            package="rviz2",
            executable="rviz2",
            arguments=["-d", root + "/rviz/robot.rviz"],
        ),
    ]


def generate_launch_description():
    return LaunchDescription(
        [
            DeclareLaunchArgument(k, default_value=v[0], choices=v)
            for k, v in options.items()
        ]
        + [OpaqueFunction(function=display)]
    )
