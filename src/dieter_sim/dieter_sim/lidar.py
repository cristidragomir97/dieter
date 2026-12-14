"""Planar raycast LiDAR based on the simulated sensor frame."""

import math

import numpy as np
from sensor_msgs.msg import LaserScan

from .model import mj


def scan_sample(model, data, stamp):
    scan = LaserScan()
    scan.header.stamp = stamp
    scan.header.frame_id = "lidar_link"
    scan.angle_min = -math.pi
    scan.angle_increment = math.tau / 360
    scan.angle_max = math.pi - scan.angle_increment
    scan.range_min = 0.05
    scan.range_max = 12.0
    scan.scan_time = 0.1
    sensor = data.body("lidar_link")
    rotation = sensor.xmat.reshape(3, 3)
    hit = np.empty(1, dtype=np.int32)
    for index in range(360):
        angle = scan.angle_min + index * scan.angle_increment
        direction = rotation @ np.array([math.cos(angle), math.sin(angle), 0])
        distance = mj.mj_ray(model, data, sensor.xpos, direction, None, 1, -1, hit)
        scan.ranges.append(distance if 0.05 <= distance <= 12 else math.inf)
    return scan
