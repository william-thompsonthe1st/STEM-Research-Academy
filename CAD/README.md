# 3TSAHUR mechanical assemblies

## Carrier and scout models

- [Final 3T Sahur and Drivetrain Iteration 4](3T%20Sahur/README.md) includes the repaired carrier, a separate low configuration based on the poster and the matching drivetrain.
- [Zippy Prototype Iterations 1–4](Zippy/README.md) includes two chassis designs and two jump mechanisms.

## Earlier iterations

![Three drivetrain configurations, three prototypes and the C270 gimbal](Assembly%20overview.png)

Open a STEP assembly to inspect the complete model. Each file includes the component solids and their positions. The [visual component index](Component%20index.png) shows each part. The [part index](Parts.csv) connects the P numbers on component drawings to standalone STEP files and shows usage across sheets A01 through A06.

| Sheet | Assembly | Drawing | Parts list | Image | Components |
|---|---|---|---|---|---:|
| A01 | [Drivetrain Iteration 1](Assemblies/Drivetrain%20Iteration%201.step) | [DWG](Drawings/Drivetrain%20Iteration%201.dwg) | [CSV](BOM/Drivetrain%20Iteration%201.csv) | [PNG](Previews/Drivetrain%20Iteration%201.png) | 91 |
| A02 | [Drivetrain Iteration 2](Assemblies/Drivetrain%20Iteration%202.step) | [DWG](Drawings/Drivetrain%20Iteration%202.dwg) | [CSV](BOM/Drivetrain%20Iteration%202.csv) | [PNG](Previews/Drivetrain%20Iteration%202.png) | 90 |
| A03 | [Drivetrain Iteration 3](Assemblies/Drivetrain%20Iteration%203.step) | [DWG](Drawings/Drivetrain%20Iteration%203.dwg) | [CSV](BOM/Drivetrain%20Iteration%203.csv) | [PNG](Previews/Drivetrain%20Iteration%203.png) | 90 |
| A04 | [Prototype Iteration 1](Assemblies/Prototype%20Iteration%201.step) | [DWG](Drawings/Prototype%20Iteration%201.dwg) | [CSV](BOM/Prototype%20Iteration%201.csv) | [PNG](Previews/Prototype%20Iteration%201.png) | 174 |
| A05 | [Prototype Iteration 2](Assemblies/Prototype%20Iteration%202.step) | [DWG](Drawings/Prototype%20Iteration%202.dwg) | [CSV](BOM/Prototype%20Iteration%202.csv) | [PNG](Previews/Prototype%20Iteration%202.png) | 226 |
| A06 | [Gimbal Iteration 1](Assemblies/Gimbal%20Iteration%201.step) | [DWG](Drawings/Gimbal%20Iteration%201.dwg) | [CSV](BOM/Gimbal%20Iteration%201.csv) | [PNG](Previews/Gimbal%20Iteration%201.png) | 16 |
| A07 | [Prototype Iteration 3](Assemblies/Prototype%20Iteration%203.step) | [DWG](Drawings/Prototype%20Iteration%203.dwg) | [CSV](BOM/Prototype%20Iteration%203.csv) | [PNG](Previews/Prototype%20Iteration%203.png) | 148 |

## Configuration notes

- **Prototype Iteration 3 (A07)** preserves the earlier 3T Sahur carrier with two servo winches, cable runs and telescoping arms. Its STEP contains the components listed in its own BOM. The final carrier on main uses a pair of rigid links on each side.

- **Drivetrain Iteration 1** carries four 72-tooth, 5 mm pitch Wilson belt loops on 16T and 24T pulleys. The revised mounts put their axes 129.844 mm apart. Both prototypes use this drivetrain.
- **Drivetrain Iteration 2** uses Wilson DT with the inside walls cut down to the 80 mm height of the outside rails. It includes the four installed wheels. The off-frame wheel was omitted.
- **Drivetrain Iteration 3** uses Kaitlin’s frame. The four wheel groups sit inside the outer rails, with each lavender 24T pulley aligned to its 16T motor pulley. See the [underside view](Previews/Drivetrain%20Iteration%203%20-%20underside.png). Check roller handedness before ordering. Iterations 2 and 3 omit belts.
- **Prototype Iteration 1** shows the ramp lowered with a geared motor and cross shaft.
- **Prototype Iteration 2** shows the ramp raised with twin internal goBILDA 2000-0025-0002 servos, 25-tooth spline sockets and 20T to 32T gearing. Item 5 identifies the internal servos on the drawing.
- **Gimbal Iteration 1** includes the C270 camera inside the split carrier, the original base, and separate pitch and yaw stages.

## Reading the drawings

The DWG files use millimetres and third-angle orthographic views. The isometric view is for orientation. Use Zoom Extents to display the whole sheet in model space. Numbered balloons refer to groups in the assembly BOM. The quantity column counts individual component occurrences, including the pieces inside each modeled unit. The CSV expands each group into individual parts. For example, the two servo units in A05 contain 18 component occurrences.

87 unique [part drawings](Drawings/Parts/) cover 124 STEP files. Parts with matching geometry share one drawing, even when mounted in different orientations. The Drawing ID column in each CSV points to the retained sheet. Each [part drawing](Drawings/Parts/) has a P-number balloon and lists the parent assemblies. Iteration numbers distinguish model exports. Repeated commercial components may share a specification across iterations. A source solid used under several assembly names has one standalone file and the CSV records those names.

## Scope and checks

These are reference drawings with overall dimensions, selected center spacings and cylindrical feature sizes. The projected linework comes from tessellated solids. Rounded envelopes can vary slightly with tessellation. Use the [STEP geometry](Parts/) to check exact fits and confirm tolerances, material, hardware, cable clearance and assembly order before fabrication. The CSV counts modeled solids and does not serve as a purchasing list.

STEP preserves the installed poses. Recreate motion mates in the target CAD system. Bench testing, load testing and final belt tension checks remain open.

The component geometry comes from the project CAD exports, including goBILDA hardware and the Logitech C270 model. Manufacturer names identify components. No separate redistribution license for third-party geometry was supplied with the exports.
