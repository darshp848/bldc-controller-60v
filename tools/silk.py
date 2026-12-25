"""Reference designators on the silkscreen: keep each one off pads, other silk and the board edge.

Collisions use the exact text strokes and pad / graphic shapes (as KiCad DRC does), not bounding boxes.
A reference that clashes is moved to the first free spot around its part (above, below, left, right of the
courtyard, then further out, horizontal before vertical), off every other part's courtyard on that side so a body
does not cover it. Every part's label is turned on first. A reference with no free spot within 1 mm
(or, for an IC-sized part, on its own body) is hidden on the silkscreen; the fab-layer copy keeps it in the
assembly drawing. Footprint silk segments that cross the board edge are dropped. Run last, after routing.

Sizes (22 Dec 2026): JLCPCB asks for 1.0 mm high text and 0.15 mm lines (jlcpcb.com/capabilities/pcb-capabilities, read
22 Dec 2026). The references are first placed at 0.8 / 0.12 mm, as before, then each one is raised to 1.0 / 0.15 mm
in place or at the nearest other free spot; one that fits nowhere keeps 0.8 / 0.12 mm, so the larger size hides no
label. The connectors are placed first, at 1.0 mm. Footprint outlines are widened to 0.15 mm where that keeps them off
the pads. board_marks() adds the phase letters at the wire holes, the signals at J1 / J2 and the pin-1 marks at J3 / J4
before any reference is placed.
"""
import pcbnew

MASK = 0.15       # silk to exposed copper (pad + mask expansion)
SILK = 0.12       # silk to footprint silk graphics
TEXT = 0.45       # reference to reference: closer than this, two labels read as one word ("C106C107")
EDGE = 0.3        # silk to board edge
SIZE, STROKE = 0.8, 0.12      # fallback reference text height and stroke
JLC_SIZE, JLC_STROKE = 1.0, 0.15    # JLCPCB's minimum text height and line width
GAPS = (0.0, 0.3, 0.6, 1.0)   # further out, a label reads as belonging to a neighbour
BIG = 3.0         # parts at least this size both ways (ICs, FETs) may carry their label on the body
FIRST = ("J1", "J2", "J3", "J4", "J5", "J6")     # placed before every other reference, at JLC_SIZE
FIXED = {"J5": (164.0, 120.2, 90)}   # between Q6's drain pad and J5's pads: no spot is clear of Q6's courtyard
# phase letters: wire hole, letter centre from the hole centre (mm, top view); net PHA = J10, PHB = J11, PHC = J12
PHASES = (("A", "J10", -2.5, -0.2), ("B", "J11", -2.5, 0.4), ("C", "J12", 2.5, -0.2))
# pin-1 triangles: tip position and pointing direction. Only J3 / J4 (PicoBlade), whose pad 1 is Molex circuit 1 (drawing
# SD-53048-001: at the left seen into the mating face, board below). J1 / J2 have none: their pad 1 (CANH) is Molex
# circuit 3, and crimping by number would put 60 V on CAN. J5 is two wire pads for an NTC, without polarity.
PIN1 = {"J3": (153.95, 79.0, "W"), "J4": (170.5, 103.4, "N")}
# what each J1 / J2 position carries (docs/mechanical.md): text, offset from pad 1, sides. Rows from pad 1 down: CAN, GND
# (-), VBUS (+); column H (CAN H) is the edge row, L (CAN L) the inner one. On top the housing covers the row labels
# once it is fitted, so H, L and one + sit outside it.
POWER = (("CAN", -2.65, 0.0, "FB"), ("-", -1.75, 3.0, "FB"), ("+", -1.75, 6.0, "FB"), ("H", 0.0, -1.75, "FB"),
         ("L", 3.0, -1.75, "FB"), ("+", 3.0, 7.75, "F"))


