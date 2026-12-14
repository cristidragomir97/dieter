# Dieter ROS 2 migration

Target environment: ROS 2 Jazzy on Ubuntu 24.04, Python 3.12, MuJoCo 3.13.0 and NumPy 1.26.4. This follows the repository's December 2026 architecture handbook and migration spec. The baseline commit was `4fe9ea5f21179bec44238d0458dc5a52552fc6a8`. The migration is on the local `dieter-ros-packages` branch. The three owner-supplied specifications were present as untracked files at baseline.

## Package ownership

```mermaid
flowchart TD
    B[dieter_bringup_sim] --> D[dieter_description]
    B --> C[dieter_control]
    B --> S[dieter_sim]
    B --> N[dieter_nav]
    B --> L[dieter_slam]
    S --> D
```

- The description installs the existing canonical Xacro, meshes, display launch and RViz configuration.
- The old control module became an installed helper, wheel-interface and simulator Xacro fragments, a controller YAML template and a control launch. Bringup expands the physical and control description once, derives controller geometry, then passes that description to the state publisher and model compiler. Controller manager receives it from the state publisher.
- The old simulation runner was split into physics, raycast LiDAR, camera rendering and the native Linux viewer. Simulation publishes coherent read-only observations through ROS. Camera, desktop and host viewers consume state from the same physics owner.
- Navigation and mapping moved from runtime edits of distro YAML to installed, explicit robot-owned parameters. The Nav2 configuration captures the previous MPPI and NavFn choices, provisional 0.24 m/s forward cap, and 0.28 m footprint radius. The installed model tests check the footprint against all variants and four caster swivel angles. SLAM Toolbox keeps the Ceres solver, the 0.05 m map resolution and previous scan matching parameters.
- Bringup owns subprocess lifecycles through ROS launch, including controller spawners, readiness checks and per-launch temporary files. Control is ready before SLAM starts, and the first map gates Nav2. Select a unique `ROS_DOMAIN_ID` for concurrent simulations. Namespaced bringup is rejected until TF and graph separation are supported.

The Linux runtime builds and sources an installed overlay. Compose selects the variant and optional autonomy, and ROSboard remains a separate service. The headless image omits the display-only GUI rosdep requests. Native desktop installation uses the full manifest.

## Interfaces

| Interface | Owner and behavior |
|---|---|
| `/robot_description` | One composed description from `robot_state_publisher` |
| `/cmd_vel` | Manual profile uses `geometry_msgs/msg/TwistStamped` |
| `/cmd_vel_autonomy` | Nav2 collision monitor output in the autonomy profile. Only this input drives the controller in that profile. |
| `/robot_joint_commands`, `/robot_joint_states` | Reliable, private `sensor_msgs/msg/JointState` exchange with the Jazzy JointStateTopicSystem plugin. Commands are radians per second. The simulator validates names, finite values and full driven-wheel coverage. |
| `/joint_states` | Broadcaster publishes measured wheel and passive caster state |
| `/clock` | Physics publishes authoritative simulation time after each 10 ms output step |
| `/ground_truth` | World-relative diagnostic chassis pose and body-frame twist |
| `/odom`, `/wheel_odom` | Wheel feedback owns `/odom` by default. In truth mode, simulation owns `/odom` and the controller routes raw encoder estimates to `/wheel_odom`. |
| `/scan` | Reliable LaserScan in `lidar_link`, 360 rays at 10 Hz simulation time, 0.05–12 m |
| `/camera/color/image_raw`, `/camera/depth/image_raw`, `/camera/color/camera_info` | Luxonis only. Reliable RGB8, metric 32FC1, and pinhole intrinsics at 320 × 240, with matched sample stamps in `camera_optical_frame`. Image rendering occurs only with subscribers. |
| `/sim/snapshot` | Best-effort depth-one observation for rendering, containing simulation time, qpos, qvel and ctrl in prepared-model order |
| `/map`, `/navigate_to_pose` | SLAM Toolbox map and Nav2 action, when enabled |

SLAM owns `map → odom`, the selected odometry source owns `odom → base_footprint`, and the state publisher owns the robot tree. In the ideal demo the odom origin coincides with the room origin at the fixed initial spawn. The nominal `base_footprint` frame moves with the chassis, including roll and pitch in truth mode. The simulator's camera, clock and transforms are stamped from simulation time. There is no live reset or pause API. Restart the full launch to reset simulation and estimators. If physics stops advancing, simulation time also stops. The motor command watchdog uses elapsed monotonic time and zeros stale actuator targets. Default controller timeout is 0.4 seconds, bridge timeout is 0.5 seconds, controller-manager rate is 100 Hz and odometry publish rate is 50 Hz. The simulation does not supply calibrated odometry covariance.

