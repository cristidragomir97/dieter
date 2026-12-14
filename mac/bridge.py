"""Optional Docker adapter from ROS snapshots to the native host viewer."""

import io
import os
import select
import socket
import struct
import threading
import time
import uuid
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

import rclpy
from std_msgs.msg import Float64MultiArray, String

from dieter_sim.model import config, mj, scene
from dieter_sim.observation import DESCRIPTION, SNAPSHOT
from protocol import MAX_BUNDLE, canonical, digest, layout, send


def bundle(cfg, description):
    urdf = ET.fromstring(description)
    root = ET.fromstring(scene(cfg, urdf=urdf))
    assets = {}
    for mesh in root.findall("asset/mesh"):
        path = Path(mesh.get("file"))
        name = f"meshes/{path.name}"
        if name not in assets:
            assets[name] = path.read_bytes()
        mesh.set("file", name)
    assets["scene.xml"] = ET.tostring(root)
    model = mj.MjModel.from_xml_string(assets["scene.xml"].decode(), assets)
    physics = mj.MjModel.from_xml_string(scene(cfg, False, urdf=urdf))
    if layout(model) != layout(physics):
        raise ValueError("Host visual model does not match the physics state layout")
    manifest = canonical({
        "root": "scene.xml",
        "mujoco": mj.__version__,
        "layout": layout(model),
        "assets": {name: [len(data), digest(data)] for name, data in assets.items()},
    })
    file = io.BytesIO()
    with zipfile.ZipFile(file, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("manifest.json", manifest)
        for name, data in assets.items():
            archive.writestr(name, data)
    data = file.getvalue()
    if len(data) > MAX_BUNDLE or sum(len(asset) for asset in assets.values()) > MAX_BUNDLE:
        raise ValueError("Visual bundle exceeds size limit")
    hello = canonical({
        "protocol": [1, 0], "session": str(uuid.uuid4()),
        "model_id": digest(manifest), "mujoco": mj.__version__,
        "schema": "time,qpos,qvel,ctrl/f64le", "hz": 30,
    })
    return hello, data


def main():
    rclpy.init()
    node = rclpy.create_node("dieter_host_bridge")
    cfg = config(os.getenv("DIETER_MOTOR", "115"), os.getenv("DIETER_DRIVE", "2wd"),
                 os.getenv("DIETER_FACE_PLATE", "luxonis"))
    state = None
    prepared = None
    seq = 0

    def description(message):
        nonlocal prepared, state
        result = bundle(cfg, message.data)
        state = None
        prepared = result

    def update(message):
        nonlocal seq, state
        seq += 1
        state = struct.pack("!Q", seq) + struct.pack(f"<{len(message.data)}d", *message.data)

    def stream():
        with socket.socket() as listener:
            listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            listener.bind(("0.0.0.0", 9831))
            listener.listen(1)
            listener.settimeout(0.5)
            while rclpy.ok():
                try:
                    client, _ = listener.accept()
                except TimeoutError:
                    continue
                with client:
                    client.settimeout(4)
                    started = time.monotonic()
                    while rclpy.ok() and prepared is None and time.monotonic() - started < 10:
                        time.sleep(0.05)
                    session = prepared
                    if session is None:
                        continue
                    try:
                        for frame in session:
                            send(client, frame)
                        previous = None
                        while rclpy.ok() and prepared is session:
                            # This is a one-way stream. Readability means EOF or
                            # unexpected input, even if physics has stopped updating.
                            if select.select([client], [], [], 1 / 30)[0]:
                                break
                            latest = state
                            if latest is not None and latest is not previous:
                                send(client, latest)
                                previous = latest
                    except OSError:
                        continue

    node.create_subscription(String, "robot_description", description, DESCRIPTION)
    node.create_subscription(Float64MultiArray, "sim/snapshot", update, SNAPSHOT)
    worker = threading.Thread(target=stream, daemon=True)
    worker.start()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, rclpy.executors.ExternalShutdownException):
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()
        worker.join(timeout=5)


if __name__ == "__main__":
    main()