def board_marks(b):
    """Phase letters, J1 / J2 signals, pin-1 triangles (both sides) and K1's pin-1 dot (0.12 -> 0.4 mm across). Returns
    the items."""
    out = []

    def text(what, s, x, y, h, w, layer):
        t = pcbnew.PCB_TEXT(b)
        t.SetText(s)
        t.SetLayer(layer)
        t.SetTextSize(pcbnew.VECTOR2I(_mm(h), _mm(h)))
        t.SetTextThickness(_mm(w))
        t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_CENTER)
        t.SetVertJustify(pcbnew.GR_TEXT_V_ALIGN_CENTER)
        t.SetMirrored(layer == pcbnew.B_SilkS)
        t.SetPosition(pcbnew.VECTOR2I(x, y))
        b.Add(t)
        out.append((what, t))
    for layer in (pcbnew.F_SilkS, pcbnew.B_SilkS):
        for ref, (x, y, way) in PIN1.items():
            h, w = 0.6, 0.35
            dx, dy = {"N": (0, -1), "S": (0, 1), "W": (-1, 0), "E": (1, 0)}[way]
            pts = [(x, y), (x - dx * h + dy * w, y - dy * h + dx * w), (x - dx * h - dy * w, y - dy * h - dx * w)]
            s = pcbnew.PCB_SHAPE(b, pcbnew.SHAPE_T_POLY)
            v = pcbnew.VECTOR_VECTOR2I()
            for px, py in pts:
                v.append(pcbnew.VECTOR2I(_mm(px), _mm(py)))
            s.SetPolyPoints(v)
            s.SetFilled(True)
            s.SetWidth(0)
            s.SetLayer(layer)
            b.Add(s)
            out.append((f"pin 1 {ref}", s))
        for letter, ref, dx, dy in PHASES:
            c = b.FindFootprintByReference(ref).GetPosition()
            text(f"phase {letter}", letter, c.x + _mm(dx), c.y + _mm(dy), 1.5, 0.25, layer)
        for ref in ("J1", "J2"):
            c = next(p for p in b.FindFootprintByReference(ref).Pads() if p.GetNumber() == "1").GetPosition()
            for s, dx, dy, on in POWER:
                if b.GetLayerName(layer)[0] in on:
                    text(f"{ref} {s}", s, c.x + _mm(dx), c.y + _mm(dy), JLC_SIZE, JLC_STROKE, layer)
    for g in b.FindFootprintByReference("K1").GraphicalItems():
        if g.GetClass() != "PCB_FIELD" and g.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS) \
                and g.GetShape() == pcbnew.SHAPE_T_CIRCLE:
            g.SetRadius(_mm(0.125))
            g.SetWidth(_mm(0.15))
            g.SetFilled(True)
    return out


def _mm(v):
    return pcbnew.FromMM(v)


