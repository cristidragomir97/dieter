# dieter

**An open, modular mobile robotics platform.**

![Graphite dieter with DDSM115 hub motors, rear casters, LiDAR and a Luxonis camera fascia](docs/media/dieter-115-2wd.png)

Dieter is a small robot base you can build on. Start with a two-wheel drive platform for navigation and ROS 2 development, then change the motor family, switch to four-wheel drive, or add your own hardware. The shared aluminium frame and ORP mounting grid stay the same as your project grows.

The project brings together a configurable robot description, a MuJoCo simulation, `ros2_control`, and a native macOS viewer. The default setup runs in Docker, so you can explore the robot without installing ROS on your Mac.

**[Get started](#get-started) · [See the six configurations](#choose-your-build) · [Drive it](#drive-the-robot) · [Explore the flagship](#meet-the-flagship)**

## What you can build

- **Six drivetrain combinations:** DDSM115, DDSM210 or DDSM315 motors in 2WD or 4WD.
- **Two front plates:** a blank plate or the Luxonis camera plate. LiDAR is supported in both.
- **A complete simulation path:** ROS 2 Jazzy, `ros2_control`, MuJoCo, ROSboard and a native macOS viewer.
- **A base for extensions:** standard aluminium extrusions and an ORP mounting grid make room for new sensors, compute and future manipulation hardware.

The default build uses two DDSM115 hub motors and rear casters. Four-wheel drive uses four fixed motors and skid steering.

## Get started

On Ubuntu 24.04 with ROS 2 Jazzy, install the workspace dependencies and build from the repository root. MuJoCo and NumPy are pinned separately from ROS dependencies.

```sh
source /opt/ros/jazzy/setup.bash
sudo apt install libosmesa6 libglfw3 python3-venv
rosdep install --from-paths src --ignore-src -r -y
python3 -m venv --system-site-packages .venv
source .venv/bin/activate
python -m pip install mujoco==3.13.0 numpy==1.26.4
colcon build --cmake-args -DPython3_EXECUTABLE="$VIRTUAL_ENV/bin/python"
source install/setup.bash
ros2 launch dieter_bringup_sim robot.launch.py
```

The default is DDSM115, 2WD and Luxonis. Add `headless:=false` on a Linux desktop to open the native MuJoCo viewer. To inspect the Xacro in RViz without running physics, use `ros2 launch dieter_description display.launch.py`.

### Docker and macOS

Install Docker Desktop and run `./dieter.py` from the repository. **Configure and start** opens the motor, drivetrain and front plate menu. The launcher can start keyboard driving or open ROSboard at [http://127.0.0.1:8888](http://127.0.0.1:8888).

On an Apple Silicon Mac, install `uv` to use the optional native viewer. It opens a read-only mirror using the model and state sent by Linux. Closing the window leaves physics running. The Mac viewer currently uses an opt-in adapter under `mac/`; the separate compatibility project has its own release criteria. Run `./dieter.py start --headless` to run the Linux stack and ROSboard alone.

```sh
docker compose -f docker/compose.yml up -d --build
# Optional host viewer service
docker compose -f docker/compose.yml -f docker/compose.mac.yml up -d host-viewer
mac/mujoco-viewer.sh
```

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

Use **W/S** to drive, **A/D** to turn, **Space** to stop and **Q** to quit. The arrow keys work too. Keep the drive terminal focused while using the controls. Use keyboard driving in the basic profile. The navigation profile gives Nav2 exclusive drive control.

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
| `dieter_sim` | MuJoCo physics, simulation clock, LiDAR, RGB-D and native Linux viewer |
| `dieter_slam` | SLAM Toolbox mapping configuration and launch |
| `dieter_nav` | Nav2 configuration and launch |
| `dieter_bringup_sim` | Shared robot description, launch composition and readiness |

The model uses approximate collision shapes and uncalibrated tyre contact. The [mass notes](docs/masses.md) distinguish component data from estimates. See the [migration report](docs/ros-migration.md) for interfaces, test evidence and qualification limits.
