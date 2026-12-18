# bldc-controller-60v

A 48 V nominal / 60 V max BLDC motor controller that fits wherever a MAB Robotics MD80 v3.0
fits: same outline, mounting holes, Micro-Fit and AUX connectors, phase-wire holes and
encoder position. The MD80's 20 A continuous / 80 A peak phase current is the benchmark. The design record
shows this board cannot hold 80 A for 2 s, so its peak is derated to 42-45 A for 2 s. 20 A continuous needs a
separate heat sink that is still to be designed; without one the board has no continuous rating in still air at
40 C (`docs/thermal_layout.md`). Near the top of the bus range the DC-link ripple sets a lower limit: 29.5 A
amplitude (about 20 A rms) at a 55 V bus reading and 12.5 A amplitude at 60 V (block 03).

![top](docs/img/pcb_3d_top.png)

## Status

| Item | State |
|---|---|
| Design record (`docs/design/`) | requirements and block hand calculations, 11 Dec 2026; second independent review applied 13 Dec 2026 (change list section 13) |
| Schematic (KiCad 10, 6 sheets) | hand-placed functional blocks (`tools/sch_layout.py`), ERC 0 errors 0 warnings, netlist matches the routed board (parity 0) |
| PCB outline, holes, connectors vs MAB STEP | done, 36 holes match to 0.000 mm (`mech/fit_check.txt`) |
| PCB rev C (current, 176 footprints, 6 layers, 2 oz) | hand-routed from `tools/make_pcb.py`; every change-list row applied; DRC 0 unconnected, parity 0, 1 error (the MD80-inherent AUX1 / screw courtyard overlap) |
| Fab package (`hardware/fab/`) | Gerbers, stencil, hand BOM, placement and assembly drawings for the current board |
| Simulation | loop inductance, double pulse, bus surge, current loop: docs/simulation.md; results the design record supersedes are marked there |
| Heat sink (open item O3) | not designed; block 01 gives its requirement, 3.75 K/W or less for 20 A rms at 60 V |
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
