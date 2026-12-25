# better-md80 design record, part 9: change list

Compiled 11 Dec 2026 from block notes 01–08. Each row says what changes on the board, and the note and section
that derives it. The note is the authority: check the value there, not here. DigiKey stock was read through the
API on 11 Dec 2026 by the block authors.

**Status.** A row is **to apply** until the design files (tools/design.py, the layout scripts) carry it. Then it
becomes **applied** with the commit. All rows are applied, except where §11 says otherwise.

## Owner decisions behind this list (11 Dec 2026)

| # | Decision | Effect |
|---|---|---|
| D1 | Bus 12–60 V, MD80 ratings as published, no named motor | 00_requirements R1, R2, R7 |
| D2 | Peak current is derated, and a separate heat sink is designed later | 00_requirements R2, R3; block 01 |
| D3 | Gate-drive rail at 16 V, and the TPS62163 replaced by a 5 V buck rated for 28 V or more in | block 05 §4.7; block 06 |
| D4 | LM5017 inductor: a larger value that fits, not soft-start | block 05 |
| D5 | 60 V gaps in the buck/TVS area widened to 0.6 mm (IPC-2221B B2, uncoated). Coating stays on the power stage and gate drive only | 00_requirements R8, O6 |
| D6 | Apply every confirmed change now | this list |
| D7 | Pre-charge is provided by the power distribution system (PDS), not by this board. The PDS must hold each board's bus to ≤ 64 V peak and ≤ 2 V/µs at plug-in (≥ 2.0 Ω series or a ≥ 200 µs ramp) | 00_requirements O7; blocks 02, 03 |
| D8 | 12 V bus: the worst-case start-up risk is accepted (VM 9.06 V worst vs the DRV8353's 9.0 V rising UVLO; 10.59 V typical, with the Panasonic L1). A board that fails to start only stays off; the bus minimum is not raised. **Corrected 12 Dec 2026 (§12):** with block 06's real +5V load (411 mA, not 370 mA) VM is 9.00 / 10.57 V; 8.94 V worst with the AksIM-2 on AUX; 8.69 V worst with a CAN fault and AUX at its limit, below the 8.8 V highest falling UVLO | block 02, block 05 §Dropout |
| D9 | CAN ESD at about ±58 V against a 60 V short is accepted as is; the AUX 5 V limiter (232–306 mA) already covers the AksIM-2 (about 193 mA), above MAB's published 150 mA | block 08 |
| D10 | Ambient 40 °C (O2) and coating on the power stage and gate drive only (O6) become the design values | 00_requirements O2, O6 |
| D11 | Close the remaining open items (O5, O10–O14) with derivations, re-derive the current trip and VDS_LVL for the derated peak, read L1's datasheet | §4 (L1), §9, §11; 00_requirements open items |
| D12 | L1 becomes the Panasonic ETQ-P4M101KVC. The TVS-clamp case (81.6 V across L1, 1.6 V over its 80 V rating) is accepted. **Corrected 12 Dec 2026 (§12):** with D1 at 100 °C, block 03's design maximum of 104.3 V, L1 sees 89.1 V, 9.1 V over; the FETs and U1 are already past their 100 V ratings at that clamp. To fit its footprint, U5 moves 2.75 mm east with its parts and the RS-422 group is re-placed (option 1) | block 05 §Replacement; §4; §11 |
| D13 | **19 Dec 2026 (co-review, finding 4).** Operating rule: no connector that carries VBUS is mated while the supply side is live. D7's pre-charge acts when the PDS energises the bus; a connector mated after that sees the whole bus through its lead with no pre-charge. No board change | §9; 00_requirements O7; block 03 |
| D14 | **19 Dec 2026 (co-review, finding 4).** The board carries no fuse and no reverse-polarity blocking, and none is added. Every cable from the PDS that feeds a board, or a chain of boards through J1/J2, has its own fuse. Part and rating are open (O15). Since D31 (22 Dec 2026) no board is fed through another, so this is one cable and one fuse per board | §9; 00_requirements R1, O15 |
| D15 | **20 Dec 2026 (co-review, finding 3).** The low-side source copper of phases A and C (Q2 → RS1, Q6 → RS3) is rebuilt and accepted as it stands. Rise after 2 s at 45 A: A 9.86 K, C 8.88 K (were 19.39 and 12.60 K), both under the 10 K floor of the sibling rule. Accepted with it: phase A goes over 10 K if the via wall is 18 µm or FR4 conducts 0.25 W/mK, both assumed inputs (O16); the high-side rise ratio is 1.304 with the hottest path at 7.02 K, which the rule reports and does not fail. These are the values of the board of 20 Dec. The final board is slightly higher: D34 | §14; 00_requirements O16 |
| D16 | **21 Dec 2026 (hardware re-review, finding 1).** C9 goes from 100 nF to 2.2 nF. Value and part number only | §16; block 05 §Ripple injection |
| D17 | **22 Dec 2026 (hardware re-review, finding 3).** The VBUS strip on B.Cu ends at x 126.83 instead of 125.5, and one keep-out holds the ground fill 0.62 mm off its end at J2 | §16; D5 |
| D18 | **22 Dec 2026 (hardware re-review, finding 4).** The 10 A rms of J1/J2 covers DC and ripple together, in every mode, braking included. Short supply leads are allowed (owner): the firmware holds the 10 A with a ripple estimate set for the lead, and its default covers every lead from 0.3 µH. Each high-current drive has its own fused cable. Chaining was allowed while the combined input current stayed at or below 10 A rms; D31 withdrew that the same day. Current-loop bandwidth above 2 kHz is not allowed until the 5 kHz case is fixed. No board change | §16; 00_requirements R1, O15, O17 |
| D19 | **22 Dec 2026 (hardware re-review, finding 5).** The VBUS lane on In3 jogs to x 136.95 beside the screw hole at (134.5, 84.5), 0.70 mm from the hole wall instead of 0.30 | §16 |

D20 to D35 come from the review of 22 Dec 2026. The design side decided them, not the owner; the owner may change any of them. Section 17 gives the
reason, the before and after values and the check for each.

| # | Decision (22 Dec 2026) | Effect |
|---|---|---|
| D20 | Inner copper keeps 0.60 mm or more from the seven screw holes and notches | §17 |
| D21 | The ground fill keeps 0.60 mm or more from phase C copper at J5, which is masked from the coating | §17; D5 |
| D22 | Two more ground vias at RS3, one more at C111 | §17 |
| D23 | R83 moves 0.7 mm west, away from J4's hand-soldered pins | §17 |
| D24 | Silkscreen: 1.0 mm text where it fits, phase letters, and what each J1 / J2 position carries. No pin-1 mark on J1 / J2 | §17; docs/mechanical.md |
| D25 | RON12 counts as a 60 V net and keeps 0.6 mm in the uncoated buck area | §17; D5 |
| D26 | U3's ground pin: solid pad, wider tracks, two vias under 2 mm away | §17; block 06 |
| D27 | Q1–Q6 get Infineon's land pattern for the PG-TSON-8 package | §17 |
| D28 | C48's ground pad goes on thermal spokes. R12's and C75's stay solid | §17; hardware/fab/README.md |
| D29 | R86, R87, R88 (100 kΩ) hold three logic inputs while the MCU drives none of them | §17 |
| D30 | The 0.15 mm clearance exception no longer covers the FET pads | §17; docs/thermal_layout.md |
| D31 | Connector rule, supply end: each board on its own lead, from a battery or 150 µF or more; no power through another board's J2 | §17; 00_requirements R1, O17; block 03 |
| D32 | The 2 s peak current is scaled down on a board warmer than 40 °C | §17; 00_requirements R2; block 01 |
| D33 | New requirement R9: what the bridge does when control is lost | §17; 00_requirements R9 |
| D34 | D15 is carried over to the final board by the design side: phase A's source copper rises 9.99 K, 0.13 K more than the owner accepted. **Open for the owner** | §17; 00_requirements O16 |
| D35 | Holding still: at most 0.60 of the continuous current setting. The firmware limits it by a heat estimate per leg (in simulation, not tested on a board) | §17; 00_requirements R2; block 01 |

D36 and D37 are of 24 Dec 2026, also by the design side; the owner may reverse them. Section 18 has the specification, the change and the checks.

| # | Decision (24 Dec 2026) | Effect |
|---|---|---|
| D36 | Phases A and C each get 220 nF in series with 47 mΩ from the high-side drain (VBUS) to the low-side source, before the shunt: C25 + R34 and C33 + R36, bottom side. C111 moves 1.7 mm to make room. It lowers the undershoot of the driver's phase pin at high-side turn-off | §18; block 02 |
| D37 | **Final for the first build:** gate current 100 mA on and 100 mA off (was 150 / 300 mA), TDRIVE 2000 ns unchanged. No board change. It costs current: 2 s peak 34.8 A at 48 V and 31.8 A at 60 V (was 45.0 / 42.4), clamp 37 A (51), trip 49 A (65), holding share 0.50 (0.60), and 20 A rms needs a heat sink of 2.0 K/W (3.75). The continuous setting (0xE016) ends at 28.3 A, the amplitude of 20 A rms. In the firmware since commit `e42982f`; the one to use is `74d280f` or later | §18; blocks 01, 02, 04, 07; 00_requirements R2, R4 |

## 1. Gate drive and power stage

| Ref | Old | New | MPN | Note | Why |
|---|---|---|---|---|---|
| R82 | 22 Ω 0603 | 1 Ω 0603; **1.8 Ω since 13 Dec, ESR03EZPF1R80 (§13)** | Rohm ESR03EZPF1R00 | 02 VDRAIN | The charge-pump current flows through it. At 22 Ω it puts 0.27–0.41 V on the high-side VDS monitor, against a 100 mV budget |
| C76 | 2.2 µF 100 V X7S 1206 | 47 nF 100 V C0G 1206; **2.2 nF since 13 Dec, C1206C222J1GACTU (§13)** | Murata GRM3195C2A473JA01D | 02 VDRAIN | τ ≤ 75 ns so VDRAIN tracks the bus ripple (±1.66 V error today) |
| R20–R25 | 0 Ω | 2.2 Ω 1 % 0402 | Vishay CRCW04022R20FKED | 01, 02 gate loop | Gate-loop Q 2.5–3.4, against ≤ 1 (≥ 1.43 Ω needed) |
| R41 | 10 kΩ | 1.0 kΩ 0402 | Panasonic ERJ-2RKF1001X | 02 logic pins | The SDO open-drain rise limits SPI to 2.3 MHz. 1 k allows 5 MHz |
| C46 (DVDD) | 1 µF 10 V 0402 | 1 µF 25 V 0603 | Yageo CC0603KRX7R8BB105 | 02 | DC-bias margin (optional in the note; applied) |
| C40 + 2 new (VM) | one 10 µF 25 V 0805 | three 10 µF ±10 % 50 V X7T 1206 (1.8 mm max), +16V to GND, all within about 10 mm of U4 pin 3. New refs C77, C78 | Murata GRM31CD71H106KE11L | 02 VM capacitor | TI: "≥ 10 µF" local VM capacitance. Read as effective at 16.64 V over −40 to 125 °C: 4.26 µF worst per part, three give 12.8 µF. Today's part keeps 1.94 µF; two new parts give 8.5 µF worst (marginal) |
| Q1–Q6 drain tabs | no vias | 16 vias, 0.3 mm drill, 1.0 mm pitch, epoxy filled and capped, per FET | n.a. | 01 thermal vias | 2 s limit 34–41 A → 42–51 A; through-board 13.5 K/W per FET |
| C23, C27, C31 | no MPN (DNP) | 2.2 nF 100 V C0G 0603, still DNP | TDK C1608C0G2A222J080AA | 01 snubbers | Orderable if fitted; R30–R32 stay DNP |

## 2. DC link and protection

| Ref | Old | New | MPN | Note | Why |
|---|---|---|---|---|---|
| R2 | 5.1 kΩ | 3.65 kΩ 1 % 0402 | Panasonic ERJ-2RKF3651X | 03 VBUS sense | PA3 must stay ≤ 4.0 V with the TVS clamping (104.3 V hot). The review's 4.3 k fails |
| C100–C123, C5 | TDK C3216X7S2A225K160AB | TDK C3216X7S2A225K160AE (soft termination) | same value | 03 bank | The AB part has 0 stock. The AE part has the same DC-bias data, 1.08× the ESR, 1.9 mm max height |

C76 is no longer a bank part after the gate-drive change.

## 3. Current sense

| Ref | Old | New | MPN | Note | Why |
|---|---|---|---|---|---|
| R43, R44, R45 (new) | none | 47 Ω 1 % 0402, one in series in each of SOA/SOB/SOC at U4. C48–C50 move to the MCU end. Each line gets a new net | Panasonic ERJ-2RKF47R0X | 04 output filter | 470 pF directly on the amplifier output is 7.8× the only load TI characterises |
| C48 note | "at MCU pin" | corrected with the move | n.a. | 04 | |

## 4. 12 V → 16 V supply (LM5017)

| Ref | Old | New | MPN | Note |
|---|---|---|---|---|
| net +12V | +12V | **+16V** | n.a. | 05 |
| R5 (RON) | 178k | 130k 0603 | Panasonic ERJ-3EKF1303V | 05 §4.4 |
| R6 | 422k 1 % 0402 | 576k 0.1 % 0603 | Yageo RT0603BRD07576KL | 05 §4.7 |
| R7 | 49.9k 1 % | 49.9k 0.1 % 0402 | Vishay TNPW040249K9BEED | 05 §4.7 |
| R8 | 56.2k | 33.2k 0603 | Vishay CRCW060333K2FKEA | 05 §4.6, eq. 7 |
| C10 | 22 µF 25 V 1210, 2.5 mm, bottom side | 10 µF 35 V X7R 1206, 1.8 mm | Samsung CL31B106KLHNNNE | 05 §4.8; requirement R6 (2.3 mm below) |
| new | none | 100 nF 100 V 0603 across U1 pin 2 (VIN) and pin 1 (RTN) | Murata GRM188R72A104KA35D | 05 §4.9 |
| L1 | 22 µH WE-MAPI 4020, 4.1 × 4.1 mm | 100 µH ±20 %, Isat 3.5 A (−30 %), 266 mΩ max, 80 V peak rated, 10.7 × 10.0 × 4.0 mm, shielded, AEC-Q200. Footprint `better_md80:L_Panasonic_PCC-M1040M-LP_ETQP4M` from Panasonic's land pattern (AGL0000C63 p.11), 11.7 × 11.0 mm keep-out under the body (top copper and vias) | Panasonic ETQ-P4M101KVC | 05 start-up, §4.6, §Replacement (D12). First pick Eaton SDCHA1V8040-101-R failed: see below |

L1 details (block 05):
- **Footprint.** Nothing at 82–150 µH with enough Isat fits 6 × 6 mm. The DigiKey parametric search returned 88 parts, the smallest 8 × 8 mm.
- **Why not 82 µH.** It fails the forced-off-time rule at its −20 % tolerance: the current falls 0.763 A, against the 0.70 A limit.
- **Eaton's datasheet fails it (read 11 Dec 2026, ELX1097 p.2–3):** rated voltage 20 V across the inductor, against
  44.8 V in normal running at a 60 V bus (it is exceeded above a 35.2 V bus) and 81.6 V during a TVS clamp. The
  current-limit peak at 60 V is 1.46 A against Isat 1.45 A (−1 %). Eaton also asks for no copper under the part.
- **Replacement search (DigiKey API, 11 Dec 2026):** shielded or semi-shielded SMD, Isat ≥ 1.6 A, height ≤ 4.0 mm:
  14 parts at 100 µH, 0 at 120 and 150 µH; none smaller than 10.7 × 10.0 mm. Best: **Panasonic ETQ-P4M101KVC**
  (AGL0000C63): 80 V peak operating voltage, Isat 3.5 A (−30 %), 266 mΩ max, 10.7 × 10.0 × 4.0 mm, AEC-Q200,
  170 °C. It meets 44.8 V and the 64.6 V over-voltage trip (49.4 V across L1); only a TVS clamp event (81.6 V)
  exceeds 80 V, by 1.6 V. Vishay IHLP-4040DZ (75 V), Pulse PA4342 (60 V DC) fail on voltage; TE 36561040M101T
  states none; Eaton HCM1A1104 is 4.5 mm tall.
- **Chosen and applied (D12, 11 Dec 2026):** Panasonic ETQ-P4M101KVC. In current limit at 60 V its peak is 1.42 A
  against 3.5 A Isat; VM at a 12 V bus is 9.06 / 10.59 V worst / typical (was 9.02 / 10.58 V) at the 370 mA +5V
  load block 05 then used; 9.00 / 10.57 V at block 06's 411 mA (§12). KiCad's stock
  L_Panasonic_PCC-M1040ML has the 1.0 µH part's pads, so a new footprint was drawn from AGL0000C63 p.11: pads
  3.439 × 3.251 mm at ±4.313 mm, 12.6 mm long. The re-placement it needed is in §11.

No VCC diode. At a 16 V rail it would put VCC over its 13 V absolute maximum (05).

## 5. 5 V and 3.3 V supplies

| Ref | Old | New | MPN | Note |
|---|---|---|---|---|
| U2 | TPS62163DSGT, WSON-8 | TPS62932DRLR, SOT-583-8 (Package_TO_SOT_SMD:SOT-583-8); 3.8–30 V in, 2 A, 1.2 MHz (RT to GND). Pins: 1 RT, 4 GND (both GND); 2 EN5; 3 +16V; 5 SW5; 6 BST5; 7 SS5; 8 FB5 | TI TPS62932DRLR | 06 §3–12 |
| L2 | 2.2 µH 1008 | 3.3 µH, Inductor_SMD:L_Wuerth_MAPI-3020, 2.0 mm tall | Würth 74438336033 | 06 (eq. 15–18) |
| C12 | 10 µF 25 V 0805 | unchanged, +16V to GND | Cal-Chip GMC21X7R106K25NT | 06 |
| C18 (new) | none | 100 nF 50 V 0402, directly across U2 pin 3 (VIN) and pin 4 (GND) | Murata GRM155R71H104KE14J | 06 input-cap rule |
| C19 (new) | none | 100 nF 16 V 0402, BST5 to SW5 | Murata GRM155R71C104KA88J | 06 |
| C20 (new) | none | 10 nF 50 V 0402, SS5 to GND (1.45 ms soft start) | Murata GRM155R71H103KA88D | 06 eq. 6 |
| C13, C21 (new) | one 22 µF 10 V 0805 | two 22 µF 10 V 0805 (≥ 10 µF effective needed) | Cal-Chip GMC21X7R226M10NT | 06, TI Table 10-2 |
| R9 (new) | none | 52.3 k 1 % 0402, +5V to FB5 | Panasonic ERJ-2RKF5232X | 06 eq. 1: 4.98 V |
| R10 (new) | none | 10.0 k 1 % 0402, FB5 to GND | Vishay CRCW040210K0FKED | 06 eq. 1 |
| R11 (new) | none | 383 k 1 % 0402, +16V to EN5 | Panasonic ERJ-2RKF3833X | 06 eq. 3–5: start 7.6 V |
| R12 (new) | none | 69.8 k 1 % 0402, EN5 to GND | Vishay CRCW040269K8FKED | 06 eq. 3–5 |
| U3 | TLV75533PDBVR (0 stock) | TLV75733PDBVR, same pinout | TI TLV75733PDBVR | 06 §12 |
| C14 | 1 µF 10 V 0402 | 2.2 µF 10 V X7R 0603 | Murata GRM188R71A225KE15D | 06 §10 |
| new (+3V3A damper) | none | 1.0 Ω 0402 in series with 4.7 µF 10 V 0603, +3V3A to GND near C16/C65 | Vishay CRCW04021R00FKED, Cal-Chip GMC10X7R475K10NT | 06 §13: resonance Q 9.2 → damped, 11.1 Ω peak → 1.3 Ω |

## 6. MCU

| Ref | Old | New | MPN | Note |
|---|---|---|---|---|
| R62 | 1 kΩ | 1.5 kΩ 0402 | Panasonic ERJ-2RKF1501X | 07 GPIO: PC13–15 total 3.11 → 2.49 mA (limit 3 mA) |
| new | none | 0 Ω 0402 in series U5.6 → Y1.3/C69, a footprint for a drive-level resistor | Panasonic ERJ-2GE0R00X | 07 clock, AN2867 |
| U5 | STM32G491CCT6 | unchanged. The 130 °C CCT3 has 0 stock and a 52-week lead time | n.a. | 07 temperature |

## 7. Interfaces

| Ref | Old | New | MPN | Note |
|---|---|---|---|---|
| D70 | PESD2CAN,215 (24 V, NFND) | PESD2CANFD60LT-QR, same SOT-23 footprint and pins | Nexperia | 08 CAN ESD: 60 V working, ≤ 6 pF |
| K1 | CPC1017NTR (obsolete) | G3VM-101UR(TR05), **new VSON-4 footprint** | Omron | 08 termination: 100 V, Ron ≤ 14 Ω |
| R70 | 680 Ω | 270 Ω 0402 | Panasonic ERJ-2RKF2700X | 08: LED current 5.4–8.8 mA |
| R71 | 110 Ω 0603 | 107 Ω 0805 (0603 ERJ-3EKF1070V until §12) | Panasonic ERJ-6ENF1070V | 08: total termination 105.9–128.7 Ω; 103 mW at 85 °C against 84 mW for the worst CAN traffic |
| R72, R74, R75, R77, R78 | 33 / 100 Ω | 470 Ω 0402 (270 Ω until the Codex review, §12) | Panasonic ERJ-2RKF4700X | 08 AUX: a short at the connector stays ≤ 20 mA per pin, ≤ 3.5 mA into U7's input clamp, ≤ 58 mW in the resistor |
| R73 | 33 Ω | 470 Ω 0402 | Panasonic ERJ-2RKF4700X | 08 AUX MISO |
| new ×2 | none | 680 Ω 0402: RS422_A to +3V3, RS422_B to GND (fail-safe bias) | Panasonic ERJ-2RKF6800X | 08 RS-422: idle input 0.258 V |
| new (AUX 5 V limiter) | none | TPS2552DBVR, EN to GND, R_ILIM 100 kΩ, 100 nF in, 1 µF out; new net +5V_AUX to J3.1 and J4.1 | TI TPS2552DBVR; ERJ-2RKF1003X | 08 AUX 5 V: limit 232–306 mA |
| TH1 | NCP18XH103F03RB (NFND) | NCU18XH103F60RB | Murata | 08 thermistors: same R25 and B |

## 8. Layout

| Item | Change | Note |
|---|---|---|
| Clearance rule | "HV at fine-pitch fan-out" applies to tracks and vias enclosed by FINEPITCH_U4, not to any HV object touching it | review; 00 R8 |
| CANL via (137.9, 103.5) | Move out of the VBUS_D1 pour | 08; review |
| Buck/TVS area | Every 60 V gap ≥ 0.6 mm (D5). Today: SW12–+12V via 0.25 mm, VBUS–+5V via 0.33 mm, SW12–R73.2 0.38 mm, CANH via–C6 0.40 mm, VBUS–UVLO12 0.42 mm | review; 06 |
| R8 | Move to the SW pin. This removes the 7.5 mm SW12 track on B.Cu | 05 |
| C5 | Rotate so its GND pad faces U1 pin 1 | 05 |
| GND vias | At C3.2, C10 GND, the new 100 nF, C12.2, C13.2, C14.2, U6.2, U6.8, C70.2, C72.2, U8.4, U7.5, U7.13, C71.2, C75.2 | 05, 06, 08; review |
| Decoupling | C61 beside U5 pin 24; C60 routed straight from pin 36 with a via at the pad; C66 to pins 19–21; C67 next to U5 pin 7; 100 nF within 2 mm of U7 pin 11 and U6 pin 5 | 07, 08 |
| Vias in bus-cap pads | C116, C119, C120: set the board's via fill and cap to on, matching the fab order | 03; review |
| Sense lanes | Route SPC/SNC stacked like phase A; route CANH/CANL together | 04, 08 (low priority) |
| J1/J2 pins | Rule "60 V uncoated: J1 / J2 pins (D5)": outer-layer 60 V copper ≥ 0.6 mm from J1/J2 other-net pads, and J1/J2 60 V pads ≥ 0.6 mm from other nets; scoped by footprint, not area, so the VBUS pours pull back only around the pins. Smallest real gap before the rule: 1.0 mm | 00 R8; D5 |

## 9. Firmware and system (no board change)

The firmware notes (docs/firmware.md) carry these and have moved to a separate private repository (15 Dec 2026).
Values below that changed on 13 Dec 2026 are marked; §13 gives the reason.

**Changed 24 Dec 2026 by D37 (§18).** The bullets below keep the values they had with gate currents of 150 / 300 mA. Now: 2 s peak 34.8 / 31.8 A at 48 / 60 V,
clamp 37 A, trip 49 A (a true current of up to 54.5 A), on a low bus clamp 22.9 A and trip 32 A, ADC trigger 2625 ns, duty cap 86.0 % (89.4 % on a low bus), holding share
0.50. The VDS codes, OCP_DEG, TDRIVE and the 8.4 A input limit stay. The continuous setting (0xE016) ends at 28.3 A. In the firmware since commit `e42982f`; the one to use is `74d280f` or later.

- **Pre-charge / inrush limiting at 60 V** (O7): blocks 02 and 03 both require it. Peak ≤ 64 V and ≤ 2 V/µs at each
  board: a ramp of at least 200 µs, or at least 2.0 Ω in series per board (see §10, item 1). Without it, a 2 m hot
  plug at 60 V reaches 98–133 V depending on loop resistance. **Provided by the PDS (D7).**
- **No live mating (new, 19 Dec, D13):** a PDS pre-charge acts once, when the PDS energises the bus. A board or a
  chain plugged in after that gets none. So the order is: supply side off, mate the connector, PDS pre-charge, run.
  Block 03's figures for a live plug through a 2 m lead: 108.1 V at 48 V (25 °C), 126.7 V at 60 V (25 °C), 131.8 V at
  60 V (100 °C), against the 100 V parts. Its 41 V "safe" bus covers the peak voltage only; the 2 V/µs VDRAIN limit
  was derived as a ramp or series-resistor requirement, and block 03 gives up to 43 V/µs for the 60 V live plug.
  Unmating under load is not analysed in any block.
- **Branch fuse (new, 19 Dec, D14):** the board has no fuse. A shorted half-bridge or bus capacitor is limited only
  by what is upstream. Each cable from the PDS to a board or a chain therefore has its own fuse (one board per cable since 22 Dec, D31). Bounds from this
  record: rated current ≤ 10 A (the connector limit, 00_requirements R1; in a chain the first connector carries the
  whole chain, so the 10 A covers the chain); it must carry the 8.4 A DC input limit of one board (above); DC
  voltage rating ≥ 60 V (R1); interrupt rating ≥ the source's short-circuit current. Fuses are normally run below
  their rating (about 75 %, ASSUMED: general practice, check the chosen part's derating curve), so a 10 A fuse does
  not carry 8.4 A continuously with margin. The part, or a lower input-current limit, is open item O15.
- **Reverse polarity (recorded 19 Dec, D14):** not blocked on the board. The Micro-Fit housings are keyed, so it
  takes a mis-wired harness. Then the FET body diodes (two in series per half-bridge) and D1 (unidirectional)
  conduct from GND to VBUS, and the branch fuse is the only limit. Check harness polarity before first power.
- **Low bus:** low-bus mode below a 23 V VBUS reading (back above 24 V): current limit × 0.62 (worst, VM 9.00 V at
  a 12 V bus; 0.94 typical), firmware trip 42 A, PWM ≤ 38 kHz, VDS_LVL 0.8 V (02, 05; values of 12 Dec 2026, §12).
- **Undervoltage (O13):** trip at an 11.2 V VBUS reading, restart above 11.7 V, 1 ms debounce, with the one-point
  VBUS calibration (02).
- **Bus capacitance at 60 V (O10):** firmware caps the current amplitude at the TVS-threshold amplitude from block 03,
  so the bus ripple stays under D1's 66.7 V breakdown (03). **Changed 13 Dec:** at every bus voltage, not only above
  55 V, and from the complete worst case: 29.5 A at a 55 V reading, 12.5 A at 60 V (was 22 A).
- **Input current (new, 13 Dec):** DC input current held to 8.4 A, so that it and the cable's ripple current stay
  within the connector's 10 A rms (03).
- **Braking (new, 13 Dec):** into a supply that cannot sink current, firmware catches at most about 0.39 A; such a
  supply needs 31.1 µF of external capacitance per amp, 623 µF at 20 A (03).
  **Added 23 Dec, simulated:** a braking limit of 0 A does not remove this. Under 30 rad/s electrical a load that is
  lowered returns its power, and a supply that takes nothing back went from 23 to 64 V in about 20 ms. The windings are
  then shorted. In one case the shaft was pushed on, the bridge opened at 98 A and the bus reached 107 V, above the 100 V
  parts. So use a battery, or a supply that takes energy back, whenever a load is lowered or braked (`docs/bringup.md`
  step 37).
- **Current loop (O14), changed 23 Dec:** samples and trips in every PWM period, 50 kHz; current loop every second one,
  25 kHz; motion modes and limits at 4.17 kHz. The 7.0 µs budgeted here before for one loop per period was far too low.
  By count, not measured: at most 65.7 % of the 28.09 µs deadline (28.57 µs before D37) with field weakening off.
  With it allowed 71.2 %, 80 % when the second fast interrupt cuts into the step (over the 75 % aimed at), 99.3 % at the high bound; CPU load 59 to 62 %, 65.2 %
  at most (07).
- **Over-voltage reaction:** all three low sides on, never all-off. Regen soft limit ≥ 61.9 V; over-voltage trip
  ≤ 64.6 V (03). **Changed 23 Dec:** the firmware opens the bridge instead where the short would pass the driver's own
  trip and opening is safe.
- **Current sampling:**
  - Sample at the centre of the all-low-side state, which is the counter peak in PWM mode 1, not the underflow
    (04, 07).
  - ADC1 = SOC (IN3), ADC2 = SOA (IN1); sample time ≥ 12.5 cycles (04).
  - Duty cap on A and C: 90.8 % with a late trigger 1668 ns after the low-side window opens, at G = 20 (04; O12).
- **CSA gain 20** confirmed for the derated peak: range ≥ 1.2 × 71.2 A = 85 A is met at gains 5, 10 and 20; 40 gives
  only 60 A. 81 mA per LSB (04). **Changed 22 Dec:** 1.2 × 71.8 A = 86 A, same result.
- **Firmware over-current trip 65 A** (was 96 A): ceil((51 A × 1.10 loop overshoot + 1.77 A half ripple + 1 A noise)
  × 1.0645 + 1.64 A zero-cal error); a true current of 59.5–71.2 A trips it (04).
  **Changed 22 Dec** with the shunt copper in the error (§17): × 1.0679, still 65 A; 59.3–71.8 A trips it.
- **VDS_LVL 0.5 V**; 0.8 V in low-bus mode. **Changed 13 Dec** with the new VDRAIN filter: needs 0.429 V (83.6 A hot at
  VGSH 9.0 V, worst ripple and pickup copper) against 0.45 V, 4.8 % margin, holds for commands up to 55.0 A; low bus
  3.6 %. It assumes the input-current limit above. OCP_DEG 1 µs: fault peaks 734 A (60 V) and 866 A (low bus) against
  the FETs' 920 A pulse rating. TDRIVE 2000 ns; SPI1 at 5 MHz (02). **Changed 22 Dec** (§17): needs 0.434 V (84.2 A), 3.6 %
  margin, commands up to 54.0 A; low bus 2.8 %. The codes stay.
- **Current accuracy (O11, DECISION):** ±(1.7 A + 2.0 % of reading) after zero- and gain-cal; ±(1.7 A + 6.5 %) after
  zero-cal only (04). **22 Dec:** the second figure is no longer met on paper; open for the owner (§17).
  Since D37 it is 4.29 A of 4.1 A at 37 A and 3.07 A of 3.0 A at 20 A, so every board gets the gain calibration (`docs/bringup.md` step 34).
- **Holding still (22 Dec, D35):** at most 0.60 of the continuous setting. In the firmware by a heat estimate per
  leg, in simulation only, not tested on a board; bring-up step 36 confirms it.
- **Peak current:** the board's 2 s rating is block 01's limit with the via arrays, 42–51 A from 40 °C, depending on
  the case. The thermistor is too slow to enforce it (01; 00_requirements R2). **Changed 13 Dec:** until a
  junction-temperature estimate exists, firmware clamps to 45.0 A at 48 V falling to 42.4 A at 60 V, with a 2 s timer.
- **MCU housekeeping:** UCPD1_DBDIS before PWM; IRH_EN = 1; no LSE/RTC output on PC13–15; stop the bridge at
  100 °C die temperature (07).
- **CAN and SPI3:** CAN-FD TDC on with TDCO = 7; SPI3 at 5 MHz with DAEC on; thermistors sampled at ≤ 1 kHz,
  open/short detected at code > 4000 / < 30 (08).

## 10. Where the block notes disagreed (reconciled 11 Dec 2026)

| # | Disagreement | Value that governs | Why |
|---|---|---|---|
| 1 | Pre-charge resistor: ≥ 1.0 Ω (03) vs ≥ 2.0 Ω (02) | **≥ 2.0 Ω** per board | 02's bound V/(R·C) ≤ 2 V/µs ignores lead inductance, so it holds for any lead. 03's 1.0 Ω (1.09 V/µs) relies on the 2 m lead it simulated; a short lead rises faster. |
| 2 | Low-bus current factor 0.72 at VM 10.0 V (firmware.md) vs block 02 | **0.62 worst / 0.94 typical** at VM 9.05 V; PWM ≤ 39 kHz below a 21.8 V bus | Block 02 was re-run at block 05's 9.05 V worst case; firmware.md was stale. |
| 3 | Snubbers: DNP (01) vs fit on first boards (02, simulation.md) | **DNP**; fitted only for the first double-pulse measurement | Fitted, each 2.2 Ω 1206 takes 0.40 W + up to 0.48 W ring energy at 60 V against 0.49 W derated at 100 °C, and 01's study shows the governing turn-off peak at 78 V with and without them. 02's reason (phase B slow-recovery bracket, 88–98 V) is a model bracket that only the measurement can settle. |
| 4 | A/C duty cap 91.8 % (07) vs 90.6 % (04) | **90.6 %** with the late trigger at G = 20 | 07 used the typical 1 µs CSA settling into TI's test load and says block 04 owns settling; 04 derived it for the board's 470 pF and the 0.8 V step. |
| 5 | Open items O8/O9 numbered separately in 02, 03 and 04 | Renumbered: O8, O9 (02); **O10** (03, bus-capacitance vs derating at 60 V); **O11** (04, current accuracy requirement); **O12** (04, usable modulation below R4's 95 %) | Added to 00_requirements' open-item table with O13 and O14 below. |
| 6 | TVS current 51.7 A (01, 03) vs 51.6 A (05, 08) | **51.7 A** | Littelfuse table value for 5.0SMDJ60A (5000 W / 96.8 V = 51.65 A). 05 and 08 corrected. |
| 7 | Firmware undervoltage trip 10.5 V: not derived in any block | **11.2 V trip / 11.7 V restart** (O13, closed in block 02) | Derived from block 05's VM-vs-bus curve; the old 10.5 V failed even on a typical board. |
| 8 | Current loop 40 kHz (MD80, 00_requirements) vs PWM 50 kHz (firmware.md) | **50 kHz**, every PWM period (O14, closed in block 07). **Changed 23 Dec 2026:** 50 kHz for samples and trips, 25 kHz for the current loop | 7.0 µs budgeted at 160 MHz, 35 % CPU. That was far too low: §9. |

Later values (11 Dec 2026, after the copper update and the Panasonic L1): low-bus VM 9.06 V, factor 0.63,
PWM ≤ 39 kHz, regulation down to a 21.7 V bus; duty cap 90.8 %. With block 06's +5V load (12 Dec 2026, §12):
VM 9.00 V, factor 0.62, PWM ≤ 38 kHz, regulation down to a 21.8 V bus.

## 11. As applied to the board (11 Dec 2026)

Rows applied differently from the tables above, as found on the board after the change:

- **SPC/SNC "stacked like phase A" (§8): not applied.** The GHC and PHC lanes cross In2 at y 103–103.6, so SNC cannot
  move to In2. SPC/SNC stay side by side on In3, 0.35 mm apart. CANH/CANL now run together on In2, 0.65 mm apart.
- **100 nF within 2 mm of U7 pin 11: 2.59 mm** centre to centre (1.54 mm pad edge to pad edge). R81 and U4's
  exposed-pad vias hold the nearer spots. The routed length went from 41 mm with 4 vias to 2.6 mm with none.
- **0.6 mm uncoated gaps (D5):** applied by a rule area (BUCK_HV, both outer layers; TVS_HV, top only), with two
  exemptions inside a single part: U1's pins to its own exposed pad (0.45 mm, TI's land pattern) and C7's pads
  (0.4 mm, BST12 to SW12, about 9 V). J1/J2 are covered by a separate footprint-scoped rule (§8); the area rule
  could not cover them without pulling the whole VBUS_FA / VBUS_B pours back to 0.6 mm.
- **U9's capacitors are C79 and C80** (C77 and C78 went to the VM capacitors).
- **C40, C77, C78** sit 6.5, 7.1 and 2.9 mm from U4 pin 3 (nearest pad centre); C77 on top, C40 and C78 on the bottom.
  (Until 12 Dec 2026 this line had C40 and C78 swapped.)
  C77 moved from 6.2 mm in the L1 re-layout, with its +16V via straight into C8.2.
- **Q1–Q6:** 16 vias each, 0.3 mm drill / 0.6 mm pad, inside the drain tab; via fill and cap set to yes in the board
  setup. The 60 V vias keep 0.2 mm from In1, so In1 has a 4 × 4 mm void under each tab.
- **Footprints:** K1 on a new VSON-4 footprint from Omron's recommended pads (no 3D model). L1: see the re-layout
  below (the Eaton footprint is removed).
- **L1 re-layout (D12, option 1):** L1 Panasonic at (148.88, 86.15), pads along x, with the keep-out in its
  footprint: no top copper and no vias under the body (a GND via put at (149.5, 88.5) fails DRC, items not
  allowed). Moves:
  - U5 (158.0, 94.5) → (160.75, 94.5), with its decoupling, crystal and pin-local parts (+2.75 mm in x).
  - RS-422: U8 (168.2, 90.6) → (168.2, 89.6); C73/C74 south of pin 1; R77/R78 at x 168.0 straight onto J4.3/J4.4;
    R83 to (169.1, 95.5). The A/B/Y/Z lanes are each 1.0 mm longer, so the pair skews are unchanged.
  - C10 to the top side at (156.4, 84.5); C77 to (135.9, 90.75); C43/C45/C46 west; LEDs D60/D61 and R61/R62 at
    x 150.2 / 152.85; R75 to (158.5, 82.6); R73 and R74 swapped so the bottom SPI3 lanes nest.
  - U5 fan-out, SPI3, CAN, the 5 V buck vias and +16V re-routed by hand; BUCK_HV extended to x 155.2.

  Routed decoupling, pad centre to pad centre (before → after, mm): U5.48–C62 2.67 → 2.67; U5.1–C62 5.32 → 5.32;
  U5.24–C61 1.59 → 1.59; U5.36–C60 0.98 → 0.99; U5.20/21–C66 1.81 → 1.81; U7.11–C72 2.59 → 2.59; U6.5–C71
  1.97 → 1.95; U8.1–C74 6.08 → 2.67; **U8.1–C73 3.32 → 3.77 (0.45 mm longer)**. Copper diff against the board
  before the re-layout: no connection lost or gained. Neck check unchanged. Known compromises: U2 pin 4, C18, C12
  and U7 pin 5 return through the bottom ground fill (no via may sit under L1), and bottom and inner-layer tracks
  still run under L1. Panasonic's notes (AGL0000C63, "Matters to be observed") ask for no pattern or via facing the
  bottom of the inductor, and keep higher-voltage patterns off the uppermost layer; they do not name inner or bottom
  layers.
- **Copper (O5):** 2 oz (70 µm) on all six layers, middle prepreg 0.45 → 0.36 mm, board 1.60 mm. Block 01's 2 s limits
  became 34–41 A as built and 42–51 A with the via arrays. Neck check unchanged. Widest test width that still joins
  every sink / first width that cuts one (neck_check.py, widths 0.3–3.0, 4, 6 mm; layers not summed): VBUS 3.0 / 4.0,
  PHA 4.0 / 6.0, PHB 3.0 / 4.0, PHC 3.0 / 4.0, LSA 2.0 / 3.0, LSC 3.0 / 4.0 mm. Block 01's finer runs: PHB 3.2 / 3.4,
  LSA 2.0 / 2.1 mm. Q3 pin 1's own entry on F.Cu is narrower (1.5–1.6 mm), the other two pins carry the phase. (Until
  12 Dec 2026 this line gave the cut-off widths as if they were the neck widths.)
- **Build scripts:** personal install paths replaced by environment variables (`tools/localpaths.py`), and the
  netlist's absolute source path rewritten to a repo-relative one (`tools/net_relsource.py`, run by build.sh).

## 12. Independent review (Codex, 12 Dec 2026)

Three read-only reviews of commit c01db4a (schematic and parts; placement and routing; power stage and grounding)
by OpenAI Codex. Each finding was checked against the board, the calc scripts and the datasheets before anything
changed. Owner's go-ahead: 12 Dec 2026.

**Board changes**

| Ref | Was | Now | Why |
|---|---|---|---|
| R72, R74, R75, R77, R78 | 270 Ω ERJ-2RKF2700X | 470 Ω ERJ-2RKF4700X (R73's part) | Block 08 AUX. A +5V short at J3 while the MCU is in reset put 6.2 mA into U7's CLK / MOSI input clamp (AS5147P: input ≤ VDD + 0.3 V); now 3.5 mA, the same as R73 on MISO. With the pin driven low the resistor took 101 mW against an ERJ-2RK's 82 mW at 85 °C; now 58 mW. SCK edge 27 ns 10–90 %, inside the 100 ns half period at 5 MHz. |
| R71 | 107 Ω 0603 ERJ-3EKF1070V | 107 Ω 0805 ERJ-6ENF1070V, same centre (133.4, 95.3) on B.Cu | Block 08 CAN termination. Worst back-to-back CAN FD traffic is 81 % dominant: 84 mW against the 0603's 82 mW at 85 °C; the 0805 takes 103 mW (0.125 W at 70 °C, Panasonic AOA0000C304). DigiKey 83,776 in stock. Pads clear J1's VBUS pad by 0.73 mm (0.6 mm rule) and C40 by 0.6 mm. |
| C61 | horizontal, GND pad east (164.46, 100.25), 4.30 mm track to pin 23's via | vertical at (163.5, 99.77), GND pad north (163.5, 99.29), 2.58 mm straight to pin 23's via | Block 07 decoupling. The review asked for a via beside the GND pad; the nearest clear spot was 1.2 mm away and would not shorten the loop, which closes through pin 23's via north of the pins. Turning C61 removes the 1 mm eastward detour. |

**Record corrections (no board change)**

- **D12, L1 over-voltage:** checked only at D1's 25 °C clamp (96.8 V → 81.6 V on L1). At block 03's design maximum,
  D1 at 100 °C (104.3 V), L1 sees 89.1 V, 9.1 V over its 80 V rating. Still an accepted exception: at that clamp the
  FETs and U1 are already past 100 V (block 03, ``Clamp at IPP'').
- **D8, low bus:** block 05 used its own 370 mA +5V load; block 06's table gives 411 mA (with R70, R41, R62 and the
  RS-422 bias now at their board values; block 06 still used 680 Ω, 10 kΩ, 1 kΩ and no bias). Block 05 now reads block
  06. VM at a 12 V bus: 9.00 / 10.57 V worst / typical (was 9.06 / 10.59 V); 8.94 V worst with the AksIM-2 on AUX;
  8.69 V worst with a CAN fault and AUX at its limit, below the DRV8353's 8.8 V highest falling UVLO, so in that fault
  the driver can drop out at a 12 V bus. Low-bus mode: factor 0.62, PWM ≤ 38 kHz, clamp 31.6 A, regulation down to a
  21.8 V bus, VDS_LVL 0.8 V margin 1 %. The 82 µH Eaton alternative now stalls in block 05's worst start-up corner; the
  fitted 100 µH starts in every corner (worst 1.22 ms). U3's JEDEC junction estimate is 125 °C at 40 °C ambient
  (marginal, as before).
- **Block 01 gate-drive heat:** counted 6 Qg 12 V f = 0.26 W. Now the DRV8353's draw from VM and VDRAIN (TI SLVSFV1B
  eqs. 36–39): 1.01 W at 48 V, 1.14 W at 60 V. Board at P1: 17.8 / 19.6 W (was 17.0 / 18.7 W); required R_out at 60 V
  3.99 K/W (was 4.23); free-air continuous 1.8 A rms (was 3.1).
