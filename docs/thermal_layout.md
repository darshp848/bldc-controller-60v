# Thermal and layout notes

Every number here is from block 01 of the design record, `docs/design/01_power_stage.pdf` (issue of 13 Dec
2026), quoted from its outputs in `docs/design/calc/out/01_numbers.tex` (macro names in brackets where it helps),
unless another note is named. Nothing has been measured. If block 01 changes, these tables must be updated from
that file.

"As built" in block 01 means the board of its first issue, with no vias in the FET drain tabs. The board now has
the via arrays (see "Thermal vias" below), so the "with via arrays" figures are the ones that apply to it.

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
| P1 20 A rms | 48 | 0.9 / 1.4 / 0.3 = **2.6** | 5.2 | 15.5 | 3.1 | 18.6 |
| P1 20 A rms | 60 | 0.9 / 1.7 / 0.3 = **2.9** | 5.8 | 17.3 | 3.4 | 20.6 |
| P2 80 A amplitude (56.6 A rms) | 48 | 7.1 / 4.2 / 0.9 = **12.1** | 24.3 | 72.9 | 7.2 | 80.1 |
| P2 80 A amplitude (56.6 A rms) | 60 | 7.1 / 5.0 / 0.9 = **13.0** | 25.9 | 77.8 | 7.5 | 85.3 |
| P2 80 A rms (113 A amplitude) | 48 | 14.4 / 6.2 / 1.3 = **21.9** | 43.8 | 131.3 | 12.0 | 143.3 |
| P2 80 A rms (113 A amplitude) | 60 | 14.4 / 7.4 / 1.3 = **23.1** | 46.2 | 138.6 | 12.3 | 150.9 |
| P3 80 A DC, duty 0.5 | 48 | 14.1 / 13.5 / 0.0 = **27.6** | 44.6 | 73.8 | 6.4 | 80.2 |
| P3 80 A DC, duty 0.5 | 60 | 14.1 / 16.1 / 0.0 = **30.2** | 47.3 | 78.8 | 6.7 | 85.5 |
| P3 80 A DC, duty 0.9 | 48 | 25.4 / 13.5 / 0.0 = **38.9** | 44.6 | 73.8 | 7.1 | 80.8 |
| P3 80 A DC, duty 0.9 | 60 | 25.4 / 16.1 / 0.0 = **41.5** | 47.3 | 78.8 | 7.4 | 86.2 |
| P3 113 A DC, duty 0.5 | 48 | 28.7 / 20.2 / 0.0 = **48.9** | 82.0 | 132.2 | 10.4 | 142.5 |
| P3 113 A DC, duty 0.5 | 60 | 28.7 / 24.2 / 0.0 = **52.9** | 86.0 | 139.7 | 10.7 | 150.4 |
| P3 113 A DC, duty 0.9 | 48 | 51.7 / 20.2 / 0.0 = **71.9** | 82.0 | 132.2 | 11.7 | 143.8 |
| P3 113 A DC, duty 0.9 | 60 | 51.7 / 24.2 / 0.0 = **75.9** | 86.0 | 139.7 | 12.0 | 151.6 |

(Table A, `\psTabLossA`.)

- Non-FET items at P1, 48 V: shunts 0.20 W (`\psPoneSh`), phase copper 0.39 W (`\psPoneCu`), gate drive
  1.01 W (`\psPgate`; 1.14 W at 60 V), regulators 1.36 W (`\psPregFortyEight`; 1.52 W at 60 V) and bus
  capacitors 0.1 W (`\psPcaps`, ASSUMED from block 03).
- The regulator figure is U1 + L1 + U2 + U3 from blocks 05 and 06's own loss numbers (U1 + L1 716 mW at 48 V,
  874 mW at 60 V; U2 274 mW; U3 370 mW). Until 13 Dec 2026 block 01 assumed 0.5 W, less than U1 alone.
