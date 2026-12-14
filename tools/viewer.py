"""Read-only native viewer. The container owns time and physics."""

import json
import os
import socket
import sys
from contextlib import nullcontext

import numpy as np

from dieter_sim.model import compile_model, mj

with socket.create_connection(
    ("127.0.0.1", int(os.getenv("DIETER_PORT", "9831"))), timeout=4
) as sock:
    stream = sock.makefile("rb")
    cfg = json.loads(stream.readline(2048))
    model = compile_model(cfg)
    d = mj.MjData(model)
    if "--check" in sys.argv:
        ctx = nullcontext()
    else:
        import mujoco.viewer

        ctx = mujoco.viewer.launch_passive(
            model, d, show_left_ui=False, show_right_ui=False
        )
    with ctx as view:
        if view:
            view.cam.distance = 0.9
            view.cam.azimuth = 130
            view.cam.elevation = -24
        while not view or view.is_running():
            q = np.frombuffer(stream.read(8 * model.nq), dtype="<f8")
            if q.size != model.nq:
                raise SystemExit("Simulator disconnected")
            with view.lock() if view else nullcontext():
                d.qpos[:] = q
                mj.mj_forward(model, d)
                if view:
                    view.cam.lookat[:] = d.xpos[model.body("base_link").id]
            if not view:
                print(cfg, "received", len(q), "positions", q[:3])
                break
            view.sync()
            if "--smoke" in sys.argv:
                print("Native viewer synced", flush=True)
                import time

                time.sleep(2)
                break
