"""Keyboard control for the dieter simulator."""
import curses
import time
import rclpy
from geometry_msgs.msg import TwistStamped
from rclpy.parameter import Parameter


def drive(screen):
    screen.timeout(50)
    screen.addstr("W/S forward/reverse   A/D left/right   Arrows also work\n"
                  "Space stop   Q quit   Click this terminal to drive.\n")
    keys = {ord("w"): (.18, 0.), ord("s"): (-.18, 0.),
            ord("a"): (0., .85), ord("d"): (0., -.85)}
    for arrow, key in zip((curses.KEY_UP, curses.KEY_DOWN, curses.KEY_LEFT, curses.KEY_RIGHT), "wsad"):
        keys[arrow] = keys[ord(key)]
    until = 0.
    speed = turn = 0.
    try:
        while rclpy.ok():
            rclpy.spin_once(node, timeout_sec=0)
            key = screen.getch()
            if key in (ord("q"), ord("Q"), 3):
                break
            if key in keys:
                speed, turn = keys[key]
                until = time.monotonic() + .25
            elif key != -1:
                until = 0.
                curses.flushinp()
            if time.monotonic() >= until:
                speed = turn = 0.
            send(speed, turn)
    finally:
        if rclpy.ok():
            send(0., 0.)


def send(speed, turn):
    msg = TwistStamped()
    msg.header.stamp = node.get_clock().now().to_msg()
    msg.twist.linear.x = speed
    msg.twist.angular.z = turn
    pub.publish(msg)


rclpy.init()
node = rclpy.create_node("dieter_keyboard", parameter_overrides=[Parameter("use_sim_time", value=True)])
pub = node.create_publisher(TwistStamped, "/cmd_vel", 1)
try:
    curses.wrapper(drive)
except KeyboardInterrupt:
    pass
finally:
    node.destroy_node()
    rclpy.try_shutdown()
