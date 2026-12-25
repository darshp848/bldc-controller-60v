# Mechanical compatibility with MD80 v3.0

The board has to drop into the same actuators MAB sells with the MD80 (their CubeMars /
T-Motor based actuators and MA series). Every mechanical feature is taken from MAB's
`MD80_V3.0_simplified.step` (public 3D-model folder linked from the MD80 docs page).

## How the geometry was extracted

`tools/analyze_step.py` loads the STEP with CadQuery, picks the 1.6 mm PCB solid, and
dumps its top-face outline and every circular hole to `mech/md80_v3_mech.json`. From that:

- `tools/gen_pcb.py` copies the outline (lines and arcs) to Edge.Cuts unchanged.
- `tools/gen_fp.py` builds `MD80_V3_Mechanical` (holes + keep-outs) from the hole list.
- `tools/check_fit.py` compares every drilled hole on our board with every round hole in
  the STEP. Result (`mech/fit_check.txt`): **36 holes, worst position error 0.000 mm,
  all diameters equal.**

Coordinates below are STEP coordinates, origin on the rotor axis, +Y towards AUX1.

| Feature | Position (mm) | Size |
|---|---|---|
| Mounting holes (4) | (+/-15.5, +/-15.5) | 3.2 mm, M2.5 DIN912; 4.8 mm standoff keep-out both sides |
| Edge screw notches (3) | (26.56, -7.12), (-7.12, 26.57), (-19.45, -19.45) | R1.6 half-holes, 4.5 mm head keep-out |
| Micro-Fit pegs | (-26.3, +7.0), (-26.3, -7.0) | 3.0 mm (the lower one is a non-round cut-out in the STEP; modelled as 3.0 mm) |
| Micro-Fit J1 / J2 pins | x = -21.98 / -18.98, y = 4, 7, 10 and -4, -7, -10 | 1.07 mm drill, 3.0 mm pitch |
| What J1 / J2 carry, by row | J1 / J2: y = 10 / -4 CAN, y = 7 / -7 GND, y = 4 / -10 VBUS | see "Marks" below |
| AUX1 (PicoBlade 6) | y = 21.0, x = +3.15 ... -3.10 | 0.5 mm drill, 1.25 mm pitch, pin 1 at +x |
| AUX2 (PicoBlade 8) | x = 20.5, y = -2.60 ... +6.15 | 0.5 mm drill, pin 1 at -y |
| Phase wire holes | (-5.8, -24.8), (0, -25.0), (5.8, -24.8) | 1.9 mm drill |
| Motor thermistor pads | (15.43, -19.35), (15.43, -21.05) | 0.8 mm drill |
| Encoder IC | (0, 0), bottom side | TSSOP-14, 1.2 mm tall (MD80 part is also 1.2 mm) |
| Encoder magnet (on the rotor) | on the axis, 0.5 mm offset at most, 0.2 degrees tilt at most | diametric, 6 mm dia. x 2.5 mm, **1.2 +/-0.2 mm from the magnet to the IC**, 2.4 mm to the PCB. **Holder of plastic, aluminium or brass, not of steel or another magnetic material** |

The magnet row is from MAB's documentation, "Auxiliary Encoders" page, axial configuration, which covers the on-board encoder of every
MD variant (read 22 Dec 2026). MAB does not give the magnet's grade. With N35H (ASSUMED) block 08 calculates 55 mT nominal at the
sensor and 42-67 mT over gap and temperature, inside its 35-70 mT range. That is for a holder that is not magnetic: steel leads the field
away from the sensor. Read the field of the real magnet in its real holder before the board is mounted (`docs/bringup.md`, step 30, item 4).

**Marks at the connectors (22 Dec 2026, change list D24).** The silkscreen says what each position carries, on both sides:

| Connector | Printed | What it means |
|---|---|---|
| J1, J2 | CAN, -, + beside the rows; H and L above the columns | CAN row, GND row, VBUS row; CAN H in the outer column, CAN L in the inner one |
| J3, J4 | a triangle at pad 1 | pad 1 is Molex circuit 1, +5V_AUX |
| J5 | nothing | two wire pads for a thermistor, no polarity |
| J10, J11, J12 | A, B, C | the phase |

J1 and J2 have **no pin-1 mark on purpose**. The schematic numbers their pads the other way round from Molex's circuit numbers (change list section 16,
finding 2), so a cable crimped by number would put the bus voltage on CAN. Go by the printed function. On the top side the fitted housing covers
CAN, - and the left +; H, L and a second + stay visible.

