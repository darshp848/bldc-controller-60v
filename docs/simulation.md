# Simulation report

## Layout rev C (current board): switching loop and ringing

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
  100 V, 2.7 mOhm, the closest part in a vendor library on hand). Its body diode has no
  reverse-recovery charge, so it is a lower bound on the diode-recovery spike, and an independent
  check on turn-off.

### Loop inductance (FastHenry, 100 MHz)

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

- The rev C re-route did not make the switching loop worse. It is 2-3 nH, the same as the rev B estimate.
- The rev B gate-drive setting (IDRIVEP 300 / IDRIVEN 600 mA) is not safe for 80 A peaks at 60 V.
  - Phase B's turn-on edge is fast enough (4.4 A/ns) that its high-side spike depends on how softly the
    real body diode recovers, which no model here captures.
  - The vendor model puts low-side turn-off at 99-101 V.
  - At 20 A it is fine.
- **Start at IDRIVEP 150 mA / IDRIVEN 300 mA** (docs/firmware.md).
  - The worst 80 A case is then 72-78 V at turn-off (80-87 V with the vendor model) and 60-70 V at
    turn-on. Only the slow-recovery bracket on phase B reaches 88-98 V.
  - With the snubbers fitted, the spike is 58-68 V.
  - Fit the snubbers on the first boards.
- **Cost: switching loss.** Slower edges roughly double it. By the docs/thermal_layout.md method
  (48 V, 20 A rms, 40 kHz) it goes from about 1.2 W to about 2.4 W per phase, about +3.5 W for the
  board. This is a hand estimate, not simulated.
- IDRIVE can be changed over SPI while running, so firmware could use 300 / 600 mA below about 40 A and
  drop to 150 / 300 mA above it. Not modelled.
- **Measure before trusting any of this.** Run a double pulse at 60 V on a built board, with a short
  ground spring on the probe, at phase B's high side. Raise IDRIVE only if the measured spike leaves
  margin.

Not covered: temperature (hot R_DS(on), hot recovery charge), the high-side turn-on / low-side
recovery event (the mirror case, assumed similar), DRV8353 output resistance beyond the Thevenin
IDRIVE model, and Infineon's OptiMOS 6 model (not on hand; worth downloading for a recovery-accurate
check if Infineon models recovery for this family).

## Layout rev B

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
snubbers on the first boards. (Superseded by the rev C section above: this netlist returned the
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
the ringing is measured. Ringing is 60-80 MHz; snubber loss at 40 kHz is about
0.5 x 2.2 nF x 60^2 x 2 x 40 kHz = 0.32 W per phase in the 0805 resistor, which is at its limit, so
use a 1206 or 2x 0805 if the snubbers stay.

![double pulse](../sim/out/double_pulse.png)

## 3. DC-bus transients (LTspice)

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
   below 100 V. This needs the D1 footprint changed from SMB to SMC in the next layout
   pass. Until then, do not hot-plug above 48 V (peak scales with the bus: about 85 V at 48 V).
2. **At 60 V the bus must be able to absorb regenerative energy.** 20 uF of ceramics
   charge 3 V in 12 us at only 5 A of braking current, far faster than a 40 kHz control
   loop can react. Run 60 V systems from a battery, or put at least 470 uF on the bus
   near the actuators (the MAB PDS or an equivalent power board), or add a brake chopper.
   Firmware regen limiting (docs/firmware.md) still matters, but it is not sufficient alone.

![bus surge](../sim/out/bus_surge.png)

## 4. Current loop (MATLAB)

Discrete PI at 40 kHz, 1.5-sample delay, 0.5 mOhm shunt, CSA gain 20, 12-bit ADC
(80.6 mA/LSB, +/-165 A), 50 mA rms analog noise, SVPWM voltage limit at 48 V. Motor
R = 0.20 Ohm, L = 90 uH (assumed 8108-class actuator motor; replace with measured values).

| Target bandwidth | Phase margin | Gain margin | Closed-loop -3 dB | Noise at 20 A |
|---|---|---|---|---|
| 1.0 kHz | 76.5 deg | 16.5 dB | 1.36 kHz | 7 mA rms |
| 2.5 kHz (MD80 maximum) | 56.3 deg | 8.5 dB | 5.97 kHz | 52 mA rms |

The sensing chain supports the MD80's full 2.5 kHz torque bandwidth with healthy margin.
Three-shunt sampling at the PWM valley needs about 1 us of CSA settling, which caps the
modulation at 92 % duty; above that, reconstruct the third phase from the other two.

![current loop](../sim/out/foc_current_loop.png)

## 5. Signal integrity (by calculation, not field-solved)

| Net | Routed length | Assessment |
|---|---|---|
| CANH / CANL | 54 / 37 mm | CAN-FD at 8 Mbit/s has ~15-25 ns edges; the on-board stub is far below the ~1.5 m critical length. Fine. |
| SPI3 (encoder + AUX1) | 30-34 mm, 2-3 vias | Fine at the AS5047P's 10 MHz. |
| **HSE crystal** | **16 / 33 mm, 2-3 vias** | **Too long.** The packer placed Y1 away from the MCU. Move Y1 and C68/C69 within 3 mm of PF0/PF1 in the next pass; otherwise expect oscillator start-up margin problems. |
| Gate drive GHx/GLx | 21-27 mm, 2 vias | Longer than ideal (target under 15 mm); included in the double-pulse model as 15 nH. |

## 6. Copper loss in the power path (by calculation)

Sheet resistance: 2 oz outer 0.25 mOhm/sq, 1 oz inner 0.49 mOhm/sq.

| Path | Estimate | Loss at 20 A RMS | at 80 A peak |
|---|---|---|---|
| Phase pour FET to wire hole (F.Cu + In4), per phase | 0.25 mOhm | 0.10 W | 1.6 W (2 s) |
| VBUS from Micro-Fit to the bridge (In4 plane + pours) | 0.7 mOhm | 0.07 W at 10 A input | |

Negligible next to the ~9 W semiconductor loss in docs/thermal_layout.md.

## Changes these results call for

| # | Change | Why |
|---|---|---|
| 1 | D1 SMBJ60A -> 5.0SMDJ60A (SMC footprint) | Hot-plug at 60 V exceeds 100 V otherwise |
| 2 | Firmware IDRIVEP <= 300 mA | Diode-recovery overshoot 95 V at 700 mA |
| 3 | Fit snubbers on first boards, 1206 resistor | Ringing damping until measured |
| 4 | Move Y1 next to the MCU | 16-33 mm crystal traces |
| 5 | Operating rule: 60 V only with a battery or >= 470 uF bus capacitance | Regen pump-up |
| 6 | Next layout: shunts to top side / extra local HF caps | Cut the 5 nH loop roughly in half |
