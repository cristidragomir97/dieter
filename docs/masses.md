# dieter mass ledger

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

|Waveshare hub assembly|Each|Aluminium + two motors|Aluminium + four motors|
|---|---:|---:|---:|
|[DDSM210](https://www.waveshare.com/wiki/DDSM210)|260 g|2.527 kg|3.047 kg|
|[DDSM315](https://www.waveshare.com/wiki/DDSM315)|349 ± 5 g|2.705 kg|3.403 kg|
|[DDSM115](https://www.waveshare.com/wiki/DDSM115)|765 ± 15 g|3.537 kg|5.067 kg|

These are nominal supplier weights and material calculations. The models lump the full hub assembly into each wheel as a uniform cylinder about the axle. Stationary motor mass and rotor inertia are not resolved. The 210 CAD tyre diameter is about 72 mm versus 74.5 mm in the catalogue. Control uses the CAD contact radius until rolling circumference is measured.

## Provisional simulation inputs

These mass allowances in grams are replaceable in the Xacro. They have not been weighed. Box inertias use simplified envelopes. The equipment surrogate represents the battery, electronics and miscellaneous hardware, without a separate battery mesh.

|Component|g|
|---|---:|
|Equipment|1250|
|Fixed rear fascia, front bumpers and LiDAR bracket combined|180|
|LiDAR|110|
|Camera plate and camera|140 + 90|
|Blank plate instead|150|
|Each drive bracket|30|
|2WD caster supports combined|140|
|Each caster fork and wheel|35 + 50|
|4WD rear bumpers combined|40|

For the 115 2WD Luxonis build these allowances add 2.140 kg to 3.537 kg for a simulated mass of 5.677 kg. This is not a measured tare or payload rating. Use scales and axle loads to update the inertial model before using it for performance estimates.
