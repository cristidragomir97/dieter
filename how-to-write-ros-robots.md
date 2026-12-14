# How to write ROS robots

**Engineering standard for robot repositories and coding agents**  
Version: 0.1 · 14 December 2026 · Target: ROS 2 Jazzy / Ubuntu 24.04

## 0. The rule above all rules

ROS 2 is the architecture. MuJoCo is one simulation backend. macOS compatibility is infrastructure. None should contaminate the others.

Be strict about the constraints. Be generous about the possibilities.

This document is a normative repository-level engineering contract, not an upstream ROS standard. **MUST** means required for acceptance, **SHOULD** means the default unless an exception is documented, and **MAY** means optional. Applicable ROS REPs and upstream package contracts take precedence over local naming preferences. A working demo is not permission to violate the architecture. Do not invent a framework when a maintained ROS component already supplies the required behavior.

## 1. Reference architecture

A mobile robot with navigation and simulation SHOULD use the following packages, where `robot` is the project prefix. Smaller robots need only the packages relevant to them; do not create empty packages to satisfy a naming convention.

| Package | Owns | Must not own |
|---|---|---|
| `robot_description` | Canonical URDF/Xacro, meshes, physical joints, frames, inertials, geometry, display launch | Drivers, hardware selection, simulator code, autonomy |
| `robot_control` | ros2_control interface declarations, controller parameters, command mux, local odometry configuration | Physical geometry duplication, simulator implementation, navigation policy |
| `robot_nav` | Nav2 configuration, footprint/costmap policy, planners, controllers, behavior trees, launch | Drivers, SLAM implementation, simulator internals |
| `robot_slam` | Mapping/localization configuration and launch for supported engines, map input/output conventions | Navigation goals, robot motion implementation |
| `robot_sim` | Platform-neutral MuJoCo model generation, scene, contact models, simulated devices, simulation runtime and native Linux/headless launch | macOS transport, Docker Desktop hacks, high-level autonomy, physical drivers |
| `robot_bringup_sim` | Composition of description, control, sim, SLAM and navigation; launch profiles and readiness | Physics, control algorithms, transport implementations |
| `robot_hardware` (when needed) | Physical hardware interfaces, protocol adapters, device diagnostics | Simulator, navigation policy |
| `robot_bringup_hw` (when needed) | Composition of description, control, hardware, SLAM and navigation | Hardware implementation, simulation imports |

Additional packages such as `robot_camera`, `robot_lidar`, MoveIt configuration, worlds and hardware plugins MAY be justified by independent reuse, lifecycle, build dependencies or functionality. Preserve existing well-factored packages rather than mechanically flattening them. Do not place an arm's standalone description inside a mobile base package if the arm can be reused.

### 1.1 Dependencies

The arrow means a package may depend on the target, not a topic connection.

```mermaid
flowchart TD
  B[robot_bringup_sim] --> D[robot_description]
  B --> C[robot_control]
  B --> S[robot_sim]
  B --> N[robot_nav]
  B --> L[robot_slam]
  S --> D
  C --> D
  H[robot_bringup_hw] --> D
  H --> C
  H --> P[robot_hardware]
  H --> N
  H --> L
```

Control may read the canonical expanded description to derive parameters. Prefer bringup composition over direct dependencies between control and sim. If the sim requires a prepared control manifest, pass it through a documented input. Navigation and SLAM use standard interfaces; they MUST NOT import simulator or hardware implementation modules. Description MUST NOT depend on any higher layer. Bringup packages MUST NOT become utility libraries used by lower-level packages. Avoid dependency cycles, including cycles introduced by Xacro includes and launch imports.

## 2. A ROS package must actually be a ROS package