- At P1, 48 V the hot FET's 2.6 W is 55 % switching (`\psPoneFortyEightSwShare`): switching dominates at this
  current.
- Block 01's Table B gives the worst corner (VGS 7.5 V, maximum switching charges): 23.6 W per board at P1,
  48 V (`\psPoneFortyEightBoardB`), and up to 190.9 W at P3 (113 A, duty 0.9, 60 V).
- The earlier budget here (about 9 W per board) used 40 kHz and IDRIVE 300/600 mA. Those settings give
  11.1 W for the six FETs at 150 C (`\psPoneFortyEightBoardFetsFast`); at 50 kHz and 150/300 mA the six FETs
  take 15.5 W (`\psPoneFortyEightBoardFets`).

## Peak current: derated

The board cannot carry the MD80's 80 A for 2 s (owner decision D2, 11 Dec 2026: the peak is derated and a
separate heat sink is designed later). The firmware holds the current to these limits with a clamp, not yet with a
junction-temperature estimate: 45.0 A at a 48 V bus falling to 42.4 A at 60 V (the duty-0.9 column below, with the via
arrays), and after 2 s above the continuous level it holds the command to that level (owner, 13 Dec 2026).

A second limit applies near the top of the bus range and is lower there: the bus-ripple cap of block 03, 29.5 A
amplitude at a 55 V reading and 12.5 A at 60 V.

Largest locked-rotor current with Tj <= 150 C at 2 s, from 40 C (bisected on block 01's thermal model,
`\psIlimBuilt...` and `\psIlimVias...`):

| Duty, bus | As built (first issue) | With via-in-pad arrays (the board now) |
|---|---|---|
| 0.5, 48 V | 41 A | 51 A |
| 0.5, 60 V | 38 A | 47 A |
| 0.9, 48 V | 37 A | 45 A |
| 0.9, 60 V | 34 A | 42 A |

- At 80 A locked rotor, 60 V, as built, the hottest FET passes 150 C in 0.14 s from 40 C
  (`\psTrAHalfBuiltForty`).
- Running at 80 A amplitude it passes 150 C in 0.55 s (60 V) as built and 1.00 s with the vias
  (`\psTrTwoABuiltForty`, `\psTrTwoAViasForty`).
- Holding 80 A for 2 s would need the board-side impedance under the hot FET at 2 s to be at most 3.05 K/W
  (duty 0.5, from 40 C; 2.06 K/W at duty 0.9; 1.73 K/W from 80 C). As built it is 8.66 K/W, 6.16 K/W with
  the vias (`\psFdSelfBuilt`, `\psFdSelfVias`). No via arrangement in a 1.6 mm board closes that; it takes
  lower loss, more silicon, or a heat sink on the package.
- Dropping to 20 kHz while stalled takes the hot FET from 30.2 to 20.6 W (duty 0.5, 60 V). That alone does not
  rescue 80 A.

## Thermal vias in the FET drain tabs

The board has the arrays on all six FETs (change list section 1, applied):

- 16 vias per tab (pad 5) of Q1-Q6, 4 x 4 at 1.0 mm pitch, 0.30 mm drill, centres 0.6 mm from the
  4.42 x 4.55 mm pad edge.
- Epoxy filled and copper capped, so solder does not wick away from the tab; via fill and cap are set in the
  board setup to match the fab order.
- The 60 V vias keep 0.2 mm from In1, so the In1 ground plane has a 4 x 4 mm void under each tab.

What is still missing is a land of the tab's own net on B.Cu under each tab. Bottom-side parts sit there now
(C109-C111 and R30-R32), so the vias have no copper of their net on B.Cu to spread into. The owner deferred these
lands on 13 Dec 2026 together with the heat sink (open item O3): they are designed with it.

What the arrays do (block 01, section 9):

