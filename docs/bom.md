# dieter bill of materials

Choose front-wheel 2WD or 4WD, then choose a blank or camera front fascia. Quantities are for one robot. Use the same Pololu ratio at every driven wheel. [Compare the four motor ratios](#choose-a-motor)

## Buy the drivetrain parts

| Part | 2WD | 4WD | Fit and files |
|---|---:|---:|---|
| [Pololu 37D motor with encoder](#choose-a-motor) | 2 | 4 | 24 V brushed DC, 6 mm D-shaft |
| [goBILDA Hogback wheel · 3626-0014-0096](https://www.gobilda.com/hogback-traction-wheel-96mm-diameter-50a-durometer/) | 2 | 4 | 96 × 24 mm, 50A, 14 mm centring bore · [ServoCity](https://www.servocity.com/hogback-traction-wheel-96mm-diameter-50a-durometer/) · [STEP ZIP](https://www.gobilda.com/content/step_files/3626-0014-0096.zip) |
| [goBILDA Sonic Hub · 1309-0016-1006](https://www.gobilda.com/1309-series-sonic-hub-6mm-d-bore/) | 2 | 4 | 6 mm D-bore · [STEP ZIP](https://www.gobilda.com/content/step_files/1309-0016-1006.zip) |
| [Pololu L-brackets · #1084](https://www.pololu.com/product/1084) | 1 pair | 2 pairs | One bracket per motor · [CAD files](https://www.pololu.com/product/1084/resources) |
| Swivel caster | 2 | 0 | 50 mm nominal wheel |

The Hogback has a 4 mm mounting web. Four holes on the 16 mm pattern line up in CAD. Select wheel screws for the actual thread engagement and clearance behind the hub. Check tyre compression and runout on the assembled drivetrain.

## Choose a motor

We recommend Pololu 37D **24 V brushed DC motors with quadrature encoders**. All four use a 6 mm D-shaft. The 50:1 favours speed, while the 100:1 and 131:1 give front-wheel 2WD more torque at low speed. The 70:1 balances speed and pulling force for 4WD.

| Ratio | Pololu encoder model | No-load speed | 2WD payload | 4WD payload | 2WD current at 10 kg | 4WD current at 10 kg | USD per motor |
|---|---|---:|---:|---:|---:|---:|---:|
| 50:1 | [#4693](https://www.pololu.com/product/4693) | 1.01 m/s | 4.5 kg | 13.3 kg | 0.62 A | 0.37 A | $60.95 |
| 70:1 | [#4694](https://www.pololu.com/product/4694) | 0.70 m/s | 7.7 kg | 19.6 kg | 0.49 A | 0.30 A | $60.95 |
| 100:1 | [#4695](https://www.pololu.com/product/4695) | 0.50 m/s | 10.8 kg | 26.0 kg | 0.41 A | 0.26 A | $60.95 |
| 131:1 | [#4696](https://www.pololu.com/product/4696) | 0.40 m/s | 13.1 kg | 30.5 kg | 0.35 A | 0.23 A | $60.95 |

Speed is calculated from no-load RPM on the 96 mm Hogbacks. Payload and current estimates use a steady, straight 5° climb. Current is per motor at a common 10 kg payload for comparison. The payload calculation uses half the estimated available torque as a reserve for starts and other loads. The 50:1 and 70:1 fall below the 10 kg target in 2WD with that reserve. See the calculation notes for the assumptions and hardware limits. [Calculation and assumptions](masses.md#24-v-hardware-estimates)

Pololu lists 0.10 A no-load and 3 A extrapolated stall current per motor at 24 V for all four ratios. At Pololu’s single-unit price, motors total **$121.90 for 2WD** or **$243.80 for 4WD**, before shipping and tax. Drivers and hardware are separate.

The CAD and simulator reference is the 12 V Pololu #4753. The simulation uses one reference motor model for all `37d` configurations. The STEP library includes `37d-gearmotor-50-70-encoder.step`. [Pololu reference model and STEP files](https://www.pololu.com/product/4753/resources)

## Cut and print the chassis parts

| Part | Quantity | Build notes |
|---|---:|---|
| ORP deck, upper frame and crossbar | 1 each | Natural aluminium |
| Lower rail | 2 | 20 × 20 mm aluminium extrusion, 320 mm long |
| Pillar | 4 | 20 × 20 mm aluminium extrusion, 43.79 mm long |
| Motor face shim | 2 for 2WD, 4 for 4WD | 0.5 mm aluminium, one per bracket |
| Front fascia | 1 | Print the blank or Luxonis version |
| Rear fascia | 1 | Print the version for your drive layout |
| Corner bumper | 4 | Graphite TPU, 36 mm high and centred on the upper extrusion |
| Caster carrier | 2 for 2WD | Rigid printed carrier below each rear bumper |
| LiDAR mount | 1 with LiDAR | Printed mount for the deck |

### Fascia, bumper and caster fasteners

| Joint | Fastener | 2WD | 4WD |
|---|---|---:|---:|
| Fascia to lower rail | M5 × 8 socket-head screw and slot nut | 4 | 4 |
| Bumper to upper rail | M5 × 10 socket-head screw and slot nut | 4 | 4 |
| Fascia face to upper crossmember | M5 × 8 socket-head screw and slot nut | 4 | 4 |
| Bumper face to side rail end | M5 × 12 socket-head screw and M5 × 0.8 wire thread insert | 4 | 4 |
| Caster carrier to upper frame | M5 × 35 socket-head screw and slot nut | 4 | 0 |

The fascia projects 8 mm past the upper crossmember and has an 8.5 mm mounting lip. Fit the lip screws from below through the access holes. The face screws enter the respective upper crossmember slots. The front plates and 4WD rear fascia have 212 mm between face screw centres. The narrower 2WD rear fascia has 180 mm between centres.

Each bumper has a side screw and an end-facing screw. The end screw uses a 1D wire thread insert in the end bore of the side rail. Prepare the extrusion with the drill and STI tap specified by the chosen insert kit. CAD represents the installed insert as a smooth sleeve. [Böllhoff insert catalogue](https://www.visseriefixations.fr/media/emails/catalogues-pdf/fixnvis/Bollhoff/HELICOIL-plus.pdf#page=18)

On 2WD, fit the caster carriers before inserting the caster stems. The carrier bosses pass through the TPU to seat against the frame.

Both rear fascias have three rows of eight **Ø3.5 mm through-holes on 20 mm centres**. The columns line up with the deck at ±10, ±30, ±50 and ±70 mm across the chassis. The top row sits on the upper extrusion centreline and takes M3 slot nuts. The lower rows sit 20 and 40 mm below it and are accessible from behind the fascia. Choose screw length for the fascia and accessory thickness. [ORP hole pattern](https://openroboticplatform.com/designrules)

The CAD uses a nominal M5 nut envelope for the measured extrusion slot. Check the actual nut width, depth and insertion method against your extrusion before ordering. Screw lengths are measured under the head. [M5 socket-head dimensions](https://media.distrelec.com/Web/Downloads/_t/ds/1003763_eng_tds.pdf#page=1)

Allow separately for wheel screws, frame hardware and the fasteners for your caster and sensor mounts. Use the CAD for cut lengths and fit. [Chassis dimensions and mass notes](masses.md#pololu-37d)

## Add perception and electronics

| Part | Quantity | Build notes |
|---|---:|---|
| [SLAMTEC RPLIDAR C1](https://www.slamtec.com/en/c1/spec) | 1 for LiDAR | Reference sensor · [Supplier](https://www.waveshare.com/rplidar-c1.htm) · [SLAMTEC downloads](https://www.slamtec.com/en/support) |
| [Luxonis OAK-D Lite](https://shop.luxonis.com/products/oak-d-lite-1) | 0 or 1 | Camera candidate. Verify aperture alignment and cable clearance before ordering. |
| Brushed motor driver | 2 channels for 2WD, 4 for 4WD | Select for the motor supply voltage and peak current |
| Computer and encoder inputs | Per build | Allow one quadrature input per drive motor |
| Battery, protection and power conversion | Per build | The design uses 6S as a planning reference. Check full-charge voltage against the driver and regulate the motor supply as required. |
| Wiring and connectors | Per build | Include motor, encoder, sensor and power connections |

## Reference CAD

- Pololu 37D reference motor and bracket models. [Motor model library](https://www.pololu.com/product/4753/resources) · [Motor STEP ZIP](https://www.pololu.com/file/0J1868/37d-gearmotor-3d-models.zip) · [Bracket STEP](https://www.pololu.com/file/0J1135/pololu-stamped-aluminum-l-bracket-for-37d-mm-metal-gearmotors.step)
- RPLIDAR C1 housing model. [SLAMTEC STEP download](https://download-en.slamtec.com/api/download/rplidar-c1-model-3d-stp/1?lang=netural)

<details>
<summary>Earlier Rhino wheel references</summary>

The 96 × 32 mm Rhino uses a wider 30A tyre and moves the wheel centre 4 mm outward per side on the same hub. [Rhino 3614-0014-0096](https://www.gobilda.com/3614-series-rhino-wheel-14mm-bore-96mm-diameter-30a-durometer/) · [STEP ZIP](https://www.gobilda.com/content/step_files/3614-0014-0096.zip)

The 120 × 32 mm Rhino uses a 70A tyre and requires more frame clearance at the current axle position. Both Rhino links specify the 14 mm centring bore. [Rhino 3601-0014-0120](https://www.gobilda.com/3601-series-rhino-wheel-14mm-bore-120mm-diameter/) · [ServoCity](https://www.servocity.com/3601-series-rhino-wheel-14mm-bore-120mm-diameter/) · [STEP ZIP](https://www.gobilda.com/content/step_files/3601-0014-0120.zip)

</details>
