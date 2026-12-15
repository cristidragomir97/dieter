"""Render Dieter's ROS snapshots in an isolated MuJoCo WebViewer."""

import time

import rclpy
from mujoco.studio import launch_web, messages, plugin, viewer_protocol
from std_msgs.msg import Float64MultiArray

from .model import compile_model, mj
from .observation import SNAPSHOT, inputs, layout, mirror


class ReadOnlyReplica(plugin.SimPlugin):
    """Reject WebViewer events that would modify the visual replica."""

    @messages.handler
    def load_model(self, event: messages.LoadModelEvent) -> bool:
        return True

    @messages.handler(priority=messages.Priority.CRITICAL + 1)
    def reset(self, event: messages.ResetEvent) -> bool:
        return True

    @messages.handler
    def edit_state(self, event: messages.StateEvent) -> bool:
        return True

    @messages.handler
    def perturb(self, event: messages.PerturbSnapshot) -> bool:
        return True

    @messages.handler
    def edit_options(self, event: messages.MjOptionSnapshot) -> bool:
        return True

    @messages.handler
    def edit_keyframe(self, event: messages.KeyframeEvent) -> bool:
        return True

    @messages.handler
    def change_threadpool(self, event: messages.ThreadPoolEvent) -> bool:
        return True


def main():
    rclpy.init()
    node = rclpy.create_node("dieter_viewer")
    latest = None
    port = None

    def observe(message):
        nonlocal latest
        latest = message.data

    try:
        cfg, urdf = inputs(node)
        port = node.declare_parameter("viewer_port", 8080).value
        private = node.declare_parameter("viewer_private", True).value
        if not 1 <= port <= 65535:
            raise ValueError(f"Invalid WebViewer port {port}")
        model = compile_model(cfg, urdf=urdf)
        if layout(model) != layout(compile_model(cfg, False, urdf=urdf)):
            raise ValueError("Viewer and physics model layouts differ")
        data = mj.MjData(model)
        node.create_subscription(Float64MultiArray, "sim/snapshot", observe, SNAPSHOT)

        config = viewer_protocol.ViewerConfig(
            title="Dieter", http_port=port, private=private, open_browser=False,
        )
        with launch_web.launch(config, plugins=[ReadOnlyReplica()]) as handle:
            period = 1 / 40
            next_sync = time.monotonic()
            while rclpy.ok() and handle.is_running():
                remaining = next_sync - time.monotonic()
                if remaining > 0:
                    rclpy.spin_once(node, timeout_sec=remaining)
                    continue
                if latest is not None:
                    mirror(model, data, latest)
                    latest = None
                rendered_model, rendered_data = handle.sync(model, data)
                if rendered_model is not model or rendered_data is not data:
                    raise RuntimeError("WebViewer attempted to replace the Dieter replica")
                next_sync = time.monotonic() + period
    except (KeyboardInterrupt, rclpy.executors.ExternalShutdownException):
        pass
    except Exception as error:
        node.get_logger().error(f"WebViewer at port {port if port is not None else 'unknown'}: {error}")
        raise
    finally:
        node.destroy_node()
        rclpy.try_shutdown()
