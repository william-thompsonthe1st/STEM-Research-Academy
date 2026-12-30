# Final 3T Sahur

![Drivetrain and three views of the carrier](Assembly%20overview.png)

| Model | STEP | DWG | Parts list | Preview |
|---|---|---|---|---|
| Drivetrain Iteration 4 | [Assembly](Assemblies/Drivetrain%20Iteration%204.step) | [Drawing](Drawings/Drivetrain%20Iteration%204.dwg) | [33 units](BOM/Drivetrain%20Iteration%204.csv) | [PNG](Previews/Drivetrain%20Iteration%204.png) |
| Final 3T Sahur | [Assembly](Assemblies/Final%203T%20Sahur.step) | [Drawing](Drawings/Final%203T%20Sahur.dwg) | [74 units](BOM/Final%203T%20Sahur.csv) | [PNG](Previews/Final%203T%20Sahur.png) |
| Final 3T Sahur – poster configuration | [Assembly](Assemblies/Final%203T%20Sahur%20-%20Poster%20configuration.step) | [Drawing](Drawings/Final%203T%20Sahur%20-%20Poster%20configuration.dwg) | [42 units](BOM/Final%203T%20Sahur%20-%20Poster%20configuration.csv) | [PNG](Previews/Final%203T%20Sahur%20-%20Poster%20configuration.png) |

## Design record

The sources are the Onshape assemblies `chassis:1 (2)` and `chassis:1 (1)` from `3d and extrusion.step - Copy`, and the [research poster archive](../../README.md#research-poster-archive--cuny-stem-research-academy-2026). All changes are in the exported models. Both carrier configurations are reconstructions. The archive describes the build and its size but does not establish the precise final placement of every part.

- **Drivetrain Iteration 4** uses the Onshape crossrails, four wheel housings, joint plates and direct shaft drives. There is no bellypan on this standalone drivetrain. Opposing diagonal stations reuse matched wheel, hub and motor assemblies, rotated 180° about vertical. This retains two roller directions and eliminates small differences in the imported placement and detail. Cosmetic lettering and open surface entities were excluded. The poster lists 435 RPM Yellowjackets. The source CAD identifies the motors as 5203-2402-0005. Confirm the installed ratio and speed before procurement.
- **Final 3T Sahur** restores the four rail joints, seats the bellypan against the frame, levels the deck on two additional rails and seats the original 300 mm posts on the deck. The electronics panel was trimmed and drilled. A window panel replaces the detached wall. The roof has four additional holes on the C270 base pattern. The earlier [C270 gimbal](../README.md) replaces the loose shell and unresolved camera parts.
- **Poster configuration** uses the same running gear and deck. The [poster](../../README.md#research-poster-archive--cuny-stem-research-academy-2026) gives 18 × 17.5 × 7.5 in, or 457.2 × 444.5 × 190.5 mm. The Onshape posts alone exceed that height. A separate 55 mm post and vented cover layout represents that nominal envelope. It omits the camera tower, tall panels and ramp doors. It is a dimensional concept. No as-built photograph was used to establish its details.

## Ramp check

![Both ramps deployed](Previews/Final%203T%20Sahur%20-%20Ramps%20deployed.png)

Both source ramp panels are now upright at the opposite deck edges. Each has two 38 mm hinge sets with new pins. Extending the fixed leaves by 10 mm puts the pivots outside the frame while retaining the hole rows. The axes run parallel to Y at X = −129.809 and 336.491 mm, Z = 115.350 mm. The stored pose is closed.

The CAD check sampled the closed position and 45°, 90°, 110°, 130° and 133.84° outward from vertical. The door and moving hinge sample cleared the deck, fixed leaf and adjacent upper rail at those positions. With the roller minimum at approximately Z = −20.98 mm, both door tips reach the nominal ground plane near 133.84°. That gives about 44° of slope. Test the threshold gap, traction, breakover, hinge loading and retention under load before using these ramps. The check does not certify continuous motion. No door actuators are included in these two Onshape chassis sources.

## Reading the package

- [Parts.csv](Parts.csv) maps each assembly item to a STEP and its retained drawing. File paths in the CSV files are relative to this folder. Shared C270 parts point into the parent CAD library. Each item balloon denotes a BOM group. Each BOM row gives an individual part and installed quantity. Motors, hubs and wheels are counted as purchased assemblies, with their internal solids retained inside their STEP files.
- The STEP assemblies contain 701, 742 and 710 solid occurrences respectively. The export checks compared the occurrence tree with the part index. The drawings use mm, native dimensions and projected linework. Internal details of purchased hardware, particularly threads and splines, are simplified in the projections. Use the STEP geometry for interfaces.
- These are static mechanical reference assemblies. Live mates, electronics, wiring, batteries, scout payloads, general mounting hardware and some internal gimbal hardware are outside the modeled scope. Hole fits, fastener access, structural strength, drive performance and camera operation need physical verification. The sheets are reference drawings without manufacturing tolerances.
