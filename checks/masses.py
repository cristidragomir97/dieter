from pathlib import Path
"""Cross-check source volume, Xacro and MJCF masses for every configuration."""

import json
from itertools import product

from dieter_sim.model import compile_model, config, robot

source = json.loads((Path(__file__).resolve().parents[1] / "docs/aluminium.json").read_text())
assert len(source["mm3"]) == 9
al = sum(source["mm3"].values()) * 2700e-9
assert abs(al - source["mass"]) < 1e-8
for motor, n, plate in product(["210", "315", "115"], [2, 4], ["blank", "luxonis"]):
    cfg = config(motor, f"{n}wd", plate)
    root = robot(cfg)
    model = compile_model(cfg, False)
    assert abs(model.body("base_link").mass[0] - al) < 1e-8
    for j in root.findall("joint"):
        name = j.find("child").get("link")
        if name.endswith("_wheel"):
            kg = {"210": 0.260, "315": 0.349, "115": 0.765}[motor]
            assert model.body(name).mass[0] == kg
    print(motor, n, plate, round(model.body_mass.sum(), 4))
