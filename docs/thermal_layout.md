# Thermal and layout notes

The numbers here come from block 01 of the design record, `docs/design/01_power_stage.pdf` (11 Dec 2026),
unless another note is named. Nothing has been measured.

## Losses (block 01, Table A)

Conditions: every FET at Tj = 150 C (an upper bound), 50 kHz, IDRIVE 150 mA source / 300 mA sink, VGS 10 V,
typical switching charges. Scope of each column:

- **Hot FET:** the hottest single FET. For running points it is any FET, averaged over an electrical cycle.
  For P3 (locked rotor) it is the hard-switched FET of the loaded leg.
- **Leg:** both FETs of that leg.
- **Six FETs:** the whole bridge.
- **Non-FET:** everything else on the board (shunts, phase copper, gate drive, regulators, bus capacitors).
- **Board:** six FETs plus non-FET.

| Point | Bus [V] | Hot FET: cond. / sw. / diode = total [W] | Leg [W] | Six FETs [W] | Non-FET [W] | Board [W] |
|---|---|---|---|---|---|---|
| P1 20 A rms | 48 | 0.9 / 1.4 / 0.3 = **2.6** | 5.2 | 15.5 | 1.5 | 17.0 |
| P1 20 A rms | 60 | 0.9 / 1.7 / 0.3 = **2.9** | 5.8 | 17.3 | 1.5 | 18.7 |
| P2 80 A amplitude (56.6 A rms) | 48 | 7.1 / 4.2 / 0.9 = **12.1** | 24.3 | 72.9 | 5.6 | 78.5 |
| P2 80 A amplitude (56.6 A rms) | 60 | 7.1 / 5.0 / 0.9 = **13.0** | 25.9 | 77.8 | 5.6 | 83.4 |
| P2 80 A rms (113 A amplitude) | 48 | 14.4 / 6.2 / 1.3 = **21.9** | 43.8 | 131.3 | 10.4 | 141.7 |
| P2 80 A rms (113 A amplitude) | 60 | 14.4 / 7.4 / 1.3 = **23.1** | 46.2 | 138.6 | 10.4 | 149.0 |
| P3 80 A DC, duty 0.5 | 48 | 14.1 / 13.5 / 0.0 = **27.6** | 44.6 | 73.8 | 4.8 | 78.6 |
| P3 80 A DC, duty 0.5 | 60 | 14.1 / 16.1 / 0.0 = **30.2** | 47.3 | 78.8 | 4.8 | 83.6 |
| P3 80 A DC, duty 0.9 | 48 | 25.4 / 13.5 / 0.0 = **38.9** | 44.6 | 73.8 | 5.5 | 79.2 |
| P3 80 A DC, duty 0.9 | 60 | 25.4 / 16.1 / 0.0 = **41.5** | 47.3 | 78.8 | 5.5 | 84.3 |
| P3 113 A DC, duty 0.5 | 48 | 28.7 / 20.2 / 0.0 = **48.9** | 82.0 | 132.2 | 8.8 | 140.9 |
| P3 113 A DC, duty 0.5 | 60 | 28.7 / 24.2 / 0.0 = **52.9** | 86.0 | 139.7 | 8.8 | 148.5 |
| P3 113 A DC, duty 0.9 | 48 | 51.7 / 20.2 / 0.0 = **71.9** | 82.0 | 132.2 | 10.1 | 142.2 |
| P3 113 A DC, duty 0.9 | 60 | 51.7 / 24.2 / 0.0 = **75.9** | 86.0 | 139.7 | 10.1 | 149.7 |

- Non-FET items at P1, 48 V: shunts 0.20 W, phase copper 0.39 W, gate drive 0.26 W, regulators 0.5 W and bus
  capacitors 0.1 W (the last two ASSUMED from blocks 05-06 and 03).
- At P1, 48 V the hot FET's 2.6 W is 55 % switching: switching dominates at this current.
- Block 01's Table B gives the worst corner (VGS 7.5 V, maximum switching charges): 22.8 W per board at P1,
  48 V, and up to 189.9 W at P3.
- The earlier budget here (about 9 W per board) used 40 kHz and IDRIVE 300/600 mA. Those settings give
  11.1 W for the six FETs at 150 C; at 50 kHz and 150/300 mA the six FETs take 15.5 W.

## Peak current: derated