The 4WD model retains longitudinal and lateral slip coefficients of 215 and 9 with the equal-load cap. These are uncalibrated simulation values. Existing caster geometry, Xacro, collision approximations and motor limits were retained.

## Host viewer

`docker/compose.mac.yml` mounts the transitional adapter and publishes its stream only on host loopback. The standalone Linux image and robot packages contain no viewer network code. The adapter sends one portable visual scene and its referenced STL meshes, with a digest and verified joint/actuator ordering. The Mac compiles that scene using the matching MuJoCo version and mirrors state using `mj_forward`. It never steps physics or expands Xacro.

The adapter uses bounded length-prefixed TCP messages, a JSON session hello, one ZIP bundle with a hashed manifest, then binary latest-state frames. Lengths are unsigned 32-bit network order. A state frame starts with an unsigned 64-bit network-order sequence followed by little-endian float64 simulation time, qpos, qvel and ctrl. Model files are bounded and path checked. Close or reconnect is independent of robot control. This local adapter has no separately published compatibility release, general model support, persistent asset cache or throughput benchmark. Base101 and XLeRobotROS remain outside this branch.

## Evidence

Baseline on the old Docker image: all 12 host Xacro/mesh/physics cases, mass checks and all six steering cases passed. Live default drive travelled 0.157 m, turned 94.6° with a 1.0° return residual, and the existing ideal-odometry demo reached its goal. The observed ROS packages included JointStateTopicSystem 1.2.0, Nav2 1.3.14 and SLAM Toolbox 2.8.5. The 2WD plugin command packet listed passive joint names and packed two driven velocities, which is covered by the installed command parser test.

| Check | Result |
|---|---|
| `rosdep install`, non-symlink `colcon build`, `colcon test`, `colcon test-result --verbose` | Six packages discovered. Colcon reported 14 tests and zero failures, including all 12 installed configurations and command validation. |
| `ros2 launch dieter_bringup_sim robot.launch.py face_plate:=blank` | Launched from `/` in Linux arm64 with the source tree absent from the runtime path. |
| Existing `checks/masses.py`, `checks/configurations.py`, `checks/steering.py` | Passed on all existing cases with original assertions. Masses and steering results matched the baseline. |
| `checks/ros_motion.py` and `checks/ros_turn.py` | Live blank-fascia cases for all six drivetrains passed. Forward travel was 0.121–0.125 m. Turns were 90.9–96.0° with absolute return residuals below 1.7°. The initial parallel run hit controller switch deadlines in two containers. Both passed in isolated retests with longer startup timeouts. |
| `checks/ros_watchdog.py` | DDSM115 and DDSM210 4WD stopped on command loss. Measured post-stop drift rounded to 0.0000 m over 0.35 s, with 0.115–0.116 m reverse travel. Malformed commands were covered by parser tests. |
| `checks/ros_sensors.py blank\|luxonis` | Blank 4WD published LiDAR without camera publishers. Luxonis 4WD delivered consistent RGB, depth and info samples matched to physics time. |
| `ros2 launch … motor_type:=315 drive_mode:=4wd slam:=true nav:=true odometry:=ground_truth` | Fresh map, short navigation goal succeeded, with final x ≈ 0.376 m for a target of 0.6 m under the configured tolerance. A separate client deadline and cancellation returned `CANCELED`. |
| Wheel-odometry navigation | A DDSM115 2WD blank-fascia run built a LiDAR map and reached the same short goal, with final ground-truth x ≈ 0.376 m. This checks one layout and route. |
| Controller deactivation | Deactivating the moving 2WD drive controller brought measured body velocity below 0.015 m/s. |
| ROSboard | HTTP dashboard responded on the configured loopback port with the headless Compose stack. |
| Apple Silicon native viewer | All 12 portable bundles compiled and matched joint layout on the Mac. Live DDSM315 4WD Luxonis and DDSM115 2WD blank sessions displayed in the native window. Closing and reopening the 4WD viewer preserved the same running simulation session. |

Further qualification covers native Linux desktop viewing, renderer and bridge performance, invalid transport, controller death and pause injection, saved-map localization, broader wheel-odometry navigation and physical hardware. Use standard SLAM Toolbox ROS services for map saving or pose-graph serialization. This migration adds no physical driver.

Upstream interface reference: [Jazzy topic-based hardware interfaces](https://control.ros.org/jazzy/doc/topic_based_hardware_interfaces/doc/index.html).