- **R71, CAN termination:** the record said frames are at most about half dominant; bit stuffing does not limit it to
  that. Worst frames back to back (all-zero ID and data): classic 75 %, CAN FD 64 bytes 81 % without and 73 % with the
  8 Mbit/s data phase. R71 then takes 84 mW against the ERJ-3EK's 82 mW at 85 °C (it takes up to 79 % dominant):
  marginal, at every worst corner together. No 0603 107 Ω part of higher rating had DigiKey stock, so R71 became
  the 0805 ERJ-6ENF1070V (owner, 12 Dec 2026; see the board changes above).
- **Block 04:** the Kelvin tap overlaps the solder pad by 0.10 mm, not 0.40 mm (0.40 mm is how far it sticks into
  the gap); it joins along its full 0.5 mm side, so the connection is sound. The sense-trace resistances now use
  70 µm inner copper: SPA 25 mΩ, SNA 23 mΩ, bias-current error 1 mA (was 6 mA).
- **sim/loop_revc.py** had the 35 µm inner stack-up; it now reads tools/stackup.py. The rev C loop inductances in
  docs/simulation.md were not re-extracted.
- **Docs:** §11's neck widths, C40/C78 distances; thermal_layout.md (L1 size, shunt side, board loss); mechanical.md
  (C5 and C10 are top-side); firmware.md (low-bus values, AUX resistors, the 31.6 A clamp).

