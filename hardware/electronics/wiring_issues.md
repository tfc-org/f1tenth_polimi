# Wiring and power: open problems, differences from RoboRacer, what to buy

Status: 21 December 2026. Written before the first test at home, then checked claim by claim against the sources on the same day. The BOM checked is `hardware/bom/master_bom.xlsx` (the sheet says "Updated: 2026-10-7"); the team's copy `BOM Rally Orin Nano 12-11-2026[34].xlsx` (18 Dec) has the same rows and links.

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
| P02 | Jetson power: 19 V, not 12 V | BOTH | High |
| P03 | The "Barrel Jack to Pigtail" cable is a 2 A male-to-male cable | CAR | Medium |
| P04 | Battery → powerboard and battery → VESC: no lead in the BOM | CAR | High |
| P05 | No fuse on the battery or on the powerboard | CAR | High (safety) |
| P06 | LiPo voltage alarm and VESC cut-off | CAR | Medium |
| P07 | The charger has no EC5 lead | CAR | Medium |
| P08 | Video output: DisplayPort only; the dummy plug is not enough | TEST (and CAR debugging) | High |
| P09 | Wi-Fi and antennas: the Superbat antennas do not fit | BOTH | Medium |
| P10 | Flashing JetPack 7.2.1 on the Yahboom kit | BOTH | High |
| P11 | The Jetson is a Yahboom kit, not NVIDIA's; PoE on the LiDAR port | BOTH | High |
| P12 | USB cables, camera and gamepad | TEST | Low |
| P13 | Platform deck and mounts are not in the BOM | CAR | High |
| P14 | Repo documentation to fix | BOTH | Low (fixed with this document) |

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
2. Bench: a bench supply or 12 V DC adapter, at least 1 A, on red (+) and black (GND). Check the polarity with the multimeter **before** connecting.
3. Car: red and black into the 3.5 mm screw terminal **J5 or J6** (the 12 V screw terminals; J3 and J4 are the 5 V ones). The 12 V rail gives 2 A in total across all its outputs, J1 and J2 included; the LiDAR draws about 0.4 A at 12 V (5 W max).
4. Ethernet: the BOM's 3 m cable goes from the 0.58 m female pigtail to the Jetson. SL450 factory address 192.168.1.100, UDP port 2228 (**verified**, datasheet section 4.2 and communication protocol V1.0), subnet mask 255.255.255.0. On the Jetson a static address in `192.168.1.x/24`, for example `.10`.

**To buy.** Nothing for the SL450. (Keeping the FHG connector would need its mate: not needed.)

**To fetch from the lab.** Bench supply or 12 V / 1 A adapter with leads, small screwdriver, wire stripper.

---

## P02. Jetson power: 19 V, not 12 V

**Only in one case.** It happens only if the guide is followed to the letter, with the Jetson on 12 V. With the Yahboom 19 V supply on the bench, or J7 at 19 V on the car, the problem does not arise. What stays open is the Yahboom carrier's DC input range, **to verify**.

**Difference from RoboRacer.** The guide powers the Jetson NX with the "barrel jack to pig tail connector": "Connect one of the ends of the cable with GND on the powerboard, the other one with the 12V connector"; "the center pin is POWER" (**verified**, build page). Powerboard V02.04 has a **19 V DC output (J7)** for the Jetson Orin Nano (**verified**: manual; the schematic labels it "Jetson Orin Nano Devkit"). The manual gives the limits as totals across all outputs of a rail, not per output (**verified**):

| Rail | Outputs | Max current (total for the rail) |
|---|---|---|
| 19 V | J7, DC jack | 4 A in the manual, 3 A on the specifications page: design for 3 A |
| 12 V | J5, J6 (3.5 mm screw terminals); J1, J2 (Hokuyo JST headers) | 2 A |
| 5 V | J3, J4 (3.5 mm screw terminals) | 1 A |

The jack size is inconsistent in Ambimat's own files: the PCB BOM says 2.5×5.5 mm, the schematic labels J7 and J10 "2.5mm ID x 5.0mm OD" (**to verify** with a 5.5×2.5 plug on the real board).

