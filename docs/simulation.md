# Simulation report

The design record in `docs/design/` (11 Dec 2026, corrected 12 and 13 Dec 2026) re-checked several results below by
hand. Where it supersedes one, a dated note at the top of the section says so; the original text is kept as it was.
References to docs/firmware.md mean the firmware notes, kept in a separate private repository.

## Layout rev C (current board): switching loop and ringing

> **Note, 12 Dec 2026.** These extractions used the stack-up of the time: 35 um copper on In1-In3 and
> the older layer heights. The board is now 70 um on all six layers with a thinner middle prepreg
> (`tools/stackup.py`), and the power stage has been re-routed since rev C. `sim/loop_revc.py` now takes
> its copper heights and thicknesses from `tools/stackup.py`; the loop and gate inductances below have
> not been re-extracted with it. Treat the 2-3 nH figures as rev C values until they are rerun.

Run 2-3 Dec 2026 on the routed rev C copper. Scripts: `sim/revc_extract.py` (KiCad python, dumps the
power-stage copper), `sim/loop_revc.py` (FastHenry2 3.0 model built from that copper),
`sim/double_pulse_revc.py` (LTspice 26 double pulse), `sim/run_revc_batch.sh`, `sim/run_dp_revc.sh`.
Results in `sim/out/revc_*.txt` and `sim/out/double_pulse_revc_*`.

### What changed in the method

The rev A / B loop numbers came from hand-drawn stick models. Rev C is extracted from the board: every
copper layer of VBUS, the phase, the low-side net and GND is rasterised (zone fills, tracks, pads), every
via becomes a barrel, and the MOSFETs, shunts and all 27 DC-link / commutation capacitors become straps.
A second port follows the routed GLx trace, the gate resistor, C45 (VGLS) and U4, which gives the
low-side gate loop and the inductance it shares with the power loop (common-source inductance).
That shared inductance matters because the DRV8353 sources turn-on gate current from VGLS, which is
ground referenced, while it sinks turn-off current into SPx (Kelvin at the low-side source on A and C;
SPB is grounded at U4, so phase B has no Kelvin return).

Checks before use:
- **Raster vs solid strip.** A shorted F.Cu / In1.Cu strip pair, per mm (end effects cancelled by
  two lengths): solid segments 0.0534 nH/mm; raster 0.0597 (0.5 mm grid) and 0.0564 (0.25 mm). That is
  first-order convergence onto the solid answer (Richardson 0.0531). Palmer's fringing formula gives
  0.0580. A raster reads high by about 12 % at 0.5 mm and 18 % at 0.75 mm; the board numbers below are
  corrected by that.
- **MOSFET model against the ISC022N10NM6 datasheet (Rev 2.1).** Gate charge at 50 V / 25 A:
  Qgs 21.8 nC (24 typ), Qgd 11.4 nC (11.9), Qg 71.9 nC (73), plateau 4.37 V (4.4). The rev A / B fit
  put the plateau at 3.35 V, which made turn-off too slow, and is replaced (Vto 3.6, Kp 85,
  Cgdmax 1.5n, Cjo 11.5n). Body diode at VR 50 V, IF 25 A, 1000 A/us: Qrr 379 nC, trr 35 ns
  (325 / 28 typ, 488 / 42 max).
- **Second MOSFET model.** Infineon's own LTspice model of the BSC027N10NS5 (OptiMOS 5, SuperSO8,
  100 V, 2.7 mOhm, the closest part in a vendor library on hand). It is an independent check on turn-off.
  **Corrected 24 Dec 2026:** this page said that its body diode has no recovery charge. It has: 333 nC in 32 ns, simulated at the test
  conditions of the fit above. (Recovery charge is what a diode still carries backwards for a moment when it is switched off.) So its
  diode-recovery spike is a second estimate, not a lower bound.

### Loop inductance (FastHenry, 100 MHz)

> **Note, 11 Dec 2026.** A second check of the board re-extracted these loop inductances on the current
> copper. The figures below are within +9 % of that re-extraction. Block 01 of the
> design record uses them as they stand (2.0-3.0 nH).

| Phase | Full board, 0.75 mm | Phase strip, 0.75 mm | Phase strip, 0.5 mm | Estimate | Rev B (hand model) |
|---|---|---|---|---|---|
| A | 3.57 nH | 3.60 | 3.35 | **3.0 nH** (2.5-3.6) | 2.96 |
| B | 2.28 nH | 2.70 | 2.42 | **2.0 nH** (1.7-2.4) | 2.70 |
| C | 3.53 nH | 3.39 | 3.22 | **2.95 nH** (2.5-3.5) | 2.96 |

The ranges include the MOSFET package: modelling the clip at 0.35 mm instead of 0.6 mm above the board
lowers phase A by 0.46 nH. The 1.0 mm grid (A 5.29 nH) broke thin copper apart and is not used.