The board cannot carry the MD80's 80 A for 2 s (owner decision D2, 11 Dec 2026: the peak is derated and a
separate heat sink is designed later). The firmware enforces the derated peak with a junction-temperature
estimate (docs/firmware.md, "Peak current").

Largest locked-rotor current with Tj <= 150 C at 2 s, from 40 C (bisected on block 01's thermal model):

| Duty, bus | As built | With via-in-pad arrays |
|---|---|---|
| 0.5, 48 V | 40 A | 50 A |
| 0.5, 60 V | 37 A | 46 A |
| 0.9, 48 V | 36 A | 44 A |
| 0.9, 60 V | 33 A | 41 A |

- At 80 A locked rotor, 60 V, as built, the hottest FET passes 150 C in 0.14 s from 40 C.
- Running at 80 A amplitude it passes 150 C in 0.54 s (60 V) as built and 0.96 s with the vias.
- Holding 80 A for 2 s would need the board-side impedance under the hot FET at 2 s to be at most 3.05 K/W
  (duty 0.5, from 40 C; 2.06 K/W at duty 0.9; 1.73 K/W from 80 C). As built it is 9.08 K/W, 6.42 K/W with
  the vias. No via arrangement in a 1.6 mm board closes that; it takes lower loss, more silicon, or a heat
  sink on the package.
- Dropping to 20 kHz while stalled takes the hot FET from 30.2 to 20.6 W (duty 0.5, 60 V). That alone does not
  rescue 80 A.

## Thermal vias in the FET drain tabs

As built, no via lies inside the drain tab (pad 5) of any of Q1-Q6; three to eight drain-net vias sit
0.28-0.8 mm outside each tab. Change (change list section 1):

- 16 vias per tab, 4 x 4 at 1.0 mm pitch, 0.30 mm drill, centres 0.6 mm from the 4.42 x 4.55 mm pad edge.
- Epoxy filled and copper capped, so solder does not wick away from the tab. The board's via fill and cap
  setting must match the fab order.
- Through the board: 13.5 K/W per FET (with the FR4 under the tab), 2.25 K/W for all six. Without the array
  the tab reaches the bottom only through FR4, 260 K/W per FET.
- For a 2 s peak the array helps little: the own-tab impedance at 2 s falls from 9.08 to 6.42 K/W and the 2 s
  limit rises by about 9 A.
- For continuous current it is what makes a bottom-side heat path possible: 2.25 K/W for the six tabs
  against 4.22 K/W allowed in total.
- The high-side tabs are VBUS and the low-side tabs are the phase nets. B.Cu under them must be that net, so
  an insulating thermal pad is needed between B.Cu and the housing.

## Heat sink (open item O3)

A separate heat sink is designed later. Block 01 gives its design inputs as Rout, the thermal resistance from
the power stage (a 540 mm2 node around the FETs, shunts and phase pads) to the outside. It acts in parallel
with still air on both faces, which is 17.5 K/W for the whole board.

| Requirement (40 C air unless stated) | Rout needed |
|---|---|
| 20 A rms continuous, FET thermistor TH1 stays under its 100 C shutdown (governs "20 A continuous") | <= 4.82 K/W at 48 V, <= 4.22 K/W at 60 V |
| 20 A rms continuous, Tj <= 150 C | <= 9.84 K/W at 48 V, <= 8.47 K/W at 60 V |
| R3: from 25 C, TH1 reaches 100 C no sooner than the MD80 does (22-30 A) | <= 7.4 K/W at 42 V, <= 6.6 K/W at 48 V |
| MAB's 78 A / 3 s point | not reachable by any Rout: TH1 crosses 100 C at 1.7 s, the junction passed 150 C at 0.25 s |

At 20 A rms the board dissipates 17.8 W at 48 V and 19.6 W at 60 V (block 01; the gate drive is 1.0-1.1 W of
that, counted from the DRV8353's VM and VDRAIN draw since 12 Dec 2026). In still air alone the power stage
would settle near 374 C, so the board shuts down at 100 C. Continuous current at 40 C and 48 V with TH1
under 100 C:

| Rout | free air only | 10 K/W | 5 K/W | 2 K/W | 1 K/W |
|---|---|---|---|---|---|
| Continuous [A rms] | 1.8 | 11.5 | 18.8 | 34.6 | 53.1 |

Until the heat sink exists the board is rated in free air and derated (00_requirements R3).

## TH1, the FET thermistor

TH1 sits on B.Cu between the phase A and B low sides, 4.95 mm from Q2 and 5.15 mm from Q4, not under a FET.
Its four GND vias tie it to the In1 plane with a 0.24 s time constant; the real delay is the lateral spread
from the FETs.

- Over minutes the board is close to isothermal and TH1 tracks the power stage. It protects continuous
  overload, as on the MD80. The firmware limit stays at the MD80's 100 C shutdown with 20 C hysteresis.
- It cannot protect a peak. At 80 A locked rotor and 60 V from 40 C it still reads 40 C when the hottest
  junction reaches 150 C. At MAB's 78 A / 42 V test it reaches 100 C at 1.7 s, after the junction passed
  150 C at 0.25 s.
- TH1 becomes the Murata NCU18XH103F60RB, same curve (block 08).

## Phase and bus copper

Short-neck model, current held at both ends by the pours (block 01 §11, neck length ASSUMED equal to its
width):

- The phase necks (3.0-4.0 mm on 70 um copper) rise 0.6 K at 20 A, 9.5 K at 80 A and 18.9 K at 113 A.
- The LSA, LSC and GND necks (2.0-3.0 mm) are fine at 20 A (2.4 K). With In1-In3 at 70 um (O5 closed, 2 oz on all six layers) the low-side necks rise 9-19 K at the derated peaks;
  on the old 35 um inner layers they reached 37.9 K at 80 A and 75.7 K at 113 A.
- On the IPC-2221B long-trace chart, one layer at a time, the necks do not pass 20 A. That chart is the wrong
  model for short necks between pours; 70 um inner copper (O5 closed) and measured neck lengths settle
  it.

## Stack-up

6 layers, 1.60 mm, 70 um (2 oz) copper on all six layers (open item O5 closed 11 Dec 2026). JLCPCB sets one
weight for all inner layers, so the old In4-only 2 oz stack-up was not buildable. The middle prepreg went from
0.45 to 0.36 mm to keep 1.60 mm; block 01's thermal model uses this stack-up.

The board went from 4 to 6 layers during routing: on 4 layers the 18 gate-drive and Kelvin nets from the
DRV8353 could not cross the DC-link rows with In1 and In2 reserved for GND and VBUS.

| Layer | Use |
|---|---|
| F.Cu | MOSFETs, shunts, DRV8353, MCU, regulators, L1, DC-link first row; VBUS, phase and low-side pours; GND fill |
| In1.Cu | Solid GND reference plane (no signal routing) |
| In2.Cu | Signals; GND fill |
| In3.Cu | Signals; GND fill |
| In4.Cu | VBUS plane from the Micro-Fits to the bridge, phase copper under the FETs; GND fill |
| B.Cu | DC-link second row, encoder, CAN, RS-422, 5 V buck; low-side pours; GND fill |

Design rules: default 0.15 mm track/space, 0.45/0.2 mm vias (0.1 mm minimum where the
autorouter necked down at pads); HV_60V class 0.4 mm tracks, 0.6/0.3 mm vias, 0.2 mm clearance.

## Layout rules

1. **Commutation loop first.** Each half-bridge's HS drain, LS source/shunt and the DC-link
   capacitors form the smallest loop the MD80 outline allows: HS FETs directly under the top
   capacitor row, shunts on the top side next to the low-side sources, shunt ground ends
   via'd straight into In1 beside the DC-link row.
2. **Kelvin sensing.** SPA/SNA and SPC/SNC run from taps on the shunt pads' inner edges (pads 2 and 3 of the
   CSS2H-2512 Kelvin footprint) to the DRV8353, each pair stacked or side by side on In2 / In3. CSA B's inputs are tied to GND (two-shunt sensing).
   Phase A's stacked run encloses 2.5 mm2; phase C's side-by-side run encloses 10.4 mm2. Route SPC/SNC
   stacked on adjacent layers like phase A (block 04, low priority).
3. **Gate loops.** GHx and SHx run as a pair, GLx paired with its LS source; target under
   ~15 mm. The routed lanes are 22.7-33.6 mm (block 02). R20-R25 become 2.2 Ohm: at 0 Ohm the gate
   loops ring with Q 2.5-3.4; 2.2 Ohm brings every extracted loop under Q = 1 (blocks 01, 02).
4. **Snubbers.** R30-R32 / C23, C27, C31 stay DNP; C23, C27, C31 get an MPN (TDK C1608C0G2A222J080AA,
   2.2 nF 100 V C0G) so they can be fitted. At IDRIVE 150/300 mA they do not lower the governing low-side
   turn-off peak (78 V with and without), and fitted they dissipate 0.40 W per phase at 60 V, 1.19 W per
   board, in a 1206 resistor good for about 0.49 W on a 100 C board (block 01). Block 02 and
   docs/simulation.md advise fitting them on the first boards for the double-pulse measurement.
5. **60 V clearance.** Net class `HV_60V` (VBUS, phase nets, high-side gate nets, charge pump, LM5017
   switch node, snubbers) is routed at 0.2 mm, with 0.15 mm allowed only in fine-pitch fan-out areas and at
   MOSFET pins. That meets IPC-2221B B4 (external, coated: 0.13 mm for 51-100 V) but not B2 (uncoated:
   0.6 mm). Owner decision D5 (11 Dec 2026): conformal coating stays on the power stage and gate-drive area
   only, and every 60 V gap in the 12 V-buck and TVS area, which is not coated, widens to 0.6 mm (change list
   section 8; open item O6).
6. **CAN next to 60 V.** The Micro-Fit puts CAN H one pin from VBUS. Keep CANH/CANL routed
   as a 120 Ohm differential pair on the side away from VBUS, and keep the TCAN1044 and
   D70 close to the connector. The TCAN1044A survives +/-58 V bus faults, not 60 V. D70 becomes a
   PESD2CANFD60LT-QR: 60 V working voltage, so it survives a CAN line on the bus, but its 77 V clamp is
   above the transceiver's 58 V, so it no longer limits what U6 sees (block 08). Move the CANL via at
   (137.9, 103.5) out of the VBUS pour: it sits 0.150 mm from VBUS copper (block 08).
7. **Encoder.** Keep a 3 mm radius around U7 free of vias carrying switching current and
   keep phase and VBUS pours out of the region directly under the magnet.
8. **Buck layout.** A new 100 nF 100 V 0603 sits directly across U1 pin 2 (VIN) and pin 1 (RTN); C5 is
   2.4 mm from VIN and rotates so its GND pad faces pin 1 (blocks 03, 05). Keep the SW node (SW12) small: move
   R8 to the SW pin, which removes the 7.5 mm SW12 track on B.Cu. Keep R6, R7 and C9 on the FB side of U1,
   and FB away from L1 and SW. L1 is now the Panasonic ETQ-P4M101KVC, 10.7 x 10.0 x 4.0 mm at (148.88, 86.15),
   with an 11.7 x 11.0 mm keep-out for top copper and vias under the body; the U1 area, U5 and the RS-422
   group were re-placed for it (block 05, change list D12 and section 11).
9. **Screw keep-outs.** Silkscreen rings mark the 4.8 mm standoff / screw-head area at every
   mounting hole. No copper other than GND inside them (the MD80 docs warn about screw
   heads shorting to planes).

## Layout status

Placement is generated by `tools/gen_pcb.py` (mechanical parts at MD80 coordinates, packer for
the rest, 2.2 mm fan-out rings around the DRV8353 and MCU). Routing flow (`tools/route.md`):

1. `route_pcb.py pours`: local power-stage pours, power vias, hand fan-out of the two QFNs, DSN export
2. Freerouting 2.4.1 (JRE 25) on 5 signal layers, In1 locked as a power plane
3. `route_pcb.py import`, then `hand_route.py` (grid A* router) for what the autorouter left
4. `route_pcb.py final`: board-wide GND pours, VBUS plane, stitching vias, silkscreen fixer
5. `cleanup.py` for hole-to-hole and silkscreen DRC warnings

Rev B power stage: high-side FETs at y = -13.5 mm, low-side FETs at y = -20.1 mm, the phase A
and C Kelvin shunts standing on the top side in the gaps between the high-side FETs (their
ground ends via straight into In1 next to the DC-link row), phase B's low side straight to GND.
The 5.0SMDJ60A sits next to the Micro-Fits. Commutation loop about 3 nH (docs/simulation.md).

Known weaknesses: gate traces 22.7-33.6 mm (block 02), and 52 reference designators hidden for lack of
room (they stay on the fab layer). The 8 MHz crystal traces were shortened in rev C (docs/simulation.md,
section 5).
