"""Generate the KiCad 9 project (schematics + project library) from design.py.

design.py holds the connectivity; sch_layout.py places each sheet by hand (through schem.Layout, which refuses a
wire that would join two nets). Supply rails are power symbols, every other net a global label, so net names do
not depend on the drawing. Run:  python tools/gen_sch.py
"""
import math
import os
import sys
import uuid

sys.path.insert(0, os.path.dirname(__file__))
from sexp import Sym, dump  # noqa: E402
import libsym  # noqa: E402
import design  # noqa: E402
import schem  # noqa: E402
import sch_layout  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "hardware"))
PROJECT = "better-md80"
REV = "C"          # board revision, the same as the fab package (hardware/fab/README.md)
NS = uuid.UUID("6f1c2b1e-58a4-4d8e-9d0c-7c1d2a3b4c5d")


def uid(*parts):
    return str(uuid.uuid5(NS, "/".join(parts)))


def S(x):
    return Sym(x)


def font(size=1.27, justify=None, hide=False):
    eff = [S("effects"), [S("font"), [S("size"), size, size]]]
    if justify:
        eff.append([S("justify")] + [S(j) for j in justify.split()])
    if hide:
        eff.append([S("hide"), S("yes")])
    return eff


def snap(v, g=1.27):
    return round(round(v / g) * g, 4)


# ------------------------------------------------------------------ sheet writer

def lib_symbols(flats, ids):
    return [S("lib_symbols")] + [flats[i] for i in sorted(ids)]


def symbol_instance(p, flat, x, y, sheet_path, rot=0, spots=None):
    """spots: (ref_xy, ref_justify, value_xy, value_justify) from the layout, else library spots rotated."""
    props = libsym.props_of(flat)
    inst = [S("symbol"), [S("lib_id"), p.lib_id], [S("at"), x, y, rot], [S("unit"), 1],
            [S("exclude_from_sim"), S("no")], [S("in_bom"), S("no") if p.ref.startswith("#") else S("yes")],
            [S("on_board"), S("no") if p.ref.startswith("#") else S("yes")],
            [S("dnp"), S("yes") if p.dnp else S("no")], [S("uuid"), uid("sym", p.ref)]]
    values = {"Reference": p.ref, "Value": p.value, "Footprint": p.fp or "",
              "Datasheet": props["Datasheet"][2] if "Datasheet" in props else "",
              "Description": props["Description"][2] if "Description" in props else ""}
    for key in ("Reference", "Value", "Footprint", "Datasheet", "Description"):
        src = props.get(key)
        at = src and [a for a in src if isinstance(a, list) and a[0] == "at"]
        px, py = (float(at[0][1]), float(at[0][2])) if at else (0.0, 0.0)
        if rot:
            a = math.radians(rot)
            px, py = px * math.cos(a) - py * math.sin(a), px * math.sin(a) + py * math.cos(a)
        fx, fy, just = snap(x + px, 0.01), snap(y - py, 0.01), None
        eff = src and [a for a in src if isinstance(a, list) and a[0] == "effects"]
        if eff:
            j = [a for a in eff[0] if isinstance(a, list) and a[0] == "justify"]
            if j:
                just = " ".join(str(v) for v in j[0][1:] if str(v) in ("left", "right")) or None
        if spots and key in ("Reference", "Value"):
            (fx, fy), just = (spots[0], spots[1]) if key == "Reference" else (spots[2], spots[3])
            fx, fy = round(fx, 4), round(fy, 4)
            just = None if just == "center" else just
            if rot == 180 and just:   # KiCad mirrors a field's justification with a half-turned symbol
                just = {"left": "right", "right": "left"}[just]
        hide = key not in ("Reference", "Value") or p.ref.startswith("#")
        if key == "Value" and p.ref.startswith("#PWR"):
            hide = False
        if key == "Value" and p.ref.startswith("#FLG"):
            hide = True
        # KiCad turns field text with the symbol; counter-rotate so every reference and value reads horizontally
        inst.append([S("property"), key, values[key], [S("at"), fx, fy, (-rot) % 180],
                     font(justify=just, hide=hide)])
    for key, val in (("MPN", p.mpn), ("Note", p.note)):
        if val:
            inst.append([S("property"), key, val, [S("at"), x, y, 0], font(hide=True)])
    for pin in libsym.pins_of(flat):
        inst.append([S("pin"), pin["num"], [S("uuid"), uid("pin", p.ref, pin["num"])]])
    inst.append([S("instances"), [S("project"), PROJECT,
                                   [S("path"), sheet_path, [S("reference"), p.ref], [S("unit"), 1]]]])
    return inst


def label(net, x, y, angle, key):
    just = {0: "left", 180: "right", 90: "left", 270: "right"}[angle]
    return [S("global_label"), net, [S("shape"), S("passive")], [S("at"), x, y, angle],
            [S("fields_autoplaced"), S("yes")], font(justify=just), [S("uuid"), uid("lbl", key)],
            [S("property"), "Intersheetrefs", "${INTERSHEET_REFS}", [S("at"), x, y, 0],
             font(size=1.27, justify=just, hide=True)]]