Low-side turn-on gate loop (phase strip, 0.75 mm): A 16.9 nH, shared with the power loop 1.53 nH;
B 18.6 nH, 0.27 nH; C 21.7 nH, 1.14 nH. Phase B's low-side source goes straight into the ground
plane, so almost none of its power loop is in its gate loop. Its turn-on edge is therefore the fastest.

### Double pulse, 60 V, 80 A (the 2 s peak), worst of the best and high estimates

> **Note, 24 Dec 2026.** These runs were made with the board before change list D36 and with the gate currents named in each row. The setting is
> now **100 / 100 mA** (D37). The 2 s peak is 34.8 A at 48 V and 31.8 A at 60 V, not 80 A. The runs look at the FET's own voltage. The voltages at the
> driver's pins, which decided D36 and D37, are in change list section 18.

| IDRIVEP / IDRIVEN | High-side spike at low-side turn-on (diode recovery), A / B / C | Low-side turn-off, A / B / C | Vendor model turn-off, A / B / C |
|---|---|---|---|
| 50 / 100 mA | 56 / 56 / 56 V | 67 / 65 / 67 V | |
| 100 / 200 mA | 58 / 58 / 58 V | 73 / 68 / 73 V | |
| **150 / 300 mA** | **60 / 70 / 61 V** | **77 / 72 / 78 V** | 86 / 80 / 87 V |
| 300 / 600 mA (rev B setting) | 75 / **101** / 84 V | 86 / 79 / 88 V | 99 / 91 / **101** V |
| 450 / 900 mA | 86 / **101** / 98 V | 92 / 85 / 96 V | 108 / 98 / 109 V |

"101 V" is the model's avalanche clamp: the diode snaps off and the voltage sits on the clamp.

Sensitivity:
- **Diode recovery charge (TT 8 / 12 / 18 ns, about 0.7x / 1x / 1.5x the fitted value).**
  - At 300 / 600 mA phase B reads 82-91 / 101 / 101 V, and A and C 64-68 / 73-84 / 98-101 V.
  - At 150 / 300 mA, with 18 ns, A reads 72 V, B 88-98 V and C 79-80 V.
- **RC snubbers fitted (2.2 Ohm + 2.2 nF, R30-R32 / C23 / C27 / C31).**
  - At 150 / 300 mA: 58 / 61-68 / 58 V.
  - At 300 / 600 mA: A 62-64 V, C 74-76 V, but phase B stays on the clamp.
- **20 A instead of 80 A, at 300 / 600 mA:** turn-on 65-75 V, turn-off 64-66 V on every phase.
- **Ringing:** 73-104 MHz, highest on phase B.

### What this means

> **Note, 24 Dec 2026.** Superseded by change list D37: the gate currents are 100 / 100 mA. The text below is kept as it was, for 150 / 300 mA. At
> 20 A rms and 48 V the hottest FET now loses 2.4 W in switching (2.9 W at 60 V), and the six FETs 21.8 W.
>
> **Note, 11 Dec 2026.** Blocks 01 and 02 adopt IDRIVE 150 / 300 mA from this section. Two points below are
> superseded:
> - The switching-loss cost was estimated with the old docs/thermal_layout.md method (40 kHz). Block 01
>   computes it directly: at 50 kHz, 150/300 mA and 20 A rms, 1.4 W switching in the hottest FET at 48 V
>   (1.7 W at 60 V), 15.5 W for all six FETs.
> - Block 01 proposes keeping the snubbers DNP, with an MPN on C23/C27/C31: at 150/300 mA they do not lower
>   the governing low-side turn-off peak (78 V with and without) and they add 1.19 W at 60 V. Block 02 still
>   advises fitting them on the first boards. The change list keeps them DNP.

- The rev C re-route did not make the switching loop worse. It is 2-3 nH, the same as the rev B estimate.
- The rev B gate-drive setting (IDRIVEP 300 / IDRIVEN 600 mA) is not safe for 80 A peaks at 60 V.
  - Phase B's turn-on edge is fast enough (4.4 A/ns) that its high-side spike depends on how softly the
    real body diode recovers, which no model here captures.
  - The vendor model puts low-side turn-off at 99-101 V.
  - At 20 A it is fine.
- **Start at IDRIVEP 150 mA / IDRIVEN 300 mA** (docs/firmware.md; until D37, now 100 / 100 mA).
  - The worst 80 A case is then 72-78 V at turn-off (80-87 V with the vendor model) and 60-70 V at
    turn-on. Only the slow-recovery bracket on phase B reaches 88-98 V.
  - With the snubbers fitted, the spike is 58-68 V.
  - Snubbers: do not fit them (DNP). Fit them only for the first double-pulse comparison (blocks 01, 02; this line said
    "fit on the first boards" until 22 Dec 2026).
