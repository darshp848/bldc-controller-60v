"""Board builder for rev C: vibe-pcb's kipcb.Pcb, but starting from a parts-only base board instead of an empty one.

The base (hardware/base/revB_parts.kicad_pcb, made by tools/strip_board.py) keeps rev B's outline, MD80-fixed
footprints, stack-up and design settings. On load every pad net is set from the netlist (a pad the netlist does not
list gets no net), and every footprint's value, fields and DNP flag are copied from the netlist, so the board and the
schematic agree (DRC schematic parity). Placement changes, tracks, vias and zones are then written by hand in
tools/make_pcb.py with kipcb's trk / via / zone, so every endpoint is checked against its pad's net.
"""
import os
import re
import sys

import pcbnew

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from localpaths import VIBE_PCB_SCRIPTS  # noqa: E402
sys.path.insert(0, VIBE_PCB_SCRIPTS)
import kipcb  # noqa: E402
from kipcb_net import read_net  # noqa: E402

MM = pcbnew.FromMM
kipcb.LAYER.update({"In1.Cu": pcbnew.In1_Cu, "In2.Cu": pcbnew.In2_Cu, "In3.Cu": pcbnew.In3_Cu,
                    "In4.Cu": pcbnew.In4_Cu, "B.Fab": pcbnew.B_Fab, "B.Courtyard": pcbnew.B_CrtYd})
CU = ["F.Cu", "In1.Cu", "In2.Cu", "In3.Cu", "In4.Cu", "B.Cu"]


def dnp_refs(netfile):
    """References whose netlist entry carries the 'dnp' property."""
    text = open(netfile, encoding="utf-8").read()
    out = set()
    for m in re.finditer(r'\(comp\s+\(ref "([^"]+)"\)(.*?)\(sheetpath', text, re.S):
        if re.search(r'\(property\s+\(name "dnp"\)', m.group(2)):
            out.add(m.group(1))
    return out


def descriptions(netfile):
    text = open(netfile, encoding="utf-8").read()
    return {m.group(1): m.group(2) for m in
            re.finditer(r'\(comp\s+\(ref "([^"]+)"\).*?\(description "([^"]*)"\)', text, re.S)}


