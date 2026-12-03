"""Fill the zones in memory and list the islands of a net's outer-layer fills that hold no via.
An island with no via reaches the inner GND planes only through pads or tracks, if at all.
  <KiCad python> tools/gnd_islands.py <board.kicad_pcb> [net=GND]
"""
import sys

import pcbnew

b = pcbnew.LoadBoard(sys.argv[1])
net = sys.argv[2] if len(sys.argv) > 2 else "GND"
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
mm = pcbnew.ToMM
vias = [t for t in b.GetTracks() if t.GetClass() == "PCB_VIA" and t.GetNetname() == net]
pads = [p for p in b.GetPads() if p.GetNetname() == net]
for z in b.Zones():
    if z.GetNetname() != net:
        continue
    for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
        if not z.IsOnLayer(layer):
            continue
        polys = z.GetFilledPolysList(layer)
        for i in range(polys.OutlineCount()):
            ol = polys.Outline(i)
            if any(ol.PointInside(v.GetPosition()) for v in vias):
                continue
            bb = ol.BBox()
            inside = [f"{p.GetParentFootprint().GetReference()}.{p.GetNumber()}" for p in pads
                      if p.IsOnLayer(layer) and ol.PointInside(p.GetPosition())]
            print(f"{z.GetZoneName() or '?'} {b.GetLayerName(layer)} island {i}: x {mm(bb.GetLeft()):.2f}-"
                  f"{mm(bb.GetRight()):.2f} y {mm(bb.GetTop()):.2f}-{mm(bb.GetBottom()):.2f}  pads {inside}")