- **Cost: switching loss.** Slower edges roughly double it. By the docs/thermal_layout.md method
  (48 V, 20 A rms, 40 kHz) it goes from about 1.2 W to about 2.4 W per phase, about +3.5 W for the
  board. This is a hand estimate, not simulated.
- IDRIVE can be changed over SPI while running, so firmware could use 300 / 600 mA below about 40 A and
  drop to 150 / 300 mA above it. Not modelled, and out of the question since D37.
- **Measure before trusting any of this.** Run a double pulse at 60 V on a built board, with a short
  ground spring on the probe, at phase B's high side. Raise IDRIVE only if the measured spike leaves
  margin.

Not covered: temperature (hot R_DS(on), hot recovery charge), the high-side turn-on / low-side
recovery event (the mirror case, assumed similar), DRV8353 output resistance beyond the Thevenin
IDRIVE model, the DRV8353 pin stresses (SHx / VDRAIN to the pins the datasheet names, guard D9; simulated on 24 Dec 2026, change list section 18),
one-element LTspice checks of Coss and R_DS(on) (checked by hand only), and Infineon's OptiMOS 6
model (not on hand; worth downloading for a recovery-accurate check if Infineon models recovery for
this family). The turn-on gate current returning through ground is an inference: the DRV8353
datasheet says the gate loop returns at SPx, but the pull-up current comes from VGLS, whose
capacitor (C45) is tied to ground.

## DC-bus resonance and PWM frequency for the CubeMars motors (3 Dec 2026)

> **Note, 11 Dec 2026.** Block 03 of the design record supersedes the bus-ripple hand check below. Î/(8 C fsw)
> is a bound only at unity power factor. With reactive current the charge swing doubles, to Î/(4 C fsw), and
> the switched model reaches 0.96 of that. The "about 1.0 V" for the bank alone at 40 kHz is 1.73 V at the
> AK10-9's 10.6 A. Block 03 confirms the bank capacitance per part (0.80 / 0.62 uF at 48 / 60 V, within 1 %),
> the motor / bank modes (3.42 / 2.70 / 1.80 / 1.40 kHz) and the wiring rule against a 0.3 m lead.

Method from an earlier 48 V inverter DC-link resonance study (unpublished). Scripts: `sim/inverter_ripple.py` (ideal SVPWM
inverter and motor), `sim/bus_ripple.py` (bus network, poles, ripple), `sim/fsw_select.py`
(selection). Results: `sim/out/bus_poles.log`, `bus_sweep.json`, `fsw_select.txt` / `.png`.

**Model.**
- **Inverter:** an ideal switched SVPWM inverter (centre aligned, min-max injection) drives each motor
  as R, L and back-EMF. Its DC-link current is solved per harmonic, up to 1 MHz, through the bus
  network.
- **Bus network:** board bank, Micro-Fit lead, supply, and optionally other boards on a daisy chain
  with their carriers aligned.
- **Modes:** poles and Q come from the generalised eigenvalues of the network, not from the width of
  the |Z| peak.

**Checks.**
- **DC-link RMS current:** within 0.7 % of Kolar & Round (IEE Proc. EPA 2006) for M 0.3-1.1.
- **Eigenvalues:** exact against a closed-form R-L-C case.
- **Bus impedance:** matches LTspice AC exactly (0.00 %, 1 kHz-1 MHz).
- **Step size:** 200 to 800 points per PWM period changes the ripple by 1.4 % (400 used).
- **Inputs:** an independent agent re-derived every datasheet input. That check moved the
  capacitor bias range to TDK's own data.
- **Bus ripple hand check:** Î/(8 C fsw) gives about 1.0 V p-p for the bank alone at 40 kHz,
  against 1.9 V simulated for battery 1 m. The cable resonance below fsw accounts for the rest.

**Inputs.**

