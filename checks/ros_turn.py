"""Measure live ROS command tracking in the simulation's clear starting area."""

import math
import time

import rclpy
from geometry_msgs.msg import TwistStamped
from rclpy.parameter import Parameter
from nav_msgs.msg import Odometry

rclpy.init()
node = rclpy.create_node("dieter_turn_test", parameter_overrides=[Parameter("use_sim_time", value=True)])
poses = []
sub = node.create_subscription(
    Odometry, "/ground_truth", lambda m: poses.append(m.pose.pose), 1
)
pub = node.create_publisher(TwistStamped, "/cmd_vel", 1)
deadline = time.monotonic() + 8
while not poses or not pub.get_subscription_count() or not node.get_clock().now().nanoseconds:
    if time.monotonic() > deadline:
        raise TimeoutError("Missing simulator")
    rclpy.spin_once(node, timeout_sec=0.1)


def yaw():
    q = poses[-1].orientation
    return 2 * math.atan2(q.z, q.w)


def command(rate, seconds):
    end = time.monotonic() + seconds
    next_send = 0.0
    while time.monotonic() < end:
        if time.monotonic() >= next_send:
            msg = TwistStamped()
            msg.header.stamp = node.get_clock().now().to_msg()
            msg.twist.angular.z = rate
            pub.publish(msg)
            next_send = time.monotonic() + 0.04
        rclpy.spin_once(node, timeout_sec=0.01)


start = yaw()
command(0.85, 2)
command(0.0, 0.5)
turned = yaw() - start
command(-0.85, 2)
command(0.0, 0.5)
print(
    "Turn, return residual (degrees)", math.degrees(turned), math.degrees(yaw() - start)
)
assert 1.36 < turned < 1.95 and abs(yaw() - start) < 0.2
rclpy.shutdown()
