"""List tracks (net, layer, ends, width) that touch a rectangle, for finding free lanes on one layer.
  <KiCad python> tools/tracks_in.py <board.kicad_pcb> x0 y0 x1 y1 [layer ...]
"""
import sys

import pcbnew

b = pcbnew.LoadBoard(sys.argv[1])
x0, y0, x1, y1 = map(float, sys.argv[2:6])
layers = set(sys.argv[6:])
mm = pcbnew.ToMM
rows = []
for t in b.GetTracks():
    if t.GetClass() != "PCB_TRACK":
        continue
    ly = t.GetLayerName()
    if layers and ly not in layers:
        continue
    s, e = t.GetStart(), t.GetEnd()
    xa, ya, xb, yb = mm(s.x), mm(s.y), mm(e.x), mm(e.y)
    if max(xa, xb) < x0 or min(xa, xb) > x1 or max(ya, yb) < y0 or min(ya, yb) > y1:
        continue
    rows.append((ly, t.GetNetname(), round(xa, 2), round(ya, 2), round(xb, 2), round(yb, 2), mm(t.GetWidth())))
for ly, n, xa, ya, xb, yb, w in sorted(rows):
    print(f"  {ly:7s} {n[:14]:14s} ({xa:7.2f}, {ya:7.2f}) -> ({xb:7.2f}, {yb:7.2f})  w {w:.2f}")
