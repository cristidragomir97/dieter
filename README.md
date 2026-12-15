# dieter

**An open, modular mobile robotics platform.**

![Graphite dieter with DDSM115 hub motors, rear casters, LiDAR and a Luxonis camera fascia](docs/media/dieter-115-2wd.png)

Dieter is a small robot base you can build on. Start with a two-wheel drive platform for navigation and ROS 2 development, then change the motor family, switch to four-wheel drive, or add your own hardware. The shared aluminium frame and ORP mounting grid stay the same as your project grows.

The project brings together a configurable robot description, a MuJoCo simulation, `ros2_control`, and a browser viewer. The default setup runs in Docker, so you can explore the robot without installing ROS on your Mac.

**[Get started](#get-started) · [See the six configurations](#choose-your-build) · [Drive it](#drive-the-robot) · [Explore the flagship](#meet-the-flagship)**

## What you can build

- **Six drivetrain combinations:** DDSM115, DDSM210 or DDSM315 motors in 2WD or 4WD.
- **Two front plates:** a blank plate or the Luxonis camera plate. LiDAR is supported in both.
- **A complete simulation path:** ROS 2 Jazzy, `ros2_control`, MuJoCo, ROSboard and a browser viewer.
- **A base for extensions:** standard aluminium extrusions and an ORP mounting grid make room for new sensors, compute and future manipulation hardware.

The default build uses two DDSM115 hub motors and rear casters. Four-wheel drive uses four fixed motors and skid steering.

## Get started

On Ubuntu 24.04 with ROS 2 Jazzy, install the workspace dependencies and build from the repository root. MuJoCo and NumPy are pinned separately from ROS dependencies.

```sh
source /opt/ros/jazzy/setup.bash
sudo apt install libosmesa6 libglfw3 libegl1 libegl-mesa0 python3-venv
rosdep install --from-paths src --ignore-src -r -y
python3 -m venv --system-site-packages .venv
source .venv/bin/activate
python -m pip install -r docker/requirements-mujoco.txt
python docker/configure-webviewer.py
colcon build --cmake-args -DPython3_EXECUTABLE="$VIRTUAL_ENV/bin/python"
source install/setup.bash
ros2 launch dieter_bringup_sim robot.launch.py
```

The default is DDSM115, 2WD and Luxonis. Open [MuJoCo WebViewer](http://127.0.0.1:8080/) after launch. Use `viewer:=none` for headless operation or `viewer_port:=8081` to change the direct ROS port. The old `headless:=true` argument still selects `viewer:=none`. To inspect the Xacro in RViz without running physics, use `ros2 launch dieter_description display.launch.py`.

### Docker and browser

Start your Docker-compatible runtime and run the launcher. The browser workflow was verified with Lighter on Apple Silicon.

```sh
./dieter.py start
```

Open [MuJoCo WebViewer](http://127.0.0.1:8080/) and [ROSboard](http://127.0.0.1:8888/). Use `./dieter.py` to choose a motor, drivetrain, and front plate. `start --no-open` starts the server without opening a browser, `start --headless` disables the viewer, and `./dieter.py viewer` opens the existing viewer.

The browser draws a read-only view of the robot. Physics keeps running when the tab closes. The viewer has no login or TLS and is published on host loopback only. Set `DIETER_VIEWER_PORT` to change the host port, or set `DIETER_VIEWER=none` in Compose to disable the viewer.

### Simulated RGB-D cameras

The Luxonis camera topics are rendered separately inside the robot container. The default uses CPU rendering through OSMesa, including on Apple Silicon. On Linux, opt in to EGL with the [GPU camera setup](docs/webviewer-migration.md#gpu-camera-rendering). On WSL, EGL requires a working graphics driver inside the container. CUDA visibility alone does not establish graphics support.

## Choose your build

The comparison below shows all six drivetrain variants with the Luxonis camera plate. Select the blank plate from the configurator when you want to run without the camera.

![Six Dieter configurations: DDSM115, DDSM210 and DDSM315 in 2WD and 4WD](docs/media/drivetrains.jpg)

You can select a configuration in the `./dieter.py` menu or set it in the shell. For example, to launch a DDSM315 4WD build with the blank front plate:

```sh
DIETER_MOTOR=315 DIETER_DRIVE=4wd DIETER_FACE_PLATE=blank \
  docker compose -f docker/compose.yml up -d --build
```

To see the logs or stop the simulation:

```sh
docker compose -f docker/compose.yml logs -f robot
docker compose -f docker/compose.yml down
```

| Setting | Options | Xacro parameter |
|---|---|---|
| `DIETER_MOTOR` | `115`, `210`, `315` | `motor_type` |
| `DIETER_DRIVE` | `2wd`, `4wd` | `drive_mode` |
| `DIETER_FACE_PLATE` | `luxonis`, `blank` | `face_plate` |

## Drive the robot

Open a second terminal and run:

```sh
./tools/drive.sh
```

This runs ROS 2’s `teleop_twist_keyboard` in the robot container. Use **I** to go forward, **,** to reverse, **J/L** to turn, **K** to stop and **Ctrl+C** to exit. Use keyboard driving in the basic profile. The navigation profile gives Nav2 exclusive drive control.

The keyboard sends commands on key events. In the manual profile, the controller starts braking after 0.7 seconds without a command. Press **K** to brake as soon as the stop command arrives. If holding a key still makes motion pulse, check your system’s initial key repeat delay.

If you already have a container from before this change, rebuild it with `docker compose -f docker/compose.yml up -d --build` to install the teleop package.

ROSboard is available at [http://127.0.0.1:8888](http://127.0.0.1:8888). Use it to inspect `/scan`, `/odom` and `/joint_states`; the Luxonis configuration also publishes camera topics. If port 8888 is already in use, set `DIETER_ROSBOARD_PORT` to another port.

## Meet the flagship

The DDSM115 2WD build is the default starting point. Its top view shows the ORP mounting grid, while the underside view reveals the open frame, drive wheels and swivelling rear casters.

![DDSM115 2WD in six views: front camera openings, rear casters, perforated deck and underside](docs/media/flagship-views.jpg)

## Optional mapping and navigation

SLAM Toolbox builds a fresh 2D map from LiDAR with either front plate. Add Nav2 when you want to send goals. The demo below explicitly uses simulated ground truth for local odometry. Normal bringup uses measured wheel feedback, with expected skid drift on four fixed wheels.

```sh
ros2 launch dieter_bringup_sim robot.launch.py slam:=true nav:=true odometry:=ground_truth
```

In Docker, the equivalent demo is:

```sh
docker compose -f docker/compose.yml -f docker/compose.nav.yml up -d --build
```

Once Nav2 is active, send a short goal from a sourced ROS shell, or run the command inside the robot service with `docker compose -f docker/compose.yml exec robot ros2 action send_goal …`.

```sh
ros2 action send_goal /navigate_to_pose nav2_msgs/action/NavigateToPose   '{pose: {header: {frame_id: map}, pose: {position: {x: 0.6}, orientation: {w: 1.0}}}}'
```

`/wheel_odom` exposes the raw wheel estimate in this demo. Stop the Docker stack with `./dieter.py stop`.

## Under the hood

| Package | Owns |
|---|---|
| `dieter_description` | Physical Xacro, meshes, frame tree and RViz display |
| `dieter_control` | ros2_control hardware interfaces and geometry-derived controller settings |
| `dieter_sim` | MuJoCo physics, simulation clock, LiDAR, RGB-D and browser viewer |
| `dieter_slam` | SLAM Toolbox mapping configuration and launch |
| `dieter_nav` | Nav2 configuration and launch |
| `dieter_bringup_sim` | Shared robot description, launch composition and readiness |

The model uses approximate collision shapes and uncalibrated tyre contact. The [mass notes](docs/masses.md) distinguish component data from estimates. See the [migration report](docs/ros-migration.md) for interfaces, test evidence and qualification limits.
