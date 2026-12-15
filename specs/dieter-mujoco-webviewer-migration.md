# Dieter — MuJoCo WebViewer migration

**Status:** implementation specification, 2026-12-15<br>
**Target:** Dieter `main`, MuJoCo 4.1.0, ROS 2 Jazzy, Ubuntu 24.04 / Python 3.12<br>
**Priority platform:** Apple Silicon running Linux containers through Lighter; also native Linux and Docker Desktop.

## 1. Objective

Replace the native macOS viewer and its custom host/container bridge with the official MuJoCo Studio WebViewer. Run the entire simulation stack inside Linux containers. The host needs only a Docker-compatible runtime, a browser and (for the existing launcher) standard-library Python.

The WebViewer is a host-driven Python simulation viewer, not MuJoCo Live (browser-side physics) or MuJoCo Warp (accelerated physics). The browser renders model and state updates locally; ROS camera observations continue to be rendered in the container using the existing CPU/OSMesa path.

### Non-goals

- Rewriting the physics engine, traction model, robot description, controllers, sensors, SLAM or Nav2.
- GPU acceleration of RGB-D camera rendering.
- Browser-side ROS or browser-side authoritative physics.
- Ringfour Studio embedding, remote public access or browser teleoperation in this migration.
- Changing the existing robot command, odometry, TF or simulation-clock contracts.

## 2. Current implementation and target architecture

The current Dieter repository already isolates physics, camera rendering and the native Linux viewer into separate ROS nodes. **Preserve that architecture.** Replace the viewer implementation inside its existing ROS node rather than attaching a UI server directly to the authoritative physics loop.

```mermaid
flowchart LR
    subgraph Linux[Linux container: robot]
        P[physics: authoritative MuJoCo]
        C[camera: CPU / OSMesa]
        V[viewer: Studio WebViewer]
        R[ros2_control / SLAM / Nav2]
        R -->|robot_joint_commands| P
        P -->|joint states / scan / odometry / clock| R
        P -->|sim/snapshot| C
        P -->|sim/snapshot| V
        C -->|RGB-D / camera info| R
    end
    subgraph Host[Host browser]
        B[MuJoCo viewport]
        D[ROSboard]
    end
    V <-->|HTTP / WebSocket :8080| B
    R --> RB[ROSboard container :8888]
    RB --> D
```

The existing native viewer already compiles a visual model and applies `sim/snapshot` via `observation.mirror()`. Reuse this code path. It avoids putting browser networking, UI events and mutable viewer state into the physics process. Keep the ROS snapshot interface; remove only the redundant host-specific bridge.

## 3. Dependencies and staged migration

In `docker/Dockerfile`, change the existing MuJoCo pin from `3.13.0` to `4.1.0`. Keep NumPy `1.26.4` initially to preserve ROS binary compatibility, but verify that the resolved MuJoCo dependencies support it. Use the existing system-site-packages virtual environment and lock the successfully resolved versions.

```dockerfile
RUN python3 -m venv --system-site-packages /opt/dieter \
    && /opt/dieter/bin/pip install --no-cache-dir \
       mujoco==4.1.0 numpy==1.26.4 \
    && /opt/dieter/bin/pip check
ENV PATH=/opt/dieter/bin:$PATH MUJOCO_GL=osmesa
```

MuJoCo 4's top-level distribution includes Studio; verify `from mujoco.studio import launch_web, viewer_protocol` in both Linux ARM64 and AMD64 builds. Do not mix 3.x core bindings with 4.x Studio packages. Confirm Python 3.12 wheels are available for the target architectures; prefer native ARM64 under Lighter, not emulation. Retain `libosmesa6`, `libgl1`, and other dependencies needed by the existing camera implementation. Do not require a DISPLAY, Wayland socket, GPU passthrough or host graphics packages for the WebViewer.

Split implementation into two independently testable commits:

