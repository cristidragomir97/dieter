# Simulation guide

Run the commands from the repository root with Docker running. The Apple Silicon launcher uses the Lighter GPU profile. Follow the [Mac setup](../mac/README.md) to prepare it.

## Choose a configuration

Run `./dieter.py` and select **Configure and start**. To launch a specific build from a shell, set its environment variables.

```sh
DIETER_MOTOR=37d DIETER_DRIVE=4wd DIETER_FACE_PLATE=blank ./dieter.py start
```

| Setting | Values | ROS 2 launch argument |
|---|---|---|
| `DIETER_MOTOR` | `37d` (Pololu), `brushless` (StepperOnline M42), `115`, `210`, `315` | `motor_type` |
| `DIETER_DRIVE` | `2wd`, `4wd` | `drive_mode:=2wd`, `drive_mode:=4wd` |
| `DIETER_FACE_PLATE` | `luxonis`, `blank` | `face_plate:=luxonis`, `face_plate:=blank` |

To launch the Brushless CAD variant with its Luxonis fascia, run:

```sh
DIETER_MOTOR=brushless DIETER_DRIVE=4wd DIETER_FACE_PLATE=luxonis ./dieter.py start
```

Choose `2wd` for front-wheel drive with rear casters. Brushless uses the 334 mm driven-wheel track, 255 mm wheelbase and 96 mm Hogbacks from the CAD. MuJoCo uses 120 rpm and a 1.6 N·m per-wheel cap from the manufacturer's 25:1 table. The `ros2_control` interfaces run the simulator. Physical motor control requires an external BLDC controller and a driver. [StepperOnline motor specifications](https://www.omc-stepperonline.com/24v-30w-120rpm-geared-brushless-dc-motor-1-90nm-269-06oz-in-25-1-planetary-gearbox-m42b30-24p-30s-g42-25s1)

## Keyboard control

Run `./tools/drive.sh` in a separate terminal. Use **I** to go forward, **,** to reverse, **J/L** to turn, and **K** to stop. Press **Ctrl+C** to exit. If holding a key makes motion pulse, check your keyboard repeat delay. In manual mode the controller brakes 0.7 seconds after the last command.

## Viewer and sensors

The browser is read-only. Physics runs in the robot container. Use `./dieter.py viewer` to reopen the viewer. Append `--no-open` to the launch command to skip opening a tab, or `--headless` to disable the viewer. Keep the viewer on loopback because it has no authentication or TLS.

[ROSboard](http://127.0.0.1:8888/) shows `/scan`, `/odom`, `/joint_states` and the optional RGB-D topics. Set `DIETER_VIEWER_PORT` or `DIETER_ROSBOARD_PORT` to change the host ports. For logs, run `docker compose -f docker/compose.yml logs -f robot`.

The robot container renders the camera images separately from the browser view. The launcher uses [Lighter and Mesa Zink](../mac/README.md) on Apple Silicon. The base Compose file uses CPU rendering through OSMesa.

## Native ROS 2 setup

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
ros2 launch dieter_bringup_sim robot.launch.py motor_type:=37d drive_mode:=2wd face_plate:=luxonis
```

Open [MuJoCo WebViewer](http://127.0.0.1:8080/) after launch. Use `viewer:=none` or `headless:=true` for headless operation and `viewer_port:=8081` to change the port. To inspect just the robot description in RViz, run `ros2 launch dieter_description display.launch.py motor_type:=37d`.

## Optional mapping and navigation

SLAM Toolbox builds a fresh 2D map from LiDAR with either front plate. Add Nav2 when you want to send goals. The demo below explicitly uses simulated ground truth for local odometry. Normal bringup uses measured wheel feedback, with expected skid drift on four fixed wheels.

```sh
ros2 launch dieter_bringup_sim robot.launch.py motor_type:=37d slam:=true nav:=true odometry:=ground_truth
```

To run the same demo with the base Docker profile, use the navigation overlay.

```sh
DIETER_MOTOR=37d docker compose -f docker/compose.yml -f docker/compose.nav.yml up -d --build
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

The model uses approximate collision shapes and uncalibrated tyre contact. The [mass notes](masses.md) distinguish component data from estimates. See the [migration report](ros-migration.md) for interfaces, test evidence and qualification limits.
