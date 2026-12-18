# better-md80 design specification, part 0: requirements

Started 11 Dec 2026. This is the top of the design record. It says what the board must do, where each requirement
comes from, and the operating points every circuit block is checked at. The block notes (`01_...pdf` to
`08_...pdf`, see `README.md`) start from these numbers and derive each component value from them.

Every number below is a line in `calc/requirements.py`. Run it to reproduce them:
`python -X utf8 docs/design/calc/requirements.py`.

Each input carries a tag:

| Tag | Meaning |
|---|---|
| PUBLISHED | MAB Robotics' own documentation of the MD80 / MD80 60V, the product this board replaces |
| DATASHEET | a maker's datasheet or product page |
| DECISION | chosen by the board owner, with the date |
| STUDY | an earlier result in this repo (`docs/simulation.md`, `sim/`), quoted and not re-derived here |
| ASSUMED | no source yet. Every ASSUMED value is listed again under "Open items" for the owner to confirm |
| CALC | worked here from the equation shown |

Nothing in this note has been measured. No board exists yet.

## 0. What the board is

A brushless motor controller that fits wherever a MAB MD80 v3.0 fits, and runs from a battery of up to 60 V.

- **Input:** a DC bus from the battery.
- **Output:** three phase wires to the motor.
- **Switching:** six FETs (three half-bridges) connect each phase wire to the bus or to ground, 50 000 times a
  second.
- **Current:** the winding's inductance smooths those pulses into a current. That current makes the torque.

Every other block makes that work:

| Block | Job | Block note |
|---|---|---|
| Six FETs | switch each phase between the bus and ground | 01 power stage |
| Gate driver (DRV8353) | switch the FETs fast and never both in one leg; watch for over-current | 02 gate drive |
| Bus capacitors, TVS | supply the pulsed current the cable cannot; clamp surges | 03 DC link and protection |
| Shunts and amplifiers | measure phase current | 04 current sense |
| 12 V buck (LM5017) | gate-drive supply from the bus | 05 12 V supply |
| 5 V buck, 3.3 V LDO | logic, encoder, CAN, AUX 5 V | 06 5 V and 3.3 V supplies |
| MCU (STM32G491) | current loop, protection, communication | 07 MCU |
| CAN, RS-422, encoder, thermistors | the interfaces MAB's ecosystem expects | 08 interfaces |

## 1. Requirements

### R1 Supply

| Quantity | Value | Tag and source |
|---|---|---|
| Bus, operating range | 12 to 60 V | DECISION 11 Dec 2026, "12-60 V (MD80 60V spec)", matching MAB's MD80 60V page |
| Bus, nominal | 48 V | PUBLISHED, MD80 60V page |
| Voltage class of every part on the bus | 100 V | DECISION, docs/architecture.md |
| Input current through the connector | 10 A rms | PUBLISHED, MD80 page: "Max Input Current (connector) 10.0 A (RMS)" |

The board must run the motor over the whole 12–60 V range. Below some bus voltage the gate drive and the motor
voltage available both fall. Block 05 works out where, and whether that has to be a reduced-performance mode.

The connector limit caps the power that can reach the board:

$$P_{in,max} = V_{bus} \times I_{in}$$

which is **120 W at 12 V, 480 W at 48 V, 600 W at 60 V**.

Phase current is not limited by this. At standstill the motor draws torque current with almost no power. Bus
current only follows shaft power.

### R2 Phase current

| Quantity | Value | Tag and source |
|---|---|---|
| Continuous phase current, no cooling | 20 A | PUBLISHED: "Max Continuous Phase Current w/o cooling 20 A" |
| Peak phase current | 80 A for 2 s | PUBLISHED: "Max Peak Phase Current (t = 2 s) 80 A" |

MAB does not say whether these are rms or amplitude. Sinusoidal currents have amplitude $= \sqrt{2} \times$ rms.

| Reading | Continuous | Peak, rms | Peak, amplitude | Locked-rotor leg (DC, worst angle) |
|---|---|---|---|---|
| 20 A rms (the usual basis for continuous ratings) | 28.3 A amplitude | | | 28.3 A |
| 80 A is an amplitude | | 56.6 A | 80 A | **80 A** |
| 80 A is rms | | 80 A | 113 A | **113 A** |

MAB's thermal test page sweeps "phase currents from 2 A to 78 A" into a static inductor load. That points to the
amplitude/DC reading, but it is not stated. **Until this is decided, each block checks whichever reading is worse
for it**, and says which one it used. This is open item O1.

**The peak is derated (DECISION, 11 Dec 2026).** Block 01 shows the hottest FET reaches 150 °C well inside 2 s at
80 A under either reading:
- About 0.14 s at locked rotor from 40 °C.
- About 0.5 s running at 80 A amplitude.

