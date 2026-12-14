"""Measure braking on command loss and reverse response in a fresh basic simulation."""

import time

import rclpy
from geometry_msgs.msg import TwistStamped
from nav_msgs.msg import Odometry
from rclpy.parameter import Parameter


def main():
    rclpy.init()
    node = rclpy.create_node("dieter_watchdog_check", parameter_overrides=[
        Parameter("use_sim_time", value=True),
    ])
    publisher = node.create_publisher(TwistStamped, "/cmd_vel", 1)
    last = None

    def observe(message):
        nonlocal last
        last = message

    node.create_subscription(Odometry, "/ground_truth", observe, 1)

    def spin(seconds, speed=None):
        end = time.monotonic() + seconds
        next_send = 0.0
        while time.monotonic() < end:
            if speed is not None and time.monotonic() >= next_send:
                command = TwistStamped()
                command.header.stamp = node.get_clock().now().to_msg()
                command.twist.linear.x = speed
                publisher.publish(command)
                next_send = time.monotonic() + 0.04
            rclpy.spin_once(node, timeout_sec=0.01)

    try:
        until = time.monotonic() + 15
        while last is None or not publisher.get_subscription_count() or not node.get_clock().now().nanoseconds:
            if time.monotonic() >= until:
                raise TimeoutError("Missing simulator clock, state or controller")
            rclpy.spin_once(node, timeout_sec=0.1)
        initial = last.pose.pose.position.x
        spin(1.0, 0.12)
        forward = last.pose.pose.position.x - initial
        assert forward > 0.04
        spin(1.0)
        stopped = last.pose.pose.position.x
        spin(0.35)
        drift = abs(last.pose.pose.position.x - stopped)
        assert drift < 0.01 and abs(last.twist.twist.linear.x) < 0.015
        spin(1.0, -0.12)
        reverse = stopped - last.pose.pose.position.x
        assert reverse > 0.04
        spin(0.35, 0.0)
        print(f"Forward {forward:.3f} m, drift after watchdog {drift:.4f} m, reverse {reverse:.3f} m")
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
