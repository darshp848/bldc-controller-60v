# Architecture and component selection

A drop-in replacement for the MAB Robotics MD80 v3.0 BLDC controller that runs from a
**48 V nominal bus (60 V maximum)** while keeping the MD80's board outline, mounting,
connectors, encoder position and its **20 A continuous / 80 A peak** phase current.

## Target specification

| Parameter | MD80 v3.0 | MD80 v3.0 60 V (MAB) | This design |
|---|---|---|---|
| Nominal input | 24-42 V | 48 V | 48 V (12S-13S Li-ion) |
| Operating range | 10-48 V | 12-60 V | 12-60 V |
| Transient withstand | not published | not published | 100 V parts, TVS (5.0SMDJ60A) clamps at 96.8 V @ 51.6 A; the 96.4 V hot-plug peak leaves ~4 % margin, so use inrush limiting / pre-charge at 60 V |
| Continuous phase current (no cooling) | 20 A | 12 A | 20 A (see thermal notes) |
| Peak phase current (2 s) | 80 A | 40 A | 80 A |
| Max input current (connector) | 10 A RMS | 10 A RMS | 10 A RMS (same connector) |
| Outline / holes / connectors | 55 mm, 7 holes | same | identical, checked to 0.000 mm against MAB's STEP |
| Encoder | 14-bit on-axis | same | AS5147P (AEC-Q100 AS5047P), 14-bit, same TSSOP-14 height |
| Bus | CAN-FD 1/2/5/8 Mbit/s | same | CAN-FD up to 8 Mbit/s, switchable 120 Ohm termination |
| Aux ports | AUX1 SPI, AUX2 RS-422 + 2 GPIO, 5 V 150 mA | same | same pinout and connectors |

