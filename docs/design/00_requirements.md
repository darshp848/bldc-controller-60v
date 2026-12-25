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
| What counts toward the 10 A | DC and switching ripple together, √(I_DC² + I_ripple²), in every mode, braking included; if boards were chained, the current of every board fed through the connector | DECISION 22 Dec 2026 (D18) |
| Supply lead, loop inductance | 0.3 µH or more (0.23 m at 1.30 µH/m, 0.6 m at 0.50 µH/m). The firmware's lead setting (0.3, 0.5 or 1.2 µH) must not be above the real lead's value; 0.3 is the default | DECISION 22 Dec 2026 (D18: short leads allowed, with a lower current limit); values CALC, block 03 §Connector current |
| Supply end of that lead | **Each board has its own lead to the supply; no board gets its power through another board's J2.** The supply end is a battery, or has 150 µF or more of low-impedance capacitance (100 µF calculated; 150 µF less 20 % tolerance is 120 µF, and the rest covers bias, temperature and age). Never a small ceramic or film capacitor alone. The 1.2 µH setting needs that capacitance whenever more than one board shares the supply. Reason: a small capacitance at the far end, such as a second board's bank, is in series with this board's bank and resonates with the lead near 100 kHz, twice the PWM frequency: two 13.7 µF banks give 6.85 µF, and 0.37 µH makes 1/(2π√(LC)) = 100 kHz. Results: table below | CALC, 22 Dec 2026, block 03 §Connector current, `sim/connector_supply_end.py`; change list D31 |

Largest connector current when the firmware holds its limit, A rms, against the 10 A. Least damping, calculated, not measured:

| Supply end | 0.3 µH setting | 0.5 µH | 1.2 µH |
|---|---|---|---|
| Own lead; battery, bench supply or 282 µF distribution board; 0 to 6 other boards on it | 9.41 | 9.70 | **11.05**, only with a bare battery and exactly one other board (9.61 with nominal damping). 9.78 at most otherwise |
| Battery and one capacitor of 100 µF or more | 8.49 | 9.83 | 9.17 |
| Battery and one capacitor of 10 to 68 µF | **32.2** | **26.8** | **20.4** |
| Fed through another board's J2 | **33.3** | **14.6** | **15.7** |

Not run: several boards switching at once on one supply, and batteries over 3 µH.

The board must run the motor over the whole 12–60 V range. Below some bus voltage the gate drive and the motor
voltage available both fall. Block 05 works out where, and whether that has to be a reduced-performance mode.

The connector limit caps the power that can reach the board:

$$P_{in,max} = V_{bus} \times I_{in}$$

which is **120 W at 12 V, 480 W at 48 V, 600 W at 60 V**. That is the connector's rating with no ripple. What the firmware allows is lower,
because the 10 A covers DC and ripple together (D18). CALC, unity power factor, $\hat I$ the phase amplitude and M the modulation:

- $I_{DC} = 0.75\,M\hat I$ and $I_{ripple} = \hat I\,(k_0 + k_v M/2)$, with block 03's coefficients for the lead setting.
- 0.3 µH (default): $k_0$ = 0, $k_v$ = 4.10, so $\hat I \le 10/(M\sqrt{0.75^2+2.05^2}) = 4.58/M$ A.
- 0.5 µH: $k_0$ = 0, $k_v$ = 1.70, so $\hat I \le 10/(M\sqrt{0.75^2+0.85^2}) = 8.82/M$ A.
- 1.2 µH: the 8.4 A DC limit (block 03) is what binds at speed.

| Lead setting | Largest DC input | Power at 48 V | Power at 60 V |
|---|---|---|---|
| 0.3 µH (default) | 3.4 A | 165 W | 206 W |
| 0.5 µH | 6.6 A | 318 W | 397 W |
| 1.2 µH | 8.4 A | 403 W | 504 W |

The firmware aims 1.5 % lower than these. The bus-ripple cap (O10) can be lower still near 60 V.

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