class Board(kipcb.Pcb):
    def __init__(self, base, netfile, out):
        self.out = os.path.abspath(out)
        self.local_libs = []
        self.comps, self.pin_net = read_net(netfile)
        self.b = pcbnew.LoadBoard(base)
        self.nets = {}
        for name in sorted(set(self.pin_net.values())):
            ni = self.b.FindNet(name)
            if ni is None or ni.GetNetCode() <= 0:
                ni = pcbnew.NETINFO_ITEM(self.b, name)
                self.b.Add(ni)
            self.nets[name] = ni
        self.fp = {f.GetReference(): f for f in self.b.GetFootprints()}
        missing = set(self.comps) - set(self.fp)
        extra = set(self.fp) - set(self.comps)
        if missing or extra:
            raise ValueError(f"base board vs netlist: missing {sorted(missing)}, extra {sorted(extra)}")
        dnp = dnp_refs(netfile)
        desc = descriptions(netfile)
        changed = 0
        for ref, f in self.fp.items():
            c = self.comps[ref]
            if f.GetFPIDAsString() != c["footprint"]:
                raise ValueError(f"{ref}: base footprint {f.GetFPIDAsString()} != netlist {c['footprint']}")
            f.SetValue(c["value"])
            for k, v in c["fields"].items():
                if k in ("Footprint",):
                    continue
                if not f.HasField(k):
                    f.SetField(k, v)
                    f.GetField(k).SetVisible(False)
                else:
                    f.SetField(k, v)
            if ref in desc:
                f.SetLibDescription(desc[ref])
                if f.HasField("Description"):
                    f.SetField("Description", desc[ref])
            f.SetDNP(ref in dnp)
            f.SetExcludedFromBOM(False)
            for p in f.Pads():
                n = self.pin_net.get((ref, p.GetNumber()))
                want = self.nets[n] if n else None
                have = p.GetNetname()
                if (n or "") != have:
                    changed += 1
                if want is not None:
                    p.SetNet(want)
                else:
                    p.SetNetCode(0)
        print(f"base: {len(self.fp)} footprints, {len(self.nets)} nets, {changed} pad nets set from netlist, "
              f"DNP {sorted(dnp)}")
        self.unplaced = set()
        self.width_rules = []
        self.narrow = []
        self._snap = None

    # ---- placement -------------------------------------------------------------------------------------------
    def move(self, ref, x, y, rot=None, side=None):
        """Move a part. side 'F'/'B' flips it if needed (rotation is the board-view angle after the flip)."""
        f = self.fp[ref]
        if side is not None and (side == "B") != f.IsFlipped():
            f.Flip(f.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
        f.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y)))
        if rot is not None:
            f.SetOrientationDegrees(rot)
        return f

    # ---- copper helpers --------------------------------------------------------------------------------------
    # Pads that carry vias of their own net on purpose. vibe-pcb's kipcb (12 Dec 2026) refuses a via on any pad not
    # listed. These are the via-in-pad spots the committed board already had, each on the pad's own net, built with
    # filled and capped vias (board setup): the FET drain / source tab arrays (block 01), U1's and U4's exposed pads,
    # and in-pad vias of decoupling, snubber and small parts. A via on any other pad still fails.
    VIA_IN_PAD = frozenset((
        "Q1.5", "Q2.5", "Q3.3", "Q3.5", "Q4.5", "Q5.5", "Q6.5", "U1.9", "U4.41", "U5.36", "U6.8", "U8.4", "U8.7",
        "C1.2", "C3.1", "C3.2", "C8.2", "C10.2", "C48.2", "C50.2", "C60.1", "C61.1", "C77.1", "C77.2", "C78.2", "C105.2",
        "C27.2", "C109.1", "C110.1", "C111.1", "C116.2", "C119.2", "C120.2", "C121.2", "D1.2", "D60.2", "R3.1", "R13.1",
        "R30.1", "R31.1", "R32.1", "TH1.1"))

    def via(self, net, x, y, d=0.6, drill=0.3, neck=None, in_pad=None):
        return super().via(net, x, y, d, drill, neck, in_pad=self.VIA_IN_PAD if in_pad is None else in_pad)

    def drop(self, net, pad, dx, dy, w=0.3, layer=None, d=0.6, drill=0.3):
        """Short stub from a pad to a via at pad + (dx, dy): the usual way a pad reaches an inner plane."""
        ref, num = pad
        f = self.fp[ref]
        layer = layer or ("B.Cu" if f.IsFlipped() else "F.Cu")
        x, y = self.P(ref, num)
        x2, y2 = round(x + dx, 4), round(y + dy, 4)
        if dx or dy:
            self.trk(net, [pad, (x2, y2)], w, layer)
        self.via(net, x2, y2, d, drill)
        return (x2, y2)

    def no_pour(self, ref, pads):
        """Keep pours off these pads (their traces connect them): a small part with one pad solid in a pour and
        the other on a thin trace heats unevenly in reflow and can tombstone."""
        for p in self.fp[ref].Pads():
            if p.GetNumber() in pads:
                p.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_NONE)

    def solid(self, *refs, pads=None):
        """Connect these parts' pads to pours with solid copper (no thermal spokes): power parts."""
        for r in refs:
            for p in self.fp[r].Pads():
                if pads is None or p.GetNumber() in pads:
                    p.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)

    def zone(self, net, layer, pts, clearance=0.2, min_w=0.2, priority=0, thermal=True, spoke=0.4, gap=0.3,
             name=None):
        return super().zone(net, layer, pts, clearance, min_w, priority, thermal, spoke, gap, name)
