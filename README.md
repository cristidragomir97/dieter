# dieter

An open, modular mobile robotics platform.

![Graphite dieter with DDSM115 hub motors, rear casters, LiDAR and a Luxonis camera fascia](docs/media/dieter-115-2wd.png)

The default build pairs two DDSM115 hub motors with rear casters. The same aluminium chassis supports [six drivetrains](#choose-a-drivetrain) and two interchangeable front plates.

Run ROS 2 Jazzy, ros2_control and MuJoCo in Docker and follow the robot in a native macOS viewer.

[Quick start](#start-on-macos) · [Flagship views](#around-the-flagship) · [Mass estimates](docs/masses.md) · [Mapping and navigation](#optional-mapping-and-navigation)

## Start on macOS

Install Docker Desktop and uv, start Docker and run these commands from the repository root.

```sh
docker compose -f docker/compose.yml up -d --build
mac/mujoco-viewer.sh
```

The first viewer launch installs its pinned Python dependencies into .venv. The Mac compiles the visual model locally and receives positions from the container on 127.0.0.1 port 9831. The viewer follows the base. Close it and relaunch after changing variants. The container owns the simulation. No ROS installation is needed on the Mac.

## Choose a drivetrain

The left column shows differential drive with rear casters. The right column shows four driven wheels with skid steering. All six renders show the Luxonis fascia. Choose `blank` to omit the camera and keep LiDAR.

![DDSM115, DDSM210 and DDSM315 from top to bottom, each shown in 2WD and 4WD](docs/media/drivetrains.jpg)

To choose a different build, set the three environment variables or copy .env.example to docker/.env and edit it. For a different port, export DIETER_PORT in the viewer shell too.

```sh
DIETER_MOTOR=315 DIETER_DRIVE=4wd DIETER_FACE_PLATE=blank docker compose -f docker/compose.yml up -d --build
docker compose -f docker/compose.yml logs -f robot
docker compose -f docker/compose.yml down
```

|Variable|Choices|Xacro argument|
|---|---|---|
|DIETER_MOTOR|115, 210, 315|motor_type|
|DIETER_DRIVE|2wd, 4wd|drive_mode|
|DIETER_FACE_PLATE|luxonis, blank|face_plate|

## Drive and inspect

The simulation accepts geometry_msgs/msg/TwistStamped on /cmd_vel. A short forward test in the default empty lane is available with `checks/drive.sh`. Use a fresh simulation, with no other command publisher. That script checks the measured displacement and viewer stream. Commands expire after 0.4 seconds. The simulator also stops commanding the wheels if the control bridge disappears.

The topic-based ros2_control hardware plugin forwards wheel velocities to MuJoCo. The joint state broadcaster publishes /joint_states. The differential drive controller uses the actual wheel positions in each variant. /odom is encoder odometry in the basic profile. /ground_truth reports the simulated chassis pose in world coordinates. Expect wheel slip and significant odometry error on skid turns. Avoid using the simulated speed or force as a hardware specification.

The room is a 6 m test enclosure with two obstacles. /scan supplies 360 horizontal rays at a nominal 10 Hz. The Luxonis variant adds a separate demand-driven renderer for /camera/color/image_raw, /camera/depth/image_raw and /camera/color/camera_info. It uses a provisional 320 × 240 pinhole projection. The blank version omits the camera.

## Around the flagship

The top view shows the ORP mounting grid. The underside view shows where the drive wheels and swivelling casters attach to the open frame.

![DDSM115 2WD in six views, including the front camera openings, rear casters, perforated deck and underside](docs/media/flagship-views.jpg)

## Source and validation

- src/dieter_description contains the ROS description package, meshes and RViz display launch. Build it with colcon in a sourced Jazzy environment to use `ros2 launch dieter_description display.launch.py`.
- src/dieter_control generates the hardware interfaces and controller parameters from the expanded robot. src/dieter_sim generates the MJCF, runs physics and supplies sensors. Both are Python modules loaded directly by the Docker entry point.
- [Mass calculations and assumptions](docs/masses.md) separate published motor weights and CAD aluminium from unmeasured equipment. Collision shapes are approximations. The model excludes self-contact and has no physical motor driver.

After the viewer environment exists, run the checks below. The configuration check also needs the Text-to-CAD CLI on PATH.

```sh
PYTHONPATH=src .venv/bin/python checks/masses.py
PYTHONPATH=src .venv/bin/python checks/configurations.py
mac/mujoco-viewer.sh --check
```

## Optional mapping and navigation

```sh
docker compose -f docker/compose.yml -f docker/compose.nav.yml up -d --build
mac/mujoco-viewer.sh
```

This larger profile adds RTAB-Map scan mapping and Nav2. It mounts src read-only and starts a fresh, disposable map. The map uses simulated pose odometry on /odom and retains wheel odometry on /wheel_odom to make skid drift visible. The mapping input is /scan, so it works without the camera. It is not a test of real-world localisation accuracy.

After the lifecycle manager reports active nodes, try a short navigation goal in another terminal.

```sh
docker compose -f docker/compose.yml exec robot bash -c 'source /opt/ros/jazzy/setup.bash; ros2 action send_goal /navigate_to_pose nav2_msgs/action/NavigateToPose "{pose: {header: {frame_id: map}, pose: {position: {x: 0.6}, orientation: {w: 1.0}}}}"'
docker compose -f docker/compose.yml -f docker/compose.nav.yml down
```

Nav2's goal tolerance allows stopping short of the target. For a different configuration, restart Compose with the same overrides and relaunch the viewer. ROS uses wall time, so rates can fall behind on loaded machines. The physics loop and viewer are intended for simulation only.
