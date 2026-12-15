# dieter

![dieter in aluminium with graphite printed trim, with front drive wheels and rear casters](docs/media/37D-hero.png)

**An open, modular mobile robotics platform.**

A robot for mapping a room and a robot carrying an arm can start from the same base. dieter puts a grid of mounting holes on an aluminium frame, with room underneath for the drivetrain and wiring. Start with a pair of motors and a LiDAR. Add a camera, a computer, or an arm to the deck as the job changes.

## Drive it in simulation

Clone the repo and open a terminal in it with Docker running. On Apple Silicon, follow the [Lighter setup](mac/README.md) before the first launch.

```sh
DIETER_MOTOR=37d DIETER_DRIVE=2wd DIETER_FACE_PLATE=luxonis ./dieter.py start
```

Open the [MuJoCo viewer](http://127.0.0.1:8080/) to see the robot and [ROSboard](http://127.0.0.1:8888/) to see what the sensors publish. Start keyboard control from a second terminal.

```sh
./tools/drive.sh
```

Use **I** to go forward, **,** to reverse, **J/L** to turn, and **K** to stop. Run `./dieter.py stop` when you’re done.

Run `./dieter.py` and choose **Configure and start** to try 4WD or the blank front plate. The simulation also includes ROS 2 Jazzy, `ros2_control`, and an optional LiDAR mapping and navigation setup. [Simulation guide](docs/simulation.md)

## Choose your build

| Front-wheel drive | Four-wheel drive |
|---|---|
| ![2WD dieter with rear casters](docs/media/37D-2WD.png) | ![4WD dieter with four Hogback wheels](docs/media/37D-4WD.png) |
| Two driven wheels and two rear swivel casters. A simple layout for indoor navigation. | Four driven wheels on a 255 mm wheelbase. Skid steering with a second driven axle. |

Both builds use Pololu 37D motors and **96 mm goBILDA Hogback wheels**. Choose a blank front plate or the Luxonis camera plate. Either can run with LiDAR.

## Build one

- **[Bill of materials](docs/bom.md)** · Quantities for each build, supplier links, and parts to cut or print.
- **[Motor comparison](docs/bom.md#choose-a-motor)** · Four 24 V Pololu ratios with speed, estimated payload, current, and cost.
- **[Mass and clearance notes](docs/masses.md)** · CAD measurements, simulation inputs, and the assumptions behind the payload estimates.
