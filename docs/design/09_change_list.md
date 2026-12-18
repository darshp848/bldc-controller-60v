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

- **Pre-charge / inrush limiting at 60 V** (O7): blocks 02 and 03 both require it. Peak ≤ 64 V and ≤ 2 V/µs at each
  board: a ramp of at least 200 µs, or at least 2.0 Ω in series per board (see §10, item 1). Without it, a 2 m hot
  plug at 60 V reaches 98–133 V depending on loop resistance. **Provided by the PDS (D7).**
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
- **Current loop (O14):** one iteration per PWM period, 50 kHz; 7.0 µs budgeted (35 % CPU); measure with a GPIO
  toggle and DWT_CYCCNT on hardware (07).
- **Over-voltage reaction:** all three low sides on, never all-off. Regen soft limit ≥ 61.9 V; over-voltage trip
  ≤ 64.6 V (03).
- **Current sampling:**
  - Sample at the centre of the all-low-side state, which is the counter peak in PWM mode 1, not the underflow
    (04, 07).
  - ADC1 = SOC (IN3), ADC2 = SOA (IN1); sample time ≥ 12.5 cycles (04).
  - Duty cap on A and C: 90.8 % with a late trigger 1668 ns after the low-side window opens, at G = 20 (04; O12).
- **CSA gain 20** confirmed for the derated peak: range ≥ 1.2 × 71.2 A = 85 A is met at gains 5, 10 and 20; 40 gives
  only 60 A. 81 mA per LSB (04).
- **Firmware over-current trip 65 A** (was 96 A): ceil((51 A × 1.10 loop overshoot + 1.77 A half ripple + 1 A noise)
  × 1.0645 + 1.64 A zero-cal error); a true current of 59.5–71.2 A trips it (04).
- **VDS_LVL 0.5 V**; 0.8 V in low-bus mode. **Changed 13 Dec** with the new VDRAIN filter: needs 0.429 V (83.6 A hot at
  VGSH 9.0 V, worst ripple and pickup copper) against 0.45 V, 4.8 % margin, holds for commands up to 55.0 A; low bus
  3.6 %. It assumes the input-current limit above. OCP_DEG 1 µs: fault peaks 734 A (60 V) and 866 A (low bus) against
  the FETs' 920 A pulse rating. TDRIVE 2000 ns; SPI1 at 5 MHz (02).
- **Current accuracy (O11, DECISION):** ±(1.7 A + 2.0 % of reading) after zero- and gain-cal; ±(1.7 A + 6.5 %) after
  zero-cal only (04).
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
| 8 | Current loop 40 kHz (MD80, 00_requirements) vs PWM 50 kHz (firmware.md) | **50 kHz**, every PWM period (O14, closed in block 07) | 7.0 µs budgeted at 160 MHz, 35 % CPU. |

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
| J2 courtyard, F.Cu and B.Cu | VBUS pour 0.2 mm from the GND fill | pour-only keep-outs hold the GND fill 0.62 mm off the VBUS pours | J2 is masked from the coating, so D5's 0.6 mm applies (F3a) |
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
  west pad row (pins 8–10, unused outputs) stays coated; hardware/fab/README.md step 5 says so.

**Still open**

- **Heat path (O3):** zero free-air continuous rating at 40 °C (block 01) until one exists. It includes the tab-net
  copper lands on B.Cu under the FETs, which need C109–C111 and R30–R32 moved (deferred by the owner, 13 Dec 2026).
- **First-board measurements:** O8 (VDRAIN slew), O9 (SHx − VDRAIN), the CSA settling behind the 90.8 % duty cap (04).