| Input | Value | Source |
|---|---|---|
| Motors, R_LL / L_LL | AK70-10 KV100 272 mOhm / 113 uH; AK10-9 V2 KV60 195 mOhm / 181 uH; AK70-9 V3 KV60 475 mOhm / 408 uH; AK60-6 V3 KV80 595 mOhm / 676 uH | DATASHEET, cubemars.com product pages |
| Motor current | rated / peak "ADC", taken as phase amplitude | CubeMars does not state the basis |
| Board bank | 24x C3216X7S2A225K160AB: 0.80 uF at 48 V, 0.62 uF at 60 V (TDK data), 0.90 uF upper corner; ESR 27 mOhm per part at 40 kHz | DATASHEET (TDK reference data); upper corner ASSUMED |
| Lead | Micro-Fit 3.0, two 18 AWG wires per pole, 0.3 / 1 / 2 m | ASSUMED (no MAB cable spec published) |
| Lead loop inductance | 0.50 / 0.75 / 1.30 uH/m: bundled / twisted / loose | (mu0/pi) acosh(D/2a) x 1.138, FHWA measured-to-formula calibration |
| Lead resistance | 20.9 mOhm/m (x 1.5 for skin and proximity effect in the nominal case) | DATASHEET; factor ASSUMED |
| Contacts | 4-20 mOhm | Micro-Fit 10 mOhm max per contact, DATASHEET |
| Battery | 25-80 mOhm, 0.4-3 uH | 13S Li-ion pack, ASSUMED |
| MAB PDS | 282 uF hybrid polymer, 1.35 mOhm path | PUBLISHED-DESIGN; bank ESR 3-8 mOhm ASSUMED |
| Bench supply | 0.72-6.12 mF output, ESR 3-30 mOhm | EA PSI 9000 datasheet values |

**Bus modes.** With only about 19 uF on the board, the board / lead resonance sits at 17-77 kHz for
one board and 60-136 kHz between boards on a chain.

| Damping | One board, Q | Chained boards, Q | Criterion |
|---|---|---|---|
| Nominal | 3.2-6 | up to 8.7 | Q <= 1.5 |
| Least damped: every loss term at its minimum, DC wire resistance | 8-16 | about 20 | |

Every network fails Q <= 1.5, as the MD80's own ceramic-only DC link would. The MAB PDS's polymer
bank adds a well-damped 8 kHz mode (Q 1.3) but does not damp the lead mode.

The 10x rule (two-sided reading): the lead mode can never be 10x away from fsw in either
direction. The mode between the motor inductance and the board bank is 1 / (2 pi sqrt(L_LL C_bank)):

| Motor | Motor / bank mode | Rule needs fsw >= |
|---|---|---|
| AK70-10 | 3.42 kHz | 34 kHz |
| AK10-9 | 2.70 kHz | 27 kHz |
| AK70-9 | 1.80 kHz | 18 kHz |
| AK60-6 | 1.40 kHz | 14 kHz |

**Results, 48 V, rated current, nominal damping.**

Bus-ripple ranges run from the lowest-current motor (AK60-6, 3.8 A) to the highest (AK10-9, 10.6 A);
ripple scales with motor current. Each value is the worst over bank C, lead L' and M for that motor
(`sim/fsw_table_check.py`).

| PWM | AK70-10 current ripple | AK10-9 / AK70-9 / AK60-6 current ripple | Bus ripple, battery or PDS on a 1-2 m lead | Bus ripple, one board on a 0.3 m lead to a bench supply or PDS | Board + motor loss vs 40 kHz |
|---|---|---|---|---|---|
| 20-28 kHz | 63-88 % | 21-39 % | 3.1-16 V p-p | 6.6-26 V p-p | -0.2 to -1.2 W |
| 32 kHz | 55 % | 19-25 % | 2.8-7.7 V | 4.2-12 V | -0.2 to -0.5 W |
| 40 kHz | 44 % | 15-20 % | 1.4-3.8 V | 2.6-7.4 V | 0 |
| 48 kHz | 37 % | 13-16 % | 1.3-3.4 V | 2.0-5.6 V | +0.2 to +0.5 W |
| 60 kHz | 29 % | 10-13 % | 0.9-2.4 V | 1.3-3.7 V | +0.4 to +1.2 W |

At 48 kHz, the motors other than the AK10-9 stay at or below 2.2 V on 1-2 m leads. The AK10-9 at its
10.6 A rated current reaches 3.4 V, on a PDS with a 1 m lead.

- **Audible-tone floor:** fsw - 5 fe at no-load speed > 20 kHz. It needs at least
  28.4 kHz for the AK70-10 (fe 1680 Hz) and 25 kHz for the others.
- **Capacitor ripple current:** 0.2-1.6 A rms per bank part, under 0.1 W each.
- **Lead ripple current:** reaches 5.5-15 A rms on the worst short-lead network at 48 kHz (AK60-6 to
  AK10-9). That is comparable to the MD80's 10 A RMS connector rating, so short stiff leads also heat
  the connector.

**Choice.**
- **Default 48-50 kHz for all four motors.** It passes the tone floor and the 10x rule on every
  motor. Current ripple is 13-16 % of rated on the AK10-9 / AK70-9 / AK60-6 and 37 % on the AK70-10.
  - AK70-10, AK70-9 and AK60-6: bus ripple is at most 2.2 V p-p on 1-2 m leads and in chains.
  - AK10-9 at its full rated current: 2.0-2.3 V on most 1-2 m networks, but 3.4 V on a PDS with a
    1 m lead.
  - Short 0.3 m leads to a stiff supply: 2.0-5.6 V.
  - The AK10-9 needs 60 kHz to stay under 2.4 V on every 1-2 m network. That costs about 0.7 W more
    than 48 kHz.