**Copper around the screws (19 Dec 2026, change list section 15).** The board's ground is isolated from the housing at
every screw. On both outer layers the copper fills stop 2.75 mm from the centre of each mounting hole (standoff radius
2.4 mm + 0.35 mm of screw shift) and 2.5 mm from each edge notch. Solder mask is not relied on. Measured on the
board of 20 Dec 2026, the nearest copper of each kind to a mounting-hole centre, with a shifted 4.8 mm standoff reaching
2.75 mm:

| Copper | Distance (mm) |
|---|---|
| U1 pin 9 pad (GND, under solder mask), top | 2.80 |
| VBUS fill at the two lower holes, top (under solder mask) | 2.90 |
| +5V, GND and PHA vias at (162.45, 85.20), (162.45, 83.60), (137.30, 117.36) | 2.90, 2.96, 2.96 |
| C21 pin 1 (+5V), bottom: the nearest bare pad | 3.03 |
| R7 pin 2, J5 pin 1, U9 pin 6, U1 pin 5 | 3.12, 3.15, 3.16, 3.18 |
| R24, U8 and C64, after their move | 3.26, 3.26, 3.28 |

On the inner layers the ground copper stops 0.65 mm from every screw hole wall and notch edge, and tracks and power copper stop 0.60 mm or more from
them (22 Dec 2026, change list D20; it was 0.25 mm).

A standoff wider than 4.8 mm, or a washer, needs this checked again.

Height envelope measured from the STEP: components reach **4.0 mm above** the top copper
(excluding connectors) and **2.3 mm below** the bottom (`docs/design/00_requirements.md`, R6).
Heights below are for the parts of `docs/design/09_change_list.md`.

**The envelope is proven only at single spots (22 Dec 2026).** Those two numbers are the tallest MD80 part on each side, applied to the
whole side. The actuator's housing may leave less room elsewhere. Our tall parts against the MD80's parts at the same place
(`mech/md80_component_map/md80_parts.csv`):

| Our part | Our height | MD80 there |
|---|---|---|
| L1, top, x 143.5-154.2, y 81.2-91.2 (KiCad mm) | 4.0 mm | 1.25 mm at most inside that area. The MD80's 4.0 mm part is one 5 x 5 mm block at (139.3, 79.5) |
| L2, bottom, centre (139.6, 84.3) | 2.0 mm | no part |
| Bus capacitors, bottom row C112-C123 | 1.9 mm | 1.6 mm |

Solder and coating add to our heights. **Before mounting, check the actuator's cover at L1 and its back plate at L2 and C112-C123.** Only
a real actuator or its housing CAD can settle this.

Top side, tallest parts:

- **L1**, Panasonic ETQ-P4M101KVC, 10.7 x 10.0 x 4.0 mm max (Panasonic AGL0000C63), exactly the 4.0 mm
  limit. Centre (148.88, 86.15), pads along x; footprint 12.6 mm long with an 11.7 x 11.0 mm top-copper and via
  keep-out under the body. It replaced the Eaton SDCHA1V8040-101-R (8.0 x 8.0 x 4.0 mm), which failed its own
  datasheet (change list section 4, D12). The old L1 (Wurth MAPI-4020) was 2.1 mm.
- **D1**, 5.0SMDJ60A (SMC), 2.3 mm.
- **Bus capacitors** C100-C107 and C5, TDK C3216X7S2A225K160AE, 1.9 mm maximum (block 03).
- **C10**, Samsung CL31B106KLHNNNE (1206), 1.8 mm maximum (block 05), on the top side since the L1 re-layout (the
  old C10, a 1210 at 2.5 mm nominal, sat on the bottom and did not fit the 2.3 mm envelope).

Bottom side, tallest parts:

- **L2**, Wurth 74438336033 (MAPI-3020), 2.0 mm (block 06).
- **Bus capacitors** C108-C123, TDK C3216X7S2A225K160AE, 1.9 mm maximum (block 03).
- **C40 and C78**, Murata GRM31CD71H106KE11L (1206), 1.8 mm maximum (block 02). C77, the third one, is on the top.
- **SOIC-8** (U6 TCAN1044, U8 MAX3490), 1.75 mm.
- **K1**, Omron G3VM-101UR (VSON-4), 1.3 mm (block 08). The CPC1017N SOP-4 it replaces was 2.1 mm.
- **C76**, KEMET C1206C222J1GACTU (2.2 nF C0G 1206), 1.2 mm maximum by DigiKey's listing.
- **C25 and C33**, Murata GRM21AR72A224KAC5L (0805), 1.0 mm maximum, and **R34 and R36**, Vishay WSLP0603R0470FEA (0603), 0.53 mm
  maximum (change list section 18, D36).