Sources: MAB documentation pages for [MD80](https://mabrobotics.github.io/MD80-x-CANdle-Documentation/MD/MD80.html)
and [MD80 60V](https://mabrobotics.github.io/MD80-x-CANdle-Documentation/MD/MD80HV.html), and MAB's
`MD80_V3.0_simplified.step` from their public 3D-model folder.

MAB's own 60 V variant already exists, but it halves the current rating. Keeping 80 A peak
at 60 V in the same 55 mm board is the actual engineering goal of this design.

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
| MOSFETs (x6) | Infineon **ISC022N10NM6ATMA1** (SuperSO8 5x6) | 100 V, 2.24 mOhm max @ 10 V | Lowest R_DS(on) 100 V part in the MD80's 5x6 footprint; this is what keeps 80 A peak |
| Shunts (x2, phases A and C) | 0.5 mOhm 2512 (Bourns **CSS2H-2512R-L500FE**) with Kelvin taps on the inner pad edges, top side between the FETs | 6 W: 0.2 W at 20 A; 80 A at full low-side duty is 3.2 W; tempco +/-100 ppm/K including terminals (+/-50 ppm/K alloy) | 10 mV/A; with CSA gain 20 gives +/-140 A range, 80 mA/LSB at 12 bit. Replaces the Vishay WSK2512, which no authorized distributor stocked. The commutation-loop and Kelvin-lane inductances in docs/simulation.md were extracted for the WSK2512 copper and have not been re-run for this footprint |
| DC-link | 24x **TDK C3216X7S2A225K160AB** 2.2 uF 100 V X7S 1206 | 100 V | Same 1206 rows as MD80 (12 top + 12 bottom), 53 uF nominal, ~20 uF at 48 V bias |
| Input TVS | Littelfuse **5.0SMDJ60A** (SMC) | VRWM 60 V, VC 96.8 V at 51.6 A | Holds a 60 V hot-plug through a 2 m cable below 100 V (the SMBJ60A reached 106 V in simulation) |
| 60 V -> 12 V | TI **LM5017MRE/NOPB** (SO PowerPAD-8) | 7.5-100 V in, 600 mA COT | Feeds gate drive (DRV8353 VM) and the 5 V buck. Replaces the LM5164 (no stock), same package; RON to VIN, VCC cap on pin 6, type 3 ripple injection (R8 / C8 / C9). Values are calculated from the datasheet, not simulated |
| 12 V -> 5 V | TI **TPS62163DSGT** | 3-17 V in, 1 A, fixed 5 V | CAN transceiver, AUX 5 V (150 mA), LDO input |
| 5 V -> 3.3 V | TI **TLV75533PDBVR** | 500 mA LDO | MCU, encoder, RS-422; ferrite-filtered +3V3A for analog/VREF |
| MCU | ST **STM32G491CCT6** (LQFP-48) | 170 MHz M4F | TIM1 complementary PWM, 3 ADCs, 2 FDCAN, CORDIC/FMAC for FOC. Replaces the STM32G474CEU6 (QFN-48, no stock) |
| CAN-FD | TI **TCAN1044AEVDRQ1** + Nexperia PESD2CAN | 8 Mbit/s, VIO 3.3 V, +/-58 V bus fault | Bus-fault rating matters now that the power pins carry 60 V next to CAN |
| Termination | IXYS **CPC1017N** PhotoMOS + 120 Ohm | 60 V | Software-switched termination like the MD80 |
| Encoder | ams **AS5147P-HTSM** (TSSOP-14) | 14 bit | AEC-Q100 version of the AS5047P (same pins and registers); same package height as the MD80 encoder, so the 1 mm magnet gap is unchanged |
| RS-422 | **MAX3490EESA+** | 3.3 V full duplex | AUX2 for RLS AksIM-2 / Orbis |

### Why the gate driver runs from 12 V instead of the bus

DRV835x allows VM (gate-drive supply) to be separate from VDRAIN. Feeding VM from the 12 V
rail means the charge pump and low-side regulator dissipate `I_gate x 12 V` instead of
`I_gate x 60 V`. With six ~70 nC gates at 40 kHz plus ~9 mA quiescent, that is roughly
0.3 W instead of ~1.5 W inside a 6x6 QFN at 60 V. The cost is one 100 V buck (LM5017),
which is needed anyway for the logic rails.

## Power tree

```
VBUS 12-60 V --+-- 6x ISC022N10NM6 half-bridges -- motor
               +-- DRV8353 VDRAIN (HS drain sense + charge-pump reference)
               +-- 5.0SMDJ60A, 24x 2.2 uF/100 V, 100k/5.1k VBUS sense
               +-- LM5017 (560-750 kHz, UVLO 10.9 V on) --> +12V
                        +-- DRV8353 VM (gate drive)
                        +-- TPS62163 --> +5V --+-- TCAN1044 VCC, AUX1/AUX2 5 V out
                                               +-- TLV75533 --> +3V3 --+-- MCU, AS5147P, MAX3490, CAN VIO
                                                                        +-- ferrite --> +3V3A (VDDA, VREF+, DRV VREF, NTC bias)
```

## Schematic organisation

`hardware/better-md80.kicad_sch` is a hierarchical root with six sheets:

1. `power_input` - Micro-Fit connectors, TVS, DC-link rows, VBUS sense
2. `regulators` - LM5017, TPS62163, TLV75533, analog filter
3. `power_stage` - bridge, gate resistors (0 Ohm placeholders), Kelvin shunts, DNP RC snubbers, MOSFET NTC, phase pads
4. `gate_driver` - DRV8353FS and its charge-pump/regulator capacitors, CSA output filters
5. `mcu` - STM32G491, 8 MHz HSE, Tag-Connect SWD, status LEDs
6. `comms_sensors` - CAN-FD, switchable termination, AS5147P, AUX1/AUX2, motor thermistor

Nets are connected with global labels on every pin, so a net has the same name on every
sheet. The schematic is generated from `tools/design.py`; edit that file and run
`bash tools/build.sh` rather than hand-editing the `.kicad_sch` files, or switch to editing
in KiCad and stop using the generator. Pick one; mixing them loses edits.

## BOM

`docs/bom.csv` is exported from the schematic (grouped, with MPN and notes, DNP marked).
Every fitted part has an MPN except the board features (holes, wire pads, Tag-Connect). Every line was re-checked
on 5 Dec 2026 against DigiKey (API) and Mouser / Arrow (findchips); each is in stock at one of the three. Re-read
stock on the order day. Small passives are X7R or C0G; see `hardware/fab/README.md` for sourcing notes.

- Shunts RS1/RS3: Bourns CSS2H-2512R-L500FE (0.5 mOhm, 6 W), on Bourns' recommended pad layout (1.80 x 3.40 mm pads,
  3.40 mm gap) with the Kelvin taps on the pads' inner edges. The Vishay WSK2512 the earlier layout used had no
  authorized-distributor stock. The 3D model is a generic 2512 stand-in.
- C40 (VM bulk) is 10 uF 25 V X7R 0805: no 22 uF 25 V 0805 was in stock at an authorized distributor.
- L1 is a Wurth 74438356220 (22 uH, Isat 2.45 A at 30 % drop, 1.1 A at 10 %, 4.1 x 4.1 x 2.1 mm), above the
  LM5017's 1.30 A max current limit. With RON 178k the LM5017 runs at 560-750 kHz (the datasheet's K constant
  and its tON table disagree); ripple is 0.78 A p-p at 60 V in, so the 0.25 A load peaks at 0.64 A, under the
  0.70 A minimum current limit. Hot Isat (85-100 C) is not in the datasheet.
- Y1 is an ECS ECS-80-10-33-CGN-TR3 (ECX-32, 8 MHz, CL 10 pF, ESR 400 ohm max, C0 5 pF max) with 12 pF load caps;
  gm_crit 0.91 mA/V against the STM32G491 HSE Gm(crit)max of 1.5 mA/V (DS13122).
