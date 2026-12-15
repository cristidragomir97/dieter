# dieter

**An open, modular mobile robotics platform.**

![dieter with a slotted aluminium frame, ORP deck, front Hogback wheels and rear casters](docs/media/37D-hero.png)

Start with two driven wheels and a pair of rear casters. Switch to four driven wheels when you want to experiment with skid steering. Both builds share the same aluminium upper frame and ORP mounting grid, so your sensors, computer and experiments can stay on the deck.

**[Get started](#get-started) · [Drive the robot](#drive-the-robot) · [Compare builds](#choose-your-build) · [Bill of materials](#bill-of-materials) · [Mapping](#optional-mapping-and-navigation)**

## Get started

Start Docker and run this from the repository root. On Apple Silicon, follow the [Lighter setup](mac/README.md) once to build the GPU rendering image.

```sh
DIETER_MOTOR=37d DIETER_DRIVE=2wd DIETER_FACE_PLATE=luxonis ./dieter.py start
```

Open [MuJoCo WebViewer](http://127.0.0.1:8080/) to see the robot and [ROSboard](http://127.0.0.1:8888/) to inspect its sensors. Closing the tab leaves the simulation running. Use `./dieter.py stop` to shut it down.

Prefer a menu? Run `./dieter.py`, choose **Configure and start**, then select **Pololu 37D**, your drive layout and a front plate. The examples here explicitly select the 37D build.

## Drive the robot

In a second terminal, start ROS 2 keyboard control.

```sh
./tools/drive.sh
```

| Forward | Reverse | Turn left / right | Stop | Exit |
|---|---|---|---|---|
| **I** | **,** | **J** / **L** | **K** | **Ctrl+C** |

Keep the terminal in focus. `teleop_twist_keyboard` sends commands on key events. In manual mode the controller brakes after 0.7 seconds of silence. If motion pulses, check your keyboard repeat delay. In the navigation profile, Nav2 has exclusive drive control.

## Choose your build

| Front-wheel drive · 2WD | Skid steering · 4WD |
|---|---|
| ![37D front drive with rear swivel casters](docs/media/37D-2WD.png) | ![37D four-wheel drive with wrapped front and rear fascia](docs/media/37D-4WD.png) |
| Two geared motors and rear swivel casters. A short rear fascia clears the caster swing. | Four geared motors on a 255 mm wheelbase. The rear fascia wraps around the second motor pair. |
| 4.614 kg simulated with camera | 5.031 kg simulated with camera |

Both use **96 × 24 mm goBILDA Hogback wheels** on a 263.075 mm track. The curved fascia clears the ground by 17 mm and the swept wheel envelope by 4.29 mm in CAD. Read the [mass and clearance assumptions](docs/masses.md#pololu-37d) before using those values for hardware.

![Underside of the 2WD build showing the rails, motor covers and caster mounts](docs/media/37D-underside.png)

Both front plates support LiDAR. Choose `luxonis` for RGB-D topics or `blank` for LiDAR alone. For example, launch four-wheel drive without the camera.

```sh
DIETER_MOTOR=37d DIETER_DRIVE=4wd DIETER_FACE_PLATE=blank ./dieter.py start
```

| Selection | Launcher environment | ROS 2 launch argument |
|---|---|---|
| Geared drivetrain | `DIETER_MOTOR=37d` | `motor_type:=37d` |
| Drive | `DIETER_DRIVE=2wd` or `4wd` | `drive_mode:=2wd` or `4wd` |
| Front plate | `DIETER_FACE_PLATE=luxonis` or `blank` | `face_plate:=luxonis` or `blank` |

## Bill of materials

Use the quantities below to plan one robot. Choose a Pololu 37D gear ratio, one matching hub per motor and one front plate.

### Drivetrain

| Part | 2WD | 4WD | Details and files |
|---|---:|---:|---|
| [Geared motor](#motor-choices) | 2 | 4 | Use the same model on every driven wheel |
| [goBILDA Hogback 3626-0014-0096](https://www.gobilda.com/hogback-traction-wheel-96mm-diameter-50a-durometer/) | 2 | 4 | 96 × 24 mm, 50A, 82 g · [ServoCity](https://www.servocity.com/hogback-traction-wheel-96mm-diameter-50a-durometer/) · [STEP ZIP](https://www.gobilda.com/content/step_files/3626-0014-0096.zip) |
| [Sonic Hub 1309-0016-1006](https://www.gobilda.com/1309-series-sonic-hub-6mm-d-bore/) | 2 | 4 | 6 mm D-bore for the Pololu 37D shaft · [STEP ZIP](https://www.gobilda.com/content/step_files/1309-0016-1006.zip) |
| [Pololu 37D L-bracket #1084](https://www.pololu.com/product/1084/resources) | 2 | 4 | One per motor, sold in pairs · [STEP](https://www.pololu.com/file/0J1135/pololu-stamped-aluminum-l-bracket-for-37d-mm-metal-gearmotors.step) |
| Aluminium face shim | 2 | 4 | 0.5 mm between each motor and bracket |
| Rear swivel caster and printed mount | 2 | 0 | 50 mm nominal caster wheel |

The Hogback has a 4 mm mounting web. Check screw length, thread engagement and clearance behind the hub before assembly. Four holes on the 16 mm pattern align in CAD. Tyre compression and runout still need checking under load.

### Motor choices

We recommend Pololu 37D **24 V brushed DC motors with quadrature encoders** for hardware builds. All four use a 6 mm D-shaft. The 50:1 favours speed, while the 100:1 and 131:1 give front-wheel 2WD more torque at low speed. The 70:1 balances speed and pulling force for 4WD.

| Ratio | Pololu encoder model | No-load speed | 2WD payload | 4WD payload | 2WD current at 10 kg | 4WD current at 10 kg | USD per motor |
|---|---|---:|---:|---:|---:|---:|---:|
| 50:1 | [#4693](https://www.pololu.com/product/4693) | 1.01 m/s | 4.6 kg | 13.3 kg | 0.62 A | 0.37 A | $60.95 |
| 70:1 | [#4694](https://www.pololu.com/product/4694) | 0.70 m/s | 7.8 kg | 19.7 kg | 0.48 A | 0.30 A | $60.95 |
| 100:1 | [#4695](https://www.pololu.com/product/4695) | 0.50 m/s | 10.9 kg | 26.1 kg | 0.41 A | 0.26 A | $60.95 |
| 131:1 | [#4696](https://www.pololu.com/product/4696) | 0.40 m/s | 13.2 kg | 30.6 kg | 0.35 A | 0.23 A | $60.95 |

Speed is calculated from no-load RPM on the 96 mm Hogbacks. Payload and current estimates use a steady, straight 5° climb. Current is per motor at a common 10 kg payload for comparison. The payload calculation uses half the estimated available torque as a reserve for starts and other loads. The 50:1 and 70:1 fall below the 10 kg target in 2WD with that reserve. Skid-steer turning loads and shaft, mount, hub and caster capacity still need validation. [Calculation and assumptions](docs/masses.md#24-v-hardware-estimates)

Pololu lists 0.10 A no-load and 3 A extrapolated stall current per motor at 24 V for all four ratios. At Pololu’s single-unit price, motors total **$121.90 for 2WD** or **$243.80 for 4WD**, before shipping and tax. Drivers and hardware are separate.

The CAD and simulator reference is the 12 V Pololu #4753. The simulation uses one reference motor model for all `37d` configurations. The STEP library includes `37d-gearmotor-50-70-encoder.step`. [Pololu reference model and STEP files](https://www.pololu.com/product/4753/resources)

### Chassis and sensors

| Part | Quantity | Notes |
|---|---:|---|
| ORP deck, upper frame and crossbar | 1 each | Natural aluminium · [Mass calculation](docs/masses.md#aluminium-reference) |
| Lower rails and pillars | 2 rails, 4 pillars | 20 × 20 mm extrusion, 320 mm rails and 43.79 mm pillars |
| Printed fascia and bumpers | 1 front, 1 rear, 4 corners | Blank or Luxonis front, drive-specific rear, graphite TPU corners |
| Fascia lip fasteners | 4 sets | M4 × 12 countersunk screws and matching slot nuts |
| [SLAMTEC RPLIDAR C1](https://www.slamtec.com/en/c1/spec) and printed mount | 1 | Reference sensor · [Supplier](https://www.waveshare.com/rplidar-c1.htm) · [3D model](https://download-en.slamtec.com/api/download/rplidar-c1-model-3d-stp/1?lang=netural) · [Other LiDAR models](https://www.slamtec.com/en/support) |
| [Luxonis OAK-D Lite](https://shop.luxonis.com/products/oak-d-lite-1) | 0 or 1 | RGB-D candidate for the camera plate. Check aperture alignment and connector clearance. |

Allow for compute, motor control, a battery with suitable protection, regulated power, wiring, connectors, wheel screws and frame hardware. The 6S battery is a planning assumption. Confirm the full charge voltage and driver limits before selecting power components. Final sensor SKUs, mounts and electrical integration still need validation.

<details>
<summary>Alternative wheels and STEP downloads</summary>

The earlier [96 × 32 mm Rhino 3614-0014-0096](https://www.gobilda.com/3614-series-rhino-wheel-14mm-bore-96mm-diameter-30a-durometer/) ([STEP ZIP](https://www.gobilda.com/content/step_files/3614-0014-0096.zip)) uses a wider 30A tyre. Its wheel centre sits 4 mm farther out per side on the same hub.

The [120 × 32 mm Rhino 3601-0014-0120](https://www.gobilda.com/3601-series-rhino-wheel-14mm-bore-120mm-diameter/) ([ServoCity](https://www.servocity.com/3601-series-rhino-wheel-14mm-bore-120mm-diameter/) · [STEP ZIP](https://www.gobilda.com/content/step_files/3601-0014-0120.zip)) has a 70A tyre. Its larger radius conflicts with the upper frame at the current axle height. Both Rhino links specify the 14 mm centring bore. The 32 mm bore versions use a different interface.

</details>

Supplier files may change. Check archive contents and revisions before manufacturing.

## Viewer and sensors

The browser is read-only. Physics runs in the robot container. Use `./dieter.py viewer` to reopen the viewer. Append `--no-open` to the launch command to skip opening a tab, or `--headless` to disable the viewer. Keep the viewer on loopback because it has no authentication or TLS.

[ROSboard](http://127.0.0.1:8888/) shows `/scan`, `/odom`, `/joint_states` and the optional RGB-D topics. Set `DIETER_VIEWER_PORT` or `DIETER_ROSBOARD_PORT` to change the host ports. For logs, run `docker compose -f docker/compose.yml logs -f robot`.

The robot container renders the camera images separately from the browser view. The launcher uses [Lighter and Mesa Zink](mac/README.md) on Apple Silicon. The base Compose file uses CPU rendering through OSMesa.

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

The model uses approximate collision shapes and uncalibrated tyre contact. The [mass notes](docs/masses.md) distinguish component data from estimates. See the [migration report](docs/ros-migration.md) for interfaces, test evidence and qualification limits.
