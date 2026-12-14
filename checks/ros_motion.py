"""Simulation only. Run inside a fresh dieter container with no other command publisher."""

import time

import rclpy
from geometry_msgs.msg import TwistStamped
from rclpy.parameter import Parameter
from nav_msgs.msg import Odometry

rclpy.init()
n = rclpy.create_node("dieter_test", parameter_overrides=[Parameter("use_sim_time", value=True)])
poses = []
sub = n.create_subscription(
    Odometry, "/ground_truth", lambda msg: poses.append(msg.pose.pose.position.x), 1
)
pub = n.create_publisher(TwistStamped, "/cmd_vel", 1)
deadline = time.monotonic() + 15
while not poses or not pub.get_subscription_count() or not n.get_clock().now().nanoseconds:
    if time.monotonic() > deadline:
        raise TimeoutError("No simulation or command subscriber")
    rclpy.spin_once(n, timeout_sec=0.1)
start = poses[-1]
for v in [0.12] * 20 + [0.0] * 10:
    msg = TwistStamped()
    msg.header.stamp = n.get_clock().now().to_msg()
    msg.twist.linear.x = v
    pub.publish(msg)
    rclpy.spin_once(n, timeout_sec=0.01)
    time.sleep(0.05)
distance = poses[-1] - start
print("Travel (m)", distance)
assert 0.04 < distance < 0.28
rclpy.shutdown()