**Checked and not changed**

- RS-422 bias R83/R84 at ±12 V common mode: cannot occur; the encoder runs from this board's +5V_AUX and GND. The
  worst short (B to +5V_AUX) is 40 mW.
- Right angles: none of the 19 places is a bare 90° corner; 13 sit inside a pad or via, 3 are T or Y branches.
- SPI3 branches over the In4 GND / +5V boundary near (152.4–153.5, 83.3–85.9): real, but the branches feed only the
  AUX series resistors, so they carry at most about 7 mA (3.3 V / 470 Ω). Left as is.

## 13. Second independent review (GPT 6.3 Astra, 13 Dec 2026)

Four read-only reviews of commit c8ca438 (schematic and parts; power stage and grounding; placement, routing, vias
and pours; firmware). Every finding was checked against the files by a separate checker before anything changed; none
was wrong, many were rated lower. Owner's go-ahead for the must-fix and should-fix items: 13 Dec 2026. This section
lists the board and record changes; the firmware's are kept with the firmware, in its own repository.

**Board changes** (layout only; the two part values changed afterwards are under "Owner decisions" below)

| Item | Was | Now | Why |
|---|---|---|---|
| CANL at J1.4 (B.Cu) | track end overlapped the pad by 7 µm | runs to the pad centre (45° entry) | the only path from the CAN ESD diode D70 to CANL; a 7 µm joint can etch open (F1) |
| CPL at C43.2 (F.Cu) | 0.04 mm overlap at the pad's rounded corner | runs to the pad centre | an open joint leaves U4 with no charge pump (F2) |
| J2 courtyard, F.Cu and B.Cu | VBUS pour 0.2 mm from the GND fill | pour-only keep-outs hold the GND fill 0.62 mm off the VBUS pours | J2 is masked from the coating, so D5's 0.6 mm applies (F3a). The west end on B.Cu was missed until 22 Dec 2026 (§16, finding 3) |
| J10–J12, J5 (outer layers) | GND fill 0.20 mm from the phase-wire pads; PHC pour 0.43 mm from J5 | rule "60 V uncoated: phase pads and J5 (D5)" in rules.kicad_dru: 0.6 mm | the same, for the other masked parts (F3b, F3c) |
| C27.2 | — | GND via in the pad (152.9, 125.775) | the 0.6 mm rings around J11 / J12 cut C27's GND pad off the B.Cu fill |
| R31 | x 152.4 | x 152.45 | pad 1 touched a tab via by a 0.06 mm sliver |
| C3 | (139.45, 89.2), 2.25 mm from U1.6 | (139.35, 88.8), 1.84 mm | block 05 asks for 2 mm (F8) |
| corners over 45° | 9 exposed (CANL, PHA, VBUS, GND, +3V3 ×2, HSE_IN, HSE_OUT_X, GLA_G) | all 45° | owner's rule (F9) |
| UVLO12 | 0.7 mm of doubled track | one track | F10 |
| min_connection | 0 (not checked) | 0.15 mm, error | so a sliver joint like F1 / F2 fails DRC |