1. Upgrade MuJoCo while running the existing headless physics and camera stack. Fix only necessary upstream compatibility changes, with evidence. Check legacy `mj.Renderer`, model compilation, raycasting, integration and NumPy/ROS interoperability.
2. Add the browser viewer and migrate launch/Compose/CLI. Remove legacy host tooling only after the new path passes validation.

If NumPy constraints conflict, stop and resolve the ROS-compatible dependency set explicitly; do not silently upgrade NumPy across its ABI boundary.

## 4. WebViewer node

**Files:** `src/dieter_sim/dieter_sim/viewer.py`, `src/dieter_sim/scripts/viewer`, `src/dieter_sim/CMakeLists.txt`.

Keep the installed `viewer` executable and node name `dieter_viewer`. Replace `mujoco.viewer.launch_passive` with `mujoco.studio.launch_web.launch` in the viewer node. Keep native Linux viewing only as an optional compatibility mode during migration if needed; it is not the default or a release requirement after WebViewer passes.

### Contract

- Use the existing `inputs(node)`, `compile_model(cfg, urdf=urdf)`, and layout comparison against the physics model. Never launch a separate demo MJCF or bypass the authoritative Xacro.
- Subscribe to the existing `sim/snapshot` topic using `Float64MultiArray` and existing `SNAPSHOT` QoS. Keep latest valid samples only; no unbounded queue.
- Call existing `mirror(model, data, values)` on viewer-owned `MjData`. This is a replica, not a second simulation. Do not invoke `mj_step`, traction integration, publish commands, or publish `/clock` from the viewer.
- Drive `handle.sync(model, data)` regularly from the ROS viewer process, including when no new state arrives (for UI processing). Begin at a maximum of 30–50 syncs/sec and measure responsiveness and CPU. Do not introduce sleeps or locks into the authoritative physics node.
- Start with a minimal viewport, omitting the full Studio app and stepping/control plugins. Add only display-oriented controls as needed. Do not provide reset, actuator editing, model replacement, pause/speed controls, or perturbation of authoritative state. The browser's camera/orbit/zoom controls should remain usable.
- Studio's `sync()` can return replacement model/data objects after a model upload. Never adopt those into Dieter's simulation or camera nodes. Validate upstream handling of drop events in the pinned version; disable or reject model loading in the Dieter viewer where supported. If an attempted replacement changes the viewer session, restore the original model and latest valid snapshot or fail/restart the viewer, not physics.
- Browser connect/disconnect and backgrounding must not affect robot execution. Viewer failure must not trigger whole-stack shutdown.
- Handle ROS shutdown and SIGINT/SIGTERM cleanly; close the WebViewer context and release its port. Log actionable startup and synchronization errors.

### Integration sketch (not a drop-in patch)

The upstream API supports an externally managed loop through `launch_web.launch`. Adapt this sketch after checking the exact 4.1.0 release source. In particular, verify plugin selection, event handling, first sync behavior and any model replacement protection.

```python
from mujoco.studio import launch_web, viewer_protocol

config = viewer_protocol.ViewerConfig(
    title="Dieter",
    http_port=viewer_port,
    open_browser=False,
)

# model and data are private visual-replica objects.
# ROS callback caches the latest snapshot; it does not step physics.
with launch_web.launch(config, plugins=[]) as handle:
    while rclpy.ok() and handle.is_running():
        # Bounded ROS spin, then consume newest valid snapshot if available.
        # Apply existing observation.mirror(model, data, snapshot).
        returned_model, returned_data = handle.sync(model, data)
        # Verify object identity and enforce fixed model policy.
        # Pace this loop independently of simulation time.
```

Do not use `launch_web.run()` for the integration: it is intended for Studio-managed simulation. Do not use the example's `StepControl` or implement viewer-driven stepping.

## 5. ROS launch configuration

**Files:** `src/dieter_sim/launch/sim.launch.py`, `src/dieter_bringup_sim/launch/robot.launch.py`, `docker/robot-entrypoint.sh`.

