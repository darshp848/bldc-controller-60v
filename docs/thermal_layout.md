# Thermal and layout notes

Every number here is from block 01 of the design record, `docs/design/01_power_stage.pdf` (issue of 13 Dec
2026, low-side source copper updated 21 Dec 2026, calculated again 24 Dec 2026 for the slower gates of change list D37), quoted from its outputs in `docs/design/calc/out/01_numbers.tex` (macro names in brackets where it helps),
unless another note is named. Nothing has been measured. If block 01 changes, these tables must be updated from
that file.

"As built" in block 01 means the board of its first issue, with no vias in the FET drain tabs. The board now has
the via arrays (see "Thermal vias" below), so the "with via arrays" figures are the ones that apply to it.

## Losses (block 01, Table A)

Conditions: every FET at Tj = 150 C (an upper bound), 50 kHz, IDRIVE 100 mA source / 100 mA sink (150 / 300 mA until D37), VGS 10 V,
typical switching charges. Scope of each column:

- **Hot FET:** the hottest single FET. For running points it is any FET, averaged over an electrical cycle.
  For P3 (locked rotor) it is the hard-switched FET of the loaded leg.
- **Leg:** both FETs of that leg.
- **Six FETs:** the whole bridge.
- **Non-FET:** everything else on the board (shunts, phase copper, gate drive, regulators, bus capacitors).
- **Board:** six FETs plus non-FET.

| Point | Bus [V] | Hot FET: cond. / sw. / diode = total [W] | Leg [W] | Six FETs [W] | Non-FET [W] | Board [W] |
|---|---|---|---|---|---|---|
| P1 20 A rms | 48 | 0.9 / 2.4 / 0.3 = **3.6** | 7.3 | 21.8 | 3.1 | 24.8 |
| P1 20 A rms | 60 | 0.9 / 2.9 / 0.3 = **4.1** | 8.2 | 24.5 | 3.4 | 27.8 |
| P2 80 A amplitude (56.6 A rms) | 48 | 7.1 / 7.4 / 1.0 = **15.5** | 31.0 | 93.1 | 7.2 | 100.3 |
| P2 80 A amplitude (56.6 A rms) | 60 | 7.1 / 8.8 / 1.0 = **16.9** | 33.8 | 101.3 | 7.5 | 108.8 |
| P2 80 A rms (113 A amplitude) | 48 | 14.4 / 11.1 / 1.5 = **27.0** | 54.0 | 161.9 | 12.0 | 173.9 |
| P2 80 A rms (113 A amplitude) | 60 | 14.4 / 13.2 / 1.5 = **29.1** | 58.1 | 174.4 | 12.3 | 186.7 |
| P3 80 A DC, duty 0.5 | 48 | 14.1 / 24.2 / 0.0 = **38.3** | 55.7 | 94.7 | 6.4 | 101.1 |
| P3 80 A DC, duty 0.5 | 60 | 14.1 / 28.7 / 0.0 = **42.8** | 60.3 | 103.2 | 6.7 | 109.9 |
| P3 80 A DC, duty 0.9 | 48 | 25.4 / 24.2 / 0.0 = **49.6** | 55.7 | 94.7 | 7.1 | 101.7 |
| P3 80 A DC, duty 0.9 | 60 | 25.4 / 28.7 / 0.0 = **54.1** | 60.3 | 103.2 | 7.4 | 110.6 |
| P3 113 A DC, duty 0.5 | 48 | 28.7 / 36.6 / 0.0 = **65.3** | 99.0 | 163.8 | 10.4 | 174.2 |
| P3 113 A DC, duty 0.5 | 60 | 28.7 / 43.6 / 0.0 = **72.3** | 106.0 | 176.8 | 10.7 | 187.4 |
| P3 113 A DC, duty 0.9 | 48 | 51.7 / 36.6 / 0.0 = **88.3** | 99.0 | 163.8 | 11.7 | 175.5 |
| P3 113 A DC, duty 0.9 | 60 | 51.7 / 43.6 / 0.0 = **95.2** | 106.0 | 176.8 | 12.0 | 188.7 |

(Table A, `\psTabLossA`.)

