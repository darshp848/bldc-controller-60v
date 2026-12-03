"""Dump the power-stage copper of the routed board to JSON for sim/loop_revc.py (KiCad python).

  <KiCad python> sim/revc_extract.py hardware/better-md80.kicad_pcb sim/out/revc_copper.json

Writes, inside the power-stage window, for the nets VBUS, PHA/PHB/PHC, LSA/LSC, GND:
zone fills, tracks and pads as polygons per copper layer, every via, and every two-pad
part whose pads sit on two of these nets (DC-link and commutation capacitors, shunts).
The board must have saved zone fills (tools/check.sh runs DRC with --refill-zones --save-board).
"""
import json
import sys

import pcbnew

WIN = (127.0, 88.5, 172.0, 125.0)           # x0, y0, x1, y1 in mm: DRV8353 / VGLS cap down to the phase pads
NETS = {"VBUS", "PHA", "PHB", "PHC", "LSA", "LSC", "GND"}
GATE = {"GLA", "GLA_G", "GLB", "GLB_G", "GLC", "GLC_G", "VGLS"}   # low-side turn-on gate loop, as centrelines
mm = pcbnew.ToMM


def base(n):
    return n.rsplit("/", 1)[-1]


def polys(sps):
    out = []
    for i in range(sps.OutlineCount()):
        ol = sps.Outline(i)
        pts = [(mm(ol.CPoint(k).x), mm(ol.CPoint(k).y)) for k in range(ol.PointCount())]
        holes = []
        for h in range(sps.HoleCount(i)):
            hl = sps.Hole(i, h)
            holes.append([(mm(hl.CPoint(k).x), mm(hl.CPoint(k).y)) for k in range(hl.PointCount())])
        out.append({"shell": pts, "holes": holes})
    return out


def inwin(x, y, pad=1.0):
    return WIN[0] - pad <= x <= WIN[2] + pad and WIN[1] - pad <= y <= WIN[3] + pad


b = pcbnew.LoadBoard(sys.argv[1])
cu = [l for l in b.GetEnabledLayers().CuStack()]
names = {l: b.GetLayerName(l) for l in cu}
data = {"window": WIN, "layers": [names[l] for l in cu], "copper": [], "vias": [], "parts": []}

for z in b.Zones():
    if z.GetIsRuleArea():
        continue
    net = base(z.GetNetname())
    if net not in NETS:
        continue
    for l in cu:
        if z.IsOnLayer(l) and z.HasFilledPolysForLayer(l):
            for p in polys(z.GetFilledPolysList(l)):
                data["copper"].append({"net": net, "layer": names[l], "src": "zone", **p})

for t in b.GetTracks():
    net = base(t.GetNetname())
    if net not in NETS:
        continue
    if t.GetClass() == "PCB_VIA":
        x, y = mm(t.GetPosition().x), mm(t.GetPosition().y)
        if inwin(x, y):
            top, bot = t.TopLayer(), t.BottomLayer()
            data["vias"].append({"net": net, "x": x, "y": y, "d": mm(t.GetWidth(pcbnew.F_Cu)),
                                 "drill": mm(t.GetDrillValue()), "from": names[top], "to": names[bot]})
        continue
    s, e = t.GetStart(), t.GetEnd()
    if not (inwin(mm(s.x), mm(s.y)) or inwin(mm(e.x), mm(e.y))):
        continue
    sps = pcbnew.SHAPE_POLY_SET()
    t.TransformShapeToPolygon(sps, t.GetLayer(), 0, pcbnew.FromMM(0.005), pcbnew.ERROR_INSIDE)
    for p in polys(sps):
        data["copper"].append({"net": net, "layer": names[t.GetLayer()], "src": "track", **p})

for f in b.GetFootprints():
    pads = [p for p in f.Pads() if p.GetNumber()]
    for p in pads:
        net = base(p.GetNetname())
        x, y = mm(p.GetPosition().x), mm(p.GetPosition().y)
        if net not in NETS or not inwin(x, y):
            continue
        for l in cu:
            if p.IsOnLayer(l):
                sps = pcbnew.SHAPE_POLY_SET()
                p.TransformShapeToPolygon(sps, l, 0, pcbnew.FromMM(0.005), pcbnew.ERROR_INSIDE)
                for q in polys(sps):
                    data["copper"].append({"net": net, "layer": names[l], "src": "pad " + f.GetReference(), **q})
    nets = {base(p.GetNetname()) for p in pads}
    if len(pads) >= 2 and len(nets) == 2 and nets <= NETS:
        x, y = mm(f.GetPosition().x), mm(f.GetPosition().y)
        if inwin(x, y):
            data["parts"].append({"ref": f.GetReference(), "value": f.GetValue(), "fp": f.GetFPIDAsString(),
                                  "side": "B" if f.IsFlipped() else "F",
                                  "pads": [{"num": p.GetNumber(), "net": base(p.GetNetname()),
                                            "x": mm(p.GetPosition().x), "y": mm(p.GetPosition().y),
                                            "w": mm(p.GetSize(pcbnew.F_Cu).x), "h": mm(p.GetSize(pcbnew.F_Cu).y)}
                                           for p in pads]})

data["gate_tracks"], data["gate_vias"] = [], []
for t in b.GetTracks():
    net = base(t.GetNetname())
    if net not in GATE:
        continue
    if t.GetClass() == "PCB_VIA":
        data["gate_vias"].append({"net": net, "x": mm(t.GetPosition().x), "y": mm(t.GetPosition().y),
                                  "drill": mm(t.GetDrillValue()), "from": names[t.TopLayer()],
                                  "to": names[t.BottomLayer()]})
    else:
        data["gate_tracks"].append({"net": net, "layer": names[t.GetLayer()], "w": mm(t.GetWidth()),
                                    "x1": mm(t.GetStart().x), "y1": mm(t.GetStart().y),
                                    "x2": mm(t.GetEnd().x), "y2": mm(t.GetEnd().y)})
print("gate tracks", len(data["gate_tracks"]), "gate vias", len(data["gate_vias"]))

data["named"] = {}
for ref in ("Q1", "Q2", "Q3", "Q4", "Q5", "Q6", "RS1", "RS3", "U4", "C45", "R21", "R23", "R25"):
    f = b.FindFootprintByReference(ref)
    data["named"][ref] = [{"num": p.GetNumber(), "net": base(p.GetNetname()), "x": mm(p.GetPosition().x),
                           "y": mm(p.GetPosition().y)} for p in f.Pads() if p.GetNumber()]

json.dump(data, open(sys.argv[2], "w"), indent=0)
print("layers", data["layers"])
print("copper polygons", len(data["copper"]), "vias", len(data["vias"]), "two-net parts", len(data["parts"]))
for n in sorted(NETS):
    print(" ", n, "polys per layer:",
          {l: sum(1 for c in data["copper"] if c["net"] == n and c["layer"] == l) for l in data["layers"]},
          "vias", sum(1 for v in data["vias"] if v["net"] == n))
print("parts:", " ".join(p["ref"] for p in data["parts"]))
