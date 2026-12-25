# Bring-up procedure, rev C

**Parts 6 and 7 cannot be finished yet.** Steps 36 and 37 need a heat sink, and it is not designed (O3).

**The host script exists, but it has never run on hardware.** From step 19 on this guide uses `tools/md_bench.py` of the
firmware repository. It talks through MAB's CANdle or through another CAN-FD adapter ("Host tools" below). It is tested
against the simulated drive only. Its way through a CANdle has passed with a CANdle made of test code, and its way through
python-can on a virtual bus, which is a CAN bus inside the computer. It has never run on a real CANdle, on an adapter or on a
board.

**State of the firmware, 25 Dec 2026. This guide is for commit `74d280f` of the firmware repository, or a later one that
follows it.** It sets the slower gate currents of change list D37 and the limits that go with them: 100 mA on and off, 2 s
peak 34.8 A at 48 V and 31.8 A at 60 V, over-current trip at 49 A, and half of the continuous current for a held motor. **Put
no motor current through this board with an older commit.** The new gate currents came with `e42982f` ("batch AD" in this
guide). The commit before that, `f2e1f6e`, still switches with 150 / 300 mA and allows 45 A. In simulation a pin of the gate
driver (SHx) then goes to -11.3 V or lower, and its limit is -10 V. What else a user notices against `3842a34`: **a disable
now shorts the windings instead of letting the motor go** ("What a disable does" below), the encoder calibration takes 27 s
and turns the motor's shaft by more than a whole turn (step 31, item 3), and the host script has the words `clear` and
`disable` and the check `magnet`. A disable that comes while a load is just being taken over from the short puts it back on
the short ("What a disable does"). The continuous current 0xE016 can only be written with the drive off, and a message that
is answered with an error starts nothing. The firmware is meant for the bench steps below, in their order, with the motor
unloaded first. **Nothing has run on hardware yet.** Its interrupt times are counted from the machine code, and its behaviour
is simulated. **Put no load on it that can fall until steps 1 to 36 have passed and the supply is a battery.** Part 7 is the
first part with such a load.

What has been checked on a computer. Each line says on which source:

- **Random drives in simulation, on the older source `e2bbef9`:** 3600 drives, four failures. Three shorted the motor without
  a cause, and one tripped on over-voltage while it lowered a load slowly.
- **Large random test in simulation, on the final source:** 450 jobs, 443 passed. They tried 30,694 random cases: random
  commands, and random motors and loads. Separate jobs test the test itself: errors were put in on purpose, and all were
  caught. Of the seven jobs that failed, five were expected: they are limits that are already known, or the test pushes the
  shaft harder than a motor could. The other two are one new limit, a stop just after a full torque step, here with a machine
  on the shaft (see the rules below).

  The checks for a load that a stop drops were too loose at first, so all 450 jobs were run again with corrected ones. The
  result was the same: 443 passed, with the same seven failures. These checks still skip some stops, so about 6,600
  controlled stops and 53,000 stops at once were also counted directly. None let a load go where the firmware's own
  rule allows it to brake, apart from faults of the gate driver, which switches everything off by itself. The count does not
  show that the rule is right for a real motor.

- **Tests on a PC, of the final source:** among others 6914 checks of the CAN protocol and the motion modes, 561 of the
  drive, 1191 of the start-up and the supervision, 131 of the whole firmware over simulated CAN messages, and 270 of
  `md_bench.py`. All passed.
- **Formal proofs of the program code.** Here a program checks a stated rule for every input that the rule allows, not for
  samples. All 74 jobs for the firmware, all 83 for the encoder calibration and all 98 for the control core, the part that
  calculates the motor voltage, gave the expected verdict. Not all ran on the final source: where the code that a job checks
  has not changed since, the older run counts. As a test of the proofs, 73 copies of the firmware were broken on purpose, and
  all 73 were caught. A proof covers only the rules that were written down, and it stands on assumptions, for example about
  the sensors. It says nothing about the board.

**Simulated and proved on a computer only. Nothing is measured.**

For one assembled board, from the bench inspection to a motor turning at low voltage. No board has been built yet, so every
expected value comes from the design record or a datasheet. "Block 05" means `docs/design/05_supply_12v.pdf`, and so on.
DRV8353F values are from TI SLVSFV1B. Values marked ESTIMATE have no derivation behind them: treat them as a first guess, not
a limit of the design. Write the measured value next to each step.

The firmware's numbers are not measured either. "By count" means counted from the machine code. "In simulation" means a
simulated joint: 9 Nm behind a 9:1 gear, motors of 0.03 to 0.1 ohm, unless the step names another motor.

**Rules for the whole procedure**

- **Stop at the first step outside its limit** (step 37 has its own stop rule). Turn the supply off, wait 15 s, check that
  VBUS is under 1 V at C5, then look for the cause. Below the buck's turn-off voltage only the two dividers discharge the
  bus: 54 kOhm x 55 uF = 3 s time constant. With a capacitor at the supply's terminals (steps 31 and 35) 15 s is not enough:
  measure at that capacitor and at C5, and wait until both are under 1 V. C5 stays bare in step 32.
- **Never plug or unplug J1 / J2 with the supply on.** Connect with the output off, then turn the voltage up (change list
  D13).
- **A battery cannot be turned up, so it needs a switch and a pre-charge resistor.** Connect it with the switch open. Close
  the switch through 2.0 Ohm or more, wait until VBUS is steady, then bridge the resistor, and only then switch the board's
  bridge on. Without the resistor the bus passes 100 V already at 48 V (block 03, "Hot plug and the pre-charge requirement").
- **An uncoated board stays at or below 30 V.** Its 60 V nets are 0.2 mm apart, and IPC-2221B asks 0.6 mm uncoated above
  30 V. Coat it (step 32) before step 33.
- **First power-up of each session: let the board cool to room temperature first.** The FETs turn on at a lower gate voltage
  when hot, so a rising bus has the most margin against turning one on when the board is cold.
- **The board gets its own lead, straight from the bench supply or a battery, at least 0.6 m long.** That is 0.3 uH for two
  wires tied together (0.50 uH/m); 0.23 m is enough for loose wires (1.30 uH/m). The firmware sets the largest current by the
  lead, and it cannot measure it. Leave its lead setting 0xE01F at 0, which is right from 0.3 uH up. 1 is for 0.5 uH or more
  and 2 for 1.2 uH or more. A setting above the real lead lets more than 10 A through the connector. Do not feed it through
  another board's J2, and do not add a small ceramic or film capacitor at the supply end: it can resonate with the lead and
  overload the connector (`docs/simulation.md`, wiring rule). The electrolytics of steps 31 (150 uF or more) and 35 (1000 uF)
  are large enough and are allowed. **A supply that takes no current back, such as most bench supplies, needs one of them as
  soon as a motor turns.** It stands at the supply's end of the leads, not at the board. In simulation such a supply rang
  after a dip, the bus rose to 1.17 times the voltage that the firmware had taken for the supply's own, and 10 uF at the
  supply's end was enough to prevent that. This guide asks for 150 uF or more because of the resonance.
- **The board has no fuse and no reverse-polarity protection.** Put a 1 A fuse in the positive lead up to step 32. Steps 33
  to 37 change it. **Every fuse named in this guide must be rated for 60 V DC or more.** A car fuse for 32 V or 58 V is not
  enough: when a fuse melts, a spark (an arc) carries the current on for a moment, and above its rated voltage the fuse may
  not put it out. Its breaking capacity, the largest current it can switch off, must be higher than the short-circuit current
  of the supply or battery.
- **Never put a drill, a second motor or another machine on the shaft of a motor that is connected to the board. With nothing
  on the shaft keep the torque limit small** (maxTorque, 0x112). A bare motor speeds up so fast that the firmware sees the
  speed about a millisecond late. If the drive ends just after a full torque step, it can short the windings although the
  motor is already too fast for that. In simulation, with steps to 37 A at 48 V, up to 104 A flowed in the short, and the
  gate driver can switch off from 96 A on. If it opens the bridge then, the bus goes to 75 to 79 V. With a machine that jolts
  the shaft it went to 82 to 90 V. Nothing of this is measured.
