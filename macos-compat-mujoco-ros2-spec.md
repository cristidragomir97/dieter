# macos-compat-mujoco-ros2

**Upstream compatibility project — implementation specification**  
Version: 0.1 · 14 December 2026 · Status: proposed / not implemented

Companion contracts: `how-to-write-ros-robots.md`, `dieter-migration-spec.md`.

## 1. Objective

Extract the host-specific MuJoCo viewing infrastructure currently repeated across Dieter, Base101 and XLeRobotROS into a reusable, independent open-source project. Run the normal ROS 2 Jazzy/MuJoCo stack in Linux (native or a VM/container), while a native Apple Silicon macOS viewer displays the authoritative simulation. No ROS installation is required on the Mac. The simulation remains a normal MuJoCo simulation with no Mac-specific behavior.

The Linux container must not need a macOS display server. The Mac must not simulate an independent robot or modify authoritative state. The same robot package must run headless or with the conventional Linux viewer without installing this project.

**Naming:** repository/distribution name `macos-compat-mujoco-ros2`; ROS package and Python import identifiers use `macos_compat_mujoco_ros2` (or distinct `_bridge` / `_viewer` names where packaging requires). Use lowercase valid package identifiers. This is a specification for a new project, not a claim that such a package already exists upstream. Adopt a license only after checking provenance of extracted code; preserve notices.

## 2. Non-goals

- No replacement for MuJoCo, ROS launch, ros2_control, DDS, Nav2, a simulator-specific physics model or a robot description converter.
- No new robot control channel, teleoperation server, ROS command proxy or simulator reset API in v1. Viewer camera manipulation is local only.
- No macOS ROS distribution, no Windows/WSL workarounds by default, no guarantee of native Apple GPU acceleration for Linux offscreen rendering.
- No compulsory conversion of existing robots to `mujoco_ros2_control`; support a standard backend through a narrow adapter, not by forking upstream.
- No arbitrary remote code execution, pickled objects, source checkout replication or robot-specific imports on the viewer.
- No claim of general compatibility with all upstream simulators before documented adapter tests.

## 3. Architectural boundary

```mermaid
flowchart LR
  R[ROS controllers and robot stack] --> P[Normal MuJoCo physics owner in Linux]
  P --> S[Standard sensors and sim clock]
  P -. optional generic read-only observer .-> A[Compatibility adapter / bridge in Linux]
  A --> T[Model bundle + framed state stream]
  T --> V[Native macOS viewer via mjpython]
```

Normal Linux/headless execution does not load the adapter. The robot's simulation runtime owns `mjModel`, `mjData`, physics stepping, actuators, sensors, `/clock`, and all control timing. The compatibility project owns model serialization/transfer, transport, state mirroring, host installation and OS-specific viewing. It never owns the ROS graph or the physics loop.

Platform-neutral sensor rendering, e.g. XLeRobot's RGB-D worker, is not a Mac hack merely because it improved Mac performance. It remains in the appropriate simulator (or a future general-purpose sensor library). Only actual OS/container/driver-specific setup and workarounds move here, including optional rendering-base patches where necessary and justified. Do not change sensor optics, traction, world or actuator parameters according to host OS.

### 3.1 Integration seam: design before coding

Use existing upstream observer/state export facilities if they provide coherent full model/state access. Otherwise specify a small, **transport-neutral** read-only observation seam that exposes an immutable model descriptor and coherent snapshots of the authoritative state, with no dependency on this repository. Implement a callback/snapshot adapter on the Linux side. An optional adapter is loaded by outer deployment or plugin configuration, never by detecting Darwin inside the robot physics code.

A separate sidecar cannot read an arbitrary in-process `mjData` without an explicit export mechanism. Do not promise a zero-integration sidecar or invent a standard MuJoCo ROS topic that does not exist. An in-process observation adapter is acceptable provided it does not perform blocking I/O, install platform patches, or step physics in the simulation loop. The standalone bridge may then consume those snapshots and own all transport. Where upstream cannot supply the needed observation hook, document the gap and propose a small general upstream extension; do not fork the entire backend.

