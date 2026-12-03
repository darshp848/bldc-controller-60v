"""Clear spots for fiducials on one side: three far-apart points with no pad, track or via nearby.

  <KiCad python> tools/fid_spots.py <board.kicad_pcb> F|B

A fiducial is a 1 mm copper dot in a 2 mm mask opening (Fiducial_1mm_Mask2mm). A spot qualifies when no pad (any
layer that reaches this side, through-hole included) is within 1.6 mm, no track on this side or via within 1.3 mm,
it is 1.8 mm inside the board edge and 4.5 mm from every mounting hole. Prints the triangle of qualifying spots
with the largest area.
"""
import itertools
import math
import sys

import pcbnew

b = pcbnew.LoadBoard(sys.argv[1])
side = pcbnew.F_Cu if sys.argv[2] == "F" else pcbnew.B_Cu
mm, FM = pcbnew.ToMM, pcbnew.FromMM
outline = pcbnew.SHAPE_POLY_SET()
b.GetBoardPolygonOutlines(outline, False)
bb = outline.BBox()
pads = [(mm(p.GetPosition().x), mm(p.GetPosition().y), max(mm(p.GetBoundingBox().GetWidth()),
                                                          mm(p.GetBoundingBox().GetHeight())) / 2)
        for f in b.GetFootprints() for p in f.Pads() if p.IsOnLayer(side)]
holes = [(mm(p.GetPosition().x), mm(p.GetPosition().y)) for p in b.FindFootprintByReference("MECH1").Pads()]
crt = pcbnew.F_CrtYd if side == pcbnew.F_Cu else pcbnew.B_CrtYd
courts = [f.GetCourtyard(crt) for f in b.GetFootprints()
          if f.GetReference() != "MECH1" and not f.GetReference().startswith("FID") and not f.GetCourtyard(crt).IsEmpty()]
segs, vias = [], []
for t in b.GetTracks():
    if t.GetClass() == "PCB_VIA":
        vias.append((mm(t.GetPosition().x), mm(t.GetPosition().y), mm(t.GetWidth(pcbnew.F_Cu)) / 2))
    elif t.GetLayer() == side:
        segs.append((mm(t.GetStart().x), mm(t.GetStart().y), mm(t.GetEnd().x), mm(t.GetEnd().y), mm(t.GetWidth()) / 2))


def seg_d(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    L = dx * dx + dy * dy
    t = 0 if L == 0 else max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / L))
    return math.hypot(px - ax - t * dx, py - ay - t * dy)


ok = []
x = mm(bb.GetLeft())
while x < mm(bb.GetRight()):
    y = mm(bb.GetTop())
    while y < mm(bb.GetBottom()):
        e = 1.8
        inside = all(outline.Contains(pcbnew.VECTOR2I(FM(x + dx), FM(y + dy)))
                     for dx, dy in ((e, 0), (-e, 0), (0, e), (0, -e), (e * .7, e * .7), (-e * .7, e * .7),
                                    (e * .7, -e * .7), (-e * .7, -e * .7)))
        if inside and all(math.hypot(x - hx, y - hy) > 4.5 for hx, hy in holes) \
                and all(math.hypot(x - px, y - py) - r > 1.6 for px, py, r in pads) \
                and all(math.hypot(x - vx, y - vy) - r > 1.3 for vx, vy, r in vias) \
                and all(seg_d(x, y, *s[:4]) - s[4] > 1.3 for s in segs) \
                and not any(c.Collide(pcbnew.VECTOR2I(FM(x), FM(y)), FM(1.6)) for c in courts):
            ok.append((round(x, 1), round(y, 1)))
        y += 0.5
    x += 0.5
print(f"{len(ok)} clear spots on {sys.argv[2]}")
best, area = None, 0
step = max(1, len(ok) // 300)
cand = ok[::step]
for a, b2, c in itertools.combinations(cand, 3):
    s = abs((b2[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b2[1] - a[1])) / 2
    if s > area:
        best, area = (a, b2, c), s
print("triangle:", best, f"area {area:.0f} mm2")