- For a 2 s peak they help little: the own-tab impedance at 2 s falls from 8.66 to 6.16 K/W and the 2 s limit
  rises by about 9 A (`\psIlimGain`). This uses the vias from F.Cu to In4 only, so it holds without the B.Cu
  lands.
- Through the board: 13.6 K/W per FET (with the FR4 under the tab, `\psViaRwith`), 2.27 K/W for all six
  (`\psViaRsix`). Without the array the tab reaches the bottom only through FR4, 262 K/W per FET (`\psViaRfr`).
- For continuous current that is what makes a bottom-side heat path possible: 2.27 K/W for the six tabs against
  3.75 K/W allowed in total at 60 V. It needs the B.Cu lands above.
- The high-side tabs are VBUS and the low-side tabs are the phase nets. B.Cu under them must be that net, so an
  insulating thermal pad is needed between B.Cu and the housing.

## Heat sink (open item O3)

A separate heat sink is designed later. Block 01 gives its design inputs as Rout, the thermal resistance from
the power stage (a 540 mm2 node around the FETs, shunts and phase pads) to the outside. It acts in parallel
with still air on both faces, which is 17.5 K/W for the whole board.

| Requirement (40 C air unless stated) | Rout needed |
|---|---|
| 20 A rms continuous, FET thermistor TH1 stays under its 100 C shutdown (governs "20 A continuous") | <= 4.30 K/W at 48 V, <= 3.75 K/W at 60 V (`\psRoutSsThFortyEight`, `\psRoutSsThSixty`) |
| 20 A rms continuous, Tj <= 150 C | <= 8.67 K/W at 48 V, <= 7.45 K/W at 60 V (`\psRoutSsTjFortyEight`, `\psRoutSsTjSixty`) |
| R3: from 25 C, TH1 reaches 100 C no sooner than the MD80 does (22-30 A) | <= 6.4 K/W at 42 V, <= 5.8 K/W at 48 V (`\psRoutRthree`, `\psRoutRthreeFortyEight`) |
| MAB's 78 A / 3 s point | not reachable by any Rout: TH1 crosses 100 C at 2.0 s, the junction passed 150 C at 0.25 s |

With block 01's old 0.5 W regulator allocation these were 4.57 / 4.00, 9.28 / 7.98 and 7.0 / 6.2 K/W; the real
regulator losses (above) make every requirement a little tighter.

At 20 A rms the board dissipates 18.6 W at 48 V and 20.6 W at 60 V (`\psSsPowerFortyEight`,
`\psSsPowerSixty`; the gate drive is 1.0-1.1 W of that, counted from the DRV8353's VM and VDRAIN draw since 12 Dec
2026, and the regulators 1.36-1.52 W). In still air alone the power stage would settle near 389 C
(`\psSsFreeTone`), so the board shuts down at 100 C. Continuous current at 40 C and 48 V with TH1 under 100 C
(`\psTabCont`):

| Rout | free air only | 10 K/W | 5 K/W | 2 K/W | 1 K/W |
|---|---|---|---|---|---|
| Continuous [A rms] | 0 | 10.4 | 17.9 | 34.0 | 52.7 |

In free air the board has no continuous rating at 40 C: with no phase current it still dissipates 2.47 W of gate
drive, regulators and bus capacitors at 48 V plus 0.95 W in the six FETs, and that alone holds the power stage at
100.0 C (`\psSsZeroFreeTone`), on the shutdown. From 25 C air the idle board settles at 85 C. The old 0.5 W
allocation gave 1.8 A rms here.

Until the heat sink exists the board is rated in free air and derated (00_requirements R3).

## TH1, the FET thermistor

TH1 sits on B.Cu between the phase A and B low sides, 4.95 mm from Q2 and 5.15 mm from Q4, not under a FET.
Its four GND vias tie it to the In1 plane with a 0.23 s time constant (`\psThTau`); the real delay is the lateral
spread from the FETs.

- Over minutes the board is close to isothermal and TH1 tracks the power stage. It protects continuous
  overload, as on the MD80. The firmware limit stays at the MD80's 100 C shutdown with 20 C hysteresis.
