# bldc-controller-60v

A 48 V nominal / 60 V max BLDC motor controller that fits wherever a MAB Robotics MD80 v3.0
fits: same outline, mounting holes, Micro-Fit and AUX connectors, phase-wire holes and
encoder position. **Its phase current for 2 s is lower than MAB's: 34.8 A at 48 V and 31.8 A at 60 V. MAB rates the MD80 60V
at 40 A for 2 s and the MD80 v3.0 for 48 V at 80 A for 2 s.** That compares peak values (amplitudes). MAB does not say whether its
figures are peak or rms; if they are rms, this board is further behind. The design began with a higher peak, 42-45 A. The slower switching
that protects the gate driver's pins brought it down (change list D37, 24 Dec 2026). 20 A rms continuous needs a
separate heat sink of 2.0 K/W or less that is still to be designed; without one the board has no continuous rating in still air at
40 C, and holding still allows only 0.50 of the continuous current (`docs/thermal_layout.md`). Near the top of the bus range the DC-link ripple sets a lower limit: 29.5 A
amplitude (about 20 A rms) at a 55 V bus reading and 12.5 A amplitude at 60 V (block 03). The 10 A rms input connector sets another
limit, which falls as the motor speeds up: about 165 W at 48 V with the default setting for short supply leads, 403 W with a lead of
1.2 uH or more (`docs/design/00_requirements.md` R1).

**Against MAB's own 60 V board** ([MD80 60V](https://mabrobotics.github.io/MD80-x-CANdle-Documentation/MD/MD80HV.html), read
24 Dec 2026). MAB's figures are published values. Ours are calculated or simulated, nothing is measured. MAB does not say
whether its phase currents are rms or amplitude, nor at which bus voltage or with which cooling its 40 A hold. Ours are amplitudes.

| | MD80 60V | This board |
|---|---|---|
| Continuous phase current without cooling | 12 A, tested at 25 C in still air | **no rating.** With the bridge on and no current at all the board settles at 85 C at 48 V and 97 C at 60 V in a 25 C room, and it stops at 100 C |
| Peak phase current for 2 s | 40 A | **less: 34.8 A at 48 V, 31.8 A at 60 V,** from a board at 40 C or less. The next row can be lower |
| Phase current near the top of the bus range | no separate limit published | 29.5 A at a bus of 55 V, 12.5 A at 60 V |
| Torque control loop | 40 kHz | 25 kHz |
| Torque bandwidth, the fastest torque change that the motor still follows | 50 Hz to 2.5 kHz | 1.5 kHz at most, 500 Hz by default |
| AUX signals | 5 V tolerant, 3.3 V recommended | 3.3 V only on AUX1 (`docs/mechanical.md`) |
| After a disable | windings connected together ([MAB's manual](https://mabrobotics.github.io/MD80-x-CANdle-Documentation/MD/motion.html), Idle mode) | the same where the short is safe for the gate driver, else the bridge opens. It also opens after 1 s at rest. A load sinks, it is not held |
| Holding brake | AUX GPIO A can switch one automatically | not on this board and not in our firmware: a brake needs its own switch, controlled by the host |

![top](docs/img/pcb_3d_top.png)

## Status

| Item | State |
|---|---|
| Design record (`docs/design/`) | requirements and block hand calculations, 11 Dec 2026; second independent review applied 13 Dec 2026 (change list section 13), third 22 Dec 2026 (section 17); capacitor across the half-bridge and slower gates 24 Dec 2026 (section 18) |
| Schematic (KiCad 10, 6 sheets) | hand-placed functional blocks (`tools/sch_layout.py`), ERC 0 errors 0 warnings, netlist matches the routed board (parity 0) |
| PCB outline, holes, connectors vs MAB STEP | done, 36 holes match to 0.000 mm (`mech/fit_check.txt`) |
| PCB rev C (current, 183 footprints, 6 layers, 2 oz) | hand-routed from `tools/make_pcb.py`; every change-list row applied; DRC 0 unconnected, parity 0, 1 error (the MD80-inherent AUX1 / screw courtyard overlap) |
| Fab package (`hardware/fab/`) | Gerbers, stencil, hand BOM, placement and assembly drawings for the current board |
| Simulation | loop inductance, double pulse, bus surge, current loop: docs/simulation.md; results the design record supersedes are marked there |
| Heat sink (open item O3) | not designed; block 01 gives its requirement, 2.0 K/W or less for 20 A rms at 60 V. With 3.75 K/W, the figure until 24 Dec 2026, it is 15.5 A rms at 48 V and 13.6 A rms at 60 V |
| Firmware | kept in a separate private repository, not part of this project. Where the design record cites `docs/firmware.md` or `firmware/`, it means that repository |
| Bench validation | none. No board has been built and nothing has been measured; every figure is a calculation or a simulation |

## Layout

```
hardware/            KiCad 10 project (open better-md80.kicad_pro)
  lib/               project symbols and footprints (DRV8353FS, MD80 mechanics, L1, K1, shunts)
  fab/               JLCPCB package, hand BOM, assembly drawings, order settings
  better-md80.kicad_dru   60 V clearance rules
docs/
  index.html         everything below on one page (open in a browser from a checkout)
  design/            design record: requirements (00), block hand calculations (01-08, PDF with the
                     scripts in calc/ and sources in tex/), change list (09)
  architecture.md    spec, what limits the MD80 to 48 V, part selection, power tree
  mechanical.md      MD80 fit data and what to verify before first power-up
  bringup.md         bench procedure for a new board: limits per step, coating, first motor
  thermal_layout.md  losses, derated peak, heat-sink requirement, stack-up, layout rules
  simulation.md      FastHenry / LTspice / MATLAB results and the changes they call for
  bom.csv            grouped BOM with MPNs
  schematic.pdf      all sheets
mech/                geometry extracted from MAB's MD80_V3.0_simplified.step
sim/                 simulation scripts (outputs in sim/out)
tools/               generators (design.py is the source of truth for the schematic)
```

## Regenerating

```bash
bash tools/build.sh
```

This rebuilds footprints, schematic, netlist, ERC/DRC reports, BOM, the schematic PDF and
the 3D renders. It leaves the routed PCB alone. Do not set `REGEN_PCB=1`: that is the rev B flow
(`tools/gen_pcb.py`, `tools/route.md`) and would replace the rev C board with an unrouted placement.

The board itself is rebuilt from the netlist and the routing scripts by

```bash
bash tools/check.sh          # make_pcb.py, zone refill, DRC with schematic parity
python -X utf8 tools/fab_jlc.py    # then the fab package
```

so a schematic change goes: `tools/design.py`, `tools/build.sh`, `tools/check.sh`, `tools/fab_jlc.py`.

`tools/analyze_step.py` needs Python with CadQuery; everything else uses KiCad 10's
`kicad-cli` and bundled Python.

The design record rebuilds with `bash docs/design/build.sh` (all notes) or `bash docs/design/build.sh 05`
(one block). `python -X utf8 docs/design/calc/bNN_<name>.py` reprints every number of block NN. Some blocks read
each other's numbers, so after a change run the full build twice (`docs/design/README.md`).
Its schematic figures are cut from `docs/schematic.pdf` by `python -X utf8 tools/sch_figs.py` (run it after
`tools/build.sh`, before the design record).

`python -X utf8 tools/build_docs_html.py` then collates everything into `docs/index.html` (needs pandoc).
With the firmware repository checked out beside this one, the same page also shows the firmware documents on that
machine; they are written to `docs/local/`, which git ignores.

The KiCad files keep their original `better-md80` working name.
