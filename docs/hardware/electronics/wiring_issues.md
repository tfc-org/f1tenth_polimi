# Wiring and power: open problems, what to buy

Only what is still open. A solved problem is removed from here, and this file goes when the last one is solved. What stays true is in [LiDAR](lidar_sl450.md), [Powerboard](powerboard.md) and [Jetson](../../software/jetson.md).

Checked claim by claim against the sources on 21 and 22 December 2026, updated on 31 December 2026.

## How to read this document

- **RoboRacer procedure** = the official build guide: [Putting it all together](https://f1tenth.readthedocs.io/en/main/getting_started/build_car/all_together.html), [Upper Level Chassis](https://f1tenth.readthedocs.io/en/main/getting_started/build_car/upper_level_chassis.html), [Autonomy Elements](https://f1tenth.readthedocs.io/en/main/getting_started/build_car/autonomy_elements.html). There is no `roboracer.ai/build` page (404). The guide is written for a **Traxxas Slash 4x4 + Jetson (Xavier) NX + Hokuyo LiDAR**. We have a **Traxxas Rally VXL + Jetson Orin Nano Super (Yahboom kit) + Orbbec SL450**: almost every difference comes from there.
- **Powerboard**: Ambimat's documents for the AE170 V02.04 board: [specifications](https://roboracer.ambimat.com/specifications.html), [resources](https://roboracer.ambimat.com/resource.html), the [user manual](https://roboracer.ambimat.com/files/roboracer-board.pdf), the [wiring guide](https://roboracer.ambimat.com/files/roboracer-pdu-wiring-connection-guide.pdf), and the [design files](https://roboracer.ambimat.com/files/roboracer-board.zip) (PCB BOM and schematic `AE170_PDU_02.04.pdf`, rev 02.04 of 26-03-2024).
- Scope: **[CAR]** = needed only for the final car (powerboard, VESC, battery, motor). **[BOTH]** = also on the bench.
- Each fact has one of these labels: **(verified)** read in the source named next to it, **(to verify)** inferred or not confirmed.

## Summary

| # | Problem | Scope | Severity |
|---|---|---|---|
| P01 | SL450 power on the car | CAR | High |
| P04 | Battery → powerboard and battery → VESC: no lead yet | CAR | High |
| P05 | No fuse on the battery or on the powerboard | CAR | High (safety) |
| P06 | LiPo voltage alarm and VESC cut-off | CAR | Medium: the alarm is required |
| P07 | The charger has no EC5 lead | CAR | Medium |
| P09 | Wi-Fi and antennas: the Superbat antennas do not fit | BOTH | Medium |
| P13 | Base and brackets: decided, not drawn yet | CAR | High |
| P15 | Battery fit and retention | CAR | Medium |

Solved and removed (the BOM's notes still name some; the full text is in git, commit `2ed5d25`):

| # | Was | Now in |
|---|---|---|
| P02, P03 | Jetson on 19 V, and its DC cable | [Powerboard](powerboard.md#outputs) |
| P08, P11 | DisplayPort only; Yahboom carrier and PoE | [Jetson, ports and power](../../software/jetson.md#ports-and-power) |
| P10 | Flashing JetPack | [Jetson, from scratch](../../software/jetson.md#a-new-jetson-from-scratch) |
| P12 | USB cables, camera, gamepad | [Driving](../../software/driving.md#button-and-axis-numbers) for the gamepad; the short cables are under [Must buy](#must-buy) |
| P14 | Repo docs to fix | Done |

---

## P01. SL450 power on the car

**Solved on the bench (24 Dec):** it runs from a 12 V DC, 1.5 A adapter, with XT60 connectors on both cables ([LiDAR](lidar_sl450.md#power)). What is left is the car's cable.

**Difference from RoboRacer.** The build page powers a Hokuyo from the powerboard's 12 V: brown (+) and blue (GND), with the warning "DO NOT MIX THESE UP OTHERWISE YOU WILL FRY YOUR VERY EXPENSIVE LIDAR" (**verified**, build page). The powerboard's Hokuyo headers J1 and J2 do not fit the SL450.

**Scope.** [CAR].

**How to fix it.**
1. A cable from screw terminal **J5 or J6** (12 V) to a **female** XT60, so that no live pins are exposed.
2. With the LiDAR unplugged, measure it once at the XT60: a positive 12 V with the red probe on `+`. Then label it.
3. Confirm that the LiDAR's red wire has the **1N5822 Schottky diode**, stripe towards the LiDAR: it blocks a swapped supply, and drops at most about 0.5 V. Without it, a wrongly wired source reaches the LiDAR.

**To buy.** 1N5822 diodes, if not fitted yet. One more XT60 pair, if there is no spare.

**To fetch from the lab.** Multimeter, soldering iron, heat-shrink, small screwdriver.

---

## P04. Battery → powerboard and battery → VESC: no lead yet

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

**To buy.** EC5 and XT90 connectors, the 5.5×2.5 plug with leads, 12 AWG and 18 AWG silicone wire. The team has the heat-shrink.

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
4. Planned: the stack stops the car when the VESC reads a low battery (limit and time: `TDD_F1tenth` DEC-28). It stops only the car: the Jetson and the LiDAR go on draining the pack, so the buzzer stays required.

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

## P09. Wi-Fi and antennas: the Superbat antennas do not fit

**Only in one case.** The Superbat antennas do not fit in general (likely), but the practical problem exists only if the Yahboom box has no antennas of its own, and it should have them.

**Difference from RoboRacer.** The guide screws two antennas onto the Jetson. The BOM has a 2-pack of **Superbat RP-SMA 8 dBi antennas with RG178 pigtails**, whose listing says: "this Pigtail cable is only suitable for Mini PCI-E network cards, not for M.2 NGFF network cards" (**verified**, Amazon listing). The Jetson's Wi-Fi is on **M.2 Key E** (devkit: "M.2 Key-E, Type 2230", populated with the included wireless module; Yahboom listing: "Built-in M.2 Key E wireless network module") (**verified**). Yahboom's development kit includes a power supply, two antennas, the Wi-Fi card (installed) and an SSD; the "Without SSD" kit leaves out the SSD and the preinstalled system (**verified**, Amazon listing). So ours should have the antennas: look in the box.

**Why it is a problem.**
- The Superbat pigtails end in U.FL (IPEX1) and may not mate with the card, if it uses MHF4 (**to verify** on the card).
- The Jetson's only Ethernet port goes to the LiDAR (P01): without antennas the car has no network once it drives. On the bench, SSH and the internet go through the USB-C cable ([Jetson](../../software/jetson.md)).

**Scope.** [BOTH].

**How to fix it.** Use the antennas in the Yahboom box. If there are none, a USB Wi-Fi adapter (one more USB port: the Jetson has 4 USB-A, 3 of them taken by the VESC, the Gemini and the pad's dongle).

**To buy.** Nothing if the Yahboom antennas are there. Otherwise antennas with the card's connector (check it first: MHF4 or U.FL → RP-SMA pigtails) or a USB Wi-Fi dongle.

**To fetch from the lab.** The Yahboom kit's antennas (and the box).

---

## P13. Base and brackets: decided, not drawn yet

**In general, car only.** Without the platform deck (our base) and the brackets the car cannot be assembled, ever. Nothing to do with the test at home.

**Difference from RoboRacer.** The guide mounts the VESC, the Jetson, the powerboard and the LiDAR on a laser-cut **Platform Deck** ("The Platform Deck is the laser cut piece"), with 25 mm standoffs and M3/M5 screws; the files are in a [Google Drive folder](https://drive.google.com/drive/u/1/folders/1o3jRww0UwfmjTBDACD8qu7SDabRzpr5g) (**verified**, chassis page). The deck stands on 45 mm M3 standoffs screwed into the chassis (TDD, chassis study; the BOM has 10, 6 needed). In the repo `docs/hardware/cad/` is empty and the BOM has neither the platform deck nor the LiDAR and camera brackets. The BOM rows "6mm hex 14mm M3 standoffs" and "6mm hex 25mm M3 standoffs" shared one merged quantity, price and link: a YIXISI 140-piece M3 brass assortment with 5, 10, 15 and 20 mm spacers (+ 3 mm thread): **no 25 mm and no 14 mm** (**verified**, [Amazon listing](https://www.amazon.it/dp/B0942SBCCY)). Team decision (21 Dec): the kit covers both, with 15 mm spacers in place of 14 mm and a 20 mm + 5 mm stack for each 25 mm; the BOM note says so.

**Why it is a problem.** Without the deck, no part has a place on the car. The Rally VXL is not the Slash: the chassis 7422's hole pattern is to check on the real part (TDD). The SL450 has two M3 holes with 7 mm of thread and two 6 mm locating holes on its bottom, two more M3 holes on its side, and comes with "a matching shock-absorbing base" (**verified**, datasheet sections 3.1 and 3.3).

**Scope.** [CAR].

**How to fix it.** Test-fit the battery first (P15): it sets the deck's height. Then draw our own base, decided on 31 December: a flat plate, printed in filament to check every hole on the chassis, then laser-cut in 3 mm aluminium from the same drawing. The LiDAR and the camera get a printed bracket each, on slots of the base (`TDD_F1tenth`, Base and brackets). Standoffs come from the kit: 15 mm for the 14 mm ones, 20 + 5 mm male-female stacked for the 25 mm ones. Design the SL450 bracket around its shock-absorbing base and the two bottom M3 holes.

**To buy.** The aluminium base, cut to our drawing, after the printed one fits.

**To fetch from the lab.** M3/M5 screw kits, standoffs, the chassis and the Traxxas.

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

**To buy.** A battery strap. The team has none; the alternative is a holder on the base.

**To fetch from the lab.** The chassis, a battery, the 45 mm standoffs.

---

# Final lists

## Must buy

Each item has its own row in `master_bom.xlsx`, under "To buy (not ordered yet)", except the battery strap and the base. [CAR] unless marked.

- **LiDAR power cable:** 1N5822 Schottky diodes, if not fitted yet. The connector is an XT60, already fitted. [P01]
- **Y cable:** EC5 connector, XT90 female, right-angle 5.5×2.5 plug with leads, 12 AWG and 18 AWG silicone wire. The team has the heat-shrink. [P04] Check the connector genders on the battery and the VESC first.
- **Two in-line fuse holders**, with a 60 A and a 5 A fuse. [P05]
- **3S LiPo voltage alarm.** [P06]
- **Battery strap**, unless the base holds the pack. [P15]
- **The aluminium base**, cut after the test-fit and the printed check. [P13, P15]
- **Short cables for the car:** 0.25 m Ethernet, 0.3 m micro-USB (VESC). The 1–3 m ones in the BOM suit the bench.

## Already ordered

- **Header pins:** ordered, not arrived yet. [CAR, BOM]

## Buy only if missing

- EC5 charge lead for the C150 charger, if its box has none. [CAR, P07]
- Antennas with the Wi-Fi card's connector, or a USB Wi-Fi dongle, if the Yahboom antennas are missing. [P09]

## Fetch from the lab, for the bench

- The Yahboom kit's **antennas**, if they are not in its box. [P09]
- The Gemini's USB-C cable, if it stayed in the lab.

## Fetch from the lab, for the car

- Powerboard, VESC, Zeee batteries (2), HTRC C150 charger with all its leads, fireproof bag.
- Traxxas Rally, screw and standoff kits, PPM cable, micro-USB cables, 4 → 3.5 mm bullet adapters (3), 200 mm 3S JST-XH leads, male-to-male DC cables.
- Soldering iron and heat-shrink, for the Y cable.

## Information still missing (answer or paste)

1. The Yahboom box: are the two antennas in it?
2. On the VESC: is the battery lead an XT90 male, are the phase bullets 4 mm female?
3. The battery's EC5 gender.
4. The revision printed on the powerboard PCB.
5. The charger box's content (is there an EC5 lead?).
6. The space between the battery and the platform deck (P15).
