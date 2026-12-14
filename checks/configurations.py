import itertools
import subprocess
import tempfile

from dieter_sim.model import ET, compile_model, config, description_share, mj, robot
from dieter_sim.traction import advance

for args in itertools.product(
    ["210", "315", "115"], ["2wd", "4wd"], ["blank", "luxonis"]
):
    cfg = config(*args)
    urdf = robot(cfg)
    with tempfile.NamedTemporaryFile(suffix=".urdf") as f:
        f.write(ET.tostring(urdf))
        f.flush()
        subprocess.run(
            [
                "cad",
                "urdf",
                "validate",
                f.name,
                "--packages",
                f"dieter_description={description_share()}",
            ],
            check=True,
            stdout=subprocess.DEVNULL,
        )
    m = compile_model(cfg)
    assert m.nu == int(args[1][0])
    assert (
        abs(
            m.body_mass.sum()
            - sum(float(x.get("value")) for x in urdf.findall(".//mass"))
        )
        < 1e-6
    )
    d = mj.MjData(m)
    advance(m, d, 0.4)
    d.ctrl[:] = 4
    advance(m, d, 1.0)
    print(*args, round(m.body_mass.sum(), 4), d.qpos[:3], flush=True)
    assert d.qpos[0] > 0.05 and abs(d.qpos[2]) < 0.01
