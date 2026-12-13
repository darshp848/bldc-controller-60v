"""Collate the whole documentation into one page: docs/index.html.

Sources, in reading order: README.md, the requirements, the architecture, the schematic (one SVG per sheet,
exported by kicad-cli), the board renders and fab notes, design-record blocks 01-08 (LaTeX, converted by pandoc
with MathML equations and the numbers each block's calc script wrote), the change list, the thermal / layout,
simulation, mechanical and firmware notes, and the BOM. Nothing is copied by hand: rerun after any change.

    python -X utf8 tools/build_docs_html.py      (after tools/build.sh and docs/design/build.sh)

Needs pandoc (PANDOC, else PATH, else %LOCALAPPDATA%/Pandoc) and KiCad 10 (tools/localpaths.py).
"""
import csv
import datetime
import html
import os
import re
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(__file__))
from localpaths import KICAD_DIR, LOCAL  # noqa: E402
import design  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DOCS = os.path.join(ROOT, "docs")
OUT = os.path.join(DOCS, "index.html")
SCH_DIR = os.path.join(DOCS, "sch")


def pandoc_exe():
    for cand in (os.environ.get("PANDOC"), shutil.which("pandoc"), os.path.join(LOCAL, "Pandoc", "pandoc.exe")):
        if cand and os.path.exists(cand):
            return cand
    raise SystemExit("pandoc not found: set PANDOC")


PANDOC = pandoc_exe()
KICAD_CLI = os.path.join(KICAD_DIR, "bin", "kicad-cli.exe" if os.name == "nt" else "kicad-cli")

# (anchor, title, source relative to the repo, kind)
MD_SOURCES = {
    "README.md": "overview",
    "docs/design/00_requirements.md": "requirements",
    "docs/architecture.md": "architecture",
    "docs/design/09_change_list.md": "change-list",
    "docs/thermal_layout.md": "thermal",
    "docs/simulation.md": "simulation",
    "docs/mechanical.md": "mechanical",
    "docs/firmware.md": "firmware",
    "hardware/fab/README.md": "fab",
    "docs/design/README.md": "record",
}
BLOCKS = [
    ("b01", "01_power_stage", "01 Power stage"),
    ("b02", "02_gate_drive", "02 Gate drive"),
    ("b03", "03_dc_link", "03 DC link"),
    ("b04", "04_current_sense", "04 Current sense"),
    ("b05", "05_supply_12v", "05 VBUS to +16V supply"),
    ("b06", "06_supply_5v_3v3", "06 +5V and +3V3 supplies"),
    ("b07", "07_mcu", "07 MCU"),
    ("b08", "08_interfaces", "08 Interfaces"),
]


def run_pandoc(src, fmt, prefix, cwd):
    out = subprocess.run([PANDOC, src, "-f", fmt, "-t", "html5", "--math-method=mathml", "--id-prefix=%s-" % prefix,
                          "--shift-heading-level-by=1", "--wrap=none"],
                         cwd=cwd, capture_output=True, text=True, encoding="utf8")
    if out.returncode:
        raise SystemExit("pandoc failed on %s: %s" % (src, out.stderr))
    return out.stdout


def fix_math(frag):
    """pandoc leaves an equation as raw TeX when it cannot parse it; inside math it fails on \\ensuremath (from
    the preamble's \\unit) and \\textdegree. Clean those two and convert the equation again."""
    def repl(m):
        kind, tex = m.group(1), m.group(2)
        t = tex.replace("\\ensuremath{", "{").replace("\\textdegree", "°")
        delim = "$$" if kind == "display" else "$"
        out = subprocess.run([PANDOC, "-f", "latex", "-t", "html5", "--math-method=mathml", "--wrap=none"],
                             input=delim + html.unescape(t) + delim, capture_output=True, text=True,
                             encoding="utf8").stdout.strip()
        out = re.sub(r"^<p>|</p>$", "", out)
        if "<math" not in out:
            raise SystemExit("equation still not converted: %s" % tex[:120])
        return out
    return re.sub(r'<span class="math (display|inline)">\$\$?(.*?)\$?\$</span>', repl, frag, flags=re.S)


def fix_paths(frag, src_dir, anchors):
    """Make src/href relative to docs/; links to a collated document become in-page anchors."""
    def repl(m):
        attr, url = m.group(1), html.unescape(m.group(2))
        if re.match(r"^(https?:|mailto:|#|data:)", url):
            return m.group(0)
        path, _, frag_id = url.partition("#")
        full = os.path.normpath(os.path.join(src_dir, path))
        if not os.path.exists(full) and os.path.exists(os.path.join(ROOT, path)):
            full = os.path.normpath(os.path.join(ROOT, path))   # written relative to the repository
        rel_repo = os.path.relpath(full, ROOT).replace("\\", "/")
        if attr == "href" and rel_repo in anchors:
            return '%s="#%s"' % (attr, anchors[rel_repo])
        rel = os.path.relpath(full, DOCS).replace("\\", "/")
        return '%s="%s%s"' % (attr, html.escape(rel), ("#" + frag_id) if frag_id else "")
    return re.sub(r'(src|href)="([^"]*)"', repl, frag)


