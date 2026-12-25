# Architecture and component selection

A drop-in replacement for the MAB Robotics MD80 v3.0 BLDC controller that runs from a
**48 V nominal bus (60 V maximum)** while keeping the MD80's board outline, mounting,
connectors and encoder position. The MD80's 20 A continuous / 80 A peak phase current is the benchmark; the
board's own peak rating is derated (see below).

The values for this design are derived in the design record, `docs/design/` (11 Dec 2026, corrected 12 and 13 Dec
2026): requirements in `00_requirements.md`, one hand-calculation note per circuit block (`01_power_stage.pdf` to
`08_interfaces.pdf`), and the resulting board changes in `09_change_list.md`. The parts below are the ones on the
current board (rev C); every row of the change list is applied.

## Target specification

| Parameter | MD80 v3.0 | MD80 v3.0 60 V (MAB) | This design |
|---|---|---|---|
| Nominal input | 24-42 V | 48 V | 48 V (12S-13S Li-ion) |
| Operating range | 10-48 V | 12-60 V | 12-60 V (00_requirements R1) |
| Transient withstand | not published | not published | 100 V parts. TVS 5.0SMDJ60A clamps at 96.8 V at 51.7 A (25 C), 104.3 V at 100 C. A hot plug onto 60 V reaches 98-133 V (block 03), so **pre-charge is required**: bus peak at most 64 V and at most 2 V/us at each board, e.g. a 0-60 V ramp of at least 200 us or at least 2.0 Ohm in series per board. The power distribution system provides it (owner decision, 11 Dec 2026). It acts when the system powers up, so a power connector is never mated with the supply side live, and each board's cable has its own fuse of at most 10 A (owner decisions, 19 Dec 2026; change list D13, D14) |
| Continuous phase current (no cooling) | 20 A | 12 A | 20 A rms needs the separate heat sink, at most 2.0 K/W from the power stage (block 01, heat solve of the real copper; 3.75 K/W until change list D37). With 3.75 K/W it is 15.5 A rms at 48 V and 13.6 A rms at 60 V. Holding still allows only 0.50 of the continuous setting (change list D35, D37). In free air at 40 C there is no continuous rating: the board's own 3.4 W already holds the FET thermistor at its 100 C shutdown |
| Peak phase current (2 s) | 80 A | 40 A | **below both:** derated to 31-37 A locked rotor with the via-in-pad arrays under the FETs (block 01; 42-51 A before the slower gates of change list D37). The firmware allows the duty-0.9 case, 34.8 A at 48 V falling to 31.8 A at 60 V, with a 2 s timer, and scales that down when the board is warmer than 40 C (0.700 at 80 C, block 01). These are amplitudes; MAB does not say whether its figures are |
| Phase current near the top of the bus range | not published | not published | capped so the bus-ripple peaks stay under the TVS's 66.7 V breakdown: 59 A amplitude at a 48 V reading (no limit in practice), 29.5 A at 55 V, 12.5 A at 60 V (block 03, owner decision 13 Dec 2026). 20 A rms (28.3 A amplitude) is therefore available up to about a 55 V reading |
| Max input current (connector) | 10 A RMS | 10 A RMS | 10 A RMS (same connector). The cable's ripple current adds in rms, so the DC input current is held to 8.4 A and DC with ripple to 10 A rms (block 03, D18). On a short supply lead that is less: about 3.4 A DC, 165 W at 48 V, at the default 0.3 uH setting. Each board has its own lead to the supply, and the supply end is a battery or has 150 uF or more of low-impedance capacitance. No board gets its power through another board's J2: calculated 14.6-33.3 A rms there, depending on the lead setting (block 03, D31) |
| Outline / holes / connectors | 55 mm, 7 holes | same | identical, checked to 0.000 mm against MAB's STEP |
| Encoder | 14-bit on-axis | same | AS5147P (AEC-Q100 AS5047P), 14-bit, same TSSOP-14 height |
| Bus | CAN-FD 1/2/5/8 Mbit/s | same | CAN-FD up to 8 Mbit/s, switchable 120 Ohm termination |
| Aux ports | AUX1 SPI, AUX2 RS-422 + 2 GPIO, 5 V 150 mA | same | same pinout and connectors; AUX 5 V current-limited at 232-306 mA, enough for an AksIM-2's 175 mA (block 08). MAB's AUX pins are 5 V tolerant, our AUX1 is not (`docs/mechanical.md`, "Signal levels") |

