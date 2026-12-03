"""Reference designators on the silkscreen: keep each one off pads, other silk and the board edge.

Collisions use the exact text strokes and pad / graphic shapes (as KiCad DRC does), not bounding boxes.
A reference that clashes is moved to the first free spot around its part (above, below, left, right of the
courtyard, then further out, horizontal before vertical), off every other part's courtyard on that side so a body
does not cover it. A reference with no free spot within 2 mm is hidden on the silkscreen; the fab-layer copy keeps
it in the assembly drawing. Footprint silk segments that cross the board edge are dropped. Run last, after routing.
"""
import pcbnew

MASK = 0.15       # silk to exposed copper (pad + mask expansion)
SILK = 0.12       # silk to silk
EDGE = 0.3        # silk to board edge
GAPS = (0.0, 0.3, 0.6, 1.0, 1.5, 2.0)


def _mm(v):
    return pcbnew.FromMM(v)


def place_refs(b):
    outline = pcbnew.SHAPE_POLY_SET()
    b.GetBoardPolygonOutlines(outline, False)
    fps = sorted(b.GetFootprints(), key=lambda f: f.GetReference())
    sides = {pcbnew.F_SilkS: pcbnew.F_Cu, pcbnew.B_SilkS: pcbnew.B_Cu}

    def in_board(item, layer):
        bb = item.GetBoundingBox()
        e = _mm(EDGE)
        return all(outline.Contains(pcbnew.VECTOR2I(x, y))
                   for x in (bb.GetLeft() - e, bb.GetRight() + e) for y in (bb.GetTop() - e, bb.GetBottom() + e))

    # footprint silk within EDGE of the board edge (e.g. an inductor outline at the rim)
    edges = [outline.COutline(i) for i in range(outline.OutlineCount())]
    edges += [outline.CHole(i, j) for i in range(outline.OutlineCount()) for j in range(outline.HoleCount(i))]
    edge_segs = [e.CSegment(k) for e in edges for k in range(e.SegmentCount())]
    dropped = []
    for f in fps:
        for g in list(f.GraphicalItems()):
            if g.GetClass() != "PCB_FIELD" and g.GetLayer() in sides and \
                    any(g.GetEffectiveShape(g.GetLayer()).Collide(s, _mm(EDGE)) for s in edge_segs):
                f.Remove(g)
                dropped.append(f.GetReference())

    pads, graphics, courts = {}, {}, {}
    for silk, cu in sides.items():
        pads[silk] = [(p.GetBoundingBox(), p.GetEffectiveShape(cu)) for f in fps for p in f.Pads() if p.IsOnLayer(cu)]
        graphics[silk] = [(g.GetBoundingBox(), g.GetEffectiveShape(silk)) for f in fps for g in f.GraphicalItems()
                          if g.GetLayer() == silk and g.GetClass() != "PCB_FIELD"]
        crt = pcbnew.F_CrtYd if silk == pcbnew.F_SilkS else pcbnew.B_CrtYd
        courts[silk] = []
        for f in fps:
            cy = f.GetCourtyard(crt)
            if not cy.IsEmpty():
                courts[silk].append((f, cy))     # the polygon: MECH1's courtyard box spans the whole board
    texts = {pcbnew.F_SilkS: [], pcbnew.B_SilkS: []}

    def hits(shape, bb, items, clr):
        bb = pcbnew.BOX2I(bb.GetPosition(), bb.GetSize())
        bb.Inflate(clr)
        return any(bb.Intersects(ob) and shape.Collide(os, clr) for ob, os in items)

    def free(f, t, layer, avoid_bodies):
        if not in_board(t, layer):
            return False
        shape, bb = t.GetEffectiveTextShape(), t.GetBoundingBox()
        if hits(shape, bb, pads[layer], _mm(MASK)) or hits(shape, bb, graphics[layer], _mm(SILK)) \
                or hits(shape, bb, texts[layer], _mm(SILK)):
            return False
        if avoid_bodies and any(o.GetReference() != f.GetReference() and bb.Intersects(c.BBox())
                                and c.Collide(shape, 0) for o, c in courts[layer]):
            return False
        return True

    moved, hidden = [], []
    for f in fps:
        t = f.Reference()
        if not t.IsVisible() or t.GetLayer() not in sides:
            continue
        layer = t.GetLayer()
        if not free(f, t, layer, avoid_bodies=False):
            pos0, ang0 = t.GetPosition(), t.GetTextAngleDegrees()
            crt = pcbnew.F_CrtYd if layer == pcbnew.F_SilkS else pcbnew.B_CrtYd
            cy = f.GetCourtyard(crt)
            cb = cy.BBox() if not cy.IsEmpty() else f.GetBoundingBox(False)
            cx, cyc = cb.GetCenter().x, cb.GetCenter().y
            hw, hh = cb.GetWidth() / 2, cb.GetHeight() / 2
            found = False
            for gap in GAPS:
                g = _mm(gap)
                for ang in (0, 90):
                    t.SetTextAngleDegrees(ang)
                    t.SetPosition(pcbnew.VECTOR2I(int(cx), int(cyc)))
                    tw, th = t.GetBoundingBox().GetWidth() / 2, t.GetBoundingBox().GetHeight() / 2
                    ox, oy = hw + tw + g, hh + th + g
                    for dx, dy in ((0, -oy), (0, oy), (-ox, 0), (ox, 0), (-ox, -oy), (ox, -oy), (-ox, oy), (ox, oy)):
                        t.SetPosition(pcbnew.VECTOR2I(int(cx + dx), int(cyc + dy)))
                        if free(f, t, layer, avoid_bodies=True):
                            found = True
                            break
                    if found:
                        break
                if found:
                    break
            if not found:
                # last resort: inside the part's own outline (readable on the bare board, as IC labels usually are)
                for ang in (0, 90):
                    t.SetTextAngleDegrees(ang)
                    t.SetPosition(pcbnew.VECTOR2I(int(cx), int(cyc)))
                    if free(f, t, layer, avoid_bodies=True):
                        found = True
                        break
            if found:
                moved.append(f.GetReference())
            else:
                t.SetPosition(pos0)
                t.SetTextAngleDegrees(ang0)
                t.SetVisible(False)
                hidden.append(f.GetReference())
                continue
        texts[layer].append((t.GetBoundingBox(), t.GetEffectiveTextShape()))
    print(f"silk: dropped edge silk on {sorted(set(dropped))}; moved {len(moved)} references {moved}; "
          f"hid {len(hidden)} {hidden}")
    return moved, hidden