def _stroke(width=0, kind="default", color=None):
    s = [S("stroke"), [S("width"), width], [S("type"), S(kind)]]
    if color:
        s.append([S("color"), color[0], color[1], color[2], 1])
    return s


def write_layout_sheet(sh, root_uuid, sheet_uuid, flats, layout_fn, page_no):
    """Hand-placed sheet (tools/sch_layout.py)."""
    name = sh["file"][:-len(".kicad_sch")]
    lay = schem.Layout(sh, flats, libsym.pins_of)
    layout_fn(lay)
    lay.finish()
    for w in lay.warnings:
        print("  layout warning (%s): %s" % (name, w))
    path = "/%s/%s" % (root_uuid, sheet_uuid)
    items, used = [], set()
    # boxes first so everything else draws on top
    for k, (x1, y1, x2, y2, col, _title) in enumerate(lay.boxes):
        items.append([S("rectangle"), [S("start"), x1, y1], [S("end"), x2, y2],
                      _stroke(0.254, "dash", tuple(int(c * 0.6) for c in col)),
                      [S("fill"), [S("type"), S("color")], [S("color"), col[0], col[1], col[2], 0.35]],
                      [S("uuid"), uid("box", name, str(k))]])
    for p in sh["parts"]:
        flat = flats[p.lib_id]
        used.add(p.lib_id)
        x, y, rot = lay.place_[p.ref]
        items.append(symbol_instance(p, flat, x, y, path, rot, lay.field_spots(p.ref)))
    for k, (net, x, y) in enumerate(lay.powers):
        lib_id = "power:GND" if net == "GND" else "better_md80:" + net
        if lib_id not in flats:
            lib, nm = lib_id.split(":")
            flats[lib_id] = libsym.flat_symbol(lib, nm)
        used.add(lib_id)
        pw = design.Part("#PWR%d%02d" % (page_no, k), lib_id, net, {"1": net})
        inst = symbol_instance(pw, flats[lib_id], x, y, path)
        inst[[i for i, it in enumerate(inst) if isinstance(it, list) and it and it[0] == "uuid"][0]] = \
            [S("uuid"), uid("pwr", name, str(k))]
        items.append(inst)
    for k, (a, b, col) in enumerate(lay.wires):
        items.append([S("wire"), [S("pts"), [S("xy"), a[0], a[1]], [S("xy"), b[0], b[1]]],
                      _stroke(0, "default", col), [S("uuid"), uid("wire", name, str(k))]])
    for k, (x, y) in enumerate(lay.junctions):
        items.append([S("junction"), [S("at"), x, y], [S("diameter"), 0], [S("color"), 0, 0, 0, 0],
                      [S("uuid"), uid("junc", name, str(k))]])
    for k, (net, x, y, ang) in enumerate(lay.labels):
        items.append(label(net, x, y, ang, "%s/%d" % (name, k)))
    for (x, y), rp in lay.nc_pins:
        items.append([S("no_connect"), [S("at"), x, y], [S("uuid"), uid("nc", *rp.split("."))]])
    for k, (text, x, y, size, bold, col) in enumerate(lay.texts):
        eff = [S("effects"), [S("font"), [S("size"), size, size]] + ([[S("bold"), S("yes")]] if bold else [])
               + ([[S("color"), col[0], col[1], col[2], 1]] if col else []), [S("justify"), S("left")]]
        items.append([S("text"), text, [S("exclude_from_sim"), S("no")], [S("at"), x, y, 0], eff,
                      [S("uuid"), uid("text", name, str(k))]])
    paper = lay.paper
    doc = [S("kicad_sch"), [S("version"), 20250114], [S("generator"), "eeschema"],
           [S("generator_version"), "9.0"], [S("uuid"), sheet_uuid], [S("paper"), paper],
           [S("title_block"), [S("title"), sh["title"]], [S("date"), "2026-12-12"], [S("rev"), REV],
            [S("company"), "better-md80"],
            [S("comment"), 1, "48 V nominal / 60 V max MD80-compatible BLDC controller"],
            [S("comment"), 2, "Generated by tools/gen_sch.py (layout: tools/sch_layout.py) from tools/design.py - "
                              "edit those, not this file"]],
           lib_symbols(flats, used)] + items + [[S("embedded_fonts"), S("no")]]
    with open(os.path.join(ROOT, sh["file"]), "w", encoding="utf8", newline="\n") as f:
        f.write(dump(doc) + "\n")
    return paper


def write_sheet(sh, root_uuid, sheet_uuid, page_no, flats):
    name = sh["file"][:-len(".kicad_sch")]
    for p in sh["parts"]:
        nums = {pin["num"]: pin["name"] for pin in libsym.pins_of(flats[p.lib_id])}
        unknown = set(p.pins) - set(nums)
        if unknown:
            raise SystemExit("%s: unknown pins %s" % (p.ref, sorted(unknown)))
        for num, pname in nums.items():
            if num not in p.pins:
                raise SystemExit("%s pin %s (%s) is not mapped" % (p.ref, num, pname))
    if name not in sch_layout.LAYOUTS:
        raise SystemExit("sheet %s has no layout in tools/sch_layout.py" % name)
    return write_layout_sheet(sh, root_uuid, sheet_uuid, flats, sch_layout.LAYOUTS[name], page_no)