- It cannot protect a peak. At 80 A locked rotor and 60 V from 40 C it still reads 40 C when the hottest
  junction reaches 150 C (`\psThAtTjOneFifty`). At MAB's 78 A / 42 V test it reaches 100 C at 2.0 s, after the
  junction passed 150 C at 0.25 s (`\psMabSevenEightThHundred`, `\psMabSevenEightTr`).
- TH1 becomes the Murata NCU18XH103F60RB, same curve (block 08).

## Phase and bus copper

Short-neck model, the neck held at both ends by the pours, ΔT = ρ_100 I² / (8 k t²) for a neck as long as it is
wide (block 01 section 11, neck length ASSUMED equal to its width):

- On this model the rise does not depend on the neck width, so every neck on 70 um copper (the phase necks,
  3.0-4.0 mm, and the LSA, LSC and GND necks, 2.0-3.0 mm) rises the same: 0.6 K at 20 A, 9.5 K at 80 A and
  18.9 K at 113 A (`\psTabNeck`).
- At the derated peak, the 2 s limits with the via arrays (42-51 A), that is 2.7-3.8 K (`\psNeckIlimLo`,
  `\psNeckIlimHi`).
- On the old 35 um inner layers (before O5 closed with 2 oz on all six layers) the low-side necks reached 38 K
  at 80 A and 76 K at 113 A (`\psNeckLsEightyOld`, `\psNeckLsHundredThirteenOld`).
- On the IPC-2221B long-trace chart, one layer at a time, the necks do not pass 20 A. That chart is the wrong
  model for short necks between pours; measured neck lengths would settle it.

Known layout limitation, phase A low side (block 01, section 11; DC copper solve of the board in the 13 Dec 2026
review, 20 C): Q2 -> RS1 is 0.299-0.328 mOhm against 0.182-0.218 mOhm for Q6 -> RS3, phase A 1.50-1.64 times
phase C. Q2's source pad is 5.92 mm from the shunt pad against 4.75 mm on phase C, and the LSA neck is the
narrowest (2.0 mm). With the whole current on the path at 100 C (an upper bound) phase A dissipates 0.06 W more
at 20 A and 0.23 W more at 40 A (0.46 J over a 2 s peak). That is 0.3 % of the P1 board loss and 0.18 K on the
power stage at the 60 V Rout above. It decides no rating; the board is not changed for it. Widening F.Cu north of
Q2 and bringing the LSA In2/In3 pours closer to the RS1 pad is the fix for a later layout pass.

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
3. **Gate loops.** GHx and SHx run as a pair; target under ~15 mm. The low-side gates are not all paired with
   their return: the DRV8353 returns low-side gate current to SPx, and phase B has no shunt, so GLB returns
   through the ground system; GLC runs beside SPC for only part of its route. The routed lanes are 22.7-33.6 mm
   (block 02). R20-R25 are 2.2 Ohm: at 0 Ohm the gate
   loops ring with Q 2.5-3.4; 2.2 Ohm brings every extracted loop under Q = 1 (blocks 01, 02).
4. **Snubbers.** R30-R32 / C23, C27, C31 stay DNP; C23, C27, C31 have an MPN (TDK C1608C0G2A222J080AA,
   2.2 nF 100 V C0G) so they can be fitted. At IDRIVE 150/300 mA they do not lower the governing low-side
   turn-off peak (78 V with and without), and fitted they dissipate 0.40 W per phase at 60 V, 1.19 W per
   board, in a 1206 resistor good for about 0.49 W on a 100 C board (block 01). Block 02 and
   docs/simulation.md advise fitting them on the first boards for the double-pulse measurement.
