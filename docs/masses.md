# dieter mass ledger

The 37D values below describe the simulated robot. Weigh the assembled chassis and measure axle loads before estimating payload.

## Pololu 37D

The `37d` option uses the wrapped design in `NEW_MOTORS/wrap37.py`. In the CAD workspace, run `cad run export37.py` from that directory to regenerate the metre-scale STLs and [Xacro inertials](../src/dieter_description/urdf/pololu37d_inertia.xacro). Then run `uv run tools/viewer_meshes.py` in the ROS repository to refresh the display meshes. The exporter computes centres of mass and inertia from OpenCascade volume properties with +X forward, +Y left and +Z up.

The inverted brackets sit below the raised rails. With 43.79 mm pillars the aluminium frame weighs 1.966986 kg. The wheel centres are 131.5375 mm either side of the centreline and 127.5 mm ahead of or behind the chassis centre. The 2WD rear casters pivot 170 mm behind the centre. The rails clear the floor by 61.8 mm. The fascia wraps under each driven axle with 17 mm nominal ground clearance and 4.29 mm to the swept tyre envelope. These CAD gaps exclude deformation, runout and tolerances.

The collision model uses boxes and transverse cylinders to approximate the curved shells. The 2WD rear fascia is short. The blank front shares the front mounting bosses and omits the camera recess and apertures. Both front options and the fixed rear fascia, front bumpers and LiDAR bracket use an assumed effective printed density of 0.50 g/cm³ including infill. This gives 135.0 g for the Luxonis fascia and 143.3 g for a blank wrap. Replace the estimate with slicer or scale data when available.

| Simulated mass | Luxonis | Blank |
|---|---:|---:|
| 37D 2WD | 4.712 kg | 4.631 kg |
| 37D 4WD | 5.091 kg | 5.009 kg |

| Part | Mass per corner | Basis |
|---|---:|---|
| [Pololu 4753 with encoder](https://www.pololu.com/product/4753/specs) | 205 g | 12 V, 50:1 reference for the shared 37D CAD |
| [Hogback 3626-0014-0096](https://www.gobilda.com/hogback-traction-wheel-96mm-diameter-50a-durometer/) | 82 g | 96 × 24 mm, 50A |
| [Sonic hub 1309-0016-1006](https://www.gobilda.com/1309-series-sonic-hub-6mm-d-bore/) | 9.6 g | 6 mm D bore |
| Stock bracket and 0.5 mm shim | 15.51 g | CAD volume at 2.70 g/cm³ |

Each mount carries 217.21 g, including the stationary motor body. The rotating link carries 94.90 g including the exposed shaft, estimated as 3.30 g of steel and deducted from the motor mass. The exporter distributes each remaining component mass uniformly over its CAD solids. Gear and rotor inertia are unresolved. The 50A tyre uses the same uncalibrated contact model as the other tyres. The model includes the M5 trim and caster fasteners using steel density and unthreaded CAD envelopes.

MuJoCo uses the reference motor's maximum efficiency point (180 rpm, 2.2 kgf·cm or about 0.216 N·m) as provisional independent speed and torque caps. The STEP file does not establish a winding or a unique gear ratio. These caps approximate the drive for simulation. They are not a measured torque curve or a continuous duty rating.

## 24 V hardware estimates

The [Pololu motor comparison](bom.md#choose-a-motor) uses the simulated Luxonis tare for each drivetrain as a planning value. It assumes a 5° incline, a rolling resistance coefficient of 0.03 and a 48 mm rolling radius. At constant speed the force needed to climb is gross mass × gravity × (sin 5° + 0.03 × cos 5°). Dividing that force among the driven wheels and multiplying by wheel radius gives torque per motor.

The current estimate uses a linear fit from Pololu’s 0.10 A no-load current to 3 A extrapolated stall current and the published stall torque for each ratio. The motor comparison reports running current at 10 kg payload before applying a torque reserve. For the payload estimate, start with the torque at 0.75 A (25% of stall current), cap it at Pololu’s 0.98 N·m continuous gearbox limit, then budget half of that torque for the steady climb. Convert that torque to gross mass and subtract the simulated tare. [Pololu 37D specifications and operating guidance](https://www.pololu.com/category/116/37d-metal-gearmotors)

The resulting payloads assume enough tyre grip and describe straight-line driving. The 4WD figures exclude turning resistance. A hardware payload rating requires measured axle loads and verification of wheel support, including permissible gearbox radial load at the actual wheel offset, plus mount and caster capacity.

## Provisional simulation inputs

| Component | Allowance |
|---|---:|
| Battery, electronics and miscellaneous hardware | 1,250 g |
| LiDAR | 110 g |
| Camera on the Luxonis plate | 90 g |
| 2WD caster supports and rear bumpers combined | 140 g |
| Each caster fork and wheel | 35 + 50 g |
| 4WD rear bumpers combined | 40 g |

## Aluminium reference

The original frame has longer pillars. The table below records the starting measurements for comparison. The 37D calculation above uses the shortened pillars and replaces this entire frame mass.

The STEP source is final_hackster_robot.step. The adjacent CAD workspace keeps tools/aluminium.py and the STEP. The calculation uses OpenCascade volume properties of nine placed solids in mm, including the drilled deck and extrusion channels. The original exporter assigned steel to several aluminium parts. The calculation overrides that metadata with 2.70 g/cm³, a representative density from [Hydro EN AW-6063](https://www.hydro.com/globalassets/08-about-hydro/hydro-worldwide/germany/extrusion-germany/alloy-data-sheets/hydro-en-aw-6063-german.pdf#page=2). Confirm the actual alloys on the BOM. No coatings or fasteners are counted in the aluminium.

|Part|Count|Net mm³|Mass in g|
|---|---:|---:|---:|
|ORP deck|1|316353.07|854.15|
|Main frame|1|222117.65|599.72|
|Crossbar|1|48588.23|131.19|
|Lower rails|2|111058.81|299.86|
|Pillars|4|45117.70|121.82|
|Total|9|743235.46|2006.74|

[Full precision properties](aluminium.json) give centre of mass in metres in base_link and inertia about that centre in kg·m², aligned with base_link. The deck and frame are included exactly once on base_link.