Minimum adapter input (logical interface; implementation language may differ):

```python
class ReadOnlySimulationSource(Protocol):
    def model_descriptor(self) -> ModelDescriptor: ...
    def latest_snapshot(self) -> StateSnapshot | None: ...
```

For push-based producers, an equivalent `offer(snapshot)` interface is permitted. Snapshot copy happens at a safe simulation-step boundary, under the physics owner's synchronization. Never hand a mutable live `mjData` pointer to a background network thread. Document copy costs; do not copy on every step when no viewer is attached unless another consumer needs it.

## 4. Proposed repository layout

```text
macos-compat-mujoco-ros2/
  README.md
  LICENSE / NOTICE
  pyproject.toml                  # host viewer, protocol and CLI; pinned deps
  src/macos_compat_mujoco_ros2/    # illustrative Python layout
    protocol.py
    model_bundle.py
    viewer.py
    cli.py
    bridge.py
  ros_ws/src/macos_compat_mujoco_ros2_bridge/
    package.xml
    ...                           # optional ament integration/adapter
  adapters/
    python_mujoco/                # standard Python runtime integration
    mujoco_ros2_control/          # only once actual upstream hook is confirmed
  docker/                         # optional compose override/templates
  tests/
  examples/                       # small robot-agnostic MuJoCo model
  docs/
    integration.md
    protocol.md
    troubleshooting.md
    provenance.md
```

This layout is proposed, not prescriptive about language/build internals. Keep native viewer install independent of ROS packages. A ROS-facing package must pass normal ament/colcon tests. Do not require installing a ROS workspace on the Mac.

## 5. Model and asset delivery

