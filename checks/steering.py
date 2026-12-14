"""Simulate straight, brake and pivot manoeuvres with both turn directions."""

import itertools

import numpy as np

from dieter_sim.model import compile_model, config, mj
from dieter_sim.traction import advance


def test(motor, drive, direction):
    m = compile_model(config(motor, drive), False)
    d = mj.MjData(m)
    advance(m, d, 0.3)
    arms = np.array([m.body(m.actuator(i).name).pos[1] for i in range(m.nu)])
    r = m.geom("front_left_wheel_tread").size[0]
    axle = m.body("front_left_wheel").pos[0] if drive == "2wd" else 0

    def yaw():
        return 2 * np.arctan2(d.qpos[6], d.qpos[3])

    def pivot():
        return d.qpos[:2] + axle * np.array([np.cos(yaw()), np.sin(yaw())])

    def move(v, w, s):
        d.ctrl[:] = (v - w * arms) / r
        advance(m, d, s)

    move(0.18, 0, 1)
    straight = d.qpos[:2].copy()
    assert abs(straight[0] - 0.18) < 0.015 and abs(straight[1]) < 0.005
    move(0, 0, 0.4)
    brake = np.linalg.norm(d.qpos[:2] - straight)
    origin = pivot()
    initial = yaw()
    move(0, direction * 0.85, 2)
    angle = (yaw() - initial) * direction
    move(0, 0, 0.4)
    drift = np.linalg.norm(pivot() - origin)
    overshoot = abs((yaw() - initial) * direction - angle)
    print(
        motor,
        drive,
        direction,
        f"turn {angle:.3f} rad, pivot drift {drift:.4f} m, brake {brake:.4f} m",
    )
    assert (
        abs(angle - 1.7) < 0.17 and drift < 0.01 and brake < 0.01 and overshoot < 0.05
    )


for args in itertools.product(["115", "210", "315"], ["2wd", "4wd"], [1, -1]):
    test(*args)