- Use ROS-valid package names (lowercase, underscores). Repository names may use hyphens.
- Every package has a `package.xml`, explicit build type, dependencies, license, maintainers, and installation rules. Use `ament_cmake` for resource/config-only packages and C++ plugins, `ament_python` or an appropriate ament CMake Python installation for Python packages. Register executable entry points and install resources into the package share directory.
- A clean `rosdep install --from-paths src --ignore-src -r -y`, `colcon build`, sourced overlay, and `ros2 pkg list` must work in the documented target environment. Any non-rosdep dependency must have a pinned, documented installation route. Do not pretend pip-only libraries have rosdep keys.
- `ros2 run` and `ros2 launch` are first-class entry points. Locate installed resources through the ament index / package share, not the current working directory, `__file__` parents pointing at a source checkout, or hardcoded `/workspace/<repo>` paths.
- Python scripts under `tools/`, `checks/`, or `scripts/` may be developer conveniences. They must not be a replacement for package installation. Do not inject a source tree using `PYTHONPATH` to make the actual robot launch work.
- Build once, run from the installed overlay. Run a test from a different working directory with no source tree on the Python path. Container entrypoints must source ROS and the overlay and `exec` the ROS launch process; do not use containers to hide a broken package graph.
- Pin ROS distro, upstream revisions, Python/ABI-sensitive dependencies, and simulator version in appropriate manifests/lockfiles. Do not mix incompatible system and virtualenv Python ABIs. Record reproducible build instructions; no runtime installation on normal startup.

## 3. One robot, one physical description

`robot_description/urdf/robot.urdf.xacro` (or its documented equivalent) owns the robot's physical truth. Use Xacro macros and arguments for real mechanical choices. Frame IDs, joint names, origins, axes, wheel dimensions, masses, inertias, limits and mesh references are maintained here. Asset files may be generated from CAD, but their provenance, units and export procedure must be explicit.

Use SI units and REP-103 conventions. Validate joint axes/signs, quaternion order at simulator boundaries, mass positivity, inertia positive definiteness and physical consistency. Label estimates; do not present guessed or simulation-derived values as measured specifications. Separate visual meshes from efficient, appropriate collision geometry. Preserve meaningful sensor attachment frames.

### 3.1 Control fragments, not geometry overrides

Recommended control resources:

```text
robot_control/
  urdf/
    wheel_interfaces.xacro
    robot.sim.xacro
    robot.hardware.xacro   # when hardware exists
  config/
    controllers.yaml
    twist_mux.yaml         # if used
    ekf.yaml               # if used
```

The interface macro declares command/state interfaces for joints that exist in the selected variant. Backend fragments select the `ros2_control` hardware plugin and backend-specific parameters. The description stays ignorant of those fragments; use a top-level composition Xacro or an equivalent explicit description composition step owned by bringup/control. Expand once for a selected configuration and supply the same authoritative description to state publisher, controller manager and model preparation. A simulator-only copy may resolve asset paths or add physics details, but may not silently change the robot's physical geometry.

Controller quantities that follow directly from the geometry (wheel radius, separation, names, axes/signs, available joints) MUST be derived or generated from that source. Tune gains, update rates, limits and covariance in named, reviewable configuration files. Validate generated parameters. Never maintain a second handwritten wheelbase in YAML merely because it was quicker.

## 4. Control is ROS control

Use `controller_manager`, standard broadcasters, `diff_drive_controller`, `omni_wheel_drive_controller`, `joint_trajectory_controller`, or other applicable maintained controllers. Do not write a second differential-drive controller or bypass ros2_control with a direct simulator `/cmd_vel` subscriber. Prefer an existing compatible SystemInterface, including `mujoco_ros2_control` or `joint_state_topic_hardware_interface/JointStateTopicSystem` where appropriate. Evaluate their actual Jazzy APIs and semantics. Custom adapters need a documented capability gap, tests and a clear replacement boundary.

One authority owns each commanded joint. State feedback represents measured hardware/simulator state, not the previous command. Passive joints may publish state but must not be assigned command interfaces. Commands and limits need documented units, finite-value validation and correct sign conventions. Validate full message shape and intended joint names before accepting commands. An invalid/stale command must not renew a watchdog.

