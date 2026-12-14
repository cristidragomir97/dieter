"""Framing for Dieter's transitional, read-only host adapter."""

import json
import struct
from hashlib import sha256

MAX_BUNDLE = 96 * 1024 * 1024
MAX_HELLO = 65536


def send(sock, payload):
    sock.sendall(struct.pack("!I", len(payload)))
    sock.sendall(payload)


def receive(stream, limit):
    header = stream.read(4)
    if len(header) != 4:
        raise EOFError("Simulation connection closed")
    size, = struct.unpack("!I", header)
    if not 0 < size <= limit:
        raise ValueError(f"Invalid frame size {size}")
    payload = stream.read(size)
    if len(payload) != size:
        raise EOFError("Incomplete simulation frame")
    return payload


def digest(data):
    return sha256(data).hexdigest()


def canonical(data):
    return json.dumps(data, sort_keys=True, separators=(",", ":")).encode()


def layout(model):
    return [
        model.nq, model.nv, model.nu,
        [[model.joint(i).name, int(model.jnt_type[i]), int(model.jnt_qposadr[i]),
          int(model.jnt_dofadr[i])] for i in range(model.njnt)],
        [model.actuator(i).name for i in range(model.nu)],
    ]
