# LiDAR: Orbbec Pulsar SL450

Power, wires, LED and network of the car's LiDAR. Source: [Orbbec datasheet V1.2](https://new-orbbec3d-s3.s3.amazonaws.com/wp-content/uploads/2025/03/11032220/Orbbec-Pulsar-Series-SL450-Datasheet-V1.2.pdf), unless noted. Why this LiDAR: `TDD_F1tenth`, Hardware Selection. Its driver: [Docker, car bringup](../../docs/software/docker.md#car-bringup-jet).

State on 24 December 2026: powered on the bench from a 12 V DC, 1.5 A adapter. Not connected to the Jetson yet.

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

- Factory address `192.168.1.100`, mask `255.255.255.0`, UDP port 2228.
- It takes the Jetson's only Ethernet port. The Jetson needs a fixed address in the same network, for example `192.168.1.10/24`. A Wi-Fi network that also uses `192.168.1.x` clashes with it.

## Mounting

- Bottom: two M3 holes (7 mm of thread) and two locating holes (6 mm). Side: two more M3 holes. A shock-absorbing base is supplied.
- The bracket is still to design: [wiring and power, P13](wiring_issues.md#p13-platform-deck-and-mounts-are-not-in-the-bom).
