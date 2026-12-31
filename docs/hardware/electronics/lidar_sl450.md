# LiDAR: Orbbec Pulsar SL450

Power, wires, LED and network of the car's LiDAR. Source: [Orbbec datasheet V1.2](https://new-orbbec3d-s3.s3.amazonaws.com/wp-content/uploads/2025/03/11032220/Orbbec-Pulsar-Series-SL450-Datasheet-V1.2.pdf), unless noted. Why this LiDAR: `TDD_F1tenth`, Hardware Selection. Its driver: [Docker, car bringup](../../software/docker.md#car-bringup-jet).

State on 24 December 2026: powered on the bench from a 12 V DC, 1.5 A adapter, connected to the Jetson at `192.168.213.100`, scanning at 40 Hz.

## Power

- Input 9–28 V DC, less than 5 W: about 0.4 A at 12 V. Orbbec recommends 24 V, 1 A for the first start.
- It has no USB, and the Jetson cannot power it. On the car it takes 12 V from the [powerboard](powerboard.md), screw terminal J5 or J6.
- **Red and black swapped can destroy it:** no source mentions a protection inside. Every new 12 V source is measured at its connector, with the LiDAR unplugged, before the first use: red probe on `+`, it must read a positive 9–28 V.
- Our LiDAR cable and 12 V adapter have **XT60** connectors. XT60 also fits battery and charger leads: label the adapter's plug, and never plug the LiDAR into the LiPo charger.
- Never plug it straight into a battery without a fuse.

## Wires

One Ethernet cable (RJ45 female, 0.58 m, fixed to the housing) and one 4-core cable, sold with an FHG connector that can be cut off:

| Wire | Signal | Use |
|---|---|---|
| Red | Power +, 9–28 V DC | XT60 `+` |
| Black | Ground | XT60 `−` |
| Blue | GPS_PPS, input, 3.3 V TTL | Not used: syncs the LiDAR's clock to an external pulse, once per second |
| White | Sync, output, open-drain | Not used: one pulse each time the scan passes the zero angle |

Insulate blue and white separately: touching 12 V can damage the LiDAR. Leave them long, to use them later if timing limits the localization.

## LED

| LED | Meaning |
|---|---|
| White, steady | Working normally |
| White, slow blink (1 s cycle) | Standby, the motor is not turning |
| White and pink, alternating (1 s cycle) | Warning, the data is still reliable |
| Red, very slow blink (2 s cycle) | No network link: expected until Ethernet is plugged in |
| Red, slow blink (1 s cycle) | Error, the data is not reliable |
| Red, fast blink (0.1 s cycle) | FPGA fault, the LiDAR restarts by itself after 30 s |
| Off | Power supply problem |

## Network

| | Address |
|---|---|
| Our LiDAR | `192.168.213.100`, mask `255.255.255.0`, UDP port 2228 |
| The Jetson's Ethernet port, which it takes | `192.168.213.10/24` |
| A new LiDAR, from the factory | `192.168.1.100`, same mask and port |

- **A new LiDAR, or a new Jetson:** connect and power the LiDAR, wait 30 seconds, then `make lidar` on the [Jetson](../../software/jetson.md#the-lidars-address). It sets both sides.
- **Why not the factory address:** many Wi-Fi networks use `192.168.1.x` too. On one of them the Jetson sends the replies meant for the Wi-Fi to the LiDAR's cable, and SSH over Wi-Fi hangs.
- **What can still clash:** a Wi-Fi on exactly `192.168.213.x`. Routers rarely use it, but some Android hotspots pick a random `192.168.x.x`: restart the hotspot. SSH over USB-C works in any case.
- **Only `192.168.x.x` works:** our LiDAR (firmware V2.2.4.5) refused `198.18.x.x`, `10.x.x.x` and `172.30.x.x` with response `01 01`, although Orbbec's protocol document lists no such limit. Orbbec [says](https://github.com/orbbec/OrbbecSDK_v2/pull/152) that changing the address "still has some limitations on the hardware side".
- It ignores every command until it gets "connect" (register `0x0109`), and a new address counts only after a save and a reboot. [`lidar_ip.py`](../../../scripts/jetson/home/jetson/lidar_ip.py) does all of this.

## Scan

Measured on the bench on 24 December 2026, with `orbbec_camera` 2.10.7 and firmware V2.2.4.5. The driver's own names are `/lidar/scan/points` and `lidar_lidar_frame`; on the car they are `/scan` and `laser`. [How to start it](../../software/docker.md#orbbec-lidar-and-camera).

| | Value |
|---|---|
| Rate | 40 Hz |
| Beams | 1350, one every 0.2° |
| Angles | 45° to 315°, counter-clockwise seen from above. 0° is the cable, **180° is the front**, 270° is the left |
| Beam with no echo | **`0.0`**, not infinity |
| `range_min`, `range_max` | 0.05 m, 30 m |

- **Skip every range at or below `range_min`.** Otherwise a lost beam looks like an obstacle touching the car. Whether something closer than 5 cm also gives `0.0` is not checked.
- The car and the simulator both take the front's angle (`front_deg`) and the rate from [`car/lidar.yaml`](../../../ros2_ws/config/car/lidar.yaml); the car takes the address from there too. The simulator's `0.0` for no echo is `no_return_value` in [`sim/lidar/sl450.yaml`](../../../ros2_ws/config/sim/lidar/sl450.yaml).
- `time_increment` is 18.5 µs, but 72 kHz means 13.9 µs: the driver seems to spread the 270° over a whole turn. It matters only to code that corrects a scan for the car's motion.

## Mounting

- Bottom: two M3 holes (7 mm of thread) and two locating holes (6 mm). Side: two more M3 holes. A shock-absorbing base is supplied.
- The bracket is decided, not drawn yet: [wiring and power, P13](wiring_issues.md#p13-base-and-brackets-decided-not-drawn-yet).