Replace the current native-viewer conditional with an explicit viewer mode. Proposed public launch arguments:

| Argument | Values | Default |
|---|---|---|
| `viewer` | `web`, `none` (optional `native` during transition) | `web` |
| `viewer_port` | Integer 1–65535 | `8080` |

Propagate these arguments from `robot.launch.py` to `sim.launch.py`, and declare the port as an integer ROS parameter on the viewer node. Validate arguments before starting nodes. Remove `MUJOCO_GL=glfw` from the web viewer launch path. Leave the camera node's OSMesa environment unchanged.

Keep `headless:=true` as a deprecated alias for `viewer:=none` for existing direct ROS launch commands if practical; reject contradictory settings explicitly. Document how `headless:=false` maps to the new web default. Headless rendering of the camera does not mean the WebViewer must be disabled.

The Docker entrypoint currently forces `headless:=true`. Replace that with `viewer:="${DIETER_VIEWER:-web}" viewer_port:=8080`. Preserve `DIETER_NAV`, motor, drive, face plate, and odometry configuration.

Keep the existing shutdown handler tied to the physics process only; viewer errors should be isolated.

## 6. Docker / Lighter

**File:** `docker/compose.yml`.

Add to the existing `robot` service:

```yaml
    environment:
      # ...existing configuration...
      DIETER_VIEWER: ${DIETER_VIEWER:-web}
    ports:
      - "127.0.0.1:${DIETER_VIEWER_PORT:-8080}:8080"
```

- Fixed container port: `8080`. Configurable host port: `DIETER_VIEWER_PORT`.
- ROSboard retains its existing `127.0.0.1:${DIETER_ROSBOARD_PORT:-8888}:8888` mapping.
- No new viewer container or host daemon; viewer is a separate ROS process inside `robot`.
- Preserve the existing `ROS_DOMAIN_ID`, init/stop signal, Compose navigation override and robot configuration environment.
- WebViewer listens on all container interfaces and provides neither authentication nor TLS. Host port publication must be loopback-only by default. Other containers on the same Docker network may still reach it; do not attach untrusted containers to that network.
- Verify Lighter actually respects loopback-only publication on the host. Do not fall back to a public bind if it does not.
- Use `localhost` or `127.0.0.1` in the browser. Preserve upstream COOP/COEP headers and WebSocket upgrades; browser WASM threading depends on a secure context and cross-origin isolation.
- For a genuinely viewer-free deployment, use `DIETER_VIEWER=none`; an unused published port may remain reserved by Compose. If avoiding that reservation matters, add a small headless Compose override with the viewer port mapping removed.

## 7. CLI and documentation

**File:** `dieter.py`.

Replace the `viewer()` function's macOS bridge startup with:

1. Check that `robot` is running and its viewer mode is `web`.
2. Discover actual published host port using existing `published_port('robot', 8080)`.
3. Poll HTTP readiness with a bounded timeout (standard-library `urllib.request`, no new host dependency).
4. Print the URL and open it via `webbrowser.open()`. If browser launch is unavailable, the printed URL is sufficient.

Remove macOS-only logic in `start()` and reuse the same browser opener for ROSboard. `start()` opens the web viewer by default on any supported host. Proposed CLI semantics:

| Command | Behavior |
|---|---|
| `./dieter.py` | Existing interactive robot configurator |
| `./dieter.py start` | Start stack, print endpoints, open browser viewer |
| `./dieter.py start --headless` | Set `DIETER_VIEWER=none`, start without viewer |
| `./dieter.py start --no-open` | Start viewer server but do not open browser |
| `./dieter.py viewer` | Open existing viewer URL; do not recreate robot |
| `./dieter.py rosboard` | Open existing ROSboard URL |
| `./dieter.py drive` | Unchanged keyboard teleoperation |
| `./dieter.py stop` | Stop the stack |