The 2 s limit was about 34–41 A as built, and 42–51 A with thermal-via arrays under the FETs. **Since D37 (24 Dec 2026, gate currents
100/100 mA) it is 24–29 A and 31–37 A.** The owner's answer:
the target motors have poor cooling too and will not run the peak either, so the board is derated and a separate
heat sink is designed later.

So **80 A for 2 s stays the MD80 benchmark, not a board requirement**:
- **The board's peak rating** is the 2 s limit block 01 derives with the via arrays.
- **Firmware must enforce it.** The FET thermistor is too slow to see a 2 s event, so the first plan was a
  junction-temperature estimate. That is not implemented (review 13 Dec 2026, F09 / M1). In its place the firmware clamps
  the peak to block 01's duty-0.9 2 s limit with the via arrays, 34.8 A at a 48 V
  bus falling linearly to 31.8 A at 60 V (45.0 / 42.4 A until D37), and a 2 s timer then holds the command to a continuous level (owner,
  13 Dec 2026).
- **Those currents are for a board that starts at 40 °C.** On a warmer board the firmware scales them down with the FET
  thermistor TH1 (22 Dec 2026):

  $$I_{peak}(T) = I_{peak}(40\,°C) \times \mathrm{clamp}(1 - 0.0075\,(T_{TH1} - 40),\ 0,\ 1)$$

  Specification, two rules since D37: after 2 s the junction is at or under 150 °C at the nominal gate current, and at or under 175 °C with a gate
  current 30 % lower (TI gives no tolerance, ASSUMED). The second one binds. The slope is block 01's own (section "The 2 s limit from a warmer board"): the
  allowed current falls by at most 0.00740 per K up to 95 °C (0.0072 was used until D37).

  | TH1 at the start | Scale | Peak at 48 / 60 V | Junction after 2 s | With the gate current 30 % low | Without the scale |
  |---|---|---|---|---|---|
  | 40 °C | 1.000 | 34.8 / 31.8 A | 144 / 143 °C | 175 / 175 °C | 144 / 143 °C |
  | 60 °C | 0.850 | 29.6 / 27.0 A | 144 / 144 °C | 168 / 169 °C | 168 / 167 °C |
  | 80 °C | 0.700 | 24.4 / 22.3 A | 145 / 147 °C | 164 / 166 °C | 190 / 189 °C |
  | 95 °C | 0.588 | 20.4 / 18.7 A | 148 / 149 °C | 163 / 165 °C | 206 / 204 °C |
- With a heat sink fitted a tab can be up to 54 K hotter than TH1 reads, so this slope must be derived again when the sink is
  designed (O3; block 01, section "TH1").
- **O1 matters less:** a derated peak sits well under both readings.

**Holding still (added 22 Dec 2026, change list D35).** The 20 A rms rating is for a turning motor. At standstill one phase carries the full
amplitude all the time. Specification: junction at or under 150 °C. Rule:

$$I_{hold} \le 0.50 \times I_{cont}, \qquad 0.50 \times 28.3\ \text{A} = 14.1\ \text{A at the 20 A rms setting}$$

- It holds at standstill and whenever the motor turns so slowly that one phase carries the current for seconds.
- Reason: with a 2.0 K/W heat sink, 28.3 A held still gives a junction of 213–237 °C while TH1 reads only 75–79 °C, so
  TH1 does not protect it. For the same junction temperature the holding current is 0.537–0.585 of the turning one, 0.504 with a gate current 30 % low.
  0.50 is the smallest of these rounded down (0.60 until D37). At 14.1 A the junction is at most 135 °C with that sink (calculated).
- **28.3 A is the top of the firmware's continuous setting (register 0xE016).** So a held motor gets 14.1 A at most. This document asks for cooling up to
  20 A rms and no further: a higher setting needs a better heat sink than 2.0 K/W and a new calculation first.