- **Firmware timer:** TIM1 ARR 1600 at 160 MHz gives 50.0 kHz.
- **Cost against 40 kHz:** 0.2-0.5 W more loss at these motors' rated currents. The duty limit for
  two-shunt sensing drops from about 92 % to about 90 %.
- **AK70-10 at 60 kHz** if its ripple must stay under 30 %. That costs about 0.5 W more and caps duty
  near 88 %. Check the current-sense window first.
- **40 kHz (the MD80's loop rate)** is fine for the AK70-9 and AK60-6: current ripple 15 %, bus at
  most 2.6 V on 1-2 m leads. The AK10-9 at rated current reaches 3.2-3.8 V there. Short stiff leads
  see 2.6-7.4 V.
- **Avoid 20-32 kHz:** 2 fsw lands on the short-lead modes. It also breaks the tone floor and the
  10x rule for the AK70-10.
- **Wiring rule** (D18, 22 Dec 2026; it was "1 m or more", and no 0.3 m lead on a stiff supply):
  - The lead needs at least 0.3 µH loop inductance. That is 0.23 m at 1.30 µH/m or 0.6 m at 0.50 µH/m.
  - The firmware's lead setting (0.3, 0.5 or 1.2 µH) must not be above the lead's real value. It lowers the motor current for a short
    lead (block 03, Connector current).
  - Each board gets its own lead to the supply. No board gets its power through another board's J2.
  - The supply end is a battery, or has 150 µF or more of low-impedance capacitance (100 µF calculated, 150 for tolerance and bias
    loss). Never a small ceramic or film capacitor alone. The 1.2 µH setting needs that capacitance whenever more than one board
    shares the supply.
  - The reason: a small capacitor at the far end, such as another board's bank, sits in series with this board's bank and
    resonates with the lead near 100 kHz, twice the PWM frequency.

  Largest connector current when the firmware holds its limit, A rms (limit 10). `sim/connector_supply_end.py`, 22 Dec 2026, least
  damping, calculated, not measured:

  | Supply end | 0.3 µH setting | 0.5 µH | 1.2 µH |
  |---|---|---|---|
  | Own lead, bare battery, 0 / 1 / 3 / 6 other boards | 4.30 / 4.90 / 5.88 / 6.38 | 6.96 / 7.89 / 8.85 / 9.52 | 8.55 / **11.05** / 9.54 / 9.09 |
  | Own lead, bench supply, 0 to 6 others | 9.41 | 9.70 | 9.78 |
  | Own lead, 282 µF distribution board, 0 to 6 others | 7.04 | 9.63 | 8.94 |
  | Battery and one 22 / 47 / 68 µF capacitor | **32.2** / **15.4** / **10.2** | **10.5** / 9.07 / 9.36 | **20.4** / **11.5** / 9.45 |
  | Battery and one 100 / 150 / 470 µF capacitor | 8.49 / 7.77 / 7.13 | 9.55 / 9.79 / 9.83 | 9.17 / 9.04 / 8.92 |
  | Fed through another board's J2, 2 / 3 boards | **33.3** / **11.5** | **14.6** / 7.81 | **12.1** / **15.7** |

  The 11.05 A is the worst of 4 cases over the limit out of 3360: a bare 3 µH battery with exactly one other board on a 0.3 µH lead, at
  60 V, braking at top speed (9.61 A with nominal damping). The capacitor's resistance was 1 and 5 mΩ; 150 µF at 20, 50 and 100 mΩ also
  holds. The J2 row is from the script's short grid, the others from the full grid. The model has ideal switches, sinusoidal phase current, equal banks and one board
  switching at a time. Several boards switching at once on one supply were not run.
  Results: `sim/out/connector_supply_end.txt` (short grid) and `connector_supply_end_full.txt`.

  Damping (an RC damper at the supply or on the board) was not studied.
  The MD80 height envelope leaves no room for one on the board, and the earlier study found that damping at the
  far end fails when the lead inductance sits outside it.

**Not covered:**
- dead time;
- current-loop bandwidth against fsw;
- motor iron loss from ripple, which favours higher fsw;
- regen and load steps;
- hot-plug;
- the motor-lead resonance;
- a measured cable.

None of this has been measured.

## Layout rev B

> **Note, 11 Dec 2026.** The hot-plug row below (96 V with the 5.0SMDJ60A) is superseded. It used a fixed
> 20 uF bank. Block 03 of the design record repeats it with the TDK part's DC-bias-dependent capacitance
> (55.5 uF at 0 V, 15.6 uF at 60 V): a hot plug onto 60 V reaches 98-133 V, depending on loop resistance, lead
> length and TVS temperature (125.7-131.8 V on a 2 m lead with 41 mOhm loop). Every part on the bus is
> exceeded. Pre-charge is now a requirement (docs/firmware.md, "Pre-charge").

Changes driven by the rev A results below: D1 is now a 5.0SMDJ60A (SMC), the power stage
uses two top-side shunts (phases A and C) standing between the high-side FETs, and phase
B's low side returns straight into the GND plane.

| Check | Rev A | Rev B |
|---|---|---|
| Commutation loop, phase A/C (FastHenry, `loop_inductance.py --rev-b`) | 5.0 nH | **2.96 nH** |
| Commutation loop, phase B | 5.0 nH | **2.70 nH** |
| Hot-plug 60 V through 2 m cable | 106 V (SMBJ60A) | **96 V (5.0SMDJ60A)** |
| Double pulse 60 V / 80 A, diode-recovery peak (IDRIVE 300 mA) | 83 V | 86 V |
| Double pulse 60 V / 20 A | 76 V | 71 V |
| Double pulse 60 V / 80 A with snubbers fitted | 60 V | 66 V |

The shorter loop raises the ringing frequency (about 70 -> 95 MHz) but does not lower the 80 A
peak, which is set by the body-diode recovery of the ISC022N10NM6 at this gate drive. The
100 V FETs keep about 14 V of margin at the worst case; keep IDRIVEP at 300 mA and fit the
snubbers on the first boards. (Superseded by the rev C section above, which used 150 / 300 mA with the snubbers left off, and since 24 Dec 2026 by the 100 / 100 mA of change list D37: this netlist returned the
gate drive through 60 % of the loop inductance and used a MOSFET fit with a 3.35 V plateau, both of
which slowed the edges.)

Remaining layout weaknesses in rev B: crystal traces 18 / 26 mm (the MCU surroundings are full
of fan-out vias), gate traces 24-31 mm, and 52 reference designators hidden for lack of room.

# Rev A results (first layout pass)

Tools on the design laptop: FastHenry2 (loop inductance), LTspice 26 (switching and bus
transients), MATLAB R2026a + Control System Toolbox (current loop). Every run is a script
in `sim/`; plots and numbers land in `sim/out/`.

| Script | What it answers |
|---|---|
| `sim/loop_inductance.py` | Commutation-loop inductance of a half-bridge from the routed copper |
| `sim/double_pulse.py` | Switch-node overshoot and ringing at 48/60 V, 20/80 A |
| `sim/bus_surge.py` | Hot-plug overshoot and regenerative pump-up of the DC bus |
| `sim/connector_ripple.py` | Lead ripple current at every power factor (D18) |
| `sim/connector_short_leads.py` | The firmware's ripple coefficients for each lead setting |
| `sim/connector_supply_end.py` | What must stand at the supply end for the 10 A rule to hold. Short grid in 40 s, `--full` for the whole grid |
| `sim/foc_current_loop.m` | Current-loop margins, bandwidth and noise with the real sensing chain |

## 1. Commutation loop inductance (FastHenry2)

Phase B loop, following the routed copper: DC-link capacitor, VBUS pour, high-side FET,
phase pour, low-side FET, low-side pour and its 5 vias, Kelvin shunt on B.Cu, 3 ground
vias, meshed In1 GND plane back to the capacitor. MOSFET packages are modelled as 0.6 mm
straps.

| Case | L at 10-100 MHz |
|---|---|
| As routed (5 LS vias, 3 shunt GND vias) | **5.0 nH** |
| 10 LS vias, 8 shunt GND vias | 4.9 nH |
| High-frequency loop through the local 100 nF (C26) | 5.1 nH |

More vias barely help: the loop area is set by the MD80 geometry (DC-link row at
y = -7 mm, low-side FETs and shunts at y = -20 mm, shunts on the bottom side). 5 nH is
workable at 60 V with the drive strength below, but it is the number to attack in a
layout revision: moving the shunts to the top side next to the low-side sources, or
adding 100 nF 100 V 0402s directly across each half-bridge, would roughly halve it.

## 2. Double-pulse test (LTspice)

ISC022N10NM6 VDMOS model fitted to the Infineon datasheet Rev 2.1 (Ciss 5400 pF,
Coss 1200 pF and Crss 19 pF at 50 V, Qg 73 nC, Qgd 11.9 nC, Qoss 135 nC, Qrr 70 nC,
RG 1.4 Ohm), 5.0 nH loop, 15 nH routed gate trace, DRV8353 IDRIVE as set in firmware.

| Case | Low-side turn-off peak | High-side peak at low-side turn-on (diode recovery) |
|---|---|---|
| 60 V, 80 A, IDRIVE 300/600 mA | 64.8 V | **83.2 V** |
| 60 V, 20 A | 62.5 V | 75.6 V |
| 48 V, 80 A | 52.8 V | 77.1 V |
| 60 V, 80 A, IDRIVE 700/1400 mA | 64.9 V | **95.1 V** |
| 60 V, 80 A, RC snubber 2.2 Ohm + 2.2 nF fitted | 64.8 V | 60.3 V |

The critical event is not turn-off but the body-diode recovery of the opposite FET.
With IDRIVE capped at 300 mA source the worst case keeps 17 V of margin on the 100 V
parts; faster drive leaves under 5 V. Recommendation: keep IDRIVEP at or below 300 mA
in firmware, and fit the DNP snubbers (R30-R32, C23/C27/C31) on the first boards until
the ringing is measured. (Superseded: they stay DNP except for the first double-pulse comparison, blocks 01 and 02.) Ringing is 60-80 MHz; snubber loss at 40 kHz is about
0.5 x 2.2 nF x 60^2 x 2 x 40 kHz = 0.32 W per phase in the 0805 resistor, which is at its limit, so
use a 1206 or 2x 0805 if the snubbers stay.

![double pulse](../sim/out/double_pulse.png)

## 3. DC-bus transients (LTspice)

> **Note, 11 Dec 2026.** The hot-plug rows below are superseded by block 03 of the design record: with the
> bank's real capacitance against DC bias, a 60 V hot plug reaches 98-133 V whatever the TVS (see the note
> under "Layout rev B"). Block 03 reproduces this section's fixed-20 uF case (96.9 V against 96.4 V here).
> The regen results agree in kind with block 03.
>
> **Corrected 13 Dec 2026.** The 470 uF rule below is 25 % short. The firmware's real reaction time is the divider
> filter plus four PWM periods (115.2 us), not two periods, so a supply that cannot sink current needs 31.1 uF of
> external capacitance per amp of braking current, 623 uF at 20 A. Without it the firmware only catches braking
> currents up to about 0.39 A before the TVS conducts (block 03).

