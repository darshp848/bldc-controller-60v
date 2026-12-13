# bldc-controller-60v

A 48 V nominal / 60 V max BLDC motor controller that fits wherever a MAB Robotics MD80 v3.0
fits: same outline, mounting holes, Micro-Fit and AUX connectors, phase-wire holes and
encoder position. The MD80's 20 A continuous / 80 A peak phase current is the benchmark. The design record
shows this board cannot hold 80 A for 2 s, so its peak is derated to about 40 A for 2 s, and 20 A continuous
needs a separate heat sink that is still to be designed (`docs/thermal_layout.md`).

![top](docs/img/pcb_3d_top.png)

## Status

| Item | State |
|---|---|
| Design record (`docs/design/`) | requirements and block hand calculations, 11 Dec 2026; second independent review applied 13 Dec 2026 (change list section 13); field weakening and MTPA (block 10) |
| Schematic (KiCad 10, 6 sheets) | hand-placed functional blocks (`tools/sch_layout.py`), ERC 0 errors 0 warnings, netlist matches the routed board (parity 0) |
| PCB outline, holes, connectors vs MAB STEP | done, 36 holes match to 0.000 mm (`mech/fit_check.txt`) |
| PCB rev B (144 footprints, 6 layers) | routed; DRC: 0 unconnected, 1 error (MD80-inherent AUX1/screw overlap); two-shunt power stage, 5.0SMDJ60A TVS |
| PCB rev C (branch `rev-c-hand-route`) | hand-routed from `tools/make_pcb.py`; DRC 0 unconnected, parity 0, same single MD80-inherent error; status and placement deviations in `tools/ROUTING_PLAN.md`. The change list (new L1 footprint, K1 footprint, via-in-pad arrays, clearance fixes) is being applied |
| Simulation | loop inductance, double pulse, bus surge, current loop: docs/simulation.md; results the design record supersedes are marked there |
| Firmware | staged bring-up firmware (stages A-E) and MAB CANdle protocol support in `firmware/`; builds and host tests pass, not yet run on hardware (`firmware/README.md`). Pin map, settings and protection requirements in docs/firmware.md |
| Bench validation | none. No board has been built and nothing has been measured; every figure is a calculation or a simulation |

## Layout

```
hardware/            KiCad 10 project (open better-md80.kicad_pro)
  lib/               project symbol (DRV8353S) and MD80 footprints
  better-md80.kicad_dru   60 V clearance rules
docs/
  index.html         everything below on one page (open in a browser from a checkout)
  design/            design record: requirements (00), block hand calculations (01-08, PDF with the
                     scripts in calc/ and sources in tex/), change list (09), field weakening and MTPA (10)
  architecture.md    spec, what limits the MD80 to 48 V, part selection, power tree
  mechanical.md      MD80 fit data and what to verify before first power-up
  thermal_layout.md  losses, derated peak, heat-sink requirement, stack-up, layout rules
  firmware.md        pin map, clocks, DRV8353 settings, protection thresholds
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
the 3D renders. It leaves the routed PCB alone unless you run it with `REGEN_PCB=1`, which
regenerates the placement and throws the routing away (see tools/route.md to redo it).
Schematic changes reach the board through KiCad's Update PCB from Schematic as usual.

`tools/analyze_step.py` needs Python with CadQuery; everything else uses KiCad 10's
`kicad-cli` and bundled Python.

The design record rebuilds with `bash docs/design/build.sh` (all notes) or `bash docs/design/build.sh 05`
(one block). `python -X utf8 docs/design/calc/bNN_<name>.py` reprints every number of block NN.
Its schematic figures are cut from `docs/schematic.pdf` by `python -X utf8 tools/sch_figs.py` (run it after
`tools/build.sh`, before the design record).

`python -X utf8 tools/build_docs_html.py` then collates everything into `docs/index.html` (needs pandoc).

The KiCad files keep their original `better-md80` working name.