- STUDY, heat solve of 22 Dec 2026 (block 01, section "TH1"; `docs/thermal_layout.md`). Not measured: `docs/bringup.md` step 36.
- The firmware limits a held or slow motor to 0.50 of the setting by a heat estimate for each leg, and lowers the 2 s peak after a
  load, never under its 2.5 A default. In simulation only, not tested on a board. Step 36 is the check that confirms it.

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
| Highest ambient inside the actuator | 40 °C | DECISION 11 Dec 2026 (O2 closed, change list D10) |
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
| Torque loop rate | 40 kHz | PUBLISHED. **Not met:** the firmware runs the current loop at 25 kHz (O14, 23 Dec 2026) |
| Torque bandwidth | 50 Hz to 2 kHz, adjustable | the MD80 has 50 Hz to 2.5 kHz (PUBLISHED). 2 kHz is this board's maximum: DECISION 22 Dec 2026 (D18). The firmware stops lower, at 1500 Hz, 500 Hz in the low-bus mode, and less for a motor of more than 400 µH (`docs/bringup.md`, Bandwidth) |
| Shortest low-side window on phases A and C | 2800 ns (1843 ns until D37) | CALC: block 04 (`\cswinFw`), the time the two low-side shunts need to give a settled sample, late trigger, G = 20, gate current 100 mA |
| Usable modulation | 86.0 % of the SVPWM linear limit on phases A and C | CALC from the window: block 04's duty cap (90.8 % until D37, 24 Dec 2026) |

Each PWM period must leave the low-side FETs of phases A and C on for the 2800 ns window, so the usable fraction of
the SVPWM linear limit is

$$m = 1 - t_{win} f_{pwm} = 1 - 2800\ \text{ns} \times 50\ \text{kHz} = 0.860$$

and the largest phase-voltage amplitude available is

$$V_{ph} = \frac{V_{bus}}{\sqrt{3}} \times m$$

- **6.0 V** at 12 V (6.3 V until D37)
- **23.8 V** at 48 V (25.2 V until D37)
- **29.8 V** at 60 V (31.4 V until D37)

These leave out the driver's dead time, which D37 raises to 712–1242 ns: another 1.71–2.98 V at 48 V that the firmware does not compensate (block 02).

At 12 V the board can only run a motor slowly or lightly. That is a property of the bus, not of the board.

### R5 Interfaces

| Interface | Requirement | Tag |
|---|---|---|
| CAN | CAN-FD at 1, 2, 5, 8 Mbit/s; daisy chain on two Micro-Fit connectors (CAN only: R1 does not allow power through J2); software-switched 120 Ω termination | PUBLISHED |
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

Which areas get conformal coating decides whether external 60 V gaps need 0.6 mm or 0.13 mm. The power stage and the gate drive are
coated. The 12 V buck and TVS area is not, so it keeps 0.6 mm (O6 closed, D5, D10).

### R9 Loss of control

**Decided by the design side on 22 Dec 2026. The owner may change it.** The review found that no requirement covered this.

> On a processor fault, halt, reset or clock loss the bridge turns off at once. On a lost command, or when a watchdog in the control loop acts, it
> goes to its documented safe output within the set timeout.

"Off" is all six FETs off. "At once" means by hardware or by the first action of the fault handler, not after a timeout.

| Event | Required | Firmware on 23 Dec 2026, by reading its source, not tested on a board |
|---|---|---|
| Processor fault | off at once | meets it: the fault handler first switches the PWM outputs off, then restarts the processor |
| Core lock-up, or the crystal stops | off at once | meets it: both act on the PWM timer's break input, in hardware |
| Debugger halts the core | off at once | meets it: the PWM timer stops with its outputs off. The independent watchdog is frozen during the halt |
| Reset | off at once | meets it by hardware: the MCU's pins become inputs and the driver's own pull-downs hold every gate off (block 07) |
| Main loop hangs | safe output within the timeout | meets it: after 20 ms all low sides on, or all six off where a short would pass the driver's own trip. The independent watchdog then resets the MCU after about 100 ms, and all six are off |
| Control interrupt stops | safe output within the timeout | meets it: after 1 to 3 ms all low sides on, or all six off where a short would pass the driver's own trip. A short goes to all six off 10 ms later. With the field weakened the low sides stay on |
| Lost command | safe output within the timeout | meets it at the default 200 ms. MAB protocol: brakes to a stop, 2 s at most, then ends the drive; without quick-stop settings it ends it straight away. The three low sides then go on where that is safe, and stay on while a load turns the shaft. Bring-up protocol: stops and reports a fault. **Not met if the host sets the MAB timeout to 0**, which switches it off |