- Non-FET items at P1, 48 V: shunts 0.20 W (`\psPoneSh`), phase copper 0.39 W (`\psPoneCu`), gate drive
  1.01 W (`\psPgate`; 1.14 W at 60 V), regulators 1.36 W (`\psPregFortyEight`; 1.52 W at 60 V) and bus
  capacitors 0.1 W (`\psPcaps`, ASSUMED from block 03).
- The regulator figure is U1 + L1 + U2 + U3 from blocks 05 and 06's own loss numbers (U1 + L1 716 mW at 48 V,
  874 mW at 60 V; U2 274 mW; U3 370 mW). Until 13 Dec 2026 block 01 assumed 0.5 W, less than U1 alone.
- At P1, 48 V the hot FET's 3.6 W is 67 % switching (`\psPoneFortyEightSwShare`): switching dominates at this
  current. With the faster gates used until 24 Dec 2026 it was 2.6 W, and 18.6 W for the board instead of 24.8 W.
- Block 01's Table B gives the worst corner (VGS 7.5 V, maximum switching charges): 32.6 W per board at P1,
  48 V (`\psPoneFortyEightBoardB`), and up to 243.3 W at P3 (113 A, duty 0.9, 60 V).
- The earlier budget here (about 9 W per board) used 40 kHz and IDRIVE 300/600 mA. Those settings give
  10.9 W for the six FETs at 150 C (`\psPoneFortyEightBoardFetsFast`); at 50 kHz and 100/100 mA the six FETs
  take 21.8 W (`\psPoneFortyEightBoardFets`).

## Peak current: derated

The board cannot carry the MD80's 80 A for 2 s (owner decision D2, 11 Dec 2026: the peak is derated and a
separate heat sink is designed later). The firmware holds the current to these limits with a clamp, not yet with a
junction-temperature estimate: **34.8 A at a 48 V bus falling to 31.8 A at 60 V** (the duty-0.9 rows below, with the via
arrays), and after 2 s above the continuous level it holds the command to that level (owner, 13 Dec 2026). Until 24 Dec 2026 it was
45.0 / 42.4 A. The slower gates of change list D37 make more loss: with them the old currents would bring a junction to 199 / 202 C.
The firmware has the new values since commit `e42982f`. Use `74d280f` or later.

Those currents are for a board that starts at 40 C. On a warmer board the firmware multiplies them by
clamp(1 - 0.0075 x (TH1 - 40), 0, 1) (0.0072 until D37). Block 01 derives the slope: 29.6 A from 60 C, 24.4 A from 80 C and 20.4 A
from 95 C at a 48 V bus, each ending at or under 150 C (`\psTabPkScale`). Without it, 34.8 A from an 80 C board ends at 190 C.

A second limit applies near the top of the bus range and is lower there: the bus-ripple cap of block 03, 29.5 A
amplitude at a 55 V reading and 12.5 A at 60 V.

