"""Build docs/index.html: one local page that holds the whole documentation.

The design record and the schematic are shown as their own typeset output (the LaTeX PDFs and the KiCad PDF) in
an embedded viewer, so every table, equation and drawing is exactly what was built. The Markdown notes are set as
text pages (pandoc). Open the file from a checkout; nothing is fetched except the two web fonts (system fonts are
used offline).

    python -X utf8 tools/build_docs_html.py     (after tools/build.sh and docs/design/build.sh)
"""
import csv
import html
import json
import os
import re
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(__file__))
from localpaths import LOCAL  # noqa: E402
import design  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DOCS = os.path.join(ROOT, "docs")
OUT = os.path.join(DOCS, "index.html")


def pandoc_exe():
    for cand in (os.environ.get("PANDOC"), shutil.which("pandoc"), os.path.join(LOCAL, "Pandoc", "pandoc.exe")):
        if cand and os.path.exists(cand):
            return cand
    raise SystemExit("pandoc not found: set PANDOC")


PANDOC = pandoc_exe()

# Markdown pages: route, nav label, source
PAGES = [
    ("requirements", "Requirements", "docs/design/00_requirements.md"),
    ("architecture", "Architecture", "docs/architecture.md"),
    ("changes", "Change list", "docs/design/09_change_list.md"),
    ("thermal", "Thermal and layout", "docs/thermal_layout.md"),
    ("simulation", "Simulation", "docs/simulation.md"),
    ("mechanical", "Mechanical", "docs/mechanical.md"),
    ("firmware", "Firmware", "docs/firmware.md"),
]
FAB = "hardware/fab/README.md"
# design record: block file stem, title, what it covers (docs/design/README.md)
BLOCKS = [
    ("01_power_stage", "Power stage", "FET voltage class, loss at each operating point, junction temperature over "
                                      "the 2 s peak, the thermal resistance the board needs"),
    ("02_gate_drive", "Gate drive", "DRV8353 supply, charge pump, VDRAIN, IDRIVE and dead time, gate resistors, "
                                    "over-current monitor, SPI and logic pins"),
    ("03_dc_link", "DC link", "Bus capacitors (ripple, DC bias, resonance), TVS and surge, regenerated energy, "
                              "bus-voltage sense"),
    ("04_current_sense", "Current sense", "Shunts, amplifier gain, range, resolution, offset and drift, settling, "
                                          "output filter, ADC"),
    ("05_supply_12v", "+16V supply", "LM5017 buck: output voltage, on-time and frequency, ripple injection, "
                                     "inductor, capacitors, UVLO, start-up"),
    ("06_supply_5v_3v3", "+5V and +3V3", "TPS62932 5 V buck, TLV757 3.3 V LDO, the analogue 3.3 V filter, the load "
                                         "budget"),
    ("07_mcu", "MCU", "STM32G491 supply and decoupling, clock, reset and boot, ADC channels and sampling, LEDs"),
    ("08_interfaces", "Interfaces", "CAN-FD, termination and protection, RS-422, encoder, AUX ports, thermistors"),
    ("10_field_weakening", "Field weakening, MTPA", "Speed range above base speed, the back-EMF limit, the fault "
                                                    "response, the DC link at low power factor, what MTPA would take"),
]


def md_to_html(src, prefix, anchors):
    out = subprocess.run([PANDOC, os.path.join(ROOT, src), "-f", "gfm+tex_math_dollars", "-t", "html5",
                          "--math-method=mathml", "--wrap=none",
                          "--id-prefix=%s-" % prefix], capture_output=True, text=True, encoding="utf8")
    if out.returncode:
        raise SystemExit("pandoc failed on %s: %s" % (src, out.stderr))
    frag = re.sub(r"^\s*<h1[^>]*>.*?</h1>", "", out.stdout, count=1, flags=re.S)   # the page title replaces it
    frag = re.sub(r"<table>", "<div class='tw'><table>", frag).replace("</table>", "</table></div>")
    return fix_paths(frag, os.path.dirname(os.path.join(ROOT, src)), anchors)