Sources: MAB documentation pages for [MD80](https://mabrobotics.github.io/MD80-x-CANdle-Documentation/MD/MD80.html)
and [MD80 60V](https://mabrobotics.github.io/MD80-x-CANdle-Documentation/MD/MD80HV.html), and MAB's
`MD80_V3.0_simplified.step` from their public 3D-model folder.

MAB's own 60 V variant already exists, but it halves the current rating. Keeping 80 A peak
at 60 V in the same 55 mm board was the original goal of this design. Block 01 shows the board cannot do it:

- At 80 A locked rotor and 60 V the hottest FET passes 150 C in 0.08 s from 40 C without the via arrays. Running at
  80 A amplitude at 60 V it lasts 0.33 s without them and 0.50 s with them.
- The 2 s limit is 24-29 A without the via-in-pad arrays and 31-37 A with them (the board now). With the faster gates used until
  24 Dec 2026 it was 34-41 A and 42-51 A.
- Holding 80 A for 2 s would need the board side under each FET at 1.98 K/W or less at 2 s, against 8.66 K/W
  without the vias and 6.16 K/W with them. No via arrangement in a 1.6 mm board closes that.

The owner's decision (11 Dec 2026): the target motors have poor cooling too and will not run the MD80 peak,
so the peak is derated and a separate heat sink is designed later (open item O3). Matching 80 A for 2 s would
take lower loss per FET, parallel FETs, or a package cooled from the top into the housing.

## What limits the original to 48 V

MAB does not publish MD80 schematics, so this list is inferred from the published ratings,
photos and the STEP model rather than read from a schematic:

1. **Gate driver / pre-driver supply.** 48 V max with 24-42 V nominal matches the 60-65 V class
   of integrated three-phase drivers (e.g. the DRV832x family, 60 V abs max). Regen pumping
   the bus above ~50 V is what that margin protects.
2. **DC-link capacitors.** The MD80 uses a row of 1206 MLCCs top and bottom. At 42 V these are
   50 V parts; they are the cheapest place a 48 V limit comes from.
3. **Auxiliary buck regulator** feeding 5 V / 3.3 V, typically a 60 V-class part.
4. **MOSFETs.** The 60 V MAB variant keeps the footprint but drops to 40 A peak, which is the
   signature of moving to 100 V MOSFETs with higher R_DS(on) in the same package.

## What this design changes

| Function | Part used here | Rating | Why |
|---|---|---|---|
| Gate driver + CSA | TI **DRV8353FSRTAR** (WQFN-40 6x6) | VDRAIN 100 V (102 V abs), VM 9-75 V | 100 V class, SPI-programmable IDRIVE, 3 low-side CSAs (gain 5/10/20/40), VDS and VGS monitoring. The FS is the functional-safety DRV8353S: same 40-pin map and IDRIVE codes (TI SLVSFV1); the S had no stock |
| MOSFETs (x6) | Infineon **ISC022N10NM6ATMA1** (PG-TSON-8, 5x6 mm) | 100 V, 2.24 mOhm max @ 10 V | Lowest R_DS(on) 100 V part in the MD80's 5x6 footprint. 100 V holds at the gate currents of 100/100 mA (D37): already at 150/300 mA the vendor model's low-side turn-off peak was 87 V at 60 V / 80 A, and the slow-recovery bracket on phase B 98 V (block 01). Not measured. Each drain tab gets 16 filled and capped vias (block 01) |
| Capacitor across the half-bridge, phases A and C (24 Dec 2026, D36) | 220 nF 100 V X7R 0805, Murata **GRM21AR72A224KAC5L** (C25, C33), in series with 47 mOhm, Vishay **WSLP0603R0470FEA** (R34, R36) | 100 V | From the high-side drain to the low-side source, before the shunt. Keeps the driver's phase pin from going too far under ground when the high side turns off (change list section 18) |
| Gate resistors R20-R25 | 2.2 Ohm 1 % 0402, Vishay **CRCW04022R20FKED** | | Damp the gate loops: Q 2.5-3.4 at 0 Ohm; 2.2 Ohm brings every extracted loop under Q = 1 (blocks 01, 02) |
| Shunts (x2, phases A and C) | 0.5 mOhm 2512 (Bourns **CSS2H-2512R-L500FE**) with Kelvin taps on the inner pad edges, top side between the FETs | 6 W: 0.2 W at 20 A; 80 A at full low-side duty is 3.2 W; tempco +/-100 ppm/K including terminals (+/-50 ppm/K alloy) | 10 mV/A; with CSA gain 20, +/-140 A nominal and +/-125 A worst-case range, 81 mA/LSB at 12 bit (block 04). Replaces the Vishay WSK2512, which no authorized distributor stocked. A second check of the board (11 Dec 2026) re-extracted the commutation-loop inductance on the current copper; the docs/simulation.md figures are within +9 % of it |
| DC-link | 24x **TDK C3216X7S2A225K160AE** 2.2 uF 100 V X7S 1206 (soft termination), also C5 | 100 V | Same 1206 rows as MD80 (12 top + 12 bottom). Bank 55.5 uF at 0 V, 20.3 uF at 48 V, 15.6 uF at 60 V (block 03). The AE part has the AB part's DC-bias data, 1.08x its ESR and 1.9 mm maximum height; the AB part had no stock (block 03) |
| Input TVS | Littelfuse **5.0SMDJ60A** (SMC) | VRWM 60 V, VBR 66.7 V min, VC 96.8 V at 51.7 A | Takes surges and ripple peaks; it does not hold a 60 V hot plug under 100 V (98-133 V, block 03), hence the pre-charge requirement |
| VBUS sense | R1 100 kOhm, R2 3.65 kOhm (Panasonic **ERJ-2RKF3651X**), C4 10 nF | ratio 28.40 | Keeps PA3 at or under 4.0 V up to 110.1 V worst case, above D1's 104.3 V hot clamp. The old 5.1 kOhm put 4.70 V on the pin at 96.8 V (block 03) |
| 60 V -> 16 V | TI **LM5017MRE/NOPB** (SO PowerPAD-8), L1 Panasonic **ETQ-P4M101KVC** (100 uH, 10.7 x 10.0 x 4.0 mm, 80 V peak rated) | 7.5-100 V in, 600 mA COT | Feeds gate drive (DRV8353 VM) and the 5 V buck. Output 15.16-16.64 V above a 21.8 V bus; below that it follows the bus, 9.00 V worst case at 12 V. 723-1576 kHz. RON 130 kOhm, R6/R7 576 k / 49.9 k (0.1 %), ripple injection R8 33.2 kOhm / C8 / C9 (block 05). Replaces the LM5164 (no stock), same package. Calculated from the datasheet, not simulated |
| 16 V -> 5 V | TI **TPS62932DRLR** (SOT-583-8), L2 Wurth 74438336033 (3.3 uH) | 3.8-30 V in, 2 A, 1.0-1.35 MHz | 4.98 V (4.80-5.17 V). Starts at 7.6 V on +16V, soft start 1.45 ms (block 06). Replaces the TPS62163, whose 17 V maximum input was too close to the new rail. CAN transceiver, AUX 5 V, LDO input |
| AUX 5 V limiter | TI **TPS2552DBVR**, R_ILIM 100 kOhm | 232-306 mA | New net +5V_AUX to J3.1 and J4.1. Without it a shorted AUX cable pulls +5V down and resets the node; the limit carries an AksIM-2's 175 mA (block 08) |
| 5 V -> 3.3 V | TI **TLV75733PDBVR** | LDO, current limit 1.2 A min | Same pinout as the TLV75533, which had no stock (block 06). MCU, encoder, RS-422; ferrite-filtered +3V3A for analog/VREF, with a 1.0 Ohm + 4.7 uF damper (resonance Q 9.2 to damped, block 06) |
| MCU | ST **STM32G491CCT6** (LQFP-48) | 170 MHz M4F, 105 C junction | TIM1 complementary PWM, 3 ADCs, 2 FDCAN, CORDIC/FMAC for FOC. Replaces the STM32G474CEU6 (QFN-48, no stock). The 130 C CCT3 had no stock; firmware stops the bridge at 100 C die temperature (block 07) |
| CAN-FD | TI **TCAN1044AEVDRQ1** + Nexperia **PESD2CANFD60LT-QR** | 8 Mbit/s, VIO 3.3 V, +/-58 V bus fault; diode 60 V working, 6 pF max | The old PESD2CAN starts conducting at 26.2 V and would be destroyed by a short to the bus; it was also 30 pF per line. Same SOT-23 footprint and pins (block 08) |
| Termination | Omron **G3VM-101UR(TR05)** PhotoMOS (VSON-4) + R71 107 Ohm | 100 V, RON 14 Ohm max | Software-switched termination like the MD80; 105.9-128.7 Ohm total. Replaces the obsolete CPC1017N, which blocked only 60 V; needs a new footprint (block 08) |
| FET thermistor TH1 | Murata **NCU18XH103F60RB** | 10 kOhm, B25/50 3380 K | Same curve as the NCP18XH103F03RB, which is Not For New Designs (block 08) |
| Encoder | Infineon **AS5147P-HTSM** (TSSOP-14) | 14 bit | AEC-Q100 version of the AS5047P (same pins and registers); same package height as the MD80 encoder, so MAB's magnet position is unchanged: 6 x 2.5 mm diametric magnet, 1.2 +/-0.2 mm to the IC (MAB "Auxiliary Encoders" page; block 08) |
| RS-422 | **MAX3490EESA+** | 3.3 V full duplex | AUX2 for RLS AksIM-2 / Orbis; 680 Ohm fail-safe bias pair (block 08) |

### Why the gate driver has its own 16 V rail

DRV835x allows VM (gate-drive supply) to be separate from VDRAIN. VM cannot sit on the bus: it is rated 80 V
absolute, below the 96.8 V TVS clamp (block 02). The rail is set by the gate voltage the driver guarantees:

- The DRV8353 gives its best guaranteed drive, VGSH at least 9.0 V and VGSL at least 9.5 V, only at
  VM >= 15 V (block 02).
- The old 11.58 V rail left the high side at 7.19 V minimum, with R_DS(on) 1.44 times its 10 V value.
- The owner chose a 16 V nominal rail (11 Dec 2026). Block 05 shows 15.16-16.64 V over the tolerance
  stack, so every part on +16V is rated 25 V or more. That retired the TPS62163.

The driver dissipates 1.70 W at VM 16.64 V and VDRAIN 60 V, a 114 C junction on a 100 C board (block 02).
The cost is one 100 V buck (LM5017), which is needed anyway for the logic rails.

## Power tree

```
VBUS 12-60 V --+-- 6x ISC022N10NM6 half-bridges -- motor
               +-- DRV8353 VDRAIN via R82 1.8 Ohm / C76 2.2 nF (HS drain sense + charge-pump reference)
               +-- 5.0SMDJ60A, 24x 2.2 uF/100 V, 100k/3.65k VBUS sense
               +-- LM5017 (723-1576 kHz, UVLO 10.87 V on, 8.87 V off) --> +16V (15.16-16.64 V above a 21.8 V bus)
                        +-- DRV8353 VM (gate drive)
                        +-- TPS62932 (1.0-1.35 MHz, starts at 7.6 V) --> +5V --+-- TCAN1044 VCC
                                               +-- TPS2552 (232-306 mA) --> +5V_AUX: AUX1/AUX2 5 V out
                                               +-- TLV75733 --> +3V3 --+-- MCU, AS5147P, MAX3490, CAN VIO
                                                                        +-- ferrite + 1 Ohm/4.7 uF damper --> +3V3A (VDDA, VREF+, DRV VREF, NTC bias)
```

## Schematic organisation

`hardware/better-md80.kicad_sch` is a hierarchical root with six sheets:

1. `power_input` - Micro-Fit connectors, TVS, DC-link rows, VBUS sense
2. `regulators` - LM5017, TPS62932 (was TPS62163), TLV75733 (was TLV75533), analog filter
3. `power_stage` - bridge, gate resistors (2.2 Ohm; 0 Ohm before the change list), Kelvin shunts, DNP RC snubbers, MOSFET NTC, phase pads
4. `gate_driver` - DRV8353FS and its charge-pump/regulator capacitors, VDRAIN filter, CSA output filters (47 Ohm at U4, 470 pF at the MCU)
5. `mcu` - STM32G491, 8 MHz HSE, Tag-Connect SWD, status LEDs
6. `comms_sensors` - CAN-FD, switchable termination, AS5147P, AUX1/AUX2, motor thermistor

Nets are connected with global labels on every pin, so a net has the same name on every
sheet. The schematic is generated from `tools/design.py`; edit that file and run
`bash tools/build.sh` rather than hand-editing the `.kicad_sch` files, or switch to editing
in KiCad and stop using the generator. Pick one; mixing them loses edits.

## BOM

`docs/bom.csv` is exported from the schematic (grouped, with MPN and notes, DNP marked).
Every fitted part has an MPN except the board features (holes, wire pads, Tag-Connect). Every line was re-checked
on 5 Dec 2026 against DigiKey (API) and Mouser / Arrow (findchips); each was in stock at one of the three. On
11 Dec 2026 the block notes re-read DigiKey: the TDK bus capacitor (AB), the TLV75533 and the PESD2CAN had no
stock, the CPC1017N was obsolete, and TH1 and the old C10 were Not For New Designs. Their replacements, and the
later ones of 12 and 13 Dec (R71, R72, R74, R75, R77, R78, C9, C41, R82, C76), are in `bom.csv`, the hand BOM and
`docs/design/09_change_list.md`. Re-read stock on the order day. Small passives are X7R or C0G; see
`hardware/fab/README.md` for sourcing notes.

- Shunts RS1/RS3: Bourns CSS2H-2512R-L500FE (0.5 mOhm, 6 W), on Bourns' recommended pad layout (1.80 x 3.40 mm pads,
  3.40 mm gap) with the Kelvin taps on the pads' inner edges. The Vishay WSK2512 the earlier layout used had no
  authorized-distributor stock. The 3D model is a generic 2512 stand-in.
- The VM bulk is three 10 uF 50 V X7T 1206 (C40, C77, C78, Murata GRM31CD71H106KE11L): 4.26 uF worst case each at
  16.64 V over -40 to 125 C, 12.8 uF together against the DRV8353's 10 uF (block 02).
- R82 / C76 filter the DRV8353's VDRAIN pin. They are 1.8 Ohm (Rohm ESR03EZPF1R80) and 2.2 nF C0G 100 V (KEMET
  C1206C222J1GACTU), about 4 ns, so VDRAIN follows the bus ripple and the driver's VDS over-current trip keeps a
  3.6 % margin (2.8 % in the low-bus mode; 4.8 and 3.6 % before the final board's copper and the shunt copper were counted, 22 Dec
  2026). The earlier 1 Ohm / 47 nF left it at about -32 % (block 02).
