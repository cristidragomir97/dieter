# MuJoCo WebViewer migration

Dieter serves the MuJoCo Studio viewport from the installed `dieter_viewer` ROS node inside the robot container. Physics, RGB-D rendering, and the WebViewer run in separate processes. The viewport compiles the visual model from the same expanded Xacro as physics, checks its state layout, and mirrors the latest `/sim/snapshot` without stepping. It syncs at up to 40 Hz, independently of simulation time. The `web` mode is the default, with `viewer:=none` or `./dieter.py start --headless` for installations without a viewer.

The viewer cannot drive the robot, reset it, replace the model or take ownership of the clock. Dieter's configuration rejects model uploads and the Studio plugin blocks model, reset, state, perturbation, keyframe and solver edits. Direct ROS launch binds loopback by default. Compose binds inside the container and publishes only `127.0.0.1:8080` on the host. Keep untrusted containers off the same Compose network. If the viewer process fails, use `./dieter.py logs robot` to diagnose it and restart the stack to bring the viewer back. If the host port is occupied, set `DIETER_VIEWER_PORT` to a free port before starting.

The manual controller timeout remains 0.7 s, Nav2 remains at 0.4 s, and the physics bridge still zeros actuators after 0.5 s of wall time without a valid wheel command. The viewer stays outside the command path.

## Display mesh memory

The WebViewer loads each mesh URI once and uses lighter copies from `src/dieter_description/meshes/viewer/` where available. The URDF and RViz still use the original meshes. After updating the source STLs, run `uv run tools/viewer_meshes.py` from the repository root and rebuild the robot image. The generator locks open edges where the camera and LiDAR meshes meet. It keeps the original STL if simplification changes the bounds by more than 0.15 mm, changes the surface area by more than 2%, or breaks a closed mesh. It runs offline from the simulator and adds no runtime dependencies.

The front RGB-D camera uses the physics scene, which includes the floor, obstacles and camera pose. It skips the robot display meshes behind the lens. Revisit this assumption if adding an arm or accessory that enters the camera's field of view.

## GPU camera rendering

Both RGB and depth use the same MuJoCo classic renderer and ROS topics. OSMesa software rendering is the default on every platform and works in Apple Silicon Linux containers. The browser has its own graphics context and may use the host GPU independently.

On NVIDIA Linux, use the EGL override with NVIDIA Container Toolkit configured for graphics. On Mesa Linux with a compatible DRM render node, use the DRI override:

```sh
# NVIDIA
docker compose -f docker/compose.yml -f docker/compose.camera-nvidia.yml up -d --build --remove-orphans

# Intel or AMD with a Mesa render node
DIETER_RENDER_DEVICE=/dev/dri/renderD128 \
  docker compose -f docker/compose.yml -f docker/compose.camera-dri.yml up -d --build --remove-orphans
```

