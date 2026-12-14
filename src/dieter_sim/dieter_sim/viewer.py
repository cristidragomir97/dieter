"""Native Linux viewer observing the ROS simulation state."""

import mujoco.viewer
import rclpy
from std_msgs.msg import Float64MultiArray

from .model import compile_model, mj
from .observation import SNAPSHOT, inputs, layout, mirror


def main():
    rclpy.init()
    node = rclpy.create_node("dieter_viewer")
    cfg, urdf = inputs(node)
    model = compile_model(cfg, urdf=urdf)
    if layout(model) != layout(compile_model(cfg, False, urdf=urdf)):
        raise ValueError("Viewer and physics model layouts differ")
    data = mj.MjData(model)
    try:
        with mujoco.viewer.launch_passive(model, data) as viewer:
            def observe(message):
                with viewer.lock():
                    mirror(model, data, message.data)
                viewer.sync()

            node.create_subscription(Float64MultiArray, "sim/snapshot", observe, SNAPSHOT)
            while rclpy.ok() and viewer.is_running():
                rclpy.spin_once(node, timeout_sec=0.1)
    except (KeyboardInterrupt, rclpy.executors.ExternalShutdownException):
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()
