"""Build docs/index.html: one local page that holds the whole documentation.

The design record and the schematic are shown as their own typeset output (the LaTeX PDFs and the KiCad PDF) in
an embedded viewer, so every table, equation and drawing is exactly what was built. The Markdown notes are set as
text pages (pandoc). Open the file from a checkout; nothing is fetched except the two web fonts (system fonts are
used offline).

The firmware documents are in a private repository, and docs/index.html is committed to this public one. So their
pages are never written into index.html: when that repository is beside this one (or at FIRMWARE_REPO) they go to
docs/local/, which git ignores, and index.html loads them from there if they exist.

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
    ("bringup", "Bring-up", "docs/bringup.md"),
]
FAB = "hardware/fab/README.md"
FIRMWARE = os.environ.get("FIRMWARE_REPO") or os.path.join(os.path.dirname(ROOT), "bldc-controller-60v-firmware")
LOCAL_OUT = os.path.join(DOCS, "local")      # git-ignored: private pages only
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
]


def md_to_html(src, prefix, anchors, root=ROOT):
    out = subprocess.run([PANDOC, os.path.join(root, src), "-f", "gfm+tex_math_dollars", "-t", "html5",
                          "--math-method=mathml", "--wrap=none",
                          "--id-prefix=%s-" % prefix], capture_output=True, text=True, encoding="utf8")
    if out.returncode:
        raise SystemExit("pandoc failed on %s: %s" % (src, out.stderr))
    frag = re.sub(r"^\s*<h1[^>]*>.*?</h1>", "", out.stdout, count=1, flags=re.S)   # the page title replaces it
    frag = re.sub(r"<table>", "<div class='tw'><table>", frag).replace("</table>", "</table></div>")
    return fix_paths(frag, os.path.dirname(os.path.join(root, src)), anchors, root)


def fix_paths(frag, src_dir, anchors, root=ROOT):
    """src/href relative to docs/; links to a page of this site become routes."""
    def repl(m):
        attr, url = m.group(1), html.unescape(m.group(2))
        if re.match(r"^(https?:|mailto:|#|data:)", url):
            return m.group(0)
        path, _, frag_id = url.partition("#")
        full = os.path.normpath(os.path.join(src_dir, path))
        if not os.path.exists(full) and os.path.exists(os.path.join(root, path)):
            full = os.path.normpath(os.path.join(root, path))
        rel_repo = os.path.relpath(full, root).replace("\\", "/")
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


def page_section(route, label, src_line, body):
    return ("<section class='page band' id='%s' hidden><h1>%s</h1><p class='src'>%s</p>%s</section>"
            % (route, html.escape(label), src_line, body))


def split_h2(frag):
    """(text before the first h2, {h2 text: its section}) of a page."""
    parts = re.split(r"(?=<h2[ >])", frag)
    title = re.compile(r"<h2[^>]*>(.*?)</h2>", re.S)
    return parts[0], {html.unescape(re.sub(r"<[^>]+>", "", title.match(p).group(1))): p for p in parts[1:]}


def local_pages():
    """Write docs/local/firmware.js from the firmware repository's docs/pages.json; remove it if there is none."""
    shutil.rmtree(LOCAL_OUT, ignore_errors=True)
    spec_path = os.path.join(FIRMWARE, "docs", "pages.json")
    if not os.path.exists(spec_path):
        return 0
    ignored = subprocess.run(["git", "-C", ROOT, "check-ignore", "-q", "docs/local/firmware.js"]).returncode == 0
    if not ignored:
        raise SystemExit("docs/local/ is not git-ignored: refusing to write private pages there")
    with open(spec_path, encoding="utf8") as f:
        spec = json.load(f)
    os.makedirs(LOCAL_OUT)
    anchors = {}
    for p in spec["pages"]:
        anchors.setdefault(p.get("src") or p["pdf"], p["route"])
    nav, sections, used = "<div class='grp'>Firmware</div>", "", {}
    for p in spec["pages"]:
        route, src = p["route"], p.get("src")
        nav += "<a href='#%s' data-r='%s'>%s</a>" % (route, route, html.escape(p["label"]))
        if "pdf" in p:
            name = os.path.basename(p["pdf"])
            shutil.copyfile(os.path.join(FIRMWARE, p["pdf"]), os.path.join(LOCAL_OUT, name))
            line = "%s <a href='local/%s' target='_blank'>Open the PDF in its own tab</a>." % (html.escape(p["desc"]), name)
            body = ("<div class='frame'><iframe data-src='local/%s#view=FitH&amp;navpanes=0&amp;pagemode=none' "
                    "title='%s'></iframe></div>" % (name, html.escape(p["label"])))
            sections += page_section(route, p["label"], line, body)
            continue
        frag = md_to_html(src, route, anchors, FIRMWARE)
        for path, r in anchors.items():      # a file name in the text opens that file's page
            if path != src:
                frag = frag.replace("<code>%s</code>" % path, "<a href='#%s'><code>%s</code></a>" % (r, path))
        if "sections" in p:
            intro, parts = split_h2(frag)
            frag = intro if p.get("intro") else ""
            seen = used.setdefault(src, [set(parts), bool(intro.strip())])
            for s in p["sections"]:
                if s not in parts:
                    raise SystemExit("%s has no section '%s' (docs/pages.json)" % (src, s))
                seen[0].discard(s)
                # a page that is one section already has its title
                frag += parts[s] if len(p["sections"]) > 1 else re.sub(r"^<h2.*?</h2>", "", parts[s], flags=re.S)
        sections += page_section(route, p["label"], "Firmware repository, <code>%s</code>" % src,
                                 "<article class='prose'>%s</article>" % frag)
    for src, (left, _intro) in used.items():
        if left:
            raise SystemExit("%s sections on no page (docs/pages.json): %s" % (src, sorted(left)))
    data = {"nav": nav, "pages": sections, "status": spec["home_status"], "doc": spec["home_doc"],
            "first": spec["pages"][0]["route"]}
    with open(os.path.join(LOCAL_OUT, "firmware.js"), "w", encoding="utf8", newline="\n") as f:
        f.write("window.localDocs=%s;\n" % json.dumps(data, ensure_ascii=False))
    return len(spec["pages"])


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

    pages_html = "".join(page_section(route, label, "Source: <code>%s</code>" % src,
                                      "<article class='prose'>%s</article>" % md[route])
                         for route, label, src in PAGES)
    label = {r: l for r, l, _s in PAGES}
    groups = [("", ["home"]), ("Hardware", ["schematic", "board", "bom"]),
              ("Design", ["requirements", "architecture", "record", "changes", "thermal", "simulation", "mechanical",
                          "bringup"])]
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
    n = local_pages()
    print("firmware: %d pages in docs/local/ (git-ignored)" % n if n else "firmware: repository not found, left out")


if __name__ == "__main__":
    main()