The overrides select EGL for the camera process only. Combine them with `docker/compose.nav.yml` to retain the navigation profile. On native Ubuntu, `DIETER_CAMERA_GL=egl ros2 launch dieter_bringup_sim robot.launch.py` selects EGL directly. On WSL 2, try the NVIDIA override only if the container runtime exposes the NVIDIA graphics driver and an EGL device. CUDA or `nvidia-smi` alone does not establish that EGL is available. If EGL cannot initialize, rerun with the base Compose file to restore OSMesa. Host GPU hardware was unavailable for qualification here. [MuJoCo rendering backends](https://mujoco.readthedocs.io/en/latest/programming/rendering.html) · [Docker Desktop WSL GPU support](https://docs.docker.com/desktop/features/gpu/)

Check the actual graphics renderer after selecting an override:

```sh
docker compose -f docker/compose.yml exec -T robot bash -c \
  'MUJOCO_GL="${DIETER_CAMERA_GL}" /opt/dieter/bin/python -' <<'PY'
import mujoco
from OpenGL import GL

context = mujoco.GLContext(32, 32)
context.make_current()
print(GL.glGetString(GL.GL_RENDERER).decode())
PY
```

An EGL context reporting `llvmpipe` or `softpipe` is still software rendering.

## Dependencies and rollback

The baseline commit is `d49cec3` and the baseline image in this workspace was saved as `dieter-robot:pre-webviewer`. Stage one (`1d9afcf`) upgrades the pinned engine without changing Dieter's physics or camera code. The pins are maintained in [requirements-mujoco.txt](../docker/requirements-mujoco.txt). The Docker build runs `pip check` with the Jazzy Python 3.12 environment. The CPython 3.12 Core and Studio wheels were resolved for Linux ARM64 and downloaded for Linux AMD64.

The pinned Studio 4.1.0 server supplied duplicate COOP/COEP HTTP headers, and Chromium reported `crossOriginIsolated=false`. Dieter's small install adjustment retains one copy of the isolation headers and rejects `/drop` uploads. Chromium then reported `crossOriginIsolated=true` with a working WASM viewport. Review the adjustment when changing the Studio pin.

For rollback, stop the WebViewer stack and build a separate checkout at the baseline commit. In that checkout use the prior Compose and viewer commands. The saved baseline image can be used to repeat the headless checks without rebuilding.

## Validation

Test environment was Apple M4, macOS 26.7.3, Lighter 0.13.11 with Docker Engine 28.3.3, Compose 2.40.3 and Chromium 159.0.8154.59. The ARM64 runtime was built from the committed Docker recipe with `docker build -f docker/Dockerfile`. Lighter rejected AMD64 execution on this host because Rosetta is absent. Native AMD64 Linux, Docker Desktop, and actual Linux/WSL EGL hardware still need runtime qualification.

| Check | Result |
|---|---|
| Headless 3.13.0 → 4.1.0, Luxonis 2WD | Forward travel 0.118 → 0.121 m and yaw 94.20° → 94.20° in the same live probes. Command-loss braking, reverse travel, and coherent RGB-D all passed. |
| Installed model tests | `python -m pytest -q /tests` against the installed overlay passed 13 tests, including the 12 variants and joint-command validation. |
| Installed runtime, all 12 variants | Launched each motor/drive/fascia, waited for ROS control to activate and fetched the WebViewer model metadata. |
| Browser | Chrome loaded an earlier 4WD model, WASM and state stream on a custom host port. Orbit, zoom, two tabs and reload were exercised. WebGL reported ANGLE on the Apple M4 GPU and the page was cross-origin isolated. Reconnect produced transient closed-socket messages and resumed live state. |
| Host exposure and uploads | Lighter published `127.0.0.1:18080`, the local LAN-interface address did not respond, and the upload route returned HTTP 403. A separate LAN client was not tested. |

The reusable probes are [ROS rates](../checks/ros_rates.py), [forward motion](../checks/ros_motion.py), [turning](../checks/ros_turn.py), [watchdog and reverse](../checks/ros_watchdog.py), and [sensor coherence](../checks/ros_sensors.py). Run them inside the robot container with Jazzy and the Dieter overlay sourced. For rates, use `--seconds 60` and add `--rgbd` to activate the camera worker.

Stopping the viewer process left physics and the Luxonis sensor streams running. A separate Studio smoke check verified that reset, replacement, and state edit events preserved the fixed replica. The final Nav2 goal and further performance runs were deferred at the owner's request.

## Apple Silicon performance sample

These are 60-second samples on an earlier 4WD Luxonis build. Container CPU is percent of one CPU core from `docker stats`, with memory usage from the same tool. Browser frames are animation callbacks, and browser CPU is the measured main-thread task time. GPU utilization was not separately measured. Chrome identified the active WebGL renderer as ANGLE Metal on the Apple M4.

| Condition | Real-time factor | LiDAR Hz | RGB / depth Hz | Container CPU | Container memory | Browser frames/s | Browser main-thread CPU |
|---|---:|---:|---:|---:|---:|---:|---:|
| Viewer disabled, camera idle | 0.997 | 9.98 | — | 45% | 0.84 GiB | — | — |
| Viewer enabled, no browser | 1.000 | 10.00 | — | 59% | 1.76 GiB | — | — |
| Browser active, camera idle | 1.000 | 10.00 | — | 67% | 1.88 GiB | 60.0 | 7.1% |
| Browser active, CPU RGB-D on | 0.975 | 9.75 | 2.17 / 2.17 | 222% | 2.25 GiB | 60.0 | 8.0% |
| Browser backgrounded, CPU RGB-D on | 0.988 | 9.88 | 2.90 / 2.88 | 220% | 2.21 GiB | 0.0 | 0.1% |

The browser with the camera idle stayed within the 10% physics and LiDAR target. The subscribed software camera delivered about 2.2 Hz per stream in the active-browser run, below its nominal 10 Hz. The camera rendering path and sampling target are unchanged. No paired headless RGB-D rate comparison was made in this sample.