Bus: 24x 2.2 uF 100 V X7S, about 20 uF left at 60 V bias.

| Case | Peak bus voltage |
|---|---|
| Hot-plug onto 60 V, 0.5 m cable, SMBJ60A | 97.9 V |
| Hot-plug onto 60 V, 2 m cable, SMBJ60A | **106.2 V (exceeds 100 V parts)** |
| same, no TVS | 108.2 V |
| same, SMCJ60A | 103.7 V |
| same, **5.0SMDJ60A** (SMC package) | **96.4 V** |
| same, SMBJ60A + 100 uF electrolytic at the supply | 72.3 V |
| Regen 5 A into a supply that cannot sink, board caps only | 88 V (reaches 63 V in 12 us) |
| Regen 20 A, board caps only | 147 V (TVS overwhelmed) |
| Regen 20 A, + 470 uF external | 71 V |
| Regen 20 A, board caps, 5.0SMDJ60A | 81 V |

Findings that change the design or its operating rules:

1. **D1 should be a Littelfuse 5.0SMDJ60A** (5 kW, SMC/DO-214AB, 2.3 mm tall, fits the
   MD80 height envelope). The SMBJ60A cannot hold a 60 V hot-plug through a 2 m cable
   below 100 V. The D1 footprint is SMC now. **Never mate a power connector with the supply side live, at any
   voltage** (change list D13). This page used to allow a hot plug up to 48 V with a peak of about 85 V. Block 03
   gives 108.1 V at 48 V, so that is withdrawn.
