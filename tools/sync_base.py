"""Bring the parts-only base board in line with the netlist after a schematic change.

  <KiCad python> tools/sync_base.py            (edits hardware/base/revB_parts.kicad_pcb in place)

A part the netlist has and the base lacks is added from its library footprint, parked off the board at x 190 (the
board script then places it). A part whose footprint changed is replaced by the new library footprint at the same
position, side and rotation: when its name changed, or when its pads or drawn lines no longer match the project library
(gen_fp.py output). A stock KiCad footprint is compared by name only and its pad differences are listed, not applied. A
part the netlist no longer has is removed. Prints every change.
"""
import os
import subprocess
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from localpaths import VIBE_PCB_SCRIPTS  # noqa: E402
sys.path.insert(0, VIBE_PCB_SCRIPTS)
from kipcb_net import read_net  # noqa: E402

HW = os.path.normpath(os.path.join(HERE, "..", "hardware"))
BASE = os.path.join(HW, "base", "revB_parts.kicad_pcb")
STOCK = os.path.join(os.path.dirname(os.path.dirname(sys.executable)), "share", "kicad", "footprints")
LOCAL = {"better_md80": os.path.join(HW, "lib", "better_md80.pretty")}


def load(fpid):
    lib, name = fpid.split(":", 1)
    path = LOCAL.get(lib, os.path.join(STOCK, lib + ".pretty"))
    f = pcbnew.FootprintLoad(path, name)
    if f is None:
        raise SystemExit(f"footprint {fpid} not found in {path}")
    f.SetFPID(pcbnew.LIB_ID(lib, name))
    return f


def content(f):
    """Pads and drawn shapes of a footprint as placed, in um, in no particular order (texts and fields left out)."""
    def um(v):
        return round(v.x / 1000), round(v.y / 1000)
    pads, shapes = [], []
    for p in f.Pads():
        layers = list(p.GetLayerSet().Seq())
        poly = p.GetEffectivePolygon(layers[0] if layers else pcbnew.F_Cu, pcbnew.ERROR_INSIDE)
        bb = poly.BBox()
        pads.append((p.GetNumber(), tuple(layers), int(p.GetAttribute()), int(p.GetShape()), um(p.GetPosition()),
                     um(bb.GetPosition()), um(bb.GetEnd()), um(p.GetDrillSize()), round(poly.Area() / 1e10)))
    for g in f.GraphicalItems():
        if g.GetClass() == "PCB_SHAPE":
            bb = g.GetBoundingBox()
            shapes.append((g.GetLayer(), int(g.GetShape()), um(bb.GetPosition()), um(bb.GetEnd()), g.GetWidth()))
    return sorted(pads), sorted(shapes)


def compare():
    """Print, one per line, the parts whose footprint kept its name but not its content. Runs as its own process, on a
    scratch board, and writes nothing: pcbnew crashed at random when one process compared and then edited the base."""
    comps, _ = read_net(os.path.join(HW, "better-md80.net"))
    b, scratch = pcbnew.LoadBoard(BASE), pcbnew.CreateEmptyBoard()
    for old in b.GetFootprints():
        name = old.GetFPIDAsString()
        if name != comps.get(old.GetReference(), {}).get("footprint"):
            continue
        f = load(name)
        scratch.Add(f)      # Flip crashes on a footprint without a board
        if old.IsFlipped():
            f.Flip(f.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
        f.SetPosition(old.GetPosition())
        f.SetOrientationDegrees(old.GetOrientationDegrees())
        new, was = content(f), content(old)
        if name.split(":")[0] in LOCAL and new != was:
            print("CHANGED", old.GetReference())
        elif new[0] != was[0]:
            print("STOCK", old.GetReference())
    print("COMPARED")
    sys.stdout.flush()
    os._exit(0)


def main():
    comps, _ = read_net(os.path.join(HW, "better-md80.net"))
    r = subprocess.run([sys.executable, os.path.abspath(__file__), "--compare"], capture_output=True, text=True)
    lines = r.stdout.split("\n")
    if "COMPARED" not in lines:
        raise SystemExit(f"footprint comparison failed (exit {r.returncode}), base board not touched\n{r.stderr}")
    changed = {v[8:] for v in lines if v.startswith("CHANGED ")}
    stock = sorted(v[6:] for v in lines if v.startswith("STOCK "))
    if stock:
        print(f"not replaced, pads differ from the installed KiCad library: {stock}")
    b = pcbnew.LoadBoard(BASE)
    have = {f.GetReference(): f for f in b.GetFootprints()}
    park_y, edits = 80.0, 0
    for ref, c in sorted(comps.items()):
        old = have.get(ref)
        if old is not None and old.GetFPIDAsString() == c["footprint"] and ref not in changed:
            continue
        edits += 1
        f = load(c["footprint"])
        f.SetReference(ref)
        if old is None:
            f.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(190.0), pcbnew.FromMM(park_y)))
            park_y += 4.0
            b.Add(f)
            print(f"added {ref} {c['footprint']} (parked)")
        else:
            pos, rot, flipped = old.GetPosition(), old.GetOrientationDegrees(), old.IsFlipped()
            b.Remove(old)
            b.Add(f)
            if flipped:
                f.Flip(f.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
            f.SetPosition(pos)
            f.SetOrientationDegrees(rot)
            print(f"replaced {ref} {old.GetFPIDAsString()} -> " + ("new content" if ref in changed else c["footprint"]))
    for ref, f in have.items():
        if ref not in comps:
            edits += 1
            b.Remove(f)
            print(f"removed {ref}")
    if edits:
        b.Save(BASE)
    else:
        print("base board already matches")


if __name__ == "__main__":
    compare() if "--compare" in sys.argv else main()