What this costs: with all six FETs off, the winding current and a fast motor's back-EMF go into the bus through the body diodes. Block 03
gives the currents above which that passes 100 V. It is accepted for these events because after a processor fault nothing is left that could
hold a short.

Open for the owner: whether a command timeout of 0 stays allowed.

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
| O3 | The separate heat sink: pad, housing, K/W | the derated peak and continuous ratings | DECISION 11 Dec: designed later. Until then the board has no continuous rating at 40 °C: block 01 (corrected 13 Dec 2026) gives 0 A rms in free air. Needed since D37: ≤ 2.0 K/W for 20 A rms at 60 V, from the heat solve of the real copper (junction 147 °C, TH1 at most 90 °C). It was 3.75 K/W; with that sink the board now holds 15.5 A rms at 48 V and 13.6 A rms at 60 V. Holding still is limited to 0.50 of the continuous setting (R2, D35, D37) |
| O4 | Which motors the board must drive | ripple, loop gains, regenerated energy | the four CubeMars examples |
| O5 | Inner copper weight: 1 oz or 2 oz | copper current capacity, stack-up, cost | closed: 2 oz (70 µm) on all six layers; JLCPCB sets one inner weight; stack-up 1.60 mm, DECISION 11 Dec 2026 (01) |
| O6 | Which areas are conformally coated | external clearance for 60 V nets (0.13 or 0.6 mm) | closed: power stage and gate drive only; 0.6 mm elsewhere, DECISION 11 Dec 2026 (D5, D10) |
| O7 | Is a 60 V pre-charge / inrush limiter part of the system? | TVS margin, DRV8353 VDRAIN slew limit | closed: the PDS provides it (≤ 64 V, ≤ 2 V/µs per board; ≥ 2.0 Ω or a ≥ 200 µs ramp), DECISION 11 Dec 2026 (D7). That pre-charge acts when the PDS energises the bus, so no VBUS connector is mated with the supply side live, DECISION 19 Dec 2026 (D13) |
| O8 | Does the DRV8353's 2 V/µs VDRAIN slew rating apply to switching ringing? (ask TI) | the VDRAIN filter R82/C76 | read as hot-plug only, ASSUMED (02) |
| O9 | SHx − VDRAIN at low-side turn-off, 60 V / 80 A | driver abs-max margin | measure on the first board, `docs/bringup.md` step 34, item 6 (up to 34 A; no straight line beyond it); limit 10 V for 200 ns (02). In simulation it stayed under 10 V in every case (24 Dec 2026). The pins under ground, SHx and SPx, decide instead: change list §18 |
| O10 | At 60 V, derate phase current with bus voltage, or add bus capacitance? | TVS conduction from bus ripple at high-speed, reactive-current corners | closed, DECISION 13 Dec 2026: firmware caps the current amplitude at every bus voltage, from block 03's complete worst case. The cap falls below the 37 A clamp at a 53.0 V reading (51 A and 49.7 V until D37); 29.5 A at 55 V, 12.5 A at 60 V. 20 A rms is therefore available up to about a 55 V reading as far as this cap goes. The connector rule (R1, D18) is separate and lower at speed: 28.3 A amplitude needs M ≤ 0.16 at the default lead setting (4.58 / 28.3) and M ≤ 0.40 at the 1.2 µH setting (8.4 / (0.75 × 28.3)). (First closed on 11 Dec with 22 A at 60 V above 55 V only.) More capacitance needs 22.7 µF at the low corner vs 13.7 µF fitted (21.9 µF with the 3.3 µF part), and the 3.3 µF swap gives only 31 A (03) |
| O11 | Current-measurement accuracy requirement | calibration, shunt and CSA choice | ±(1.7 A + 2.0 % of reading) after zero- and gain-cal, ±(1.7 A + 6.5 %) after zero-cal only, DECISION 11 Dec 2026 (04). **One figure is open again, 22 Dec 2026:** the board copper at the shunts was missing from the error budget. With it, calibrated is 2.67 A at 51 A against 2.72 A allowed, still met with nothing to spare (3.20 A, not met, if the shunt's terminals drift on top of Bourns' figure). Zero-cal only is 5.29 A against 5.02 A, not met; 7.5 % in place of 6.5 % would cover it. Since D37 the peak is 37 A and the trip 49 A: calibrated 2.38 A against 2.4 A allowed, zero-cal only 4.29 A against 4.1 A, and at 20 A 3.07 A against 3.0 A. So every board gets the gain calibration (`docs/bringup.md` step 34, item 4) |
| O12 | Usable modulation: R4 (was 95 %) vs the A/C duty cap of two low-side shunts | top speed at a given bus | closed: 86.0 % since D37 (was 90.8 %), R4 updated (04) |
| O13 | Firmware undervoltage trip | bridge shutdown at low bus | closed: trip 11.2 V, restart 11.7 V, 1 ms debounce, with a one-point VBUS calibration; a worst-case board is covered by D8 (02) |
| O14 | Current-loop rate: MD80's 40 kHz vs one loop per 50 kHz PWM period | CPU budget, control bandwidth | changed 23 Dec 2026 (07): samples and trips at 50 kHz, current loop at 25 kHz, motion modes and limits at 4.17 kHz. The first answer, one loop per period in 7.0 µs, was far too low: the compiled code needs 8671 to 9305 cycles and a period has 3200. By count the longest control step now takes 65.7 % of its 28.09 µs with field weakening off. With it allowed it takes 71.2 %, or 80 % when the second fast interrupt cuts into it, over the 75 % aimed at (99.3 % at the high bound) and the CPU load is 59 to 62 %, 65.2 % at most. To be measured before a motor is connected (`docs/bringup.md` steps 24, 27). **Open for the owner:** the MD80's 40 kHz is not met |
| O15 | Branch fuse in the cable from the PDS to each board: part, current rating, melting I²t | protection of the 10 A connector and the cable when a board shorts or the supply is reversed; the board has no fuse (D14) | open, 19 Dec 2026. Bounds: ≤ 10 A (R1 connector limit), ≥ 60 V DC (R1), carries one board's 8.4 A DC input limit (block 03), interrupts the source's short-circuit current. A 10 A fuse at 8.4 A is 84 % loaded, so either the part or the input-current limit has to give (09_change_list §9). It must also carry a bus current of about 20 A for a few milliseconds without opening: the firmware's simulated torque step at low speed (D18) |
| O16 | Two inputs of the copper heat solve are assumed, not fab data: plated via wall 20 µm, FR4 thermal conductivity 0.30 W/mK | the phase A low-side source copper (Q2 → RS1) against the 10 K floor. Final board: 9.99 K at these values (9.62 K on a 0.05 mm grid), 10.49 K at 18 µm (10.11 K), 10.69 K at 0.25 W/mK, 11.21 K with both. Phase C stays under 10 K in every solved case, 9.59 K at most | open, 20 Dec 2026. On 20 Dec the owner accepted phase A as it was then (D15: 9.86 K, 10.35 K at 18 µm, 10.54 K at 0.25 W/mK). The final board is 0.13–0.15 K higher. The design side carries D15 over on that basis, **open for the owner** (D34, change list §17). JLCPCB publishes an average hole plating of 18 µm for its boards (capabilities page) and no minimum, so at the published average phase A is over the floor by 0.1 to 0.5 K. Needed to close: the fab's minimum hole-wall plating for this order and the laminate's conductivity, or a temperature measurement on the first board. The 10 K floor is itself provisional |
| O17 | Short supply leads and the 10 A connector rule (D18) | how much motor current the firmware may allow | closed, 22 Dec 2026: short leads are allowed and the firmware limits current for them. Its default setting covers every lead from 0.3 µH **when each board has its own lead and the supply end is a battery or has 150 µF or more of low-impedance capacitance** (R1; block 03). The 1.2 µH setting needs that capacitance whenever more than one board shares the supply. A board fed through another board's J2 breaks the limit at every setting, so that is not allowed. The sweep behind this finished on 22 Dec 2026 (`sim/connector_supply_end.py`). A higher setting needs the lead's measured loop inductance |
| O18 | Is the current sample settled at the ADC trigger with the driver's real dead time? | current accuracy near the duty cap of phases A and C | open, bench item (04). Redone with D37: the output is settled 2540 ns after the timer edge typical and 2963 ns at the largest gate charge, the sampling ends at 3000 ns (trigger 2625 ns). With a gate current 30 % low it would be 3488 ns and the reading 9.5 % too high. Also look for a second pulse 0.7–1.1 µs after the gate starts (driver charging current through SPx) |

