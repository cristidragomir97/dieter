"""Check installed Xacro, control, physics and renderer agreement."""

import itertools
from pathlib import Path
import xml.etree.ElementTree as ET

import numpy as np
import pytest
import xacro
from ament_index_python.packages import get_package_share_directory

from dieter_control import controller_parameters
from dieter_sim.model import compile_model, config, mj
from dieter_sim.observation import layout
from dieter_sim.physics import wheel_command
from dieter_sim.traction import advance
from sensor_msgs.msg import JointState


@pytest.mark.parametrize("motor,drive,plate", itertools.product(
    ("115", "210", "315", "37d", "brushless"), ("2wd", "4wd"), ("luxonis", "blank")
))
def test_variant(motor, drive, plate):
    cfg = config(motor, drive, plate)
    bringup = Path(get_package_share_directory("dieter_bringup_sim"))
    control = Path(get_package_share_directory("dieter_control"))
    urdf = ET.fromstring(xacro.process_file(
        str(bringup / "urdf/robot.sim.xacro"), mappings=cfg,
    ).toxml())
    params = controller_parameters(urdf, control / "config/controllers.yaml", wheel_odom_tf=True)
    wheels = params["drive"]["ros__parameters"]
    count = int(drive[0])
    assert len(wheels["left_wheel_names"]) == len(wheels["right_wheel_names"]) == count // 2

    physics = compile_model(cfg, False, urdf=urdf)
    visual = compile_model(cfg, True, urdf=urdf)
    assert layout(physics) == layout(visual)
    assert physics.nu == count
    if motor == "brushless":
        assert wheels["wheel_separation"] == pytest.approx(0.334)
        assert wheels["wheel_radius"] == pytest.approx(0.048)
        assert physics.actuator_ctrlrange[:, 1] == pytest.approx([4 * np.pi] * count)
        assert physics.actuator_forcerange[:, 1] == pytest.approx([1.6] * count)
        motion = mj.MjData(physics)
        advance(physics, motion, 0.4)
        motion.ctrl[:] = 4.0
        advance(physics, motion, 1.0)
        assert motion.qpos[0] > 0.1
        assert np.max(np.abs(motion.qvel[physics.jnt_dofadr[physics.actuator_trnid[:, 0]]] - 4.0)) < 0.5
    assert physics.ncam == (plate == "luxonis")
    assert physics.body_mass.sum() == pytest.approx(
        sum(float(x.get("value")) for x in urdf.findall(".//mass")), abs=1e-6,
    )
    data = mj.MjData(visual)
    # Check the documented common costmap disk, including free swivel motion.
    for angle in (0, np.pi / 2, np.pi, 3 * np.pi / 2):
        if drive == "2wd":
            data.joint("left_fork_joint").qpos[:] = angle
            data.joint("right_fork_joint").qpos[:] = angle
        mj.mj_forward(visual, data)
        for i, index in enumerate(visual.geom_dataid):
            if visual.geom_type[i] != mj.mjtGeom.mjGEOM_MESH:
                continue
            start = visual.mesh_vertadr[index]
            stop = start + visual.mesh_vertnum[index]
            xy = (
                visual.mesh_vert[start:stop] @ data.geom_xmat[i].reshape(3, 3).T
                + data.geom_xpos[i]
            )[:, :2]
            assert np.max(np.linalg.norm(xy, axis=1)) < 0.28


def test_bridge_joint_state_validation():
    joints = {"left_fork_joint", "front_left_wheel_joint", "front_right_wheel_joint"}
    names = sorted(joints)
    actuators = {"front_left_wheel_joint": 0, "front_right_wheel_joint": 1}
    valid = JointState(name=names, velocity=[1.0, -1.0])
    assert wheel_command(valid, joints, actuators) == {0: 1.0, 1: -1.0}
    assert wheel_command(JointState(name=names, velocity=[1.0]), joints, actuators) is None
    assert wheel_command(
        JointState(name=names, velocity=[float("nan"), -1.0]), joints, actuators,
    ) is None
    assert wheel_command(
        JointState(name=[*names, "unknown"], velocity=[1.0, -1.0]), joints, actuators,
    ) is None
