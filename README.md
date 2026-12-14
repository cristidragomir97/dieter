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

Install [Docker Desktop](https://www.docker.com/products/docker-desktop/) and [`uv`](https://docs.astral.sh/uv/), make sure Docker is running, then launch the project from the repository folder:

```sh
./dieter.py
```

Choose **Configure and start** to select a motor family, drivetrain and front plate. The menu starts the simulation and native viewer, opens ROSboard, launches keyboard driving, or stops the stack.

On first use, the viewer creates a local `.venv` and installs its pinned dependencies. The Mac viewer connects to the simulation in Docker over `127.0.0.1:9831` and follows the robot as it drives. No ROS installation is needed on macOS.

For a headless run or command-line options:

```sh
./dieter.py start --headless
./dieter.py --help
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

Use **W/S** to drive, **A/D** to turn, **Space** to stop and **Q** to quit. The arrow keys work too. Keep the drive terminal focused while using the controls. Avoid manual driving while a navigation goal is active.

ROSboard is available at [http://127.0.0.1:8888](http://127.0.0.1:8888). Use it to inspect `/scan`, `/odom` and `/joint_states`; the Luxonis configuration also publishes camera topics. If port 8888 is already in use, set `DIETER_ROSBOARD_PORT` to another port.

## Meet the flagship

The DDSM115 2WD build is the default starting point. Its top view shows the ORP mounting grid, while the underside view reveals the open frame, drive wheels and swivelling rear casters.

![DDSM115 2WD in six views: front camera openings, rear casters, perforated deck and underside](docs/media/flagship-views.jpg)

## Optional mapping and navigation

An optional profile adds SLAM Toolbox and Nav2 for a LiDAR mapping and navigation demo:

```sh
docker compose -f docker/compose.yml -f docker/compose.nav.yml up -d --build
mac/mujoco-viewer.sh
```

The demo creates a fresh map from `/scan`. It uses simulated pose odometry for mapping and keeps wheel odometry available on `/wheel_odom` so skid drift is visible. The Luxonis camera stream is independent of SLAM. This simulation is for development and exploration, not a measure of real-world localisation accuracy.

After the lifecycle manager reports active nodes, send a short goal:

```sh
docker compose -f docker/compose.yml exec robot bash -c 'source /opt/ros/jazzy/setup.bash; ros2 action send_goal /navigate_to_pose nav2_msgs/action/NavigateToPose "{pose: {header: {frame_id: map}, pose: {position: {x: 0.6}, orientation: {w: 1.0}}}}"'
```

Stop both profiles with:

```sh
docker compose -f docker/compose.yml -f docker/compose.nav.yml down
```

## Under the hood

- **Robot description:** `src/dieter_description` contains the configurable description, meshes and RViz display launch. In a sourced ROS 2 Jazzy workspace, run `ros2 launch dieter_description display.launch.py`.
- **Control and simulation:** `src/dieter_control` builds the hardware interfaces and controller settings from the expanded robot. `src/dieter_sim` builds the MuJoCo model, advances the physics and supplies simulated sensors.
- **Sensors and test world:** the enclosed demo world includes two obstacles and a 360-ray LiDAR scan. The Luxonis variant adds a demand-driven 320 × 240 camera renderer.
- **Masses:** [Motor and chassis mass estimates](docs/masses.md) explain the sources and assumptions.

The model uses approximate collision shapes, simplified tyre contact and no physical motor driver. Its simulated speed, traction and runtime are not hardware specifications. See the [mass notes](docs/masses.md) for what is estimated and what still needs measurement.
