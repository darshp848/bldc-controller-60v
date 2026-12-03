"""List vias (net, centre, diameter) inside a rectangle, for planning lanes through via fields.
  <KiCad python> tools/vias_in.py <board.kicad_pcb> x0 y0 x1 y1
"""
import sys

import pcbnew

b = pcbnew.LoadBoard(sys.argv[1])
x0, y0, x1, y1 = map(float, sys.argv[2:6])
mm = pcbnew.ToMM
rows = []
for t in b.GetTracks():
    if t.GetClass() != "PCB_VIA":
        continue
    x, y = mm(t.GetPosition().x), mm(t.GetPosition().y)
    if x0 <= x <= x1 and y0 <= y <= y1:
        rows.append((round(y, 2), round(x, 2), t.GetNetname(), mm(t.GetWidth(pcbnew.F_Cu))))
for y, x, n, d in sorted(rows):
    print(f"  ({x:7.2f}, {y:7.2f})  d {d:.2f}  {n}")