Largest locked-rotor current for 2 s from 40 C (bisected on block 01's thermal model, `\psIlimBuilt...` and `\psIlimVias...`). Two rules, and the
lower result counts: Tj <= 150 C with the nominal gate current, and Tj <= 175 C if the gate current is 30 % low (ASSUMED, TI gives no tolerance).
In brackets the values until 24 Dec 2026, with the faster gates:

| Duty, bus | As built (first issue) | With via-in-pad arrays (the board now) |
|---|---|---|
| 0.5, 48 V | 29 A (41) | 37 A (51) |
| 0.5, 60 V | 26 A (38) | 34 A (47) |
| 0.9, 48 V | 27 A (37) | 34 A (45) |
| 0.9, 60 V | 24 A (34) | 31 A (42) |

The table is rounded down. The firmware uses 34.8 and 31.8 A.


- At 80 A locked rotor, 60 V, as built, the hottest FET passes 150 C in 0.08 s from 40 C
  (`\psTrAHalfBuiltForty`).
- Running at 80 A amplitude it passes 150 C in 0.33 s (60 V) as built and 0.50 s with the vias
  (`\psTrTwoABuiltForty`, `\psTrTwoAViasForty`).
- Holding 80 A for 2 s would need the board-side impedance under the hot FET at 2 s to be at most 1.98 K/W
  (duty 0.5, from 40 C; 1.44 K/W at duty 0.9; 1.05 K/W from 80 C). As built it is 8.66 K/W, 6.16 K/W with
  the vias (`\psFdSelfBuilt`, `\psFdSelfVias`). No via arrangement in a 1.6 mm board closes that; it takes
  lower loss, more silicon, or a heat sink on the package.
- Dropping to 20 kHz while stalled takes the hot FET from 42.8 to 25.6 W (duty 0.5, 60 V). That alone does not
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
  rises by about 8 A (`\psIlimGain`). This uses the vias from F.Cu to In4 only, so it holds without the B.Cu
  lands.
- Through the board: 13.6 K/W per FET (with the FR4 under the tab, `\psViaRwith`), 2.27 K/W for all six
  (`\psViaRsix`). Without the array the tab reaches the bottom only through FR4, 262 K/W per FET (`\psViaRfr`).
- For continuous current that is what makes a bottom-side heat path possible: 2.27 K/W for the six tabs. **That alone is
  more than the 2.0 K/W allowed in total since D37.** The solve that gives the 2.0 K/W already contains these vias and spreads the sink over the
  bottom copper under the bridge, not only under the tabs. It needs the B.Cu lands above.
- The high-side tabs are VBUS and the low-side tabs are the phase nets. B.Cu under them must be that net, so an
  insulating thermal pad is needed between B.Cu and the housing.

## Heat sink (open item O3)

A separate heat sink is designed later. Block 01 gives its design inputs as Rout, the thermal resistance from
the power stage (a 540 mm2 node around the FETs, shunts and phase pads) to the outside. It acts in parallel
with still air on both faces, which is 17.5 K/W for the whole board.

| Requirement (40 C air unless stated) | Rout needed |
|---|---|
| **20 A rms continuous, heat solve of the real copper: Tj <= 150 C and TH1 < 100 C (use this one)** | **<= 2.0 K/W** at 48 and 60 V (`\psSinkOk`): junction 135 / 147 C, TH1 at most 90 C. It was 3.75 K/W until D37 |
| The same in the simple model below, TH1 stays under its 100 C shutdown | <= 2.97 K/W at 48 V, <= 2.59 K/W at 60 V (`\psRoutSsThFortyEight`, `\psRoutSsThSixty`) |
| The same model, Tj <= 150 C | <= 5.74 K/W at 48 V, <= 4.94 K/W at 60 V (`\psRoutSsTjFortyEight`, `\psRoutSsTjSixty`) |
| R3: from 25 C, TH1 reaches 100 C no sooner than the MD80 does (22-30 A) | <= 3.6 K/W at 42 V, <= 3.2 K/W at 48 V (`\psRoutRthree`, `\psRoutRthreeFortyEight`; simple model) |
| Holding still, one phase carrying the current | 2.0 K/W allows 0.50 of the continuous setting, 14.1 A at the 20 A rms setting ("TH1" below) |
| MAB's 78 A / 3 s point | not reachable by any Rout: TH1 crosses 100 C at 1.5 s, the junction passed 150 C at 0.14 s |

The simple model takes the whole power stage as one temperature. It is too kind: at 3 K/W, 48 V and 20 A rms it gives a junction of 103 C, and the solve of
the real copper gives 153 C (123 C with the old gate currents). **Design the heat sink with the solve.** What it allows, turning, in 40 C air
(`\psTabSink`; the lowest of three limits: junction 150 C, junction 175 C if the gate current is 30 % low, TH1 100 C):

| Heat sink [K/W] | 3.75 | 3.0 | 2.5 | 2.0 | 1.5 | 1.0 |
|---|---|---|---|---|---|---|
| Continuous at 48 V [A rms] | 15.5 | 18.8 | 20.9 | 22.7 | 24.9 | 27.8 |
| Continuous at 60 V [A rms] | 13.6 | 16.7 | 18.8 | 20.5 | 22.6 | 25.4 |
| Junction at 20 A rms, 48 / 60 V [C] | 166 / 181 | 153 / 167 | 144 / 157 | 135 / 147 | 125 / 135 | 114 / 123 |

At 20 A rms the board dissipates 24.8 W at 48 V and 27.8 W at 60 V (`\psSsPowerFortyEight`,
`\psSsPowerSixty`; the gate drive is 1.0-1.1 W of that, counted from the DRV8353's VM and VDRAIN draw since 12 Dec
2026, and the regulators 1.36-1.52 W). In still air alone the power stage would settle near 502 C
(`\psSsFreeTone`), so the board shuts down at 100 C. Continuous current at 40 C and 48 V with TH1 under 100 C
(`\psTabCont`, simple model; under 5 K/W use the table above):

| Rout | free air only | 10 K/W | 5 K/W |
|---|---|---|---|
| Continuous [A rms] | 0 | 7.1 | 13.1 |

In free air the board has no continuous rating at 40 C: with no phase current it still dissipates 2.47 W of gate
drive, regulators and bus capacitors at 48 V plus 0.95 W in the six FETs, and that alone holds the power stage at
100.0 C (`\psSsZeroFreeTone`), on the shutdown. From 25 C air the idle board settles at 85 C.

Until the heat sink exists the board is rated in free air and derated (00_requirements R3).

## TH1, the FET thermistor

TH1 sits on B.Cu between the phase A and B low sides, not under a FET. Measured on the final board, in plan:

| | Q2 | Q4 | Q1, Q3 | Q5 | Q6 |
|---|---|---|---|---|---|
| FET centre to TH1 centre [mm] | 4.95 | 5.15 | 8.8, 8.9 | 16.8 | 15.1 |
| Drain tab edge to TH1's nearest pad [mm] | 3.2 | 3.4 | 5.3, 5.4 | 13.3 | 13.4 |

Its four GND vias tie it to the In1 plane with a 0.23 s time constant (`\psThTau`); the real delay is the lateral
spread from the FETs.

- **Without a heat sink** the board is close to one temperature over minutes. TH1 reads within 8 K of the hottest tab (5 A amplitude) and
  protects a continuous overload, as on the MD80. The firmware limit stays at the MD80's 100 C shutdown with 20 C hysteresis.
- **With a heat sink it does not.** The heat leaves under each FET and TH1 sits in a cooler spot. While the motor turns at 20 A rms
  with a 2.0 K/W sink TH1 reads up to 54 K below the hottest tab.
- **Holding still is worse**, because one phase carries the whole amplitude all the time:

  | 2.0 K/W sink, 40 C air, 48 and 60 V | Hottest junction | TH1 reads |
  |---|---|---|
  | Turning at 20 A rms (28.3 A amplitude) | 135-147 C | 85-90 C |
  | Holding 28.3 A | **213-237 C** | 75-79 C |
  | Holding 14.1 A | up to 135 C | 60-63 C (phase C held) |

  The limit is a 150 C junction. The lowest holding current that reaches it is 16.5 A. For the same junction temperature the
  holding current is 0.537-0.585 of the turning one, and 0.504 if the gate current is 30 % low. Phase C is the worst: Q6 is farthest from TH1.
- **Rule: at standstill, or so slow that one phase carries the current for seconds, at most 0.50 of the continuous setting** (0.60 until change list
  D37). 0.50 is the smallest ratio, 0.504, rounded down. The firmware limits a held or slow motor
  to this by a heat estimate for each leg, and lowers the 2 s peak after a load, never under its 2.5 A default. In simulation only, not
  tested on a board (change list D35). `docs/bringup.md` step 36 is the check that confirms it.
- The 2 s peak rule starts from TH1's reading. With a heat sink a tab can be up to 54 K hotter than that, so its slope must be derived
  again when the sink is designed.
- TH1 cannot protect a peak. At 80 A locked rotor and 60 V from 40 C it still reads 40 C when the hottest
  junction reaches 150 C (`\psThAtTjOneFifty`). At MAB's 78 A / 42 V test it reaches 100 C at 1.5 s, after the
  junction passed 150 C at 0.14 s (`\psMabSevenEightThHundred`, `\psMabSevenEightTr`).
- TH1 becomes the Murata NCU18XH103F60RB, same curve (block 08).

Source: heat solve of 22 Dec 2026, steady state and linear. All six copper layers and the vias, on the board just before its last copper
changes (the drain tabs are the same). Grids 0.4 and 0.3 mm, and 0.2 mm for the turning cases and the ratios. ASSUMED: 12 W/m2K on each
face, FR4 0.30 W/mK, via wall 20 um. Losses are block 01's for each leg current at a junction of 150 C, with the gate currents of D37 (24 Dec 2026). The FETs' extra resistance above 150 C is
left out, so junctions over 150 C are on the low side. Not measured; `docs/bringup.md` step 36 checks it.

## Phase and bus copper

Short-neck model, the neck held at both ends by the pours, ΔT = ρ_100 I² / (8 k t²) for a neck as long as it is
wide (block 01 section 11, neck length ASSUMED equal to its width):

- On this model the rise does not depend on the neck width, so every neck on 70 um copper (the phase necks,
  3.0-4.0 mm, and the LSA, LSC and GND necks, 2.0-3.2 mm) rises the same: 0.6 K at 20 A, 9.5 K at 80 A and
  18.9 K at 113 A (`\psTabNeck`).
- At the derated peak, the 2 s limits with the via arrays (31-37 A), that is 1.5-2.1 K (`\psNeckIlimLo`,
  `\psNeckIlimHi`).
- On the old 35 um inner layers (before O5 closed with 2 oz on all six layers) the low-side necks reached 38 K
  at 80 A and 76 K at 113 A (`\psNeckLsEightyOld`, `\psNeckLsHundredThirteenOld`).
- On the IPC-2221B long-trace chart, one layer at a time, the necks do not pass 20 A. That chart is the wrong
  model for short necks between pours; measured neck lengths would settle it.

Low-side source copper, phase A against phase C (block 01, section 11; DC copper solve at 20 C of the final board,
22 Dec 2026, 0.025 mm grid): Q2 -> RS1 is 0.264-0.300 mOhm against 0.164-0.213 mOhm for Q6 -> RS3,
phase A 1.41-1.61 times phase C (`\psRlsALo` ... `\psRlsRatioHi`). It was 0.261-0.287 and 0.163-0.203 mOhm on the board of 20 Dec, and
0.358-0.388 and 0.203-0.242 mOhm before this copper was rebuilt.
Q2's source pin 2 is 5.97 mm from the shunt pad (centres) against 4.82 mm on phase C. With the whole current on the path at 100 C
(an upper bound) phase A dissipates 0.05 W more at 20 A and 0.18 W more at 40 A (0.37 J over a 2 s peak). That is
0.2 % of the P1 board loss and 0.10 K on the power stage at the 60 V Rout above. It decides no rating.

This copper heats locally in a peak. Rise after 2 s at 45 A, duty 0.9, against the 10 K floor of the owner's sibling rule
(board of 22 Dec 2026, heat solve of that day). **45 A was the peak until change list D37. At the 34.8 A of today every value is 0.60 of the table's**
((34.8 / 45)^2, calculated): 5.9 K on phase A in the first row, 6.7 K in the last.

| Case | Phase A [K] | Phase C [K] |
|---|---|---|
| Via wall 20 um, FR4 0.30 W/mK, 0.1 mm grid | 9.99 | 8.69 |
| The same on a 0.05 mm grid | 9.62 | 8.28 |
| Via wall 18 um, JLCPCB's published average (0.05 mm grid) | **10.49** (10.11) | 8.95 |
| FR4 0.25 W/mK | **10.69** | 9.31 |
| Both | **11.21** | 9.59 |

At 45 A phase A is at the floor and goes over it with either input (O16); at 34.8 A it stays under it. The new copper of change list D36 (24 Dec 2026)
lowers the first row to 9.83 / 8.56 K at 45 A. Hand check, phase A: 0.9 x 45^2 x 0.3705 mOhm (100 C) = 0.675 W.

The high-side paths rise 5.67 / 8.01 / 7.11 K on phases A / B / C. Hottest over coolest is 1.41, over the rule's 1.3, but under its 10 K
floor, so it is reported and not failed. Comparison with the board of 20 Dec: change list section 17.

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

Design rules: default 0.15 mm track/space, 0.45/0.2 mm vias; HV_60V class 0.4 mm tracks, 0.6/0.3 mm vias, 0.2 mm clearance.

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
4. **Snubbers.** (Not to be mixed up with C25 + R34 and C33 + R36, the capacitor and resistor across the half-bridges of phases A and C: those are fitted,
   and without them the driver's SHx pin goes further under ground. Change list section 18.) R30-R32 / C23, C27, C31 stay DNP; C23, C27, C31 have an MPN (TDK C1608C0G2A222J080AA,
   2.2 nF 100 V C0G) so they can be fitted. Already at IDRIVE 150/300 mA (100/100 mA since D37) they did not lower the governing low-side
   turn-off peak (78 V with and without), and fitted they dissipate 0.40 W per phase at 60 V, 1.19 W per
   board, in a 1206 resistor good for about 0.49 W on a 100 C board (block 01). Fit them only for the first double-pulse
   comparison (block 02).
5. **60 V clearance.** Net class `HV_60V` (VBUS, phase nets, high-side gate nets, charge pump, LM5017
   switch node, snubbers) is routed at 0.2 mm. 0.15 mm is allowed only for tracks and vias inside the driver's fan-out area (U4). The
   FET pads had that exception too until 22 Dec 2026; they now keep 0.2 mm (change list D30). That meets IPC-2221B B4 (external, coated: 0.13 mm for 51-100 V) but not B2 (uncoated:
   0.6 mm). Owner decision D5 (11 Dec 2026): conformal coating stays on the power stage and gate-drive area
   only, and every 60 V gap in the 12 V-buck and TVS area, which is not coated, widens to 0.6 mm (change list
   section 8; open item O6). RON12, U1's timing pin, counts as a 60 V net there since 22 Dec 2026 (D25). Since 13 Dec 2026 J2, J10-J12 and J5 also keep 0.6 mm between 60 V copper and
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
   2.69 mm. A vertical via makes a horizontal field, B = mu0 I / (2 pi r): 11 uT at the 0.1 A of D37
   (32 uT at the 0.3 A before) and 210 uT at the 2 A strong pull-down, for about 100 ns, against the 35-70 mT axial field the AS5147P reads.
   Accepted (13 Dec 2026 layout review); GLC and SPC must not be moved apart, since that grows their loop. A PHC via
   sits 0.425 mm from U7's unused pin 9, so U7's west pad row (pins 8-10) stays coated (owner, 13 Dec 2026).
8. **Buck layout.** A new 100 nF 100 V 0603 sits directly across U1 pin 2 (VIN) and pin 1 (RTN); C5 is
   3.902 mm from VIN (pad centre to pad centre), turned so its GND pad faces pin 1 (blocks 03, 05; done). C3 (VCC)
   sits 1.84 mm from U1 pin 6. Keep the SW node (SW12) small: R8 now sits
   at the SW pin side, and the 7.5 mm SW12 track on B.Cu is gone. Keep R6, R7 and C9 on the FB side of U1,
   and FB away from L1 and SW. L1 is now the Panasonic ETQ-P4M101KVC, 10.7 x 10.0 x 4.0 mm at (148.88, 86.15),
   with an 11.7 x 11.0 mm keep-out for top copper and vias under the body; the U1 area, U5 and the RS-422
   group were re-placed for it (block 05, change list D12 and section 11).
9. **Screw keep-outs.** Silkscreen rings mark the 4.8 mm standoff / screw-head area at every
   mounting hole. No outer-layer copper inside them, GND included (the MD80 docs warn about screw
   heads shorting to planes, and a screw through the mask would tie the housing to board ground). Since
   19 Dec 2026 pour keep-outs hold the outer fills 2.75 mm from the mounting-hole centres and 2.5 mm from the
   edge notches. Nearest pad copper to a mounting hole: U1 pin 9, 2.80 mm, under solder mask; nearest bare pad:
   C21 pin 1, 3.03 mm. R24, U8 and C64 were moved to 3.25 mm or more (change list section 15).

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