- **A load that can fall needs a mechanical holding brake that closes by itself when its power is lost.** A stop under the
  load does not replace it: a stop only limits how far the load falls. For the tests of step 37 a soft stop that can bear the
  fall is the least. **Nobody under the arm, at any time.**
  - *Shorted windings do not hold a load.* They only make it sink more slowly, after a disable too. With a blown fuse, a dead
    gate driver or a loose phase wire not even that works: the load falls.
  - *The short's braking torque has a limit.* At rest it is zero. It grows with the speed up to a highest value and then gets
    smaller again. The highest value at the motor's shaft is 0.75 x pole pairs x (flux linkage)^2 / inductance of one phase.
    A load that needs more than that highest value runs away, although the windings are shorted.
  - *With the bridge open, a fast fall can also raise the bus voltage.* The turning motor is a generator. When its voltage is
    above that of the bus, current flows back through the FETs' body diodes, and the gate driver cannot stop it.
  - *The drive can short the motor although nothing is wrong,* and the short is weaker than the drive. In simulation 1 of
    20,000 random cases lost its load that way: the drive could hold 0.97 Nm at the motor, the short only 0.67 Nm.
  - *This board has no brake output,* and neither has its firmware. (MAB's MD80 can switch a brake at an AUX pin.) A brake
    needs its own switch, controlled by the host. Industrial drives close the brake first and take the motor's torque away
    only after that (Copley's CANopen manual, for example, has a delay for it, "Motor Brake Delay"). You have to keep that
    order yourself.
- **Hold a load only while the bus is above 20 V, measured with the load on it.** On a low bus the gate driver gets less
  voltage, and its own trip opens a short sooner: at 37 A on a 12 V bus against 96 A from about 22 V up (calculated, lowest
  values, hot FET). When it opens the bridge the load falls.
- **Slow the motor down before you stop it.** A disable, Enter in `hold` and a lost link short the windings, and at speed
  that brakes hard ("What a disable does" below).
- Temperatures below are for still air at 25 C, no fan. In another room add the difference to the expected value and to the
  stop.
- **Only one connection to mains earth.** The scope's probe grounds are tied to mains earth. A laptop on its charger, and
  some supplies, are too. Join two of them through the board and current flows through the thin grounds of a USB, debug or
  CAN cable.
  - Use a supply whose minus is not tied to earth: the meter reads open from minus to the earth pin, and any link between the
    two is taken off.
  - Run the laptop from its battery, with no mains-powered screen, dock or network cable, or put a USB isolator in the USB
    cable. Power the Raspberry Pi from an isolated adapter or a power bank.
  - The scope is then the only earth. Put all its ground springs on the board's ground, never on two different nodes.
  - **Connect the supply's minus lead first and take it off last.** Put no switch and no fuse in it. If it opens, the whole
    supply current goes back through the CAN or USB cable.
- **The debug probe must never supply 3.3 V.** J6 pin 1 is for sensing only. Power the board from J1.
- Keep the board on insulating standoffs, unmounted, with no magnet, no motor and no CAN cable, until a step says otherwise.
- Wear eye protection whenever the bus is above 30 V or a FET is switching. 60 V DC can hurt: hands off a live board.
- Probe VBUS, phase and high-side gate signals with a differential probe rated for 100 V or more, or with two scope channels
  subtracted. Never clip a ground lead to a phase. Use a ground spring, not a long clip lead.
- Never push current from a second supply into a phase while the gates are off. It flows in a FET's body diode and overheats
  it (step 34).

**Instruments**

| Name | Need |
|---|---|
| PSU | 0-60 V, 3 A, adjustable current limit, output switch, no overshoot at switch-on. Step 34 with a motor as the load needs up to 7.4 A at 26 V |
| Three inductors | in star, as the load in steps 34 and 36: alike, at most 80 mOhm each, not saturated at 40 A (at 25 A step 34, item 6, ends at 25 A), 15 A continuous for step 36. About 100 uH, ESTIMATE |
| Battery | for step 37: 26 V when empty, never under 20 V with the load on it, 48 V at most when full, not full at the test, with a stated charge current (step 37, item 3), a switch, a fuse for 60 V DC or more and the pre-charge resistor of the rules above |
| Capacitors at the supply | electrolytic, 80 V or more: 150 uF for step 31, 1000 uF for step 34, item 6, and step 35. One 10 kOhm resistor, 1 W, rated for 100 V or more, across whichever is fitted |
| LCR meter | for the motor's inductance |
| DMM | 4.5 digit, with diode test; a second one helps |
| Scope | 200 MHz or more, 4 channels, 10x probes with ground springs. **500 MHz or more, scope and probes, for step 34, item 6** |
| Diff probe | 100 V or more, 100 MHz or more. For step 34, item 6, 500 MHz or more, or two equal 10x probes of 500 MHz or more, subtracted |
| Current probe | DC clamp, 30 A, 1 % or better |
| Reference shunt | 1 mOhm, 0.5 %, only to check the clamp (step 34, item 4). It cannot be read in a phase lead |
| Thermal camera | or a thermocouple under 0.2 mm; step 36 needs the thermocouple |
| SWD probe | with a Tag-Connect TC2030-CTX-NL cable |
| CAN-FD interface | 1 Mbit/s or more: MAB's CANdle (the Pi HAT or USB), or an adapter that python-can supports: a CAN-FD HAT on a Raspberry Pi (socketcan), PCAN-USB FD, Kvaser, a gs_usb adapter |
| Microscope, UV lamp | 10x or more; the lamp for the coating |

**Where to probe** (the board has no test points; these are bare component pads, checked against the board of 22 Dec 2026)

| Signal | Pad | Side | Signal | Pad | Side |
|---|---|---|---|---|---|
| VBUS | C5 pad 1 | top | GND | C5 pad 2 | top |
| +16V | C10 pad 1 | top | VCC of U1 | C3 pad 1 | bottom |
| +5V | C70 pad 1 | top | +3V3 | C64 pad 1 | top |
| +3V3A | C16 pad 1 | top | +5V_AUX | C80 pad 1 | top |
| SW12 (U1) | R8 pad 1 | top | SW5 (U2) | L2 pad 1 | bottom |
| VDRAIN | C44 pad 2 | bottom | VCP | C44 pad 1 | bottom |
| VGLS | C45 pad 1 | top | DVDD | C46 pad 1 | top |
| DRV_EN | R42 pad 1 | bottom | nFAULT | R40 pad 2 | bottom |
| SOA / SOB / SOC at the MCU | C48 / C49 / C50 pad 1 | top | VBUS_SENSE | C4 pad 1 | bottom |
| Phase A / B / C | J10 / J11 / J12 | both | NRST | J6 pad 3 | top |
| High gates A / B / C | Q1 / Q3 / Q5 pin 4, against the same FET's pins 1-3 | top | Low gates A / B / C | Q2 / Q4 / Q6 pin 4, against the same FET's pins 1-3 | top |
| TEMP_FET | C32 pad 1 | top | TEMP_MOTOR | C75 pad 1 | top |

The bottom pads and J6 cannot be reached once the board is mounted. Finish steps 1 to 29, and items 1 to 3 of step 30, before
mounting it. The coating of step 32 covers the gates, the phases, C44 and C45. It must leave R40, R42, C32 and C48-C50 bare,
because later steps need them: they are 5.7 mm or more from the nearest 60 V copper on their side (measured on the board
file).

**CAN cable and speed.** Use 1 Mbit/s, the default, for this whole guide. Go faster only when everything works.

- Lay the bus as one line, with a 120 Ohm resistor at **both ends** and none in between. This is the termination: it keeps
  the signal from being reflected at the end of the cable. One is at the CAN interface, the other is the board's own switch
  (0xE015, step 19), on the last board only.
- Keep the stubs short. A stub is a side branch from that line to one board.
- The data sheet of the board's CAN chip (TI TCAN1044A-Q1, page 1) names 5 Mbit/s for networks. 8 Mbit/s is possible only in
  "simpler networks".
- **We have checked no cable length and no number of boards, at any speed.**

**What may be connected to J3, J4 and J5** is in `docs/mechanical.md`, "Signal levels at J3, J4 and J5". In short: 3.3 V
logic only, nothing that drives a signal while the board is off, and nothing that drives J4 pin 4. **On AUX1 this board is
not 5 V tolerant, the MD80 is.**

**Host tools.** This guide uses `tools/md_bench.py` of the firmware repository. It reads and writes every register. In the
steps, `status` or `write NAME VALUE` stands for the whole line.

- **With MAB's CANdle:**
  - Once: build the small program `tools/candle_link` on the Pi, against MAB's CANdle-SDK. The lines are in the firmware
    README, section "Bench script". For the Pi HAT switch SPI on in `raspi-config`. The user needs access to the device: the
    group `spi`, or for USB a udev rule or `sudo`.
  - The HAT: `python3 tools/md_bench.py --interface candle --channel spi status`
  - A CANdle on USB: `python3 tools/md_bench.py --interface candle --channel usb status`
  - **Close candletool first.** Only one program can use a CANdle at a time. On SPI nothing keeps candletool out, and the two
    would spoil each other's messages.
- **With SocketCAN or another adapter** (it needs python-can):
  - Once after each start of the Pi: `sudo ip link set can0 up type can bitrate 1000000 dbitrate 1000000 fd on`
  - Then: `python3 tools/md_bench.py --interface socketcan --channel can0 status`

| Command | What it does |
|---|---|
| `list` | all registers: address, type, name. A register can be given by its name or by its address |
| `status` | faults, mode, position, bus, temperatures, interrupt times, and the meaning of 0xE024, 0xE025, 0xE028 and 0xE02B |
| `read NAME ...`, `write NAME VALUE` | `write` reads the value back and compares it |
| `watch NAME ... --file F` | registers to a CSV file |
| `magnet --load L --speed S --bus V` | calculates whether an encoder magnet that is off centre can take the torque away from your heaviest load. It only reads, and nothing turns. See step 37, item 6 |
| `bridge0` | bridge on at zero voltage. Enter ends it, with a disable. All six gates are then off |
| `openloop voltage D Q HZ`, `openloop current D Q HZ` | the test modes without the encoder. New values: type D Q HZ. Enter ends it, with a disable. All six gates are then off |
| `hold velocity X`, `hold position X`, `hold torque X` | a drive that is kept running. A number is a new target, `motorVelPidKp X` a new gain. Enter, Ctrl-C and a lost link stop all messages **without a disable**. The word `disable` sends a disable at once, without a question. After Enter the program stays open and silent: `catch` catches the load again, `clear` clears the errors and warnings once and shows 0xE024, `quit` ends the program. In `hold velocity` the line `magnet LOAD BUS` is the second magnet check (step 37, item 6) |
| `catch velocity` | the same catch as a command of its own, when no `hold` is open. Then it goes on as `hold` |

- What switches the bridge on asks for `yes` first.
- `hold` and `catch` refuse to start with both velocity gains at 0 (except `hold torque`), with bit 31 of configStatus or the
  8 in 0xE028 set, or with a command timeout under 100 ms. `hold velocity X --free` accepts bit 31: it is only for a shaft
  without a load. The 8 is only worked out while a drive runs, so they also watch it then: they warn and go on, because
  stopping would let the load go.
- **One program at a time, with every adapter.** A read by any other program, `watch` too, keeps a drive running whose own
  host has gone silent. So end `hold` with Enter and `quit` before the next command, and wait until 0xE024 reads 0. A second
  empty line also ends it.
- **If you write your own host program,** three things about its messages. A message (a CAN frame) can carry several
  registers.
  - *A message that is answered with an error starts nothing:* no enable, no calibration and no open-loop test. But the
    registers before the refused one stay written, targets and limits too. So after an error read them back.
  - *Send a disable in a message of its own.* In a message with other registers it still acts if one of them is refused, but
    not if it stands behind a register that the board does not know or that is cut short. The board then does not read on,
    and the drive runs on.
  - *After every enable read the state, 0x142:* 0x27 (39) means that the enable was accepted, 0x40 (64) that it was not.
    MAB's library does not always tell you. `writeRegistersAsync()` reports OK for an answer with an error too, and
    `MD::enable()` only logs a warning when a refused enable is answered with a success. Accepted does not yet mean that the
    motor runs: see step 37, item 8.
- *MAB's candletool* (CANdle-SDK 1.5.3, with a CANdle) can also write a configuration, calibrate, set the zero, clear and
  save, but it does not reach the registers 0xE000 and up. **It sends nothing when it exits** (read in the source of that
  version): the board then stops by its own command timeout. Its movement tests `md test absolute` and `md test relative` end
  with a disable, and `md test velocity` runs until Ctrl-C. Do not use it for an arm: it cannot catch one. Firmware updates
  through candletool do not work: use J6.

**What a disable does.** All of this is simulated, nothing is measured. The numbers are for the example joint of this guide.

- **It shorts the windings:** the three low-side FETs connect the motor's wires together. MAB's manual says the same of the
  MD80. A load of 9 Nm then sinks at about 1.1 rad/s. **It is not held,** so it needs its stop or its brake as before.
- **Sometimes the bridge opens instead, and a load falls:** when the short would be too much for the gate driver at that
  speed, or when a value of the motor or the encoder calibration is missing (in both cases 0xE028 contains 8 while the drive
  runs). The test modes and a calibration always end with the bridge open. So does an enable from an open bridge if a disable
  comes before the drive runs.
- **The first 7 to 8 ms after an enable, with a load that sinks on the short.** The enable opens the bridge, and the drive
  starts 7 to 8 ms later. In between nothing brakes the load.
  - *A fault in that time, or a refused measurement of the current zero:* the start fails, the bridge stays open, and **the
    load falls**. The firmware normally does not go back to the short by itself. Only a stop or a brake catches the load.
  - *A disable or a lost link in that time* does not drop the load: the drive starts, is stopped at once, and the windings
    are shorted again. This takes up to about 9 ms, and an enable in that time is answered with error -5. If the drive does
    not run within 25 ms of the disable, the board gives the start up, and the load falls.
- **At speed it brakes hard. Slow down first.** The example joint without a load, at the gear's output:

  | Speed at the disable | Highest torque | Down to 5 % of the speed after |
  |---|---|---|
  | 5 rad/s | 26 Nm | 0.09 s |
  | 20 rad/s | 39 Nm | 0.28 s |
  | 30 rad/s | 41 Nm | not stated |

  That is three to four and a half times the 9 Nm it holds. The gear, the arm and printed parts have to bear it. Enter in
  `hold` and a lost link end in the same short.
- **A motor that something turns from outside stays shorted** for as long as it turns: a test machine, a wheel on a slope.
  The current heats the board and the motor, and nothing in the firmware ends it. The firmware's documents give the FETs
  about 2 s at the short-circuit current of one example motor (AK10-9). Switch the machine off first, then disable.
- **Wait before the next command.** With nothing on the shaft the short ends by itself 1 s after the motor has come to rest:
  1.0 s after a disable at rest, 1.6 s after one at 30 rad/s. Until then a save, a restart, a calibration, the test modes and
  the motor's settings are refused with error -5, and nothing is kept for later. Wait until `read vHold` (0xE024) shows 0,
  then send them. An enable is refused for the first 0.3 s only.
- **After that second the bridge is open and the shaft is free.** An MD80 keeps the windings together for as long as it is
  disabled. This board does not: an arm that is lifted off its stop later, by hand, is not braked when it falls back.
- **No command lets go on purpose** while a load turns the shaft. Only switching the supply off does, and the load falls.

**Firmware settings named below** (in the build that speaks MAB's CAN protocol)

| Setting | Register | Default |
|---|---|---|
| Fault word: over-current A / C / B = bit 0 / 1 / 2 (also 24), over-voltage 3, under-voltage 4, motor sensor 9, driver fault 10, driver settings 11, encoder 13, over-speed 19, interrupt too late 22, load ran away 23 | 0xE000 | |
| Fault registers 1 and 2 of the gate driver, as last read | 0xE001 / 0xE002 | 0 / 0 |
| Motor temperature, C / thermistor type (0 = none, the temperature then reads 0) / its limit, C (0 = off) | 0x807 / 0x01F / 0x808 | |
| Command timeout: bit 30 of communicationStatus. It sets no bit in the fault word | 0x80E | |
| User current limit, A amplitude | motorIMax, 0x016 | 3 A |
| Continuous current, A amplitude. It ends at 28.3 A (20 A rms). **Can only be written with the drive off,** see below | 0xE016 | 2.5 A |
| Braking current limit, A amplitude | 0xE014 | 0 A |
| Short the windings when a load runs away: 1 = on, 0 = off | 0xE029 | 1 |
| Torque constant, Nm per A amplitude at the motor / gear ratio (output turns per motor turn, 1/9 for 9:1) | motorKt, 0x012 / motorGearRatio, 0x017 | |
| Longest time from a current sample to the new PWM values since the last restart (`isr_cycles_max`), processor cycles | 0xE005 | |
| Its limit / why bit 22 is set (0 = never) / processor load of the interrupts, % | 0xE026 / 0xE025 / 0xE027 | 4374 (5892 in low-bus mode) / 0 / |
| Why a clear or a start is refused: 1 windings shorted, 2 current flows in the short, 4 bus too high, 8 no encoder angle, 16 start-up not over, 32 short kept to brake a load. The numbers add up | 0xE024 | 0 |
| What limits the drive now: 1 held to the continuous current, 2 more is asked for, 4 braking is cut, 8 a fault now can open the bridge, 16 the current loop runs slower than the recorded bandwidth. The numbers add up | 0xE028 | |
| Why the board last started: 12 power-up, 4 reset pin, 20 the firmware itself, 36 the watchdog (the program hung) | 0xE02B | 12 |
| Current gain, phase A / phase C | 0xE00A / 0xE00B | 1.0, until step 34, item 4 has measured it (on every board) |
| Bus voltage calibration factor (step 21) | 0xE00C | 1.0 |
| Motor: pole pairs / resistance / inductance, of one phase, Ohm and H | 0x011 / 0x01B / 0x01C | |
| Motion mode to write / the one that runs. 0 = none, 1 = position, 2 = velocity, 3 = torque | 0x140 / 0x141 | 0 |
| Enable: write 39 (0x27). Disable: write 64 (0x40), it shorts the windings ("What a disable does" above) | 0x142 | |
| Target position, rad / velocity, rad/s / torque, Nm, all at the gear's output | 0x150 / 0x151 / 0x152 | 0 |
| Velocity controller, proportional / integral gain. **At 0 it gives no torque** | 0x040 / 0x041 | **0 / 0** |
| Clear the faults / make the present position the zero: write 1 | 0x08A / 0x08C | |
| Position at the output, rad / bus voltage, V | 0x063 / 0x811 | |
| Test mode without the encoder: 2 = voltage, 3 = current, 0 = stop | 0xE020 | |
| Its d value, q value (V or A) and frequency (Hz) | 0xE021, 0xE022, 0xE023 | 0 / 0 / 0 |

**"Bridge on at zero voltage"** in the steps below means the command `bridge0`. It writes 0 to 0xE021, 0xE022 and 0xE023,
then 2 to 0xE020, and keeps the test alive. Every phase then switches at 50 %. The start is refused while a fault is set or
the motor's values are missing. **"Current mode"** and **"voltage mode"** mean `openloop current` and `openloop voltage`.

**Write 0xE016, the continuous current, only with the drive off.** Otherwise the board answers with error -5 and keeps the
old value. Off means three things: no drive and no test runs, no enable is waiting, and the windings are not shorted. So end
the drive or the test, wait until 0xE024 reads 0, write the value and read it back. With a load that sinks on the short it
cannot be raised any more: set it before the load hangs on the joint. The motor's data, the bandwidth and the gear ratio
follow the same rule.

**Some settings are accepted and still do nothing,** because they need a second one or another mode. The board gives no error
for them:

- *Limit of the motor's temperature, 0x808.* **It protects nothing while the thermistor type 0x01F is 0.** 0 is right for a
  motor without a thermistor, and then nothing on this board sees that the motor gets too hot. Set both, and test them as in
  step 21.
- *Position limits, minPosition (0x111) and maxPosition (0x110).* They act only if minPosition is the smaller one. If both
  are equal or the wrong way round, there is no limit. A limit that acts does not hold a load either: it ends the drive like
  a disable, and the load sinks on the short.
- *Highest speed, maxVelocity (0x113).* **It does not limit the speed in torque mode.** There it only sets a status bit (bit
  1 of 0x810) when the output turns faster. In velocity and position mode it limits the speed that the controller asks for.
- *Braking to a stop when the messages stop, quickStopDeceleration (0x123).* It needs 0x040 above 0, and it acts only when
  the command timeout runs out, not after a disable. This guide leaves it at 0.

Keep writing the test registers while a test runs, or the command timeout (200 ms) stops it. At 0 Hz, after a **fresh
start**, d and q set the three phase currents: Ia = d, Ib = -0.5 d + 0.866 q, Ic = -0.5 d - 0.866 q.

**Fresh start** means: bridge off, save the settings (`write runSaveCmd 1`), restart the board (`write runReset 1`, or power
off and on). After `hold` wait until 0xE024 reads 0, or both are refused with error -5. Unsaved settings are lost. It is
needed because the firmware keeps the angle where the last test at a frequency above 0 Hz left it. d = I then no longer means
phase A.

**Bandwidth.** The firmware caps the bandwidth of register 0x018 by the recorded inductance:

| Recorded inductance | up to 400 uH | 700 uH | 1 mH | 2 mH |
|---|---|---|---|---|
| Most, bus above 24 V | 1500 Hz | 1000 Hz | 700 Hz | 350 Hz |
| Most, bus under 23 V | 500 Hz | 500 Hz | 500 Hz | 250 Hz |

0x018 keeps the value you wrote. 0xE028 shows 16 when the cap acts. The default 500 Hz is only cut above 1 mH.

## Part 1. No power

1. **Inspect** (microscope). U4 and U5: no bridges, every pin wetted. Q1-Q6: solder at every source, gate and drain lead. R12
   and C75: both ends soldered, part flat (the ground end sits solid in the copper pour). Pin 1 of U1-U9, K1 and Y1, the
   cathode of D1 (on VBUS, toward C100), D60 and D61 against the assembly drawings. **Not fitted**: R30-R32, C23, C27, C31.
   J1 / J2 pins filled through the hole. *Stop: any bridge, any open lead.*
   **The joints under U4, U1 and Q1-Q6 cannot be seen.** The data sheet of the gate driver U4 asks for its thermal pad, the
   large pad under it, to be soldered. Have the first boards X-rayed (`hardware/fab/README.md`, hand assembly, step 4). If
   that is not possible, step 29 has a check by temperature. It finds a missing joint, not a poor one.
2. **Clean** the flux from under and around U4, U5, Q1-Q6 and the 0402 gate parts. Rinse and dry. *Stop: visible residue.*
3. **Resistance to GND** (DMM, + lead on the rail, wait for the capacitors to charge):

   | Rail | Expected | Stop below |
   |---|---|---|
   | VBUS | about 54 kOhm (R1 + R2 = 103.7 k beside R3 + R4 = 112.7 k), or less through the ICs | 5 kOhm |
   | +16V | tens of kOhm or more, ESTIMATE | 5 kOhm |
   | +5V | up to 62 kOhm (R9 + R10) | 500 Ohm |
   | +3V3 | up to 1.48 kOhm. This is the RS-422 bias, R83 + R76 + R84 = 680 + 120 + 680, not a fault | 500 Ohm |
   | +5V_AUX | above 5 kOhm, ESTIMATE | 1 kOhm |
   | VCP to VDRAIN, VGLS, DVDD | above 1 kOhm, ESTIMATE | 100 Ohm |

4. **FET body diodes** (diode test, six readings). + on GND, - on each phase: 0.35-0.65 V. + on each phase, - on VBUS:
   0.35-0.65 V. Leads reversed: open, after the capacitors charge. (ESTIMATE, a silicon diode at the meter's 1 mA.) *Stop:
   any reading under 0.2 V, or one phase more than 0.05 V from the other two.*
5. **Gates** (DMM). + lead on each FET's pin 4, - lead on its pins 1-3: above 10 kOhm (the driver holds each gate with about
   150 kOhm). Then swap the leads and write that reading down too: it can be lower, through the driver. *Stop: under 1 kOhm
   either way.*
6. **CAN pins.** CANH to CANL at J1: above 5 kOhm (termination off; the transceiver alone is 40-90 kOhm). CANH and CANL to
   VBUS: above 50 kOhm. *Stop: under 1 kOhm.*
7. **Cable.** Set the PSU to 5 V, output on, the cable **not** plugged into the board, and measure the plug. The wrong way
   round puts the bus voltage on CAN. The order depends on which way you look, latch up in both cases:

   | View | Top row, left to right | Bottom row, left to right |
   |---|---|---|
   | From outside the board into J1, or the **wire side** of the plug | CAN L / GND / VCC | CAN H / GND / VCC |
   | Into the plug's **contact openings** (where the meter goes) | VCC / GND / CAN L | VCC / GND / CAN H |

   Go by position, not by the pad numbers in the schematic. *Stop: polarity or position wrong.* Turn the output off.

## Part 2. Supplies, no firmware, no motor

8. The board is at room temperature. PSU to 0 V, limit **0.10 A**, output off. Plug J1. Output on. Raise slowly to **9.0 V**.
   Expected: under 5 mA once the capacitors have charged, and +16V at 0 V (U1 turns on at 10.37-11.38 V, block 05). *Stop:
   over 20 mA, or anything warm.*
9. Raise slowly to **15 V**. U1 starts between 10.4 and 11.4 V. Expected:

   | Point | Expected | Stop outside |
   |---|---|---|
   | Input current | 20-50 mA, ESTIMATE | over 90 mA or at the limit |
   | VCC of U1 | 7.6 V (6.25-8.55, LM5017) | 6.2-8.6 V |
   | +16V | below 15 V, not in regulation (needs a bus of 21.8 V, block 05) | under 11 V or over 15 V |
   | +5V | 4.98 V | 4.80-5.17 V (block 06) |
   | +3V3 | 3.30 V | 3.250-3.349 V (block 06) |
   | +3V3A | +3V3 less a few mV | under 3.20 V |
   | +5V_AUX | +5V less a few mV | under 4.75 V |
   | DRV_EN | 0 V (R42) | over 0.3 V |
   | All six gate-source voltages | 0 V | over 0.3 V |

10. Raise to **26 V** (this stays clear of the firmware's 23 / 24 V low-bus switch). Expected: +16V **15.16-16.64 V** (block
    05); the other rails as in step 9; input 15-40 mA, ESTIMATE. *Stop: +16V outside the range, or input over 80 mA.*
11. **VBUS_SENSE**: VBUS / 28.40. At 26.0 V: 0.915 V, within +/-3.2 % (block 03). *Stop: outside +/-4 %.*
12. **Ripple** (scope, AC, ground spring). +16V at C10, +5V at C70, +3V3 at C64. SW12 switches near 1 MHz (0.72-1.58 MHz,
    block 05). SW5 is at 1.0-1.35 MHz, or in bursts at light load. SW12 peak under 35 V, ESTIMATE. *Stop: +5V ripple over
    50 mV p-p, +3V3 over 30 mV p-p, +16V over 200 mV p-p (ESTIMATE), or an unstable rail.* Leave the supply on for step 13.
13. **First power-off** (scope on +5V and +3V3, both channels at 1 V/div, same ground). Connect the scope first, then switch
    the output off at 26 V. +3V3 must not rise more than 0.3 V above +5V at any time: that is the absolute maximum of U3
    (TLV75733, output against input). Expected: about 0.04 V, ESTIMATE. *Stop: over 0.3 V.* This and step 15 close block 06's
    open item on U3. If you had to switch off before this step, do it at the next switch-off.
14. **Start-up** (scope on VBUS, +16V, +5V, +3V3). Wait 15 s after step 13, set the limit to **0.3 A**, then output on into
    26 V. Each rail rises with no dip below its final range. One restart of U1 near a 10 V bus is allowed: while the supply
    is in its current limit the bus can sag below U1's turn-off voltage once. +16V is within 95 % a few ms after U1 starts
    for good (3.7 ms typical at 60 V, block 05). *Stop: a second restart, or an overshoot: +16V over 17.0 V, +5V over 5.5 V,
    +3V3 over 3.6 V.*
15. **AUX limiter**, limit 0.3 A. 33 Ohm, 2 W from +5V_AUX to GND for 2 s: about 0.15 A, over 4.75 V. Switch the output off
    with the 33 Ohm still connected and look at +5V and +3V3 as in step 13, same stop. Output on again. Then 10 Ohm for under
    0.5 s: it limits at 232-306 mA (block 08), and +5V stays over 4.80 V. *Stop: no limiting, or +3V3 moves over 50 mV.*
    Remove the load.
16. **Temperature** after 10 min at 26 V, limit 0.3 A. *Stop: any part over 40 K above ambient, ESTIMATE.* U1, L1, U2 and U3
    are the warm ones.

## Part 3. Firmware, gates never driven

This procedure uses a series of test images. An image for this part must leave the six gate inputs unconnected to the timer,
so it cannot switch a FET. All of them are the firmware's normal build, which speaks MAB's protocol:

| Steps | Image |
|---|---|
| 17 to 19 | `better_md80_stage_A.hex` |
| 20 and 21 | `better_md80_stage_B.hex` |
| 22 | `better_md80_stage_C.hex` |
| 23 | `better_md80_stage_D.hex` |
| 24 to 37, but for the next line | `better_md80_stage_E.hex`: the first one that can switch the bridge |
| 28 item 6, 30 item 2 | `better_md80_TRIP_TEST_stage_E.hex` |

A mass erase deletes the stored settings, a plain load of an image keeps them. After every load check the calibrations, the
current limits and the motor values all the same. PSU limit **0.2 A** for the whole part. *Stop in every step: the supply
goes into its limit.*

17. **Program** through J6 at 26 V, limit 0.2 A, before the board is mounted (the cable's pins and clip need room under the
    board). Measure the probe's supply pin first, with the cable off the board: it must read 0 V. Then connect it. J3 may be
    fitted: the cable's nose clears its body by about 0.4 mm. Push the plug fully home. Read the device ID, then load the
    first image. *Stop: no connection. Check NRST is over 2.5 V.*
18. **MCU alone.** The clock runs at 160 MHz from the crystal. Input 25-60 mA, ESTIMATE. All six gate-source voltages still
    0 V. Read the option bytes: nSWBOOT0 = 1. *Stop: clock failure (Y1, C68, C69, R63), or input over 100 mA.*
19. **CAN.** Output off, connect the CAN interface with one 120 Ohm at its end, output on. The board answers at 1 Mbit/s.
    Check that with `status`. Switch the board's termination on over CAN: `write vCanTermination 1` (0xE015). Leave the board
    powered, because the switch K1 needs +3V3. Use an image that only answers and never sends by itself (the one that speaks
    MAB's protocol): a heartbeat that nobody acknowledges is repeated and disturbs the meter. Then take the CAN interface
    **and its 120 Ohm** off together, at their own end (not J1), and measure CANH to CANL with the DMM: **105.9-128.7 Ohm**
    (block 08). About 60 Ohm means the second 120 Ohm is still connected. *Stop: under 95 or over 140 Ohm.*
20. **Driver awake, gates off** (DRV_EN high, no PWM). Expected:

    | Point | Expected | Stop outside |
    |---|---|---|
    | VDRAIN | VBUS less under 0.05 V | 0.1 V |
    | DVDD | 5.0 V | 4.75-5.25 V |
    | VGLS (the rail, not the gate) | 14.5 V | 13-16 V |
    | VCP against VDRAIN | 10.5 V | 9-12 V |
    | nFAULT | +3V3 | under 3.0 V |
    | SOA, SOB, SOC | half of +3V3A, 1.65 V +/-0.09 V | outside |
    | All six gate-source voltages | 0 V | over 0.3 V |

    The driver values are for VM at 15 V or more. SOx: 3 mV input offset x 20.6 = 62 mV, plus 25 mV for half the +3V3A range.
21. **Readings.** `status` shows them. VBUS against the DMM at 13, 20 and 26 V: within +/-3.2 %. Set the one-point
    calibration at 26 V: `write vVbusGain X`, X = DMM reading / `status` reading (times the old factor, if that is not 1).
    **Then `write runSaveCmd 1`, before you load the next image**, and load it without a mass erase, or the calibration is
    lost. TH1 within 3 K of the board. Die temperature plausible. Motor temperature (0x807): it reads 0 until a thermistor
    type is set. `write motorThermistorType 1`; then 10 kOhm across J5 reads 25 C +/-3 K. **Fit a thermistor of 10 kOhm at
    25 C with B = 3380 K**, like MAB's own. (B says how fast the resistance falls with the temperature.) A part with B =
    3950 K reads 10 K too high at 80 C and 17 K too high at 120 C (calculated), so the motor stops too early. **Do not use
    the 100 kOhm part of MD80 boards older than 2.2:** it reads under 40 C when the motor is at 100 C, and the motor is not
    protected. An open J5 shows only as fault bit 9, and only with a limit set: `write motorShutdownTemp 80`, J5 open,
    `status`. With no motor sensor fitted set both back to 0. The firmware measures the current zero by itself, at start-up
    and before every start of the bridge. `read vOffsetA vOffsetC` (0xE008, 0xE009): under 6.5 A each at gain 20 (block 04).
    *Stop: outside.*
22. **Driver registers.** The firmware writes them, reads them back and compares: gate currents (IDRIVE) 100 mA on and 100 mA
    off (firmware batch AD; older commits set 150 / 300 mA), longest gate charging time (TDRIVE) 2000 ns, VDS level 0.5 V,
    1 us deglitch, OCP_MODE latched, **OCP_ACT = 1** (all six FETs off on a trip), gain 20, dead time 100 ns. The values
    themselves are shown neither over CAN nor in the log. Step 25 shows the gate currents by the dead time. What you can
    check here is the result. `read vFaults vDrvFault1 vDrvFault2`: fault bits 10 (driver fault) and 11 (a register is not as
    written) are 0, and 0xE001 and 0xE002 read 0. Lower the bus below 22 V and raise it above 25 V: the VDS level goes to
    0.8 V and back. The log over J6 (RTT) shows "low-bus mode ON" and "OFF". Read the same registers after each change.
    *Stop: any of them is not 0.*
23. **Encoder.** Hold a 6 x 2.5 mm diametric magnet 1.2 mm from U7 on a plastic spacer. **Fit the magnet first, then restart
    the board** (`write runReset 1`): the magnet's field (AGC, in the word DIAAGC) is only in the log over J6 (RTT), at the
    start or when the encoder's health changes. No error flags there, "too strong" and "too weak" both clear. Note the AGC
    value: it says how strong the magnet's grade is (block 08). `watch position`: one magnet turn is 6.28 rad while the gear
    ratio is still 1. *Stop: parity errors, or `status` says that the position is not valid.*
    **No steel near the magnet.** The holder must be plastic, aluminium or brass. A holder of steel or another magnetic
    material leads the field away from the sensor. This holds for the final holder on the shaft too.

## Part 4. Bridge switching at 26 V, no motor

PSU limit **0.3 A** for the whole part, no motor.

24. Load the stage E image, which can switch the bridge: current limit 3 A, field weakening off, braking current 0. Enter the
    motor's resistance and inductance per phase, its pole pairs, its torque constant and the gear ratio now, and save: the
    firmware refuses to switch without resistance and inductance, also with no motor connected, and refuses closed loop
    without the torque constant. `write` each one: motorResistance, motorInductance, motorPolePairs, motorKt, motorGearRatio,
    then runSaveCmd 1. With the bridge disabled, repeat step 20.

    **Measure the resistance and the inductance yourself**, with the motor cold, between two of its wires, and enter **half**
    of each. Do not use the data sheet's resistance. Resistance: send 1 A from the PSU through the two wires, measure the
    voltage right at the motor's wires, and divide by the current. Inductance: LCR meter. The firmware's rule for a load that
    runs away allows for a resistance recorded up to 1.4 times too high and a flux linkage up to 8 % too low, no more. The
    flux linkage follows from the torque constant: constant / (1.5 x pole pairs). With the resistance at half and the torque
    constant at twice their values, a simulated joint let its load fall. If the data sheet does not say whether the torque
    constant is per ampere rms or per ampere of amplitude, do not guess.

    **Compare the torque constant with 8.27 / KV.** KV is the motor's speed per volt, in rpm/V. The result is in Nm per
    ampere of amplitude. Some data sheets print a value about 1.5 times too high. CubeMars gives 0.123 Nm/A for its AK70-10
    with KV 100, but 8.27 / 100 = 0.083. MAB's own motor files do not agree either: for the AK10-9 with KV 100 one has 0.095
    and another 0.114. If the two differ by more than 10 % (a choice), measure.

    **With a value 1.5 times too high a load can fall.** The motor gives only two thirds of the torque asked for. The
    firmware also takes the short for stronger than it is, and opens the bridge where it could short the windings: in
    simulation the example joint from 7.4 rad/s at the output on, and with the right value only from 23.6 rad/s on.

    **Measure it like this, with the motor not connected to the board:** turn the shaft with a drill and measure the voltage
    between two open wires. Flux linkage = amplitude of that voltage / (1.732 x 2 x pi x electrical frequency). Torque
    constant = 1.5 x pole pairs x flux linkage, per ampere of amplitude. Electrical frequency = pole pairs x motor turns per
    second.

    - *Best with the scope:* read the amplitude, from the middle of the wave to its top, and the frequency.
    - *With a multimeter on AC:* it shows the RMS value, so amplitude = 1.414 x its reading. Without that factor the result
      is 29 % low, and the rule above allows 8 %. Use it only if the electrical frequency is inside the meter's AC range in
      its data sheet. 600 rpm at the motor with 21 pole pairs is 210 Hz.

    **Write down this voltage, the speed and the motor's temperature.** It is the reference for the magnets. A sudden short
    from full current or from high speed drives a high current through the windings for a moment, and that can weaken the
    magnets of a small motor for good. A disable at speed is such a short. We found no limit published by a motor maker. So
    measure once before the first short test, and compare after it (step 31, item 4, and step 37, item 9).

    **Never let a machine force the speed of a motor that is connected to the board:** a drill, a stiff dynamometer or a
    second motor with its own speed control. If the firmware then shorts the windings, after a fault, a lost link or a
    disable, the short lasts as long as the machine turns, and it heats the board. The machine can also speed the shaft up
    further and bring the short current over the gate driver's own trip. The driver then opens the bridge.

    **Interrupt time first.** Fresh start. `status` shows all of these. With the bridge off read 0xE026: it must be 4374
    (4451 means an image from before batch AD). Then read 0xE005: up to 1830 by count. *Stop: over **2000 cycles**, or
    another number at 0xE026. Do not switch the bridge on.* 0xE027 is about 40 % here, by count.

    **Then zero output voltage, bridge on**, `bridge0` (every phase at 50 % duty), 1 s first, then steady. Expected input
    under 0.12 A, ESTIMATE. The board gets hot from here on, about 70 C after 10 min (step 29). *Stop: the supply goes into
    current limit, or a phase is not a square wave of 0 to VBUS.*

    **Interrupt time with the bridge on.** Read 0xE005 again: about 2400 to 3000 by count, because the start of the bridge is
    included. With field weakening off, as this guide leaves it, the worst drive reads about 2880. *Stop: over **3290
    cycles**, or 0xE025 is not 0. There is no exception in this step.* (3290 is 75 % of the 4494 cycles there are. The
    register's clock starts 50 to 110 cycles late, and that is taken off.) Above the value of 0xE026 the firmware stops the
    drive by itself, sets fault bit 22 and refuses to drive. Do not clear it and try again: write down 0xE005 and 0xE025.
    Read 0xE027 too: 59 to 62 % while driving and at most 65.2 % in the worst drive, by count. *Report it over 65.2 %.*

    **These are the limits of step 24.** Later steps read the three registers again: with the final firmware, with a motor,
    and with the CAN traffic you will use. Without a motor this step cannot show the longest case.

    **The 3500 rule: read 0xE005 before every raise of speed or current, from here to the end of this guide.** *Stop: over
    **3500 cycles**. Raise nothing. Write down 0xE005, 0xE025, 0xE026 and what the drive was doing, and report it.* (The 3500
    is a choice.) The rule also holds in steps that do not name it. Where a step names the limits of step 24, the lower 3290
    stops it.

    **A reading of about 3500 to 3530.** With field weakening off, as in this guide, the count has no explanation for it:
    take it as a fault. With field weakening allowed a healthy drive can show it. The longest control step then reads about
    3130, and 3200 cycles after the first interrupt comes a second one. A step that is not finished by then has to wait for
    it, and reads about 3520 to 3530. **Stop and report it in both cases:** nobody has measured it yet.

    **Why this comes before the motor.** All these numbers are counts, not measurements. By count the longest control step
    takes 66 % of the time there is with field weakening off. With it allowed it takes 71 %, and 80 % when the second
    interrupt cuts in. If every instruction and memory access takes its longest time, it is 99.3 %. 0xE005 would then read
    about 4357. That is under the limit of 4374, with almost nothing to spare. Do not connect a motor until this step and
    step 27 have passed.

    **These limits are for a bus above 24 V.** In low-bus mode (it starts below 23 V) the PWM is slower and there is more
    time: 0xE026 reads 5892, and the stop with the drive running is **4430 cycles**. The 3500 rule stays as it is. 0xE005
    keeps its highest value until the next restart, so read it before you lower the bus, and make a fresh start after that.
25. **Gates**, all six, each against its own source pins:

    | Item | Expected | Stop outside |
    |---|---|---|
    | High-side on voltage | 10.5 V | 9-12 V |
    | Low-side on voltage | 11 V (the driver regulates the 14.5 V rail down) | 9.5-12.5 V |
    | Off-state peak while the other FET turns on | 0.53 V (block 02), without current | 1.2 V (lowest hot threshold 1.52 V) |
    | Low-side negative peak | above -1 V | -1 V steady, or -5 V for any time (rated for 200 ns) |
    | High-side negative peak | above -1 V | -5 V for any time. The driver's own pin is rated -0.3 V against SHx: report any steady negative level |
    | Both gates of a leg over 1.5 V at once | never | any overlap |
    | Dead time, gate to gate | 712-1242 ns (block 02) | under 100 ns. **Around 300 to 600 ns on all legs the image has the old gate currents: load `74d280f` or later before you go on** |

26. **Phase nodes** at J10-J12, 26 V bus. Expected: ringing peak under 40 V and undershoot above -5 V, ESTIMATE. *Stop: over
    50 V, below -5 V for longer than 200 ns, or below -10 V.* Against VDRAIN (open item O9) SHx is rated +5 V steady and
    +10 V for 200 ns: *stop at either.* **These are the peaks without current.** They grow with the phase current. The test
    that counts is step 34, item 6.
27. **Current amplifiers**, with `bridge0`. SOA and SOC at C48 and C50 have settled to 1.65 V +/-0.09 V when the ADC samples.
    Measure the control step on PB7 (AUX GPIO B): one pulse every 40 us, about 15 us long, and at most 19 us at a start (by
    count, field weakening off). *Stop: over 21 us, a missing pulse, or 0xE005 over the limit of step 24.* PB7 is the board's
    net AUX_GPIO2, on J4 pin 4. The settling with real current and high duty (open item O18) comes in step 34.
28. **Protection**, 26 V, bridge on at zero output voltage. After each item switch the bridge on again. `bridge0` for every
    item, then `status` for the fault word. `write runClearErrors 1` clears. *Stop: any item fails. Do not connect a motor
    then.*
    1. Under-voltage. Lower the bus slowly: it stops at 11.2 V +/-3 %, and the fault word shows bit 4. Raise it again: the
       bit goes away by itself above 11.7 V, and the bridge stays off. Only a new start above 11.7 V switches it on.
       `bridge0` refuses while the bit is set. (Another host's enable is then answered without an error, but the bridge stays
       off: quickStatus, 0x805, bit 14.)
    2. Command timeout, two ways, both while `bridge0` runs. Do not end it with Enter or Ctrl-C: `bridge0` then sends a
       disable, and that would not test the board's own timeout.
       - **Pull the CAN plug** at the adapter's end, never J1. Wait until the script has given up, then plug in again.
       - **Kill the script** from a second terminal: `pkill -9 -f md_bench.py`. It is not known what a CANdle does by itself
         when its host goes silent.

       Both times the gates go to 0 V about 200 ms (the default) after the last message, and communicationStatus (0x80E)
       shows bit 30: `status` then reports the command timeout. The fault word stays 0. Clear bit 30 before the second way,
       or it proves nothing: `write runClearWarnings 1`, then `status` must not report it. *Stop: bit 30 is missing, or the
       gates still switch.*
    3. Reset. Pull NRST low through 100 Ohm: all gates go to 0 V.
    4. Core halt. Halt the core with the debugger: all gates go to 0 V at once (requirement R9). Reset the board after that.
       After the reset read 0xE02B and write it down.
    5. Driver fault line. Connect nFAULT (R40 pad 2) to GND through 1 kOhm for a moment. All six gates go to 0 V and stay
       there after the wire is off, and the fault word shows bit 10. Only a clear command and a new start bring the bridge
       back. (R40 is 10 kOhm to +3V3, so the wire pulls the line to 0.3 V.) This tests the path from the pin through the
       firmware. It does not test the driver.
    6. Over-voltage, with the **trip-test image** below. Raise the supply slowly from 26 V, to **30 V at most**. At 28 V
       +/-0.4 V **all six gates go to 0 V at once**, and the fault word shows bit 3. They stay at 0 V when the supply comes
       down again. The encoder is not calibrated yet, so the firmware does not know the speed and opens the bridge. *Stop:
       still switching at 29 V.* Go back to 26 V and clear the fault.

    **Trip-test image.** The trips are fixed numbers in the firmware, not settings on CAN, so this takes an image of its own.
    Build the image of step 24 (stage E) with the option `FW_TRIP_TEST=1` and change nothing in the source. It trips at 28 V
    (normally 63 V) and at 3 A (normally 49 A, and 32 A on a low bus; batch AD). The file is
    `better_md80_TRIP_TEST_stage_E.hex`. The firmware's own parameter check, run with `--trip-test`, must end with "no
    unexpected line". Before the test read the version over CAN: its tag must be `T`. The normal image has `x`. Write the
    source commit on the file's label. The image must be off the board before step 31.

    **Not tested: the driver's own short-circuit trip (VDS).** There is no safe bench test for it. The set level, 0.5 V,
    needs over 200 A in a cold FET: 0.45 V / 2.24 mOhm = 201 A (lowest level, highest cold resistance). Even the driver's
    lowest level, 0.06 V, needs about 27 A, with a changed driver setup, and the driver then turns all six FETs off, so the
    load's energy goes into the bus. A real short is no test either: 734 A peak against the FET's 920 A rating (block 02).
    What is checked is the register read-back (step 22) and the fault line (item 5).
29. **Heat** after 10 min of `bridge0`, 26 V, no fan. Expected: about 69 C, and 70 C if left on (block 01's model: 2.6 W on
    the board, 45 K rise). *Stop: any FET over 80 C, or one leg over 10 K hotter than another.* 80 C is a 55 K rise, about a
    fifth more heat than calculated. With a fan only the comparison between the legs counts. The 10 K is an ESTIMATE.
    **The joint under U4:** look at U4 with the thermal camera. With its thermal pad soldered it is about 9 K hotter than the
    board beside it: 1.1 W at most x 8.4 K/W (block 01; TI's junction-to-board value). *Stop: over 25 K hotter* (ESTIMATE).
    Then have the board X-rayed.

## Part 5. First motor, 26 V

30. **Motor wires, over-current trip, mounting.**
    1. Output off, wait 15 s, VBUS under 1 V. Solder three phase wires to J10-J12 and strain-relieve them. Join them to the
       motor at their far ends with insulated connectors, so the board's joints stay in place from here on. Clamp the motor,
       leave its shaft free and unloaded, and keep hands and wires clear. The board is still **not** mounted, so that J6
       stays in reach.
    2. **Over-current trip**, trip-test image of step 28, 26 V, PSU limit **0.5 A**. Set the user current limit to 5 A for
       this item, or it holds the current under the trip. Fresh start. The firmware measures the current zero by itself, at
       start-up and before every start of the bridge. Read the offsets at 0xE008 (A) and 0xE009 (C). Current mode at 0 Hz.
       First d = 1 A, q = 0 for 5 s: `openloop current 1 0 0 --seconds 5`. It must run. If it trips or runs up to the
       supply's limit, the current zero or the sign of a current reading is wrong. Then ask for 4 A once in each phase,
       `openloop current 4 0 0` and so on:

       | Phase | d | q | Fault bit |
       |---|---|---|---|
       | A | 4 A | 0 | 0 |
       | B | -2 A | 3.46 A | 2 |
       | C | -2 A | -3.46 A | 1 |

       Each time the drive stops at once and shows that bit. All six gates go to 0 V at once. (If the test is repeated after
       the encoder calibration of step 31, the three low-side gates go on first, and all six are at 0 V about 12 ms later.)
       Read the bit with `status`. Clear the fault before the next one: `write runClearErrors 1`. The shaft jumps a little.
       By the current error of block 04 (7.2 % and 1.64 A) the true current at the trip can be 1.3 to 5.0 A. *Stop: a phase
       carries 4 A steadily.*
    3. Output off, load the normal image again (trips at 49 A and 63 V) and set the user limit back to 3 A, saved. The
       version tag must read `x`. Bridge on at zero voltage, limit 0.5 A, raise the supply to 30 V: it must **not** stop.
       That shows the trip-test image is gone. *Stop: it trips.* Back to 26 V, output off.
    4. **First read the field of the real magnet in its real holder, while J6 can still be reached.** After mounting J6 is
       covered, and the AGC value is only in the log over J6. Take the holder with its magnet off the shaft, or use a second
       set of the same parts. Fix it 1.2 mm from U7 with a plastic spacer, bridge off, and do step 23 again: restart, read
       AGC and the error flags, turn it once by hand. Write the AGC value down and compare it with step 23. *Stop: "too
       strong", "too weak" or a parity error.* If the holder cannot come off, go on, and use `status` after mounting: it
       shows no valid position when the field is out of range, but it does not show how near the limit it is. Then mount the
       board on its standoffs over the magnet: gap to U7 **1.2 +/-0.2 mm** (2.4 mm from the magnet to the board), centre
       offset 0.5 mm at most, tilt 0.2 degrees at most (MAB's encoder page). These are limits for mounting the encoder. They
       do not say that the motor keeps its torque: the magnet check of step 37, item 6, decides that.
       **Centre the magnet as well as you can.** Off centre, tilted or unevenly magnetised, it makes the measured angle
       wrong by an amount that repeats once or twice per turn, and the current then swings around its set value. The encoder
       chip has a small error of its own too, so a centred magnet does not make the angle perfect. At 0.5 mm off centre the
       data sheet allows up to 1.2 degrees, which is about 25 degrees electrical at 21 pole pairs (block 08). In one
       simulated case (0.024 ohm, 13 pole pairs, fast shaft) 5 degrees or less already gave about 2 A of swing. On a supply
       that takes no current back that lifted the bus from 53 V to the 63 V trip, and the motor lost its torque. In
       simulation this trip came only with motors under 0.05 ohm. Centre it now, before the motor ever turns fast.
       **An off-centre magnet can also take nearly all the torque away, without a fault.** In another simulated case (0.033
       ohm, 6 pole pairs, current loop at 114 Hz, 2473 rad/s electrical) the angle was off by 4.55 degrees electrical to each
       side. With 6 pole pairs a magnet 0.32 mm off centre can do that (calculated from the data sheet's
       largest error, not from a typical one). The current swung by up to 14 A. The
       firmware's limit for the supply connector counts that swing, and left 0.43 A of the 3.43 A asked for. A load would
       sink. *What to look for:* the motor gives much less torque than asked, and no fault bit is set. *What helps:* centre
       the magnet, then raise the bandwidth (0x018). At 3.5 degrees, or with 300 Hz of bandwidth, the case passed. How much
       is too much depends on the motor, the load, the speed and the bandwidth. The magnet check in step 37, item 6, works it
       out before the first load.
       **After tightening the screws** measure +5V to GND (step 3 value) and VBUS, +5V and GND to the housing: open. C21 sits
       3.03 mm from the screw at (134.5, 84.5), and a cracked C21 shorts +5V. *Stop: any of these is not open.*
31. 26 V, PSU limit **0.5 A**, firmware current limit 3 A, braking current 0 A (a bench supply cannot absorb it). Keep the
    output switch in reach. *Stop in every item: the supply goes into its limit, or an unexpected fault.*
    **Watch VBUS in every item.** *Stop: over 30 V*, because the board is not coated yet. Some current comes back also at a
    braking current of 0 A: up to 0.3 A. In simulation that lifted a 24 V bus to 30.7 V on the board's own capacitors. So put
    an electrolytic of 150 uF or more, 80 V, across the supply's terminals, with the 10 kOhm resistor of step 35 across it. A
    battery is allowed too if it reads 26 to 28 V (a choice, to stay under 30 V; switch and pre-charge resistor: see the
    rules at the top). Change direction only from a low speed.
    1. Voltage mode at 2 Hz. Start at 1.5 A x the motor's resistance per phase (0.20 V for 0.136 Ohm): `openloop voltage 0.2
       0 2`. Type higher values and raise it slowly until the largest phase current is 2 A. All three phases carry current
       and the shaft turns. The currents are **not** clean sines here: the dead time takes 0.9-1.6 V per leg (712-1242 ns x
       50 kHz x 26 V) and this mode does not correct it. So at the first small voltages little or no current flows. That is
       no fault. The firmware stops by itself at its 3 A limit. *Stop: over 3 A, or a phase without current.*
    2. **Fresh start** (item 1 has turned the angle): bridge off, save the settings, restart the board. Current mode at 0 Hz,
       first phase A (d = I, q = 0): `openloop current 0 0 0`, then type `2 0 0`. Then phase C (d = -0.5 I, q = -0.866 I):
       `-1 -1.732 0`. Read clamp and firmware (the script prints A and C) at 0 A and at 2 A. The **change** from 0 to 2 A has
       the same sign on both, positive out of the board, and agrees within 10 %. (At 1 A a wrong sign can hide in the error
       of 1.7 A + 6.5 %, O11.) *Stop: wrong sign on either A or C.*
    3. **Encoder calibration** at 1-2 A, shaft free: the board turns the motor slowly and finds the angle between the encoder
       and the windings.
       - **The shaft needs room: more than one whole turn.** One way the motor's shaft goes 1.3 turns at 21 pole pairs, 1.7
         at 7, 4.3 at 2 and 8.7 at 1, then most of it back. Behind a 9:1 gear 1.3 turns are 52 degrees at the output. A joint
         needs that room to one side or the other. Nothing says beforehand to which, so keep both free. With a stop in the
         way the motor pushes against it, and the result is refused. No load on it.
       - **Bus at 26 V or more.** The board's own reading must stay over 23 V when the current comes on. Below 26 V the
         calibration may be refused every time.
       - **Set the motor's pole pairs in 0x011 first** (step 24). The board then uses that number and refuses the calibration
         if it is wrong. With 0 it counts them itself. With many pole pairs and a magnet off centre that count can be one
         off, and the calibration is refused.
       - **The motor must bear the current for 30 s.** The winding heats with 1.5 x R x I^2: 0.5 W at 1.5 A and 0.136 Ohm.
       - `write runCalibrateCmd 1`. It takes 27.25 s. MAB's candletool also waits for it, but its progress bar stands still
         from about 16 s. **Write no setting while it runs,** from any program: a limit that cuts the current ends it. At the
         end the current dies away without a peak: at most 2.1 A with 2 A asked for (simulated; up to 10 A with older
         firmware).
       - Then `read calibrationStatus`: 0 is good, and the board saves and restarts by itself. Pole pairs match the motor's
         data and the direction is set. After a failure the earlier calibration stays stored, and an enable is refused until
         a clear or a calibration that succeeds. *Stop: it is refused twice.*

       **Check the angle.** A wrong angle has become rare, not impossible. In 172,000 simulated calibrations of random motors
       no wrong number of pole pairs was accepted. With 2 to 40 pole pairs and no added fault 69,854 were accepted, 4 of them
       more than 3 degrees electrical off, 5.4 at worst.
       **Motors with 1 to 3 pole pairs are the weak spot:** 23 of 3,436 accepted ones were more than 3 degrees off, 8.8 at
       worst, which costs 1.2 % of the torque. All 23 had much friction, 28 % of the motor's torque or more, and a rotor that
       swings slowly, under 0.9 Hz.
       - After the restart `read 0xE011 0xE012 0xE02C`: the offset, the direction and the deviation. Write them down: the
         next calibration overwrites them.
       - **The deviation (0xE02C)** says how unevenly the angle ran, in degrees electrical. At 21 pole pairs a free motor
         should show under about 25. More has two causes. Friction: then it falls with more current. A magnet off centre:
         then it stays, about 50 at 0.5 mm and 21 pole pairs. In that case centre the magnet (step 30, item 4). **A value
         under 25 does not say that the magnet is centred well enough for your load.** The magnet check in step 37, item 6,
         works that out from this value. 0xE02C counts from the lowest to the highest value, so half of it is the largest
         error to each side. Over 100: do not trust the result, repeat it. In simulation the wrong ones that were looked at
         had 107 or more, so the 100 has little to spare. Many right ones are over 100 too. Over 180 the board refuses by
         itself. 0 means not known.
       - Turn the shaft by hand to another place. Set 0x016 to 4 A, which gives 2 A, if the motor bears it. Calibrate again
         and read both again. After the last run set 0x016 back to 3 A and save.
       - Compare. 0xE011 is in radians of the motor's shaft, and two right results can lie whole electrical turns apart. So
         work out pole pairs x (second - first), and add or take away 6.283 until the result is between -3.14 and 3.14. It
         must lie within +/-0.052 (3 degrees electrical), and the direction must be the same. Example with 21 pole pairs,
         0.400 and 1.000 rad: 21 x 0.600 = 12.600, less 2 x 6.283 = 0.034. That is good.
       - If they differ, or one is refused, calibrate again until two that follow each other agree. *Stop: five runs without
         that* (a choice).
       - **Two that agree are no proof:** both can be wrong by the same angle. So do a third run before the motor gets a load
         (step 37, item 2). A wrong angle costs torque: 1.8 % at 11 degrees, 4.8 % at 18 degrees.

       **The current it uses is the smallest of four:** half of the user limit (0x016); 5 A; what the firmware allows for
       long at standstill, 0.50 x 0xE016 (batch AD; 0.60 before) but not under 2.5 A, or 0xE016 itself if that is lower; and
       0.35 x bus voltage / resistance per phase. With the limits of this step that is 1.5 A.
       **If it is refused** although the shaft is free and the pole pairs are right, there are three likely causes. Friction,
       the gearbox included, takes nearly all of the torque at that current (simulation: up to 95 % passed). Or friction and
       a magnet off centre together make the deviation larger than 180 degrees. Or a limit cut the current while the motor
       turned, for example because the bus fell. Then raise the one of 0xE016 and 0x016 that sets the current, within the
       board's cooling and with the drive off (0xE024 reads 0). In this step go to 2 A at most: 0x016 = 4 A. Set it back to
       3 A afterwards.
    4. **From here on the firmware turns the motor under control.** The shaft is bare, so the torque limit must stay small,
       and no drill or other machine may be on the shaft (see the rules at the top). The user limit of 3 A does that here.
       Write a small maxTorque (0x112) before you raise 0x016 with a bare shaft. Closed-loop current, 0.5 A steps to 2 A,
       each 5 s: `hold torque X`, X = current x torque constant / gear ratio, and type the new targets. The d current
       (0xE00E) stays near 0, no oscillation, speed follows the sign. *Stop: ringing over 30 % of the step.*
       **Then check the short that slows a sinking load.** Shaft free and at rest, `hold torque 0`. (`hold velocity 0` is
       refused while the gains of item 5 are 0.) Press Enter **once**: all CAN messages stop, no disable is sent, and the
       program stays open. About 0.2 s later the three low-side gates go on. **Within one second of that Enter type `clear`
       and Enter.** The script sends the clear once and shows 0xE024. It must be 33 (or 35): the windings are still shorted,
       so a clear does not let a load go. If it shows 0 and the gates did go on, the clear came too late (in simulation 1.1 s
       after Enter was still in time). That is no fault of the board: `quit` and try again. About 1.2 s after Enter all six
       gates go to 0 V by themselves, with or without the clear. Type `quit`, then `read vHold`: 0. No disable is needed for
       that, and none would end the short sooner. *Stop: the low-side gates do not go on, or they are still on 3 s after
       Enter with the shaft at rest.* In the first 0.3 s of the short an enable is refused with error -5. That is intended.
       **Compare the magnets.** This test shorts the motor at rest and with no current, the mildest case. Output off, wait
       15 s, VBUS under 1 V. Open the connectors at the motor's end of the phase wires and repeat the drill measurement of
       step 24, with the motor cold. Voltage divided by speed must be the same. *Stop: it is over 5 % lower* (a choice).
       Connect the wires in the same order again.
    5. Velocity mode. The controller's gains 0x040 and 0x041 are 0 after a first load, and the shaft then does not turn.
       `write motorVelPidKp X` with a small X, then `hold velocity 1` and type new targets and gains, such as `motorVelPidKp
       X`. Raise 0x040 until the speed follows without shaking, then 0x041 (motorVelPidKi). Before each higher speed read
       0xE005 (3500 rule of step 24). Ramp the speed slowly up and down again, then Enter. The short brakes the shaft.
       `quit`, wait until 0xE024 reads 0, then save the gains.
       **Then check a disable.** `hold velocity 1`, then type `disable` and Enter in the same program. That works through a
       CANdle too. It goes out at once, without a question, so type it only at low speed. The three low-side gates go on, the
       shaft stops, and the program says that the windings are shorted. About 1 s after the shaft has come to rest all six
       gates go to 0 V, and the program says "OFF AFTER REST" and ends by itself. *Stop: it says that the bridge is open, the
       low-side gates do not go on, or they are still on 3 s after the shaft has stopped.*
    6. 10 min at 1 A, with `hold torque X` as in item 4. Expected at TH1: about 72 C in still air (block 01: 2.8 W, 74 C if
       left on), less if the mount takes heat away. *Stop: TH1 over 85 C, the motor over 60 C.* Then read 0xE005, 0xE025 and
       0xE027, with the CAN traffic you will use. *Stop: over the limits of step 24.*

## Part 6. Coating, then higher voltage

32. **Probe points, then the coat.** Output off, wait 15 s. Disconnect the motor at the far ends of the phase wires, and take
    the board off its mount. Leave the wires soldered to J10-J12. Clean again.
    1. **Make the probe points now.** After the coat these pads cannot be reached, and scraping the coat off a 0.2 mm gap
       before 60 V is not an option.
       - A twisted pair on each of Q1-Q6: pin 4 (gate) and pins 1-3 (source). Six pairs, at most 50 mm long.
       - One wire each on C44 pad 1 (VCP), C44 pad 2 (VDRAIN), C45 pad 1 (VGLS) and C45 pad 2 (GND beside the driver U4).
       - **For step 34, item 6: six short wires at the gate driver itself.** The voltage at the FET is not the voltage at the
         driver's pin: the copper between the two takes part of each spike. The pins are too fine to solder to, but each has
         a via beside it:

         | Signal | U4 pin | Via at x, y [mm] | Side | Distance to the pin |
         |---|---|---|---|---|
         | SHA, phase A | 7 | 140.90, 98.05 | bottom | 1.2 mm |
         | SPA, shunt side of the low-side FET, phase A | 9 | 140.90, 99.05 | bottom | 1.2 mm |
         | GHA, high-side gate A | 6 | 140.20, 97.55 | bottom | 1.9 mm |
         | SHC, phase C | 17 | 145.75, 101.20 | bottom | 1.0 mm |
         | SPC, shunt side of the low-side FET, phase C | 19 | 149.40, 101.80 | **top** (the encoder covers it below) | 3.1 mm |
         | GND, the reference | 11, 12 | C72 pad 2 at 144.55, 99.12 | bottom | 2.1 mm |

         The vias are 0.45 mm wide and under solder mask. Scrape the mask off one via at a time, under a microscope, and
         solder enamelled wire of about 0.1 mm to it, 10 mm long at most. Glue it down. The next via of another net is 1 mm
         away or less, and SHA, SHC and GHA carry 60 V: after soldering measure each wire against every other one, all open.
         If you cannot solder this safely, leave it out and write down that item 6 was measured at the FETs only.
       - For step 36: a thermocouple under 0.2 mm at the edge of **Q6's drain tab**, with a dab of thermally conductive glue.
         That tab is phase C, not ground. Use an insulated thermocouple, and later a floating meter.
       - Measure the phases on the source wire of the Q1, Q3 and Q5 pairs, not at the free ends of the phase wires: a long
         wire rings and can read higher than the FET sees.
    2. **Keep these wires insulated.** Use wire-wrap wire with 300 V insulation and strip no more than 1 mm. Fix each wire to
       the board with a drop of glue, so that nothing pulls on the pad. The coat goes over the joints, so no bare metal is
       left on the board. Put a separate piece of heat-shrink on every free end, and open only the pair you measure, with the
       output off. A high-side pair carries the full bus swing: keep it away from the other wires. Measure pin to pin again
       (step 5) before coating.
    3. Dry the board. Mask J1-J6 (J2's and J5's masks no further than their courtyards, x 132.3 and x 164.5) and the encoder
       except its pads 8-10. **Leave these pads bare**, because later steps probe them: **R40, R42, C32, C48, C49 and C50**,
       which lie near the coated area, and the supply pads outside it: C3, C4, C5, C10, C16, C64, C70, C75, C80, L2 and R8.
       The buck area and D1 need no coat. The coat covers the gates and sources of Q1-Q6, the phases, C44, C45 and C46: these
       have the wires of item 1, except C46 (DVDD), which is not measured again.
       **Do not mask J10-J12**: coat over the finished joints. Coat the power stage and the gate drive on **both sides**, let
       it cure, and inspect under UV. *Stop: a bare 60 V gap in the coated area, or a bare wire joint.*
    4. Repeat steps 3 to 6 at the bare pads and the wires, without DVDD (under the coat now), then step 10 with the limit at
       0.2 A and the bridge off (input stop 100 mA, because the MCU runs now).
33. **36, 48 and 60 V, no motor.** Change to a 3 A fuse, rated for 60 V DC or more, PSU limit **0.3 A**. Insulate the free
    ends of the phase wires from each other. Repeat steps 24 to 27 at each voltage, turning the voltage up slowly (the bus
    must rise slower than 2 V/us), at the wires of step 32, the phases on the source wires of Q1, Q3 and Q5. Leave out DVDD.
    Phase peak at a 60 V bus with no load: 75 V, ESTIMATE. *Stop: 25 V over the bus voltage, 85 V at 60 V.* Input current
    under 0.10 A, ESTIMATE.
    **Bridge on for 1 min at a time, then 5 min off, or use a fan.** Left on in still air the board runs up to its 100 C
    shutdown (block 01):

    | Bridge on, no current, 25 C, still air | 36 V | 48 V | 60 V |
    |---|---|---|---|
    | After 1 min from cold | 40 C | 42 C | 46 C |
    | Left on | 77 C | 85 C | 97 C |

    *Stop: TH1 over 85 C.*
34. **Final firmware, first current, current gain and voltage peaks**, from 24 V, item 6 up to 60 V. **This is the first step
    with real current. Only with firmware `74d280f` or later** (100 / 100 mA gate current).
    1. Load the final firmware before the board is mounted: the stage E image of the commit you will keep. If you have not
       changed the commit since step 24 it is the same file, and the tag must read `x`. 26 V, limit **0.3 A**, no motor,
       bridge on at zero voltage.
       **First the interrupt times of steps 24 and 27 again** (`status`, `bridge0`, `status`), with this firmware and with
       the CAN traffic you will use, bridge off and bridge on. *Stop: over the limits there.* Then repeat items 1 to 5 of
       step 28 and the read-back of step 22. Then raise the supply to 30 V: it must **not** stop. Output off. **Leave the
       pairs and wires of step 32 on**: item 6 needs them. *Stop: any item fails.*
    2. Fit the load: three inductors in star, with the board off its mount. Items 3 to 6 are written for them. (A motor can
       be the load for the gain too. The board then has to be mounted, so do items 6 and 7 with inductors before that. Mount
       it again and repeat item 4 of step 30.) Enter the load's resistance and inductance. Limit **0.5 A**: repeat item 2 of
       step 31, and with a motor items 3 and 4 with the shaft free. Then lock the motor's own shaft, never the output of a
       gearbox, with a lock rated for the motor's peak output torque: at 20 A the example motors are near it until the rotor
       lines up (published peak currents 23.2 to 29.8 A). The AK60-6 is made for 11.2 A peak: use the inductors, not that
       motor, for 20 A. With inductors do items 3 and 4 later, on the motor, before step 35. **As soon as a motor turns with
       this firmware, read 0xE005, 0xE025 and 0xE027 again**, with the CAN traffic you will use. *Stop: as in step 31, or
       over the limits of step 24. Nothing goes above 2 A before this passes.*
    3. **Set the supply for 20 A.** I in one phase returns as I/2 in each of the other two, so the load takes 1.5 I^2 R:

       I_supply = (1.5 x I^2 x R_phase + P_board) / V, with I = 20 A, V = 26 V, P_board = 13 W (block 01's losses at 20 A
       held)

       | Load | R per phase | Load loss | Supply current | Limit and fuse (60 V DC or more) |
       |---|---|---|---|---|
       | Three inductors | 80 mOhm at most | 48 W | 2.3 A | 3 A |
       | Example motor, 0.272 Ohm line to line (AK70-10) | 0.136 Ohm | 82 W | 3.6 A | 5 A |
       | Example motor, 0.595 Ohm line to line (AK60-6) | 0.298 Ohm | 179 W | 7.4 A | 10 A |

       **With the 3 A supply use the inductors.** The example motors need a supply of 5 or 10 A. For another motor set the
       limit about 40 % over the calculated current, as in the table. Never above 10 A (connector J1, change list D14), and
       the calculated current must stay under 8.4 A, the firmware's DC limit. The inductors are the better choice: the 3 A
       supply is enough and nothing turns. With the default lead setting the firmware's connector limit holds the current
       below 20 A from about 0.14 Ohm per phase (simulation). Use the current you get then.
       **Now do the rows 24 V and 26 V of item 6, up to 20 A, before item 4.** Nobody has yet seen what the driver's pins do
       on this board. The gain runs below put 20 A through it. The current readings are not calibrated at that point: they
       can be off by 1.7 A + 7.2 %, so read the clamp.
    4. **Gain.** The reference is the DC clamp, around the phase A lead, then phase C.
       - **Do not use a shunt in a phase lead.** 1 mOhm gives 5 to 20 mV, and the lead jumps by the full 26 V, 50 000 times a
         second. A differential probe that suppresses such a jump 1000 times (60 dB, an assumed value) still shows 26 mV of
         it. The middle point of the three inductors is no better: it jumps too. A shunt in the supply lead does not work
         either: only about 2.4 V x 20 A of the power is the load current, and the dead time of the bridge changes that by
         more than the 2 % looked for.
       - *Check the clamp first, with DC and without the board:* PSU, the 1 mOhm shunt and ten turns of the lead through the
         clamp, all in one loop. At 3 A the clamp must read 30 A, and the DMM on the shunt 3 mV. That compares the clamp with
         the shunt within about 1 % (0.5 % shunt, and 20 uV of meter error in 3 mV = 0.7 %). Write down its error at 10, 20
         and 30 A and correct for it. Zero the clamp before every reading.
       - *Use more turns at low current:* four turns of the phase lead at 5 A, two at 10 A, one at 20 A. Then the clamp
         always reads 20 A and its zero error counts less. Divide by the turns.

       User current limit 22 A, continuous current left at 2.5 A, both gains at 1.0. Fresh start. The firmware measures the
       current zero by itself, at start-up and before every start of the bridge. Read the offsets at 0xE008 (A) and 0xE009
       (C). Current mode at 0 Hz with I = 5, 10 and 20 A, **2 s at most, then 30 s off** (`openloop current 5 0 0 --seconds
       2` and so on): phase A with d = I, q = 0; phase C with d = -0.5 I, q = -0.866 I. Before each higher current read
       0xE005 (3500 rule of step 24). The firmware falls back to 2.5 A by itself after 2 s; the 30 s are up to you. Fit one
       gain per phase: sum of (reference x reading) / sum of (reading^2). Write both (`write vGainA X`, `write vGainC X`),
       save, and repeat. Limit: 1.7 A + 2.0 % (O11).
       **Every board needs this gain calibration.** The zero calibration alone is not enough: the error can then be 3.07 A at
       20 A, where 3.0 A are allowed, and 4.29 A at 37 A, where 4.1 A are allowed. With the gain measured it is 2.04 A of
       2.1 A and 2.38 A of 2.4 A (block 04, calculated). Do not take a board to step 35 with a gain that was not measured.
       *Stop: the supply goes into its limit, the bus falls under 24 V, a reading is off by more than 1.7 A + 7.2 % before
       the fit, TH1 over 85 C, or the motor over 60 C.*
    5. Warm the board to 60-80 C by TH1 with a hot-air gun and repeat 20 A. *Expected: each phase's gain moves by up to
       0.9 %, and by 1.9 % at most (block 04, from 25 to 100 C). Report it if it is more.* *Stop: TH1 over 85 C.*
    6. **Voltage peaks with current.** When a FET switches, the current in the copper around it cannot change at once. The
       copper's inductance then pushes the voltage at the gate driver's pins over the bus or under ground for some tens of
       nanoseconds. That peak grows with the current. Steps 26 and 33 had none. TI describes this in its application note
       SLVAF66. Coated board, off its mount, inductors as the load.
       **These peaks decided the present gate currents and the current limits (change list D36, D37). They have only been
       simulated. This item is the first look at the real ones, so go up slowly.**
       - **What is measured.** The ratings are those of the driver's pins (TI, DRV8353F data sheet, absolute maximum
         ratings). The stops are lower, a choice. The points are the wires of step 32: SHA, SPA, GHA, SHC, SPC and GND at the
         driver. If you left those out, use the source wires of the FETs. They do not show what the driver sees, so the
         result then does not count as a pass.

         | Voltage | From, to | Driver's rating | Stop |
         |---|---|---|---|
         | **Phase pin under ground** (SHx) | SHA, SHC to GND. Phase B: source wire of Q3 | -5 V steady, -10 V for 200 ns | **-8 V**, or -4 V for longer than 200 ns |
         | **Shunt pin under ground** (SPx) | SPA, SPC to GND | -1 V steady, -5 V for 200 ns; the same upwards | **-4 V** or +4 V, or 0.8 V either way for longer than 200 ns |
         | Phase above VDRAIN | SHA, SHC (B: source wire of Q3) to C44 pad 2 | 5 V steady, 10 V for 200 ns | 8 V, or 4 V for longer than 200 ns |
         | High-side gate against its phase pin | GHA to SHA | -0.3 V, no value for a short time | none: write it down |
         | Gate that is off, while the other FET of the leg turns on | gate pair of that FET; Q2 and Q6 first | 1.52 V turns a hot FET on (block 02) | 1.2 V |
         | Highest phase voltage | source wire of Q1 / Q3 / Q5 to GND | 100 V, the FETs | 85 V |

       - **What the simulation says,** at 100 mA, 51 V bus, worst case. Higher currents than this test reaches, so expect
         less:

         | Voltage | Simulated |
         |---|---|
         | SHx under ground | -5.3 V with the usual FET model, -7.9 V with a pessimistic one, at 45 A |
         | SPx under ground, high side turns on | -2.7 to -4.6 V at 49 A; -6.5 V if the real gate current is 30 % higher than named |
         | SHx above VDRAIN | under 10 V in every case |
         | GHx against SHx | -0.6 to -1.1 V: past TI's -0.3 V, open |
         | Low gate while off | up to 1.68 V at 49 A in a FET of 150 C: past the 1.52 V, open. Block 02 calculates 0.53 V |

       - **Probes.** Scope and probes of 500 MHz or more, full bandwidth, no averaging. The ringing is at 73 to 104 MHz, but
         the first edge is much faster. For a voltage to ground one probe with its ground spring on the GND wire of C72 is
         enough. For the others use a differential probe, or two equal probes subtracted, both ground springs on that GND
         wire. *First put both on the same wire with the bridge on:* the difference must stay under 1 V. That is the error of
         the method. Open only the wires you use, output off.
       - **Supply.** 1000 uF, 80 V with its 10 kOhm resistor across the supply's terminals, as in step 35. When a fault opens
         the bridge at 34 A, the inductors push about 0.09 J back (0.75 x 100 uH x 34^2). On the board's 55 uF alone that
         would lift 48 V to about 74 V, with the 1000 uF to 50 V. Raise the voltage slowly and wait for the capacitor as in
         step 35.
       - **Current.** 0x016 to 35 A, 0xE016 stays at 2.5 A. Before each higher current read 0xE005 (3500 rule of step 24).
         Start every row with TH1 under 40 C, because the firmware allows less on a warmer board. Each point is one pulse of
         half a second, then 30 s off: `openloop current 5 0 0 --seconds 0.5`. Set the scope to hold the highest and lowest
         value (peak detect, endless persistence). Do every phase in **both directions**, because the FET that switches hard
         is a different one:

         | Phase | Current out of the board: d, q | Into the board: d, q |
         |---|---|---|
         | A | I, 0 | -I, 0 |
         | B | -0.5 I, 0.866 I | 0.5 I, -0.866 I |
         | C | -0.5 I, -0.866 I | 0.5 I, 0.866 I |

       - **Four edges, each looked at by itself.** Trigger on the gate that switches. Write down the lowest SHx and the
         lowest SPx at each of the four, phase A first, then C. Phase B has no shunt: SHx only.

         | Edge | Current | What to look at besides |
         |---|---|---|
         | 1. High side turns off | out of the board | the lowest SHx is expected here |
         | 2. High side turns on | out of the board | the lowest SPx is expected here; the low gate's bump |
         | 3. Low side turns off | into the board | SHx above VDRAIN; GHx against SHx |
         | 4. Low side turns on | into the board | the high gate's bump |

       - **Order.** Lowest voltage first. Within a voltage go up in these steps, and go on only if every line of the table is
         under its stop at all four edges:

         | Bus | Current steps | Most that the firmware allows |
         |---|---|---|
         | 24 V | 5, 10, 15, 20 A | 34.8 A. Go to 26 V first and come down: the board leaves its low-bus mode (22.9 A) only above 24 V, and enters it under 23 V |
         | 26 V | 5, 10, 15, 20 A; after item 4 also 30, 34 A | 34.8 A |
         | 36 V, 48 V | 5, 10, 20, 30, 34 A | 34.8 A |
         | 55 V | 5, 10, 20, 29 A | 29.5 A |
         | 60 V | 5, 12 A | 12.5 A |

         Supply current by the formula of item 3, with P_board = 13 W x (I / 20)^2: 6.8 A at 34 A and 26 V, 3.7 A at 34 A and
         48 V. Fuse 10 A, rated for 60 V DC or more. With a 3 A supply you get to about 20 A at 26 V and 30 A at 48 V. The
         firmware may hold the current lower: write down the current that `openloop` prints, and use that. *Stop also: TH1
         over 85 C.*
       - **Measure how long a gate takes to switch on.** TI names the gate current without a tolerance, and the current
         limits stand on it. At 48 V and 20 A, on the gate pair of each hard-switched FET (edges 2 and 4):

         | From the start of the gate voltage | Typical | 24 % less gate current | 30 % less |
         |---|---|---|---|
         | to the flat part of the curve | 240 ns | 316 ns | 343 ns |
         | length of the flat part (the phase voltage swings) | 119 ns | 157 ns | 170 ns |
         | to the full gate voltage | 763 ns | 1004 ns | 1090 ns |

         Calculated from the FET's typical charge (block 02). A FET with more charge gives longer times too, and it heats the
         same way, so the time is what counts. *Stop: any time over the last column.* The current limits are then too high:
         set 0x016 to 25 A (a choice) until block 01 has been calculated again. If all six FETs stay under the 24 % column,
         the 2 s peak may rise to 36.0 A at 48 V and 33.1 A at 60 V. That takes a new firmware image. Do not go there with
         this one. Times much **shorter** than typical mean more gate current and deeper peaks: compare SPx with -4 V again.
       - **Turn-on into a high current.** The driver looks at each FET 1 us after it switches it on, and trips if its voltage
         is still too high. By then the gate must be above 7.2 V, which is enough for the most a FET may have to carry,
         66.9 A (block 02). Expected: after 0.71 us. *Stop: over 1.0 us.* The bench does not reach the firmware's own trip at
         49 A.
       - **When has the current reading settled (open item O18)?** Phase A with the current into the board, 20 A, then phase
         C. Probe SOA at C48 (SOC at C50) and the high-side gate. From the moment that gate starts to fall, until the output
         stays within 1 % of its final value: about 2.3 us typical. *Stop: over 2.8 us,* because the processor has finished
         its sample by then (block 04: 2540 and 3000 ns from the timer's edge, which comes about 0.2 us before the gate
         moves). Look also for a **second pulse** 0.7 to 1.1 us after the low-side gate starts to rise. If there is one, the
         sample must come later, and the largest duty goes down. The inductors need little duty, so there is plenty of time
         here. At the largest duty, 86.0 %, the low side is on for only 2.8 us in every period, and nothing may be left over.
       - **What the bench cannot reach.** The firmware stops at 34.8 A here. In use a FET may have to turn off up to 49 A,
         the over-current trip (a true current of up to 54.5 A), short circuits apart. **Do not draw a straight line to it.**
         The driver feeds the gate with a fixed current, so the peak grows more slowly than the current: in simulation 1.2
         times from 45 to 65 A, which is 1.44 times the current. The stops leave room for that: 1.2 x 4 V = 4.8 V and 1.2 x
         8 V = 9.6 V. Write down that 34 to 49 A is not measured.
         **A short circuit stays outside the ratings.** Simulated, 278 to 488 A give SHx -15.5 to -23.7 V and SPx -6.0 to
         -8.7 V, once. A board that has had one is suspect: check the driver before you use it again.
       - **If a value is too low or too high,** do not go on to a higher current or voltage. Until it is mended set 0x016
         below the last current that passed.
         1. *Compare phases A and C.* If one is clearly worse, check its capacitor and resistor across the half-bridge (C25
            and R34, C33 and R36). A cold joint there costs some volts at SHx.
         2. *Slower gates* are the remedy for SHx, SPx and the bump. The gate current is fixed in the firmware, so this takes
            a new image. The next lower setting is 50 mA, and it needs the longer gate time (TDRIVE 4000 ns), because the
            gate then takes 2.1 us to charge. The losses, the dead time and all current limits change with it. So blocks 01,
            02 and 04 have to be calculated again first.
         3. *Snubbers do not help here.* They are a resistor and a capacitor in series from the phase to ground: R30-R32
            (2.2 Ohm) with C23, C27, C31 (2.2 nF, 100 V). Their footprints are empty. In simulation they lower only the peak
            at the FET when the other FET's diode lets go (at 150 / 300 mA phase B from 70 V to 61-68 V), **not** the one at
            turn-off. They take 1.2 W in all at 60 V. Leave them off.
         4. Then repeat this whole item.
    7. **Now cut the wires.** Only when item 6 has passed. Output off, 15 s, the capacitor at the supply and C5 under 1 V.
       Cut the pairs and wires of step 32 to 5 mm and coat their ends. Keep the thermocouple. Set 0x016 back to 3 A and save.

    **Do not push an external DC current into a phase with the gates off.** It flows in a body diode at about 0.7 V: about
    14 W at 20 A and 38 W at 51 A. With block 01's 6.16 + 0.59 K/W at 2 s, 20 A is a 95 K rise in 2 s and passes 150 C a few
    seconds later. 51 A passes 150 C in under half a second.
35. **From here on.** Supply limit: the formula of step 34 with your voltage and current, under 8.4 A calculated, fuse 10 A
    at most, rated for 60 V DC or more. *Stop: TH1 over 85 C.* Go no higher in motor current than the board's cooling allows.
    Without a heat sink block 01 gives no continuous rating at 40 C ambient. From a warm board the 2 s peak is also lower
    (block 01, "The 2 s limit from a warmer board").
    **Interrupt time with a weakened field.** This guide leaves field weakening off (0xE019 = 0). If you switch it on later,
    read 0xE005, 0xE025 and 0xE027 again. One reading over 3290, or over 3500, is then no defect: after a trip in the first
    0.6 ms of a drive that **starts with the field weakened** 0xE005 may read about 3750 to 3770, because that drive is
    ending. Make a fresh start and read it again. Over the limit a second time it counts: stop. This exception is only for
    such a trip. Any other reading over the limit stops you the first time, also the 3500 to 3530 of step 24.
    **Supply for a motor under 0.05 ohm.** Use a battery that accepts charge. With a bench supply put a 1000 uF electrolytic,
    rated 80 V or more, across the supply's terminals, not at the board. Connect it with the output off and turn the voltage
    up slowly. **Fit 10 kOhm, 1 W, directly across the capacitor.** At 60 V it takes 60^2 / 10000 = 0.36 W. Its voltage
    rating must be 100 V or more: check its data sheet, because small resistors have a voltage limit below their power limit.
    It brings the capacitor from 60 V to 1 V in 10 kOhm x 1000 uF x ln 60 = 41 s, also when the fuse has blown or the lead
    has come off. Wait 1 min, then measure at the capacitor **and** at C5: both under 1 V before you touch anything. Without
    the resistor only the board's dividers discharge it, and that takes 4 minutes. The 1000 uF was simulated as more
    capacitance on the bus. It has **not been checked for ringing with the supply lead.** It is for the current swing of an
    off-centre magnet (step 30, item 4). It does not replace the battery of step 37.
    **Holding still: at most 0.50 of the continuous current** (change list D35, D37; 0.60 with the old gate currents). The
    firmware limits a held or slow motor to that by itself once the 2 s peak time is used up, from a heat estimate for each
    leg, and it lowers the 2 s peak after a load. It never goes below the 2.5 A default. So far this has run in simulation
    only. Step 36 is the check on a real board. Until it has passed, do not ask for more than 0.50 yourself.
36. **Holding still, with the heat sink fitted** (only then; it is not designed yet, O3). TH1 does not see the hottest FET in
    this state. It needs the thermocouple of step 32 on Q6's tab.
    - Load: the three inductors, rated for 15 A continuous. A locked motor takes 1.5 x 14.1^2 x R_phase = 41 W at 0.136 Ohm
      for the whole test, and the example motors are rated for 3.8 to 10.6 A. Bus 48 V. Supply current by step 34's formula
      with P_board = 13 W: 0.8 A with 80 mOhm. Limit **2 A**, fuse 3 A, 60 V DC or more. **Enter the inductors' resistance
      and inductance first**, of one phase, and save. Write down the motor's values: step 37 needs them again.
    - Fresh start, then current mode at 0 Hz, d = 0.5 I and q = 0.866 I: `openloop current 5 8.66 0` for 10 A. Phase C then
      carries the full current **into the board**, and A and B half each out of it. Q6 is then the FET that switches hard.
    - First the firmware's own limit. Before the bridge goes on: user current limit 18 A, continuous current (0xE016) 10 A.
      Then ask for I = 10 A. It falls to 5 A within about a second after the 2 s and stays there, without a fault. *Stop: it
      stays above 5.5 A, or goes back up within 10 s.* (6 A means an image from before batch AD.)
    - Then end the test with Enter and wait until 0xE024 reads 0, or 0xE016 is refused with error -5. Set the user current
      limit to 29 A and 0xE016 to 28.3 A, and read both back. The firmware takes 0.50 of the smaller of the two: 0.50 x 28.3
      = 14.1 A. **28.3 A is the top of 0xE016.** It is the amplitude of 20 A rms, and more needs a better heat sink and a new
      calculation. **A warm board holds less:** from 65 C at TH1 on the firmware lowers the 14.1 A, to 12.2 A at 80 C
      (calculated). At 60 V that begins at 55 C. Before each higher current read 0xE005 (3500 rule of step 24). Hold 5, 10,
      then 14.1 A. Never ask for more than 14.1 A. *Stop: the clamp in phase C does not stay within 5 % of the value asked.*
      At each, wait until both readings change by less than 1 K per minute. Write down Q6's tab **and** TH1 at the same time.

    | Room 25 C, 2.0 K/W sink, 48 V (60 V) | Q6's tab | TH1 |
    |---|---|---|
    | 5 A | 58-60 C (64-67 C) | 37-38 C (39 C) |
    | 10 A | 80-84 C (89-93 C) | 41-42 C (43-44 C) |
    | 14.1 A | 99-105 C (111-117 C) | 45 C (47-48 C) |

    Calculated with block 01's losses and its heat solve of the real copper; add the difference if the room is warmer. With a
    sink of another value the table does not hold: have it calculated again. *Stop: Q6's tab over 125 C, or over 15 K above
    this table.* A gate current 30 % under its name alone gives 119-126 C at 14.1 A and 48 V: compare with the gate times of
    step 34, item 6. The junction is 2 to 3 K above the tab. Do not go above 14.1 A. If the gap between the two is larger
    than in the table, lower the 0.50.

## Part 7. A joint that carries a load

37. **Work through these items in order. Hang no weight on the arm before item 9.** You need the heat sink of step 36, a
    battery, and a soft stop under the arm.
    **The short is not a holding brake, and the stop is not one either.** The short only slows the fall, and with a blown
    fuse, a dead driver or a loose phase wire it does nothing. The stop only ends the fall. If the load may hurt somebody or
    break something, fit a mechanical holding brake that closes by itself when its power is lost, and close it before the
    motor's torque goes. This board has no output for one: it needs its own switch, controlled by the host (see the rules at
    the top). This step tests how the arm sinks. It does not replace the brake.
    **Use only `md_bench.py` in this step: `hold` and `catch`.** Enter, Ctrl-C and a lost link stop its messages. It sends no
    disable: the board shorts the windings by its command timeout, and the arm sinks. The script has run against the
    simulated joint only. Do not try the catch by hand or with candletool. The heights, speeds and first weights below are
    choices, not results, and so is the 48 V for a full battery.
    1. **The stop rule of this step. It replaces the first rule of this guide.** A stop here does **not** mean switching the
       supply off: that drops the arm. **Stop all CAN messages, the reads too: press Enter in `hold`**, and let no `watch`
       run beside it. After 200 ms the firmware shorts the windings and the arm sinks onto the stop, at about 1.1 rad/s for
       the example joint. If the arm moves fast at that moment the short brakes it hard. Switch the supply off only when the
       arm rests on the stop. If the arm falls instead of sinking, keep clear and do not try to catch it. Leave the command
       timeout (0x003) at 200 ms. Never set it to 0: then nothing happens when the messages stop. Nobody under the arm, at
       any time.
    2. **Motor and its data again, no arm and no weight.** Output off. Step 36 left the inductors' values and high current
       limits in the board. Connect the motor and mount the board with its heat sink (step 30, item 4). Enter the motor's
       resistance, inductance, pole pairs, torque constant and gear ratio. The firmware decides from these numbers whether a
       short is safe for the gate driver. With wrong ones the bridge can open, and the load falls.
       - Holding current: I = torque / (gear reduction x torque constant). The torque of a weight is mass x 9.81 x its
         distance from the axis. Count the arm's own weight too. I is the **amplitude**, and the constant is per ampere of
         amplitude. (A constant given per A rms: divide it by 1.414.) The example has 21 pole pairs and 4 mWb: 1.5 x 21 x
         0.004 = 0.126 Nm/A, so for 9 Nm I = 9 / (9 x 0.126) = 7.9 A.
       - A held motor gets 0.50 of the smaller of the user limit and the continuous current once 2 s have passed. Set
         **both** (0x016 and 0xE016) to I / 0.50 of the heaviest load you will hang on it, 7.9 / 0.50 = 15.8 A for the
         example. Do it now, with the drive off: 0xE016 is refused with error -5 while a drive runs or a load sinks on the
         short. Not above the motor's own rating as an amplitude, and not above the board's 28.3 A of step 36, where 0xE016
         ends. "Arms" or "A rms" in the data sheet: amplitude = 1.414 x that value. "Apk", "peak of the sine" or "amplitude":
         take it as it is. If it only says "A", take the smaller reading: use the number itself as the amplitude. If I / 0.50
         is above either, the load is too heavy. At the defaults (3 A and 2.5 A) a load is lost after 2 s.
       - **A board that is still hot from earlier work cuts the current at once, not after 2 s.** It has to make up for the
         earlier load first. The 2 s peak itself can then also be lower than the holding current. So let the board cool down
         before you lift a load.
       - **A warm board also holds less for good.** The most that it holds longer than 2 s is 14.1 A up to 65 C at TH1, and
         12.2 A at 80 C (calculated). At 60 V the fall begins at 55 C. **A load that needs more is lost:** it sinks on the
         short. So if I is over about 12 A, read TH1 (`status`) right after such a hold, when the arm is on its stop and
         `hold` has ended. *Stop: 65 C or more, or 55 C at 60 V.*
       - **0x016 is also the highest current that a command can ask for,** here twice what the load needs. To limit the
         joint's torque use maxTorque (0x112), and with a load on the joint keep it above what the load needs. **Until item 7
         the shaft is bare: write maxTorque small now,** the torque of 2 A at the output (a choice), 2 x 0.126 x 9 = 2.3 Nm
         in the example. The reason is in the rules at the top.
       - **Can the short brake this load?** Work out 0.75 x pole pairs x (flux linkage)^2 / inductance of one phase. It must
         be well above the load's torque at the motor, which is torque / gear reduction. With 100 uH the example gives 0.75 x
         21 x 0.004^2 / 0.0001 = 2.5 Nm, and 9 Nm need 9 / 9 = 1 Nm. If the load needs more, every stop and every trip lets
         it run away: do not hang it on this joint without a brake.
       - Braking limit 0xE014 to 0 A for now. 0xE029 must read 1.
       - **Motor temperature:** if the motor has a thermistor, 0x01F must not be 0 and 0x808 must hold its limit. With 0x01F
         = 0 the limit does nothing. The drive ends when the limit is reached, and the load sinks.
       - **Position limits,** if you use them: write them only in item 7, when the arm is on and the zero is set. The free
         motor of item 6 would turn out of them, and that ends the drive. minPosition (0x111) must be the smaller number, or
         there is no limit. Read both back.
       - Save, restart the board, and read every value back.
       - On the bench supply of step 31, repeat its items 2 to 4 with the shaft free, the check of the angle with a third run
         included. The motor was unplugged, and wires in another order make the stored encoder direction wrong. *Stop: as
         there.* With the higher limits the alignment now takes up to 5 A. Set the supply's limit for it by step 34's
         formula, with the current of step 31, item 3.
    3. **Battery.** From here on use a battery and no bench supply. 26 V when empty, 48 V at most when full (the catch below
       was simulated from 14 to 48 V), not full at the test. Fuse 10 A at most, rated for 60 V DC or more. Connect it with
       the switch and the pre-charge resistor of the rules at the top.
       - **It must stay above 20 V with the load on it.** Read VBUS over CAN (0x811) while the arm holds. *Stop: 20 V or
         less.* Lower down the short is weaker, and the driver may open it (see the rules at the top).
       - **It must be able to take current back at every moment.** A full battery cannot. Many protection circuits also
         switch the charging off when a cell is full or cold, and the board then sees a supply that takes nothing back.
       - **It must take 10 A back for as long as the braking lasts, and short peaks above that, and so must its protection.**
         The firmware holds the supply lead to 9.85 A rms, braking included. After a sudden step it is late: in simulation
         the lead was above 10 A for up to 16 ms, 13 A at most (step to 45 A, the peak before D37, lead setting 0, default
         bandwidth). Lowering returns much less: about torque x speed / VBUS, 0.9 A for 9 Nm at 5 rad/s and 48 V.
       - *What to look for in its data:* the largest **continuous charge current** of the cells (per cell x cells in
         parallel), and the charge current at which the protection opens. The first must be 10 A or more, the second above
         13 A for 20 ms. **If one of the two is not stated, do not use the battery. If it cannot take this, hang no weight on
         this joint that can fall.**
       - *The 10 A fuse, 60 V DC or more:* it must carry the peak, 13^2 x 0.016 = 2.7 A^2 s, so take a time-lag one with a
         much higher melting value. Fuse makers advise at most 75 % of the rating for a current that lasts. So keep the
         current that flows back while you lower, by the formula above, under 7.5 A.
       - A blown fuse or a protection that has opened is the same as a supply that takes nothing back.
       - *Why no other supply.* All of this is simulated, on a supply that takes nothing back, and the first two also at a
         braking limit of 0 A:
         - Slow lowering, under 30 rad/s electrical (0.16 rad/s at the output of the example: 30 / 21 pole pairs / 9). The
           firmware does not hold back the returned power there. The bus went from 23 V to 64 V in about 20 ms, with a flux
           linkage recorded at 0.71 of its value. The over-voltage trip then shorts the windings, and the load sinks slowly
           on the short. In one case the shaft was pushed on after that. The short current reached the gate driver's own
           trip, the bridge opened at 98 A, and the bus went to **107 V**. That is above the 100 V parts of this board: it
           would not survive.
         - Two drives on one such supply can lift the bus in turn. The firmware's cap lets a 24 V bus settle at up to about
           35 V. At 48 V it does nothing: the bus goes to about 64 V.
         - A first peak comes on top of the value at which the bus settles, on the board's own capacitors. In one case, at a
           braking limit of 0 A, a 40 V supply rang after a dip. The firmware took the higher voltage for the supply's own,
           and the bus went to 54.6 V. With 10 uF or more at the supply's end the case passed.
         - A braking limit above 0 A. The bus went to 68 V at a limit of 5 A and to 85 V at 40 A.
         - A capacitor alone does not absorb the energy: block 03's 31 uF per ampere flowing back only gives the over-voltage
           trip time to act.
       - *A supply that rises between the start of the drive and the lowering*, a charger for example, at a braking limit of
         0 A. If it rises by more than about 1.3 times, some loads end on the short instead of being held. A clear and a new
         enable end this, because the drive then starts from the bus as it is.
    4. **Know what ends in a fall and what ends on the short.**
       - *A fall:* a fault of the gate driver, switching the supply off, a blown fuse, a loose phase wire. Also a fault in
         the first 7 to 8 ms after an enable ("What a disable does"). If the processor stops, the bridge opens after 10 to
         100 ms, and after a hung program 0xE02B reads 36. A bridge that cannot be shorted safely opens too, after a disable
         as well (item 6). Where a fall may hurt somebody use a brake that closes by itself. A stop only limits the fall.
       - *The short:* a disable, the CAN timeout and most other faults. The arm sinks. A clear and a disable leave it there.
       - *A short without a cause.* The drive may short the motor (fault bit 23) although no load runs away. In simulation 3
         of 2400 random drives did. A load then sinks. Catch it as in item 8. **The short is weaker than the drive:** in 1 of
         20,000 later cases it could not brake a load that the drive could hold, and the load ran away. So a load that sinks
         fast in item 9 is too heavy for this joint without a brake. Never switch this rule off (0xE029 = 0) for a joint that
         carries a load.
       - *Without a braking limit* the example joint with 9 Nm was held up to 1.5 rad/s at the output in simulation. Pushed
         faster, the firmware shorts the windings by itself (fault bit 23).
    5. **Position after a power-up.** This counts from the moment the arm is fitted (item 7). Put the arm on its stop. After
       every power-up, and after an encoder fault, compare the reported position (0x063) with the real one: an inclinometer
       on the arm, or a mark on the joint at a known angle, is good enough for 20 degrees. It is right only within half a
       motor turn of the saved zero: 180 / 9 = 20 degrees at the output with 9:1. A joint that starts further away reads
       wrong by whole motor turns, 40 degrees each. A position command then drives the arm to the wrong place. If it is off,
       set the zero again with the arm on its stop and the bridge off (0x08C = 1), and save, before any position command.
    6. **The magnet check, then the braking limit, still without the arm.** An error of the measured angle, for example from
       a magnet off centre, makes the current swing once or twice per turn of the motor. The firmware's limit for the supply connector counts that swing. At high
       speed it can then take nearly all the torque away, with no fault bit and no register that shows it (step 30, item 4).
       `md_bench.py` works out what the limit would count with your heaviest load, in A. Both checks come from simulation:
       each of them caught all 27 bad cases. Of 180 cases with ordinary good motors the first refused one, the second none.
       Neither has ever run on hardware.
       - **First check: only reading, nothing turns.** It needs the last calibration, made with the most current that the
         motor stands (item 2). For the example, 9 Nm up to 5 rad/s on a battery that falls to 40 V: `magnet --load 9Nm
         --speed 5 --bus 40`. The load is the torque at the output, and the gear's friction comes on top: add it. A plain
         number is the motor current in A. The speed is the highest one that the joint will use, in rad/s at the output. The
         bus is its lowest voltage with that load, 24 V or more.
         - *YES* (it counts under 9.2 A): the magnet is good enough. Go on with the braking limit.
         - *NO:* this is not certain, because 0xE02C contains friction too. The program names the bandwidth (0x018) that
           would be enough. Do the second check. If the program says that the load alone is too much, also with a perfect
           magnet, then less load, less speed or a higher bus voltage helps.
           So does a supply lead with more inductance, together with its setting 0xE01F (see "The board gets its own lead" at
           the top): 1 from 1.0 m of two wires tied together, or 0.4 m of loose ones; 2 from 2.4 m, or 0.95 m.
         - *NO ANSWER:* 0xE02C is 0. Calibrate again.
         - **The connector limits the example joint too, with a perfect magnet.** The supply connector carries 10 A, and the
           current that the bridge draws in pulses counts as well. Calculated for 9 Nm on 40 V, with 21 pole pairs, 0.136 Ohm
           and 100 uH, the full torque is there up to this speed at the output: 11 rad/s with 0xE01F at 0, 21 rad/s at 1. At 2
           the bus voltage is the limit before the connector. Above that speed the torque falls, and a load can run away.
           That a longer lead helps holds for this board and for a lead of 0.3 uH or more. A shorter one can resonate with
           the board's capacitors, and then the connector carries more current, not less.
       - **Second check, only after a NO: the free motor turns.** Nothing on the shaft, on the battery of item 3, because a
         supply that takes no current back can trip on over-voltage with a free motor and an error of only 2 to 3 degrees.
         0xE014 stays at 0 A, maxTorque small (item 2), 0x018 as you will use it, and no position limits yet, because the
         motor turns out of them. The velocity gains are those of step 31, item 5.
         1. `hold velocity 5 --free`, or less if the joint is slower. `--free` tells the program that the shaft carries no
            load. Type higher targets in small steps, up to the highest speed of the joint. *If the drive trips on the way,
            that counts as a NO.*
         2. When it runs at that speed, type the load and the bus voltage, here `magnet 9Nm 40`. The first check has printed
            this line for you, with the load in A. The program reads the current 100 times in about a second. It writes
            nothing.
         3. Type `0`, wait until the motor stands, then Enter and `quit`. Do not press Enter at speed: the short then brakes
            hard.
         4. *YES* (under 8.0 A): the magnet is good enough up to this speed. *NO:* see the next point. *NO ANSWER:* the
            program says why. Do what it says and type the line again.
       - **After a NO of the second check:** centre the magnet and calibrate again. If that is not enough, raise 0x018, with the drive off, to
         the value that the first check named, within the table "Bandwidth" above. Then start again with the first check. A
         plain "at least 300 Hz" is not enough as a rule: in simulation it cured 26 of the 27 bad cases. *Stop: no YES from
         either check. Hang no load on this joint, or use only a speed at which it says YES.*

       **Then the braking limit.** Set 0xE014 to **20 A, or to the holding current I if that is higher**, and save. 20 A is
       what was simulated: with it the catch of 9 Nm worked from 14 V up. At 0 A it failed on a bus of 22 V and less, and
       with the motor of 0.03 ohm on 30 V and less. It is the amplitude of the motor current, not the current in the battery.
       Then `hold torque 0`, still without the arm. The script prints 0xE028 all the time, and it refuses to start when
       configStatus (0x814) shows bit 31. *Stop, no arm and no weight: 0xE028 contains 8, or configStatus shows bit 31.* A
       fault or a disable would then open the bridge instead of shorting it, and a load would fall. After an over-current the
       bridge can open without that warning.
    7. **The velocity controller, then the arm.** This step uses velocity mode, because the catch was simulated in it. Its
       gains 0x040 and 0x041 are 0 after a first load. **With both at 0 the drive is on and gives no torque: a load then
       falls, and the firmware's rule for a load that runs away does not act.** A short comes only in the end, from the
       over-speed trip: in simulation the example joint fell at 18 rad/s after 0.5 s and was shorted at 35 rad/s. `hold` and
       `catch` refuse to start with both at 0. The simulated joint (0.243 kg m^2 at the output, all inertia together) had
       10 Nm per rad/s and 50 Nm per rad, and a torque limit (0x112) of 20 Nm. Yours needs its own values.
       - Supply off. Fit the arm without a weight, resting on its stop. **The arm is a load too:** from here on the stop rule
         of item 1 counts. Switch on, check the position as in item 5.
       - **Open:** there is no rule yet for calculating the gains of another joint. This is by trial.
       - `write motorVelPidKp X` with a small X, then `hold velocity 0`. Type small targets to turn the arm slowly, and note
         which sign lifts it. Raise 0x040, then 0x041, until it follows the speed and stands still at 0 rad/s without
         shaking. Before the arm is lifted, raise maxTorque (0x112), which item 2 set small: it must be above the torque of
         the heaviest load, or 0 for no limit.
       - Put the arm back on its stop, target 0, Enter, `quit`. When nothing turns, the short ends by itself about 1 s after
         it began. When 0xE024 reads 0: `write runSaveCmd 1`.
    8. **How to catch a load that sinks on the short: type `catch` and Enter in the same program.** `hold velocity 0` runs.
       Press Enter **once**: it stops all messages, stays open and sends nothing. Watch the arm sink. Type `catch` and Enter.
       The program then holds the arm again as before. At the end, with the arm on its stop: Enter and `quit`.
       - **The arm sinks until the word is typed,** at about 1.1 rad/s in the example, and then about 0.06 to 0.2 rad more
         until it is caught (simulation; the time on a Pi with a CANdle is not known). So reckon the way first: sinking speed
         x your time to type + 0.2 rad. At 1.1 rad/s from 1 rad above the stop that leaves 0.7 s; 2 s need 2.4 rad. If the
         way is too short the arm lands on its stop, at the sinking speed.
       - A second empty line ends the program. Then only a new one can catch: `--yes catch velocity`. It has to start first,
         and the arm sinks meanwhile. The same after Ctrl-C or a lost link.
       - If 0xE028 contained 8 at the stop, or there is no encoder angle, the program ends by itself and offers no catch.

       What the catch does, and what another host would have to do: **every try repeats all four steps:** clear (0x08A = 1),
       write the mode (0x140, the stop has set it back to 0), write the target, enable (0x142 = 39). The target is
       **0 rad/s** in velocity mode. In a position mode it is the position the arm has **now**: read 0x063 and write it to
       0x150. The board keeps the old target, and the arm would jump back to it. If you send the four in one message and the
       board refuses one of them, the enable does not start either ("Host tools").
       - In the first 0.3 s of the short the enable is refused with error -5. It is also refused with -5 while a fault is
         still there, when opening the short is not safe, and when the bus reading has stopped. Try again at once. In
         simulation 9 Nm sank 0.30 to 0.57 rad in all when the host asked at once and kept asking.
       - **An accepted enable opens the bridge for 7 to 8 ms, and a fault in that time lets the arm fall** ("What a disable
         does"). So nobody is under the arm during a catch, and the stop or the brake is in place. A disable or a lost link
         in that time puts the arm back on the short, and the next enable is accepted about 0.3 s later. A clear in that time
         does not keep the bridge open longer. After a fault in the start the firmware measures the current zero again at the
         next one: the bridge was then open for about 14 ms at most in simulation.
       - **An answer without an error is not yet a catch.** Read the status 50 ms later and check that the drive runs, before
         you rely on it: 0x142 must read 39 (0x27; 64 or 0x40 means that the enable was refused), 0x141 must show your mode,
         and bit 14 of 0x805 must be 0 (the bridge switches). The board can accept an enable and still give it up after 1 s
         without a start. The load is then still on the short and sinks. If the short may not open yet, for example at 62 V
         or more on the bus, the enable waits for up to 1 s. If the messages stop meanwhile, the board takes that enable back
         when its command timeout runs out: the arm stays on the short. Then do all four steps again.
       - **Try for 1 s at most;** the script stops by itself then. After that do not type `catch` again, and let the arm sink
         onto its stop. Read the fault word (0xE000) and 0xE024. If 0xE024 contains 8, **there is no encoder angle.** No
         enable will work until the encoder reads again, and the short ends only when the supply is switched off, which drops
         the arm. So let it reach the stop first.
    9. **Test the catch, first with the bare arm, then with a small weight.** Small means 3 Nm at the output at most, the
       least that was simulated, or a third of your heaviest load if that is less. The stop must bear the fall from the
       height you use: 3 Nm x 1 rad = 3 J, and the arm's own. A thick block of foam or rubber, fixed so that the arm cannot
       miss it, is a soft stop: drop the arm with its weight on it by hand once, with the board off.
       **How fast another joint sinks on the short is not known in advance.** The 1.1 rad/s are for 9 Nm on the example.
       Measure it here with the small weight, from a video, before you hang on more. Measure your time to type as well.
       - The bare arm first: `hold velocity 0`, lift the arm at about 0.3 rad/s to about 1 rad above the stop, then target 0
         again. Press Enter once, watch the arm sink, then `catch` and Enter, as in item 8. If the arm is too light to sink,
         the short ends by itself about 1 s after it began. Catch it before that. Then move it back to the stop, target 0,
         Enter, `quit`.
       - Hang the weight on with the arm on its stop and the supply off. Switch on, check the position, and do the same. The
         arm sinks before the catch. *Stop: it falls instead of sinking, or it is not caught within 1 s of the first try.*
       - **Compare the magnets again before you hang on more.** This was the first short with speed and current. Take the
         weight off, arm on its stop, supply off, VBUS under 1 V. Measure as in step 31, item 4. If the motor cannot be
         turned by a drill any more, turn the arm by hand and read voltage and frequency on a scope. *Stop: as there.* Weaker
         magnets give less torque for the same current, so the same load needs more current.
    10. **Hold**, with `hold velocity 0`. Lift the same small weight again and hold it still for 1 min. *Stop: it sags, or
        0xE028 contains 8 while it holds.*
    11. **Move.** Lower it slowly, then faster, up to the joint's top speed. Read VBUS over CAN (0x811). *Stop: VBUS over
        60 V, or the weight runs ahead of the command, or it stays behind the command.* If it stays behind and no fault bit
        is set, think of the magnet first (item 6). Before each higher speed put the arm on its stop and read 0xE005 (3500
        rule of step 24).
    12. **More weight, in steps.** Before each heavier one put the arm on its stop and read 0xE005, 0xE025 and 0xE027, with
        the CAN traffic you will use. *Stop: over the limits of step 24.* Reckon the way of item 8 again with the speed you
        measured: a heavier weight sinks faster. Then repeat items 9 to 11.
    13. **To let the arm down on purpose:** drive it onto its stop, target 0, Enter, `quit`. When it rests there the short
        ends by itself after about 1 s and 0xE024 reads 0. From then on the bridge is open: do not lift the arm, because
        nothing brakes it when it drops back.
        **If 0xE024 does not go to 0,** something still turns the shaft, or the encoder gives no angle (then it contains 8).
        Leave the arm on its stop and switch the supply off. That is the only way, with a CANdle and with every other
        adapter. `write state 64` and the word `disable` do not help: a disable does not end a short, and while `hold` still
        runs it does the same as Enter, only at once.
