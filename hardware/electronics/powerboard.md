# Powerboard: Ambimat AE170 V02.04

Inputs, outputs and limits of the board that feeds the Jetson and the LiDAR on the car. It does not feed the VESC, which takes the battery directly. Not powered yet: the revision printed on our PCB is still to check.

Sources: Ambimat's [specifications](https://roboracer.ambimat.com/specifications.html), [user manual](https://roboracer.ambimat.com/files/roboracer-board.pdf), [wiring guide](https://roboracer.ambimat.com/files/roboracer-pdu-wiring-connection-guide.pdf) and [design files](https://roboracer.ambimat.com/files/roboracer-board.zip) (PCB BOM and schematic).

## Outputs

The limits are totals for a rail, not per output:

| Rail | Outputs | Max current | Feeds |
|---|---|---|---|
| 19 V | J7, DC jack | 4 A in the manual, 3 A on the specifications page: design for 3 A | Jetson |
| 12 V | J5, J6 (3.5 mm screw terminals); J1, J2 (Hokuyo JST headers, they do not fit the SL450) | 2 A | [LiDAR](lidar_sl450.md), on J5 or J6 |
| 5 V | J3, J4 (3.5 mm screw terminals) | 1 A | Nothing yet |

**Jetson, from J7:** use the BOM's 5.5×2.5 mm male-to-male DC cable (row "Barrel Jack to Pigtail", renamed). It carries at most 2 A: enough for the Jetson (about 1.3 A at 25 W), not for the battery, and not to be cut into a pigtail. Before connecting the Jetson, measure J7: it must read 19 V, centre positive.

## Battery input

| Part | What it is |
|---|---|
| J10 | DC jack, 5.5×2.5 mm plug, centre positive, 5 A. The one we use. The schematic's "5.0mm OD" is a label error |
| J9 | JST-XH header, the size of a 3S balance plug. 3 A at most, too little for our load |
| SW1 | Selects the input: **VJACK** for J10 |
| SW2 | Power on / off |
| J8 | Repeats J9's four pins. Carries nothing with the battery on J10 |

- **No fuse and no safe battery cut-off:** it runs down to about 7.6 V (calculated from the schematic), which ruins a 3S pack. Both are still open: [wiring and power](wiring_issues.md), P05 and P06.
- The battery cable is P04 there.
