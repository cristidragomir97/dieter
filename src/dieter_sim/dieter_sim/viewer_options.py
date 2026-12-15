"""Shared validation for direct and composed simulation launches."""

from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration


def viewer_arguments():
    return [
        DeclareLaunchArgument("viewer", default_value="auto", choices=["auto", "web", "none"],
                              description="WebViewer mode (auto defaults to web)."),
        DeclareLaunchArgument("viewer_port", default_value="8080"),
        DeclareLaunchArgument("viewer_private", default_value="true", choices=["true", "false"],
                              description="Bind loopback within the ROS host."),
        DeclareLaunchArgument("headless", default_value="auto", choices=["auto", "true", "false"],
                              description="Deprecated alias for viewer mode."),
    ]


def viewer_options(context):
    mode, raw_port, private, headless = (
        LaunchConfiguration(name).perform(context)
        for name in ("viewer", "viewer_port", "viewer_private", "headless")
    )
    if headless != "auto":
        alias = "none" if headless == "true" else "web"
        if mode not in ("auto", alias):
            raise ValueError("headless and viewer specify conflicting viewer modes")
        mode = alias
    port = int(raw_port)
    if not 1 <= port <= 65535:
        raise ValueError("viewer_port must be between 1 and 65535")
    return "web" if mode == "auto" else mode, port, private == "true"
