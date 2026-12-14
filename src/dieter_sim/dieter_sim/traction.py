"""Wheel/ground contact model for the four fixed wheels on a flat floor."""

import mujoco as mj
import numpy as np


def advance(m, d, seconds):
    steps = round(seconds / m.opt.timestep)
    if m.nu == 2:
        mj.mj_step(m, d, nstep=steps)
        return
    # In 4WD MuJoCo supplies the normal constraint. Resolve tangential
    # velocity at the actual contact point, including wheel spin. Use
    # compliant longitudinal grip and lower lateral resistance for scrub.
    ground = m.geom("ground").id
    body = m.body("base_footprint").id
    jac = np.empty((3, m.nv))
    original = d.qfrc_applied.copy()
    cap = m.body_subtreemass[body] * abs(m.opt.gravity[2]) / 4
    for _ in range(steps):
        mj.mj_step1(m, d)
        d.qfrc_applied[:] = original
        forward = d.xmat[body, [0, 3]]
        forward /= np.linalg.norm(forward)
        axes = np.array([forward, [-forward[1], forward[0]]])
        for c in d.contact:
            if c.geom1 != ground or c.dim != 1 or c.dist > 0:
                continue
            wheel = m.geom_bodyid[c.geom2]
            mj.mj_jac(m, d, jac, None, c.pos, wheel)
            # Map the tyre force back to both chassis and axle torques.
            basis = axes @ jac[:2]
            slip = basis @ d.qvel
            force = -slip * [215.0, 9.0]
            force *= min(1.0, cap / max(1e-9, np.linalg.norm(force)))
            d.qfrc_applied += basis.T @ force
        mj.mj_step2(m, d)
    d.qfrc_applied[:] = original
