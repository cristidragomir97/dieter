# Dieter — ROS 2 architecture migration

**Implementation specification for the coding agent**  
Version: 0.1 · 14 December 2026 · Target: ROS 2 Jazzy / Ubuntu 24.04

Read `how-to-write-ros-robots.md` first. The optional host integration is governed by `macos-compat-mujoco-ros2-spec.md`. Those two documents are normative for this migration. Do not start by rewriting the robot or its physics.

## 1. Objective

Refactor Dieter from a source-tree-driven Python simulation application into a conventional, installed ROS 2 robot stack. Use Base101 as the primary package-architecture reference and XLeRobotROS as an implementation reference for simulation and sensor infrastructure. Preserve the good simplifications in Dieter, especially its standard topic-based ros2_control interface and geometry-derived controller configuration.

The result must be understandable by an engineer learning ROS 2, buildable with standard ROS tooling, and ready for a future Common Ground physical hardware adapter. MuJoCo must be replaceable without requiring navigation, SLAM, control semantics or the robot description to be rewritten.

This is a migration specification, not authorization for unrelated product features, physical redesign, custom control stacks, or a full backend rewrite. Do not modify the CAD or alter physical specifications to make simulation tests pass.

## 2. Baseline to preserve

The observed [Dieter repository](https://github.com/cristidragomir97/dieter) `main` contains `dieter_description` as a ROS package and source-only `dieter_control` and `dieter_sim` Python modules. The current Dockerfile sets `PYTHONPATH=/robot/src` and starts `python -m dieter_sim.run`. The runtime generates controller parameters and MJCF, spawns ROS processes, steps physics, publishes sensors, and serves the Mac state stream. `navigation.py` configures SLAM Toolbox and Nav2 by modifying distribution defaults. This is the coupling to remove, not a feature list to discard.

Record the actual baseline commit and test results before changing anything. The inspected tree ID was `4fe9ea5f21179bec44238d0458dc5a52552fc6a8`; it identifies the source snapshot, not a claimed commit SHA. Reinspect the working branch if it has advanced. Preserve uncommitted owner changes. Do not reset the repo to the inspected snapshot.

### 2.1 Supported configurations

| Parameter | Values | Default |
|---|---|---|
| `motor_type` | `115`, `210`, `315` (DDSM families) | `115` |
| `drive_mode` | `2wd`, `4wd` | `2wd` |
| `face_plate` | `luxonis`, `blank` | `luxonis` |

All 12 combinations must expand, compile and expose the corresponding interfaces. 2WD has two driven front wheels and passive rear caster swivel/roll joints; 4WD has four driven fixed wheels and skid steering. Both fascias retain LiDAR; only Luxonis includes the simulated camera. Preserve actual existing joint and frame names unless a documented correctness issue requires a coordinated rename. Preserve the deck, meshes, motor-dependent dimensions, mass estimates and published catalogue assumptions. Geometry/collision approximation changes require separate justification.

Current development UX to preserve or provide documented equivalents: `./dieter.py` configurator/headless start, Compose environment settings `DIETER_MOTOR`, `DIETER_DRIVE`, `DIETER_FACE_PLATE`, `ROS_DOMAIN_ID`, ROSboard (default local port 8888), `tools/drive.sh`, optional mapping/navigation profile, native macOS viewer and ROS inspection. The host tooling becomes a wrapper over standard launches; it cannot be the only working entry point.

Current checks include `checks/configurations.py`, `masses.py`, `drive.sh`, `ros_motion.py`, `ros_turn.py`, `steering.py`, and host viewer checks. Inventory any new tests before work. Record existing thresholds and failures; migrate tests with the implementation, not vice versa. A new measured-odometry profile must not be used to silently invalidate or relax the existing ideal-odometry demo regression.

## 3. Target package layout

```text
src/
  dieter_description/          # ament_cmake
    urdf/robot.urdf.xacro
    meshes/
    rviz/
    launch/display.launch.py
    CMakeLists.txt
    package.xml
  dieter_control/              # ament_cmake + installed Python helper if needed
    urdf/
      wheel_interfaces.xacro
      dieter.sim.xacro
    config/
      controllers.yaml
    launch/control.launch.py
    scripts/                   # or installed Python module; geometry-derived config
    CMakeLists.txt
    package.xml
  dieter_nav/                  # ament_cmake
    config/nav2.yaml
    behavior_trees/            # only if robot-specific BTs are needed
    launch/nav.launch.py
    CMakeLists.txt
    package.xml
  dieter_slam/                 # ament_cmake
    config/slam_toolbox.yaml
    launch/slam.launch.py
    CMakeLists.txt
    package.xml
  dieter_sim/                  # ament_python or appropriate ament_cmake Python install
    dieter_sim/
      model.py
      physics.py
      traction.py
      lidar.py
      camera.py
      ...                      # platform-neutral renderer/observation helpers
    config/
    worlds/
    launch/sim.launch.py
    test/
    setup.py / setup.cfg       # if ament_python
    resource/dieter_sim        # if ament_python
    package.xml
  dieter_bringup_sim/           # ament_cmake
    urdf/                      # composed description entry point if using Xacro wrapper
    launch/robot.launch.py
    config/
    CMakeLists.txt
    package.xml
```

This is a target organization, not an instruction to create unused files. Add helpers only where needed. Ament CMake with `ament_cmake_python` or a separate correctly installed Python package is acceptable when necessary; no uninstalled source helpers. Use standard executable installation conventions. Do not create a physical hardware package before physical implementation is requested. Reserve `dieter_hardware` and `dieter_bringup_hw` for that later work.

### 3.1 `dieter_description`

Retain current canonical Xacro and mesh assets. Own physical joints, origins, axes, links, inertias, frame semantics, wheel dimensions, sensor frames, appearance and display launch. Validate all combinations from installed package share. Do not import `dieter_control`, `dieter_sim`, Nav2, SLAM or host tools.

### 3.2 `dieter_control`

Move interface declaration into reusable Xacro fragments. `wheel_interfaces.xacro` declares velocity command plus position/velocity state for driven wheels and state-only passive joint interfaces where provided. `dieter.sim.xacro` selects the backend's hardware plugin and declares backend topic parameters. Later hardware may select a Common Ground adapter with identical relevant interface semantics; do not implement it here.

Retain the installed `joint_state_topic_hardware_interface/JointStateTopicSystem` initially. Verify exact plugin name, parameters, command/state semantics and topic remapping against the pinned Jazzy dependency. No custom C++ bridge unless a documented failed requirement justifies it. `mujoco_ros2_control` is an alternative to evaluate separately; do not change physics ownership and package organization in the same migration. If the standard topic plugin exposes a fundamental limitation, record it and make a targeted decision before changing the backend.

Use explicit controller YAML templates. Generate wheel names, radius, separation and applicable sign/axis conventions from the expanded physical description. Use the same values for simulator geometry and controller interfaces. Keep the existing 100 Hz controller-manager and 50 Hz drive publication rates, 0.4 s command timeout, and physics bridge watchdog behavior as initial regression baselines; any change must be measured and explained. Validate every generated configuration against the actual controller parameters. Retain `diff_drive_controller` for both variants.

Move control-node launches to this package, using controller manager, state broadcaster and drive spawners. Robot-state publisher ownership is composed by bringup (or an explicit description launch action), not duplicated inside physics. The control fragment may not alter physical geometry. Expose standard controls and measured state. Preserve `/cmd_vel` as `geometry_msgs/msg/TwistStamped` or provide an explicit, documented adapter; no silent type change.

If introducing a command mux, ensure upstream Jazzy support for the selected message type and preserve the existing public topic as an explicit input. At minimum maintain mutually exclusive teleop/navigation command ownership and test the policy. Never add an alternate direct-to-physics control path.

### 3.3 `dieter_nav`

Move navigation configuration out of `dieter_sim/navigation.py`. Own explicit Nav2 parameter files and launch wrapper for lifecycle management. Retain current working controller/planner choices and speed caps as captured from the effective baseline; do not guess which distribution-default plugins were active. The current override uses robot radius 0.28 m and linear speed cap 0.24 m/s where supported; treat as provisional simulation tuning. Validate against each variant's true footprint and applicable controller speed limits. Use a geometry-derived footprint or a documented conservative shared footprint. No simulator imports. Launch against a compatible ROS robot without assuming which odometry source produces TF.

### 3.4 `dieter_slam`

Move SLAM Toolbox configuration and launch out of the simulator. Current baseline is 2D LiDAR mapping from `/scan`; both fascia options must work. Carry across effective solver settings and existing 0.05 m resolution / scan-matching tuning. Own mapping/localization modes and map I/O documentation. Preserve disposable fresh-map default. Support standard SLAM Toolbox map-saving workflows, without inventing a robot-specific service. Saved-map/localization features not yet tested must be labeled unqualified. Do not reintroduce RTAB-Map solely because older documentation mentioned it.

### 3.5 `dieter_sim`

A standard, platform-neutral MuJoCo implementation. Own generated MJCF, world assets, motor and contact-model tuning, simulator control-topic adapter, physics node, simulated LiDAR and RGB-D sensors, and an ordinary native Linux viewer/headless mode. Do not implement the ROS launch graph, navigation configuration, Mac viewer or network protocol here.

Retain the existing direct Xacro-to-MJCF generator unless a specific correctness issue requires change. Prefer the already-expanded description as input to avoid independently expanding a conflicting variant. For unsupported URDF constructs, fail explicitly. Preserve current physics assumptions, including 2WD caster mechanics, 4WD crowned contact geometry and anisotropic traction. `traction.py` uses a fixed longitudinal/lateral coefficient pair and an equal-load cap; document these as uncalibrated. Move tuning constants to a named simulator config if safe, not the physical URDF. Do not remove traction or replace it with a planar motion approximation merely to pass navigation. Preserve variant-specific rated motor torque/speed assumptions as simulator limits, not measurements.

Separate physics from rendering. A headless physics model may omit expensive visual meshes while an optional renderer consumes coherent state snapshots of the same model layout. Verify layout correspondence. LiDAR raycasts and camera poses must use actual model transforms; validate sensor ranges, clipping, units and frames. Retain demand-driven RGB-D rendering at the baseline nominal resolution of 320 x 240; do not allocate/render unnecessary visual data for the blank fascia. Preserve the 360-ray nominal 10 Hz LiDAR and current 6 m test enclosure with two obstacles. The independent camera process is a valid platform-neutral design. Replace its dependence on the Mac TCP server with a generic local snapshot mechanism (bounded in-process queue, local shared snapshot, or equivalent platform-neutral IPC). Never require a Mac compatibility install for sensors.

Add a normal ROS `/clock` publisher from authoritative simulation time; all consumers use `use_sim_time: true`. Use simulation stamps on all sensor/control-state messages, with coherent RGB/depth/CameraInfo timestamps from the same sample. Define start/pause/reset behavior; no hidden wall-time fallback. Wall monotonic time remains appropriate for watchdogs and pacing. Validate that the selected topic-based hardware interface and controller manager activate and function under sim time; don't assume wall-time activation order carries over. Ensure launch/readiness sequencing does not deadlock waiting for an inactive controller to start the clock.

Provide a native Linux viewer using standard MuJoCo APIs (optional), and support operation without display or renderer when headless. Both share the authoritative physics owner. A generic read-only observation seam MAY be used by a separately installed compatibility adapter; no Mac imports, Darwin checks, raw TCP framing or host path logic in the robot package. Use the compatibility specification for the optional integration.

### 3.6 `dieter_bringup_sim`

Own the top-level ROS launch. Compose canonical physical Xacro and ros2_control fragments, generate the per-variant configuration, pass the same authoritative expanded description to state publisher, controllers and model preparation, and start physics/control/sensors with explicit readiness. Use `launch_ros.actions.Node`, include launch descriptions, event handlers, lifecycle transitions and standard spawners. Remove `subprocess.Popen` orchestration from the simulator. Ensure shutdown closes all children and stops commanded motion.

Suggested public launch contract (exact implementation names may be adjusted with documentation, not silently):

```sh
ros2 launch dieter_bringup_sim robot.launch.py \
  motor_type:=315 drive_mode:=4wd face_plate:=luxonis \
  headless:=true slam:=false nav:=false odometry:=wheel
```

| Launch argument | Default | Meaning |
|---|---|---|
| `motor_type`, `drive_mode`, `face_plate` | 115, 2wd, luxonis | canonical variant choices |
| `headless` | true | no local Linux interactive window |
| `world` | test_room | installed scene/world selection |
| `slam`, `nav` | false, false | optional autonomy components; Nav2 needs a valid global frame/map provider |
| `odometry` | wheel | `wheel` or `ground_truth`; explicit selection |
| `namespace` | empty | ROS namespace where supported; document TF/clock limitations |
| `use_sim_time` | true | required for simulation; reject false unless explicitly supported/tested |

A separate mapping/demo wrapper or Compose profile may deliberately select `odometry:=ground_truth` to preserve current demo behavior. Its logs and docs must state this clearly. Do not turn ground truth into the universal default because the existing demo used it. Hardware-representative wheel navigation need not be claimed validated if it fails; report failures. No Nav2 without a valid map/TF provider; reject invalid argument combinations or explicitly document supported external providers.

Launch-generated resources belong to a per-run runtime directory or managed temporary files, never fixed `/tmp/dieter-control.yaml` names shared across concurrent runs. Support clean teardown. Use `ament_index_python` for installed resources. Bringup must not need the repository working directory or a source-tree `PYTHONPATH`.

## 4. ROS interface and authority contract

Preserve existing external interfaces where possible. Topic names below are logical default names; remapping/namespacing is supported where compatible with dependencies. Verify actual joint and frame IDs against Xacro, not invented names.

| Interface | Owner and behavior |
|---|---|
| `/robot_description` | one composed description, published by state publisher as appropriate |
| `/joint_states` | joint state broadcaster, measured simulator state |
| `/cmd_vel` | public TwistStamped command input, routed through standard control/arbitration |
| `/robot_joint_commands`, `/robot_joint_states` | private sim hardware-plugin exchange; validate names, lengths and finite values |
| `/clock` | sole physics owner, advancing simulation time |
| `/odom` | selected local odometry source |
| `/wheel_odom` | raw wheel odometry when truth owns `/odom`; document availability in wheel mode |
| `/ground_truth` | diagnostic pose/twist, preserve baseline public topic; an additional standard alias is optional, not a silent rename |
| `/scan` | 360-ray LaserScan, LiDAR frame and sim stamps |
| `/camera/color/image_raw` | Luxonis RGB only |
| `/camera/depth/image_raw` | Luxonis metric depth only |
| `/camera/color/camera_info` | Luxonis camera intrinsics, matching optical frame/stamp |
| `/map`, `/navigate_to_pose` | SLAM Toolbox and Nav2 respectively, only when enabled |

TF policy: SLAM owns `map -> odom`; selected odometry owns `odom -> base_footprint`; state publisher owns robot link/sensor tree. Review actual `base_footprint` vs `base_link` semantics, preserve consistent transform authority, avoid duplicate TF. Use REP-103 camera optical frames. Validate QoS with ROSboard, sensor consumers and Nav2. Retain wheel odometry and diagnostic truth in both profiles where applicable; truth mode disables controller odom TF. Distinguish world-relative diagnostic truth from odom-relative local pose, including at nonzero initial spawn pose. Use consistent body-frame twist and documented covariance.

Control watchdog: reject malformed, non-finite, unknown-joint and incomplete driven-wheel command sets without refreshing freshness. Verify valid velocity limits and all-wheel stop on stale command or bridge failure. Use monotonic wall-time guard for real elapsed loss of command; test simulated pause/resume. Do not claim a simulated stop is a physical emergency stop. Physical driver remains out of scope.

## 5. Host and deployment migration

Docker builds an installed Jazzy workspace with dependencies resolved from package manifests and pinned non-ROS packages. Choose a consistent Python interpreter for rclpy and MuJoCo (currently MuJoCo 3.13.0 / NumPy 1.26.4; verify compatibility rather than silently upgrading). Build a native Linux headless image with no Mac compatibility dependency. An autonomy image/profile may install additional dependencies, provided all included packages still build cleanly and optional packages are explicitly selected. Do not rely on read-only source mounts in the normal navigation image. Development source mounts may exist in a clearly named dev profile with explicit rebuild semantics.

`dieter.py`, Compose and keyboard/ROSboard tools remain thin adapters to standard ROS entrypoints. Maintain env/CLI variant choices, ROS domain and configurable localhost dashboard port. ROSboard remains optional and may be launched as a separate service. Keep it outside the robot physics process. Update README quickstart to show ordinary ROS launch first and convenience workflows next.

Create an opt-in Mac Compose override that enables the separately installed `macos-compat-mujoco-ros2` adapter/bridge. Replace `tools/viewer.py` and `mac/mujoco-viewer.sh` with the generic installed viewer or thin wrapper. No local Xacro compilation in viewer; receive verified portable model assets and authoritative state through the generic compatibility project. Preserve viewer startup, independent close and reconnect. If the shared project is not ready, keep a clearly isolated transitional outer adapter; do not embed a temporary second implementation in `dieter_sim`, and do not claim final migration completion until extraction passes. Keep native Linux functionality available regardless.

## 6. Ordered implementation plan

1. **Freeze evidence.** Record baseline commit, current tree, environment, interface graph, all launch variants and current regression outputs. Inventory existing owner changes. Note known failures rather than hiding them. Capture resolved Nav2/SLAM/controller parameters and source of each.
2. **Package installation.** Create manifests, install resources/modules and tests, remove source-tree assumptions. Get installed-space builds and Xacro display working before moving runtime behavior.
3. **Description/control composition.** Introduce control fragments, controller YAML and geometry extraction. Match all baseline variants. Use standard launch/spawners. Verify live hardware interface list and state feedback.
4. **Separate simulation and bringup.** Move orchestration out of physics, isolate sensor workers, retain existing world/contact model, establish `/clock` and sample timing, validate readiness and watchdogs. Keep normal native Linux/headless path functioning without Mac compatibility.
5. **Autonomy separation.** Move explicit SLAM/Nav2 settings to packages. Add wheel and truth odometry profiles, unique TF authorities and command arbitration. Reproduce the current ideal demo; measure wheel-profile outcomes without silently switching to truth.
6. **Optional host extraction.** Integrate the generic compatibility project per its spec. Remove Dieter-local viewer protocol after parity. Update wrappers, Docker profiles and docs.
7. **Regression and review.** Run acceptance matrix, record outputs and known gaps, ensure documentation and installation match final code. Keep commits reviewable by phase. Do not start Base101/XLeRobotROS modifications in the Dieter branch.

## 7. Acceptance matrix

Proposed acceptance tests below are requirements, not claims that tests have passed. Record exact commands and results. For environment-limited tests, say not run and why. Use measured values and baseline tolerances, not hardware-spec claims. Any changed tolerance needs a written technical justification and owner approval when it weakens coverage.

| Gate | Coverage / required outcome |
|---|---|
| Clean packaging | `rosdep`, `colcon build`, `colcon test`, `colcon test-result --verbose`; all six packages discoverable; installed launch from unrelated working directory without source PYTHONPATH |
| Variant matrix | All 12 Xacro variants expand; unique valid links/joints; valid mesh resolution and inertias; compiled MJCF; correct motor and drive topology; sensor presence matches fascia |
| Controller matrix | All six drivetrains activate with expected commanded wheels and passive state; measured feedback; derived geometry matches expanded description; no duplicate command interfaces |
| Physics regression | Existing `masses.py`, `configurations.py`, `steering.py` pass with original meaningful tolerances; finite state; forward/reverse/turn, brake, pivot drift and caster behavior; obstacle collision smoke test |
| ROS motion | Existing `ros_motion.py`, `ros_turn.py`, `drive.sh` migrated to new installed interfaces; test representative Luxonis and blank configurations, plus all six drivetrain cases where practical; no weakening of assertions |
| Watchdog/failure | Stop after commands cease, controller/bridge dies or invalid commands arrive; verify measured motion rather than only control zeros; shutdown leaves no orphan processes |
| Timing | Only one `/clock`, correct sim timestamps and consistent sample stamps, tested pause/restart and wall watchdog; no future/stale TF errors under normal use |
| TF/odometry | Exactly one owner per edge; both wheel and truth profiles exercised; quantify wheel drift and label truth; valid frame semantics at initial pose and turning |
| Sensors | Both fascias publish LiDAR; blank has no camera worker/topics except explicitly documented static metadata; Luxonis RGB/depth/info agree on frame, stamp, dimensions; verify scan/camera geometry and demand-driven rendering |
| SLAM | Fresh map from LiDAR with both fascia options; lifecycle and map TF valid; optional map save/localize only claimed if tested |
| Nav2 | Existing short ideal-odometry demo reaches goal with correct outcome; goal cancel and timeout verified; measure wheel-profile outcome separately and report any failure |
| Native Linux | Headless launch without compatibility package or DISPLAY; ordinary local viewer on supported native Linux tested separately |
| Mac compatibility | Actual Apple Silicon host with generic viewer; correct models for 12 variants; live representative 2WD/4WD and both fascias; reconnect, mismatch handling, viewer exit without stopping physics, no Mac-specific code in robot packages |
| UX | Existing convenience launcher, env variants, keyboard driving and ROSboard remain usable; README and docs match actual package names, commands, topics and limitations |

Example build commands in the documented dependency environment:

```sh
source /opt/ros/jazzy/setup.bash
rosdep install --from-paths src --ignore-src -r -y
colcon build --symlink-install
source install/setup.bash
colcon test
colcon test-result --verbose
ros2 pkg list | grep '^dieter_'
ros2 launch dieter_bringup_sim robot.launch.py \
  motor_type:=315 drive_mode:=4wd face_plate:=blank headless:=true
```

Also run a non-symlink install-space smoke test to catch accidental dependencies on source files. Pin and install non-rosdep MuJoCo dependencies as documented. A Docker headless pass is not equivalent to physical, Mac GUI or native Linux desktop qualification.

## 8. Subsequent migrations (all three robots converge)

Once the shared handbook and compatibility interface are stable and Dieter is the first adopter, apply the same treatment independently to Base101 and XLeRobotROS. The order of those two follow-on migrations is not a dependency; make separate reviewable PRs. Do not homogenize mechanically different robots or force them all onto one physics/contact model.

### Base101 — preserve canonical structure

Source: [robocore-labs/base101](https://github.com/robocore-labs/base101) `main` (inspected tree `1f1a4004ac7dfb2257b8ce7a6e40fa4a9a795ece`). Already contains description/control/nav/slam/hardware and simulation bringup packages, camera/LiDAR, MuJoCo runtime, custom simulation control bridge, MoveIt and dashboard integration. Use it as architecture reference; do not rename or flatten established packages just for superficial consistency. The existing `base101_mujoco` can serve the `robot_sim` role and `base101_sim_control` remains a valid specialized control plugin if justified.

- Extract native host viewer/file-snapshot compatibility code into the generic adapter. Preserve shared-model verification, simulation clock, controller/IMU/EKF semantics, arm/gripper/mimic support, SRDF collision exclusions, Gazebo and hardware launch paths.
- Audit simulation launch composition and installed-space behavior against handbook. Change only violations and migration dependencies. Preserve Ringfour profiles, Balena and physical control integrations; don't launch actual hardware during automated simulation tests.
- Preserve current autonomy tuning and document already-unresolved standalone Nav2 progress failures from `docs/SIMULATION-FOLLOWUP.md`. No claim of end-to-end navigation qualification without actual tests. Retain motion/odometry and arm control regression checks.
- Optional evaluation of replacing custom shared-memory adapter with an upstream interface is a separate capability/parity decision, especially for position-controlled arms. Do not force Dieter's wheel-only simplification on Base101.

### XLeRobotROS — separate robot behavior from platform accommodations

Source: [XLeRobotROS lean](https://github.com/cristidragomir97/XLeRobotROS/tree/lean) (inspected tree `2afc73323b8a00db28a852864185ba91a4909e88`). Use `lean`, not the older default `main` behavior, unless owner changes the target branch. Current packages are description, control, sim. Add separate nav/slam/bringup packages where appropriate, preserve pinned LeKiwi and upstream XLeRobot submodules and license notices.

- Move autonomy and graph composition out of `xlerobot_sim/bringup.py` as appropriate; retain actual 17-joint interface, trajectory controllers, model overlays, passive omniwheel roller inertia redistribution and caster compliance, contact/planar modes, apartment/world assets and real sensor behavior.
- Retain simulation-time stamps, independent RGB-D worker, depth filtering, IMU, standard actions and camera topic contract. The `lean` branch intentionally defaults to ground-truth odometry for development and supports wheel/RGB-D modes under documented drive constraints. Preserve this as an explicit named demo profile and test those modes without pretending planar synthetic wheel feedback is measured odometry. Preserve RTAB-Map and SLAM Toolbox options and map/database limitations. Do not silently restore the `main` branch's former default policy.
- Adopt the generic viewer stream/host tools. Keep platform-neutral renderer and sensor logic in sim; relocate only actual platform-dependent graphics setup, patches and native host workarounds. Preserve ordinary Linux/WSL viewer functionality without adding a Mac dependency.
- Preserve controller, runtime, apartment, camera, tracking-recovery, navigation and viewer checks. Verify existing limitations and test results, including saved-map regression rather than asserting it fixed. Keep hardware unconfigured unless separately authorized.

Each adopter must independently demonstrate a valid vanilla simulator with the compatibility project absent and a separately qualified Mac viewer path. Shared infrastructure must be version-pinned; no copy-pasted transport implementations.

## 9. Agent deliverables / definition of done

Deliver a reviewable Dieter migration PR or branch containing the six installed ROS packages, migration documentation, launch/Compose wrappers, test updates and dependency manifests. Include an implementation report: baseline/final commit IDs, file moves and ownership table, package dependency graph, ROS interface compatibility and deliberate changes, actual build/test output by variant/profile, performance notes, remaining blockers, and whether native Linux/macOS qualification was actually performed. Reference the handbook version and compatibility project version. Do not publish, merge, or modify other repositories without explicit authorization.

The migration is complete only when architecture gates and preserved baseline behavior pass, or the owner explicitly accepts documented exceptions. Unvalidated physical performance, wheel-odometry navigation and OS-specific qualification remain separately labeled. No results are implied by this spec.

## 10. References

- [Dieter source](https://github.com/cristidragomir97/dieter/tree/main/src), [Dieter checks](https://github.com/cristidragomir97/dieter/tree/main/checks), [current Dockerfile](https://github.com/cristidragomir97/dieter/blob/main/docker/Dockerfile)
- [Base101 source](https://github.com/robocore-labs/base101/tree/main/src), [simulation follow-up](https://github.com/robocore-labs/base101/blob/main/docs/SIMULATION-FOLLOWUP.md)
- [XLeRobotROS lean ROS interface](https://github.com/cristidragomir97/XLeRobotROS/blob/lean/docs/ros-stack.md)
- [ROS Jazzy](https://docs.ros.org/en/jazzy/), [ros2_control topic-based interfaces](https://control.ros.org/jazzy/doc/topic_based_hardware_interfaces/doc/index.html), [diff_drive_controller](https://control.ros.org/jazzy/doc/ros2_controllers/diff_drive_controller/doc/userdoc.html), [mujoco_ros2_control](https://control.ros.org/jazzy/doc/mujoco_ros2_control/doc/index.html), [MuJoCo Python](https://mujoco.readthedocs.io/en/stable/python.html)
