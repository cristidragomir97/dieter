"""Native read-only viewer for the optional Dieter host adapter."""

import argparse
import io
import json
import os
import re
import socket
import struct
import time
import zipfile
from contextlib import nullcontext

import mujoco as mj
import numpy as np

from protocol import MAX_BUNDLE, MAX_HELLO, digest, layout, receive


def receive_model(stream):
    hello = json.loads(receive(stream, MAX_HELLO))
    if (hello["protocol"] != [1, 0] or hello["mujoco"] != mj.__version__
            or hello["schema"] != "time,qpos,qvel,ctrl/f64le"):
        raise ValueError("Unsupported simulator version or state schema")
    with zipfile.ZipFile(io.BytesIO(receive(stream, MAX_BUNDLE))) as archive:
        entries = archive.infolist()
        names = {entry.filename for entry in entries}
        if (len(names) != len(entries) or sum(entry.file_size for entry in entries) > MAX_BUNDLE
                or any(not re.fullmatch(r"manifest\.json|scene\.xml|meshes/[A-Za-z0-9_-]+\.stl", name)
                       for name in names)
                or any((entry.external_attr >> 28) == 10 for entry in entries)):
            raise ValueError("Invalid bundle entries")
        raw = archive.read("manifest.json")
        if digest(raw) != hello["model_id"]:
            raise ValueError("Model manifest digest mismatch")
        manifest = json.loads(raw)
        if (names != {*manifest["assets"], "manifest.json"}
                or manifest["root"] != "scene.xml" or manifest["mujoco"] != mj.__version__):
            raise ValueError("Invalid asset manifest")
        assets = {}
        for name, (size, checksum) in manifest["assets"].items():
            data = archive.read(name)
            if len(data) != size or digest(data) != checksum:
                raise ValueError(f"Asset mismatch: {name}")
            assets[name] = data
    xml = assets["scene.xml"].decode()
    # The transitional adapter emits a flat scene and embedded STL meshes only.
    import xml.etree.ElementTree as ET
    tree = ET.fromstring(xml)
    mesh_files = {name for name in assets if name.startswith("meshes/")}
    if any((key == "file" and (element.tag != "mesh" or value not in mesh_files))
           or key in {"meshdir", "texturedir", "assetdir"}
           for element in tree.iter() for key, value in element.attrib.items()):
        raise ValueError("Scene references files outside its asset bundle")
    if any(element.tag in {"include", "plugin", "extension"} for element in tree.iter()):
        raise ValueError("Unsupported model extension")
    model = mj.MjModel.from_xml_string(xml, assets)
    if layout(model) != manifest["layout"]:
        raise ValueError("Model state layout mismatch")
    print(f"Session {hello['session']}, model {hello['model_id']}", flush=True)
    return model


def display(stream, args):
    model = receive_model(stream)
    data = mj.MjData(model)
    if args.check:
        context = nullcontext()
    else:
        from mujoco import viewer
        context = viewer.launch_passive(model, data, show_left_ui=False, show_right_ui=False)
    previous = -1
    frame_size = 8 * (2 + model.nq + model.nv + model.nu)
    with context as view:
        if view:
            view.cam.distance, view.cam.azimuth, view.cam.elevation = 0.9, 130, -24
        while not view or view.is_running():
            frame = receive(stream, frame_size)
            if len(frame) != frame_size:
                raise ValueError("State frame does not match model dimensions")
            sequence, = struct.unpack_from("!Q", frame)
            values = np.frombuffer(frame, dtype="<f8", offset=8)
            if sequence <= previous or not np.isfinite(values).all() or values[0] < data.time:
                raise ValueError("Invalid state sequence")
            previous = sequence
            qend, vend = 1 + model.nq, 1 + model.nq + model.nv
            with view.lock() if view else nullcontext():
                data.time = values[0]
                data.qpos[:] = values[1:qend]
                data.qvel[:] = values[qend:vend]
                data.ctrl[:] = values[vend:]
                mj.mj_forward(model, data)
                if view and args.follow:
                    view.cam.lookat[:] = data.xpos[model.body(args.follow).id]
            if not view:
                print(f"Received {model.nq} positions at simulation time {data.time:.3f}")
                return
            view.sync()
            if args.smoke:
                print("Native viewer synced", flush=True)
                time.sleep(2)
                return


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=int(os.getenv("DIETER_PORT", "9831")))
    parser.add_argument("--follow")
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--smoke", action="store_true")
    args = parser.parse_args()
    connected = False
    while True:
        try:
            with socket.create_connection((args.host, args.port), timeout=12) as sock:
                connected = True
                with sock.makefile("rb") as stream:
                    display(stream, args)
                    return
        except (OSError, EOFError) as error:
            if args.check or args.smoke or not connected:
                raise SystemExit(str(error)) from error
            print(f"Connection interrupted: {error}. Retrying.", flush=True)
            time.sleep(1)


if __name__ == "__main__":
    main()
