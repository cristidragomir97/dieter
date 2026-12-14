"""Local read-only snapshots, with model layout shared by render consumers."""

import math
import xml.etree.ElementTree as ET

from builtin_interfaces.msg import Time
from rclpy.qos import DurabilityPolicy, QoSProfile, ReliabilityPolicy

from .model import config, mj

SNAPSHOT = QoSProfile(depth=1, reliability=ReliabilityPolicy.BEST_EFFORT)
DESCRIPTION = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)


def stamp(seconds):
    sec, nanosec = divmod(round(seconds * 1_000_000_000), 1_000_000_000)
    return Time(sec=sec, nanosec=nanosec)


def inputs(node):
    selected = {
        key: node.declare_parameter(key, value).value for key, value in config().items()
    }
    text = node.declare_parameter("robot_description", "").value
    if not text:
        raise ValueError("robot_description is required")
    return selected, ET.fromstring(text)


def layout(model):
    return (
        model.nq, model.nv, model.nu,
        tuple((model.joint(i).name, int(model.jnt_type[i]),
               int(model.jnt_qposadr[i]), int(model.jnt_dofadr[i]))
              for i in range(model.njnt)),
        tuple(model.actuator(i).name for i in range(model.nu)),
    )


def mirror(model, data, values):
    if len(values) != 1 + model.nq + model.nv + model.nu or not all(map(math.isfinite, values)):
        return False
    qend, vend = 1 + model.nq, 1 + model.nq + model.nv
    data.time = values[0]
    data.qpos[:] = values[1:qend]
    data.qvel[:] = values[qend:vend]
    data.ctrl[:] = values[vend:]
    mj.mj_forward(model, data)
    return True
