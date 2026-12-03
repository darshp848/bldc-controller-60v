"""Screw-head ring check for MECH1's mounting holes (copper_hygiene.py finds only one-hole footprints).

For every round hole of 2.0 mm or more in MECH1, list F.Cu / B.Cu copper of any net but GND (tracks, vias, pads,
filled zones) inside the hole's radius plus 0.4 x its drill. Zones are filled in memory first.
  <KiCad python> tools/screw_rings.py <board.kicad_pcb> [ref=MECH1] [allowed_net=GND]
"""
import collections
import math
import sys

import pcbnew

b = pcbnew.LoadBoard(sys.argv[1])
ref = sys.argv[2] if len(sys.argv) > 2 else "MECH1"
ok_net = sys.argv[3] if len(sys.argv) > 3 else "GND"
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
mm = pcbnew.ToMM
OUTER = (pcbnew.F_Cu, pcbnew.B_Cu)


def seg_dist(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    L = dx * dx + dy * dy
    t = 0.0 if L == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / L))
    return math.hypot(px - ax - t * dx, py - ay - t * dy)


holes = [(mm(p.GetPosition().x), mm(p.GetPosition().y), mm(p.GetDrillSize().x))
         for p in b.FindFootprintByReference(ref).Pads()
         if p.GetDrillSize().x == p.GetDrillSize().y and mm(p.GetDrillSize().x) >= 2.0]
bad = 0
for x, y, d in holes:
    R = d / 2 + 0.4 * d
    hits = collections.Counter()
    for t in b.GetTracks():
        n = t.GetNetname()
        if n == ok_net:
            continue
        if t.GetClass() == "PCB_VIA":
            if math.hypot(mm(t.GetPosition().x) - x, mm(t.GetPosition().y) - y) - mm(t.GetWidth(pcbnew.F_Cu)) / 2 < R:
                hits[f"via {n}"] += 1
        elif t.GetLayer() in OUTER:
            s, e = t.GetStart(), t.GetEnd()
            if seg_dist(x, y, mm(s.x), mm(s.y), mm(e.x), mm(e.y)) - mm(t.GetWidth()) / 2 < R:
                hits[f"track {n} {t.GetLayerName()}"] += 1
    c = pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y))
    for f in b.GetFootprints():
        if f.GetReference() == ref:
            continue
        for p in f.Pads():
            if p.GetNetname() == ok_net or not (p.IsOnLayer(pcbnew.F_Cu) or p.IsOnLayer(pcbnew.B_Cu)):
                continue
            if p.HitTest(c, pcbnew.FromMM(R)):
                hits[f"pad {f.GetReference()}.{p.GetNumber()} {p.GetNetname()}"] += 1
    for z in b.Zones():
        if z.GetIsRuleArea() or z.GetNetname() == ok_net:
            continue
        for lay in OUTER:
            if z.IsOnLayer(lay) and z.HasFilledPolysForLayer(lay):
                fp = z.GetFilledPolysList(lay)
                if fp.OutlineCount() and fp.Collide(c, pcbnew.FromMM(R)):
                    hits[f"zone {z.GetNetname()} {b.GetLayerName(lay)}"] += 1
    bad += bool(hits)
    print(f"hole ({x:.2f}, {y:.2f}) drill {d:.2f} ring {R:.2f}: {dict(hits) if hits else 'clear'}")
print(f"screw rings: {len(holes)} holes, {bad} with other-net copper")
sys.exit(1 if bad else 0)
