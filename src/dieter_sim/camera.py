"""Read-only RGB-D renderer. Keep rasterisation outside the physics loop."""

import json
import math
import socket

import numpy as np
import rclpy
from sensor_msgs.msg import CameraInfo, Image

from .model import compile_model, mj


def main():
    with socket.create_connection(("127.0.0.1", 9831), timeout=5) as sock:
        stream = sock.makefile("rb")
        model = compile_model(json.loads(stream.readline()))
        data = mj.MjData(model)
        rclpy.init()
        node = rclpy.create_node("dieter_camera")
        topics = ["/camera/color/image_raw", "/camera/depth/image_raw"]
        pubs = [node.create_publisher(Image, t, 2) for t in topics]
        info = node.create_publisher(CameraInfo, "/camera/color/camera_info", 2)
        w, h = 320, 240
        f = h / 2 / math.tan(math.pi / 6)
        cam = CameraInfo(width=w, height=h, distortion_model="plumb_bob")
        cam.k = [f, 0.0, w / 2, 0.0, f, h / 2, 0.0, 0.0, 1.0]
        cam.p = [f, 0.0, w / 2, 0.0, 0.0, f, h / 2, 0.0, 0.0, 0.0, 1.0, 0.0]
        cam.r = [1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0]
        cam.d = [0.0] * 5
        cam.header.frame_id = "camera_optical_frame"
        with mj.Renderer(model, height=h, width=w) as renderer:
            frame = 0
            while rclpy.ok():
                buf = stream.read(8 * model.nq)
                if len(buf) != 8 * model.nq:
                    break
                frame += 1
                if frame % 4:
                    continue
                cam.header.stamp = node.get_clock().now().to_msg()
                info.publish(cam)
                if not any(pub.get_subscription_count() for pub in pubs):
                    continue
                data.qpos[:] = np.frombuffer(buf, dtype="<f8")
                mj.mj_forward(model, data)
                renderer.update_scene(data, camera="front")
                for i, pub in enumerate(pubs):
                    if not pub.get_subscription_count():
                        continue
                    if i:
                        renderer.enable_depth_rendering()
                    else:
                        renderer.disable_depth_rendering()
                    img = renderer.render()
                    pub.publish(
                        Image(
                            header=cam.header,
                            height=h,
                            width=w,
                            encoding=["rgb8", "32FC1"][i],
                            step=img.strides[0],
                            data=img.tobytes(),
                        )
                    )


if __name__ == "__main__":
    main()