The 2 s limit is about 34–41 A as built, and 42–51 A with thermal-via arrays under the FETs. The owner's answer:
the target motors have poor cooling too and will not run the peak either, so the board is derated and a separate
heat sink is designed later.

So **80 A for 2 s stays the MD80 benchmark, not a board requirement**:
- **The board's peak rating** is the 2 s limit block 01 derives with the via arrays.
- **Firmware must enforce it** with a junction-temperature estimate. The FET
  thermistor is too slow to see a 2 s event. The estimator is not implemented yet (review 13 Dec 2026, F09 / M1).
  Until it is, the firmware clamps the peak to block 01's duty-0.9 2 s limit with the via arrays, 45.0 A at a 48 V
  bus falling linearly to 42.4 A at 60 V, and a 2 s timer then holds the command to a continuous level (owner,
  13 Dec 2026).
- **O1 matters less:** a derated peak sits well under both readings.

**Locked rotor.** With the motor stalled the currents stop alternating. At the worst rotor angle one leg carries the
full amplitude as DC and the other two carry half of it each, returning through the first.

- One FET (high or low side of the loaded leg) then carries 80 A (or 113 A) for its share of each PWM period, for
  the whole 2 s.
- This is the hardest case for the FETs and the shunt, and it is the case blocks 01 and 04 are sized on.

**How often the peak may repeat.** Heating goes with current squared. To keep the long-run rms at 20 A, a 2 s
burst needs a rest at zero current of

$$t_{rest} = t_{pk} \left( \frac{I_{pk,rms}^2}{I_{cont}^2} - 1 \right)$$

which is **14 s** (amplitude reading) or **30 s** (rms reading).

That is a firmware duty limit, not a part requirement.

### R3 Temperature

| Quantity | Value | Tag and source |
|---|---|---|
| Driver shutdown | thermistor under the power stage at 100 °C, 20 °C hysteresis | PUBLISHED, MD80 page |
| Motor shutdown | configurable up to 140 °C | PUBLISHED |
| Test ambient behind MAB's ratings | 25 °C still air, 22 µH inductors as load, 120 s per current step | PUBLISHED |
| Highest ambient inside the actuator | 40 °C | **ASSUMED** (open item O2) |
| FET junction design limit | 150 °C (175 °C absolute maximum) | DECISION, ISC022N10NM6 datasheet |
| How the board sheds heat | a separate heat sink, designed later | DECISION 11 Dec 2026. Block 01's required thermal resistances are its design inputs. Until it exists the board is rated in free air and derated (open item O3) |

**What "20 A continuous without cooling" means for the MD80.** MAB's published curves at 42 V with no cooling (read
by eye from the plot, ±3 s, ±2 °C):

| Phase current | Thermistor reading |
|---|---|
| 18 A | 86 °C at 120 s, still rising |
| 22 A | reaches 100 °C (shutdown) at about 107 s |
| 26 A | 100 °C at about 54 s |
| 30 A | 100 °C at about 37 s |
| 78 A | 100 °C in about 3 s |

So the MD80's "continuous" rating is not a steady state. It is about two minutes before the 100 °C shutdown, from
25 °C, with nothing attached. The requirement this board can be checked against on the bench is therefore:

> **Under MAB's own test (25 °C still air, inductor load, 42 V and 48 V, thermistor under the FETs), reach 100 °C
> no sooner than the MD80 does at the same current.**

Block 01 states the losses and the thermal resistance that would make this true. Until the heat path is known (O3) it
cannot prove the board meets it.

### R4 Control

| Quantity | Value | Tag and source |
|---|---|---|
| PWM frequency | 50 kHz | STUDY: docs/simulation.md, "DC-bus resonance and PWM frequency" (bus ripple and current ripple for the CubeMars examples) |
| Torque loop rate | 40 kHz | PUBLISHED |
| Torque bandwidth | 50 Hz to 2.5 kHz, adjustable | PUBLISHED |
| Shortest low-side window on phases A and C | 1843 ns | STUDY: block 04 (`\cswinFw`), the time the two low-side shunts need to give a settled sample, late trigger, G = 20 |
| Usable modulation | 90.8 % of the SVPWM linear limit on phases A and C | CALC from the window: block 04's duty cap (O12 closed 11 Dec 2026; was 95 % ASSUMED) |

Each PWM period must leave the low-side FETs of phases A and C on for the 1843 ns window, so the usable fraction of
the SVPWM linear limit is

$$m = 1 - t_{win} f_{pwm} = 1 - 1843\ \text{ns} \times 50\ \text{kHz} = 0.908$$

and the largest phase-voltage amplitude available is

$$V_{ph} = \frac{V_{bus}}{\sqrt{3}} \times m$$