def fix_paths(frag, src_dir, anchors):
    """src/href relative to docs/; links to a page of this site become routes."""
    def repl(m):
        attr, url = m.group(1), html.unescape(m.group(2))
        if re.match(r"^(https?:|mailto:|#|data:)", url):
            return m.group(0)
        path, _, frag_id = url.partition("#")
        full = os.path.normpath(os.path.join(src_dir, path))
        if not os.path.exists(full) and os.path.exists(os.path.join(ROOT, path)):
            full = os.path.normpath(os.path.join(ROOT, path))
        rel_repo = os.path.relpath(full, ROOT).replace("\\", "/")
        if attr == "href" and rel_repo in anchors:
            return '%s="#%s"' % (attr, anchors[rel_repo])
        rel = os.path.relpath(full, DOCS).replace("\\", "/")
        return '%s="%s%s"' % (attr, html.escape(rel), ("#" + frag_id) if frag_id else "")
    return re.sub(r'(src|href)="([^"]*)"', repl, frag)


def pdf_pages(path):
    import fitz  # pymupdf
    return len(fitz.open(path))


def bom_table():
    rows = list(csv.reader(open(os.path.join(DOCS, "bom.csv"), encoding="utf8")))
    head, body = rows[0], rows[1:]
    c = {name: head.index(name) for name in ("Refs", "Value", "MPN", "Qty", "DNP", "Note")}
    h = ("<div class='tw'><table class='stack bom'><thead><tr><th>Refs</th><th>Value</th><th>Qty</th>"
         "<th>Part</th></tr></thead><tbody>")
    for r in body:
        part = "<b>%s</b>" % html.escape(r[c["MPN"]] or "no part to buy")
        if r[c["DNP"]]:
            part += " <i class='dnp'>not fitted</i>"
        if r[c["Note"]]:
            part += "<small>%s</small>" % html.escape(re.sub(r",(?=\S)", "; ", r[c["Note"]]))  # KiCad joins notes
        h += "<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>" % (
            html.escape(r[c["Refs"]]).replace(",", ", "), html.escape(r[c["Value"]]), html.escape(r[c["Qty"]]), part)
    return h + "</tbody></table></div>", len(body)


def main():
    anchors = {src: route for route, _l, src in PAGES}
    anchors.update({"docs/design/%s.pdf" % stem: "record" for stem, _t, _d in BLOCKS})
    anchors.update({"docs/schematic.pdf": "schematic", FAB: "board", "README.md": "home"})
    md = {route: md_to_html(src, route, anchors) for route, _l, src in PAGES}
    fab = md_to_html(FAB, "fab", anchors)

    blocks = [{"f": "design/%s.pdf" % stem, "n": stem[:2], "t": t, "d": d,
               "p": pdf_pages(os.path.join(DOCS, "design", stem + ".pdf"))} for stem, t, d in BLOCKS]
    sheets = [{"t": "Root sheet", "p": 1}] + [{"t": sh["title"], "p": i + 2} for i, sh in enumerate(design.SHEETS)]
    bom, nbom = bom_table()

    pages_html = "".join(
        "<section class='page band' id='%s' hidden><h1>%s</h1><p class='src'>Source: <code>%s</code></p>"
        "<article class='prose'>%s</article></section>" % (route, html.escape(label), src, md[route])
        for route, label, src in PAGES)
    label = {r: l for r, l, _s in PAGES}
    groups = [("", ["home"]), ("Hardware", ["schematic", "board", "bom"]),
              ("Design", ["requirements", "architecture", "record", "changes", "thermal", "simulation", "mechanical"]),
              ("Software", ["firmware"])]
    label.update({"home": "Overview", "schematic": "Schematic", "board": "Board and fabrication",
                  "bom": "Bill of materials", "record": "Design record"})
    nav_html = ""
    for g, routes in groups:
        if g:
            nav_html += "<div class='grp'>%s</div>" % g
        nav_html += "".join("<a href='#%s' data-r='%s'>%s</a>" % (r, r, html.escape(label[r])) for r in routes)

    template = open(os.path.join(os.path.dirname(__file__), "docs_template.html"), encoding="utf8").read()
    page = (template.replace("{{NAV}}", nav_html).replace("{{PAGES}}", pages_html).replace("{{FAB}}", fab)
            .replace("{{BOM}}", bom).replace("{{NBOM}}", str(nbom))
            .replace("{{BLOCKS}}", json.dumps(blocks)).replace("{{SHEETS}}", json.dumps(sheets)))
    with open(OUT, "w", encoding="utf8", newline="\n") as f:
        f.write(page)
    print("wrote", os.path.relpath(OUT, ROOT), "(%d kB): %d blocks, %d sheets, %d pages, %d BOM lines"
          % (len(page) // 1024, len(blocks), len(sheets), len(PAGES), nbom))

if __name__ == "__main__":
    main()