### Requirements not met, or with no check yet

From the review of 22 Dec 2026. Nothing here is new design work; it says where the board or its tests stop short of section 1.

| Requirement | State |
|---|---|
| R1, 10 A with one board fed through another | not met at any lead setting, calculated 14.6 to 33.3 A rms, so not allowed (O17). R5's daisy chain is for CAN only |
| R1, 10 A with several boards switching at once on one supply | not calculated. Each run had one board switching |
| R1, 12 V start-up | the worst corner has no margin (accepted, D8). Bench check only |
| R2, 20 A continuous without cooling | not met: 0 A rms in still air at 40 °C. Needs 2.0 K/W or less at 60 V since D37 (O3) |
| R2, holding still at the continuous amplitude | not met, even with a 2.0 K/W heat sink: junction 213–237 °C at 28.3 A, and TH1 does not see it. Limited to 0.50 of the setting (D35, D37). The firmware does this in simulation, not tested on a board; `docs/bringup.md` step 36 confirms it on the bench |
| O11, current accuracy without the bench gain calibration | not met on paper: 4.29 A against 4.1 A at 37 A, 3.07 A against 3.0 A at 20 A. The gain calibration is needed on every board (`docs/bringup.md` step 34, item 4) |
| R2, junction-temperature estimate | not implemented. A bus-voltage clamp, a 2 s timer and the TH1 scale stand in for it |
| R2, 80 A for 2 s | benchmark only, by decision |
| R3, no sooner to 100 °C than the MD80 | not met without a heat path. Never met at MAB's 78 A point (block 01) |
| R4, torque loop rate of 40 kHz | not met: 25 kHz, and 1500 Hz of bandwidth at most against the 2 kHz of R4 (O14, 07) |
| R5, CAN-FD at 8 Mbit/s on a chain | calculated for one node only. No test with a cable and several boards is written |
| R5, AUX 5 V, AUX1, AUX2 | calculated. Only the 5 V limiter has a bring-up step |
| R8, coating | inspected under UV after coating (`docs/bringup.md` step 32) |
| R9, loss of control | the firmware meets it on paper at its default settings. None of it has run on a board. One gap: the host can switch the command timeout off (R9) |

## 4. Files

- `calc/requirements.py`: every number above.
- `calc/out/requirements.json`: the inputs with tags and sources, and the derived points, for the block scripts.
- `calc/out/req_numbers.tex`: the same numbers as LaTeX macros for the block PDFs.
