"""JLCPCB bare-board order plus hand-assembly package for hardware/better-md80.kicad_pcb (kicad-cli only).

  python -X utf8 tools/fab_jlc.py            writes hardware/fab/

1. Copies the board to a temp folder, refills every zone with kicad-cli DRC (the project rules apply) and saves it,
   so the Gerbers carry the fills DRC checked. Stops on any DRC error other than the MECH1 / J3 courtyard overlap
   that the MD80 layout also has, or on any unconnected item.
2. Gerbers (6 copper layers, mask, paste for the stencil, silk, Edge.Cuts) and Excellon drill (PTH and NPTH in
   separate files), zipped for upload: better-md80_jlc_gerbers.zip. Fails if a copper layer has no filled region.
3. Hand-assembly BOM (better-md80_hand_bom.csv): one line per value + footprint + MPN, with the top and bottom
   designators split, so each side can be pasted and placed from its own column. Lines without an MPN are counted.
4. Placement file (better-md80_pos.csv) and assembly drawings per side (assembly_top.pdf, assembly_bottom.pdf,
   bottom mirrored as seen when the board is flipped).
"""
import collections
import csv
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HW = os.path.join(ROOT, "hardware")
NAME = "better-md80"
OUT = os.path.join(HW, "fab")
KDIR = os.environ.get("KICAD_BIN", os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "KiCad", "10.0", "bin"))
CLI = os.path.join(KDIR, "kicad-cli.exe" if os.name == "nt" else "kicad-cli")
COPPER = ["F.Cu", "In1.Cu", "In2.Cu", "In3.Cu", "In4.Cu", "B.Cu"]
LAYERS = COPPER + ["F.Mask", "B.Mask", "F.Paste", "B.Paste", "F.SilkS", "B.SilkS", "Edge.Cuts"]
KNOWN = {("courtyards_overlap", frozenset({"MECH1", "J3"}))}   # MD80 layout has it too; see PR notes


def cli(*a):
    r = subprocess.run([CLI, *a], capture_output=True, text=True, stdin=subprocess.DEVNULL, encoding="utf-8",
                       errors="replace", timeout=1800)
    if r.returncode not in (0, 5):     # 5: DRC found violations, read from the report
        sys.exit("kicad-cli %s failed (%d): %s" % (" ".join(a[:3]), r.returncode, (r.stderr or r.stdout)[-600:]))
    return r.stdout


def refilled_copy():
    tmp = tempfile.mkdtemp(prefix="fab_")
    for ext in (".kicad_pcb", ".kicad_pro", ".kicad_dru"):
        shutil.copy2(os.path.join(HW, NAME + ext), os.path.join(tmp, NAME + ext))
    pcb = os.path.join(tmp, NAME + ".kicad_pcb")
    rep = os.path.join(tmp, "drc.json")
    cli("pcb", "drc", "--refill-zones", "--save-board", "--severity-error", "--format", "json", "-o", rep, pcb)
    d = json.load(open(rep, encoding="utf-8"))
    bad = []
    for v in d.get("violations", []):
        refs = frozenset(re.sub(r"^Footprint (\S+).*", r"\1", i["description"]) for i in v["items"])
        if v["severity"] == "error" and (v["type"], refs) not in KNOWN:
            bad.append(v["description"] + " | " + " / ".join(i["description"] for i in v["items"]))
    bad += ["unconnected: " + u["description"] for u in d.get("unconnected_items", [])]
    if bad:
        sys.exit("DRC on the refilled copy:\n  " + "\n  ".join(bad[:20]))
    return pcb


