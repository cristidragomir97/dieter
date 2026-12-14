"""Authoritative simulator, independent of launch orchestration and viewers."""

import math
import signal
import time

import rclpy
from geometry_msgs.msg import TransformStamped
from nav_msgs.msg import Odometry
from rclpy.signals import SignalHandlerOptions
from rosgraph_msgs.msg import Clock
from sensor_msgs.msg import JointState, LaserScan
from std_msgs.msg import Float64MultiArray
from tf2_msgs.msg import TFMessage

from .lidar import scan_sample
from .model import compile_model, mj
from .observation import SNAPSHOT, inputs, stamp
from .traction import advance


def wheel_command(message, joints, actuator_ids):
    names = list(message.name)
    if len(names) != len(set(names)) or not set(names) <= joints:
        return None
    if message.position or message.effort or not all(map(math.isfinite, message.velocity)):
        return None
    driven = [name for name in names if name in actuator_ids]
    if set(driven) != actuator_ids.keys():
        return None
    # Jazzy's JointStateTopicSystem lists passive joints but packs only
    # commanded velocities. Also accept arrays aligned to the full names list.
    if len(message.velocity) == len(names):
        return {actuator_ids[n]: v for n, v in zip(names, message.velocity) if n in actuator_ids}
    if len(message.velocity) == len(driven):
        return {actuator_ids[n]: v for n, v in zip(driven, message.velocity)}
    return None


def main():
    rclpy.init(signal_handler_options=SignalHandlerOptions.NO)
    stopping = False

    def stop(signum, frame):
        nonlocal stopping
        stopping = True

    signal.signal(signal.SIGINT, stop)
    signal.signal(signal.SIGTERM, stop)
    node = rclpy.create_node("dieter_physics")
    cfg, urdf = inputs(node)
    truth_odom = node.declare_parameter("odometry", "wheel").value == "ground_truth"
    model = compile_model(cfg, False, urdf=urdf)
    data = mj.MjData(model)
    mj.mj_forward(model, data)

    joints_pub = node.create_publisher(JointState, "robot_joint_states", 10)
    truth = node.create_publisher(Odometry, "ground_truth", 10)
    odom = node.create_publisher(Odometry, "odom", 10) if truth_odom else None
    tf = node.create_publisher(TFMessage, "tf", 10) if truth_odom else None
    scan = node.create_publisher(LaserScan, "scan", 5)
    clock = node.create_publisher(Clock, "/clock", 10)
    snapshots = node.create_publisher(Float64MultiArray, "sim/snapshot", SNAPSHOT)
    names = [model.joint(i).name for i in range(1, model.njnt)]
    joints = set(names)
    actuators = {
        model.joint(int(model.actuator_trnid[i, 0])).name: i for i in range(model.nu)
    }
    last = -math.inf

    def apply(message):
        nonlocal last
        command = wheel_command(message, joints, actuators)
        if command is None:
            return
        for index, value in command.items():
            low, high = model.actuator_ctrlrange[index]
            data.ctrl[index] = max(low, min(high, value))
        last = time.monotonic()

    node.create_subscription(JointState, "robot_joint_commands", apply, 1)
    deadline = time.monotonic()
    step = 0
    try:
        while not stopping and rclpy.ok():
            rclpy.spin_once(node, timeout_sec=0)
            if not rclpy.ok():
                break
            if time.monotonic() - last > 0.5:
                data.ctrl[:] = 0
            advance(model, data, 0.01)
            # MuJoCo integrates qpos after computing forward kinematics.
            # Refresh transforms before stamping this pose and raycasting.
            mj.mj_kinematics(model, data)
            now = stamp(data.time)
            clock.publish(Clock(clock=now))

            msg = JointState()
            msg.header.stamp = now
            msg.name = names
            msg.position = data.qpos[7:].tolist()
            msg.velocity = data.qvel[6:].tolist()
            joints_pub.publish(msg)

            measured = Odometry()
            measured.header.stamp = now
            measured.header.frame_id = "world"
            measured.child_frame_id = "base_footprint"
            p = measured.pose.pose
            p.position.x, p.position.y, p.position.z = data.qpos[:3].tolist()
            p.orientation.w, p.orientation.x, p.orientation.y, p.orientation.z = data.qpos[3:7].tolist()
            linear = data.xmat[1].reshape(3, 3).T @ data.qvel[:3]
            measured.twist.twist.linear.x, measured.twist.twist.linear.y, measured.twist.twist.linear.z = linear.tolist()
            (measured.twist.twist.angular.x, measured.twist.twist.angular.y,
             measured.twist.twist.angular.z) = data.qvel[3:6].tolist()
            truth.publish(measured)
            if odom is not None:
                measured.header.frame_id = "odom"
                odom.publish(measured)
                transform = TransformStamped(header=measured.header, child_frame_id="base_footprint")
                transform.transform.translation.x = p.position.x
                transform.transform.translation.y = p.position.y
                transform.transform.translation.z = p.position.z
                transform.transform.rotation = p.orientation
                tf.publish(TFMessage(transforms=[transform]))
            if step % 10 == 0:
                scan.publish(scan_sample(model, data, now))
            if step % 2 == 0 and snapshots.get_subscription_count():
                snapshots.publish(Float64MultiArray(
                    data=[data.time] + data.qpos.tolist() + data.qvel.tolist() + data.ctrl.tolist()
                ))
            step += 1
            deadline = max(deadline + 0.01, time.monotonic() - 0.02)
            time.sleep(max(0.0, deadline - time.monotonic()))
    except (KeyboardInterrupt, rclpy.executors.ExternalShutdownException):
        pass
    finally:
        data.ctrl[:] = 0
        node.destroy_node()
        rclpy.try_shutdown()
