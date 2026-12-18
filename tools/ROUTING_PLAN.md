# Rev C hand-routing plan and status

> Working notes from the rev C routing, 2-5 Dec 2026, kept as history. Positions, values and the stack-up have changed
> since (L1 re-layout of 11 Dec, reviews of 12 and 13 Dec): for example K1 is at (133.4, 91.8), R82 / C76 are 1.8 ohm /
> 2.2 nF, C67 sits beside U5 and all six layers are 2 oz. `tools/make_pcb.py` and the board file are the authority;
> `docs/design/09_change_list.md` lists every change.

Board script: `tools/make_pcb.py` (sections: placement, power, gate, ..., planes). Base: `hardware/base/revB_parts.kicad_pcb`.
Check loop: `bash tools/check.sh` (rebuild, kicad-cli DRC with refill and parity, summary). Pad lookup:
`tools/pads_of.py`, `tools/net_pads.py`. Final gates: vibe-pcb `vibe_pcb.py hardware pcb review`, neck checks.

## Decisions (settled)
- Placement follows MAB's MD80 v3.0 (`mech/md80_component_map/`): power stage, MCU, encoder, connectors as rev B;
  RS-422 U8 bottom at (168.2, 90.6), CAN ESD D70 bottom by J1, termination relay K1 bottom at (138.7, 92.0),
  gate resistors bottom next to each FET gate.
- Deviations from the MD80 placement, made during routing (each to free a lane or a via site):
  CAN transceiver U6 bottom at (158.5, 84.6) north of the MCU (MD80 / rev B: 149.4, 94.0), C72 beside it;
  SWD header J6 turned 180 deg and 2.55 mm east, C67 beside it; status LEDs D60 / D61 and R61 / R62 beside their MCU
  pins; R75 (AUX_nCS) on top; 5 V buck U2 / C12 / C10 / C7 turned so SW and VOS face L2; R3 / R4 / R5 / R7 / C8
  re-oriented to face their U1 pins; R70, R71, R76-R78, C70, C71, C73, C74, R41 moved next to the pins they serve.
- Gate driver U4 at (145.0, 97.3), rotation 0 (rev B orientation): phase A pins face left, phase B/C pins face
  down, SO/SPI/nFAULT face the MCU. (Rotation 90 was tried and dropped: its B/C lanes cut across the MCU signals.)
- Layers: F parts + power pours; In1 solid GND; In2/In3 signals (+ GND fill); In4 VBUS plane + phase copper; B parts,
  VBUS strip under the second capacitor row, GND fill.
- Power copper is pours with solid pad connections; layer changes through 0.8/0.4 via arrays. Phase copper on F
  and In4 in parallel, joined by 5 + 4 vias per phase; low-side source of phase B grounded through 4 x 0.8/0.4 and
  3 x 0.6/0.3 vias to In1.
- Channels through the DC-link via band (y 104-113) for gate/Kelvin lanes: A x 141.4-144.3, B1 x 146.7-148.6,
  B2 x 152.4-155.0, C x 157.6-159.6 (VBUS vias omitted there).
- FET-end vias (fixed): GHA lane (142.82,114.25) -> R20 -> GHA_G (142.75,116.5); GLA lane (142.82,113.3) -> R21 ->
  GLA_G (142.9,117.4); GHB lane (152.85,113.6) -> R22 -> (152.85,116.5); GLB lane (147.45,122.9) -> R23 ->
  (146.1,122.9); GHC lane (162.6,113.6) -> R24 -> (162.55,116.75); GLC lane (154.45,118.4) -> R25 -> (156.0,122.15)
  (at the LSC pour's west edge, so LSC reaches RS3.1 at the shunt pad's full 2 mm width, as LSA does);
  SPA (146.3,117.15); SPC (156.45,113.6); SNA and SNC run on F.Cu to the shunt pads.
- Encoder U7 (bottom, centre) has pads at x 146.4-147.88 and 152.12-153.6, y 97.85-102.15: no vias there.

## Status
- Done, all hand-routed: placement, power-stage pours and vias, gate drive (`r_gate.py`), MCU fan-out and
  MCU <-> driver, crystal, decoupling, NRST, BOOT0, SWD, LEDs, CAN, RS-422, AUX1 / AUX2 (`r_mcu.py`), supplies, NTCs,
  VBUS sense, +3V3A, snubbers (`r_pwr.py`).