A viewer must use a model corresponding exactly to the state layout it receives. Do not independently regenerate the robot from host Xacro (Dieter's current approach). Do not assume Linux `.mjb` binaries are portable across architectures or simulator versions. The canonical compatibility artifact is a portable MJCF scene plus all necessary resources and a manifest. A platform-specific compiled model cache is an optimization, not the interchange contract.

1. Linux adapter stages a self-contained, normalized asset bundle from the authoritative prepared model, including XML includes, meshes, textures, heightfields and any required plugin metadata. Resolve package paths on Linux; rewrite to safe relative paths. For generated assets, include the actual generated scene, not generator source.
2. Manifest includes format version, MuJoCo version, root XML, relative asset names, sizes and SHA-256 digests, `nq/nv/nu`, named joint ordering and addresses/types, actuator ordering, and any extra state fields required by the scene. The model ID is the digest of a defined canonical manifest serialization. A visual mirror with different geoms is allowed only with identical or explicitly mapped state layout; separately hash the visual artifact.
3. Native viewer validates and caches by model digest, compiles locally with a compatible pinned MuJoCo version, verifies dimensions/layout and rejects mismatches before displaying frames. Use a documented compatible version matrix (initially match the producer exactly). Do not treat a hash of a cross-platform recompiled MJB as an expected identical binary hash.
4. Model change or incompatible version requires a new session/handshake and reload. Missing assets or unsupported custom plugins produce a clear diagnostic; never silently display an approximate different robot.

Bundle retrieval may use a bounded authenticated/local file or HTTP transport, or a separately mounted export directory in v1. Select one supported, documented method first. Bundle contents are data; never execute code supplied by the producer. Reject absolute paths, traversal, symlinks escaping the bundle, duplicate entries and size-limit violations. Cache extraction atomically. Do not expose host filesystem paths or arbitrary asset downloads.

## 6. State stream v1

Use XLeRobotROS's framed latest-state stream as the starting point, not Dieter's unframed array protocol. A simpler interoperable wire protocol is preferred over a new DDS or general RPC stack. The following is the proposed minimum contract; write a byte-level protocol document and golden fixtures before integration.

- TCP, with a network-order unsigned 32-bit payload length and bounded payload. First message: UTF-8 JSON hello identifying protocol major/minor, session UUID, model/visual bundle digest, MuJoCo version, state schema, dimensions, and nominal viewer rate. Use explicit error/close behavior for unsupported major version or schema.
- State frame: network-order unsigned 64-bit sequence number followed by little-endian float64 simulation time, `qpos[nq]`, `qvel[nv]`, `ctrl[nu]`, plus declared fixed-layout optional arrays for scenes that require additional state (e.g. mocap position/quaternion, activation, userdata or plugin state). Define exact length and order; reject malformed/non-finite frames. v1 may reject unsupported stateful model features rather than displaying incorrectly. No pickle or arbitrary object deserialization.
- The first full snapshot initializes the mirror. Viewer sets state on its own `mjData`, calls `mj_forward` and synchronizes its local viewer. It must not call `mj_step` to predict or advance the authoritative robot. Local camera/UI movement is allowed; perturbations and control sliders must not be sent back.
- Latest-state semantics: bounded queue of one snapshot per producer/connection policy, replacing stale pending frames. Slow clients must not stall physics or create unbounded memory use. Partial TCP reads must be reassembled exactly. Use timeouts, frame size caps, safe disconnect and clean shutdown. v1 may support a single viewer; reject or explicitly queue additional clients rather than silently attaching them to the wrong robot.
- Sequence monotonic within a session. Simulation time advances with physics, not wall time. Pause produces frozen state/heartbeat or a documented paused status; distinguish disconnection from pause. Reset/restart changes the session or emits an explicit reset requiring state reinitialization. No silent mixing of old/new sessions.
- Default viewer rate 30 Hz (configurable; measure 40/60 Hz if useful). Transport uses a separate worker; only a bounded state-copy/offer occurs in physics. Drop frames under load rather than delaying physics. Include connection diagnostics, last frame age, sequence skips and model ID in logs.

Security defaults: bind/publish to loopback for same-host Docker Desktop (host `127.0.0.1` port mapped to an appropriate internal bind address). Never expose a raw unauthenticated stream to the public internet. Remote access is optional and requires an explicit secure transport such as an SSH tunnel or authenticated TLS, with clear trust and access configuration. No discovery scanning or automatic opening of firewall ports. Allow configurable ports and multiple independent processes without fixed shared `/tmp` files.

## 7. Native macOS viewer and deployment

- Support Apple Silicon macOS as the initial host. Use upstream `mujoco.viewer.launch_passive` through `mjpython` to satisfy the platform's main-thread rendering requirement. Pin MuJoCo and Python dependencies; install in an isolated host environment using documented `uv` or equivalent setup. No ROS imports on the Mac.
- Viewer accepts explicit `--host`, `--port`, optional bundle/cache settings, `--check` (handshake/state validation without opening a GUI), and optional follow-camera selection. No built-in robot names or joint naming patterns. Offer generic free camera by default; named body following is an optional presentation configuration.
- Show a usable disconnect/reconnect status. A new session or bundle ID triggers reload, not continued use of stale model. Close does not stop physics. Linux simulator stop closes bridge and viewer cleanly. Provide viewer-only restart.
- Compose templates add the bridge/adapter and loopback port to the standard robot launch; do not replace the simulator runtime or require an architecture-specific scene. Use separate optional override/profile, not a mandatory default dependency. Pin the compatibility project's release or commit in adopters; avoid copying implementation scripts into each repo.
- Only retain Docker/Mesa/GL patches for a reproducible platform issue. Document trigger, upstream issue/revision, license, build procedure and removal criteria. Never patch graphics drivers unconditionally for native Linux. Do not conflate offscreen ROS camera rendering with native macOS viewing.

Proposed host CLI (names to be finalized, documented and tested):

```sh
macos-mujoco-viewer --host 127.0.0.1 --port 9831
macos-mujoco-viewer --host 127.0.0.1 --port 9831 --check
```

## 8. Reuse strategy

| Source | Extract/adapt | Leave behind |
|---|---|---|
| XLeRobotROS `lean` | `viewer_stream.py` framing, model/session checks, viewer implementation and tests, native Mac launcher; investigate actual graphics compatibility patches | 17-joint control, LeKiwi rollers/cart, RGB-D rendering model, apartment, ROS graph, odometry |
| Dieter | lightweight `mjpython` launcher and configuration handshake lessons, host UX, regression checks | `traction.py`, model generation, control, sensors, navigation, robot CLI semantics |
| Base101 | file-snapshot model/session validation, viewer migration lessons | URDF converter, ROS control bridge, existing hardware/sim architecture, MoveIt |

Inspect licenses and upstream provenance before copying. XLeRobot/LeKiwi robot assets must not ship in this generic package unless needed and separately authorized; use a small self-authored example for fixtures. Do not remove source implementations until equivalent tests pass in the compatibility repository and adopter.

## 9. Implementation phases and acceptance

**Phase A — protocol and adapter spike.** Build a minimal non-ROS MuJoCo scene, implement observation seam, asset bundle and framed streaming. Prove native Linux viewer/headless operation is unchanged. Record the decision on upstream `mujoco_ros2_control` observer support; if unavailable, defer that adapter explicitly rather than blocking the standard Python adapter.

**Phase B — Mac viewer.** Implement isolated installation, native passive viewer, model verification, state mirror and `--check`. Test a producer running Linux arm64/amd64 as available and Apple Silicon viewer. Test independent viewer close/reconnect and model change. Confirm no ROS installation on viewer host.

**Phase C — hardening.** Unit tests for framing, endian/layout, partial reads, bad lengths, hash/asset mismatch, traversal, nonfinite states and session resets. Integration tests for paused/restarted producer, slow viewer, disconnect, multiple independent ports, clean shutdown and bounded queue. Document actual latency, CPU, throughput and physics real-time-factor impact with/without viewer. Proposed regression gate: no more than 5% median headless physics-throughput loss with bridge disabled or idle and 10% with one 30 Hz viewer in a controlled benchmark; thresholds are engineering targets, not measurements, and require explicit adjustment if unsuitable. No unbounded physics delay from network I/O.

**Phase D — Dieter first adopter.** Run normal ROS launch with compatibility absent; then enable bridge in separate Compose profile, verify all variant models and at least representative live 2WD/4WD with both fascia choices. Preserve ROSboard and teleop. Test model change, Mac reconnect, viewer exit while physics runs. Remove robot-local TCP protocol and viewer implementation only after parity; keep thin convenience wrapper invoking installed generic CLI if useful.

**Phase E — Base101 and XLeRobotROS.** Migrate independently, preserving their non-viewer contracts. Base101: replace legacy file-snapshot Mac handoff with generic adapter; preserve sim time, arms, hardware paths, ROS control and navigation. XLeRobotROS `lean`: replace local stream/viewer with shared package; retain model overlays, independent sensor worker, 17-joint control and both drive modes. If native Linux/WSL viewer is already conventional and working, keep it; do not force Mac adapter on WSL. Verify source and pinned branches, not just README parity.

### Release gate

All of the following must be true before claiming v1 complete: generic example works; transport/asset tests pass; at least Dieter works on Linux headless and actual macOS hardware with identical physics/ROS semantics; robot packages contain no host compatibility implementation; disconnected/slow clients cannot block authoritative stepping; documentation names unsupported models, platforms and upstream adapters. Unavailable Mac/architecture testing is a release blocker for claiming that platform qualified, not a reason to fabricate results. The three adopter migrations can be independently released; do not imply all are complete merely because the package exists.

## 10. References

[XLeRobotROS viewer stream (lean)](https://github.com/cristidragomir97/XLeRobotROS/blob/lean/src/xlerobot_sim/xlerobot_sim/viewer_stream.py), [XLeRobotROS ROS stack](https://github.com/cristidragomir97/XLeRobotROS/blob/lean/docs/ros-stack.md), [Dieter viewer](https://github.com/cristidragomir97/dieter/blob/main/tools/viewer.py), [Base101 MuJoCo runtime](https://github.com/robocore-labs/base101/tree/main/src/base101/base101_mujoco), [MuJoCo Python viewer documentation](https://mujoco.readthedocs.io/en/stable/python.html), [upstream mujoco_ros2_control Jazzy](https://control.ros.org/jazzy/doc/mujoco_ros2_control/doc/index.html).
