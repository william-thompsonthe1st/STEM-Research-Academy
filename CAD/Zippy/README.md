# Zippy prototypes

![Zippy overview](Assembly%20overview.png)

| Iteration | STEP | Reference drawing | BOM |
|---|---|---|---|
| 1 | [Chassis Final V2](Parts/Zippy%20Prototype%20Iteration%201.step) | [A01](Drawings/Zippy%20Prototype%20Iteration%201.dwg) | [CSV](BOM/Zippy%20Prototype%20Iteration%201.csv) |
| 2 | [Chassis Alt Final](Parts/Zippy%20Prototype%20Iteration%202.step) | [A02](Drawings/Zippy%20Prototype%20Iteration%202.dwg) | [CSV](BOM/Zippy%20Prototype%20Iteration%202.csv) |
| 3 | [Servo cam](Assemblies/Zippy%20Prototype%20Iteration%203.step) | [A03](Drawings/Zippy%20Prototype%20Iteration%203.dwg) | [CSV](BOM/Zippy%20Prototype%20Iteration%203.csv) |
| 4 | [Lead screw](Assemblies/Zippy%20Prototype%20Iteration%204.step) | [A04](Drawings/Zippy%20Prototype%20Iteration%204.dwg) | [CSV](BOM/Zippy%20Prototype%20Iteration%204.csv) |

The first two source Part Studios each contain a single chassis solid. The third and fourth iterations are assemblies based on the Alt Final housing with mounting holes, rod clearance and a relief for the impact shoe. Components shared by both jump systems use one [part file and one drawing](Parts.csv). The two jump configurations contain 29 and 26 solid occurrences respectively. The isometric drawing views omit the chassis to expose the internal components.

## Motion

The original Jump tab used a 50.8 mm disc, a 101.6 mm pivot spacing and a two-post trigger. Assembly 1 showed a failed fastened mate. The new guided arm uses two 5 mm rods spaced 42 mm apart and one treaded foot. A transverse lock pin carries the spring load independently of either drive. Both STEP assemblies show the latched pose with the drive parked. Recreate the moving constraints in CAD using the axes below.

1. Constrain the arm to translate along Z. Relative to the exported pose, full extension is -13.2 mm and peak lift is +0.3 mm. Compression spring length ranges from 28.5 to 15.0 mm. Each reference spring has 8 turns of 1.04 mm wire on an 8.8 mm mean diameter. Free length, material and rate are unconfirmed.
2. For A03, turn the servo about Y at X 0 and Z -9.5 mm. A 32 mm disc carries a roller at 13.5 mm radius. The roller reaches the released arm at 90 degrees from bottom, peaks at 180 degrees and returns to bottom after the latch takes the load. Use a position-controlled full-turn drive. See [ideal follower travel](Travel.csv).
3. For A04, couple the spindle to the guided nut. At an assumed 1 mm lead, 15.3 turns lift the fork to the same transfer point. The thread is represented by cylindrical mating envelopes. Reverse to park the fork, leaving 1.8 mm below the lowest arm position.
4. At peak lift extend the lock pin under the crosshead. Confirm engagement before parking the drive. For release, retract the pin 5.6 mm along +X after confirming the drive is clear. Keep it retracted until the next transfer.

## Verification limits

The STEP files were checked in CAD. Rigid-part intersection checks covered the latched, peak-lift and extended poses. Spring deflection is represented by travel limits. No dynamic simulation or physical jump test was performed. Motor and solenoid bodies are packaging envelopes. Final torque, lock withdrawal force under load, mounting and retention details, spring selection, actual wheel-to-ground clearance and impact strength remain to be verified. The source STEP assembly did not include the mesh wheels, electronics or the full rolling robot. The sheets provide reference dimensions and projected views for review. They do not specify production fits or tolerances.