If viewer was disabled, `viewer` prints how to enable it rather than silently restarting the robot. A viewer timeout prints logs guidance; a healthy physics stack must remain running. Preserve active Nav2 profile, configuration selection and existing `--remove-orphans` cleanup.

Example smoke test:

```sh
DIETER_MOTOR=315 DIETER_DRIVE=4wd DIETER_FACE_PLATE=luxonis \
  docker compose -f docker/compose.yml up -d --build
# Open http://127.0.0.1:8080 and http://127.0.0.1:8888
./dieter.py drive
```

Update `README.md` and relevant migration/docs files: browser-first quickstart, Lighter and Docker Desktop as supported runtimes once tested, new port and launch args, no host MuJoCo/uv/mjpython prerequisites, camera CPU note, local-only security warning. Update direct Ubuntu install command to the validated pins.

## 8. Removal of legacy host code

Only after regression tests pass:

- Remove `docker/compose.mac.yml` and the `host-viewer` service.
- Remove Dieter's obsolete `mac/` adapter, bridge entrypoint, host launcher scripts, and adapter-specific tests/docs/config (inspect references first).
- Remove `DIETER_PORT` (old port 9831), `.runtime/viewer.log` handling and any host-specific dependency bootstrapping no longer used.
- Remove stale Compose service instances during upgrade.
- Keep `sim/snapshot`, `observation.py`, shared model compilation and all camera-related code. They are not legacy host bridge components.
- Do not modify the separate macOS compatibility repository or other robot repositories as part of this task.

## 9. Validation and acceptance criteria

Record baseline measurements using the existing 3.13.0 image before upgrading. Compare headless 4.1.0 against baseline, then web-enabled 4.1.0 against its own headless baseline. Distinguish physics changes due to the engine upgrade from viewer overhead.

### Build and portability

- ARM64 Linux build and runtime under Lighter on the M4; AMD64 Linux build and runtime; Docker Desktop smoke test if available. Record exact engine/runtime and browser versions.
- No native MuJoCo, uv or `mjpython` required on the host. No X11 or GPU passthrough required.
- All six motor/drive combinations × two fascia options compile and launch: 12 configurations. Check mesh completeness, wheel/caster motion, camera plate and world rendering.
- Verify viewer and camera layout checks pass for every applicable model.

### Existing robot behavior

- Physics remains authoritative at the existing nominal 100 Hz loop, with LiDAR nominally 10 Hz and snapshots nominally 50 Hz. Measure actual observed rates; do not require impossible real-time behavior on an overloaded host.
- `/clock` remains monotonic during normal operation and has exactly one publisher. Check `/scan`, `/joint_states`, `/odom`, `/ground_truth`, TF, and current control interfaces against baseline.
- Keyboard drive and the existing 0.5 s command timeout still function. Compare repeatable forward, turn, stop scenarios for both 2WD and 4WD; establish numerical tolerances from baseline before interpreting physics differences.
- Luxonis: existing 320×240 RGB (`rgb8`) and depth (`32FC1`) streams, intrinsics, timestamps and nominal 10 Hz sampling remain valid with active subscribers. Blank fascia: no camera node expected.
- SLAM builds a fresh map and Nav2 can execute the existing short goal using ground-truth odometry; normal wheel odometry mode remains available. Keep the current exclusive autonomy command path.

### Viewer behavior and isolation

- Browser loads the correct current robot model and follows movement without independent physics stepping. Orbit, zoom and reconnect work.
- Open/close/reload/background two browser tabs; the authoritative simulation continues without time reset, command changes or camera interruption.
- Stop/kill viewer process; physics, sensors and ROSboard remain functional. Verify diagnostics and documented recovery.
- Attempt viewer model replacement, resets, pause and actuator edits; none may change authoritative physics or ROS commands. Validate fixed-model handling in the viewer itself.
- Check browser console for WebAssembly, COOP/COEP, websocket or missing asset errors. Verify loopback-only host exposure, including attempts from another LAN device where feasible.
- Test custom host port, occupied host port, viewer-disabled mode, stack shutdown/restart and navigation override.

