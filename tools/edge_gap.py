"""Smallest distance from each net class's copper (filled zones, tracks) to the board edge, per layer.

  <KiCad python> tools/edge_gap.py <board.kicad_pcb> [netclass=HV_60V]

Uses the saved fills (tools/check.sh saves the kicad-cli refill). Pads are left out: connector and phase-wire
pads sit where the MD80 has them.
"""
import fnmatch
import json
import os
import sys

import pcbnew

b = pcbnew.LoadBoard(sys.argv[1])
cls = sys.argv[2] if len(sys.argv) > 2 else "HV_60V"
pro = json.load(open(os.path.splitext(sys.argv[1])[0] + ".kicad_pro"))
pats = [p["pattern"] for p in pro["net_settings"]["netclass_patterns"] if p["netclass"] == cls]


def member(n):
    return any(fnmatch.fnmatch(n, p) for p in pats)


outline = pcbnew.SHAPE_POLY_SET()
b.GetBoardPolygonOutlines(outline, False)
edges = [outline.COutline(i) for i in range(outline.OutlineCount())]
segs = [e.CSegment(k) for e in edges for k in range(e.SegmentCount())]
mm = pcbnew.ToMM
worst = {}


def note(layer, net, d, where):
    if layer not in worst or d < worst[layer][0]:
        worst[layer] = (d, net, where)


for z in b.Zones():
    if z.GetIsRuleArea() or not member(z.GetNetname()):
        continue
    for lay in z.GetLayerSet().Seq():
        if not z.HasFilledPolysForLayer(lay):
            continue
        fp = z.GetFilledPolysList(lay)
        for i in range(fp.OutlineCount()):
            ol = fp.Outline(i)
            for k in range(ol.PointCount()):
                p = ol.CPoint(k)
                d = min(s.Distance(p) for s in segs)
                note(b.GetLayerName(lay), z.GetNetname(), mm(d), (round(mm(p.x), 2), round(mm(p.y), 2)))
for t in b.GetTracks():
    if t.GetClass() == "PCB_TRACK" and member(t.GetNetname()):
        for p in (t.GetStart(), t.GetEnd()):
            d = min(s.Distance(p) for s in segs) - t.GetWidth() / 2
            note(t.GetLayerName(), t.GetNetname(), mm(d), (round(mm(p.x), 2), round(mm(p.y), 2)))
for lay, (d, n, w) in sorted(worst.items()):
    print(f"  {lay:7s} {d:.3f} mm  {n} at {w}")