- Gates on the current board: DRC 0 unconnected, parity 0, 1 error (the MD80-inherent MECH1 / J3 courtyard overlap);
  copper hygiene 0 / 0 / 0 / 0; `tools/screw_rings.py` 4 holes clear (2.88 mm head ring, GND allowed); `dru_lint` 0
  problems; neck checks: VBUS J1 -> Q1/Q3/Q5, PHA/PHB/PHC (both FETs -> phase pad) and GND J1 -> RS1/RS3 survive
  3.0 mm, TVS D1 too; LSA / LSC survive 2.0 mm (cut at 2.5: the shunt pad is 2.03 mm wide); `tools/edge_gap.py`:
  60 V copper >= 0.5 mm from the edge on every layer.
- Silkscreen: `tools/silk.py` (last board-script section) moves each clashing reference to a free spot beside its
  part and drops footprint silk within 0.3 mm of the board edge (L1's outline). 0 silk warnings, no reference hidden.
- Helpers: `tools/vias_in.py`, `tools/tracks_in.py` (copper in a rectangle), `tools/gnd_islands.py` (outer GND
  islands with no via), `tools/via_spot.py` (free via spots near a pad), `tools/fid_spots.py`, `tools/edge_gap.py`,
  `tools/sync_base.py` (base board follows netlist footprint changes), `tools/stackup.py`.

## Review round, 2 Dec 2026 (three independent reviewers: power stage, routing, parts)
Fixed: copper stack-up written into the board (2 oz F/B/In4, 1 oz In1-In3); VDRAIN slew filter (R82 22 ohm, C76
2.2 uF); green LED sinks into PC13; R8 340k, R71 110, C40 22 uF, C7 50 V, snubber R MPN; VBUS / phase via rows at
1.5 mm pitch (In1 webs under the bridges); TVS D1 four vias and its own pour; LSA on In2 + In3, LSC on In2;
commutation caps solid with own vias, C26 moved to phase B; GND vias for C40/C76, C41, C5, C62, C74, D70, the MCU
analog cap row and U1's exposed pad; SPA under SNA; SHC at Q5's source; 60 V copper 0.5 mm off the edge; +5V In4
pour notched under the bottom-side encoder / SPI3 / nFAULT lanes; vias out of U3.2's and R3.1's pads; C64 / R7 pads
kept out of pours (tombstoning); six fiducials.
Not fixed, with reason:
- (Fixed in a follow-up the same day: L1 is now a Wurth 74438356220, 22 uH, Isat 2.45 A, in the same 4 x 4 mm spot,
  with the buck at 1 MHz. Re-placing the buck for a 6 x 6 mm 47 uH part was dropped: those parts are 4.2-4.5 mm
  tall, over the MD80's 4.0 mm top-side envelope.)
- CAN has no CAN-to-VBUS fault tolerance (TCAN1044A +/-58 V); docs/mechanical.md says so. Check the Micro-Fit
  orientation against a real MD80 before power-up.
- MCU analog caps (C65/C66/C17, C61) stay 5-7 mm from pins 20/21/23: no room on either side at the pins without
  moving the NTC parts and fan-out vias; their returns now go straight to In1.
- NRST cap C67 stays at J6: no bottom-side site near pin 7's via (ENC_nCS, crystal and VBUS_SENSE vias).
- U6's bypass C70 stays on top: a bottom cap across pins 2 / 3 overlaps U6's courtyard or puts +5V in MECH1's
  (165.5, 84.5) screw ring.
- CAN_TERM_EN on In4 crosses under the bottom-side encoder / SPI3 / nFAULT lanes (0.45 mm gap in their reference);
  no via site for an In2 hop there.
- Minor items left: series R on the SOx outputs (the DRV8353 datasheet gives no load guidance beyond 60 pF), CAN
  pair balance / R71 at K1, GLC / SPC vias near the encoder axis, TEMP_FET in channel C, Q3 pin 1's 1.35 mm ledge.
- Loop inductance of the rev C copper not re-simulated (sim/loop_inductance.py was run on rev B).