def gerbers(pcb):
    g = os.path.join(OUT, "gerbers")
    shutil.rmtree(g, ignore_errors=True)
    os.makedirs(g)
    cli("pcb", "export", "gerbers", "-l", ",".join(LAYERS), "-o", g + os.sep, pcb)
    cli("pcb", "export", "drill", "--format", "excellon", "--excellon-units", "mm", "--excellon-separate-th",
        "--generate-map", "--map-format", "gerberx2", "-o", g + os.sep, pcb)
    files = sorted(os.listdir(g))
    for layer in COPPER:
        f = [x for x in files if x.startswith(NAME + "-" + layer.replace(".", "_"))]
        if not f or "G36" not in open(os.path.join(g, f[0]), encoding="ascii", errors="replace").read():
            sys.exit("no filled regions in the %s Gerber (%s)" % (layer, f))
    z = os.path.join(OUT, NAME + "_jlc_gerbers.zip")
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as zf:
        for x in files:
            zf.write(os.path.join(g, x), x)
    return files, z


def bom_and_pos(pcb):
    pos = os.path.join(OUT, NAME + "_pos.csv")
    cli("pcb", "export", "pos", "--format", "csv", "--units", "mm", "--side", "both", "-o", pos, pcb)
    side = {r["Ref"]: r["Side"] for r in csv.DictReader(open(pos, encoding="utf-8"))}
    raw = os.path.join(tempfile.mkdtemp(prefix="bom_"), "bom.csv")
    cli("sch", "export", "bom", "--fields", "Reference,Value,Footprint,MPN,${DNP},Note",
        "--labels", "Ref,Value,Footprint,MPN,DNP,Note", "--group-by", "", "--ref-range-delimiter", "",
        "-o", raw, os.path.join(HW, NAME + ".kicad_sch"))
    lines = collections.OrderedDict()
    for r in csv.DictReader(open(raw, encoding="utf-8")):
        key = (r["Value"], r["Footprint"].split(":")[-1], r["MPN"], r["DNP"])
        e = lines.setdefault(key, dict(top=[], bottom=[], other=[], note=set()))
        s = side.get(r["Ref"])
        (e["top"] if s == "top" else e["bottom"] if s == "bottom" else e["other"]).append(r["Ref"])
        if r["Note"]:
            e["note"].add(r["Note"])

    def nat(ref):
        m = re.match(r"([A-Z]+)(\d+)", ref)
        return (m.group(1), int(m.group(2))) if m else (ref, 0)

    out = os.path.join(OUT, NAME + "_hand_bom.csv")
    no_mpn = 0
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Qty", "Top", "Bottom", "Value", "MPN", "Footprint", "DNP", "Note"])
        for (val, fp, mpn, dnp), e in sorted(lines.items(), key=lambda kv: nat(sorted(
                kv[1]["top"] + kv[1]["bottom"] + kv[1]["other"], key=nat)[0])):
            n = len(e["top"]) + len(e["bottom"]) + len(e["other"])
            if not mpn and not dnp:
                no_mpn += 1
            w.writerow([n, " ".join(sorted(e["top"], key=nat)), " ".join(sorted(e["bottom"] + e["other"], key=nat)),
                        val, mpn, fp, dnp, "; ".join(sorted(e["note"]))])
    return out, pos, no_mpn, len(lines)


def drawings(pcb):
    for side, layers, extra in (("top", "F.Fab,Edge.Cuts", []), ("bottom", "B.Fab,Edge.Cuts", ["--mirror"])):
        cli("pcb", "export", "pdf", "-l", layers, "--mode-single", "--sdnp", "--ev", "--black-and-white", "--scale", "3",
            *extra, "-o", os.path.join(OUT, "assembly_%s.pdf" % side), pcb)


def main():
    os.makedirs(OUT, exist_ok=True)
    pcb = refilled_copy()
    files, z = gerbers(pcb)
    bom, pos, no_mpn, nlines = bom_and_pos(pcb)
    drawings(pcb)
    print("gerbers + drill: %d files -> %s" % (len(files), os.path.relpath(z, ROOT)))
    print("hand BOM: %d lines, %d fitted lines without an MPN -> %s" % (nlines, no_mpn, os.path.relpath(bom, ROOT)))
    print("placement: %s; assembly drawings: hardware/fab/assembly_top.pdf, assembly_bottom.pdf"
          % os.path.relpath(pos, ROOT))


if __name__ == "__main__":
    main()