def place_refs(b):
    outline = pcbnew.SHAPE_POLY_SET()
    b.GetBoardPolygonOutlines(outline, False)
    fps = sorted(b.GetFootprints(), key=lambda f: f.GetReference())
    sides = {pcbnew.F_SilkS: pcbnew.F_Cu, pcbnew.B_SilkS: pcbnew.B_Cu}

    # footprint silk within EDGE of the board edge (e.g. an inductor outline at the rim)
    edges = [outline.COutline(i) for i in range(outline.OutlineCount())]
    edges += [outline.CHole(i, j) for i in range(outline.OutlineCount()) for j in range(outline.HoleCount(i))]
    edge_segs = [e.CSegment(k) for e in edges for k in range(e.SegmentCount())]

    def in_board(item, layer):
        # corners inside the outline AND no stroke within EDGE of any edge segment (a notch can cut between corners)
        bb = item.GetBoundingBox()
        if not all(outline.Contains(pcbnew.VECTOR2I(x, y))
                   for x in (bb.GetLeft(), bb.GetRight()) for y in (bb.GetTop(), bb.GetBottom())):
            return False
        shape = item.GetEffectiveTextShape()
        return not any(shape.Collide(s, _mm(EDGE)) for s in edge_segs)
    dropped = []
    for f in fps:
        for g in list(f.GraphicalItems()):
            if g.GetClass() != "PCB_FIELD" and g.GetLayer() in sides and \
                    any(g.GetEffectiveShape(g.GetLayer()).Collide(s, _mm(EDGE)) for s in edge_segs):
                f.Remove(g)
                dropped.append(f.GetReference())

    marks = board_marks(b)
    pads, graphics, courts = {}, {}, {}
    thin = wide = 0
    for silk, cu in sides.items():
        pads[silk] = [(p.GetBoundingBox(), p.GetEffectiveShape(cu)) for f in fps for p in f.Pads()
                      if p.IsOnLayer(cu) or p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH]
        # footprint outlines to JLC's 0.15 mm line where the wider stroke still clears every pad
        for f in fps:
            for g in f.GraphicalItems():
                if g.GetLayer() != silk or g.GetClass() == "PCB_FIELD" or not 0 < g.GetWidth() < _mm(JLC_STROKE):
                    continue
                w0 = g.GetWidth()
                g.SetWidth(_mm(JLC_STROKE))
                sh, bb = g.GetEffectiveShape(silk), g.GetBoundingBox()
                bb = pcbnew.BOX2I(bb.GetPosition(), bb.GetSize())
                bb.Inflate(_mm(MASK))
                other = [o.GetEffectiveShape(silk) for f2 in fps if f2 is not f for o in f2.GraphicalItems()
                         if o.GetLayer() == silk and o.GetClass() != "PCB_FIELD" and bb.Intersects(o.GetBoundingBox())]
                if any(bb.Intersects(pb) and sh.Collide(ps, _mm(MASK)) for pb, ps in pads[silk]) \
                        or any(sh.Collide(o, 0) for o in other):
                    g.SetWidth(w0)
                    thin += 1
                else:
                    wide += 1
        graphics[silk] = [(g.GetBoundingBox(), g.GetEffectiveShape(silk)) for f in fps for g in f.GraphicalItems()
                          if g.GetLayer() == silk and g.GetClass() != "PCB_FIELD"]
        for what, m in marks:
            if m.GetLayer() != silk:
                continue
            sh = m.GetEffectiveTextShape() if m.GetClass() == "PCB_TEXT" else m.GetEffectiveShape(silk)
            bb = m.GetBoundingBox()
            hit = [i for i, (gb, gs) in enumerate(graphics[silk]) if gb.Intersects(bb) and sh.Collide(gs, _mm(SILK))]
            if any(sh.Collide(ps, _mm(MASK)) for pb, ps in pads[silk]) or hit \
                    or any(sh.Collide(s, _mm(EDGE)) for s in edge_segs):
                raise ValueError(f"silk mark '{what}' on {b.GetLayerName(silk)} hits a pad, silk or the board edge")
            graphics[silk].append((bb, sh))
        crt = pcbnew.F_CrtYd if silk == pcbnew.F_SilkS else pcbnew.B_CrtYd
        courts[silk] = []
        for f in fps:
            cy = f.GetCourtyard(crt)
            if not cy.IsEmpty():
                courts[silk].append((f, cy))     # the polygon: MECH1's courtyard box spans the whole board
    # the phase letters and J1 / J2 signals count as text, so a reference keeps TEXT from them
    texts = {s: [["", m.GetBoundingBox(), m.GetEffectiveTextShape()] for _, m in marks
                 if m.GetLayer() == s and m.GetClass() == "PCB_TEXT"] for s in sides}

    def hits(shape, bb, items, clr):
        bb = pcbnew.BOX2I(bb.GetPosition(), bb.GetSize())
        bb.Inflate(clr)
        return any(bb.Intersects(ob) and shape.Collide(os, clr) for ob, os in items)

    def free(f, t, layer, avoid_bodies):
        if not in_board(t, layer):
            return False
        shape, bb = t.GetEffectiveTextShape(), t.GetBoundingBox()
        if hits(shape, bb, pads[layer], _mm(MASK)) or hits(shape, bb, graphics[layer], _mm(SILK)) \
                or hits(shape, bb, [x[1:] for x in texts[layer]], _mm(TEXT)):
            return False
        if avoid_bodies and any(o.GetReference() != f.GetReference() and bb.Intersects(c.BBox())
                                and c.Collide(shape, 0) for o, c in courts[layer]):
            return False
        return True

    def size(t, h, w):
        t.SetTextSize(pcbnew.VECTOR2I(_mm(h), _mm(h)))
        t.SetTextThickness(_mm(w))

    def place(f, t, layer):
        """Leave t where it is if that is free, else move it to the first free spot. None: stays, True: moved,
        False: no spot (position and angle put back)."""
        if f.GetReference() in FIXED:
            x, y, a = FIXED[f.GetReference()]
            t.SetPosition(pcbnew.VECTOR2I(_mm(x), _mm(y)))
            t.SetTextAngleDegrees(a)
            if free(f, t, layer, avoid_bodies=False):
                return True
        if not free(f, t, layer, avoid_bodies=True):   # a label on another part's body is hidden by it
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
                    # sides only: a label at a corner reads as belonging to the diagonal neighbour
                    for dx, dy in ((0, -oy), (0, oy), (-ox, 0), (ox, 0)):
                        t.SetPosition(pcbnew.VECTOR2I(int(cx + dx), int(cyc + dy)))
                        if free(f, t, layer, avoid_bodies=True):
                            found = True
                            break
                    if found:
                        break
                if found:
                    break
            if not found and min(cb.GetWidth(), cb.GetHeight()) >= _mm(BIG):
                # last resort for ICs: inside the part's own outline (as IC labels usually are)
                for ang in (0, 90):
                    t.SetTextAngleDegrees(ang)
                    t.SetPosition(pcbnew.VECTOR2I(int(cx), int(cyc)))
                    if free(f, t, layer, avoid_bodies=True):
                        found = True
                        break
            if not found:
                t.SetPosition(pos0)
                t.SetTextAngleDegrees(ang0)
            return found
        return None

    moved, hidden, shown, small = [], [], [], []
    for f in sorted(fps, key=lambda f: f.GetReference() not in FIRST):      # stable: by reference within each group
        t = f.Reference()
        ref = f.GetReference()
        if ref.startswith(("FID", "MECH")) or t.GetLayer() not in sides:
            continue
        t.SetVisible(True)   # every part gets a label where one fits (rev B's base hid about half of them)
        layer = t.GetLayer()
        t.SetTextAngleDegrees(0)      # horizontal unless no horizontal spot is free
        size(t, *((JLC_SIZE, JLC_STROKE) if ref in FIRST else (SIZE, STROKE)))
        r = place(f, t, layer)
        if r is False and ref in FIRST:
            size(t, SIZE, STROKE)
            r = place(f, t, layer)
        if r is False:
            t.SetVisible(False)
            hidden.append(ref)
            continue
        if r:
            moved.append(ref)
        texts[layer].append([ref, t.GetBoundingBox(), t.GetEffectiveTextShape()])
        shown.append((f, t, layer))
    # second pass: raise to JLC's size
    for f, t, layer in shown:
        if t.GetTextHeight() >= _mm(JLC_SIZE):
            continue
        ref = f.GetReference()
        i = next(k for k, x in enumerate(texts[layer]) if x[0] == ref)
        old = texts[layer].pop(i)
        pos0, ang0 = t.GetPosition(), t.GetTextAngleDegrees()
        size(t, JLC_SIZE, JLC_STROKE)
        if place(f, t, layer) is False:
            size(t, SIZE, STROKE)
            t.SetPosition(pos0)
            t.SetTextAngleDegrees(ang0)
            texts[layer].append(old)
            small.append(ref)
        else:
            texts[layer].append([ref, t.GetBoundingBox(), t.GetEffectiveTextShape()])
    # the raised labels moved out of some spots: try the hidden ones once more
    for ref in list(hidden):
        f = b.FindFootprintByReference(ref)
        t = f.Reference()
        t.SetVisible(True)
        t.SetTextAngleDegrees(0)
        for h, w in ((JLC_SIZE, JLC_STROKE), (SIZE, STROKE)):
            size(t, h, w)
            if place(f, t, t.GetLayer()) is not False:
                hidden.remove(ref)
                if h < JLC_SIZE:
                    small.append(ref)
                texts[t.GetLayer()].append([ref, t.GetBoundingBox(), t.GetEffectiveTextShape()])
                break
        else:
            t.SetVisible(False)
    n = sum(bool(x[0]) for v in texts.values() for x in v)
    print(f"silk: {n} references shown, {n - len(small)} at {JLC_SIZE} / {JLC_STROKE} mm, {len(small)} at {SIZE} / "
          f"{STROKE} mm {sorted(small)}; {wide} footprint outlines widened to {JLC_STROKE} mm, {thin} left (pads)")
    print(f"silk: dropped edge silk on {sorted(set(dropped))}; moved {len(moved)} references {moved}; "
          f"hid {len(hidden)} {hidden}")
    return moved, hidden
