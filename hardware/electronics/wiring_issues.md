# Wiring and power: open problems, differences from RoboRacer, what to buy

Status: 21 December 2026. Written before the first test at home, then checked claim by claim against the sources on the same day, and again on 22 December 2026 against NVIDIA's carrier specification, the powerboard schematic and the VESC firmware. P08, P09 and P10 were updated that evening, after the Jetson was flashed. The BOM checked is `hardware/bom/master_bom.xlsx` as of 21 December; the team's copy `BOM Rally Orin Nano 12-11-2026[34].xlsx` (18 Dec) has the same rows and links.

## How to read this document

- **RoboRacer procedure** = the official build guide: [Putting it all together](https://f1tenth.readthedocs.io/en/main/getting_started/build_car/all_together.html), [Upper Level Chassis](https://f1tenth.readthedocs.io/en/main/getting_started/build_car/upper_level_chassis.html), [Autonomy Elements](https://f1tenth.readthedocs.io/en/main/getting_started/build_car/autonomy_elements.html). There is no `roboracer.ai/build` page (404). The guide is written for a **Traxxas Slash 4x4 + Jetson (Xavier) NX + Hokuyo LiDAR**. We have a **Traxxas Rally VXL + Jetson Orin Nano Super (Yahboom kit) + Orbbec SL450**: almost every difference comes from there.
- **Powerboard**: Ambimat's documents for the AE170 V02.04 board: [specifications](https://roboracer.ambimat.com/specifications.html), [resources](https://roboracer.ambimat.com/resource.html), the [user manual](https://roboracer.ambimat.com/files/roboracer-board.pdf), the [wiring guide](https://roboracer.ambimat.com/files/roboracer-pdu-wiring-connection-guide.pdf), and the [design files](https://roboracer.ambimat.com/files/roboracer-board.zip) (PCB BOM and schematic `AE170_PDU_02.04.pdf`, rev 02.04 of 26-03-2024).
- Each problem has a scope label:
  - **[TEST]** = needed only for the test at home (Jetson + SL450 + Gemini + pad, no car).
  - **[CAR]** = needed only for the final car (powerboard, VESC, battery, motor).
  - **[BOTH]** = applies to both.
- Each fact has one of these labels: **(verified)** read in the source named next to it, **(to verify)** inferred or not confirmed.

## Summary

| # | Problem | Scope | Severity |
|---|---|---|---|
| P01 | SL450 power supply | BOTH | High: the test does not start without it |
| P02 | Jetson power: 19 V, not 12 V | BOTH | Settled (22 Dec) |
| P03 | The "Barrel Jack to Pigtail" cable is a 2 A male-to-male cable | CAR | Settled (22 Dec) |
| P04 | Battery → powerboard and battery → VESC: no lead in the BOM | CAR | High |
| P05 | No fuse on the battery or on the powerboard | CAR | High (safety) |
| P06 | LiPo voltage alarm and VESC cut-off | CAR | Medium: the alarm is required |
| P07 | The charger has no EC5 lead | CAR | Medium |
| P08 | Video output: DisplayPort only; the dummy plug is not enough | CAR debugging | Low: the install was done without a screen (22 Dec) |
| P09 | Wi-Fi and antennas: the Superbat antennas do not fit | BOTH | Medium |
| P10 | Flashing JetPack 7.2.1 on the Yahboom kit | BOTH | Settled (22 Dec) |
| P11 | The Jetson is a Yahboom kit, not NVIDIA's; PoE on the LiDAR port | BOTH | Settled (22 Dec) |
| P12 | USB cables, camera and gamepad | TEST | Closed by the team (21 Dec) |
| P13 | Platform deck and mounts are not in the BOM | CAR | High |
| P14 | Repo documentation to fix | BOTH | Low (fixed with this document) |
| P15 | Battery fit and retention | CAR | Medium |

---

## P01. SL450 power supply

**In general.** Always applies, on the bench and on the car: the SL450 has its own 9–28 V cable and no powerboard or Jetson port powers it as is. Only the source changes (a 12 V supply on the bench, a 12 V screw terminal of the powerboard on the car).

**Difference from RoboRacer.** The build page powers a Hokuyo from the powerboard: brown (+) and blue (GND) go into one of the 12 V terminal blocks, with the warning "DO NOT MIX THESE UP OTHERWISE YOU WILL FRY YOUR VERY EXPENSIVE LIDAR" (**verified**, build page). The guide's own LiDAR is the Hokuyo UTM-30LX (chassis page); the build page also covers the UST-10LX ("If you are using a 10LX…"). The powerboard has two dedicated Hokuyo headers, both 12 V: **J2**, 6-pin JST-SH (BM06B-SRSS-TB), for the 10LX, and **J1**, 4-pin JST-PH, for the 30LX (**verified**, schematic and PCB BOM). The SL450 has its own cable instead (**verified**, [Orbbec datasheet V1.2](https://new-orbbec3d-s3.s3.amazonaws.com/wp-content/uploads/2025/03/11032220/Orbbec-Pulsar-Series-SL450-Datasheet-V1.2.pdf), table 3-2-2 and the specification table):
- 4-core cable: red = power +, DC 9–28 V; black = GND; blue = GPS_PPS (input, 3.3 V TTL); white = Sync (output, open-drain);
- operating voltage **24 V (9–28 V DC)**; power typical < 3 W, max < 5 W; "For first-time commissioning, a 24V/1A power supply is recommended";
- the cable ends in an FHG connector, or in bare wires (which one ours has: **to verify** on the part);
- Ethernet is an RJ45 female connector on a 0.58 m cable fixed to the housing; there is no USB.

**Why it is a problem.**
- J1 and J2 are Hokuyo connectors and do not fit the SL450.
- The Jetson **cannot** power the LiDAR: the SL450 has no USB.
- The BOM has no mating FHG connector and no bench supply.
- Swapping red and black, or touching blue or white to 12 V, risks the LiDAR (535.69 € in the BOM, "LOW STOCK").
- On the bench, without the powerboard, the LiDAR has nothing to draw power from.

**Scope.** [BOTH]. The bench needs a supply. The car needs a 12 V screw terminal of the powerboard.

**How to fix it.**
1. Cut off the FHG connector and strip red and black. Insulate blue and white separately (heat-shrink or tape): they are not connected.
2. Protect the LiDAR's own cable against a swap, once, with nothing powered:
   - Solder a **1N5822 Schottky diode** (3 A, 40 V) in series in the **red** wire, stripe (cathode) **towards the LiDAR**. With a reversed supply it blocks and the LiDAR stays off; fitted backwards, the LiDAR stays off too. It drops at most about 0.5 V.
   - After it, the **male** half of an **XT30**: `+` contact to the diode, `−` contact to black. Follow the marks on the XT30, not the colour of its leads. XT30 fits none of the battery and charger plugs (EC5, XT60, XT90).
   - Our sources mention no reverse-polarity protection inside the SL450 (**to verify** with Orbbec): treat it as having none.
3. Every 12 V source gets the **female** half of an XT30, so no live pins are exposed. With the LiDAR unplugged, check once that the multimeter reads a positive 9–28 V with the red probe on the `+` contact, then label the cable. The LiDAR is never connected with bare wires.
4. Bench: a bench supply or 12 V DC adapter, at least 1 A. The team has a 12 V DC, 1.5 A charger with a round plug: cut its cable, or use a female DC jack with screw terminals.
5. Car: the source cable goes into the 3.5 mm screw terminal **J5 or J6** (the 12 V screw terminals; J3 and J4 are the 5 V ones). The 12 V rail gives 2 A in total across all its outputs, J1 and J2 included; the LiDAR draws about 0.4 A at 12 V (5 W max).
6. Ethernet: the BOM's 3 m cable goes from the 0.58 m female pigtail to the Jetson. SL450 factory address 192.168.1.100, UDP port 2228 (**verified**, datasheet section 4.2 and communication protocol V1.0), subnet mask 255.255.255.0. On the Jetson a static address in `192.168.1.x/24`, for example `.10`.

**Fitted (24 Dec 2026).** Our LiDAR cable and 12 V adapter have **XT60** connectors, not XT30. XT60 also fits battery and charger leads: label the adapter's plug, and never plug the LiDAR into the LiPo charger.

**What the LED means** (datasheet V1.2, section 3.1):

| LED | Meaning |
|---|---|
| White, steady | Working normally |
| White, slow blink (1 s cycle) | Standby, the motor is not turning |
| White and pink, alternating (1 s cycle) | Warning, the data is still reliable |
| Red, very slow blink (2 s cycle) | No network link: expected until Ethernet is plugged in |
| Red, slow blink (1 s cycle) | Error, the data is not reliable |
| Red, fast blink (0.1 s cycle) | FPGA fault, the LiDAR restarts by itself after 30 s |
| Off | Power supply problem |

**To buy.** XT30 pairs with leads and 1N5822 diodes, both in `master_bom.xlsx`. (Keeping the FHG connector would need its mate: not needed.)

**To fetch from the lab.** Multimeter, soldering iron, heat-shrink, small screwdriver, wire stripper.

---

## P02. Jetson power: 19 V, not 12 V

**Settled.** The Jetson runs on 19 V: the kit's own supply on the bench, the powerboard's J7 on the car.

**Difference from RoboRacer.** The guide powers the Jetson NX with the "barrel jack to pig tail connector": "Connect one of the ends of the cable with GND on the powerboard, the other one with the 12V connector"; "the center pin is POWER" (**verified**, build page). Powerboard V02.04 has a **19 V DC output (J7)** for the Jetson Orin Nano (**verified**: manual; the schematic labels it "Jetson Orin Nano Devkit"). The manual gives the limits as totals across all outputs of a rail, not per output (**verified**):

| Rail | Outputs | Max current (total for the rail) |
|---|---|---|
| 19 V | J7, DC jack | 4 A in the manual, 3 A on the specifications page: design for 3 A |
| 12 V | J5, J6 (3.5 mm screw terminals); J1, J2 (Hokuyo JST headers) | 2 A |
| 5 V | J3, J4 (3.5 mm screw terminals) | 1 A |

**What the sources say.**
- NVIDIA's board takes **9–20 V** on a 5.5×2.5 mm jack, centre positive, 3.5 A max (**verified**, [carrier board specification](https://developer.nvidia.com/downloads/assets/embedded/secure/jetson/orin_nano/docs/jetson_orin_nano_devkit_carrier_board_specification_sp.pdf) (SP-11324-001 v1.3, section 3.8). Yahboom publishes no range for its own carrier, but says that it differs from NVIDIA's mainly by the power button (P11). Check the marking next to the jack.
- 12 V is therefore inside the range, but the powerboard's 12 V rail gives only 2 A and also feeds the LiDAR. J7 is the right output.
- J7 and J10 take a **5.5×2.5 mm** plug: the PCB BOM's part is a CUI PJ-050BH, 2.5 mm pin, 6.3 mm bore, rated 5 A (**verified**, [datasheet](https://www.cuidevices.com/product/resource/pj-050bh.pdf)). The schematic's "2.5mm ID x 5.0mm OD" is a label error.
- The Yahboom supply is said to be 19 V / 2.37 A (**to verify**: read its label).

**Scope.** [BOTH].

**How to fix it.**
1. Bench: the Yahboom kit's 19 V supply straight into the Jetson.
2. Car: J7 → 5.5×2.5 male-to-male DC cable (P03) → Jetson.
3. Before connecting the Jetson, with the powerboard on, **measure J7 with the multimeter: it must read 19 V.**

**To buy.** Nothing.

**To fetch from the lab.** The 19 V supply (in the Yahboom box, if not already at home), multimeter.

---

## P03. The "Barrel Jack to Pigtail" cable is a 2 A male-to-male cable

**Settled, car only.** The BOM row now says what the link sells. The cable is good for J7 → Jetson and for nothing else. The bench does not need it.

**Difference from RoboRacer.** The guide uses a "barrel jack to pig tail": a plug on one side and bare wires on the other, screwed into the 12 V terminal. The BOM row had that name (qty 1, 18.99 €, note "You will only need one"; renamed and marked red on 21 Dec), but the linked product is a **DC 5525 male-to-male cable** (**verified**, [Amazon listing](https://www.amazon.it/dp/B0DGXPXQJM)): right-angle plugs, coiled, 2 pieces, "maximum length about 0.8m", "Widely used in 0-12V equipment", "The maximum charging current does not exceed 2A".

**Why it is a problem.**
- It has no bare wires: it is not a pigtail.
- It can be used (and is useful) for J7 → Jetson: 25 W at 19 V is about 1.3 A, below 2 A, with peaks closer to the limit. The wire gauge is not stated (**to verify**).
- It is not fit to carry the battery to the powerboard: that is an estimated 2.6–4.6 A (P04).
- Cut to make a pigtail, its thin wire would heat up.

**Scope.** [CAR]. The bench does not need it (unless the powerboard is tried at home too, P02).

**How to fix it.** Use the male-to-male cable **only** for J7 → Jetson. For the battery follow P04.

**To buy.** Nothing (for this cable). There are 2: the second is a spare.

**To fetch from the lab.** 1 male-to-male DC cable, to try the powerboard at home.

---

## P04. Battery → powerboard and battery → VESC: no lead in the BOM

**In general, car only.** The BOM had no battery → VESC lead and no battery → powerboard lead. One Y cable does both. Its parts are in the BOM since 22 December, under "To buy".

**Difference from RoboRacer.**
- The guide: a "charge adapter" then a "TRX to XT90 adapter" from the Traxxas battery to the VESC. **It does not say how the powerboard gets battery power** and does not mention the balance plug (**verified**: absent from the build page).
- The [Ambimat wiring guide](https://roboracer.ambimat.com/files/roboracer-pdu-wiring-connection-guide.pdf): a homemade **Y cable** with three ends: a right-angle 5.5×2.5 DC plug to the powerboard input on its left side (J10 in the schematic), an "XT90 female connector (to connect to the VESC)", and the connector opposite to the battery's (**verified**).
- Our Zeee batteries have an **EC5** connector: "Zeee 3S LiPo 11.1V 80C 6000mAh RC Battery with EC5 Connector (2 Pieces)" (**verified**, [Amazon listing](https://www.amazon.it/dp/B089YNHVN3)). The Traxxas Rally has the TRX connector, but we do not use its original battery.
- The VESC's parts list has one "XT90H-M connector - Male" and three "4mm FEMALE BULLET" connectors (**verified**, Trampa listing). That matches Ambimat's XT90 female and the BOM's 4 mm male to 3.5 mm female bullet adapters. Check both on the part.

**Why it is a problem.**
- The VESC takes the battery directly, **not from the powerboard** (**verified**, Ambimat wiring guide): a branch is needed.
- **J9 cannot carry the load.** The powerboard also accepts the battery on J9, a JST-XH header the size of a 3S balance plug. JST rates XH contacts at **3 A with 22 AWG wire** (**verified**, [JST XH datasheet](https://www.jst-mfg.com/product/pdf/eng/eXH.pdf)). The board draws an estimated 2.6–4.6 A (30–40 W of load, 90 % efficiency, 12.6 V down to 9.6 V).
- **The VESC leg needs thick wire.** An earlier version of this document asked for 14–16 AWG on the whole cable: too thin. The VESC is rated 80 A continuous, its firmware allows 99 A from the battery by default, and Trampa lists 4 mm² wire (about 12 AWG) for it (**verified**, Trampa listing and [VESC firmware](https://github.com/vedderb/bldc/blob/master/motor/mcconf_default.h)).
- Reversed polarity: the guide warns "Fire will happen if this is plugged backwards" (red to red, black to black).

**Scope.** [CAR]. The test at home uses no battery.

**How to fix it.** Build Ambimat's Y cable, soldered and heat-shrunk, with the two fuses of P05:

| Leg | Wire | Ends in | Fuse |
|---|---|---|---|
| Battery → junction | 12 AWG or thicker | EC5, mate of the battery's plug | 60 A, right after the EC5 |
| Junction → VESC | 12 AWG or thicker | XT90 female | the 60 A one |
| Junction → powerboard | 18 AWG | right-angle 5.5×2.5 plug into J10, centre positive | 5 A, at the junction |

Then set SW1 to **VJACK**: SW1 connects either J9 or J10 to the board, SW2 is power on/off (**verified**, schematic sheet 2 and manual). Check the polarity of every end with the multimeter before connecting, then J7 (19 V) before the Jetson.

**To buy.** EC5 and XT90 connectors, the 5.5×2.5 plug with leads, 12 AWG and 18 AWG silicone wire, heat-shrink.

**To fetch from the lab.** Soldering iron, multimeter.

---

## P05. No fuse

**In general, car only.** Without a fuse the risk is there whenever the battery is connected. The bench has no battery, so it does not apply there.

**Difference from RoboRacer.** The guide does not mention fuses. The powerboard's PCB BOM (V02.04) has none: only TVS diodes (D2, D4, SMAJ20CA) and Schottky diodes (D1, D3, D5, D8, B550C-13-F; D6, D7, D9, D10, SS26FL) (**verified**).

**Why it is a problem.** A 3S 6000 mAh 80C LiPo can deliver hundreds of amperes into a short. The battery line has no protection. A short in a lead or a terminal can set the battery or the wires on fire. The guide already warns of fire from reversed polarity.

**Scope.** [CAR].

**How to fix it.** Fuse each branch for its thinnest wire or connector (values set on 22 December):

| Fuse | Rating | Where | Why |
|---|---|---|---|
| Main | 60 A | battery positive, right after the EC5 | protects the 12 AWG leg against a short |
| Powerboard leg | 5 A | where the 18 AWG leg leaves the main line | J10 is rated 5 A; the load is an estimated 2.6–4.6 A. The main fuse would not blow on an overload here |

Set the VESC's **battery current limit to 40 A** in VESC Tool, so that normal driving stays below the main fuse. Always test with the battery in the fireproof bag.

**To buy.** Two in-line holders, a 60 A and a 5 A fuse.

**To fetch from the lab.** Nothing.

---

## P06. LiPo voltage alarm and VESC cut-off

**In general, car only.** The alarm is **required**, not optional: nothing else on the car stops the electronics from emptying the battery.

**Difference from RoboRacer.** The guide does not mention it.

**Why it is a problem.**
- A full 3S is 12.6 V, nominal 11.1 V. Below about 3 V per cell (9 V) a LiPo is damaged for good.
- **The VESC's default cut-off is too low.** Its firmware accepts 6–57 V and starts limiting at 10 V, down to zero at 8 V (**verified**, `hw_60_core.h` and `mcconf_default.h` in the [VESC firmware](https://github.com/vedderb/bldc)). So it does run below the 11.1 V of Trampa's listing, and by default discharges the pack too far.
- **The VESC's cut-off does not stop the powerboard.** The board keeps feeding the Jetson and the LiDAR down to about 7.6 V at the battery, 2.5 V per cell (**calculated** from R2, R3 and D3 in the schematic and the LM5176's enable threshold; not measured).

**Scope.** [CAR].

**How to fix it.**
1. VESC Tool: battery cut-off start **10.2 V**, end **9.6 V**.
2. A 3S buzzer on the battery's balance plug, set to **3.5 V per cell**. When it sounds, stop and unplug the battery.
3. Unplug the battery after every use.

The powerboard's J8 ("Balancing Leads") only repeats the four pins of J9 (**verified**, schematic sheet 2). With the battery on J10 it carries nothing, so the buzzer goes on the balance plug itself.

**To buy.** A 3S LiPo voltage alarm.

**To fetch from the lab.** Nothing.

---

## P07. The charger has no EC5 lead

**Only in one case.** It exists only if the charger box in the lab has no EC5 lead. If it has one, it is not a problem.

**Difference from RoboRacer.** The guide uses a "charge adapter" from the battery. The BOM row was called "LiPo Battery Charger (with EC5 Cable)" (renamed and marked red on 21 Dec). The product is an **HTRC C150** (AC/DC, 150 W, 10 A, 100–240 V AC or 11–18 V DC in). Its listing says: "The package includes: battery charger, AC cable, DC cable, balance extension cable, fireproof bag (LiPo Safe Bag) and a multi-connector adapter (Deans / XT60 / EC3 / Tamiya / Tamiya Mini / JST / FUTABA / TRX)" (**verified**, [Amazon listing](https://www.amazon.it/dp/B07RGHCHQF)). EC5 is not listed.

**Why it is a problem.** The Zeee batteries have EC5. Without the right lead they cannot be charged, or someone improvises a connection. The listing is a description, not the box's content (**to verify in the lab**).

**Scope.** [CAR] (charging is needed only with the battery).

**How to fix it.** Open the charger box in the lab: if it has an EC5 lead, the problem does not exist. Otherwise an EC5 → XT60 or banana charge lead. Charge at 0.5–1C, inside the fireproof bag, with the balance lead connected.

**To buy.** An EC5 charge lead (only if missing).

**To fetch from the lab.** The charger with all its leads, and the fireproof bag.

---

## P08. Video output: DisplayPort only; the dummy plug is not enough

**Not needed for the install any more (22 Dec).** The Jetson was flashed over USB-C from an Ubuntu PC, with no screen and no serial adapter ([Jetson](../../docs/software/jetson.md#1-flash)), and it is reached over the same cable. The rest of this section is about installing from the ISO, and about seeing the screen when SSH and the USB serial login both fail.

**In general, for an install from the ISO.** It needs either a real screen with a keyboard, or a serial adapter. After the install the problem goes away: the dummy plug is useful and the work goes over SSH. The DP→HDMI adapter is bought only if there is no DP monitor.

**Difference from RoboRacer.** The guide does not mention a monitor. The BOM has an "HDMI-to-HDMI cable (car to display)" (a KabelDirekt 2 m HDMI 2.1 cable) and a "DP emulator" (a 2-pack of UGREEN DisplayPort dummy plugs) (**verified**, Amazon listings). The Jetson Orin Nano devkit's DisplayPort "is the only display output"; HDMI is not supported directly (**verified**, [NVIDIA hardware layout](https://docs.nvidia.com/jetson/orin-nano-devkit/user-guide/latest/hardware_layout.html)). The Yahboom carrier has a "DisplayPort interface" and no HDMI socket in its board introduction (**verified**, P11).

**Why it is a problem.**
- The HDMI-HDMI cable needs a DP→HDMI adapter: the Yahboom board has no HDMI socket.
- The UGREEN dummy plug is a fake monitor (EDID emulator): it keeps the GPU's display active when the system is already installed and runs headless. **It shows nothing and takes no input.**
- The JetPack 7.2.1 installer is interactive ([NVIDIA quick start](https://docs.nvidia.com/jetson/orin-nano-devkit/user-guide/latest/quick_start.html), **verified**): Esc repeatedly after the NVIDIA splash for the UEFI menu, a firmware update prompt that "only waits 30 seconds" for Y, the target disk chosen after the GRUB install option, then the first-boot setup. Without screen and keyboard it is done blind, at the risk of wiping the wrong disk.

**Scope.** [TEST] for the first setup. [CAR] for debugging, and the dummy plug when the Jetson runs without a monitor.

**How to fix it.**
- For the install, with a screen: a DisplayPort monitor and DP cable, **or** an HDMI monitor with an active DP→HDMI adapter and the BOM's HDMI cable, plus a USB keyboard.
- For the install, without a screen: a **3.3 V** USB-to-TTL serial adapter on the button header, pins 3 (RXD), 4 (TXD) and 7 (GND) on NVIDIA's board (**verified**, NVIDIA quick start and carrier specification; on the Yahboom carrier **to verify**).
- After the install: SSH, and the dummy plug in the DP port only when a graphical session is needed (VNC, RViz).

**To buy.** An active DP→HDMI adapter, only if no monitor with DP is available.

**To fetch from the lab.** Optional, to debug with a screen: monitor, USB keyboard and mouse.

---

## P09. Wi-Fi and antennas: the Superbat antennas do not fit

**Only in one case.** The Superbat antennas do not fit in general (likely), but the practical problem exists only if the Yahboom box has no antennas of its own, and it should have them.

**Difference from RoboRacer.** The guide screws two antennas onto the Jetson. The BOM has a 2-pack of **Superbat RP-SMA 8 dBi antennas with RG178 pigtails**, whose listing says: "this Pigtail cable is only suitable for Mini PCI-E network cards, not for M.2 NGFF network cards" (**verified**, Amazon listing). The Jetson's Wi-Fi is on **M.2 Key E** (devkit: "M.2 Key-E, Type 2230", populated with the included wireless module; Yahboom listing: "Built-in M.2 Key E wireless network module") (**verified**). Yahboom's development kit includes a power supply, two antennas, the Wi-Fi card (installed) and an SSD; the "Without SSD" kit leaves out the SSD and the preinstalled system (**verified**, Amazon listing). So ours should have the antennas: look in the box.

**Why it is a problem.**
- The Superbat pigtails end in U.FL (IPEX1) and may not mate with the card, if it uses MHF4 (**to verify** on the card).
- The Jetson's only Ethernet port goes to the LiDAR (P01): without antennas the car has no network once it drives. On the bench, SSH and the internet go through the USB-C cable ([Jetson](../../docs/software/jetson.md)).

**Scope.** [BOTH].

**How to fix it.** Use the antennas in the Yahboom box. If there are none, a USB Wi-Fi adapter (one more USB port: the Jetson has 4 USB-A, 3 of them taken by the VESC, the Gemini and the pad's dongle).

**To buy.** Nothing if the Yahboom antennas are there. Otherwise antennas with the card's connector (check it first: MHF4 or U.FL → RP-SMA pigtails) or a USB Wi-Fi dongle.

**To fetch from the lab.** The Yahboom kit's antennas (and the box).

---

## P10. Flashing JetPack 7.2.1 on the Yahboom kit

**Settled (22 Dec).** JetPack 7.2.1 is flashed on our kit and boots from the NVMe (`R39, REVISION: 2.1`; upgraded to 7.2.2 on 23 Dec), with USB-C, serial and SSH working. Yahboom itself documents only JetPack 6.2 on this carrier; Ethernet, Wi-Fi, DisplayPort and the USB-A ports have not been tried yet. It was done the second way below, from an Ubuntu 22.04 PC: the steps are in [Jetson](../../docs/software/jetson.md#1-flash).

**Difference from RoboRacer.** The guide is for the Jetson NX and treats software only after the hardware. We chose JetPack 7.2.1 (TDD DEC-13), "the latest JetPack release for the developer kit" (Jetson Linux r39.2.1, **verified**, NVIDIA quick start). Our variant is "Without SSD": the 500 GB NVMe of the BOM is installed from scratch, and the listing says "SUB motherboard does not have an SD card slot" (**verified**, [Amazon listing](https://www.amazon.it/dp/B0GDY8NGRL)).

**What the sources say.**
- JetPack 7.2 installs from an **ISO on a USB flash drive** of 16 GB or more. It needs firmware 36.x or newer; microSD images are no longer supported (**verified**, NVIDIA quick start).
- Yahboom: "If you purchased the SUB version package, the Super boot is already flashed at the factory" (**verified**, [tutorial 10](https://github.com/YahboomTechnology/Jetson-ORIN-NANO-SUPER/tree/main/02.Jetson%20basic%20course)). That boot is JetPack 6.2, Jetson Linux 36.4.3: it passes the check.
- Yahboom flashes the SUB kit with NVIDIA's own configuration, `jetson-orin-nano-devkit-super` (**verified**, tutorial 06). That is a good sign for JetPack 7.2.1, not a proof.

**Scope.** [BOTH] (done once, but before anything else).

**How to fix it.** Done. The other way, from the ISO with the screen or the serial adapter of P08, was not tried:
1. NVMe in the M.2 Key-M 2280 slot, ISO on the USB drive.
2. At boot press Esc and read the firmware version: it must be 36.x or newer.
3. Boot from the USB drive and install to the NVMe.
4. Then the `jet` Docker image (`docker compose build jet`), with internet.

If the installer does not run, or the firmware is older: bridge FC REC and GND with a jumper (under the module, **verified**, Yahboom tutorial 07), connect the USB-C port to an Ubuntu x86 PC and flash from there with SDK Manager or NVIDIA's scripts.

**To buy.** Nothing.

**To fetch from the lab.** Nothing.

---

## P11. The Jetson is a Yahboom kit, not NVIDIA's; PoE on the LiDAR port

**Settled.** Repo docs that did not say Yahboom are fixed (P14). The PoE parts of the board only *receive* power: they put none on the LiDAR's port.

**Difference from RoboRacer.** The guide uses a Jetson NX, and the repo's README spoke of an "NVIDIA Jetson Orin Nano Developer Kit". We have the **Yahboom "SUB" kit** with its own carrier, whose listing says "supports POE power supply and POE power supply output" (**verified**, Amazon listing). A port that put out passive PoE could damage the SL450, which is not a PoE device: hence the check.

**What the sources say.** The PoE parts are two headers, the same on both boards:

| Yahboom ([board introduction](https://github.com/YahboomTechnology/Jetson-ORIN-NANO-SUPER/blob/main/02.Jetson%20basic%20course/01.Jetson%20board%20introduction/Jetson%20board%20introduction.pdf)) | NVIDIA ([carrier board specification](https://developer.nvidia.com/downloads/assets/embedded/secure/jetson/orin_nano/docs/jetson_orin_nano_devkit_carrier_board_specification_sp.pdf) (SP-11324-001 v1.3, section 3.9) | Where, in Yahboom's photo |
|---|---|---|
| 13 "PoE interface" | J19, 4 pins: "brings out the VC power pins of the Ethernet connector" | behind the RJ45 jack |
| 5 "PoE reverse power supply interface (1x2pin)" | J18, 2 pins: an "alternate path for the input voltage (3 A max)" | behind the DC and DisplayPort jacks |

- PoE needs an external converter between the two headers, from 38–60 V down to the board's input (**verified**, NVIDIA). Without it the PoE path is open.
- Yahboom names the power button as the main difference between its SUB board and NVIDIA's (**verified**, board introduction). That the PoE circuit is the same follows from this and from the matching headers (**inferred**).
- The same page lists "USB 3.0*4", "DisplayPort interface" and "USB Type C" (**verified**).

**Scope.** [BOTH].

**How to fix it.** Keep both headers empty and connect the SL450 to the RJ45. Optional check before the first connection, with a spare cable in the Jetson's port and nothing at the other end: DC between pairs 1-2 and 3-6, and between 4-5 and 7-8, must be about 0 V.

**To buy.** Nothing.

**To fetch from the lab.** The Yahboom kit box with all accessories and the manual.

---

## P12. USB cables, camera and gamepad

**Closed by the team (21 Dec).** The Gemini cable is missing only if it is not in the box and none is at home. The gamepad is a problem only if its numbers on Linux do not match `joy_shaper.yaml`.

**Difference from RoboRacer.** The guide uses a USB hub for the VESC and the LiDAR (a USB Hokuyo). We have no hub: the Jetson has 4 USB-A ports (VESC, Gemini, dongle: enough). On NVIDIA's devkit they are "USB 3.2 Type-A (x4)", plus a USB-C port for data only (**verified**, NVIDIA hardware layout); the Yahboom carrier has the same "USB 3.0*4" and a "USB Type C" (**verified**, Yahboom board introduction, P11).

**Why it is a problem.**
- **Gemini 335L**: it connects over a USB 3.0 Type-C port for data and power, and Orbbec's quickstart says "Use the USB-C to USB-A cable to connect the camera's Type-C port" (**verified**, [Orbbec](https://www.orbbec.com/products/stereo-vision-camera/gemini-335l/)). That the cable is in the box and that longer cables (up to 3 m) must be USB-IF certified is **to verify**. It goes on a USB 3 port.
- **8BitDo Ultimate 2C gamepad**: the 2.4G adapter and the USB cable are in the box; compatibility is "Windows 10 and above, Android 9.0 and above" (**verified**, [8BitDo](https://www.8bitdo.com/ultimate-2c-wireless-controller/)). **Linux is not declared.** Its axis and button numbers on Linux may differ from the Mac's, where `joy_shaper.yaml` was set: the yaml marks them `[VERIFY]` and [Driving](../../docs/software/driving.md#button-and-axis-numbers) says to check them on the Jetson.
- **VESC → Jetson**: the BOM row "short (~1 ft) A USB-to-Micro USB cable" (renamed and marked red on 21 Dec) links an ANDTOBO 3-pack of nylon micro-USB cables whose listing contradicts itself (title "1M", contents "3 * 2 Meter") (**verified**, Amazon listing). They carry data (480 Mbps). Any of them works; the length is to check on the cables.

**Scope.** [TEST] (camera and pad), [CAR] (VESC).

**How to fix it.** On the Jetson: `ros2 topic echo /joy` with the pad, and compare with the numbers in `joy_shaper.yaml` (`make joy JOY_ARGS=--show` shows the numbers SDL sees on the host, which may differ from Linux). Use the Gemini's own cable. As a fallback there are USB-A → C cables and adapters at home (data and power, USB 3).

**To buy.** For the car, a USB-A to micro-USB cable of about 0.3 m (VESC) and a slim 0.25 m Ethernet cable (LiDAR): the BOM's 1–2 m and 3 m ones suit the bench.

**To fetch from the lab.** The Gemini's USB-C cable, if it stayed in the box there.

---

## P13. Platform deck and mounts are not in the BOM

**In general, car only.** Without the platform deck and brackets the car cannot be assembled, ever. Nothing to do with the test at home.

**Difference from RoboRacer.** The guide mounts the VESC, the Jetson, the powerboard and the LiDAR on a laser-cut **Platform Deck** ("The Platform Deck is the laser cut piece"), with 25 mm standoffs and M3/M5 screws; the files are in a [Google Drive folder](https://drive.google.com/drive/u/1/folders/1o3jRww0UwfmjTBDACD8qu7SDabRzpr5g) (**verified**, chassis page). The deck stands on 45 mm M3 standoffs screwed into the chassis (TDD, chassis study; the BOM has 10, 6 needed). In the repo `hardware/cad/` is empty and the BOM has neither the platform deck nor the LiDAR and camera brackets. The BOM rows "6mm hex 14mm M3 standoffs" and "6mm hex 25mm M3 standoffs" shared one merged quantity, price and link: a YIXISI 140-piece M3 brass assortment with 5, 10, 15 and 20 mm spacers (+ 3 mm thread): **no 25 mm and no 14 mm** (**verified**, [Amazon listing](https://www.amazon.it/dp/B0942SBCCY)). Team decision (21 Dec): the kit covers both, with 15 mm spacers in place of 14 mm and a 20 mm + 5 mm stack for each 25 mm; the BOM note says so.

**Why it is a problem.** Without the deck, no part has a place on the car. The Rally VXL is not the Slash: the chassis 7422's hole pattern is to check on the real part (TDD). Brackets for the SL450 and the Gemini are not planned. The SL450 has two M3 holes with 7 mm of thread and two 6 mm locating holes on its bottom, two more M3 holes on its side, and comes with "a matching shock-absorbing base" (**verified**, datasheet sections 3.1 and 3.3).

**Scope.** [CAR].

**How to fix it.** Test-fit the battery first (P15): it sets the deck's height. Then decide whether to laser-cut or 3D-print the platform deck (the guide links the files). Standoffs come from the kit: 15 mm for the 14 mm ones, 20 + 5 mm male-female stacked for the 25 mm ones. Design the SL450 bracket around its shock-absorbing base and the two bottom M3 holes.

**To buy.** Material for the platform deck.

**To fetch from the lab.** M3/M5 screw kits, standoffs, the chassis and the Traxxas.

---

## P14. Repo documentation to fix

**In general, low severity.** The repo documentation was wrong or incomplete, but blocked no test.

**Difference from RoboRacer.** Not applicable.

**What was wrong.**
- The README called the Jetson "NVIDIA Jetson Orin Nano Developer Kit" (the TDD says "Jetson Orin Nano Super", without the carrier).
- TDD T-11 asked for a TRX to XT90 adapter: the Zeee packs have EC5.
- No document linked a wiring page.
- Three rows of `master_bom.xlsx` did not match their links: "Barrel Jack to Pigtail", "short (~1 ft) A USB-to-Micro USB cable", "LiPo Battery Charger (with EC5 Cable)". The 14 mm and 25 mm standoff rows link a 5–20 mm kit, which the team uses as 15 mm and 20 + 5 mm.

**Fixed with this document.** `master_bom.xlsx` (those three rows renamed after what their links sell, a note pointing here, the whole row filled red (#FF5C5C); the standoff rows keep their names, with a note on the kit lengths; on 22 December: the ex-VAT total divides by 1.22 instead of taking 22 % off, and the parts still to buy have one unfilled row each under "To buy (not ordered yet)", with price and link, outside the total until SEL is marked), README (Hardware: Yahboom SUB kit; this document in the runbooks table), TDD (compute row, chassis table row and T-11: EC5, powerboard feed), and [Docker](../../docs/software/docker.md#car-bringup-jet), "Car bringup", links here.

**Still open.** TDD T-07 (the VESC's udev rule), and a wiring runbook once the car is wired.

**Scope.** [BOTH].

---

## P15. Battery fit and retention

**In general, car only.** The Zeee pack is taller than the Rally's stock tray, and nothing holds it once the stock hold-down is removed.

**Difference from RoboRacer.** The guide puts the battery in "the compartment opposite of the motor", under the platform deck, and removes the hold-down (**verified**, lower chassis page). It gives no size.

**Why it is a problem.**
- The pack is **138×47×37 mm**, ±2 mm (**verified**, [Amazon listing](https://www.amazon.it/dp/B089YNHVN3)). Resellers give the tray as about 165×50×23–26 mm (**to verify**: not Traxxas data). Length and width fit, height does not.
- Without the hold-down the limit is the platform deck, on 45 mm standoffs: about 6–8 mm left above the pack, less the screw heads and whatever sits under the deck (**to verify** on the car).
- The BOM had nothing to hold the pack. A loose pack can pull on its leads.

**Scope.** [CAR].

**How to fix it.** Put the pack in the chassis with the 45 mm standoffs on, and measure the space left, **before cutting the deck** (P13). Hold it with a strap. If it does not fit: taller standoffs, or a pack about 25 mm tall.

**To buy.** A battery strap.

**To fetch from the lab.** The chassis, a battery, the 45 mm standoffs.

---

# Final lists

## Must buy

Each item has its own row in `master_bom.xlsx`, under "To buy (not ordered yet)", except the heat-shrink, the battery strap and the deck material, which the team left out. [CAR] unless marked.

- **LiDAR power cable:** XT30 pairs with leads, 1N5822 Schottky diodes. [BOTH, P01]
- **Y cable:** EC5 connector, XT90 female, right-angle 5.5×2.5 plug with leads, 12 AWG and 18 AWG silicone wire, heat-shrink. [P04] Check the connector genders on the battery and the VESC first.
- **Two in-line fuse holders**, with a 60 A and a 5 A fuse. [P05]
- **3S LiPo voltage alarm.** [P06]
- **Battery strap.** [P15]
- **Material for the platform deck**, after the test-fit. [P13, P15]
- **Short cables for the car:** 0.25 m Ethernet, 0.3 m micro-USB. [P12]

## Already ordered

- **Header pins:** ordered, not arrived yet. [CAR, BOM]

## Buy only if missing

- Active DP→HDMI adapter, if no DisplayPort monitor is available: only to debug with a screen. [P08]
- EC5 charge lead for the C150 charger, if its box has none. [CAR, P07]
- Antennas with the Wi-Fi card's connector, or a USB Wi-Fi dongle, if the Yahboom antennas are missing. [P09]

## Fetch from the lab, for the test at home

- The Yahboom kit's **antennas**, and the kit box with manual and accessories.
- The Yahboom kit's **19 V supply** (if not already at home).
- **Soldering iron and heat-shrink**, for the LiDAR's power cable. (The 12 V supply is found: a 12 V DC, 1.5 A charger.)
- Multimeter, small screwdriver, wire stripper.
- Optional, to debug with a screen: monitor (DP, or HDMI with an adapter), USB keyboard and mouse.
- The Gemini's USB-C cable, if it stayed in the lab.
- Optional, to try the powerboard at home too: 1 powerboard and 1 5.5×2.5 male-to-male DC cable.

## Fetch from the lab, for the car (not needed at home)

- Powerboard, VESC, Zeee batteries (2), HTRC C150 charger with all its leads, fireproof bag.
- Traxxas Rally, screw and standoff kits, PPM cable, micro-USB cables, 4 → 3.5 mm bullet adapters (3), 200 mm 3S JST-XH leads, male-to-male DC cables.
- Soldering iron and heat-shrink, for the Y cable.

## Information still missing (answer or paste)

1. The Yahboom box: are the two antennas in it? What is marked next to the DC jack, and on the 19 V supply?
2. On the VESC: is the battery lead an XT90 male, are the phase bullets 4 mm female?
3. The battery's EC5 gender.
4. The revision printed on the powerboard PCB.
5. The charger box's content (is there an EC5 lead?).
6. What the lab has: DP monitor, bench supplies, Linux x86 PC.
7. The space between the battery and the platform deck (P15).
