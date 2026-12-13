"""Hand-placed schematic layout engine for gen_sch.py.

A sheet layout (tools/sch_layout.py) places every part, draws the wires that make the circuit readable (decoupling
next to its pin, dividers, filters) and puts power symbols and labels where they read best. finish() then:

  * checks that every wired group of pins carries exactly one design.py net (a wire never shorts two nets),
  * adds a label or power symbol to every group that has none, so each net keeps the name design.py gives it,
  * adds junction dots at T-joints and where three or more ends meet,
  * flags no-connect pins.

Power rails (POWER_NETS) are drawn only with power symbols: ground points down, supplies point up. Every other
net is a global label, as before, so the netlist (and the routed board) keeps the same net names.
Coordinates are schematic millimetres, y down, on the 1.27 mm grid.
"""
import math

G = 1.27
POWER_NETS = ("GND", "VBUS", "+16V", "+5V", "+3V3", "+3V3A", "+5V_AUX")
SMALL_2PIN = ("Device:R_Small", "Device:C_Small", "Device:FerriteBead_Small", "Device:L",
              "Device:Thermistor_NTC")


def snap(v, g=G):
    return round(round(v / g) * g, 4)


def is_power(net):
    return net in POWER_NETS


class LayoutError(Exception):
    pass


class Layout:
    def __init__(self, sheet, flats, pins_of, paper="A3"):
        self.sheet = sheet
        self.parts = {p.ref: p for p in sheet["parts"]}
        self.flats = flats
        self._pins_of = pins_of
        self.paper = paper
        self.place_ = {}
        self.fields = {}
        self.wires = []      # (p1, p2, color)
        self.labels = []     # (net, x, y, angle)
        self.powers = []     # (net, x, y)
        self.texts = []      # (text, x, y, size, bold, color)
        self.boxes = []      # (x1, y1, x2, y2, fill rgb, title)
        self.warnings = []

    # ------------------------------------------------------------------ geometry
    def P(self, ref, x, y, rot=0, f=None):
        """Place a part. rot is the KiCad symbol angle (counter-clockwise). f: field mode, see _fields()."""
        if ref not in self.parts:
            raise LayoutError("%s is not on sheet %s" % (ref, self.sheet["file"]))
        if ref in self.place_:
            raise LayoutError("%s placed twice" % ref)
        self.place_[ref] = (snap(x), snap(y), rot % 360)
        if f:
            self.fields[ref] = f
        return self

    def _pin(self, ref, num):
        if ref not in self.place_:
            raise LayoutError("%s used before it is placed" % ref)
        x, y, rot = self.place_[ref]
        for p in self._pins_of(self.flats[self.parts[ref].lib_id]):
            if p["num"] == num:
                a = math.radians(rot)
                px = p["x"] * math.cos(a) - p["y"] * math.sin(a)
                py = p["x"] * math.sin(a) + p["y"] * math.cos(a)
                out = math.radians(p["rot"] + 180 + rot)
                return (round(x + px, 4), round(y - py, 4)), (round(math.cos(out)), -round(math.sin(out)))
        raise LayoutError("%s has no pin %s" % (ref, num))

    def at(self, spec):
        """'U1.2' -> pin end; (x, y) -> point; ('U1.2', dx, dy) -> offset from a pin end."""
        if isinstance(spec, str):
            ref, num = spec.split(".")
            return self._pin(ref, num)[0]
        if isinstance(spec, tuple) and len(spec) == 3 and isinstance(spec[0], str):
            (x, y) = self.at(spec[0])
            return (round(x + spec[1], 4), round(y + spec[2], 4))
        return (snap(spec[0]), snap(spec[1]))

    def out(self, rp):
        ref, num = rp.split(".")
        return self._pin(ref, num)[1]

    def net(self, rp):
        ref, num = rp.split(".")
        return self.parts[ref].pins[num]

    # ------------------------------------------------------------------ drawing
    def W(self, *specs, color=None, vfirst=False):
        """Wire through the points; a diagonal step becomes an L (horizontal first unless vfirst)."""
        pts = [self.at(s) for s in specs]
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            if x1 != x2 and y1 != y2:
                c = (x1, y2) if vfirst else (x2, y1)
                self.wires.append(((x1, y1), c, color))
                self.wires.append((c, (x2, y2), color))
            elif (x1, y1) != (x2, y2):
                self.wires.append(((x1, y1), (x2, y2), color))
        return pts[-1]

    def stub(self, rp, length=2.54, color=None):
        (x, y) = self.at(rp)
        dx, dy = self.out(rp)
        end = (round(x + dx * length, 4), round(y + dy * length, 4))
        self.wires.append(((x, y), end, color))
        return end

    def L(self, spec, net=None, angle=None, stub=0.0, color=None):
        """Global label. On a pin: net and direction default to the pin's; stub draws a wire out first."""
        if isinstance(spec, str):
            net = net or self.net(spec)
            dx, dy = self.out(spec)
            pt = self.stub(spec, stub, color) if stub else self.at(spec)
            if angle is None:
                angle = {(1, 0): 0, (-1, 0): 180, (0, -1): 90, (0, 1): 270}[(dx, dy)]
        else:
            pt = self.at(spec)
            angle = 0 if angle is None else angle
        if is_power(net):
            raise LayoutError("label on power net %s: use PWR" % net)
        self.labels.append((net, pt[0], pt[1], angle))
        return pt

    def PWR(self, spec, net=None, stub=0.0):
        """Power symbol (GND points down, supplies up). On a pin: net defaults to the pin's net."""
        if isinstance(spec, str):
            net = net or self.net(spec)
            pt = self.stub(spec, stub) if stub else self.at(spec)
        else:
            pt = self.at(spec)
        if not is_power(net):
            raise LayoutError("power symbol on signal net %s" % net)
        self.powers.append((net, pt[0], pt[1]))
        return pt

    def T(self, x, y, text, size=1.27, bold=False, color=None):
        self.texts.append((text, snap(x), snap(y), size, bold, color))

    def BOX(self, x1, y1, x2, y2, title, color=(230, 240, 255)):
        self.boxes.append((snap(x1), snap(y1), snap(x2), snap(y2), color, title))
        self.T(x1 + 1.27, y1 + 2.54, title, size=2.0, bold=True, color=tuple(int(c * 0.45) for c in color))

    # ------------------------------------------------------------------ helpers for common shapes
    def vcap(self, ref, x, y, f="right"):
        """Vertical two-pin part, pin 1 on top."""
        return self.P(ref, x, y, 0, f)

    def bank(self, refs, x, y, pitch=5.08, top=None, bottom=None, f="right"):
        """Vertical parts in a row; tops wired together and bottoms wired together.
        top / bottom: extra point to wire the end of each rail to (e.g. an IC pin), or None."""
        for i, r in enumerate(refs):
            self.vcap(r, x + i * pitch, y, f)
        for a, b in zip(refs, refs[1:]):
            self.W("%s.1" % a, "%s.1" % b)
            self.W("%s.2" % a, "%s.2" % b)
        if top is not None:
            self.W("%s.1" % refs[0], top)
        if bottom is not None:
            self.W("%s.2" % refs[0], bottom)

    def end(self, rp, side=-1, out=2.54, over=2.54, color=None):
        """Name a pin away from its part: wire out of the pin, step sideways (side -1 left, +1 right for a vertical
        pin; -1 up, +1 down for a horizontal pin), and finish with the label or power symbol of its net."""
        net = self.net(rp)
        (x, y), (dx, dy) = self.at(rp), self.out(rp)
        p1 = (round(x + dx * out, 4), round(y + dy * out, 4))
        if dx == 0:
            p2 = (round(p1[0] + side * over, 4), p1[1])
            ang = 0 if side > 0 else 180
        else:
            p2 = (p1[0], round(p1[1] + side * over, 4))
            ang = 270 if side > 0 else 90
        if is_power(net):
            self.W((x, y), p1, color=color)
            return self.PWR(p1, net=net)
        self.W((x, y), p1, p2, color=color)
        self.labels.append((net, p2[0], p2[1], ang))
        return p2

    def pin_labels(self, ref, stub=2.54, skip=(), color=None, colors=None):
        """Label every signal pin of a part on a short stub (power pins are left to finish())."""
        for p in self._pins_of(self.flats[self.parts[ref].lib_id]):
            rp = "%s.%s" % (ref, p["num"])
            net = self.net(rp)
            if p["num"] in skip or net is None or is_power(net):
                continue
            c = (colors or {}).get(net, color)
            self.L(rp, stub=stub, color=c)

    # ------------------------------------------------------------------ finishing
    def _pin_ends(self):
        ends = {}
        for ref, part in self.parts.items():
            if ref not in self.place_:
                raise LayoutError("%s is not placed on %s" % (ref, self.sheet["file"]))
            for p in self._pins_of(self.flats[part.lib_id]):
                pt, _ = self._pin(ref, p["num"])
                ends.setdefault(pt, []).append("%s.%s" % (ref, p["num"]))
        return ends

    @staticmethod
    def _on_seg(pt, a, b, interior=False):
        (x, y), (x1, y1), (x2, y2) = pt, a, b
        if x1 == x2 == x and min(y1, y2) <= y <= max(y1, y2):
            return not interior or (y != y1 and y != y2)
        if y1 == y2 == y and min(x1, x2) <= x <= max(x1, x2):
            return not interior or (x != x1 and x != x2)
        return False

    def _groups(self, ends):
        parent = {}

        def find(a):
            parent.setdefault(a, a)
            while parent[a] != a:
                parent[a] = parent[parent[a]]
                a = parent[a]
            return a

        def union(a, b):
            parent[find(a)] = find(b)

        pts = set(ends) | {w[0] for w in self.wires} | {w[1] for w in self.wires}
        pts |= {(l[1], l[2]) for l in self.labels} | {(p[1], p[2]) for p in self.powers}
        for a, b, _ in self.wires:
            union(a, b)
            for pt in pts:
                if self._on_seg(pt, a, b):
                    union(pt, a)
        return find, pts

    def finish(self):
        ends = self._pin_ends()
        # a pin end, label or power symbol on the middle of a wire: split the wire there so the joint is an end
        # point (unambiguous in KiCad); the short check below still refuses it if the nets differ
        cuts = set(ends) | {(l[1], l[2]) for l in self.labels} | {(p[1], p[2]) for p in self.powers}
        split = []
        for a, b, col in self.wires:
            inner = sorted((pt for pt in cuts if self._on_seg(pt, a, b, interior=True)),
                           key=lambda pt: abs(pt[0] - a[0]) + abs(pt[1] - a[1]))
            for pt in inner:
                split.append((a, pt, col))
                a = pt
            split.append((a, b, col))
        seen, self.wires = set(), []
        for a, b, col in split:
            key = (min(a, b), max(a, b))
            if key not in seen:
                seen.add(key)
                self.wires.append((a, b, col))
        find, pts = self._groups(ends)
        group_nets, group_pins, group_named = {}, {}, {}
        for pt, rps in ends.items():
            for rp in rps:
                n = self.net(rp)
                if n is None:
                    continue
                g = find(pt)
                group_nets.setdefault(g, set()).add(n)
                group_pins.setdefault(g, []).append(rp)
        for net, x, y, _ in self.labels:
            group_named.setdefault(find((x, y)), set()).add(net)
        for net, x, y in self.powers:
            group_named.setdefault(find((x, y)), set()).add(net)
        for g, nets in group_nets.items():
            names = group_named.get(g, set())
            if len(nets | names) > 1:
                raise LayoutError("short on %s: pins %s carry %s, names %s"
                                  % (self.sheet["file"], group_pins[g], sorted(nets), sorted(names)))
        for g, names in group_named.items():
            if g not in group_nets:
                self.warnings.append("label/power %s touches no pin" % sorted(names))
        # nets left without a name get one at their best pin
        for g, nets in group_nets.items():
            if g in group_named:
                continue
            net = next(iter(nets))
            rps = group_pins[g]
            if is_power(net):
                want = (0, 1) if net == "GND" else (0, -1)
                best = [rp for rp in rps if self.out(rp) == want]
                side = [rp for rp in rps if self.out(rp)[1] == 0]
                if best:
                    self.PWR(best[0])
                elif side:
                    self.PWR(side[0], stub=2.54)
                else:
                    self.warnings.append("%s on %s faces the wrong way" % (net, rps[0]))
                    self.PWR(rps[0], stub=2.54)
            else:
                side = [rp for rp in rps if self.out(rp)[1] == 0]
                if side:
                    self.L(side[0])
                else:
                    end = self.stub(rps[0], 2.54)
                    self.L(end, net=net, angle=0)
        # junctions
        ends_count = {}
        for a, b, _ in self.wires:
            for p in (a, b):
                ends_count[p] = ends_count.get(p, 0) + 1
        for pt in ends:
            ends_count[pt] = ends_count.get(pt, 0) + 1
        junctions = set()
        for pt, n in ends_count.items():
            if n >= 3:
                junctions.add(pt)
            elif any(self._on_seg(pt, a, b, interior=True) for a, b, _ in self.wires):
                junctions.add(pt)
        self.junctions = sorted(junctions)
        self.nc_pins = [(pt, rp) for pt, rps in ends.items() for rp in rps if self.net(rp) is None]
        return self

    # ------------------------------------------------------------------ fields
    def field_spots(self, ref):
        """(ref_xy, ref_justify, value_xy, value_justify) in schematic coords, or None for the library spots."""
        x, y, rot = self.place_[ref]
        part = self.parts[ref]
        mode = self.fields.get(ref)
        if part.lib_id in SMALL_2PIN or mode:
            vertical = rot in (0, 180)
            if mode is None:
                mode = "right" if vertical else "above"
            dx = 2.54 if part.lib_id != "Device:L" else 3.81
            if part.lib_id == "Device:Thermistor_NTC":
                dx = 3.81
            if mode == "right":
                return (x + dx, y - 0.635), "left", (x + dx, y + 1.905), "left"
            if mode == "left":
                return (x - dx, y - 0.635), "right", (x - dx, y + 1.905), "right"
            if mode == "above":
                return (x, y - 3.175), "center", (x, y - 1.651), "center"
            if mode == "below":
                return (x, y + 2.159), "center", (x, y + 3.683), "center"
            if mode == "above2":   # wide body (inductor, shunt) lying down
                return (x, y - 4.445), "center", (x, y - 2.921), "center"
            if mode == "below2":
                return (x, y + 3.429), "center", (x, y + 4.953), "center"
            if isinstance(mode, tuple):   # explicit (dx, dy) of the reference; value one line below
                return ((x + mode[0], y + mode[1]), mode[2] if len(mode) > 2 else "left",
                        (x + mode[0], y + mode[1] + 1.905), mode[2] if len(mode) > 2 else "left")
        return None