If multiple producers send velocity commands, implement explicit arbitration (e.g. twist_mux with appropriate message type support or mutually exclusive profiles), not accidental DDS last-writer-wins. Preserve the external command type contract; adapters are explicit and tested. Timeout and stop behavior must apply when commands cease, controller deactivates, bridge dies or launch shuts down. Position-controlled joints need a documented inactive/hold policy. Simulation watchdogs do not establish physical safety certification. A physical implementation requires hardware interlocks and a separate safety analysis.

## 5. Time, frames and odometry

### 5.1 Time

Exactly one authoritative simulator publishes `/clock` from physics time. All time-dependent ROS nodes in simulation use `use_sim_time: true`, including controller manager, state publisher, filters, SLAM, Nav2 and sensor nodes. Launch arguments propagate consistently. Sensor samples use the timestamp of their underlying physics sample, not the renderer's wall-clock completion time.

Wall/monotonic clocks are appropriate for real-time pacing, connection timeouts and fail-safe watchdogs. They are not simulation measurement timestamps. Pause, reset and restart semantics must be explicit: no synthetic clock advancement while physics is paused; reset must reset/restart affected estimators and lifecycle consumers or be documented as requiring a full restart. Do not promise deterministic execution merely because `/clock` exists; record seeds, step sizes and tolerances.

### 5.2 Frames and ownership

Follow REP-103/105. Typical TF chain:

```text
map -> odom -> base_footprint -> base_link -> sensor/joint frames
```

`base_footprint` is optional and its semantics must be documented. If used as a planar projection while the chassis rolls/pitches, do not claim a moving 3D relation is a static transform. Camera optical frames follow REP-103 (+Z forward, +X right, +Y down). Frame IDs are not absolute topic names.

| Transform | Authority |
|---|---|
| `map -> odom` | Active SLAM/localization engine only |
| `odom -> base_footprint` or `base_link` | Selected odometry source only |
| Robot links, sensor frames | `robot_state_publisher` / appropriate nonduplicated dynamic transform owner |

Never allow two publishers to own the same TF edge. Document topic names, message types, QoS, frame IDs, rates, units, covariance and ownership. Use suitable sensor QoS and verify publisher/subscriber compatibility with the actual Jazzy stack.

### 5.3 Odometry

The hardware-representative profile uses measured wheel feedback and, where available, IMU/other appropriate fusion; no open-loop commanded odometry disguised as measurements. Ground truth remains available on a separate diagnostic topic. Simulators MAY explicitly expose an ideal-odometry profile for application development, teaching, or debugging. Its selection must disable the competing odometry TF publisher and route raw wheel estimates to a distinct topic. Ground truth must never be silently mixed into hardware validation, sensor-estimator tests, or default production bringup. A documented educational launcher may choose ideal odometry explicitly and label it. Do not fake sensors or covariance to make Nav2 green.

## 6. Navigation and mapping are consumers, not owners of the robot

Keep Nav2 and SLAM configuration in their packages. Use upstream launch/lifecycle mechanisms. Choose map ownership explicitly: mapping, localization against a saved map, or no global map. Do not run competing localization engines by default. Preserve ability to launch control/simulation without autonomy and to start autonomy against a running compatible robot.

Use declared configuration for planners, local controllers, costmaps, footprints, speed/acceleration limits, behavior trees and mapping sensors. Footprints must reflect the selected geometry; geometry-derived values may be generated with explicit clearance margins. Explain tuning and mark experimental values. Don't load upstream YAML and silently patch a distribution-dependent set of keys at runtime without validation. Use explicit robot-owned YAML or deliberate, testable upstream overlays. Avoid unneeded recovery behavior or policy conflicting with the application layer; do not strip existing qualified behavior simply to reduce files.