def headings(frag):
    """(level, id, text) of the h2 / h3 headings, for the side index."""
    out = []
    for m in re.finditer(r'<h([23])[^>]*id="([^"]+)"[^>]*>(.*?)</h\1>', frag, re.S):
        out.append((int(m.group(1)), m.group(2), re.sub(r"<[^>]+>", "", m.group(3)).strip()))
    return out


def export_schematic():
    """One SVG per page of docs/schematic.pdf (root sheet first, then design.SHEETS in order). kicad-cli's own SVG
    export names files after the sheet titles, which hold characters Windows cannot put in a file name."""
    import fitz  # pymupdf
    os.makedirs(SCH_DIR, exist_ok=True)
    for f in os.listdir(SCH_DIR):
        if f.endswith(".svg"):
            os.remove(os.path.join(SCH_DIR, f))
    names = ["root"] + [sh["file"][:-len(".kicad_sch")] for sh in design.SHEETS]
    titles = ["Root sheet"] + [sh["title"] for sh in design.SHEETS]
    doc = fitz.open(os.path.join(DOCS, "schematic.pdf"))
    if len(doc) != len(names):
        raise SystemExit("schematic.pdf has %d pages, expected %d" % (len(doc), len(names)))
    pages = []
    for k, (name, title) in enumerate(zip(names, titles)):
        path = os.path.join(SCH_DIR, "%d_%s.svg" % (k, name))
        with open(path, "w", encoding="utf8") as f:
            f.write(doc[k].get_svg_image(text_as_path=False))
        pages.append((title, "sch/" + os.path.basename(path)))
    return pages


def bom_table():
    rows = list(csv.reader(open(os.path.join(DOCS, "bom.csv"), encoding="utf8")))
    head, body = rows[0], rows[1:]
    h = "<table class='bom'><thead><tr>%s</tr></thead><tbody>" % "".join("<th>%s</th>" % html.escape(c) for c in head)
    for r in body:
        h += "<tr>%s</tr>" % "".join("<td>%s</td>" % html.escape(c) for c in r)
    return h + "</tbody></table>"


def section(anchor, title, body, sub=()):
    return anchor, title, sub, "<section id='%s'><h1>%s</h1>\n%s\n</section>" % (anchor, html.escape(title), body)


