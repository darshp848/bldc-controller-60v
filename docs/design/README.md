# Design record

This folder is the full chain from requirement to component value, written so every number can be checked by hand.

| File | What it covers |
|---|---|
| `00_requirements.md` | what the board must do, where each requirement comes from, the operating points, and the open items the owner decides |
| `01_power_stage.pdf` | FETs: voltage class, conduction and switching loss at each operating point, junction temperature over the 2 s peak, the thermal resistance the board needs |
| `02_gate_drive.pdf` | DRV8353: gate-drive supply, charge pump, VDRAIN connection, IDRIVE and dead time, gate resistors, over-current monitor, SPI and logic pins |
| `03_dc_link.pdf` | bus capacitors (ripple current, DC-bias capacitance, resonance), TVS and surge, regenerated energy, bus-voltage sense |
| `04_current_sense.pdf` | shunts, amplifier gain, range, resolution, offset and drift, settling, output filter, ADC |
| `05_supply_12v.pdf` | LM5017 12 V buck: output voltage, on-time and frequency, ripple injection, inductor, capacitors, UVLO, start-up, decoupling |
| `06_supply_5v_3v3.pdf` | TPS62932 5 V buck (replaces the TPS62163), TLV757 3.3 V LDO, the analogue 3.3 V filter, the load budget |
| `07_mcu.pdf` | STM32G491 supply and decoupling, clock, reset and boot, ADC channels and sampling, LEDs |
| `08_interfaces.pdf` | CAN-FD and its termination and protection, RS-422, encoder, AUX ports, thermistors |
| `09_change_list.md` | every board change the notes call for, with the note that derives it, and the owner's decisions behind them |

## How a block note is built

- **Script.** Each note has a script, `calc/bNN_<name>.py`. It prints every number in the note and writes them as
  LaTeX macros to `calc/out/NN_numbers.tex`.
- **Note.** The note, `tex/NN_<name>.tex`, reads those macros, so it cannot show a number the script did not
  compute.
- **Shared requirements.** Every script starts from `calc/out/requirements.json`, written by
  `calc/requirements.py`.

Rebuild everything with `bash docs/design/build.sh`, or one block with `bash docs/design/build.sh 05`.

**Order.** `build.sh` runs the blocks by number, but some read another block's numbers, and four of them form a loop:
01 reads the supply losses from 05 and 06; 03 and 04 read 01's current limits; 02 reads 03, 04 and 05; 05 reads 02,
03 and 06; 07 reads 04; 08 reads 06. After a change, run `build.sh` twice and check with `git diff` that the second
pass changes no number in `calc/out/`.

**Firmware references.** The notes cite `docs/firmware.md`, `firmware.md` and `firmware/src/...`. Those files moved to
a separate private repository on 15 Dec 2026; the values the notes took from them are written in the notes.
Field weakening and MTPA (block 10) moved with them.

Each note has the same parts:
1. **The circuit:** the schematic of the block and what each part does.
2. **Result:** one table of every check, its value, its limit, and pass or fail.
3. **Inputs:** every input with its source tag.
4. **Derivation:** one section per part or group. Each equation is tied to its datasheet equation or page number.
5. **Changes this note calls for:** the component values that must change, with the equation that sets each.
6. **Not covered:** what the note does not check, and what remains assumed.

## Tags

| Tag | Meaning |
|---|---|
| PUBLISHED | MAB's MD80 documentation |
| DATASHEET | a maker's document; page, table or equation number given |
| DECISION | the board owner's choice, dated |
| STUDY | an earlier simulation in this repo, quoted |
| BOARD | read from `hardware/better-md80.kicad_pcb` or `tools/design.py` at the stated commit |
| ASSUMED | no source yet; also listed in `00_requirements.md` open items |
| CALC | worked in the note from the equation shown |

Nothing in this folder has been measured. No board has been built.
