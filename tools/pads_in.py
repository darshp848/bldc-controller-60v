"""List every pad (ref.pad, side, net, centre, box) inside a rectangle, for planning vias and lanes.
  <KiCad python> tools/pads_in.py <board.kicad_pcb> x0 y0 x1 y1 [F|B]
"""
import sys

import pcbnew

b = pcbnew.LoadBoard(sys.argv[1])
x0, y0, x1, y1 = map(float, sys.argv[2:6])
only = sys.argv[6] if len(sys.argv) > 6 else ""
mm = pcbnew.ToMM
rows = []
for f in b.GetFootprints():
    side = "B" if f.IsFlipped() else "F"
    if only and side != only and not any(p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH for p in f.Pads()):
        continue
    for p in f.Pads():
        bb = p.GetBoundingBox()
        l, r, t, bo = mm(bb.GetLeft()), mm(bb.GetRight()), mm(bb.GetTop()), mm(bb.GetBottom())
        if r < x0 or l > x1 or bo < y0 or t > y1:
            continue
        th = "TH" if p.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH) else side
        rows.append((t, l, f"{f.GetReference()}.{p.GetNumber():<3} {th:2s} {p.GetNetname()[:14]:14s} "
                           f"x {l:.2f}-{r:.2f} y {t:.2f}-{bo:.2f}"))
for _, _, s in sorted(rows):
    print(s)