- **6.3 V** at 12 V
- **25.2 V** at 48 V
- **31.4 V** at 60 V

Until 13 Dec 2026 this equation still used 0.95 (6.6 / 26.3 / 32.9 V) while the table above said 90.8 %.

At 12 V the board can only run a motor slowly or lightly. That is a property of the bus, not of the board.

### R5 Interfaces

| Interface | Requirement | Tag |
|---|---|---|
| CAN | CAN-FD at 1, 2, 5, 8 Mbit/s; daisy chain on two Micro-Fit connectors; software-switched 120 Ω termination | PUBLISHED |
| Encoder | 14-bit on-axis magnetic encoder at the MD80's position and height | PUBLISHED, docs/mechanical.md |
| AUX1 | SPI external encoder, Molex PicoBlade 6-pin, MAB pinout | PUBLISHED |
| AUX2 | RS-422 (RLS AksIM-2) plus two GPIOs, PicoBlade 8-pin, MAB pinout | PUBLISHED |
| AUX 5 V out | 150 mA | PUBLISHED |
| Thermistors | FET thermistor on board; motor thermistor input | PUBLISHED |

### R6 Mechanics

| Quantity | Value | Tag |
|---|---|---|
| Outline, holes, connectors, phase pads | identical to MD80 v3.0 | PUBLISHED: MAB's STEP; docs/mechanical.md |
| Part height above the top copper | 4.0 mm or less (connectors excepted) | PUBLISHED: MAB STEP envelope |
| Part height below the bottom copper | **2.3 mm or less** | PUBLISHED: MAB STEP envelope |
| Screws | M2.5 DIN912; head inside the white hole outline, so no copper of another net under it | PUBLISHED |

### R7 Motors

The board names no motor (DECISION 11 Dec 2026: use the MD80 ratings as they are). Where a block needs a motor (current
ripple, electrical frequency, energy coming back), it uses the four CubeMars examples already in
`sim/inverter_ripple.py` (DATASHEET, cubemars.com). They are examples, not requirements.

| Motor | R line-line | L line-line | Top electrical frequency (48 V, no load) | PWM periods per electrical cycle | Current ripple bound at 48 V, $V / (6 L_{ph} f)$ | Winding energy at 113 A amplitude |
|---|---|---|---|---|---|---|
| AK70-10 KV100 | 272 mΩ | 113 µH | 1680 Hz | 29.8 | 2.83 A p-p | 0.54 J |
| AK10-9 V2 KV60 | 195 mΩ | 181 µH | 1008 Hz | 49.6 | 1.77 A p-p | 0.87 J |
| AK70-9 V3 KV60 | 475 mΩ | 408 µH | 1008 Hz | 49.6 | 0.78 A p-p | 1.96 J |
| AK60-6 V3 KV80 | 595 mΩ | 676 µH | 896 Hz | 55.8 | 0.47 A p-p | 3.25 J |

How these rows are worked:
- $L_{ph} = L_{LL} / 2$ (the equivalent star, which holds for star and delta windings).
- Electrical frequency $= \text{output rpm} \times \text{gear ratio} \times \text{pole pairs} / 60$.
- Winding energy $E = \tfrac{1}{2} L_{ph} (i_A^2 + i_B^2 + i_C^2)$. For balanced sine currents the sum of squares is
  $1.5\,\hat{I}^2$ at every instant, so $E = 0.75\, L_{ph} \hat{I}^2$. The first version of this table used 1.5, twice
  too high; block 03 caught it.

These motors' own peak ratings (11–30 A) are far below 80 A. 80 A is the MD80's rating and stays only a benchmark
(R2); the board's own peak rating is the derated 2 s limit from block 01.

### R8 Insulation and fabrication

| Quantity | Value | Tag |
|---|---|---|
| Working voltage between bus nets and logic | 60 V (100 V transient while the TVS clamps) | R1 |
| Clearance, 51–100 V, IPC-2221B Table 6-1 | internal B1 0.1 mm; external uncoated B2 0.6 mm; external coated B4 0.13 mm | IPC-2221B, quoted |
| Fabrication | JLCPCB 6-layer, 1.6 mm, 2 oz outer | docs/architecture.md, hardware/fab/README.md |
| Inner copper weight | 70 µm (2 oz) on all six layers, 1.60 mm board | DECISION 11 Dec 2026 (O5 closed): JLCPCB sets one weight for all inner layers; block 01 |

Which areas get conformal coating decides whether external 60 V gaps need 0.6 mm or 0.13 mm. docs/thermal_layout.md
names the power stage and gate drive. The 12 V buck and TVS area is not named. That is open item O6, and it bears
directly on the clearance fix.

## 2. Operating points every block is checked at

