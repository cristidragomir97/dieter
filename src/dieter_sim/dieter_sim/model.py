"""Generate the MuJoCo scene directly from the selected Xacro."""

import math
import os
import xml.etree.ElementTree as ET
from pathlib import Path

import mujoco as mj
import xacro

def description_share():
    override = os.environ.get("DIETER_DESCRIPTION_SHARE")
    if override:
        return Path(override)
    from ament_index_python.packages import get_package_share_directory

    return Path(get_package_share_directory("dieter_description"))


def config(motor="115", drive="2wd", plate="luxonis"):
    return {"motor_type": motor, "drive_mode": drive, "face_plate": plate}


def robot(cfg):
    path = description_share() / "urdf/robot.urdf.xacro"
    return ET.fromstring(xacro.process_file(str(path), mappings=cfg).toxml())


def numbers(s):
    return [float(v) for v in s.split()]


def scene(cfg, visual=True, *, urdf=None):
    if urdf is None:
        urdf = robot(cfg)
    el = ET.SubElement
    root = ET.Element("mujoco", model="dieter")
    el(root, "compiler", angle="radian", inertiafromgeom="false")
    el(
        root,
        "option",
        timestep="0.001" if cfg["drive_mode"] == "4wd" else "0.002",
        impratio="10",
        integrator="implicitfast",
        cone="elliptic",
    )
    assets = el(root, "asset")
    el(
        assets,
        "texture",
        name="tiles",
        type="2d",
        builtin="checker",
        width="512",
        height="512",
        rgb1=".48 .51 .54",
        rgb2=".56 .59 .62",
    )
    el(
        assets,
        "material",
        name="floor",
        texture="tiles",
        texrepeat="2 2",
        texuniform="true",
    )
    world = el(root, "worldbody")
    el(world, "light", pos="0 -1 3", dir="0 .3 -1")
    el(
        world,
        "geom",
        name="ground",
        type="plane",
        size="0 0 .1",
        material="floor",
        contype="1",
        conaffinity="2",
        friction=".85 .003 .0001",
    )
    # Asymmetric test enclosure for range sensing and mapping.
    for pos, size in [
        ("3 0 .45", ".05 3 .45"),
        ("-3 0 .45", ".05 3 .45"),
        ("0 3 .45", "3 .05 .45"),
        ("0 -3 .45", "3 .05 .45"),
        ("1.6 1.1 .35", ".4 .2 .35"),
        ("-1 -1.6 .25", ".25 .5 .25"),
    ]:
        el(
            world,
            "geom",
            type="box",
            pos=pos,
            size=size,
            rgba=".34 .47 .51 1",
            contype="1",
            conaffinity="2",
        )
    base = el(world, "body", name="base_footprint", pos="0 0 .001")
    el(base, "freejoint", name="free")
    acts = el(root, "actuator")
    contacts = el(root, "contact")
    colors = {
        m.get("name"): m.find("color").get("rgba") for m in urdf.findall("material")
    }
    meshes = {}
    mesh_dir = description_share() / "meshes" if visual else None

    def visit(name, parent):
        for j in urdf.findall("joint"):
            if j.find("parent").get("link") != name:
                continue
            n = j.find("child").get("link")
            link = urdf.find(f"link[@name='{n}']")
            origin = j.find("origin")
            body = el(
                parent,
                "body",
                name=n,
                pos=origin.get("xyz"),
                euler=origin.get("rpy", "0 0 0"),
            )
            inert = link.find("inertial")
            if inert is not None:
                mat = inert.find("inertia")
                el(
                    body,
                    "inertial",
                    mass=inert.find("mass").get("value"),
                    pos=inert.find("origin").get("xyz")
                    if inert.find("origin") is not None
                    else "0 0 0",
                    fullinertia=" ".join(
                        mat.get(k) for k in ["ixx", "iyy", "izz", "ixy", "ixz", "iyz"]
                    ),
                )
            if j.get("type") not in {"fixed", "continuous"}:
                raise ValueError(f"Unsupported joint type: {j.get('type')}")
            if j.get("type") == "continuous":
                driven = n.endswith("_wheel")
                # Estimated inertia reflected through the 25:1 gearbox.
                # A bare wheel with the M42 torque cap oscillates at the 4WD step size.
                armature = "0.0008" if driven and cfg["motor_type"] == "brushless" else "0.00001"
                el(
                    body,
                    "joint",
                    name=j.get("name"),
                    axis=j.find("axis").get("xyz"),
                    damping="0.001",
                    armature=armature,
                )
                if driven:
                    torque, rpm = {
                        "115": (0.96, 115),
                        "210": (0.25, 98),
                        "315": (0.55, 200),
                        # Pololu 4753 at 12 V, maximum efficiency operating point.
                        "37d": (2.2 * 0.0980665, 180),
                        # StepperOnline's 25:1 table lists 1.6 Nm, below the
                        # 1.9 Nm product headline. Use the lower value in sim.
                        "brushless": (1.60, 120),
                    }[cfg["motor_type"]]
                    limit = rpm * math.pi / 30
                    el(
                        acts,
                        "velocity",
                        name=n,
                        joint=j.get("name"),
                        kv=".6",
                        forcerange=f"{-torque} {torque}",
                        ctrlrange=f"{-limit} {limit}",
                    )
            for c in link.findall("collision"):
                shape = c.find("geometry")[0]
                if shape.tag not in {"box", "cylinder"}:
                    raise ValueError(f"Unsupported collision shape: {shape.tag}")
                size = (
                    " ".join(str(a / 2) for a in numbers(shape.get("size")))
                    if shape.tag == "box"
                    else str(shape.get("radius"))
                    + " "
                    + str(float(shape.get("length")) / 2)
                )
                # A single crowned tyre contact avoids the flat cylinder's spurious
                # torsional resistance. Visual meshes and inertias stay unchanged.
                tyre = n.endswith(("_wheel", "_caster"))
                extra = {}
                if tyre:
                    size = shape.get("radius")
                    extra = {
                        "name": n + "_tread",
                        "priority": "2",
                        "friction": (".45" if n.endswith("_caster") else "1.15")
                        + " .003 .0001",
                    }
                    if cfg["drive_mode"] == "4wd":
                        # Only the floor pair uses the custom rolling model.
                        el(
                            contacts,
                            "pair",
                            geom1="ground",
                            geom2=n + "_tread",
                            condim="1",
                            solref=".005 1",
                        )
                el(
                    body,
                    "geom",
                    **extra,
                    type="sphere" if tyre else shape.tag,
                    size=size,
                    pos=c.find("origin").get("xyz"),
                    euler=c.find("origin").get("rpy"),
                    contype="2",
                    conaffinity="1",
                    group="3",
                    rgba="0 0 0 0",
                    solref=".006 1",
                )
            if visual:
                for i, v in enumerate(link.findall("visual")):
                    uri = v.find("geometry/mesh").get("filename")
                    prefix = "package://dieter_description/meshes/"
                    if not uri.startswith(prefix):
                        raise ValueError(f"Unsupported mesh reference: {uri}")
                    # Several links share a mesh, e.g. front and rear 37D wheels.
                    if uri not in meshes:
                        relative = uri.removeprefix(prefix)
                        preview = mesh_dir / "viewer" / relative
                        path = preview if preview.is_file() else mesh_dir / relative
                        meshes[uri] = n + str(i)
                        el(assets, "mesh", file=str(path), name=meshes[uri], inertia="shell")
                    el(
                        body,
                        "geom",
                        type="mesh",
                        mesh=meshes[uri],
                        contype="0",
                        conaffinity="0",
                        rgba=colors[v.find("material").get("name")],
                    )
            if n == "camera_link":
                el(
                    body,
                    "camera",
                    name="front",
                    pos=".012 0 0",
                    xyaxes="0 -1 0 0 0 1",
                    fovy="60",
                )
            visit(n, body)

    visit("base_footprint", base)
    return ET.tostring(root, encoding="unicode")


def compile_model(cfg, visual=True, *, urdf=None):
    return mj.MjModel.from_xml_string(scene(cfg, visual, urdf=urdf))
