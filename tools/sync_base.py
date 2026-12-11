"""Bring the parts-only base board in line with the netlist after a schematic change.

  <KiCad python> tools/sync_base.py            (edits hardware/base/revB_parts.kicad_pcb in place)

A part the netlist has and the base lacks is added from its library footprint, parked off the board at x 190 (the
board script then places it). A part whose footprint changed is replaced by the new library footprint at the same
position, side and rotation. A part the netlist no longer has is removed. Prints every change.
"""
import os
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


def main():
    comps, _ = read_net(os.path.join(HW, "better-md80.net"))
    b = pcbnew.LoadBoard(BASE)
    have = {f.GetReference(): f for f in b.GetFootprints()}
    park_y = 80.0
    for ref, c in sorted(comps.items()):
        old = have.get(ref)
        if old is not None and old.GetFPIDAsString() == c["footprint"]:
            continue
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
            print(f"replaced {ref} {old.GetFPIDAsString()} -> {c['footprint']}")
    for ref, f in have.items():
        if ref not in comps:
            b.Remove(f)
            print(f"removed {ref}")
    b.Save(BASE)


if __name__ == "__main__":
    main()