Nav2 results must include action outcome, measured motion, cancellation and timeout where relevant. Lifecycle active does not mean navigation works. If sensor-based navigation fails, record the failure and qualify only the ideal-odometry demo. Never fix a failing acceptance test by changing odometry truth or lowering assertions without approval.

## 7. A vanilla MuJoCo backend

A `robot_sim` package (or established `robot_mujoco` equivalent) is a normal ROS package running standard MuJoCo under supported Linux, with headless and ordinary native viewer modes. It does not import host-OS compatibility code. Use upstream MuJoCo APIs; robot-specific model generation, contact/actuator models, sensor simulation and world assets belong here. `mujoco_ros2_control` is a candidate backend, not a compulsory rewrite: benchmark against the requirements before changing an existing working interface.

- Exactly one physics owner steps the model. Viewers and rendering workers observe state; they never command motion or independently advance authoritative physics.
- Generate MJCF from canonical geometry when the project owns Xacro. For upstream MJCF-first robots, preserve the pinned source and maintain explicit overlays with a documented correspondence to ROS geometry. No two silently divergent sources of truth. Preserve nontrivial joint/mimic semantics and inertia transforms; reject unsupported elements rather than silently dropping them.
- Separate physics/contact geometry from expensive visual meshes where useful. Keep state ordering identical across physics and visual models or provide a tested mapping. Preserve collisions with world objects and meaningful movable self-contact when required; document any approximation or disabled self-contact.
- Put simulator-specific actuator gains, contact coefficients and world configuration in the simulation layer. A custom tyre/contact model is acceptable when documented, tested and explicitly uncalibrated until measured.
- Publish standard sensor messages at controlled rates, with correct units, optical frames and sample stamps. Expensive sensor rendering MAY run in a separate platform-neutral worker, driven by coherent snapshots. The renderer must not change the physics state; optional sensor load must not stall control indefinitely.
- Expose an optional, generic read-only state observation seam only if needed. No robot-specific sockets, wire protocols, host paths or macOS conditionals inside robot packages. Normal simulation must build/run with the compatibility project entirely absent. See `macos-compat-mujoco-ros2-spec.md`.

## 8. Bringup, deployment and usability

Bringup owns orchestration: select variant, compose description, prepare model, launch state publisher/control/simulation, wait for readiness, optionally launch SLAM/Nav2. Use ROS launch actions, conditions, event handlers, lifecycle transitions and standard controller spawners. Prefer readiness checks to arbitrary sleeps. A launch failure must be observable and shut down dependent motion safely. Do not manually spawn a graph of ROS processes from the physics node using `subprocess.Popen`.

Declare launch arguments with defaults and choices; propagate namespace, configuration, use_sim_time, world, sensors, visual/headless mode, and optional autonomy coherently. Keep ROS names relative/remappable where practical. Do not claim multi-robot support until namespace, TF prefixes and clock/domain strategy are tested.

Docker/Compose, native Mac setup, development CLIs and browser dashboards are outer delivery layers. Keep their configuration outside robot implementation packages. They invoke standard launch commands; they do not supply missing core architecture. Optional ROSboard/RViz and teleop are legitimate conveniences. Keep headless startup possible without DISPLAY, host viewer or cloud service. The physical robot must not depend on Ringfour, a dashboard or a simulator to expose standard ROS interfaces; platform integration remains additive.

## 9. Required evidence and change discipline

Before a migration, capture a baseline commit, configuration matrix, public ROS interfaces, launch commands, dependencies, known failures, and meaningful test results. A behavior change is not a refactor unless explicitly identified. Protect upstream attribution, license notices, CAD assets and hardware-specific functionality.

Minimum acceptance for every relevant robot:

| Gate | Evidence |
|---|---|
| Package structure | Clean rosdep/colcon build, tests, installed-space launch from arbitrary directory |
| Description | Expand every supported variant; validate links/joints/frames, inertias, mesh references and interface matching |
| Control | Controllers active, expected state/command interfaces, forward/reverse/turn or arm goals, measured motion and stale/invalid-command stop |
| Time/TF | Monotonic advancing sim stamps, pause/restart semantics, coherent camera timestamps, no duplicate TF authorities |
| Sensors | Topic types, QoS, frame IDs, rates, ranges and disabled-sensor behavior |
| Physics | Finite states, collision/contact regression, no unexplained drift or changed thresholds |
| Autonomy | Mapping, short goal, cancellation, failure visibility; distinguish ideal vs sensor-based qualification |
| Platform | Native Linux/headless without compatibility dependency; optional Mac viewer parity checked separately |
| Documentation | Quickstart, interface/ownership table, architecture and known limitations reflect actual code |

Use `ament` lint/test integration, `pytest` or C++ tests as appropriate, and launch/integration tests. CI should test at least the headless reference profile and description matrix, with bounded timeouts. Expensive platform or physical tests may be separate gates; report them as not run when unavailable. No fabricated test passes, hidden skipped tests, or unrelated formatting/feature refactors. Report exact commands, outputs, changed files, remaining failures and next steps.

### 9.1 Anti-patterns (stop and redesign)

- One giant Python script that starts all of ROS, owns geometry, control, mapping and the viewer.
- A source-only directory advertised as a package; source-tree imports to bypass colcon.
- Copy-pasted geometry or robot names in a reusable transport library.
- A second ROS-control path, duplicate state publishers or competing TF edges.
- Wall-clock-stamped simulation sensors, pretending ground truth is measured odometry, or using command feedback as actual state.
- Hardcoded `/tmp` filenames shared by concurrent launches, fixed absolute topic names without rationale, or hidden host environment assumptions.
- Mac-only hacks in canonical robot descriptions, simulation physics, controller configurations or launch internals.
- Unbounded network/renderer work in a physics or control loop.
- Adding a new custom interface, protocol or compatibility layer when existing upstream mechanisms suffice.
- Removing functions or loosening tests to make a migration look complete.

## 10. Repository-specific adoption

- **Dieter:** first clean implementation of the six-package layout, preserving the 12 variants and standard topic-based control bridge initially.
- **Base101:** primary architectural reference, not a target for indiscriminate flattening. Retain hardware/arm/MoveIt/navigation/SLAM and Ringfour integration; extract platform-specific viewer code and qualify existing simulation failures separately.
- **XLeRobotROS:** apply the same package boundaries on the active `lean` branch. Preserve 17-joint control, pinned upstream LeKiwi/XLeRobot sources, contact and planar modes, RGB-D mapping, furnished world and documented odometry choices. Extract platform-specific viewing/rendering workarounds, not the robot's contact geometry or genuine sensor model.

## References and provenance

Project references (observed repositories, not claims of complete conformance): [Base101](https://github.com/robocore-labs/base101), [XLeRobotROS lean ROS stack](https://github.com/cristidragomir97/XLeRobotROS/blob/lean/docs/ros-stack.md), [Dieter](https://github.com/cristidragomir97/dieter).

Upstream: [ROS 2 Jazzy documentation](https://docs.ros.org/en/jazzy/), [REP-103](https://reps.openrobotics.org/rep-0103/), [REP-105](https://reps.openrobotics.org/rep-0105/), [ros2_control Jazzy](https://control.ros.org/jazzy/), [diff_drive_controller](https://control.ros.org/jazzy/doc/ros2_controllers/diff_drive_controller/doc/userdoc.html), [topic-based hardware interfaces](https://control.ros.org/jazzy/doc/topic_based_hardware_interfaces/doc/index.html), [mujoco_ros2_control](https://control.ros.org/jazzy/doc/mujoco_ros2_control/doc/index.html), [MuJoCo Python API](https://mujoco.readthedocs.io/en/stable/python.html), [Nav2](https://docs.nav2.org/).
