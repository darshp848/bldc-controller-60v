"""Replace right-angle (and sharper) track corners with 45-degree chamfers.

A corner is chamfered only where exactly two segments of one net and layer meet and nothing else is there: no via,
no pad, no third segment, and no other track end on the two segments within the chamfer length. Branch points,
pad entries and vias stay where the routing put them, so no connection can be lost. Run before saving the board.
"""
import math
from collections import defaultdict

import pcbnew

MM = pcbnew.FromMM
TO_MM = pcbnew.ToMM


def chamfer_corners(board, length=0.35, min_turn=89.0):
    """Chamfer every corner whose direction change is min_turn degrees or more. Returns the count."""
    segs = [t for t in board.GetTracks() if t.Type() == pcbnew.PCB_TRACE_T]
    vias = [(t.GetNetCode(), t.GetPosition()) for t in board.GetTracks() if t.Type() == pcbnew.PCB_VIA_T]
    ends = defaultdict(list)            # (net, layer, x, y) -> [(segment, which end)]
    for s in segs:
        for which, p in ((0, s.GetStart()), (1, s.GetEnd())):
            ends[(s.GetNetCode(), s.GetLayer(), p.x, p.y)].append((s, which))
    pads = [p for f in board.GetFootprints() for p in f.Pads()]
    via_at = {(n, p.x, p.y) for n, p in vias}
    done = 0
    for (net, layer, x, y), lst in list(ends.items()):
        if len(lst) != 2 or (net, x, y) in via_at:
            continue
        (s1, e1), (s2, e2) = lst
        if s1 is s2:
            continue
        pt = pcbnew.VECTOR2I(x, y)
        if any(p.IsOnLayer(layer) and p.HitTest(pt) for p in pads):
            continue
        o1 = s1.GetEnd() if e1 == 0 else s1.GetStart()      # far ends
        o2 = s2.GetEnd() if e2 == 0 else s2.GetStart()
        v1 = (o1.x - x, o1.y - y)
        v2 = (o2.x - x, o2.y - y)
        l1, l2 = math.hypot(*v1), math.hypot(*v2)
        if l1 == 0 or l2 == 0:
            continue
        cosang = (v1[0] * v2[0] + v1[1] * v2[1]) / (l1 * l2)
        interior = math.degrees(math.acos(max(-1.0, min(1.0, cosang))))   # 180 = straight
        if 180.0 - interior < min_turn:
            continue
        c = min(MM(length), 0.45 * l1, 0.45 * l2)
        if c < MM(0.05):
            continue
        # another track end on either leg within the chamfer length would be cut off
        near = False
        for (n2, ly2, x2, y2), lst2 in ends.items():
            if n2 != net or ly2 != layer or (x2, y2) == (x, y):
                continue
            if math.hypot(x2 - x, y2 - y) <= c * 1.01:
                near = True
                break
        if near:
            continue
        a = pcbnew.VECTOR2I(int(x + v1[0] / l1 * c), int(y + v1[1] / l1 * c))
        b = pcbnew.VECTOR2I(int(x + v2[0] / l2 * c), int(y + v2[1] / l2 * c))
        (s1.SetStart if e1 == 0 else s1.SetEnd)(a)
        (s2.SetStart if e2 == 0 else s2.SetEnd)(b)
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(a)
        t.SetEnd(b)
        t.SetWidth(min(s1.GetWidth(), s2.GetWidth()))
        t.SetLayer(layer)
        t.SetNetCode(net)
        board.Add(t)
        done += 1
    return done
