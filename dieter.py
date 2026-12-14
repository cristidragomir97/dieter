#!/usr/bin/env python3
"""Start a dieter build and open its local tools."""

import argparse
import json
import os
import socket
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
COMPOSE = ["docker", "compose", "-f", "docker/compose.yml"]
SPECS = (
    ("Motor", "DIETER_MOTOR", ("115", "210", "315"), ("DDSM115", "DDSM210", "DDSM315")),
    ("Drive", "DIETER_DRIVE", ("2wd", "4wd"), ("2WD with casters", "4WD skid steer")),
    (
        "Fascia",
        "DIETER_FACE_PLATE",
        ("luxonis", "blank"),
        ("LiDAR + Luxonis", "LiDAR + blank fascia"),
    ),
)


def run(command, *, capture=False, env=None):
    return subprocess.run(
        command, cwd=ROOT, env=env, check=True, text=True, capture_output=capture
    ).stdout


def compose(*args, capture=False, env=None):
    return run([*COMPOSE, *args], capture=capture, env=env)


def choose(title, options, default=None):
    print(f"\n{title}")
    for index, label in enumerate(options, 1):
        marker = " [current]" if index == default else ""
        print(f"  {index}. {label}{marker}")
    while True:
        reply = input("Select a number: ").strip()
        if not reply and default is not None:
            return default - 1
        if (
            reply.isascii()
            and reply.isdecimal()
            and len(reply) <= len(str(len(options)))
        ):
            selected = int(reply)
            if 1 <= selected <= len(options):
                return selected - 1
        print("Enter one of the listed numbers.")


def select_specs(initial=None):
    selected = {key: (initial or {}).get(key, values[0]) for _, key, values, _ in SPECS}
    while True:
        options = [
            f"{name} · {labels[values.index(selected[key])]}"
            for name, key, values, labels in SPECS
        ]
        choice = choose("Robot configuration", [*options, "Start", "Back"])
        if choice == len(SPECS):
            return selected
        if choice == len(SPECS) + 1:
            return None
        name, key, values, labels = SPECS[choice]
        index = choose(name, [*labels, "Back"], values.index(selected[key]) + 1)
        if index < len(values):
            selected[key] = values[index]


def running_robot():
    return compose("ps", "-q", "--status", "running", "robot", capture=True).strip()


def published_port(service, port):
    binding = compose("port", service, str(port), capture=True).strip()
    return binding.rsplit(":", 1)[1]


def viewer():
    container = running_robot()
    if not container:
        raise RuntimeError("Start the simulator before opening the viewer.")
    current = container_environment(container)
    env = {**os.environ, **{key: current[key] for key in
           ("DIETER_MOTOR", "DIETER_DRIVE", "DIETER_FACE_PLATE", "ROS_DOMAIN_ID")
           if key in current}}
    run([*COMPOSE, "-f", "docker/compose.mac.yml", "up", "-d", "--no-deps", "host-viewer"], env=env)
    port = published_port("host-viewer", 9831)
    run(["mac/mujoco-viewer.sh"], env={**env, "DIETER_PORT": port})


def dashboard():
    url = f"http://127.0.0.1:{published_port('rosboard', 8888)}"
    print(url, flush=True)
    if sys.platform == "darwin":
        run(["open", url])


def container_environment(container):
    template = "{{range .Config.Env}}{{println .}}{{end}}"
    lines = run(["docker", "inspect", "-f", template, container], capture=True)
    return dict(line.split("=", 1) for line in lines.splitlines() if "=" in line)


def start(selection=None, headless=False):
    # Reuse the running simulation profile when changing the robot specs.
    container = running_robot()
    current = container_environment(container) if container else {}
    command = list(COMPOSE)
    if current.get("DIETER_NAV") == "1":
        command.extend(["-f", "docker/compose.nav.yml"])
    open_viewer = not headless and sys.platform == "darwin"
    if open_viewer:
        command.extend(["-f", "docker/compose.mac.yml"])
    env = {**os.environ, **(selection or {})}
    run([*command, "up", "-d", "--build", "--remove-orphans"], env=env)
    url = f"http://127.0.0.1:{published_port('rosboard', 8888)}"
    print(f"ROSboard  {url}", flush=True)
    if open_viewer:
        port = published_port("host-viewer", 9831)
        deadline = time.monotonic() + 20
        while True:
            try:
                with socket.create_connection(
                    ("127.0.0.1", int(port)), timeout=1
                ):
                    break
            except OSError:
                pass
            if time.monotonic() >= deadline:
                raise RuntimeError(
                    "The simulator stream is unavailable. Run ./dieter.py logs robot."
                )
            time.sleep(0.25)
        log_path = ROOT / ".runtime" / "viewer.log"
        log_path.parent.mkdir(exist_ok=True)
        with log_path.open("w") as log:
            subprocess.Popen(
                ["mac/mujoco-viewer.sh"],
                cwd=ROOT,
                env={**env, "DIETER_PORT": port},
                stdin=subprocess.DEVNULL,
                stdout=log,
                stderr=subprocess.STDOUT,
                start_new_session=True,
            )
        print(f"Opening MuJoCo. Viewer log at {log_path.relative_to(ROOT)}")


def menu():
    options = [
        "Configure and start",
        "Open MuJoCo viewer",
        "Open ROSboard",
        "Drive with keyboard",
        "Show status",
        "Stop",
        "Exit",
    ]
    while True:
        try:
            choice = choose("dieter", options)
            if choice == 6:
                return
            if choice == 0:
                container = running_robot()
                current = container_environment(container) if container else {}
                if not current:
                    config = json.loads(
                        compose("config", "--format", "json", capture=True)
                    )
                    current = config["services"]["robot"]["environment"]
                selection = select_specs(current)
                if selection is not None:
                    start(selection)
            elif choice == 1:
                viewer()
            elif choice == 2:
                dashboard()
            elif choice == 3:
                run(["tools/drive.sh"])
            elif choice == 4:
                compose("ps")
            else:
                compose("down", "--remove-orphans")
        except EOFError:
            return
        except KeyboardInterrupt:
            print("\nReturned to menu.")
        except (OSError, RuntimeError, subprocess.CalledProcessError) as error:
            print(f"dieter: {error}", file=sys.stderr)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action")
    startup = commands.add_parser("start", help="start with the Compose configuration")
    startup.add_argument(
        "--headless", action="store_true", help="skip the native viewer"
    )
    for action in ("stop", "status", "viewer", "rosboard", "drive"):
        commands.add_parser(action)
    logs = commands.add_parser("logs")
    logs.add_argument("service", nargs="?", choices=("robot", "rosboard"))
    logs.add_argument("-f", "--follow", action="store_true")
    args = parser.parse_args()
    actions = {
        None: menu,
        "start": lambda: start(headless=args.headless),
        "stop": lambda: compose("down", "--remove-orphans"),
        "status": lambda: compose("ps"),
        "viewer": viewer,
        "rosboard": dashboard,
        "drive": lambda: run(["tools/drive.sh"]),
        "logs": lambda: compose(
            "logs",
            "--tail",
            "100",
            *(["--follow"] if args.follow else []),
            *([args.service] if args.service else []),
        ),
    }
    try:
        actions[args.action]()
    except KeyboardInterrupt:
        return 130
    except (OSError, RuntimeError, subprocess.CalledProcessError) as error:
        print(f"dieter: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