2. **At 60 V the bus must be able to absorb regenerative energy.** 20 uF of ceramics
   charge 3 V in 12 us at only 5 A of braking current, far faster than a 40 kHz control
   loop can react. Run 60 V systems from a battery, or put at least 31.1 uF per amp of braking current on the bus
   near the actuators (623 uF at 20 A; block 03: 115.2 us / (66.7 - 63.0 V); this said 470 uF until 22 Dec 2026), or
   add a brake chopper.
   Firmware regen limiting (docs/firmware.md) still matters, but it is not sufficient alone.

![bus surge](../sim/out/bus_surge.png)

## 4. Current loop (MATLAB)

> **Note, 11 Dec 2026.** The sampling remark at the end of this section is superseded by blocks 04 and 07:
> the board has two shunts, the all-low-side state sits at the counter peak in PWM mode 1, and the CSA at
> gain 20 needs 1668 ns to settle, which caps the A/C duty at 90.8 % with a late trigger (83.3 % centred) at
> 50 kHz. (Since change list D37, 24 Dec 2026: 2625 ns and 86.0 %, because slower gates open the window later.) The +/-165 A here is the ADC full scale; the amplifier's linear range is +/-140 A nominal,
> +/-125 A worst case (block 04).

Discrete PI at 40 kHz, 1.5-sample delay, 0.5 mOhm shunt, CSA gain 20, 12-bit ADC
(80.6 mA/LSB, +/-165 A), 50 mA rms analog noise, SVPWM voltage limit at 48 V. Motor
R = 0.20 Ohm, L = 90 uH (assumed 8108-class actuator motor; replace with measured values).