DRC after the changes: 0 unconnected, parity 0, 1 error (the known MECH1 / J3 courtyard overlap). The connections are
unchanged (120 nets, 170 parts); the only netlist differences are the values of R82 and C76.

**Record corrections** are in each block (dated 13 Dec 2026): block 01 (regulator heat from blocks 05 / 06: the board
now has no free-air continuous rating at 40 °C), 02 (VDRAIN ripple and copper drop in the VDS margin), 03 (connector
current as rms, ripple-cap onset, braking latency, the fitted bank), 04 (stack-up, the SOx filter), 05–08 (tolerances,
fitted capacitances, measured placements, CAN impedance), 00_requirements (modulation 90.8 %, the 80 A wording),
docs/thermal_layout.md.

**Owner decisions (13 Dec 2026)**

- **VDRAIN filter (block 02):** with block 03's corrected bus ripple the DRV8353's VDS trip margin at the 0.5 V code
  was −31 %; R82 × C76 must be ≤ 8.4 ns (it was 50 ns). R82 1 Ω → 1.8 Ω (Rohm ESR03EZPF1R80, same 0603), C76
  47 nF → 2.2 nF C0G 100 V (KEMET C1206C222J1GACTU, same 1206). Same footprints; no layout change.
- **60 V ripple cap (block 03):** the firmware follows the complete worst case: the cap falls below the 51 A clamp at a
  true 51.4 V bus (a 49.7 V reading, allowing for the divider's 3.13 % error) and is 12.5 A at a 60 V reading (the review's scaling gave 53.4 V and about 22 A). The board is derated at 60 V accordingly.
- **U7 pin 9:** a PHC via sits 0.425 mm from U7's unused pin 9 and cannot move without re-routing U4's fan-out. U7's
  west pad row (pins 8–10, unused outputs) stays coated; hardware/fab/README.md step 8 says so.

**Still open**

- **Heat path (O3):** zero free-air continuous rating at 40 °C (block 01) until one exists. It includes the tab-net
  copper lands on B.Cu under the FETs, which need C109–C111 and R30–R32 moved (deferred by the owner, 13 Dec 2026).
- **First-board measurements:** O8 (VDRAIN slew), O9 (SHx − VDRAIN), the CSA settling behind the 90.8 % duty cap (04).

## 14. Co-review, finding 3: low-side source copper (20 Dec 2026)

Owner's verdict: fix it (20 Dec 2026), then accept the result as it stands (20 Dec 2026, D15). Board file sha256
`c99b64d0…`; before the change `fd95124a…`. The "before" solve ran on `bc3b8999…`, which differs from `fd95124a…`
only by parts moved clear of the screw heads (effect on these paths ≤ 0.02 %). This section is the record of that board. The final board's
values are in §17, "Copper heat on this board".

