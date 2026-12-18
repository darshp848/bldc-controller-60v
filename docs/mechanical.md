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
| AUX1 (PicoBlade 6) | y = 21.0, x = +3.15 ... -3.10 | 0.5 mm drill, 1.25 mm pitch, pin 1 at +x |
| AUX2 (PicoBlade 8) | x = 20.5, y = -2.60 ... +6.15 | 0.5 mm drill, pin 1 at -y |
| Phase wire holes | (-5.8, -24.8), (0, -25.0), (5.8, -24.8) | 1.9 mm drill |
| Motor thermistor pads | (15.43, -19.35), (15.43, -21.05) | 0.8 mm drill |
| Encoder IC | (0, 0), bottom side | TSSOP-14, 1.2 mm tall (MD80 part is also 1.2 mm) |

Height envelope measured from the STEP: components reach **4.0 mm above** the top copper
(excluding connectors) and **2.3 mm below** the bottom (`docs/design/00_requirements.md`, R6).
Heights below are for the parts of `docs/design/09_change_list.md`.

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
- **SOIC-8** (U6 TCAN1044, U8 MAX3490), 1.75 mm.
- **K1**, Omron G3VM-101UR (VSON-4), 1.3 mm (block 08). The CPC1017N SOP-4 it replaces was 2.1 mm.
- **C76**, KEMET C1206C222J1GACTU (2.2 nF C0G 1206), 1.2 mm maximum by DigiKey's listing.

The notes do not list the heights of U2 (TPS62932, SOT-583-8) or U9 (TPS2552, SOT-23-6). Check both datasheets
against the envelope before ordering.

## Things to verify before the first build

1. **Micro-Fit pin assignment.** MAB's diagram shows columns CAN / GND / VCC with CAN H on the
   row nearest the board, but the picture does not say which way round it is drawn. The
   board uses: edge row (x = -21.98) CAN H / GND / VBUS at y = +10 / +7 / +4, rear row
   CAN L / GND / VBUS. Check continuity against a genuine MD80 or a MAB cable before power-up;
   getting this wrong puts 60 V on CAN. The mapping is one line (`MICROFIT_PINS` in
   `tools/design.py`). The CAN side does not tolerate a short to a 60 V bus: the TCAN1044A is
   rated +/-58 V on the bus pins. The new ESD diode D70 (PESD2CANFD60LT-QR, 60 V working) and
   termination switch K1 (G3VM-101UR, 100 V) do survive it while K1 is off. If K1 is on, R71 takes
   about 26 W and opens (block 08). Whether to claim "CAN survives a short up to 58 V" or move
   to a higher-rated transceiver is an open owner decision (block 08).
2. **AUX pin order.** Pin 1 = +5 V is assumed at the end shown on MAB's AUX photos
   (+x end for AUX1, -y end for AUX2). Same check with a MAB encoder cable.
3. **Screw notch next to AUX1.** The only remaining DRC error is J3's courtyard touching the
   screw-head keep-out of the notch at (-7.12, 26.57). The MD80 has the connector in the same
   place, so it fits in practice, but look at it with the real screw.
4. **3D models.** The Micro-Fit, phase-pad and mechanical footprints have no 3D model yet, so
   the KiCad 3D view does not show the connector bodies.