The Yahboom kit supply is said to be 19 V / 2.37 A with a 5.5×2.5 plug (**to verify**: the [Yahboom store](https://www.yahboom.store/products/jetson-power-supply) answers 429 to automated reads; read the label on the supply).

**Why it is a problem.**
- Following the guide to the letter puts the Jetson on 12 V: the Orin Nano Super in 25 W mode is meant for 19 V, and the Yahboom carrier's input range is **not documented** (**to verify**).
- J7 is a female jack. Reaching the Jetson needs a **male-to-male** 5.5×2.5 cable, not a pigtail (see P03).
- The Yahboom kit's "interface layout" is "consistent with the official NVIDIA carrier board" ([Yahboom GitHub](https://github.com/YahboomTechnology/Jetson-ORIN-NANO-SUPER)), but no voltage range is written there.

**Scope.** [BOTH]. On the bench the Jetson runs on its 19 V supply. On the car it runs from J7.

**How to fix it.**
1. Bench: the Yahboom kit's 19 V supply straight into the Jetson.
2. Car: J7 → 5.5×2.5 male-to-male DC cable → Jetson.
3. Before connecting the Jetson, with the powerboard on, **measure J7 with the multimeter: it must read 19 V.**
4. Read the marking next to the jack on the Yahboom carrier for its input range.

**To buy.** Nothing.

**To fetch from the lab.** The 19 V supply (in the Yahboom box, if not already at home), multimeter.

---

## P03. The "Barrel Jack to Pigtail" cable is a 2 A male-to-male cable

**In general, car only.** The linked product never matches the BOM row's name. It is still a useful cable for J7 → Jetson. The bench does not need it.

**Difference from RoboRacer.** The guide uses a "barrel jack to pig tail": a plug on one side and bare wires on the other, screwed into the 12 V terminal. The BOM row had that name (qty 1, 18.99 €, note "You will only need one"; renamed and marked red on 21 Dec), but the linked product is a **DC 5525 male-to-male cable** (**verified**, [Amazon listing](https://www.amazon.it/dp/B0DGXPXQJM)): right-angle plugs, coiled, 2 pieces, "maximum length about 0.8m", "Widely used in 0-12V equipment", "The maximum charging current does not exceed 2A".

**Why it is a problem.**
- It has no bare wires: it is not a pigtail.
- It can be used (and is useful) for J7 → Jetson: 25 W at 19 V is about 1.3 A, below 2 A, with peaks closer to the limit. The wire gauge is not stated (**to verify**).
- It is not fit to carry the battery to the powerboard: that is about 3–4 A at 11 V.
- Cut to make a pigtail, its thin wire would heat up.

**Scope.** [CAR]. The bench does not need it (unless the powerboard is tried at home too, P02).

**How to fix it.** Use the male-to-male cable **only** for J7 → Jetson. For the battery follow P04.

**To buy.** Nothing (for this cable). There are 2: the second is a spare.

**To fetch from the lab.** 1 male-to-male DC cable, to try the powerboard at home.

---

## P04. Battery → powerboard and battery → VESC: no lead in the BOM

**In general, car only.** The BOM always lacks a battery → VESC lead and a battery → powerboard lead. What depends on the case is the choice between routes A and B and the connector genders, to check on the parts.

**Difference from RoboRacer.**
- The guide: a "charge adapter" then a "TRX to XT90 adapter" from the Traxxas battery to the VESC. **It does not say how the powerboard gets battery power** and does not mention the balance plug (**verified**: absent from the build page).
- The [Ambimat wiring guide](https://roboracer.ambimat.com/files/roboracer-pdu-wiring-connection-guide.pdf): a homemade **Y cable** with three ends: a right-angle 5.5×2.5 DC plug to the powerboard input on its left side (J10 in the schematic), an "XT90 female connector (to connect to the VESC)", and the connector opposite to the battery's ("XT60 (male) connector (to connect to the battery)" in the example) (**verified**).
- The powerboard also takes the battery on **J9**, a **4-position JST-XH** header (B4B-XH-A in the PCB BOM): the size of a 3S balance plug. The manual lists "J9: Battery Connector/Socket" on the input side, and in the schematic J9 feeds VBATT through diode D1 to SW1 (**verified**). Its current rating is not stated (**to verify**). The 9-pin header J8 is labelled "Balancing Leads" in the schematic.
- Our Zeee batteries have an **EC5** connector: "Zeee 3S LiPo 11.1V 80C 6000mAh RC Battery with EC5 Connector (2 Pieces)" (**verified**, [Amazon listing](https://www.amazon.it/dp/B089YNHVN3)). The Traxxas Rally has the TRX connector, but we do not use its original battery.

**Why it is a problem.**
- The BOM has no cable joining EC5 → XT90 (VESC) or EC5 → powerboard. The TDD tracks it as open item T-11.
- The VESC takes the battery directly, **not from the powerboard** (**verified**, Ambimat wiring guide): a branch is needed.
- The VESC box holds a loose "XT90H-M connector - Male" (**verified**, Trampa listing). Ambimat's "XT90 female … to the VESC" implies the VESC's lead is male, but check the part (**to verify**).
- J9 through a balance plug carries the whole electronics load through 22 AWG wire and XH contacts (about 3 A, **to verify** with Ambimat): at about 3–4 A (Jetson 25 W + LiDAR 5 W + camera, at 11 V) it is at or over the limit.
- Reversed polarity: the guide warns "Fire will happen if this is plugged backwards" (red to red, black to black).

**Scope.** [CAR]. The test at home uses no battery.

**How to fix it.** Two routes, pick one:
- **A (simplest, only if Ambimat confirms J9's current rating):** an EC5 → XT90 adapter for the VESC; a JST-XH balance lead (the BOM's 3S extension) from the battery to J9. No soldering. On the numbers above it is at or over the XH limit.
- **B (Ambimat's documented route):** a Y cable with a 5.5×2.5 plug (J10), an XT90 female to the VESC and an EC5 mate to the battery, with at least 14–16 AWG wire, soldered and heat-shrunk. The coiled cable of P03 is **not** fit here.

In both cases SW1 selects the source: "SW1 – Selection for VJACK (Wall Adapter) and VBAT (Battery Powered)" (**verified**, manual); SW2 is power on/off. The battery on J9 needs VBAT, the barrel jack J10 needs VJACK (**to verify** on the board: the manual's photos do not settle it). Check with the multimeter on J7 (19 V) before connecting the Jetson.

**To buy.**
- An **EC5 → XT90** adapter (check the connector genders on the battery and the VESC first), or the parts of the Y cable (EC5, XT90, 14–16 AWG wire, heat-shrink).

**To fetch from the lab.** The 3S JST-XH lead (BOM), soldering iron and heat-shrink for route B.

---

## P05. No fuse

**In general, car only.** Without a fuse the risk is there whenever the battery is connected. The bench has no battery, so it does not apply there.

**Difference from RoboRacer.** The guide does not mention fuses. The powerboard's PCB BOM (V02.04) has none: only TVS diodes (D2, D4, SMAJ20CA) and Schottky diodes (D1, D3, B550C-13-F; D6, D7, D9, D10, SS26FL) (**verified**). The manual only gives the rail limits: 19 V 4 A, 12 V 2 A, 5 V 1 A, "across all output connectors put together".

**Why it is a problem.** A 3S 6000 mAh 80C LiPo can deliver hundreds of amperes into a short. The battery line has no protection. A short in a lead or a terminal can set the battery or the wires on fire. The guide already warns of fire from reversed polarity.

**Scope.** [CAR].

**How to fix it.**
- An in-line fuse on the battery positive, right after the connector, sized by the team for the VESC (continuous 80 A, peak 120 A, **verified**, Trampa) and the motor.
- That fuse protects the powerboard branch only against a hard short. An overload or a high-resistance fault in that branch (tens of amperes, below the main fuse's rating) can overheat the 14–16 AWG leg of the Y cable (route B) or the 22 AWG balance lead (route A) without blowing it. The rule is to fuse each branch for its thinnest wire: the powerboard branch needs its own small fuse, sized for that wire and the board's load.
- Always test with the battery in the fireproof bag.

**To buy.** An in-line holder and fuse for the main line, and a second small holder and fuse for the powerboard branch (type and ratings for the team to decide).

**To fetch from the lab.** Nothing.

---

## P06. LiPo voltage alarm and VESC cut-off

**In general, car only.** Every use on a LiPo risks deep discharge. It does not block the first test: it is a recommended protection.

**Difference from RoboRacer.** The guide does not mention it. The powerboard has a **9-pin header J8**; the schematic labels it "Balancing Leads". Whether it is meant for a LiPo voltage checker with a display is **to verify** in the manual. Nothing for it is in the BOM. The VESC 6 MkVI states "Voltage: 11.1V – 60V (Safe for 3S to 12S LiPo)" (**verified**, [Trampa](https://trampaboards.com/vesc-6-mkv-in-cnc-t6-silicone-sealed-aluminium-box-with-genuine-xt90-connectors--vedder-electronic-speed-controller-trampa-special-p-27536.html)).

**Why it is a problem.**
- A full 3S is 12.6 V, nominal 11.1 V, empty below 9.6 V. Below 11.1 V the VESC is outside its stated range. Whether it keeps running there is **to verify**; its battery cut-off has to be set either way.
- Discharging a LiPo below about 3 V per cell damages it for good. Without an alarm, nobody notices.

**Scope.** [CAR].

**How to fix it.** Set the battery voltage cut-off in VESC Tool. Buy a 3S LiPo voltage alarm (buzzer).

**To buy.** A 3S LiPo voltage alarm (recommended).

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

**In general, for the first install.** Installing JetPack always needs a real DisplayPort screen and a keyboard. After the install the problem goes away: the dummy plug is useful and the work goes over SSH. The DP→HDMI adapter is bought only if the lab has no DP monitor.

**Difference from RoboRacer.** The guide does not mention a monitor. The BOM has an "HDMI-to-HDMI cable (car to display)" (a KabelDirekt 2 m HDMI 2.1 cable) and a "DP emulator" (a 2-pack of UGREEN DisplayPort dummy plugs) (**verified**, Amazon listings). The Jetson Orin Nano devkit's DisplayPort "is the only display output"; HDMI is not supported directly (**verified**, [NVIDIA hardware layout](https://docs.nvidia.com/jetson/orin-nano-devkit/user-guide/latest/hardware_layout.html)). The Yahboom carrier has a "DisplayPort interface" and no HDMI socket in its board introduction (**verified**, P11).

**Why it is a problem.**
- The HDMI-HDMI cable plugs into nothing: the Yahboom board has no HDMI socket.
- The UGREEN dummy plug is a fake monitor (EDID emulator): it keeps the GPU's display active when the system is already installed and runs headless. **It shows nothing and takes no input.**
- The JetPack 7.2.1 installer is interactive ([NVIDIA quick start](https://docs.nvidia.com/jetson/orin-nano-devkit/user-guide/latest/quick_start.html), **verified**): Esc repeatedly after the NVIDIA splash for the UEFI menu, a firmware update prompt that "only waits 30 seconds" for Y, the target disk chosen after the GRUB install option, then the first-boot setup. Without screen and keyboard it is done blind, at the risk of wiping the wrong disk.

**Scope.** [TEST] for the first setup. [CAR] for debugging, and the dummy plug when the Jetson runs without a monitor.

**How to fix it.**
- For the install: a DisplayPort monitor and DP cable, **or** an HDMI monitor with a DP→HDMI adapter or cable, plus a USB keyboard. If a passive adapter shows no picture, try an active one.
- After the install: SSH, and the dummy plug in the DP port only when a graphical session is needed (VNC, RViz).

**To buy.** A DP→HDMI adapter, only if the lab has no monitor with DP.

**To fetch from the lab.** Monitor, USB keyboard and mouse.

---

## P09. Wi-Fi and antennas: the Superbat antennas do not fit

**Only in one case.** The Superbat antennas do not fit in general (likely), but the practical problem exists only if the Yahboom kit has no antennas of its own.

**Difference from RoboRacer.** The guide screws two antennas onto the Jetson. The BOM has a 2-pack of **Superbat RP-SMA 8 dBi antennas with RG178 pigtails**, whose listing says: "this Pigtail cable is only suitable for Mini PCI-E network cards, not for M.2 NGFF network cards" (**verified**, Amazon listing). The Jetson's Wi-Fi is on **M.2 Key E** (devkit: "M.2 Key-E, Type 2230", populated with the included wireless module; Yahboom listing: "Built-in M.2 Key E wireless network module") (**verified**). Yahboom's GitHub says the kit includes "a 256GB M.2 SSD solid-state drive, a WiFi network card, two antennas, and a power adapter": that is the SSD kit; whether our "Without SSD" kit has the antennas is **to verify**.

**Why it is a problem.**
- The Superbat pigtails may not mate with the card's antenna connector: it depends on whether the card uses U.FL/IPEX1 or MHF4 (**to verify** on the card).
- The Jetson's only Ethernet port goes to the LiDAR (P01): without antennas there is no network for SSH, Foxglove or the internet.

**Scope.** [BOTH].

**How to fix it.** Use the antennas in the Yahboom box. If there are none, a USB Wi-Fi adapter (one more USB port: the Jetson has 4 USB-A, 3 of them taken by the VESC, the Gemini and the pad's dongle).

**To buy.** Nothing if the Yahboom antennas are there. Otherwise antennas with the card's connector (check it first: MHF4 or U.FL → RP-SMA pigtails) or a USB Wi-Fi dongle.

**To fetch from the lab.** The Yahboom kit's antennas (and the box).

---

## P10. Flashing JetPack 7.2.1 on the Yahboom kit

**Only in one case.** Flashing an empty NVMe from scratch is a step that is always done, not a problem. It becomes one only if the Jetson's firmware is old (UEFI/QSPI from before JetPack 6.x): then the JetPack 6.x path comes first, and the carrier has no microSD slot. The "Without SSD" kit is not a defect in itself. The firmware version shows in the UEFI menu (Esc at boot).

**Difference from RoboRacer.** The guide is for the Jetson NX and treats software only after the hardware. We chose JetPack 7.2.1 (TDD DEC-13), "the latest JetPack release for the developer kit" (Jetson Linux r39.2.1, **verified**, NVIDIA quick start). Yahboom's listing says it provides "Ubuntu 24.04 system"; our variant is "Without SSD" and the listing says "SUB motherboard does not have an SD card slot" (**verified**, [Amazon listing](https://www.amazon.it/dp/B0GDY8NGRL)).

**Why it is a problem.**
- NVIDIA's JetPack 7.2 install uses an **ISO on a USB flash drive** ("A USB flash drive, 16GB or larger", written with Balena Etcher from Windows, Mac or Linux). microSD images are no longer supported by JetPack 7.2 (**verified**, NVIDIA quick start).
- There is a firmware check: "JetPack 7.2 and later installations require JetPack 6.x-generation Jetson UEFI/QSPI firmware" (version above 36.0). Older firmware needs the JetPack 6.x update path first (**verified**). That path uses a microSD, which this kit does not have, or SDK Manager on an **Ubuntu x86 PC** (**to verify**; and for the Yahboom carrier the whole path is **to verify**).
- The 500 GB NVMe SSD is empty and is installed from scratch: an extra step, not a defect. The "Without SSD" variant is fine since the NVMe is in the BOM.

**Scope.** [BOTH] (done once, but before anything else).

**How to fix it.** Flash **before the holidays**, with monitor and keyboard (P08). Steps: ISO on the USB drive, NVMe in the Key-M slot, boot from the drive (Esc), confirm the firmware, install to the NVMe. Then the `jet` Docker image (`docker compose build jet`), with internet.

**To buy.** Nothing (a USB drive is probably at hand).

**To fetch from the lab.** A USB drive of 16 GB or more; with old firmware, an Ubuntu x86 PC with SDK Manager and a USB-C data cable, and a jumper for recovery mode (pins 9 and 10 of the button header on NVIDIA's devkit, J14: GND and FC_REC; on the Yahboom carrier **to verify**).

---

## P11. The Jetson is a Yahboom kit, not NVIDIA's; PoE on the LiDAR port

**Partly general, partly one case.** Repo docs that do not say Yahboom are wrong in general (fixed with this document, P14). PoE is a risk only if the carrier puts power on the port that goes to the LiDAR: Yahboom's documentation shows no such output (see below), so the risk is low; a multimeter check on the board confirms it.

**Difference from RoboRacer.** The guide uses a Jetson NX, and the repo's README spoke of an "NVIDIA Jetson Orin Nano Developer Kit". We have the **Yahboom "SUB" kit** with its own carrier: "adopts a new official carrier board design, uses more voltage-resistant components, and a more stable high-current power supply solution supports 25W power mode, supports POE power supply and POE power supply output, and supports one-button power on and off" (**verified**, Amazon listing).

Yahboom's [Jetson board introduction](https://github.com/YahboomTechnology/Jetson-ORIN-NANO-SUPER/blob/main/02.Jetson%20basic%20course/01.Jetson%20board%20introduction/Jetson%20board%20introduction.pdf) labels the carrier's parts (**verified**, read 21 Dec 2026). The PoE parts are two headers, apart from the RJ45 jack:

| # | Yahboom's label | Where |
|---|---|---|
| 13 | "PoE interface" | small header just left of the RJ45 jack |
| 5 | "PoE reverse power supply interface (1x2pin)" | 2-pin header near the left USB ports |
| 14 | "Ethernet interface" | the RJ45 jack |

Reading of the labels (**inferred**, not stated by Yahboom): header 13 takes the PoE power that arrives on the Ethernet cable out to an external PoE module; the module returns DC through header 5 into the board. The carrier is a PoE *receiver*, only with that add-on module; the listing's "POE power supply output" is most likely header 5. The document has no PoE switch, setting or on/off instruction, and nothing that puts power onto the RJ45. With no module on headers 13 and 5 the PoE path is open.

The same page lists "USB 3.0*4", "DisplayPort interface", "Power interface" (the DC jack), "USB Type C" and the "Power switch button (SUB)", the only difference from NVIDIA's devkit it names (**verified**). It gives no DC input range, no voltages and no recovery pins.

**Why it is a problem.**
- PoE on the Ethernet port could damage the LiDAR, which is not a PoE device. Standard PoE (802.3af/at) detects the device first and gives a non-PoE device no power; passive PoE puts power on the line regardless. Per the board introduction above, the SUB carrier does neither on its own: **to confirm** on the board.
- DC input range and recovery pins: **not stated** in Yahboom's documentation (board introduction, "Get started quickly", "Network configuration"). The Yahboom store answers 429 to automated reads.

**Scope.** [BOTH].

**How to fix it.**
1. Keep headers 13 and 5 empty: no PoE module.
2. Before the first connection, measure the Jetson's RJ45 with the Jetson on: a spare cable plugged in, nothing at the other end, DC across pairs 1-2 against 3-6 and 4-5 against 7-8. About 0 V (or short pulses under 10 V): safe, plug the SL450 in. A steady 12, 24 or 48 V: passive PoE, do not connect; use a USB-to-Ethernet adapter for the SL450 instead (it takes one USB-A port, leaving exactly the 3 for VESC, Gemini and dongle).
3. Read the markings next to the DC jack for its input range.

**To buy.** Nothing.

**To fetch from the lab.** The Yahboom kit box with all accessories and the manual; a multimeter and a spare Ethernet cable.

---

## P12. USB cables, camera and gamepad

**Only in specific cases, low severity.** The Gemini cable is missing only if it is not in the box and none is at home. The gamepad is a problem only if its numbers on Linux do not match `joy_shaper.yaml`.

**Difference from RoboRacer.** The guide uses a USB hub for the VESC and the LiDAR (a USB Hokuyo). We have no hub: the Jetson has 4 USB-A ports (VESC, Gemini, dongle: enough). On NVIDIA's devkit they are "USB 3.2 Type-A (x4)", plus a USB-C port for data only (**verified**, NVIDIA hardware layout); the Yahboom carrier has the same "USB 3.0*4" and a "USB Type C" (**verified**, Yahboom board introduction, P11).

**Why it is a problem.**
- **Gemini 335L**: it connects over a USB 3.0 Type-C port for data and power, and Orbbec's quickstart says "Use the USB-C to USB-A cable to connect the camera's Type-C port" (**verified**, [Orbbec](https://www.orbbec.com/products/stereo-vision-camera/gemini-335l/)). That the cable is in the box and that longer cables (up to 3 m) must be USB-IF certified is **to verify**. It goes on a USB 3 port.
- **8BitDo Ultimate 2C gamepad**: the 2.4G adapter and the USB cable are in the box; compatibility is "Windows 10 and above, Android 9.0 and above" (**verified**, [8BitDo](https://www.8bitdo.com/ultimate-2c-wireless-controller/)). **Linux is not declared.** Its axis and button numbers on Linux may differ from the Mac's, where `joy_shaper.yaml` was set: the yaml marks them `[VERIFY]` and [Driving](../../docs/software/driving.md#button-and-axis-numbers) says to check them on the Jetson.
- **VESC → Jetson**: the BOM row "short (~1 ft) A USB-to-Micro USB cable" (renamed and marked red on 21 Dec) links an ANDTOBO 3-pack of nylon micro-USB cables whose listing contradicts itself (title "1M", contents "3 * 2 Meter") (**verified**, Amazon listing). They carry data (480 Mbps). Any of them works; the length is to check on the cables.

**Scope.** [TEST] (camera and pad), [CAR] (VESC).

**How to fix it.** On the Jetson: `ros2 topic echo /joy` with the pad, and compare with the numbers in `joy_shaper.yaml` (`make joy JOY_ARGS=--show` shows the numbers SDL sees on the host, which may differ from Linux). Use the Gemini's own cable. As a fallback there are USB-A → C cables and adapters at home (data and power, USB 3).

**To buy.** Nothing.

**To fetch from the lab.** The Gemini's USB-C cable, if it stayed in the box there.

---

## P13. Platform deck and mounts are not in the BOM

**In general, car only.** Without the platform deck and brackets the car cannot be assembled, ever. Nothing to do with the test at home.

**Difference from RoboRacer.** The guide mounts the VESC, the Jetson, the powerboard and the LiDAR on a laser-cut **Platform Deck** ("The Platform Deck is the laser cut piece"), with 25 mm standoffs and M3/M5 screws; the files are in a [Google Drive folder](https://drive.google.com/drive/u/1/folders/1o3jRww0UwfmjTBDACD8qu7SDabRzpr5g) (**verified**, chassis page). The deck stands on 45 mm M3 standoffs screwed into the chassis (TDD, chassis study; the BOM has 10, 6 needed). In the repo `hardware/cad/` is empty and the BOM has neither the platform deck nor the LiDAR and camera brackets. The BOM rows "6mm hex 14mm M3 standoffs" and "6mm hex 25mm M3 standoffs" shared one merged quantity, price and link: a YIXISI 140-piece M3 brass assortment with 5, 10, 15 and 20 mm spacers (+ 3 mm thread): **no 25 mm and no 14 mm** (**verified**, [Amazon listing](https://www.amazon.it/dp/B0942SBCCY)). Team decision (21 Dec): the kit covers both, with 15 mm spacers in place of 14 mm and a 20 mm + 5 mm stack for each 25 mm; the BOM note says so.

**Why it is a problem.** Without the deck, no part has a place on the car. The Rally VXL is not the Slash: the chassis 7422's hole pattern is to check on the real part (TDD). Brackets for the SL450 and the Gemini are not planned. The SL450 has two M3 holes with 7 mm of thread and two 6 mm locating holes on its bottom, two more M3 holes on its side, and comes with "a matching shock-absorbing base" (**verified**, datasheet sections 3.1 and 3.3).

**Scope.** [CAR].

**How to fix it.** Decide whether to laser-cut or 3D-print the platform deck (the guide links the files). Standoffs come from the kit: 15 mm for the 14 mm ones, 20 + 5 mm male-female stacked for the 25 mm ones. Design the SL450 bracket around its shock-absorbing base and the two bottom M3 holes.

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

**Fixed with this document.** `master_bom.xlsx` (those three rows renamed after what their links sell, a note pointing here, the whole row filled red (#FF5C5C); the standoff rows keep their names, with a note on the kit lengths; `master_bom.pdf` is not regenerated and still shows the old rows), README (Hardware: Yahboom SUB kit; this document in the runbooks table), TDD (compute row, chassis table row and T-11: EC5, powerboard feed), and [Docker](../../docs/software/docker.md#car-bringup-jet), "Car bringup", links here.

**Still open.** TDD T-07 (the VESC's udev rule), and a wiring runbook once the car is wired.

**Scope.** [BOTH].

---

# Final lists

## Must buy

- **EC5 → XT90 adapter** (battery → VESC) **or** the parts of the Y cable (EC5, XT90, 14–16 AWG wire, heat-shrink). [CAR, P04] Check the connector genders on the battery and the VESC first. Route B (Y cable) unless Ambimat confirms J9's current rating.
- **In-line fuse + holder** on the battery line, **and a second small fuse + holder** on the powerboard branch. [CAR, P05] Ratings for the team to decide.
- **EC5 charge lead** for the C150 charger, **only if the lab box has none.** [CAR, P07]

## Already ordered

- **Header pins:** ordered, not arrived yet. [CAR, BOM]

## Buy only if the lab does not have it

- DP→HDMI adapter. [TEST, P08]
- 3S LiPo voltage alarm. [CAR, P06] Recommended, not blocking.
- Antennas with the Wi-Fi card's connector, or a USB Wi-Fi dongle, only if the Yahboom antennas are missing. [P09]
- Material for the platform deck (laser or 3D print). [CAR, P13]

## Fetch from the lab, for the test at home

- The Yahboom kit's **antennas**, and the kit box with manual and accessories.
- The Yahboom kit's **19 V supply** (if not already at home).
- **Bench supply or 12 V / 1 A adapter** with leads, for the LiDAR.
- Multimeter, small screwdriver, wire stripper.
- **Monitor** (DP, or HDMI with an adapter), **USB keyboard and mouse**.
- **USB drive of 16 GB or more.**
- The Gemini's USB-C cable, if it stayed in the lab.
- Optional, to try the powerboard at home too: 1 powerboard and 1 5.5×2.5 male-to-male DC cable.

## Fetch from the lab, for the car (not needed at home)

- Powerboard, VESC, Zeee batteries (2), HTRC C150 charger with all its leads, fireproof bag.
- Traxxas Rally, screw and standoff kits, PPM cable, micro-USB cables, 4 → 3.5 mm bullet adapters (3), 200 mm 3S JST-XH leads, male-to-male DC cables.
- Soldering iron and heat-shrink, for the Y cable.

## Information still missing (answer or paste)

1. Yahboom "SUB" documentation: DC input range, recovery pins, box contents (antennas); PoE and ports are answered by the board introduction (P11). The Yahboom store answers 429 to automated reads.
2. Which connector the VESC has on the battery side (XT90 male or female), and the gender of the phase bullets.
3. The battery's EC5 gender.
4. Revision printed on the powerboard PCB, and the jack size of J7 and J10 (5.5 or 5.0 mm outer diameter).
5. The charger box's content (is there an EC5 lead?).
6. What the lab has: DP monitor, bench supplies, Linux x86 PC.
7. Whether Ambimat confirms J9's maximum current, and what J8 is for.
8. The Yahboom 19 V supply's label (voltage, current, plug).