- L1 is a Panasonic ETQ-P4M101KVC (100 uH +/-20 %, Isat 3.5 A at -30 %, 266 mOhm max, 80 V peak rated,
  10.7 x 10.0 x 4.0 mm, shielded, AEC-Q200) in place of the 22 uH Wurth 74438356220, whose worst-case peak at
  60 V (0.959 A) was over the LM5017's 0.70 A minimum current limit. With 100 uH the worst-case peak is 0.316 A
  and the 60 V start-up works in every corner of block 05's model. Nothing of 82-150 uH with enough Isat fits
  6 x 6 mm. The first 100 uH pick, Eaton SDCHA1V8040-101-R, failed its own datasheet (20 V rated, Isat reached
  in current limit). The Panasonic part sees 44.8 V at a 60 V bus and 49.4 V at the 64.6 V over-voltage trip;
  only the TVS clamp case exceeds it (81.6 V with D1 at 25 C, 89.1 V at 100 C, 1.6-9.1 V over its rating), an
  owner-accepted exception (change list D12; at the hot clamp the FETs and U1 are past 100 V too). In current limit at 60 V the peak is 1.42 A against 3.5 A Isat. Footprint
  `better_md80:L_Panasonic_PCC-M1040M-LP_ETQP4M` from Panasonic AGL0000C63 p.11, with an 11.7 x 11.0 mm
  keep-out (no tracks, vias or pours) under the body on the top layer. To fit it, U5 and its parts moved 2.75 mm
  east and the RS-422 group was re-placed beside J4. C10 becomes a 10 uF 35 V X7R 1206 (Samsung
  CL31B106KLHNNNE, 1.8 mm).
- Y1 is an ECS ECS-80-10-33-CGN-TR3 (ECX-32, 8 MHz, CL 10 pF, ESR 400 ohm max, C0 5 pF max) with 12 pF load caps;
  gm_crit 0.91 mA/V against the STM32G491 HSE Gm(crit)max of 1.5 mA/V (DS13122).
