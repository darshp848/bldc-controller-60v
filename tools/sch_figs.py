"""Cut the design-record schematic figures (docs/design/tex/fig/NN_sch_*.png and friends) out of docs/schematic.pdf.

Each figure is one titled block of a sheet (the boxes drawn by tools/sch_layout.py), or a window in sheet
millimetres. Run after tools/build.sh has exported docs/schematic.pdf:   python -X utf8 tools/sch_figs.py
"""
import os
import sys

import fitz  # pymupdf

sys.path.insert(0, os.path.dirname(__file__))
import design  # noqa: E402
import libsym  # noqa: E402
import schem  # noqa: E402
import sch_layout  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
PDF = os.path.join(HERE, "..", "docs", "schematic.pdf")
FIG = os.path.join(HERE, "..", "docs", "design", "tex", "fig")
DPI = 220
MARGIN = 1.27

# figure file -> (sheet, [block title prefixes] or (x1, y1, x2, y2) in sheet mm)
FIGS = {
    "01_sch_a.png": ("power_stage", ["Three-phase bridge"]),
    "01_sch_b.png": ("power_stage", ["FET temperature"]),
    "02_u4.png": ("gate_driver", ["DRV8353FS gate driver"]),
    "02_parts_a.png": ("gate_driver", ["Driver supply"]),
    "02_parts_b.png": ("gate_driver", ["Current-sense amplifier"]),
    "02_phaseA.png": ("power_stage", (27.94, 33.02, 96.52, 109.22)),
    "03_sch_input.png": ("power_input", ["Power + CAN input", "Bus surge clamp"]),
    "03_sch_divider.png": ("power_input", ["Bus voltage sense"]),
    "04_sch_csa.png": ("gate_driver", ["Current-sense amplifier"]),
    "04_sch_rs1.png": ("power_stage", (39.37, 88.9, 66.04, 107.95)),
    "04_sch_rs3.png": ("power_stage", (181.61, 88.9, 208.28, 107.95)),
    "04_sch_vref.png": ("gate_driver", (125.73, 80.01, 151.13, 99.06)),
    "04_sch_mcu.png": ("mcu", (179.07, 88.9, 251.46, 104.14)),
    "05_sch_a.png": ("regulators", ["VBUS -> +16V"]),
    "06_sch_a.png": ("regulators", ["+16V -> +5V"]),
    "06_sch_b.png": ("regulators", ["+5V -> +3V3"]),
    "07_mcu_u5.png": ("mcu", ["STM32G491CCT6"]),
    "07_mcu_parts_a.png": ("mcu", ["8 MHz HSE crystal"]),
    "07_mcu_parts_b.png": ("mcu", ["SWD"]),
    "07_mcu_debug_leds.png": ("mcu", ["Status LEDs"]),
    "08_sch_can.png": ("comms_sensors", ["CAN-FD transceiver"]),
    "08_sch_aux1.png": ("comms_sensors", ["AUX1"]),
    "08_sch_aux2.png": ("comms_sensors", ["AUX2"]),
    "08_sch_enc.png": ("comms_sensors", ["On-axis magnetic encoder"]),
    "08_sch_aux5v.png": ("comms_sensors", ["AUX 5 V current limit"]),
    "08_sch_th1.png": ("comms_sensors", ["Motor thermistor"]),
}


def boxes_by_sheet():
    flats = {}
    for sh in design.SHEETS:
        for p in sh["parts"]:
            if p.lib_id not in flats:
                flats[p.lib_id] = libsym.flat_symbol(*p.lib_id.split(":"))
    out = {}
    for sh in design.SHEETS:
        name = sh["file"][:-len(".kicad_sch")]
        lay = schem.Layout(sh, flats, libsym.pins_of)
        sch_layout.LAYOUTS[name](lay)
        out[name] = [(b[0], b[1], b[2], b[3], b[5]) for b in lay.boxes]
    return out


def main():
    pages = {sh["file"][:-len(".kicad_sch")]: i + 1 for i, sh in enumerate(design.SHEETS)}  # page 0 is the root
    boxes = boxes_by_sheet()
    doc = fitz.open(PDF)
    k = 72 / 25.4
    for fname, (sheet, sel) in FIGS.items():
        if isinstance(sel, tuple):
            x1, y1, x2, y2 = sel
        else:
            hit = [b for b in boxes[sheet] for t in sel if b[4].startswith(t)]
            if len(hit) != len(sel):
                raise SystemExit("%s: blocks %s not all found on %s" % (fname, sel, sheet))
            x1, y1 = min(b[0] for b in hit) - MARGIN, min(b[1] for b in hit) - MARGIN
            x2, y2 = max(b[2] for b in hit) + MARGIN, max(b[3] for b in hit) + MARGIN
        page = doc[pages[sheet]]
        pix = page.get_pixmap(dpi=DPI, clip=fitz.Rect(x1 * k, y1 * k, x2 * k, y2 * k))
        if not isinstance(sel, tuple):
            pix = trim(page, pix, (x1, y1, x2, y2))
        pix.save(os.path.join(FIG, fname))
        print("wrote", fname, "(%s, %d x %d px)" % (sheet, pix.width, pix.height))


def trim(page, pix, rect):
    """Crop a block render to what is drawn inside it (title included), dropping the box's empty space."""
    import numpy as np
    a = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)[:, :, :3].astype(int)
    band = int(2.5 / 25.4 * DPI)                      # skip the dashed border
    inner = a[band:-band, band:-band]
    colors, counts = np.unique(inner.reshape(-1, 3), axis=0, return_counts=True)
    fill = colors[counts.argmax()]
    ink = np.abs(inner - fill).sum(axis=2) > 60
    ys, xs = np.nonzero(ink)
    pad = int(1.5 / 25.4 * DPI)
    edge = int((MARGIN + 0.6) / 25.4 * DPI)           # stay inside the dashed border
    x0, x1 = max(xs.min() + band - pad, edge), min(xs.max() + band + pad, pix.width - edge)
    y0, y1 = max(ys.min() + band - pad, edge), min(ys.max() + band + pad, pix.height - edge)
    k = 72 / 25.4
    mm = 25.4 / DPI
    clip = fitz.Rect((rect[0] + x0 * mm) * k, (rect[1] + y0 * mm) * k, (rect[0] + x1 * mm) * k, (rect[1] + y1 * mm) * k)
    return page.get_pixmap(dpi=DPI, clip=clip)


if __name__ == "__main__":
    main()