def main():
    anchors = dict((k, v) for k, v in MD_SOURCES.items())
    for b, stem, _t in BLOCKS:
        anchors["docs/design/%s.pdf" % stem] = b
    md = {}
    for src, anchor in MD_SOURCES.items():
        frag = run_pandoc(os.path.join(ROOT, src), "gfm", anchor, ROOT)
        frag = re.sub(r"^\s*<h2[^>]*>.*?</h2>", "", frag, count=1, flags=re.S)   # the section title replaces it
        frag = re.sub(r"<h3([^>]*)>(.*?)</h3>", r"<h2\1>\2</h2>", frag, flags=re.S)  # its ## become the sub-index
        md[anchor] = fix_paths(frag, os.path.dirname(os.path.join(ROOT, src)), anchors)

    parts = []
    parts.append(section("overview", "Overview", md["overview"], headings(md["overview"])))
    parts.append(section("requirements", "Requirements", md["requirements"], headings(md["requirements"])))
    parts.append(section("architecture", "Architecture", md["architecture"], headings(md["architecture"])))

    sch = export_schematic()
    body = ("<p>Generated from <code>tools/design.py</code> (connectivity) and <code>tools/sch_layout.py</code> "
            "(placement) by <code>tools/gen_sch.py</code>. Click a sheet to open it full size. Print copy: "
            "<a href='schematic.pdf'>schematic.pdf</a>.</p>")
    sub = []
    for k, (title, path) in enumerate(sch):
        sid = "sch-%d" % k
        sub.append((2, sid, title))
        body += ("<h2 id='%s'>%s</h2><a href='%s' target='_blank'><img class='sheet' src='%s' alt='%s'></a>"
                 % (sid, html.escape(title), path, path, html.escape(title)))
    parts.append(section("schematic", "Schematic", body, sub))

    body = ("<div class='renders'><figure><img src='img/pcb_3d_top.png' alt='top'><figcaption>Top</figcaption>"
            "</figure><figure><img src='img/pcb_3d_bottom.png' alt='bottom'><figcaption>Bottom</figcaption>"
            "</figure></div>" + md["fab"])
    parts.append(section("board", "Board and fabrication", body, headings(md["fab"])))

    rec = md["record"]
    sub = [(2, b, t) for b, _s, t in BLOCKS]
    for b, stem, title in BLOCKS:
        frag = run_pandoc(stem + ".tex", "latex", b, os.path.join(DOCS, "design", "tex"))
        frag = fix_paths(fix_math(frag), os.path.join(DOCS, "design", "tex"), anchors)
        rec += ("<article class='block' id='%s'><h2>%s <a class='pdf' href='design/%s.pdf'>PDF</a></h2>%s</article>"
                % (b, html.escape(title), stem, frag))
    parts.append(section("record", "Design record", rec, sub))

    for anchor, title in (("change-list", "Change list"), ("thermal", "Thermal and layout"),
                          ("simulation", "Simulation"), ("mechanical", "Mechanical"), ("firmware", "Firmware")):
        parts.append(section(anchor, title, md[anchor], headings(md[anchor])))
    parts.append(section("bom", "Bill of materials",
                         "<p>From the schematic (<a href='bom.csv'>bom.csv</a>); the hand-assembly BOM is "
                         "<code>hardware/fab/better-md80_hand_bom.csv</code>.</p>" + bom_table()))

    nav = ""
    for anchor, title, sub, _h in parts:
        nav += "<li><a href='#%s'>%s</a>" % (anchor, html.escape(title))
        subs = [s for s in sub if s[0] == 2]
        if subs:
            nav += "<ul>%s</ul>" % "".join("<li><a href='#%s'>%s</a></li>" % (i, html.escape(t)) for _l, i, t in subs)
        nav += "</li>"
    page = TEMPLATE.replace("{{NAV}}", nav).replace("{{BODY}}", "\n".join(p[3] for p in parts))
    page = page.replace("{{DATE}}", datetime.date.today().isoformat())
    with open(OUT, "w", encoding="utf8", newline="\n") as f:
        f.write(page)
    print("wrote", os.path.relpath(OUT, ROOT), "(%d kB), %d schematic sheets" % (len(page) // 1024, len(sch)))


TEMPLATE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>better-md80 documentation</title>
<style>
:root { --side: 290px; --ink: #1d2330; --mute: #5b6577; --line: #d9dee7; --accent: #1f5fae; }
* { box-sizing: border-box; }
body { margin: 0; font: 15px/1.55 system-ui, -apple-system, "Segoe UI", Roboto, sans-serif; color: var(--ink); }
nav { position: fixed; top: 0; bottom: 0; left: 0; width: var(--side); overflow-y: auto; padding: 18px 14px;
      background: #f5f7fa; border-right: 1px solid var(--line); font-size: 13.5px; }
nav h2 { font-size: 16px; margin: 0 0 4px; } nav .date { color: var(--mute); font-size: 12px; margin-bottom: 12px; }
nav ul { list-style: none; padding-left: 0; margin: 0; } nav ul ul { padding-left: 14px; margin: 2px 0 6px; }
nav li { margin: 2px 0; } nav a { color: var(--ink); text-decoration: none; } nav a:hover { color: var(--accent); }
nav > ul > li > a { font-weight: 600; }
main { margin-left: var(--side); padding: 24px 40px 80px; max-width: calc(var(--side) + 1150px); }
section { border-bottom: 2px solid var(--line); padding-bottom: 28px; margin-bottom: 28px; }
h1 { font-size: 28px; margin-top: 8px; } h2 { font-size: 22px; margin-top: 30px; } h3 { font-size: 18px; }
h4 { font-size: 16px; } a { color: var(--accent); }
img { max-width: 100%; height: auto; } img.sheet { border: 1px solid var(--line); background: #fff; }
figure { margin: 14px 0; } figcaption { color: var(--mute); font-size: 13.5px; }
table { border-collapse: collapse; margin: 12px 0; font-size: 13.5px; display: block; overflow-x: auto; }
th, td { border: 1px solid var(--line); padding: 4px 8px; vertical-align: top; text-align: left; }
th { background: #eef2f7; }
code, pre { font-family: Consolas, "Cascadia Mono", monospace; font-size: 13px; }
pre { background: #f5f7fa; padding: 10px; overflow-x: auto; border: 1px solid var(--line); }
.smallcaps { font-variant: small-caps; font-size: 85%; color: var(--mute); }
article.block { border-top: 1px dashed var(--line); margin-top: 26px; }
a.pdf { font-size: 12px; font-weight: normal; border: 1px solid var(--line); padding: 1px 6px; border-radius: 4px;
        text-decoration: none; vertical-align: middle; }
.renders { display: flex; gap: 16px; } .renders figure { flex: 1; }
math { font-size: 105%; }
@media print { nav { display: none; } main { margin: 0; } img.sheet { break-inside: avoid; } }
@media (max-width: 900px) { nav { position: static; width: auto; } main { margin-left: 0; padding: 16px; } }
</style></head>
<body>
<nav><h2>better-md80</h2><div class="date">Built {{DATE}} by tools/build_docs_html.py</div><ul>{{NAV}}</ul></nav>
<main>
{{BODY}}
</main>
</body></html>
"""

if __name__ == "__main__":
    main()
