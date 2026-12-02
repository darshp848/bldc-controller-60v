# Rev C hand-routing plan and status

Board script: `tools/make_pcb.py` (sections: placement, power, gate, ..., planes). Base: `hardware/base/revB_parts.kicad_pcb`.
Check loop: `bash tools/check.sh` (rebuild, kicad-cli DRC with refill and parity, summary). Pad lookup:
`tools/pads_of.py`, `tools/net_pads.py`. Final gates: vibe-pcb `vibe_pcb.py hardware pcb review`, neck checks.

## Decisions (settled)
- Placement follows MAB's MD80 v3.0 (`mech/md80_component_map/`): power stage, MCU, encoder, connectors as rev B;
  CAN transceiver U6 bottom at (149.4, 94.0), RS-422 U8 bottom at (168.2, 90.6), CAN ESD D70 bottom by J1,
  termination relay K1 bottom at (138.7, 92.0), gate resistors bottom next to each FET gate.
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
  (146.1,122.9); GHC lane (162.6,113.6) -> R24 -> (162.55,116.75); GLC lane (155.1,118.4) -> R25 -> (156.0,122.15);
  SPA (146.3,117.15); SPC (156.45,113.6); SNA and SNC run on F.Cu to the shunt pads.
- Encoder U7 (bottom, centre) has pads at x 146.4-147.88 and 152.12-153.6, y 97.85-102.15: no vias there.

## Status
- Done: placement (DRC: only the MD80-inherent AUX1/screw courtyard overlap), power-stage pours and vias,
  phase A gate drive (to be re-done for rotation 0), phase B/C lanes (to be re-done for rotation 0).
- To do: gate drive for rotation 0, MCU <-> driver (SPI, SO with filters C48-C50, nFAULT, EN, IN x6),
  regulators (U1 12 V buck, U2 5 V buck, U3 LDO), MCU support (crystal, decoupling, NRST, BOOT0, SWD), CAN, RS-422,
  AUX1/AUX2, LEDs, NTC inputs, VBUS sense, GND stitching, silkscreen/fab refs, review gates, docs.
