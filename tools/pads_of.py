"""Print pad centres, sizes and nets of parts on the generated board (KiCad python), for writing routes.
  <KiCad python> tools/pads_of.py <board.kicad_pcb> REF [REF ...]
"""
import sys

import pcbnew

b = pcbnew.LoadBoard(sys.argv[1])
mm = pcbnew.ToMM
for ref in sys.argv[2:]:
    f = b.FindFootprintByReference(ref)
    side = "B" if f.IsFlipped() else "F"
    print(f"{ref} {side} at ({mm(f.GetPosition().x):.3f}, {mm(f.GetPosition().y):.3f}) rot {f.GetOrientationDegrees():.0f}")
    for p in f.Pads():
        if not p.GetNumber():
            continue
        bb = p.GetBoundingBox()
        print(f"   {p.GetNumber():>3} {p.GetNetname()[:16]:16s} ({mm(p.GetPosition().x):.3f}, {mm(p.GetPosition().y):.3f})"
              f"  box x {mm(bb.GetLeft()):.2f}-{mm(bb.GetRight()):.2f} y {mm(bb.GetTop()):.2f}-{mm(bb.GetBottom()):.2f}")
