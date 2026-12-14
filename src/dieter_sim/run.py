import json
import math
import os
import socketserver
import subprocess
import threading
import time

import numpy as np
import rclpy
from geometry_msgs.msg import TransformStamped
from nav_msgs.msg import Odometry
from rclpy.node import Node
from sensor_msgs.msg import JointState, LaserScan
from tf2_msgs.msg import TFMessage

from dieter_control import setup

from .model import compile_model, config, mj, robot
from .traction import advance


class Stream(socketserver.BaseRequestHandler):
    def handle(self):
        try:
            self.request.settimeout(2)
            self.request.sendall((json.dumps(self.server.cfg) + "\n").encode())
            while rclpy.ok():
                self.request.sendall(self.server.snapshot)
                time.sleep(1 / 40)
        except OSError:
            return


class Server(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


def main():
    cfg = config(
        os.getenv("DIETER_MOTOR", "115"),
        os.getenv("DIETER_DRIVE", "2wd"),
        os.getenv("DIETER_FACE_PLATE", "luxonis"),
    )
    nav = os.getenv("DIETER_NAV") == "1"
    setup(robot(cfg), nav)
    m = compile_model(cfg, False)
    d = mj.MjData(m)
    rclpy.init()
    node = Node("dieter_physics")
    pub = node.create_publisher(JointState, "robot_joint_states", 10)
    truth = node.create_publisher(Odometry, "ground_truth", 10)
    if nav:
        odom = node.create_publisher(Odometry, "odom", 10)
        transforms = node.create_publisher(TFMessage, "/tf", 10)
    scan = node.create_publisher(LaserScan, "scan", 5)
    names = [m.joint(i).name for i in range(1, m.njnt)]
    last = 0

    def apply(msg):
        nonlocal last
        driven = [n for n in msg.name if n.endswith("_wheel_joint")]
        names_in = driven if len(msg.velocity) == len(driven) else msg.name
        for n, v in zip(names_in, msg.velocity):
            if n.endswith("_wheel_joint") and math.isfinite(v):
                d.actuator(n.removesuffix("_joint")).ctrl[0] = v
                last = time.monotonic()

    node.create_subscription(JointState, "robot_joint_commands", apply, 1)
    server = Server(("0.0.0.0", 9831), Stream)
    server.cfg = cfg
    server.snapshot = d.qpos.astype("<f8").tobytes()
    threading.Thread(target=server.serve_forever, daemon=True).start()
    params = "/tmp/dieter-control.yaml"
    children = []

    def spawn(*args):
        children.append(subprocess.Popen(args))

    spawn(
        "ros2",
        "run",
        "robot_state_publisher",
        "robot_state_publisher",
        "/tmp/dieter.urdf",
    )
    spawn(
        "ros2",
        "run",
        "controller_manager",
        "ros2_control_node",
        "--ros-args",
        "--params-file",
        params,
        "-r",
        "/drive/cmd_vel:=/cmd_vel",
        "-r",
        "/drive/odom:=/wheel_odom" if nav else "/drive/odom:=/odom",
    )
    spawn(
        "ros2",
        "run",
        "controller_manager",
        "spawner",
        "joint_state_broadcaster",
        "drive",
        "--param-file",
        params,
    )
    if cfg["face_plate"] == "luxonis":
        import sys

        spawn(sys.executable, "-m", "dieter_sim.camera")
    if nav:
        from .navigation import start

        start(spawn)
    deadline = time.monotonic()
    step = 0
    try:
        while rclpy.ok():
            if any(
                p.poll() is not None for p in children[:2] + children[3:]
            ) or children[2].poll() not in (0, None):
                raise RuntimeError("ROS launch failed")
            rclpy.spin_once(node, timeout_sec=0)
            if time.monotonic() - last > 0.5:
                d.ctrl[:] = 0
            advance(m, d, 0.01)
            server.snapshot = d.qpos.astype("<f8").tobytes()
            msg = JointState()
            msg.header.stamp = node.get_clock().now().to_msg()
            msg.name = names
            msg.position = d.qpos[7:].tolist()
            msg.velocity = d.qvel[6:].tolist()
            pub.publish(msg)
            od = Odometry()
            od.header.stamp = msg.header.stamp
            od.header.frame_id = "world"
            od.child_frame_id = "base_footprint"
            p = od.pose.pose
            p.position.x, p.position.y, p.position.z = d.qpos[:3].tolist()
            p.orientation.w, p.orientation.x, p.orientation.y, p.orientation.z = d.qpos[
                3:7
            ].tolist()
            (
                od.twist.twist.linear.x,
                od.twist.twist.linear.y,
                od.twist.twist.linear.z,
            ) = (d.xmat[1].reshape(3, 3).T @ d.qvel[:3]).tolist()
            (
                od.twist.twist.angular.x,
                od.twist.twist.angular.y,
                od.twist.twist.angular.z,
            ) = d.qvel[3:6].tolist()
            truth.publish(od)
            if nav:
                od.header.frame_id = "odom"
                odom.publish(od)
                tf = TransformStamped(header=od.header, child_frame_id="base_footprint")
                (
                    tf.transform.translation.x,
                    tf.transform.translation.y,
                    tf.transform.translation.z,
                ) = d.qpos[:3].tolist()
                tf.transform.rotation = p.orientation
                transforms.publish(TFMessage(transforms=[tf]))
            if step % 10 == 0:
                ls = LaserScan()
                ls.header.stamp = msg.header.stamp
                ls.header.frame_id = "lidar_link"
                ls.angle_min = -math.pi
                ls.angle_increment = math.tau / 360
                ls.angle_max = math.pi - ls.angle_increment
                ls.range_min = 0.05
                ls.range_max = 12.0
                ls.scan_time = 0.1
                b = d.body("lidar_link")
                for t in range(360):
                    a = ls.angle_min + t * ls.angle_increment
                    direction = b.xmat.reshape(3, 3) @ np.array(
                        [math.cos(a), math.sin(a), 0]
                    )
                    r = mj.mj_ray(
                        m,
                        d,
                        b.xpos,
                        direction,
                        None,
                        1,
                        -1,
                        np.empty(1, dtype=np.int32),
                    )
                    ls.ranges.append(r if 0.05 <= r <= 12 else math.inf)
                scan.publish(ls)
            step += 1
            deadline = max(deadline + 0.01, time.monotonic() - 0.02)
            time.sleep(max(0.0, deadline - time.monotonic()))
    except (KeyboardInterrupt, rclpy.executors.ExternalShutdownException):
        pass
    finally:
        server.shutdown()
        server.server_close()
        for p in children:
            if p.poll() is None:
                p.terminate()
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
