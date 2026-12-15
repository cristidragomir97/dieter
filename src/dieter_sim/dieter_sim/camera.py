"""Render Luxonis RGB-D from coherent, read-only simulation samples."""

import math
from contextlib import ExitStack

import rclpy
from sensor_msgs.msg import CameraInfo, Image
from std_msgs.msg import Float64MultiArray

from .model import compile_model, mj
from .observation import SNAPSHOT, inputs, mirror, stamp


def main():
    rclpy.init()
    node = rclpy.create_node("dieter_camera")
    cfg, urdf = inputs(node)
    # The front lens looks out past the chassis. The physics scene retains
    # the lens, world and obstacles without loading the robot's display meshes.
    model = compile_model(cfg, visual=False, urdf=urdf)
    data = mj.MjData(model)
    pubs = [
        node.create_publisher(Image, "camera/color/image_raw", 2),
        node.create_publisher(Image, "camera/depth/image_raw", 2),
    ]
    info = node.create_publisher(CameraInfo, "camera/color/camera_info", 2)
    width, height = 320, 240
    f = height / 2 / math.tan(math.pi / 6)
    cam = CameraInfo(width=width, height=height, distortion_model="plumb_bob")
    cam.k = [f, 0.0, width / 2, 0.0, f, height / 2, 0.0, 0.0, 1.0]
    cam.p = [f, 0.0, width / 2, 0.0, 0.0, f, height / 2, 0.0, 0.0, 0.0, 1.0, 0.0]
    cam.r = [1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0]
    cam.d = [0.0] * 5
    cam.header.frame_id = "camera_optical_frame"
    renderer = None
    next_sample = 0.0

    with ExitStack() as resources:
        def render(message):
            nonlocal renderer, next_sample
            values = message.data
            if not values or values[0] + 1e-8 < next_sample:
                return
            next_sample = (math.floor((values[0] + 1e-8) * 10) + 1) / 10
            cam.header.stamp = stamp(values[0])
            info.publish(cam)
            active = [pub.get_subscription_count() for pub in pubs]
            if not any(active) or not mirror(model, data, values):
                return
            if renderer is None:
                renderer = resources.enter_context(mj.Renderer(model, height=height, width=width))
            renderer.update_scene(data, camera="front")
            for depth, (pub, subscribed) in enumerate(zip(pubs, active)):
                if not subscribed:
                    continue
                if depth:
                    renderer.enable_depth_rendering()
                else:
                    renderer.disable_depth_rendering()
                img = renderer.render()
                pub.publish(Image(
                    header=cam.header, height=height, width=width,
                    encoding="32FC1" if depth else "rgb8",
                    step=img.strides[0], data=img.tobytes(),
                ))

        node.create_subscription(Float64MultiArray, "sim/snapshot", render, SNAPSHOT)
        try:
            rclpy.spin(node)
        except (KeyboardInterrupt, rclpy.executors.ExternalShutdownException):
            pass
        finally:
            node.destroy_node()
            rclpy.try_shutdown()
