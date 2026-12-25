"""Free spots for a through via near a pad: clear of every track, via and pad of another net on every layer.

  <KiCad python> tools/via_spot.py <board.kicad_pcb> REF.PAD [d=0.45] [radius=2.5] [n=6]

Zones are ignored (a pour clears around a new via by itself). Clearance is 0.2 mm to 60 V nets (HV_60V class
patterns from tools/set_rules.py), 0.15 mm otherwise, 0.3 mm to the board edge. Prints the n nearest spots to the
pad's edge, each with its distance, on a 0.05 mm grid. A spot is only a candidate: the via still needs a trace
(or an overlapping pad edge) and DRC.
"""
import fnmatch
import math
import sys

import pcbnew

HV = ["VBUS", "VDRAIN", "PH*", "SW12", "BST12", "GH*", "CPH", "CPL", "VCP", "SNUB*", "RON12"]


def hv(n):
    return any(fnmatch.fnmatch(n, p) for p in HV)


def main():
    b = pcbnew.LoadBoard(sys.argv[1])
    ref, num = sys.argv[2].split(".")
    d = float(sys.argv[3]) if len(sys.argv) > 3 else 0.45
    R = float(sys.argv[4]) if len(sys.argv) > 4 else 2.5
    nmax = int(sys.argv[5]) if len(sys.argv) > 5 else 6
    mm, FM = pcbnew.ToMM, pcbnew.FromMM
    pad = [p for p in b.FindFootprintByReference(ref).Pads() if p.GetNumber() == num][0]
    net = pad.GetNetname()
    outline = pcbnew.SHAPE_POLY_SET()
    b.GetBoardPolygonOutlines(outline, False)
    items = []
    for t in b.GetTracks():
        if t.GetNetname() == net:
            continue
        if t.GetClass() == "PCB_VIA":
            shape = ("circle", t.GetPosition(), t.GetWidth(pcbnew.F_Cu) // 2)
        else:
            shape = ("seg", pcbnew.SEG(t.GetStart(), t.GetEnd()), t.GetWidth() // 2)
        items.append((t.GetBoundingBox(), shape, t.GetNetname()))
    for f in b.GetFootprints():
        for p in f.Pads():
            if p.GetNetname() == net and net:
                continue
            for lay in (pcbnew.F_Cu, pcbnew.B_Cu, pcbnew.In1_Cu):
                if p.IsOnLayer(lay):
                    items.append((p.GetBoundingBox(), p.GetEffectiveShape(lay), p.GetNetname()))
    pc = pad.GetPosition()
    pbox = pad.GetBoundingBox()
    found = []
    step = 0.05
    k = int(R / step)
    for i in range(-k, k + 1):
        for j in range(-k, k + 1):
            x, y = mm(pc.x) + i * step, mm(pc.y) + j * step
            c = pcbnew.VECTOR2I(FM(x), FM(y))
            # distance from the via edge to the pad (0 when touching)
            dist = max(0.0, mm(pad.GetEffectiveShape(pcbnew.F_Cu if pad.IsOnLayer(pcbnew.F_Cu) else pcbnew.B_Cu)
                               .GetClearance(pcbnew.SHAPE_CIRCLE(c, FM(d / 2)))))
            if dist > R or dist < 0.15:   # off the pad (no via-in-pad), a short trace joins them
                continue
            e = FM(0.3 + d / 2)
            if not all(outline.Contains(pcbnew.VECTOR2I(c.x + dx, c.y + dy)) for dx, dy in ((e, 0), (-e, 0), (0, e), (0, -e))):
                continue
            via = pcbnew.SHAPE_CIRCLE(c, FM(d / 2))
            vb = pcbnew.BOX2I(pcbnew.VECTOR2I(c.x - FM(d), c.y - FM(d)), pcbnew.VECTOR2L(FM(2 * d), FM(2 * d)))
            vb.Inflate(FM(0.3))
            ok = True
            for bb, shape, n in items:
                if not bb.Intersects(vb):
                    continue
                clr = FM(0.2 if (hv(n) or hv(net)) else 0.15)
                if isinstance(shape, tuple) and shape[0] == "circle":
                    hit = (shape[1] - c).EuclideanNorm() < shape[2] + FM(d / 2) + clr
                elif isinstance(shape, tuple):
                    hit = via.Collide(shape[1], clr + shape[2])
                else:
                    hit = shape.Collide(via, clr)
                if hit:
                    ok = False
                    break
            if ok:
                found.append((dist, round(x, 2), round(y, 2)))
    found.sort()
    out, seen = [], []
    for dist, x, y in found:
        if any(math.hypot(x - a, y - c) < 0.4 for a, c in seen):
            continue
        seen.append((x, y))
        out.append(f"  ({x:.2f}, {y:.2f})  {dist:.2f} mm from {ref}.{num}")
        if len(out) >= nmax:
            break
    print(f"{ref}.{num} [{net}] via d {d}:")
    print("\n".join(out) if out else "  no free spot")


if __name__ == "__main__":
    main()