| Point | Bus | Phase current | Duration | Used by |
|---|---|---|---|---|
| P1 continuous | 48 V and 60 V | 20 A rms (28.3 A amplitude) | until the 100 °C cutoff | 01, 03, 04 |
| P2 peak, running | 48 V and 60 V | 80 A amplitude, or 113 A if rms (O1) | 2 s | 01, 03, 04 |
| P3 peak, locked rotor | 48 V and 60 V | one leg 80 A DC (113 A if rms) | 2 s | 01, 02, 04 |
| P4 low bus | 12 V | any | continuous | 02, 05, 06 |
| P5 surge | hot plug of 60 V through 2 m of lead; regenerative braking | | transient | 03, 05 |
| P6 cold start and power-up | 0 → 60 V | 0 | | 02, 05, 06, 07 |

## 3. Open items (the owner decides these)

| # | Question | What depends on it | Current working value |
|---|---|---|---|
| O1 | Is MAB's "80 A" an rms or an amplitude (DC) figure? | Now only the benchmark comparison: the peak is derated (11 Dec decision) | both checked; the worse one governs |
| O2 | Highest ambient around the board | every 85 °C-grade part, thermal margins | closed: 40 °C, DECISION 11 Dec 2026 (change list D10) |
| O3 | The separate heat sink: pad, housing, K/W | the derated peak and continuous ratings | DECISION 11 Dec: designed later. Until then the board has no continuous rating at 40 °C: block 01 (corrected 13 Dec 2026) gives 0 A rms in free air. Needed: ≤ 3.75 K/W for 20 A rms at 60 V |
| O4 | Which motors the board must drive | ripple, loop gains, regenerated energy | the four CubeMars examples |
| O5 | Inner copper weight: 1 oz or 2 oz | copper current capacity, stack-up, cost | closed: 2 oz (70 µm) on all six layers; JLCPCB sets one inner weight; stack-up 1.60 mm, DECISION 11 Dec 2026 (01) |
| O6 | Which areas are conformally coated | external clearance for 60 V nets (0.13 or 0.6 mm) | closed: power stage and gate drive only; 0.6 mm elsewhere, DECISION 11 Dec 2026 (D5, D10) |
| O7 | Is a 60 V pre-charge / inrush limiter part of the system? | TVS margin, DRV8353 VDRAIN slew limit | closed: the PDS provides it (≤ 64 V, ≤ 2 V/µs per board; ≥ 2.0 Ω or a ≥ 200 µs ramp), DECISION 11 Dec 2026 (D7) |
| O8 | Does the DRV8353's 2 V/µs VDRAIN slew rating apply to switching ringing? (ask TI) | the VDRAIN filter R82/C76 | read as hot-plug only, ASSUMED (02) |
| O9 | SHx − VDRAIN at low-side turn-off, 60 V / 80 A | driver abs-max margin | measure on the first board; limit 10 V for 200 ns (02) |
| O10 | At 60 V, derate phase current with bus voltage, or add bus capacitance? | TVS conduction from bus ripple at high-speed, reactive-current corners | closed, DECISION 13 Dec 2026: firmware caps the current amplitude at every bus voltage, from block 03's complete worst case. The cap falls below the 51 A clamp at a 49.7 V reading; 29.5 A at 55 V, 12.5 A at 60 V. 20 A rms is therefore available up to about a 55 V reading. (First closed on 11 Dec with 22 A at 60 V above 55 V only.) More capacitance needs 29.4 µF vs 15.6 µF fitted (21.9 µF with the 3.3 µF part), and the 3.3 µF swap gives only 31 A (03) |
| O11 | Current-measurement accuracy requirement | calibration, shunt and CSA choice | closed: ±(1.7 A + 2.0 % of reading) after zero- and gain-cal, ±(1.7 A + 6.5 %) after zero-cal only, DECISION 11 Dec 2026 (04) |
| O12 | Usable modulation: R4 (was 95 %) vs the A/C duty cap of two low-side shunts | top speed at a given bus | closed: 90.8 %, R4 updated (04) |
| O13 | Firmware undervoltage trip | bridge shutdown at low bus | closed: trip 11.2 V, restart 11.7 V, 1 ms debounce, with a one-point VBUS calibration; a worst-case board is covered by D8 (02) |
| O14 | Current-loop rate: MD80's 40 kHz vs one loop per 50 kHz PWM period | CPU budget, control bandwidth | closed: one loop per PWM period, 50 kHz; 7.0 µs budgeted (35 % CPU), to be measured on hardware (07) |

## 4. Files

- `calc/requirements.py`: every number above.
- `calc/out/requirements.json`: the inputs with tags and sources, and the derived points, for the block scripts.
- `calc/out/req_numbers.tex`: the same numbers as LaTeX macros for the block PDFs.