5. **60 V clearance.** Net class `HV_60V` (VBUS, phase nets, high-side gate nets, charge pump, LM5017
   switch node, snubbers) is routed at 0.2 mm, with 0.15 mm allowed only in fine-pitch fan-out areas and at
   MOSFET pins. That meets IPC-2221B B4 (external, coated: 0.13 mm for 51-100 V) but not B2 (uncoated:
   0.6 mm). Owner decision D5 (11 Dec 2026): conformal coating stays on the power stage and gate-drive area
   only, and every 60 V gap in the 12 V-buck and TVS area, which is not coated, widens to 0.6 mm (change list
   section 8; open item O6). Since 13 Dec 2026 J2, J10-J12 and J5 also keep 0.6 mm between 60 V copper and
   other nets on the outer layers (pour keep-outs at J2, a rule for J10-J12 and J5).
6. **CAN next to 60 V.** The Micro-Fit puts CAN H one pin from VBUS. CANH/CANL run as a pair on In2, away
   from VBUS, with the TCAN1044 and D70 close to the connector. The pair is not 120 Ohm: 0.20 mm tracks on In2
   between In1 and In3 ground give about 78-84 Ohm differential (IPC-2141 offset-stripline estimate, 0.25-0.45 mm
   spacing, 13 Dec 2026 layout review). That is acceptable: the 44 mm route is about 0.3 ns of delay against
   CAN FD edges of several ns, so it is not re-routed. The TCAN1044A survives +/-58 V bus faults, not 60 V. D70
   becomes a PESD2CANFD60LT-QR: 60 V working voltage, so it survives a CAN line on the bus, but its 77 V clamp is
   above the transceiver's 58 V, so it no longer limits what U6 sees (block 08). The CANL via that sat 0.150 mm
   from VBUS copper at (137.9, 103.5) is gone (done); the CANL vias are now at (133.4, 97.3) and
   (157.75, 85.235).
7. **Encoder.** No vias or tracks carrying phase or bus current within 3 mm of U7, and no phase or VBUS pours
   directly under the magnet. Gate-current vias are inside the 3 mm: the SPC via at 1.90 mm and the GLC via at
   2.69 mm. A vertical via makes a horizontal field, B = mu0 I / (2 pi r): 32 uT at 0.3 A (the starting IDRIVE)
   and 210 uT at the 2 A strong pull-down, for about 100 ns, against the 35-70 mT axial field the AS5147P reads.
   Accepted (13 Dec 2026 layout review); GLC and SPC must not be moved apart, since that grows their loop. A PHC via
   sits 0.425 mm from U7's unused pin 9, so U7's west pad row (pins 8-10) stays coated (owner, 13 Dec 2026).
8. **Buck layout.** A new 100 nF 100 V 0603 sits directly across U1 pin 2 (VIN) and pin 1 (RTN); C5 is
   3.902 mm from VIN (pad centre to pad centre) and rotates so its GND pad faces pin 1 (blocks 03, 05). C3 (VCC)
   sits 1.84 mm from U1 pin 6. Keep the SW node (SW12) small: move
   R8 to the SW pin, which removes the 7.5 mm SW12 track on B.Cu. Keep R6, R7 and C9 on the FB side of U1,
   and FB away from L1 and SW. L1 is now the Panasonic ETQ-P4M101KVC, 10.7 x 10.0 x 4.0 mm at (148.88, 86.15),
   with an 11.7 x 11.0 mm keep-out for top copper and vias under the body; the U1 area, U5 and the RS-422
   group were re-placed for it (block 05, change list D12 and section 11).
9. **Screw keep-outs.** Silkscreen rings mark the 4.8 mm standoff / screw-head area at every
   mounting hole. No copper other than GND inside them (the MD80 docs warn about screw
   heads shorting to planes).

## Layout status

The board is now generated by `tools/make_pcb.py`, with the routing done by hand. The rest of this section
describes the Rev B flow and is kept as history.

Rev B: placement was generated by `tools/gen_pcb.py` (mechanical parts at MD80 coordinates, packer for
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