def write_root(root_uuid, sheets):
    items = []
    x, y = 30.48, 40.64
    for i, sh in enumerate(sheets):
        su = uid("sheet", sh["file"])
        w, h = 60.96, 20.32
        items.append([S("sheet"), [S("at"), x, y], [S("size"), w, h], [S("exclude_from_sim"), S("no")],
                      [S("in_bom"), S("yes")], [S("on_board"), S("yes")], [S("dnp"), S("no")],
                      [S("fields_autoplaced"), S("yes")],
                      [S("stroke"), [S("width"), 0.1524], [S("type"), S("solid")]],
                      [S("fill"), [S("color"), 0, 0, 0, 0.0]], [S("uuid"), su],
                      [S("property"), "Sheetname", sh["title"], [S("at"), x, y - 0.7116, 0],
                       font(justify="left bottom")],
                      [S("property"), "Sheetfile", sh["file"], [S("at"), x, y + h + 0.5884, 0],
                       font(justify="left top")],
                      [S("instances"), [S("project"), PROJECT, [S("path"), "/" + root_uuid, [S("page"), str(i + 2)]]]]])
        x += 76.2
        if x > 300:
            x, y = 30.48, y + 40.64
    notes = [
        "better-md80: MD80 v3.0 form-factor BLDC controller for 48 V nominal / 60 V max buses.",
        "Voltage-limiting parts of the original (gate driver, bus caps, regulators, TVS) replaced with 100 V-class parts.",
        "Supply rails are power symbols; every other net is a global label, named the same on every sheet.",
        "See ../docs/ for architecture, BOM, thermal/layout and firmware notes.",
    ]
    for k, t in enumerate(notes):
        items.append([S("text"), t, [S("exclude_from_sim"), S("no")], [S("at"), 30.48, 160 + k * 6, 0],
                      font(size=2.0, justify="left"), [S("uuid"), uid("note", str(k))]])
    doc = [S("kicad_sch"), [S("version"), 20250114], [S("generator"), "eeschema"],
           [S("generator_version"), "9.0"], [S("uuid"), root_uuid], [S("paper"), "A4"],
           [S("title_block"), [S("title"), "better-md80 - 60 V MD80-compatible motor controller"],
            [S("date"), "2026-09-28"], [S("rev"), REV], [S("company"), "better-md80"]],
           [S("lib_symbols")]] + items + [
        [S("sheet_instances"), [S("path"), "/", [S("page"), "1"]]], [S("embedded_fonts"), S("no")]]
    with open(os.path.join(ROOT, PROJECT + ".kicad_sch"), "w", encoding="utf8", newline="\n") as f:
        f.write(dump(doc) + "\n")


def write_project_files():
    with open(os.path.join(ROOT, "sym-lib-table"), "w", newline="\n") as f:
        f.write('(sym_lib_table\n\t(version 7)\n\t(lib (name "better_md80")(type "KiCad")'
                '(uri "${KIPRJMOD}/lib/better_md80.kicad_sym")(options "")(descr "better-md80 project symbols"))\n)\n')
    with open(os.path.join(ROOT, "fp-lib-table"), "w", newline="\n") as f:
        f.write('(fp_lib_table\n\t(version 7)\n\t(lib (name "better_md80")(type "KiCad")'
                '(uri "${KIPRJMOD}/lib/better_md80.pretty")(options "")(descr "MD80 mechanical footprints"))\n)\n')
    pro = os.path.join(ROOT, PROJECT + ".kicad_pro")
    if not os.path.exists(pro):
        import json
        json.dump({"meta": {"filename": PROJECT + ".kicad_pro", "version": 3},
                   "board": {"design_settings": {"defaults": {}, "rules": {}}},
                   "sheets": [], "text_variables": {}}, open(pro, "w"), indent=2)


def main():
    os.makedirs(os.path.join(ROOT, "lib"), exist_ok=True)
    with open(libsym.PROJECT_LIB, "w", encoding="utf8", newline="\n") as f:
        f.write(dump(libsym.custom_library()) + "\n")
    libsym._trees.pop("better_md80", None)
    flats = {}
    for sh in design.SHEETS:
        for p in sh["parts"]:
            if p.lib_id not in flats:
                lib, name = p.lib_id.split(":")
                flats[p.lib_id] = libsym.flat_symbol(lib, name)
    root_uuid = uid("root")
    for i, sh in enumerate(design.SHEETS):
        paper = write_sheet(sh, root_uuid, uid("sheet", sh["file"]), i + 2, flats)
        print("wrote", sh["file"], paper, len(sh["parts"]), "parts")
    write_root(root_uuid, design.SHEETS)
    write_project_files()


if __name__ == "__main__":
    main()