| Target bandwidth | Phase margin | Gain margin | Closed-loop -3 dB | Noise at 20 A |
|---|---|---|---|---|
| 1.0 kHz | 76.5 deg | 16.5 dB | 1.36 kHz | 7 mA rms |
| 2.5 kHz (MD80 maximum) | 56.3 deg | 8.5 dB | 5.97 kHz | 52 mA rms |

The sensing chain supports the MD80's 2.5 kHz torque bandwidth with healthy margin. The firmware allows 1500 Hz at most (23 Dec 2026).
This table is for a loop at the MD80's rate. The firmware runs its current loop at 25 kHz, with more delay (block 07). The phase margin in its
own simulation is 61 deg at the default 500 Hz and 46 deg at 1500 Hz, worst of an inductance recorded right, 0.7 and 1.5 times.
Three-shunt sampling at the PWM valley needs about 1 us of CSA settling, which caps the
modulation at 92 % duty; above that, reconstruct the third phase from the other two.

![current loop](../sim/out/foc_current_loop.png)

## 5. Signal integrity (by calculation, not field-solved)

| Net | Routed length | Assessment |
|---|---|---|
| CANH / CANL | 54 / 37 mm | CAN-FD at 8 Mbit/s has ~15-25 ns edges; the on-board stub is far below the ~1.5 m critical length. Fine. |
| SPI3 (encoder + AUX1) | 30-34 mm, 2-3 vias | Fine at the AS5147P's 10 MHz. |
| HSE crystal | about 6 / 5 mm (HSE_IN / HSE_OUT), 1 via each | Rev C: Y1 and C68 / C69 sit on the bottom side under U5, measured from the routed copper of the LQFP-48 layout (5 Dec 2026). The 16 / 33 mm of the rev A packer placement is gone. |
| Gate drive GHx/GLx | 21-27 mm, 2 vias | Longer than ideal (target under 15 mm); included in the double-pulse model as 15 nH. |

## 6. Copper loss in the power path (by calculation)

> **Note, 11 Dec 2026, updated 13 Dec.** The "~9 W semiconductor loss" this section compares against is
> superseded: block 01 puts the six FETs at 21.8 W and the board at 24.8 W (20 A rms, 48 V, 50 kHz, Tj 150 C; 15.5 and 18.6 W until change list D37).
> Block 01 counts the phase copper at 0.39 W at that point. All six layers are now 2 oz.

Sheet resistance: 2 oz outer 0.25 mOhm/sq, 1 oz inner 0.49 mOhm/sq.

| Path | Estimate | Loss at 20 A RMS | at 80 A peak |
|---|---|---|---|
| Phase pour FET to wire hole (F.Cu + In4), per phase | 0.25 mOhm | 0.10 W | 1.6 W (2 s) |
| VBUS from Micro-Fit to the bridge (In4 plane + pours) | 0.7 mOhm | 0.07 W at 10 A input | |

Negligible next to the ~9 W semiconductor loss in docs/thermal_layout.md.

## Changes these results call for

> **Note, 11 Dec 2026.** Row 2 is superseded by IDRIVEP 150 / IDRIVEN 300 mA (rev C section; blocks 01, 02), and that by 100 / 100 mA on
> 24 Dec 2026 (change list D37).
> Row 3 is superseded: the snubbers stay DNP (blocks 01, 02).
> Row 5 is replaced by block 03's 31.1 uF per amp of braking current (623 uF at 20 A) and joined by the pre-charge
> requirement. The current list of board changes is `docs/design/09_change_list.md`.

| # | Change | Why |
|---|---|---|
| 1 | D1 SMBJ60A -> 5.0SMDJ60A (SMC footprint) | Hot-plug at 60 V exceeds 100 V otherwise |
| 2 | Firmware IDRIVEP <= 300 mA | Diode-recovery overshoot 95 V at 700 mA |
| 3 | Fit snubbers on first boards, 1206 resistor | Ringing damping until measured |
| 4 | Move Y1 next to the MCU | 16-33 mm crystal traces (done in rev C: about 5-6 mm) |
| 5 | Operating rule: 60 V only with a battery or >= 470 uF bus capacitance | Regen pump-up |
| 6 | Next layout: shunts to top side / extra local HF caps | Cut the 5 nH loop roughly in half |
