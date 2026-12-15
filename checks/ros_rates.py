"""Measure wall-time ROS publication rates and simulation real-time factor."""

import argparse
import json
import time

import rclpy
from rclpy.qos import qos_profile_sensor_data
from rosgraph_msgs.msg import Clock
from sensor_msgs.msg import Image, JointState, LaserScan
from std_msgs.msg import Float64MultiArray


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seconds", type=float, default=60)
    parser.add_argument("--rgbd", action="store_true", help="subscribe to and activate camera rendering")
    args = parser.parse_args()
    if args.seconds <= 0:
        parser.error("--seconds must be positive")
    rclpy.init()
    node = rclpy.create_node("dieter_rate_check")
    counts = {}
    first_clock = last_clock = None

    def observe_clock(message):
        nonlocal first_clock, last_clock
        now = message.clock.sec + message.clock.nanosec / 1e9
        if first_clock is None:
            first_clock = now
        if last_clock is not None and now <= last_clock:
            raise RuntimeError("/clock stopped increasing or has duplicate publishers")
        last_clock = now

    topics = [
        ("/clock", Clock), ("/scan", LaserScan), ("/joint_states", JointState),
        ("/sim/snapshot", Float64MultiArray),
    ]
    if args.rgbd:
        topics.extend([("/camera/color/image_raw", Image), ("/camera/depth/image_raw", Image)])

    for topic, message_type in topics:
        counts[topic] = 0

        def receive(message, topic=topic):
            counts[topic] += 1
            if topic == "/clock":
                observe_clock(message)

        node.create_subscription(message_type, topic, receive, qos_profile_sensor_data)

    try:
        # Allow DDS discovery and the demand-driven renderer to start.
        warmup = time.monotonic() + 4
        while time.monotonic() < warmup:
            rclpy.spin_once(node, timeout_sec=0.1)
        if node.count_publishers("/clock") != 1 or last_clock is None:
            raise RuntimeError("Expected one advancing /clock publisher")
        for topic in counts:
            counts[topic] = 0
        first_clock = last_clock = None
        start = time.monotonic()
        while time.monotonic() - start < args.seconds:
            rclpy.spin_once(node, timeout_sec=0.1)
        elapsed = time.monotonic() - start
        if first_clock is None or last_clock is None:
            raise RuntimeError("No /clock samples received")
        print(json.dumps({
            "seconds": round(elapsed, 2),
            "real_time_factor": round((last_clock - first_clock) / elapsed, 3),
            "topic_hz": {topic: round(count / elapsed, 2) for topic, count in counts.items()},
        }))
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
