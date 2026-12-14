"""Check installed ROS sensor topics and coherent simulation sample timestamps."""

import argparse
import time

import rclpy
from rclpy.qos import qos_profile_sensor_data
from rosgraph_msgs.msg import Clock
from sensor_msgs.msg import CameraInfo, Image, LaserScan


def ns(stamp):
    return stamp.sec * 1_000_000_000 + stamp.nanosec


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fascia", choices=["blank", "luxonis"])
    args = parser.parse_args()
    rclpy.init()
    node = rclpy.create_node("dieter_sensor_check")
    clocks = []
    scans = []
    samples = {}

    def record(label, message):
        stamp = ns(message.header.stamp)
        assert stamp > 0
        assert message.header.frame_id == "camera_optical_frame"
        assert (message.width, message.height) == (320, 240)
        if label == "color":
            assert message.encoding == "rgb8"
        if label == "depth":
            assert message.encoding == "32FC1"
        samples.setdefault(stamp, set()).add(label)

    def scan(message):
        assert message.header.frame_id == "lidar_link"
        assert len(message.ranges) == 360
        assert abs(message.range_min - 0.05) < 1e-6 and message.range_max == 12.0
        scans.append(ns(message.header.stamp))

    node.create_subscription(Clock, "/clock", lambda m: clocks.append(ns(m.clock)), 10)
    node.create_subscription(LaserScan, "/scan", scan, qos_profile_sensor_data)
    camera_topics = {
        "/camera/color/image_raw": (Image, "color"),
        "/camera/depth/image_raw": (Image, "depth"),
        "/camera/color/camera_info": (CameraInfo, "info"),
    }
    if args.fascia == "luxonis":
        for topic, (msg_type, label) in camera_topics.items():
            node.create_subscription(
                msg_type, topic, lambda m, label=label: record(label, m), qos_profile_sensor_data,
            )
    try:
        until = time.monotonic() + 15
        coherent = []
        while time.monotonic() < until:
            rclpy.spin_once(node, timeout_sec=0.1)
            observed_clock = set(clocks)
            coherent = [key for key, labels in samples.items()
                        if len(labels) == 3 and key in observed_clock]
            if len(scans) >= 5 and (coherent or args.fascia == "blank"):
                break
        assert len(scans) >= 5 and scans[0] > 0
        assert len(clocks) > 2 and clocks == sorted(set(clocks))
        assert node.count_publishers("/clock") == 1
        assert all((b - a) % 100_000_000 == 0 for a, b in zip(scans, scans[1:]))
        if args.fascia == "blank":
            assert all(node.count_publishers(topic) == 0 for topic in camera_topics)
        else:
            assert coherent
        print(f"{args.fascia}: {len(scans)} scans, {len(coherent)} coherent RGB-D samples")
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