- **U2**, TPS62932 (SOT-583-8), 0.6 mm maximum (TI drawing DRL0008A).

**U9**, TPS2552 (SOT-23-6), is on the top side: 1.45 mm maximum (TI's SOT-23 drawing).

## Signal levels at J3, J4 and J5

**Rule: connect 3.3 V logic only, and nothing that drives a signal pin while this board is off.** Power the device from pin 1
of the same connector: then it is off whenever the board is off.

**Different from the MD80:** MAB calls its AUX pins 5 V tolerant and recommends 3.3 V. Here **AUX1 is not 5 V tolerant.** Its
clock and data lines also run to the encoder chip on the board (U7, AS5147P, on 3.3 V), and that chip allows no more than its
supply + 0.3 V at an input. The 470 Ohm resistors keep a wrong connection to 5 V from doing harm at once. They do not make it
a permitted level.

| Pin | Signal | What is behind it | Highest voltage from outside, board on | Board off |
|---|---|---|---|---|
| J3.1, J4.1 | +5 V out | U9, current limiter, 232-306 mA for both together | output, never feed it | never feed it |
| J3.2, J4.2 | GND | ground | - | - |
| J3.3 | SPI CS | R75 470 Ohm, MCU PB9 | output, 3.3 V | nothing |
| J3.4 | SPI SCK | R72 470 Ohm, MCU PB3 **and U7** | output, 3.3 V | nothing |
| J3.5 | SPI MOSI | R74 470 Ohm, MCU PB5 **and U7** | output, 3.3 V | nothing |
| J3.6 | SPI MISO | R73 470 Ohm, MCU PB4 **and U7** | **3.3 V.** 5 V pushes up to 3.5 mA into U7 | nothing |
| J4.3 | GPIO A | R77 470 Ohm, MCU PB6 | 5.0 V in use, 5.5 V is the damage limit. Use 3.3 V | nothing (the pin alone would stand 5 V) |
| J4.4 | GPIO B | R78 470 Ohm, MCU PB7 | output: the firmware sends its timing pulse here. Connect only a scope | nothing |
| J4.5, J4.6 | RS-422 Y, Z | U8, MAX3490E, always driving | output | -7.5 to +12.5 V (damage limits) |
| J4.7, J4.8 | RS-422 A, B | U8; R76 120 Ohm between them, R83 / R84 680 Ohm to +3V3 / GND | RS-422 levels; -7.5 to +12.5 V are the damage limits | the same, but A then feeds the +3V3 rail through R83 |
| J5 | motor thermistor | R79 10 kOhm to +3V3A, R80 1 kOhm, MCU PB1 (analogue) | a thermistor only, **not 5 V tolerant** (4.0 V is the damage limit) | nothing |

- **Why "nothing" with the board off.** PB3, PB5, PB7 and PB9 stand 3.6 V above their supply in use (5.5 V at most), and 4.0 V
  above it before damage. With the supply at 0 V that is less than 5 V. U7 then allows only 0.3 V, and a driven line feeds the
  3.3 V rail through it. PB4 and PB6 stand 5 V also without a supply, but PB4 shares its line with U7.
- **A 5 V device on our +5 V can go above 5.0 V:** the +5 V rail may be up to 5.17 V (block 06). That is over the value for
  use of GPIO A and under its damage limit.
- **The 3.5 mA** are the worst case (block 08): highest +5 V, lowest +3.3 V, resistor 1 % low.
  (5.17 - 3.25 - 0.3) V / 465 Ohm = 3.5 mA. With exactly 470 Ohm it is 3.4 mA.
- **5 V inputs.** The board drives 3.3 V. A 5 V CMOS input needs 3.5 V to read a "1" (block 08), so it may not work.
- **GPIO A is not a brake output here.** On the MD80 it can switch a holding brake. This firmware uses it only as an input.
- Sources: STM32G491 data sheet DS13122 Rev 4, Tables 12, 14 and 17; AS5147P data sheet, Table 3; MAX3490E data sheet, absolute
  maximum ratings; block 08, "AUX ports"; MAB's [MD80 60V page](https://mabrobotics.github.io/MD80-x-CANdle-Documentation/MD/MD80HV.html),
  read 24 Dec 2026.

**The motor thermistor** must be 10 kOhm at 25 C with B = 3380 K. That is
[MAB's own part](https://www.mabrobotics.pl/product-page/thermistor) (10 kOhm +/-1 %, B 3380 K, read 24 Dec 2026). The
firmware's curve is the one of block 08 (B25/50 = 3380 K, B25/100 = 3455 K; the values of the Murata part TH1). What the board
shows with another B, calculated with the firmware's own formula:

| True temperature | B = 3380 K up to the top | B = 3950 K |
|---|---|---|
| 80 C | 79.1 C | 89.9 C |
| 100 C | 98.0 C | 113.4 C |
| 120 C | 116.6 C | 136.9 C |

With 3380 K the board reads up to 3.4 K low at 120 C: set the motor's limit 5 K lower than you want it. For MD80 boards older
than 2.2 MAB names a 100 kOhm part (NTCMHP100K). **It must not be used here:** at 100 C it reads about 25 to 35 C.

## Things to verify before the first build

1. **Micro-Fit pin assignment (settled 21 Dec 2026).** Matches MAB in all six positions. MAB's MD80
   diagram is drawn from outside the board, latch up, as the photo under it shows: top row CAN L /
   GND / VCC, bottom row CAN H / GND / VCC, left to right. The wire side of a plug shows the same order. Looking into
   the plug's contact openings the order is mirrored: VCC / GND / CAN, left to right. MAB's photo of the CANdle and CANdle HAT
   shows the same wire colours in the same places. The board uses: edge row (x = -21.98, the bottom
   row) CAN H / GND / VBUS at y = +10 / +7 / +4, rear row CAN L / GND / VBUS. **Our pad numbers are
   not Molex's circuit numbers** (Molex 1-6 = our 3, 2, 1, 6, 5, 4): use a MAB cable, or wire a new
   one by position, never by the numbers in the schematic. The wrong way round puts 60 V on CAN. The mapping is one line (`MICROFIT_PINS` in
   `tools/design.py`). The CAN side does not tolerate a short to a 60 V bus: the TCAN1044A is
   rated +/-58 V on the bus pins. The new ESD diode D70 (PESD2CANFD60LT-QR, 60 V working) and
   termination switch K1 (G3VM-101UR, 100 V) do survive it while K1 is off. If K1 is on, R71 takes
   about 26 W and opens (block 08). Whether to claim "CAN survives a short up to 58 V" or move
   to a higher-rated transceiver is an open owner decision (block 08).
2. **AUX pin order (settled 24 Dec 2026).** Matches MAB in all 14 positions. MAB's pictures of AUX1 (board "MD80_HW v2.0") and
   AUX2 ("MD80_HW v2.1") name every pin
   ([AUX1](https://mabrobotics.github.io/MD80-x-CANdle-Documentation/_images/aux1_connector_pinout_HW2.1.jpg),
   [AUX2](https://mabrobotics.github.io/MD80-x-CANdle-Documentation/_images/aux2_connector_pinout.jpg)). The screw notch beside
   each connector fixes which end is which: at AUX1 the notch is at the MISO end (our notch (-7.12, 26.57), J3 pin 6), at AUX2
   at the +5V end (our notch (26.56, -7.12), J4 pin 1). The pictures show hardware 2.x. MAB uses the same pictures on its page
   for the 60 V board, and shows none of hardware 3.0. The signal levels are not the same: see "Signal levels" above.
3. **Screw notch next to AUX1.** The only remaining DRC error is J3's courtyard touching the
   screw-head keep-out of the notch at (-7.12, 26.57). The MD80 has the connector in the same
   place, so it fits in practice, but look at it with the real screw.
4. **3D models.** The Micro-Fit, phase-pad and mechanical footprints have no 3D model yet, so
   the KiCad 3D view does not show the connector bodies.
5. **Program before mounting.** The J6 cable's pins and clip need room under the board. After tightening the screws, measure +5V to
   GND: C21 sits 3.03 mm from a screw hole. The full bench procedure is `docs/bringup.md`.