**The rule (owner's numbers, 12 Dec 2026).** Repeated paths are compared by temperature rise at the end of the peak
hold. A group fails when the hottest rise is more than 1.3 times the coolest **and** the hottest is 10 K or more.
Below 10 K a ratio over 1.3 is reported, not failed. The 10 K floor is provisional. Phase B has no shunt, so its
source path is a few millimetres of ground copper and cannot be matched: the low-side source group passes when A and
C are both under 10 K.

**Test condition and inputs.**

- 45 A for 2 s from a uniform start, duty 0.9 on the path: P = 0.9 · I² · R100, with R100 = R20 · (1 + 0.00393 · 80)
  = 1.314 · R20 (block 01's copper values).
- Path: the FET's source pins 1–3 to pad 1 of its shunt. Copper 70 µm on all six layers (O5).
- Grid 0.1 mm for heat, 0.025 mm for R20. The via barrel joins each layer at the drill wall.
- ASSUMED: via wall 20 µm; FR4 0.30 W/mK; still air 12 W/m²K on both faces.
- Hand check, phase A after: 0.9 × 45² × 0.3616 mΩ = 0.659 W.

**Result** (A / B / C, before → after)

| Path group | Rise after 2 s at 45 A [K] | Hottest / coolest | Verdict |
|---|---|---|---|
| Low-side source | 19.39 / 2.33 / 12.60 → 9.86 / 2.26 / 8.88 | 8.31 → 4.36 | fail → pass (A and C under 10 K) |
| High side | 5.44 / 6.95 / 6.73 → 5.38 / 7.02 / 6.75 | 1.278 → 1.304 | reported, not failed (hottest 7.02 K) |
| Low-side drain | 3.53 / 1.79 / 3.47 → 3.51 / 1.79 / 3.46 | 1.98 → 1.96 | reported, not failed |

R20 of the source paths: A 0.3581 → 0.2608 mΩ, B 0.1077 → 0.1066 mΩ, C 0.2033 → 0.1628 mΩ. The current that gives
10 K: A 32.3 → 45.3 A, C 40.1 → 47.7 A. Dissipation still differs: A is 2.58 times B and 1.57 times C.

The high-side ratio moved over 1.3 because of this change (phase B runs 0.07 K hotter at the same resistance). On a
0.2 mm grid the same ratio is 1.211 → 1.242, so which side of 1.3 it sits on is within the mesh error.

**Margin of the source paths** (solved; one input changed per row)

| Case | Phase A [K] | Phase C [K] |
|---|---|---|
| Nominal, 0.1 mm grid | 9.86 | 8.88 |
| Nominal, 0.05 mm grid | 9.60 | 8.31 |
| Via wall 18 µm, 0.1 mm grid | 10.35 | 9.15 |
| Via wall 25 µm, 0.1 mm grid | 8.93 | 8.35 |
| FR4 0.25 W/mK, 0.1 mm grid | 10.54 | 9.51 |
| FR4 0.35 W/mK, 0.1 mm grid | 9.33 | 8.38 |

The rise still falls between the 0.1 and 0.05 mm grids, so it is not mesh-converged. Scaling the 0.05 mm result by
the solved ratios (CALC, not solved), phase A reaches 10 K at about an 18.3 µm wall or 0.27 W/mK. This is open item
O16.

**What changed on the board** (generator: `tools/make_pcb.py`, `tools/r_gate.py`)

| Item | Was | Now |
|---|---|---|
| LSA on F.Cu | east edge x 146.85 at RS1's pad, x 145.55 at the neck | stepped east to x 147.3 beside RS1's pad and to x 145.7 at the neck (y 116.9–117.7); west edge chamfered |
| LSA on In2, In3 | one rectangle each, x 143.4–145.5, y 116.9–121.85 (south of RS1's pad) | from y 114.8 (In2) and y 113.8 (In3), under RS1's pad, east to x 147.4; west to x 137.0 under Q2's drain tab to spread heat |
| LSA transfer vias | 6 at 0.6 / 0.3 mm, all south of the pad | 7: (144.25, 116.56), (145.75, 116.56), (143.7, 118.95), (143.79, 120.47) at 0.8 / 0.4 mm; (144.65, 117.9), (143.7, 121.95) at 0.6 / 0.3 mm; (147.04, 115.8) at 0.55 / 0.3 mm |
| LSC on F.Cu | east edge x 156.9, south edge y 121.35 | stepped east to x 157.35 beside RS3's pad; south edge y 121.55 |
| LSC on In2, In3 | In2 only, x 154.2–157.2 | In2 x 153.85–157.4; a new pour on In3, clear of the GLC, SPC and TEMP_FET lanes |
| LSC transfer vias | 4 at 0.6 / 0.3 mm | 4: (154.23, 116.56), (156.3, 116.56), (156.2, 118.17) at 0.8 / 0.4 mm; (156.2, 119.9) at 0.6 / 0.3 mm |
| GND | four ground vias at Q4's sources | a fifth, 0.45 / 0.2 mm at (146.50, 117.45): it gives phase B's return back the In2 / In3 ground that LSA now takes (LSB R20 −1.0 % with it, +3.8 % without) |
| GLA_G on B.Cu | R21.2 → (143.85, 116.45) → (142.9, 117.4) | R21.2 → (143.85, 114.93) → (143.5, 115.28) → (143.5, 116.8) → (142.9, 117.4): 0.35 mm further west, 0.2 mm clear of the LSA via at (144.25, 116.56) |

Checks on `c99b64d0…`: DRC with refill 0 unconnected, parity 0, 1 error (the known MECH1 / J3 courtyard overlap).
Copper diff against `fd95124a…` with LSA, LSC, GLA_G and GND in scope: nothing changed outside the scope, no
connection lost or gained. No free 90° corner.

**Tight gaps to check by hand** (all pass the rules): LSA via (147.04, 115.8) to C109 pad 2, 0.292 mm; LSA F.Cu step
to the VBUS_FB pour 0.268 mm and to PHB_F 0.250 mm; GLA_G track to R20 pad 2, 0.230 mm (0.2 mm required). A 35 mm²
ground patch on In2 north of RS1 is now joined only through its six GND vias.

**Not solved on this board:** duty 1, the lower air coefficient, two low inputs together, the ground return from the
shunts to J1, the C26 loop, and the high side on a grid finer than 0.1 mm. No hardware measurement.

**Record updated for this change (21 Dec 2026).** Every other number in the blocks is unchanged by the rebuild.

| Where | Was | Now |
|---|---|---|
| Block 01 §11, Q2 → RS1 copper at 20 °C (pins at one potential / fed evenly) | 0.299–0.328 mΩ | 0.261–0.287 mΩ |
| Block 01 §11, Q6 → RS3 | 0.182–0.218 mΩ | 0.163–0.203 mΩ |
| Block 01 §11, narrowest LSA neck (joins at / cut at) | 2.0 / 2.1 mm | 2.8 / 3.0 mm |
| Block 01 §11, narrowest LSC neck | 3.0 / 4.0 mm | 3.2 / 3.4 mm |
| Block 01 §11, narrowest ground neck, Q4's sources to the bus capacitors, one layer at a time | joins at 2.0 mm (re-measured on the old board: 1.8, all but one capacitor at 2.2) | joins at 1.5 mm, cut at 1.8 mm |
| Block 02, copper in the low-side VDS monitor's path (0.1 mm grid, fed evenly) | 0.343 mΩ, 9 % margin | 0.300 mΩ, 11 % margin |

The old block 01 values came from a solve that joined each via barrel over the whole via pad. With the barrel joined at
the drill wall, as now, the old board gives 0.358–0.388 mΩ on A and 0.203–0.242 mΩ on C, so the real improvement is
larger than the "was" column shows. docs/thermal_layout.md, the renders and `hardware/fab/` are regenerated from
`c99b64d0…`.

**Side effect on the ground plane (found 21 Dec 2026).** The clearance holes of the new LSA vias stand across In1 north
of Q4, on phase B's return to the bus capacitors. The widest open In1 path there went from over 2.4 mm to 1.2–1.5 mm, and
the In2 and In3 paths from 1.2–1.5 mm to under 1.0 mm. In DC the return is no worse (R20 −1.0 %, 2.26 K after 2 s at
45 A), because the layers share the current and a fifth ground via was added.

**Commutation loop, before and after (FastHenry at 100 MHz, 21 Dec 2026).** Boards `fd95124a…` and `c99b64d0…`, same
settings. The In2 and In3 ground fills are left out of the model, so it leans on In1, where the slot is.

| Phase | Grid | Before | After | Change |
|---|---|---|---|---|
| B | 0.50 mm | 2.475 nH | 2.471 nH | −0.2 % |
| B | 0.75 mm | 2.564 nH | 2.612 nH | +1.9 % |
| A | 0.75 mm | 3.972 nH | 3.714 nH | −6.5 % |
| C | 0.75 mm | 3.599 nH | 3.570 nH | −0.8 % |

The ground slot does not raise phase B's loop by more than the grid error. Use the change, not the absolute values: they
move by about 0.1 nH with the grid, and docs/simulation.md derives its figures with a correction not applied here.

**Not re-extracted for the new copper:** the gate-loop and common-source inductances of docs/simulation.md. The
double-pulse results were not rerun.

## 15. Co-review, finding 2 and the C26 tie (19 Dec 2026)

Owner's go-ahead for each: 19 Dec 2026.

**Ground copper held off the screws.** The GND fills on both outer layers came to 1.875 mm from each mounting-hole
centre, under the screw head and the standoff, so the housing touched board ground wherever a screw cut the solder
mask. Pour keep-outs on F.Cu and B.Cu now isolate it (solder mask is not counted as insulation):

| Feature | Keep-out radius | From |
|---|---|---|
| Mounting holes (134.5 / 165.5, 84.5 / 115.5) | 2.75 mm | standoff radius 2.4 + 0.35 mm, the most an M2.5 screw can shift in a 3.2 mm hole |
| Edge notches (130.55, 119.45), (176.56, 107.12), (142.88, 73.43) | 2.5 mm | head radius 2.25 + 0.25 |

The inner planes are not cut back. U8 pin 4 joins the bottom fill solid, because the keep-out takes its thermal spokes.

**Parts moved clear of the screws.** Target 3.25 mm from hole centre to pad copper: 2.75 mm as above + 0.5 mm margin.

| Part | From | To | Pad to hole centre |
|---|---|---|---|
| R24 | (162.25, 115.10) | (161.92, 115.25) | 2.930 → 3.262 mm |
| U8 | (168.20, 89.60) | (168.20, 89.96) | 2.895 → 3.255 mm |
| C64 | (166.15, 88.60) | (166.15, 88.98) | 2.903 → 3.279 mm |
| C74, C73, R83 | (167.75, 92.85), (167.75, 93.95), (169.10, 95.50) | (167.75, 93.20), (167.75, 94.20), (169.10, 95.70) | follow U8 |

U1 stays: its nearest pad copper is 2.800 mm from the hole at (134.5, 84.5), under solder mask, and its nearest bare
metal is at 3.18 mm. Moving it would take 14 more parts, L1 and J6 among them.

**C26 (phase B's 100 nF across the bridge).** Its VBUS pad overlapped the VBUS_B strip on B.Cu by only 0.17 mm. A
0.8 mm track now ties it to the strip and to C116's VBUS pad, C26.1 → (145.2, 108.975) → C116.1. The old 0.6 mm stub
from (161.0, 109.7) is gone.

DRC after these changes: 0 unconnected, parity 0, the one known MECH1 / J3 courtyard overlap.

## 16. Hardware re-review (21 Dec 2026)

Four independent reviewers read the schematic, the power layout, the fabrication and mechanical data, and the system
interfaces. Each finding is checked on the files, then decided by the owner one at a time.

**Finding 1: C9 slows the +16 V rail and pulls FB below its rating (D16, applied 21 Dec 2026).** C9 couples the ripple
network to U1's FB pin. Its 100 nF is TI's example value for a 6.98 kΩ / 1 kΩ divider; ours is 576 kΩ / 49.9 kΩ, so the
rail followed C9 × (R6 + R8) = 61 ms. Block 05's start-up model had no C9 and missed it.

| Averaged model, not measured | C9 = 100 nF | C9 = 2.2 nF |
|---|---|---|
| Rail reaches 9 V, the DRV8353's highest turn-on threshold | 45 ms | 1.0 ms |
| Rail reaches 15 V | 206 ms | 4.8 ms |
| Lowest FB, rail falling to 8.9 V in 1.6 ms (limit −0.3 V) | −2.50 V | +0.33 V |
| Lowest FB, rail falling to 0 V in 50 ms | −1.30 V | −0.03 V |

| Ref | Was | Now | DigiKey stock, 21 Dec 2026 |
|---|---|---|---|
| C9 | Murata GRM155R71H104KE14J, 100 nF 50 V X7R 0402 | Murata GRM155R71H222KA01D, 2.2 nF 50 V X7R 0402 | 813,031 |

Block 05's cycle-by-cycle start-up model now includes C9. The fitted design starts from a 60 V bus in every corner, in
3.4 ms worst and 3.7 ms typical to 95 % of the setpoint. The rejected 82 µH inductor no longer stalls in that model, but it
still breaks the forced-off-time rule, so L1 stays at 100 µH.

Board: C9's value and part number are the only changes. Every track, via and zone outline is identical to the 20 Dec
board; DRC gives 0 unconnected, parity 0 and the one known MECH1 / J3 overlap.

**Open for the firmware (finding 1):** it enables the DRV8353 about 1 ms after start and does not wait for this rail. A wait for the
rail, or a re-check of the driver's under-voltage flag, is recommended.

**Finding 2: J1/J2 pad numbers run opposite to Molex's circuit numbers. Closed, no board change (owner, 21 Dec 2026).**
The owner's requirement is that the board works with MAB's MD80 actuators and CANdle. It does by position:

| Seen from outside, latch up | Left | Middle | Right |
|---|---|---|---|
| Top row: MAB (wire) / our pad | CAN L (yellow) / 4 | GND (white) / 5 | VCC (pink) / 6 |
| Bottom row: MAB (wire) / our pad | CAN H (grey) / 1 | GND (brown) / 2 | VCC (green) / 3 |

- MD80: MAB's connector diagram (`motor_connectors.jpg`), all six positions match on J1 and J2.
- CANdle and CANdle HAT: MAB's product photo (`CANdle_joined.webp`) shows yellow, white and pink along the top and green
  under pink on both devices, the same places. Grey and brown are hidden in the photo.
- Holes: `tools/check_fit.py`, 36 holes, worst error 0.000 mm against MAB's MD80 V3.0 STEP.
- Voltage: MAB's hardware diagram gives 12-48 V for a chain through a CANdle. A chain shared with a CANdle or an MD80
  stays at or below 48 V, whatever this board can take.

Not measured against real MAB hardware.

**Finding 3: 0.20 mm between the VBUS and ground pours at J2 on B.Cu (D17, applied 22 Dec 2026).** J2 is masked from the
coating, so D5 asks for 0.6 mm there. The strip's west end reached past the keep-outs of §13. DRC could not see it: the
J1 / J2 rule covers their pads, not one pour against another.

| Measured on the saved fills inside J2's courtyard | Before | After |
|---|---|---|
| B.Cu, VBUS edge closer than 0.59 mm to ground | 4.28 mm | 0 |
| B.Cu, smallest gap | 0.203 mm | 0.620 mm |
| F.Cu, smallest gap | 0.620 mm | 0.620 mm |

The removed end carried no current: J2.3 starts at x 127.07, and no track, via or pad joins the strip west of it. No track,
via or part moved. DRC gives 0 unconnected, parity 0 and the one known MECH1 / J3 overlap.

**Finding 4: J1/J2 can carry more than 10 A rms (D18, adopted 22 Dec 2026, no board change).** Block 03 limited the DC input
to 8.4 A but left low power factor open. Running that case (`sim/connector_ripple.py`) shows that its worst figure, 0.495 A
of ripple per amp of motor current, holds only near unity power factor.

| Lead loop inductance | Largest ripple, A rms per A of phase amplitude, near unity power factor (0°) | Same, any power factor |
|---|---|---|
| 0.5 µH | 0.45 | 2.19 |
| 0.8 µH | 0.41 | 1.94 |
| 1.0 µH | 0.18 | 0.78 |
| 1.2 µH | 0.11 | 0.45 |
| 2.0 µH | 0.05 | 0.16 |

Least-damped values: calculated, not measured. Reactive current puts a component at the 50 kHz PWM frequency into the DC-link
current, and a lead near 0.8 µH resonates with the board's capacitors there. This is not only a field-weakening case: with
no weakening and 8.4 A DC, a 0.5 µH lead reaches about 20 A rms in the worst of the example motors.

The first version of the rule needed a 1.2 µH lead. The owner chose to allow short leads and limit the current instead.

1. **Firmware, every mode:** √(I_DC² + I_ripple²) ≤ 10 A, with

   I_ripple = k0 |i| + kv′ |v| |i| / VBUS + kq′ |v_d i_q − v_q i_d| / VBUS (amplitudes, A and V)

   | Lead setting (smallest loop inductance) | k0 | kv′ | kq′ | Largest connector current when held |
   |---|---|---|---|---|
   | 0.3 µH, default | 0 | 4.10 | 2.65 | 9.87 A |
   | 0.5 µH | 0 | 1.70 | 2.85 | 10.13 A |
   | 1.2 µH | 0.11 | 0 | 0.66 | 10.11 A |

   The firmware aims 1.5 % under 10 A at every setting, which covers the 10.13 and 10.11 A. `sim/connector_short_leads.py`: 50, 60 and
   38 kHz, 12 to 60 V buses, with the firmware's two-shunt duty shift. Cases above the estimate: 0 of 746,496, 2 of 590,976 and 56 of
   46,656. A first run gave kq′ = 2.50 for the two short settings; its lead grid was too coarse and missed a resonance at 0.64 µH, where the
   connector would have carried 10.75 A (found by the firmware check, confirmed here the same day). The 8.4 A DC limit stays.
2. **Firmware, current-loop bandwidth:** 2 kHz at most. At 5 kHz the firmware's simulation reaches 14.1 A in steady braking.
   Since 23 Dec 2026 the firmware stops at 1500 Hz, 500 Hz in the low-bus mode (O14).
3. **Wiring:** its own fused cable for each drive, and no power through another board's J2 (D31, §17, which replaced "chain only while the
   combined input current is 10 A rms or less"). No board can see the current of the boards behind it.

What the setting costs, motor current left at unity power factor (A amplitude; 45 A is no cut):

| Share of full voltage (M) | 0.3 µH | 0.5 µH | 1.2 µH |
|---|---|---|---|
| 0.1, near standstill | 45 | 45 | 45 |
| 0.3 | 15 | 29 | 37 |
| 0.5 | 9.2 | 18 | 22 |
| 0.9 | 5.1 | 9.8 | 12 |

At the 0.3 and 0.5 µH settings the same limit keeps the steady bus peak at 65.2 V or less, under the TVS's 66.7 V, and each
bus capacitor at 0.79 A rms or less against 1.45 A. The firmware's ripple cap stays in place for the 1.2 µH setting. A lead under 0.3 µH is not covered:
near 0.1 µH the lead resonates at twice the PWM frequency and carries up to 4.8 A per amp.

**Field weakening at the short settings.** At full voltage and zero power factor the rule leaves 2.8 A at 0.3 µH and 4.2 A at 0.5 µH, so
field weakening has little or no use there. The firmware's simulated test motor needs 7.9 A at 1.3 times base speed.

**Open:** a fuse that carries about 20 A for a few milliseconds (O15). Chained boards and the supply end were run later the same day: D31, §17.

**Finding 5: the VBUS lane on In3 ran 0.30 mm from a screw hole (D19, applied 22 Dec 2026).** The hole at (134.5, 84.5) is
unplated, 3.2 mm, and takes a metal M2.5 screw. The lane now runs at x 136.95 between y 81.2 and 88.5, with 45° jogs.

| Measured on the board, In3 | Before | After |
|---|---|---|
| Lane to the hole wall | 0.30 mm | 0.70 mm |
| Lane to the nearest other-net via on the jog, FB12 at (137.84, 87.50) | 0.92 mm | 0.52 mm |

One track became five. Every via, part and zone outline is unchanged. DRC gives 0 unconnected, parity 0 and the one known MECH1 / J3
overlap.

## 17. Review of 22 Dec 2026

Independent reviewers read the schematic, layout, calculations, fabrication data and firmware again. Every figure below is
calculated or measured on the board file. Nothing has been measured on hardware.

**The board after these changes** (the board of 22 Dec 2026; D36 changed it again, section 18 has the present one):
`hardware/better-md80.kicad_pcb`, sha256
51050e2f8d6bcfb8910f1fc5d8208d6985e11f73d8a86cec1ef6676874c69638, 179 footprints (176 before). DRC with refilled zones: 0
unconnected, parity 0, and only the known MECH1 / J3 courtyard overlap. ERC 0. "Before" is the board with D19 applied. A
second reviewer checked the changed board; D27's correction, D30 and the second position in D22 come from that check.

### Board

**D20. Inner copper too close to the screw holes and notches (finding 6).** The holes are unplated and take metal M2.5 screws
into the motor housing. A drill or router offset, or a screw thread that rubs the wall, could reach the copper and tie it to
the housing. The aim here is 0.6 mm, the same as for bare 60 V copper (D5).

| Smallest distance to the hole wall or notch edge | Before | After |
|---|---|---|
| Ground, four screw holes, In1 to In4 | 0.25 mm | 0.65 mm |
| Ground, three edge notches, In1 to In4 | 0.30 mm | 0.65 mm |
| (165.5, 84.5): CAN_TX / +5V / +5V_AUX / AUX_GPIO2 | 0.27 / 0.25 / 0.27 / 0.52 mm | 0.62 / 0.61 / 0.65 / 0.60 mm |
| (165.5, 115.5): PHC gate return / TEMP_MOTOR_C | 0.50 / 0.52 mm | 0.61 / 0.62 mm |
| (134.5, 84.5): CANH / VBUS | 0.60 / 0.70 mm | unchanged |

How: a pour-only ring of 2.25 mm radius around each centre on all four inner layers, and the tracks above re-routed. Check:
distances measured on the saved copper at all seven places, 0.60 mm or more everywhere.

**D21. 0.20 mm between phase C and ground at J5.** J5 is masked from the coating, so D5 asks for 0.6 mm. The DRC rule covered
J5's pads, not one pour against another.

| Smallest gap, phase C to ground | Before | After |
|---|---|---|
| F.Cu, inside J5's courtyard | 0.23 mm | 0.60 mm |
| F.Cu, up to 1 mm around it | 0.20 mm | 0.60 mm |
| B.Cu, inside J5's courtyard | 0.43 mm | 0.62 mm |

Only the ground fill was pulled back. The phase C copper is unchanged. On B.Cu gaps under 0.6 mm remain outside the
courtyard: 0.33 mm beside its north-west corner and 0.20 mm at x 163.4, 1.1 mm west of it. The board is coated there, so the
mask over J5 must not reach them.

**D22. Ground vias at RS3 and C111.** At RS3 a sense track takes the place of the fifth ground via that RS1 has, and C111's
ground pad had one via.

| | Before | After |
|---|---|---|
| RS3 pad 4: vias in front of the pad, edge to edge | two at 1.80 mm | two more, at (155.80, 107.60) and (154.95, 107.60), 1.20 and 1.28 mm |
| C111 pad 2 | one via, (159.75, 115.20) | two, the new one at (160.30, 115.20) |

The new C111 via first sat at (160.30, 115.10), 0.15 mm from Q5's drain pad under the FET's body. It is now 0.25 mm from the
pad and 0.20 mm from the VBUS pour. RS3's sense taps and tracks are unchanged.

**D23. R83 beside J4's solder pins.** J4 is soldered by hand from the side R83 is on. R83 moved from (169.10, 95.70) to
(168.40, 95.70), so its pads are 1.08 mm from J4 pins 6 and 7 instead of 0.38 mm. Same net, value and part.

**D24. Silkscreen.** JLCPCB asks for 1.0 mm text with 0.15 mm lines. References are now that size where a free spot exists;
the rest keep 0.8 / 0.12 mm. New marks on both sides: phase letters A, B, C at J10, J11, J12; a pin-1 triangle at J3 and J4;
and at J1 / J2 the function of each position, CAN, -, +, H and L. J1 and J2 have no pin-1 mark: their pad 1 (CANH) is Molex
circuit 3, so a cable crimped by number would put the bus voltage on CAN (§16, finding 2). Check: the marks against the pad
nets and `docs/mechanical.md`, and both sides looked at as images.

**D25. RON12 was not treated as a 60 V net.** R5 ties U1's RON pin to VBUS, and TI does not say where the pin sits while U1
is off. It lies in the uncoated buck area, so D5 asks for 0.6 mm. It is now in the net class HV_60V, so DRC checks it.

| RON12 to | Before | After |
|---|---|---|
| +5V via | 0.17 mm | via moved to (142.00, 77.60) |
| Ground fill | 0.20 mm | 0.60 mm |
| UVLO12 via | 0.22 mm | 0.83 mm, via at (138.95, 78.35) |
| UVLO12 track | 0.35 mm | 0.73 mm |

One exception stays: 0.45 mm to U1's own exposed pad, TI's land pattern.

**D26. U3's ground pin was 3.39 mm from its nearest via.** Block 06 said 1.05 mm; that was wrong for this board. U3 takes
0.37 W and loses its heat through that pin.

| U3 pin 2 | Before | After |
|---|---|---|
| Nearest ground vias, centre to centre | 3.39 mm | 1.75 and 1.83 mm |
| Track | 0.3 mm | 0.8 mm east, 0.5 mm south |
| Pad in the ground pour | thermal spokes | solid |

A via west of the pin would have been 0.15 mm from R8's switch-node pad. Block 06's temperature figure is unchanged, because
it takes no credit for the copper.

**D27. The FET footprint was for another package.** Q1–Q6 (ISC022N10NM6) come in PG-TSON-8. KiCad's TDSON-8-1 footprint put
solderable land under less than half of the source lead. The new footprint `Infineon_PG-TSON-8` follows the land pattern in
Infineon's ISC007N06NM6 datasheet, rev 2.2 p. 12. That part has the same outline, dimension for dimension, as the
ISC022N10NM6 (rev 2.1 p. 10), whose own datasheet gives no land pattern.

| Q1–Q6 | Before | After |
|---|---|---|
| Source lead with solderable land under it | 43 % of 1.67 mm² | 100 % |
| Source solder paste | 1.27 mm² | 1.58 mm² |
| Drain to source, copper gap | 1.25 mm | 1.025 mm |
| Gate to source, copper gap | 0.77 mm | 0.73 mm |

Limit for the drain gap: 0.13 mm coated, 0.6 mm uncoated (IPC-2221B, 51–100 V). Infineon draws 1.10 mm; our drain pad starts
0.075 mm nearer. The drain pad and its vias are unchanged. The driver's SHB track now ends on the phase via at (151.60,
117.36), as SHA and SHC do, because its old via would have been under Q3's new pad. The first version had two of the mask
dimensions swapped (0.45 for 0.55 mm); the second reviewer found it and it is corrected.

**D28. C48's ground pad.** A small part with one end solid in a pour and the other on a thin track can stand up in reflow.
C48 pad 2 is now on thermal spokes. The same change fails DRC on R12 pad 2 and C75 pad 2 (one spoke only), so those two stay
solid and are on the inspection list (`hardware/fab/README.md` step 4).

**D29. Three inputs floated while the MCU was in reset or unprogrammed.** New parts, each 100 kΩ 1 % 0402, Panasonic
ERJ-2RKF1003X, already on the BOM:

| Ref | From, to | Why |
|---|---|---|
| R86 | RS422_TX to +3V3 | U8 (MAX3490) has no driver enable. High is the idle state |
| R87 | SPI3_SCK to GND | U7 (AS5147P) clock. Low suits SPI mode 1 |
| R88 | SPI3_MOSI to GND | U7 data in |

No other part moved. Check: ERC 0 and the independent pin table, 204 pins, 0 mismatches.

**D30. A DRC exception hid a small gap.** The rule "HV at fine-pitch fan-out" gave every pad of Q1–Q6 0.15 mm, so DRC did not
report D22's first via position. The exception now covers only tracks and vias inside U4's fan-out area. FET pads keep the
class's 0.20 mm. The GHC via at (162.60, 113.60), 0.17 mm from Q5's drain pad, moved to (162.64, 113.60), 0.21 mm. Check: the
earlier board fails the new rule in three places, all at Q5's drain pad; this board passes.

### Copper heat on this board

**D34. D15 carried over.** Same rule, load and inputs as §14: 45 A for 2 s, duty 0.9, P = 0.9 · I² · R100, 0.1 mm grid, via wall
20 µm and FR4 0.30 W/mK (both ASSUMED), 70 µm copper. "20 Dec" is the board the owner accepted.

| Path (A / B / C) | R100, 20 Dec → final [mΩ] | Rise, 20 Dec → final [K] | Hottest / coolest | Verdict |
|---|---|---|---|---|
| Low-side source | 0.3616 / 0.1402 / 0.2309 → 0.3705 / 0.1366 / 0.2278 | 9.86 / 2.26 / 8.88 → **9.99** / 2.17 / 8.69 | 4.36 → 4.62 | pass, A at the 10 K floor |
| High side | 0.3547 / 0.3301 / 0.3738 → 0.3632 / 0.3510 / 0.3819 | 5.38 / 7.02 / 6.75 → 5.67 / 8.01 / 7.11 | 1.304 → 1.413 | over 1.3 but under 10 K: reported, not failed |
| Low-side drain | 0.1752 / 0.0784 / 0.1712 → 0.1757 / 0.0784 / 0.1712 | 3.51 / 1.79 / 3.46 → 3.54 / 1.80 / 3.47 | 1.96 → 1.97 | reported, not failed |

Hand check, phase A source: 0.9 × 45² × 0.3705 mΩ = 0.675 W. The current that gives 10 K is now 45.0 A on A (was 45.3) and 48.3 A
on C (was 47.7).

What raised phase A and the high side: on the new FET lands (D27) the current starts further from the shunt or the motor pad. Phase B's
high side also lost the via at
(151.0, 116.2), which stood under Q3's new land: its rise went up 8.9 % from the copper and 4.8 % from the lands.

| Margin of the source paths, one input changed per row | A, 20 Dec → final [K] | C, 20 Dec → final [K] |
|---|---|---|
| Nominal, 0.1 mm grid | 9.86 → 9.99 | 8.88 → 8.69 |
| Nominal, 0.05 mm grid | 9.60 → 9.62 | 8.31 → 8.28 |
| Via wall 18 µm, 0.1 mm grid | 10.35 → **10.49** | 9.15 → 8.95 |
| Via wall 18 µm, 0.05 mm grid | not solved → **10.11** | not solved |
| FR4 0.25 W/mK, 0.1 mm grid | 10.54 → **10.69** | 9.51 → 9.31 |
| Both, 0.1 mm grid | not solved → **11.21** | not solved → 9.59 |

D15 accepted phase A on 20 Dec knowing the 10.35 and 10.54 K. The final board is 0.13 to 0.15 K higher in the same three cases. At 18 µm
or 0.25 W/mK phase A fails the rule, as it did then. The design side carries D15 over on that basis.
The owner has not seen the new values: **open for the owner**. O16 stays open.

**Driver return.** Drop between the high-side FET's source pads and U4's SHx pin, high side on, 45 A, copper at 100 °C, 0.05 mm
grid: 5.93 / 7.69 / 5.49 mV on A / B / C. That is 0.100 / 0.130 / 0.093 mΩ at 20 °C. It adds to the VDS that the driver reads. Block 02
used 0.093 / 0.099 / 0.088 mΩ from an older board.

### System and firmware

**D31. What must stand at the supply end of the lead.** D18's rule was worked out with a battery, a bench supply and a 282 µF
distribution board at the far end. With a small capacitance there, such as a second board's bank, that capacitance and this
board's bank resonate with the lead at 1/(2π√(LC)). Two 13.7 µF banks in series (6.85 µF) and 0.37 µH give 100 kHz, twice the
PWM frequency.

Specification: at most 10 A rms in the connector (R1). Inputs: the firmware's own limit (9.85 A aim, 8.4 A DC, 45 A, block
03's bus-ripple cap), leads of 0.3 to 2.0 µH, buses of 22 to 60 V. `sim/connector_supply_end.py`, least damping:

| Supply end | 0.3 µH setting | 0.5 µH | 1.2 µH |
|---|---|---|---|
| Own lead, battery / bench supply / 282 µF board, 0 to 6 other boards | 6.38 / 9.41 / 7.04 A | 9.52 / 9.70 / 9.63 A | **11.05** / 9.78 / 8.94 A |
| Battery and one capacitor of 10 to 68 µF | **32.2 A** | **26.8 A** | **20.4 A** |
| Battery and one capacitor of 100 µF or more | 8.49 A | 9.83 A | 9.17 A |
| Fed through another board's J2 (short grid) | **33.3 A** | **14.6 A** | **15.7 A** |

The 11.05 A is one of 4 cases over 10 A in 3360: a bare 3 µH battery with exactly one other board on a 0.3 µH lead, at top
speed. It is 9.61 A with nominal damping.

The rule:

1. Each board has its own lead to the supply, with its own fuse (D14).
2. The supply end is a battery, or has 150 µF or more of low-impedance capacitance. 100 µF is the calculated need; 150 µF
   less 20 % is 120 µF, and the rest covers bias, temperature and age. Never a small ceramic or film capacitor alone.
3. The 1.2 µH setting needs that capacitance whenever more than one board shares the supply.
4. No board gets its power through another board's J2. CAN may go on through J2.

Limits: ideal switches, sinusoidal phase current, equal banks, one board switching at a time. Several boards switching at
once on one supply were not run.

**D32. The 2 s peak current had no board-temperature term.** Block 01's 45.0 A (48 V) and 42.4 A (60 V) hold for a board that
starts at 40 °C. Specification: junction at or under 150 °C after 2 s. The firmware multiplies the peak by

clamp(1 − 0.0072 × (TH1 − 40 °C), 0, 1)

Block 01 needs at most 0.00719 per K up to 95 °C. From an 80 °C board at 48 V the scale is 0.712, so 32.0 A, ending at 146
°C. Without it 45 A ends at 200 °C. Not tested on a board.

**D33. Requirement R9, loss of control.** No requirement said what the bridge does when the processor stops or the host goes
silent. New text: "On a processor fault, halt, reset or clock loss the bridge turns off at once. On a lost command, or when a
watchdog in the control loop acts, it goes to its documented safe output within the set timeout." The firmware meets it on
paper at its default settings; the comparison is in 00_requirements R9. Open for the owner: the host can set the command
timeout to 0, which switches it off.

**D35. A joint that holds still gets hotter than TH1 shows.** docs/thermal_layout.md said the board is close to one temperature over
minutes, so TH1 protects a continuous overload. That is true without a heat sink (within 4 K). With one, the heat leaves
under each FET and TH1 sits in a cooler spot.

| 3.75 K/W heat sink, 40 °C air, 48 and 60 V | Hottest junction | TH1 |
|---|---|---|
| Turning, 20 A rms (28.3 A amplitude) | 132–142 °C | 97–104 °C |
| Holding 28.3 A, phase A, B or C | **178–209 °C** | 89–112 °C |
| Holding 17.0 A = 0.60 × 28.3 A | 136 °C at most | 71–84 °C |

Specification: junction at or under 150 °C. For the same junction temperature the holding current is 0.63 to 0.68 of the turning one, so
the rule is 0.60. Inputs: block 01's P1 losses scaled with the current, R_thJC 0.59 K/W, still air 12 W/m²K, FR4 0.30 W/mK and via
wall 20 µm (ASSUMED); grids 0.4 and 0.3 mm, ratios also at 0.2 mm; the board just before D22 and D27, whose drain tabs are the same.
Checks: block 01's section "TH1", and `docs/bringup.md` step 36 on the first board with a heat sink. The firmware
now estimates the heat of each leg. It limits a held or slow motor to 0.60 of the setting and lowers the 2 s peak after a load. It never goes
under its 2.5 A default. This has run in simulation only, not on a board: step 36 is the check that confirms it.

### Corrections to the record, no change to the board

- **Current-sense gain (O11).** The board copper between the shunt taps was missing from block 04's error budget. Solved: 0.4967 mΩ at RS1
  (−0.66 %) and 0.5010 mΩ at RS3 (+0.20 %), which the gain calibration removes. With the copper 80 K warmer they read 1.07 % and
  1.26 % more. Most of that is the shunt's own terminals, which Bourns' ±100 ppm/K already includes. The part outside the shunt
  is −0.05 % and +0.14 % over 75 K, and only that is added.

  | Gain error, worst-case sum | Before | Now | Limit (O11) |
  |---|---|---|---|
  | Zero- and gain-calibrated | 1.87 % | 2.01 % (3.05 % if the terminals count twice) | 2.0 % with 1.7 A |
  | Zero-calibrated only | 6.45 % | 7.16 % | 6.5 % with 1.7 A |

  At 51 A that is 2.67 A of 2.72 A allowed when calibrated, still met with nothing to spare, and 5.29 A of 5.02 A without the gain
  calibration, **not met on paper**. 7.5 % would cover it: open for the owner. The firmware trip stays 65 A.
- **VDS trip margin (block 02).** With the final board's driver return, low-side copper (0.317 mΩ, was 0.300) and the wider current error:
  0.434 V needed against 0.450 V, margin 3.6 % (was 4.8); low bus 2.8 % (was 3.6). The codes stay.

- **Current sample settling (O18).** Block 04 counted 100 ns for the driver's dead time; block 02 gives 304 ns typical and
  614 ns worst. The amplifier output settles 1722 / 2032 ns after the timer edge, against the trigger at 1668 ns and the end
  of sampling at 2043 ns. The trigger stays as it is until it is measured near the duty cap.
- **Via plating (O16).** JLCPCB publishes 18 µm average hole plating and no minimum; the heat solve assumed 20 µm. At 18 µm
  phase A is at 10.49 K (10.11 K on the 0.05 mm grid), over the provisional 10 K floor (D34).
- **Encoder magnet.** MAB publishes 6 × 2.5 mm, diametric, 1.2 ± 0.2 mm from the encoder. Block 08 now uses it: 42 to 67 mT
  over gap and temperature with N35H, inside the sensor's 35 to 70 mT. The magnet's grade is ASSUMED.
- **Assembly order (`hardware/fab/README.md`).** Bottom side first: L1 weighs 69 g per square inch of pad and would hang
  upside down if the top went first. Then test bare at 30 V or less, solder the phase wires, coat both sides over the joints,
  inspect under UV, and only then go to 36, 48 and 60 V. The steps are in `docs/bringup.md`.
- **Programming cable.** J6 pin 1 only senses +3V3. A probe that feeds 3.3 V pushes current back through U3.

### Open after this review

- For the owner: D34 (phase A's copper at the 10 K floor), the O11 figure without gain calibration, and a view on D20 to D35.
- On the bench: the firmware's limit for holding still (D35), bring-up step 36.
- O15 (fuse), O16 (fab data), O18 (bench).

`hardware/fab/` was exported again from this board on 22 Dec 2026.

## 18. Capacitor across the half-bridge, phases A and C (24 Dec 2026)

**Why.** At high-side turn-off the driver's phase pin (SHx, U4) is pulled under ground by the inductance between the low-side
source and ground, which includes the shunt. Simulated at 45 A and 150 / 300 mA, the gate currents until D37: −12.0 V with the fitted FET's model and
−17.3 V with a pessimistic FET, on phases A and C. TI's limit is −10 V for 200 ns (SLVSFV1B p. 6). Phase B has no shunt and is not
changed. Nothing here is measured.

### Specification, written before the change

Tags: DATASHEET, CALC, SIM (simulated), ASSUMED. L and C are those of the simulation study of 24 Dec 2026.

| Item | Requirement | Source, equation | Number |
|---|---|---|---|
| Position in the circuit | From the high-side drain to the low-side source **before** the shunt, so the fast current does not cross the shunt | SIM | 46 % (A) and 47 % (C) of the current step goes through the new branch at the first instant |
| Capacitance | At least 0.06 µF left at 60 V: from 0.06 to 2 µF the lowest SHx moves by 0.2 V only | SIM | 220 nF ± 10 %, X7R |
| Capacitance at 60 V | as above | ASSUMED 0.12 µF. Murata shows this part's bias curve only after a licence agreement, which was not accepted, so it is **not verified**. Lower bound: the 60.4 % loss of Murata's 100 nF 0603 100 V part, already in block 03 (DATASHEET, other part): 0.22 × 0.396 | 0.087 µF; with −10 % tolerance and −15 % for X7R over −55 to 125 °C (DATASHEET): 0.067 µF |
| Voltage rating | The highest bus voltage, 60 V; the same class as every other bus capacitor | DATASHEET 100 V, proof 250 V for 1–5 s | 60 % used. At the TVS clamp, 104.3 V hot, it is 4.3 V over, like the other bus capacitors (block 03, D12) |
| Damping resistor | The ringing with the bank through the shunt must be under 1 % of 45 A before the amplifier has settled (1.0 µs, TI) | CALC. Branch loop L = 4.32 nH (A), 3.28 nH (C); √(L/C) = 0.190 and 0.165 Ω. R = 0.047 + 0.017 Ω of loop resistance (ASSUMED). Decay time 2L/R; from 21 A to 0.45 A takes 3.8 decay times | 47 mΩ is a quarter of √(L/C): Q = 3.0 (A), 2.6 (C), so it still rings, at 7 to 8 MHz. Decay time 135 / 102 ns, under 1 % after 0.52 / 0.39 µs. Without the resistor: 508 / 386 ns, 1.9 / 1.5 µs, too long |
| | More resistance costs SHx | SIM | 47 mΩ costs 0.1 to 0.4 V |
| Pulse in the resistor | Survive one pulse per switching edge, 100 000 per second | CALC. E = ½ · L · (k · I)², k = 0.46 / 0.47, all of it counted in the resistor | 0.93 / 0.73 µJ and 21 A peak at 45 A. The resistor sees 1.0 V |
| | Element heating by one pulse, with no heat leaving it | CALC, ASSUMED element 1.0 × 0.76 × 0.028 mm, 3.7 MJ/m³K: 79 µJ/K | 0.01 K. Vishay gives pulse limits only in an online tool: **not checked there** |
| Average power, resistor | Under the rating at 110 °C board temperature | CALC. P = E · 2 · 50 kHz; at 20 A rms the mean square current is 400 A² | 0.093 / 0.073 W at 45 A held; 0.018 / 0.014 W at 20 A rms |
| | | DATASHEET 0.4 W at 70 °C, straight to zero at 170 °C: 0.4 × 60/100 | 0.24 W allowed, 2.6 times the 45 A value |
| DC input current through the shunt | Small against the 1.7 A offset of O11 | CALC. A capacitor passes no DC. While all low sides are on (when the current is sampled) the supply charges the bank, and the new part takes its share: I = I_DC · C/C_bank, with 8.4 A (firmware limit) | 0.12/20.4 = 0.59 % at 48 V: 0.05 A. 0.12/15.6 = 0.77 % at 60 V: 0.065 A. 4 % of the 1.7 A |
| 100 kHz ripple through the shunt | as above | CALC. The same share of the bank's ripple current. At 45 A drawn from the bank | 0.27 A at 48 V, 0.35 A at 60 V, but only while a high side is on, when nothing is sampled |
| Effect on phase B's reading | i_B = −(i_A + i_C) | CALC. Both shunts err the same way | twice the figure above: 0.10 / 0.13 A |
| Clearance, VBUS to any other net | Coated power stage, outer layers: 0.13 mm (IPC-2221B B4, 51–100 V); project class HV_60V 0.20 mm. The 0.60 mm of D5 is for the uncoated buck and input area, which this is not | docs/thermal_layout.md, rules.kicad_dru | 0.20 mm or more |
| Clearance, DMPA / DMPC | The node sits within a volt or two of the low-side source, not at 60 V | CALC: 21 A × 0.047 Ω = 1.0 V | class Default 0.15 mm; 0.20 mm drawn |
| Copper width of the loop | Wide for inductance, not for heat: 1.2 A rms | CALC √(P/R); IPC-2152: 1.5 A, 10 K, 2 oz outer needs 0.34 mm | 1.0 mm or more everywhere |
| Loop | As short as the parts allow. Series inductance of the resistor counts | DATASHEET: 0.5 to 5 nH for the whole WSLP series; the 0603's own figure is not given | see the result below |
| Height | At most 2.3 mm under the board (R6) | DATASHEET | capacitor 1.0 mm, resistor 0.53 mm |
| Drain vias, FET lands, Kelvin tracks, LSA / LSC pours on F.Cu, In2, In3 | Unchanged. D15 and D34 must not get worse | copper heat solve, neck check | see the result below |

**Parts.** C25, C33: Murata GRM21AR72A224KAC5L, 220 nF 100 V X7R ±10 % 0805, 2.0 × 1.25 × 1.0 mm (maker's sheet of 30 Jun 2026, read
24 Dec). R34, R36: Vishay WSLP0603R0470FEA, 47 mΩ ±1 % 0603, metal strip (Vishay 30122, revision of 23 Nov 2026, read 24 Dec). Metal strip rather
than thick film because the whole element takes the pulse. New nets DMPA, DMPC.

Distributors list both parts (read in search results on 24 Dec 2026, not on the shop pages: Arrow about 18 900 of the capacitor, Mouser about 5 095 of
the resistor). Read the stock again on the order day.

The capacitor alone does not meet −10 V at 300 mA. That is why D37 lowers the gate current; it has its own part at the end of this section.


### What changed on the board

**The board after this change:** `hardware/better-md80.kicad_pcb`, sha256
dd4a6b4c9fd6c3d6e0c6d166d7ed24f9bf87a2e32785d79d3f899d5a625723d6, 183 footprints (179 before).

| Ref | Before | After |
|---|---|---|
| C25, R34 (phase A, bottom) | (new) | (140.50, 115.20) and (141.50, 117.76): Q1's drain vias, C25, DMPA, R34, the LSA vias |
| C33, R36 (phase C, bottom) | (new) | (157.47, 114.40) and (155.35, 116.175): Q5's drain vias, C33, DMPC, R36, the LSC vias |
| C111 | (158.5, 113.6) | (160.2, 113.6), still beside R24 without touching its courtyard. **It stays**, so the bank and its ripple current (block 03) do not change |
| C111's two ground vias (D22) | (159.75, 115.20), (160.30, 115.20) | (159.05, 115.20), (158.58, 115.20), same size, 0.25 mm to Q5's drain pad, on the other side of C111's pad |
| Copper on B.Cu | ground fill | six new areas: VBUS, DMPA, LSA at phase A; VBUS, DMPC, LSC at phase C |
| PHC on F.Cu, corner at (157.6–158.0, 116.95–117.35) | cut out square | filled at 45 degrees. The moved vias nick this area's top edge and took its neck from 2.6 to 2.4 mm; with the corner it is 3.0 mm |

No other part, track, via or zone outline differs, and no rule changed. The places of the simulation's trial were not used: there C25's pad lay on two
drain vias, R36's pad on an LSC via, an extra LSA via on Q2's pad, and C111 had to go.

### Checks on the changed board

| Check | Before | After |
|---|---|---|
| Loop of the bridge, capacitor branch closed (CALC, field solution) | 3.00 nH (A), 2.57 nH (C) | 2.01 / 1.95 nH (trial 2.06 / 2.00) |
| SHx to ground, same solution | 2.31 / 1.96 nH | 1.29 / 1.37 nH |
| Part of the current step that still crosses the shunt | 100 % | 50 / 55 % |
| Lowest SHx, 45 A, **100 mA** (D37), fitted / pessimistic FET (SIM, 51 V bus, worst of −40 and 150 °C and of loop +0 and +30 %) | – | −5.3 / −7.9 V |
| Same, 65 A | – | −6.2 / −9.1 V |
| Same, 45 A, **300 mA** (the setting until D37) | −12.0 / −17.3 V (loop +0 % only) | −11.3 / −16.4 V: **still over the limit, so D36 needs D37** |
| Branch inductance, √(L/C), pulse at 45 A | 4.32 / 3.28 nH, 0.93 / 0.73 µJ (trial) | 4.06 / 3.01 nH, 0.184 / 0.158 Ω, 1.03 / 0.61 µJ, 22.6 / 20.2 A; 0.10 / 0.06 W at 45 A, still under 0.24 W |
| Path, drain via to source via along the parts | – | about 8.8 mm (A), 7.9 mm (C); narrowest copper 1.0 mm (A, at DMPA), 1.2 mm (C) |
| Necks: PHA, PHB, PHC, LSA, LSC, VBUS from J2 | 3.8, 1.5, 2.6, 2.5, 3.0, 4.0 mm | 3.8, 1.5, **3.0**, 2.5, 3.0, 4.0 mm |
| Copper rise at 45 A, 2 s: LSA, LSC (block 01's solve, 0.1 mm grid) | 9.99, 8.69 K | **9.83, 8.56 K** |
| Same, 0.05 mm grid | 9.62, 8.28 K | 9.46, 8.17 K |
| Same, high side A, B, C | 5.67, 8.01, 7.11 K | 5.69, 8.04, 7.07 K |
| Same, low-side drain A, B, C | 3.54, 1.80, 3.47 K | 3.55, 1.80, 3.48 K |
| ERC / DRC on the saved and on the refilled board / unconnected / parity | 0 / 1 known / 0 / 0 | 0 / 1 known (MECH1 and J3) / 0 / 0 |

The low-side source copper is a little cooler because the new LSA and LSC areas carry part of the current. Four of the other six paths rise by 0.01 to
0.03 K; about 34 mm² of ground copper on the bottom, which spread heat, made room for the new parts. With an 18 µm via wall LSA is at 10.34 K
(was 10.49), still over the provisional 10 K floor: D34 stays open. The solve ran on the same copper as the final board, before a last rebuild that changed
two part notes (board hash 62b73585; compared item by item, identical).

The Kelvin tracks SPx and SNx are the same, track for track. The new current enters LSA and LSC at the vias south of the shunt pad; the taps are on the
pad's other edge.

With every uncertainty of the model stacked (+0.3 nH at the source and in the capacitors, gate current +30 %, loop +30 %), 65 A and 100 mA still
give −8.6 / −11.4 V on phase A (trial layout, not rerun): the pessimistic FET is then over the limit.

Not measured. The capacitance at 60 V, the loop resistance and the resistor's pulse limit are ASSUMED or not verified, as marked above. The first
SHx minimum hardly depends on the capacitance.

The 45 A of these checks was the 2 s peak before D37. With 34.8 A the copper heats by (34.8 / 45)² = 0.60 of it: 5.9 K on LSA instead of 9.83 K, and 6.7 K
instead of 11.21 K with both unfavourable inputs of O16 (CALC). Both are under the 10 K floor. D34 is still the owner's to close.

`hardware/fab/` was exported again from this board on 24 Dec 2026.

### D37: gate currents 100 / 100 mA, final for the first build

**Why.** The FETs are switched by a current that the driver pushes into the gate. Less current makes the edges slower, and slower edges make smaller voltage
spikes at the driver's pins. Lowest SHx at 45 A, worst of the simulated temperatures and of loop +0 and +30 %, fitted / pessimistic FET (SIM, trial layout):
300 mA −11.4 / −16.5 V; 200 mA −8.6 / −12.8 V; **100 mA −5.4 / −7.9 V**. The limit is −10 V for 200 ns.

**What it changes.** All values are calculated (blocks 01, 02 and 04), nothing is measured. "Before" is 150 / 300 mA.

| Quantity | Before | Now | Source |
|---|---|---|---|
| Switching loss of a hot FET at 20 A rms, 48 / 60 V | 1.44 / 1.73 W | 2.43 / 2.88 W | block 01 |
| Loss of the whole board at 20 A rms, 48 / 60 V | 18.6 / 20.6 W | 24.8 / 27.8 W | block 01 |
| Peak phase current for 2 s from a board at 40 °C, 48 / 60 V | 45.0 / 42.4 A | **34.8 / 31.8 A** | block 01, duty 0.9 |
| The same from a warmer board: factor per K of TH1 above 40 °C | 0.0072 | 0.0075 | block 01 |
| Firmware current clamp / over-current trip | 51 / 65 A | **37 / 49 A** | block 04 |
| The same on a low bus (under 23 V) | trip 42 A | **22.9 / 32 A** | blocks 02, 04 |
| Holding still, share of the continuous setting | 0.60 | **0.50** (14.1 A at the 20 A rms setting) | block 01 |
| Heat sink for 20 A rms at 60 V | 3.75 K/W | **2.0 K/W** | block 01, heat solve of the real copper |
| Top of the firmware's continuous setting (0xE016), amplitude | 45.0 A | **28.3 A** (20 A rms). Held: 14.1 A at most, junction 135 °C at most with 2.0 K/W. More needs a better sink and a new calculation | 00_requirements, block 01 |
| Continuous current with the old 3.75 K/W, 48 / 60 V | 20.5 / 18.5 A rms | **15.5 / 13.6 A rms** | the same |
| Hottest junction at 20 A rms with 3 K/W, 48 V, 40 °C air | 123 °C | **153 °C** | the same |
| Effective dead time | 304–614 ns | 712–1242 ns | block 02 |
| ADC trigger after the low-side window opens / shortest window | 1668 / 1843 ns | 2625 / 2800 ns | block 04 |
| Duty cap of phases A and C at 50 kHz / low bus, 38 kHz | 90.8 / 93.0 % | **86.0 / 89.4 %** | block 04 |
| TDRIVE (longest time the driver gives a gate to charge) | 2000 ns | 2000 ns: full charge takes 763 ns typical, 1093 ns with the largest charge, 1561 ns with that and 30 % less current | block 02 |

- *The junction:* the first version of this paragraph said 85 °C before and 103 °C now at 3 K/W. That came from the simple model, which takes the whole power
  stage as one temperature. The heat solve of the real copper gives 123 and 153 °C. Use those.
- *The 2 s peak is now below the MD80 60V's 40 A for 2 s,* if both are peak values (amplitudes). MAB does not say which its figure is. The MD80 v3.0 for
  48 V is rated 80 A for 2 s.
- *Two rules set the 2 s peak:* junction at most 150 °C at the nominal gate current (36.0 / 33.1 A), and at most 175 °C if the gate current is 30 % low
  (34.8 / 31.8 A). The second one decides. TI gives the gate current as a typical value only, without a tolerance, so the 30 % are ASSUMED. If the measured
  one is less than 24 % low, the peak may go up to 36.0 / 33.1 A (`docs/bringup.md` step 34, item 6).
- The dead time costs 1.71 to 2.98 V of phase voltage at 48 V. The firmware does not make that up in its test modes; the current loop does it by itself.

**Alternatives, rejected**

| Setting (on / off) | 2 s peak at 48 / 60 V | Why not |
|---|---|---|
| 150 / 300 mA (before) | 45.0 / 42.4 A | SHx −11.3 / −16.4 V at 45 A also with D36, limit −10 V |
| 150 / 100 mA | 37.8 / 34.9 A | SPx at the high side's turn-on: −4.7 to −7.8 V at 49 A (SIM), limit −5 V for 200 ns |
| 100 / 200 mA | 39.3 / 36.4 A | SHx −11.7 V already at 37 A (SIM, worst case), limit −10 V |
| 100 / 100 mA at 40 kHz instead of 50 | 41.9 / 39.0 A | the ripple current at twice the PWM frequency meets the resonance of the supply lead with the bus capacitors (block 03) |

**Open. All of it is simulated and has to be measured** (`docs/bringup.md` step 34, item 6):

- **SPx at the high side's turn-on.** SPx is the driver's pin at the shunt. When the diode of the low side lets go, the current changes fast and the shunt's
  inductance pulls the pin down. Estimate at 100 mA and 49 A: −2.7 to −4.6 V, and −6.5 V if the real gate current is 30 % higher. Limit: −5 V for 200 ns.
- **The gate that is off** gets a bump when the other FET turns on: up to 1.68 V on the low side at 150 °C and 49 A (SIM). A hot FET can begin to conduct from
  1.52 V. Block 02's own calculation gives 0.53 V.
- **GHx against SHx** goes to −0.6 to −1.1 V (SIM). TI allows −0.3 V and names no higher value for a short time.
- **A short circuit stays outside the ratings.** Ended at 100 mA, 278 to 488 A give SHx −15.5 to −23.7 V and SPx −6.0 to −8.7 V, once per event (SIM). A board
  that has had one is suspect: check the driver before using it again.
- Not verified: the capacitor's value at 60 V, the resistor's pulse limit, and the tolerance of the gate current.