### Performance

On the M4, measure real-time factor, physics/sensor frequencies, viewer frame/update rate, container CPU/RSS and browser CPU/GPU utilization over a repeatable 60-second run in these modes:

1. Viewer disabled, camera idle.
2. Viewer enabled, no connected browser.
3. Browser active, camera idle.
4. Browser active with RGB-D subscribers.
5. Browser backgrounded with RGB-D subscribers.

Initial engineering target: no greater than 10% relative regression in real-time factor or sensor rates from enabling a single active viewer versus the equivalent viewer-disabled 4.1.0 run. Treat this as a proposed target, not a measured result; report absolute rates and resource costs. If missed, first tune snapshot consumption and viewer sync pacing. Do not lower sensor fidelity or change control timing silently.

## 10. Definition of done

- One Linux container build recipe, with native images per architecture, serves macOS/Lighter and Linux without a platform-specific viewer adapter.
- Running `./dieter.py start` opens an interactive browser viewport; `./dieter.py start --headless` runs the existing stack without a viewer.
- ROSboard and RGB-D remain independent, working features. Browser failure cannot stop or alter the robot simulation.
- All configuration and regression tests pass, legacy host adapter is removed, and documentation reflects actual validated platforms.
- Implementation report contains exact dependency versions, changed files, test commands, observed results, performance table, remaining limitations and rollback instructions. Preserve a pre-migration tag or commit reference for rollback.

## References and verification limits

Upstream API and architecture:

- [MuJoCo 4.1.0 WebViewer documentation](https://mujoco.readthedocs.io/en/4.1.0/studio/web_viewers.html)
- [MuJoCo 4.1.0 changelog](https://mujoco.readthedocs.io/en/4.1.0/changelog.html)
- [MuJoCo Python distribution and bindings](https://mujoco.readthedocs.io/en/latest/python.html)
- [Upstream custom simulation loop example](https://github.com/google-deepmind/mujoco/blob/main/python/mujoco/sample/studio/custom_sim_loop.py) — use the matching release version for implementation.

Dieter source inspected for this specification:

- [README](https://github.com/cristidragomir97/dieter/blob/main/README.md)
- [Current viewer](https://github.com/cristidragomir97/dieter/blob/main/src/dieter_sim/dieter_sim/viewer.py), [physics](https://github.com/cristidragomir97/dieter/blob/main/src/dieter_sim/dieter_sim/physics.py), [camera](https://github.com/cristidragomir97/dieter/blob/main/src/dieter_sim/dieter_sim/camera.py)
- [Simulation launch](https://github.com/cristidragomir97/dieter/blob/main/src/dieter_sim/launch/sim.launch.py), [bringup launch](https://github.com/cristidragomir97/dieter/blob/main/src/dieter_bringup_sim/launch/robot.launch.py)
- [Dockerfile](https://github.com/cristidragomir97/dieter/blob/main/docker/Dockerfile), [Compose](https://github.com/cristidragomir97/dieter/blob/main/docker/compose.yml), [macOS override](https://github.com/cristidragomir97/dieter/blob/main/docker/compose.mac.yml), [entrypoint](https://github.com/cristidragomir97/dieter/blob/main/docker/robot-entrypoint.sh), [launcher](https://github.com/cristidragomir97/dieter/blob/main/dieter.py)

This is a source-informed specification, not an implemented or tested migration. The existing camera pipeline is reported working by the project owner. MuJoCo 4.1 compatibility with Dieter's NumPy pin, legacy renderer, visual model and exact Studio plugin/event behavior, plus Lighter-specific networking and performance, still require execution tests. Port 8080, viewer-mode arguments, viewport-only UI, and performance threshold are proposed defaults. No repository files have been modified.
