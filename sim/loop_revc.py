"""Commutation-loop inductance of the rev C half-bridges from the routed copper (FastHenry2).

Input: sim/out/revc_copper.json from sim/revc_extract.py (zone fills, tracks, pads, vias of
VBUS / PHx / LSx / GND inside the power-stage window). Each copper layer of each net is
rasterised on a square grid; neighbouring cells become FastHenry segments (cell width,
copper thickness), vias become vertical segments, and the parts become straps:
  - MOSFET (SuperSO8): drain pad -> up to the clip height -> over the source pins -> down
  - shunt (WSK2512): pad 1 -> resistive element -> pad 4
  - capacitors: pad -> up to mid-body -> across -> down (body width)
The port is cut into the low-side MOSFET strap, above its source pins, so the extracted
L is the whole commutation loop: DC-link and commutation capacitors in parallel, VBUS
copper, high-side package, phase copper, low-side package, low-side copper (and shunt for
A and C), ground vias and planes back to the capacitors.

  python -X utf8 sim/loop_revc.py validate            raster vs solid strip vs formula
  python -X utf8 sim/loop_revc.py A [grid_mm]         phase A (B, C likewise), default grid 0.5
"""
import collections
import json
import math
import os
import sys
import time

import numpy as np
import shapely
from shapely.geometry import Polygon, box
from shapely.ops import unary_union

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")

# Copper centre heights (mm, F.Cu top = 0) and thicknesses, derived from tools/stackup.py (the stack-up written into
# the board: 70 um on all six layers, dielectrics 0.20 / 0.20 / 0.36 / 0.20 / 0.20 mm).
# NOTE (12 Dec 2026): the extractions in sim/out/revc_loop_*.txt were run with the earlier stack-up (35 um In1-In3,
# centres -0.2875 / -0.5225 / -1.0075 / -1.26 / -1.53 mm) on the rev C copper; they have not been rerun with this one.
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))
from stackup import COPPER_MM, DIELECTRIC  # noqa: E402

T, Z = {}, {}
_top = 0.0
for _n, (_cu, _t) in enumerate(COPPER_MM):
    T[_cu], Z[_cu] = _t, -(_top + _t / 2)
    _top += _t + (DIELECTRIC[_n][1] if _n < len(DIELECTRIC) else 0.0)
ORDER = ["F.Cu", "In1.Cu", "In2.Cu", "In3.Cu", "In4.Cu", "B.Cu"]
Z_CLIP = 0.6                      # SuperSO8 die / clip height above F.Cu (override: clip=0.35 on the command line)
for _a in sys.argv:
    if _a.startswith("clip="):
        Z_CLIP = float(_a[5:])
PHASE = {"A": ("Q1", "Q2", "RS1", "PHA", "LSA"),
         "B": ("Q3", "Q4", None, "PHB", None),
         "C": ("Q5", "Q6", "RS3", "PHC", "LSC")}
CAP_BODY = {"C_1206_3216Metric": (1.6, 1.6), "C_0603_1608Metric": (0.8, 0.8)}   # width, height (mm)
LOOP_WIN = (127.0, 101.5, 172.0, 125.0)      # power stage only, for the loop-only runs
# low-side turn-on gate loop: DRV8353 GLx pin, gate resistor, VGLS pin 40 and its capacitor C45
GATE = {"A": ("GLA", "GLA_G", "8", "R21"), "B": ("GLB", "GLB_G", "13", "R23"), "C": ("GLC", "GLC_G", "18", "R25")}


class Model:
    def __init__(self, title):
        self.title = title
        self.nodes = {}            # name -> (x, y, z)
        self.segs = []             # (a, b, w, h, nw, nh)
        self.extra = []

    def node(self, name, x, y, z):
        self.nodes.setdefault(name, (x, y, z))
        return name

    def seg(self, a, b, w, h, nw=1, nh=1):
        self.segs.append((a, b, w, h, nw, nh))

    def text(self, port, freqs=(1e7, 1e8)):
        out = ["* " + self.title, ".Units mm", ".Default sigma=5.8e4", ""]
        out += ["N%s x=%.4f y=%.4f z=%.4f" % (n, *p) for n, p in self.nodes.items()]
        out.append("")
        out += ["E%d N%s N%s w=%.4f h=%.4f nwinc=%d nhinc=%d" % (k, a, b, w, h, nw, nh)
                for k, (a, b, w, h, nw, nh) in enumerate(self.segs)]
        out += self.extra
        ports = port if isinstance(port[0], tuple) else (port,)
        out += [""] + [".external N%s N%s" % p for p in ports]
        out += [".freq fmin=%g fmax=%g ndec=1" % (freqs[0], freqs[-1]), ".end"]
        return "\n".join(out) + "\n"

    def prune(self, a):
        """Drop copper islands the port cannot reach (they carry no loop current)."""
        adj = collections.defaultdict(list)
        for s in self.segs:
            adj[s[0]].append(s[1])
            adj[s[1]].append(s[0])
        seen, todo = {a}, [a]
        while todo:
            n = todo.pop()
            for m in adj[n]:
                if m not in seen:
                    seen.add(m)
                    todo.append(m)
        self.segs = [s for s in self.segs if s[0] in seen]
        self.nodes = {n: p for n, p in self.nodes.items() if n in seen}

    def connected(self, a, b):
        adj = collections.defaultdict(list)
        for s in self.segs:
            adj[s[0]].append(s[1])
            adj[s[1]].append(s[0])
        seen, todo = {a}, [a]
        while todo:
            n = todo.pop()
            for m in adj[n]:
                if m not in seen:
                    seen.add(m)
                    todo.append(m)
        return b in seen, len(seen)


def run_fasthenry(path, matrix=False):
    import win32com.client
    fh = win32com.client.Dispatch("FastHenry2.Document")
    t0 = time.time()
    ok = fh.Run('"%s"' % path)
    while fh.IsRunning:
        time.sleep(0.5)
    f = list(fh.GetFrequencies)
    Lm = [np.array(row) for row in fh.GetInductance]
    Rm = [np.array(row) for row in fh.GetResistance]
    fh.Quit
    if matrix:
        return ok, f, Lm, Rm, time.time() - t0
    return ok, f, [x[0][0] for x in Lm], [x[0][0] for x in Rm], time.time() - t0


class Raster:
    """Rasterised copper of one net on one layer."""

    def __init__(self, m, geom, layer, net, g, x0, y0):
        self.layer, self.net, self.g = layer, net, g
        minx, miny, maxx, maxy = geom.bounds
        i0, i1 = int(math.floor((minx - x0) / g)), int(math.ceil((maxx - x0) / g))
        j0, j1 = int(math.floor((miny - y0) / g)), int(math.ceil((maxy - y0) / g))
        ii, jj = np.meshgrid(np.arange(i0, i1 + 1), np.arange(j0, j1 + 1), indexing="ij")
        xs, ys = x0 + ii * g, y0 + jj * g
        inside = shapely.contains_xy(geom, xs, ys)
        self.cells = set(zip(ii[inside].tolist(), jj[inside].tolist()))
        self.x0, self.y0, self.m = x0, y0, m
        z, t = Z[layer], T[layer]
        for (i, j) in self.cells:
            m.node(self.name(i, j), x0 + i * g, y0 + j * g, z)
        for (i, j) in self.cells:
            for (di, dj) in ((1, 0), (0, 1)):
                if (i + di, j + dj) in self.cells:
                    m.seg(self.name(i, j), self.name(i + di, j + dj), g, t)

    def name(self, i, j):
        return "%s_%s_%d_%d" % (self.layer[:3].replace(".", ""), self.net, i, j)

    def nearest(self, x, y, reach=2):
        ic, jc = round((x - self.x0) / self.g), round((y - self.y0) / self.g)
        best = None
        for di in range(-reach, reach + 1):
            for dj in range(-reach, reach + 1):
                c = (ic + di, jc + dj)
                if c in self.cells:
                    d = (self.x0 + c[0] * self.g - x) ** 2 + (self.y0 + c[1] * self.g - y) ** 2
                    if best is None or d < best[0]:
                        best = (d, c)
        return None if best is None else self.name(*best[1])


TRIM_X = {"A": (127.0, 153.0), "B": (137.0, 163.0), "C": (147.0, 172.0)}
TRIM = "trim" in sys.argv
SFX = ("_trim" if TRIM else "") + ("_clip%.2f" % Z_CLIP if Z_CLIP != 0.6 else "")


def build_phase(ph, g, gate=False, trim=False):
    """trim: keep only this phase's strip of the board (TRIM_X) and drop the In2 / In3 ground fill, which
    sits under the solid In1 plane and carries little loop current; checked against the full model."""
    d = json.load(open(os.path.join(OUT, "revc_copper.json")))
    qh, ql, rs, phn, lsn = PHASE[ph]
    nets = {"VBUS", "GND", phn} | ({lsn} if lsn else set())
    x0, y0, x1, y1 = d["window"] if gate else LOOP_WIN
    if trim:
        x0, x1 = TRIM_X[ph]
        if gate:                       # the gate loop needs U4 and its VGLS capacitor C45 (x 140-148)
            x0, x1 = min(x0, 139.5), max(x1, 148.5)
    win = box(x0, y0, x1, y1)
    m = Model("rev C phase %s commutation loop, grid %.2f mm" % (ph, g))
    geoms = collections.defaultdict(list)
    for c in d["copper"]:
        if trim and c["net"] == "GND" and c["layer"] in ("In2.Cu", "In3.Cu"):
            continue
        if c["net"] in nets and len(c["shell"]) >= 3:
            p = Polygon(c["shell"], [h for h in c["holes"] if len(h) >= 3]).buffer(0)
            geoms[(c["layer"], c["net"])].append(p)
    ras = {}
    for (layer, net), ps in geoms.items():
        u = unary_union(ps).intersection(win)
        if not u.is_empty:
            ras[(layer, net)] = Raster(m, u, layer, net, g, x0, y0)
    n_via = 0
    for v in d["vias"]:
        if v["net"] not in nets:
            continue
        span = ORDER[ORDER.index(v["from"]):ORDER.index(v["to"]) + 1]
        hits = [ras[(l, v["net"])].nearest(v["x"], v["y"]) for l in span if (l, v["net"]) in ras]
        hits = [h for h in hits if h]
        for a, b in zip(hits, hits[1:]):
            if a != b:
                s = 0.9 * v["drill"]
                m.seg(a, b, s, s)
        n_via += len(hits) > 1

    def pad_node(ref, nums, layer="F.Cu"):
        pads = [p for p in d["named"][ref] if p["num"] in nums]
        x = sum(p["x"] for p in pads) / len(pads)
        y = sum(p["y"] for p in pads) / len(pads)
        net = pads[0]["net"]
        n = ras[(layer, net)].nearest(x, y, reach=4)
        if n is None:
            raise SystemExit("no %s copper under %s pads %s" % (net, ref, nums))
        return n, x, y

    def fet(ref, port=False):
        dn, dx, dy = pad_node(ref, {"5"})
        sn, sx, sy = pad_node(ref, {"1", "2", "3"})
        a = m.node(ref + "_du", dx, dy, Z_CLIP)
        b = m.node(ref + "_su", sx, sy, Z_CLIP)
        m.seg(dn, a, 4.0, 0.2)
        m.seg(a, b, 4.0, 0.2)
        if port:
            c = m.node(ref + "_su2", sx, sy, Z_CLIP - 0.05)
            m.seg(c, sn, 3.0, 0.2)
            return (b, c)
        m.seg(b, sn, 3.0, 0.2)
        return None

    fet(qh)
    port = fet(ql, port=True)
    if rs:
        n1, x1_, y1_ = pad_node(rs, {"1"})
        n4, x4, y4 = pad_node(rs, {"4"})
        a = m.node(rs + "_e1", x1_, y1_, 0.3)
        b = m.node(rs + "_e4", x4, y4, 0.3)
        m.seg(n1, a, 2.0, 0.6)
        m.seg(a, b, 3.0, 0.6)
        m.seg(b, n4, 2.0, 0.6)
    n_cap = 0
    for p in d["parts"]:
        fp = p["fp"].split(":")[-1]
        if fp not in CAP_BODY or {q["net"] for q in p["pads"]} != {"VBUS", "GND"}:
            continue
        layer = "F.Cu" if p["side"] == "F" else "B.Cu"
        w, h = CAP_BODY[fp]
        zc = (h / 2) if p["side"] == "F" else (Z["B.Cu"] - T["B.Cu"] / 2 - h / 2)
        ends = []
        for q in p["pads"]:
            r = ras.get((layer, q["net"]))
            n = r.nearest(q["x"], q["y"], reach=3) if r else None
            ends.append((n, q))
        if any(n is None for n, _ in ends):
            print("  skip", p["ref"], "(pad not on rasterised copper)")
            continue
        tops = [m.node("%s_%s" % (p["ref"], q["num"]), q["x"], q["y"], zc) for _, q in ends]
        for (n, _), t_ in zip(ends, tops):
            m.seg(n, t_, w, 0.3)
        m.seg(tops[0], tops[1], w, 0.3)
        n_cap += 1
    if not gate:
        return m, port, n_via, n_cap
    port2 = add_gate_loop(m, d, ph, ql, ras, port)
    return m, (port, port2), n_via, n_cap


def add_gate_loop(m, d, ph, ql, ras, port):
    """Turn-on gate loop as track centrelines: C45 (VGLS) -> U4 pin 40 ... port 2 ... U4 GLx pin -> GLx
    trace -> gate resistor -> GLx_G -> MOSFET gate, joined at the die to the low-side source strap below
    port 1, so the source pins, low-side copper, shunt and ground it shares with the commutation loop
    give the mutual inductance (the common-source inductance seen by the gate)."""
    gl, glg, pin, rg = GATE[ph]
    want = {gl, glg, "VGLS"}
    ends = {}

    def tnode(net, layer, x, y):
        key = (net, layer, round(x, 3), round(y, 3))
        if key not in ends:
            ends[key] = m.node("G%s_%s_%d" % (net, layer[:3].replace(".", ""), len(ends)), x, y, Z[layer])
        return ends[key]

    for t in d["gate_tracks"]:
        if t["net"] not in want:
            continue
        a = tnode(t["net"], t["layer"], t["x1"], t["y1"])
        b = tnode(t["net"], t["layer"], t["x2"], t["y2"])
        if a != b:
            m.seg(a, b, t["w"], T[t["layer"]])
    for v in d["gate_vias"]:
        if v["net"] not in want:
            continue
        span = ORDER[ORDER.index(v["from"]):ORDER.index(v["to"]) + 1]
        hits = [n for (net, layer, x, y), n in ends.items()
                if net == v["net"] and layer in span and abs(x - v["x"]) < 0.02 and abs(y - v["y"]) < 0.02]
        hits.sort(key=lambda n: -m.nodes[n][2])
        for a, b in zip(hits, hits[1:]):
            m.seg(a, b, 0.9 * v["drill"], 0.9 * v["drill"])

    def near(net, x, y, layer=None):
        c = [(abs(k[2] - x) + abs(k[3] - y), n) for k, n in ends.items()
             if k[0] == net and (layer is None or k[1] == layer)]
        if not c:
            raise SystemExit("no %s track near (%.2f, %.2f)" % (net, x, y))
        dist, n = min(c)
        if dist > 1.0:
            raise SystemExit("%s track ends %.2f mm from the pad at (%.2f, %.2f)" % (net, dist, x, y))
        return n

    pads = {r: {p["num"]: p for p in d["named"][r]} for r in ("U4", "C45", rg, ql)}
    p_gl = near(gl, pads["U4"][pin]["x"], pads["U4"][pin]["y"], "F.Cu")
    p_vg = near("VGLS", pads["U4"]["40"]["x"], pads["U4"]["40"]["y"], "F.Cu")
    # gate resistor (bottom side): GLx pad -> GLx_G pad
    r1, r2 = pads[rg]["1"], pads[rg]["2"]
    a, b = near(gl, r1["x"], r1["y"], "B.Cu"), near(glg, r2["x"], r2["y"], "B.Cu")
    zr = Z["B.Cu"] - 0.25
    ra, rb = m.node(rg + "_1", r1["x"], r1["y"], zr), m.node(rg + "_2", r2["x"], r2["y"], zr)
    m.seg(a, ra, 0.5, 0.2); m.seg(ra, rb, 0.5, 0.2); m.seg(rb, b, 0.5, 0.2)
    # MOSFET gate pin -> die, joined to the source strap below port 1
    gp = pads[ql]["4"]
    gn = near(glg, gp["x"], gp["y"], "F.Cu")
    gd = m.node(ql + "_gd", gp["x"], gp["y"], Z_CLIP * 0.5)
    m.seg(gn, gd, 0.4, 0.2)
    m.seg(gd, port[1], 0.4, 0.2)
    # C45: VGLS pad -> GND pad on F.Cu ground copper
    c1, c2 = pads["C45"]["1"], pads["C45"]["2"]
    v1 = near("VGLS", c1["x"], c1["y"], "F.Cu")
    g2 = ras[("F.Cu", "GND")].nearest(c2["x"], c2["y"], reach=3)
    if g2 is None:
        raise SystemExit("no GND copper under C45 pad 2")
    ca, cb = m.node("C45_1", c1["x"], c1["y"], 0.4), m.node("C45_2", c2["x"], c2["y"], 0.4)
    m.seg(v1, ca, 0.8, 0.3); m.seg(ca, cb, 0.8, 0.3); m.seg(cb, g2, 0.8, 0.3)
    return (p_gl, p_vg)


def validate():
    """Shorted parallel-plate pair, F.Cu over In1.Cu, at two lengths so end and port effects cancel in
    the per-mm difference: rasterised (0.5 and 0.25 mm) vs solid segments vs Palmer's fringing formula."""
    w = 5.0
    h = Z["F.Cu"] - Z["In1.Cu"]
    lp = 4e-7 * math.pi * h / w * (1 / (1 + h / (math.pi * w) * (1 + math.log(2 * math.pi * w / h))))
    print("Palmer parallel plate with fringing: %.4f nH/mm (no fringing %.4f)" % (lp * 1e6, 4e-7 * math.pi * h / w * 1e6))
    for label, g, nw in (("solid nw25", 0, 25), ("solid nw60", 0, 60), ("raster 0.50", 0.5, 0),
                         ("raster 0.25", 0.25, 0)):
        Ls = []
        for length in (10.0, 20.0):
            t0 = time.time()
            Ls.append(_validate_one(w, length, g, nw))
            print("  %s length %.0f: %.4f nH (%.0f s)" % (label, length, Ls[-1], time.time() - t0), flush=True)
        print("%-12s L(10)=%.3f  L(20)=%.3f nH  -> %.4f nH/mm" % (label, Ls[0], Ls[1], (Ls[1] - Ls[0]) / 10),
              flush=True)


def _validate_one(w, length, g, nw):
    res = {}
    if nw:
        m = Model("validation solid")
        a, b = m.node("a", 0, 0, Z["F.Cu"]), m.node("b", length, 0, Z["F.Cu"])
        c, e = m.node("c", length, 0, Z["In1.Cu"]), m.node("e", 0, 0, Z["In1.Cu"])
        m.seg(a, b, w, T["F.Cu"], nw, 1)
        m.seg(b, c, w, 0.1, nw, 1)
        m.seg(c, e, w, T["In1.Cu"], nw, 1)
        path = os.path.join(OUT, "revc_validate.inp")
        open(path, "w").write(m.text((a, e), freqs=(1e8, 1e8)))
        return run_fasthenry(path)[2][0] * 1e9
    return _validate_raster(w, length, g)


def _validate_raster(w, length, g):
    m2 = Model("validation raster")
    strip = box(-g / 2 + 1e-6, -w / 2, length + 1e-6, w / 2)
    rf = Raster(m2, strip, "F.Cu", "TOP", g, 0.0, 0.0)
    ri = Raster(m2, strip, "In1.Cu", "BOT", g, 0.0, 0.0)
    jmax = max(j for _, j in rf.cells)
    imax = max(i for i, _ in rf.cells)
    for j in range(-jmax, jmax + 1):          # short across the far end
        m2.seg(rf.name(imax, j), ri.name(imax, j), g, 0.1)
    # port: near-end edge of the top strip to the bottom strip, all cells of the edge tied by a bar
    pt, pb = m2.node("pt", 0, 0, Z["F.Cu"] + 0.02), m2.node("pb", 0, 0, Z["In1.Cu"] - 0.02)
    for j in range(-jmax, jmax + 1):
        m2.seg(pt, rf.name(0, j), 0.2, 0.2)
        m2.seg(pb, ri.name(0, j), 0.2, 0.2)
    path = os.path.join(OUT, "revc_validate.inp")
    open(path, "w").write(m2.text((pt, pb), freqs=(1e8, 1e8)))
    return run_fasthenry(path)[2][0] * 1e9


def plot_model(m, ph, g, port):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    colors = {"VBUS": "tab:red", "GND": "tab:gray", "PHA": "tab:blue", "PHB": "tab:blue", "PHC": "tab:blue",
              "LSA": "tab:green", "LSC": "tab:green"}
    fig, axes = plt.subplots(2, 3, figsize=(18, 9))
    for ax, layer in zip(axes.flat, ORDER):
        tag = layer[:3].replace(".", "") + "_"
        for net, col in colors.items():
            pts = [p for n, p in m.nodes.items() if n.startswith(tag + net + "_")]
            if pts:
                ax.scatter([p[0] for p in pts], [p[1] for p in pts], s=2, c=col, marker="s", label=net)
        for n, p in m.nodes.items():
            if not n.startswith(("FC_", "In", "BC_")):
                ax.plot(p[0], p[1], "k+", ms=4)
        ax.set_title(layer)
        ax.set_aspect("equal")
        ax.invert_yaxis()
        ax.legend(loc="lower left", fontsize=7, markerscale=4)
    px, py, _ = m.nodes[port[0]]
    axes.flat[0].plot(px, py, "m*", ms=14)
    fig.suptitle("rev C phase %s loop model, grid %.2f mm (black + = part straps, magenta star = port)" % (ph, g))
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "revc_loop_%s_model.png" % ph), dpi=90)


def gate_run(ph, g):
    """Two ports: 1 = commutation loop (cut in the low-side MOSFET strap), 2 = low-side turn-on gate loop
    (cut across the DRV8353 between VGLS pin 40 and the GLx pin). L12 is the common-source inductance."""
    m, (p1, p2), n_via, n_cap = build_phase(ph, g, gate=True, trim=TRIM)
    for k, p in ((1, p1), (2, p2)):
        ok, nseen = m.connected(*p)
        print("port %d connected: %s (%d nodes reachable)" % (k, ok, nseen), flush=True)
        if not ok:
            raise SystemExit("port %d loop open" % k)
    m.prune(p1[0])
    print("phase %s gate model, grid %.2f: %d nodes, %d segments" % (ph, g, len(m.nodes), len(m.segs)), flush=True)
    path = os.path.join(OUT, "revc_gate_%s_g%.2f%s.inp" % (ph, g, SFX))
    open(path, "w").write(m.text((p1, p2), freqs=(1e8, 1e8)))
    if "dry" in sys.argv:
        return
    ok, f, Lm, Rm, dt = run_fasthenry(path, matrix=True)
    L = Lm[0] * 1e9
    line = ("rev C phase %s grid %.2f mm, 100 MHz: L11 (power loop) %.3f nH, L22 (gate loop) %.3f nH, "
            "L12 (common source) %.3f nH  (%.0f s, %d segments)" % (ph, g, L[0][0], L[1][1], L[0][1], dt, len(m.segs)))
    print(line)
    with open(os.path.join(OUT, "revc_gate_%s_g%.2f%s.txt" % (ph, g, SFX)), "w") as fo:
        fo.write(line + "\n")


def main():
    if sys.argv[1] == "validate":
        validate()
        return
    ph = sys.argv[1]
    g = float(sys.argv[2]) if len(sys.argv) > 2 else 0.5
    if "gate" in sys.argv:
        gate_run(ph, g)
        return
    m, port, n_via, n_cap = build_phase(ph, g, trim=TRIM)
    ok, nseen = m.connected(*port)
    print("phase %s grid %.2f: %d nodes, %d segments, %d vias, %d caps, port connected: %s (%d nodes reachable)"
          % (ph, g, len(m.nodes), len(m.segs), n_via, n_cap, ok, nseen))
    if not ok:
        raise SystemExit("loop open")
    m.prune(port[0])
    print("after pruning islands: %d nodes, %d segments" % (len(m.nodes), len(m.segs)))
    if "plot" in sys.argv:
        plot_model(m, ph, g, port)
    path = os.path.join(OUT, "revc_loop_%s_g%.2f%s.inp" % (ph, g, SFX))
    open(path, "w").write(m.text(port, freqs=(1e8, 1e8)))
    if "dry" in sys.argv:
        return
    ok, f, L, R, dt = run_fasthenry(path)
    line = "rev C phase %s grid %.2f mm: %s  (%.0f s, %d segments)" % (
        ph, g, ", ".join("L=%.3f nH R=%.2f mOhm @ %.0f MHz" % (l * 1e9, r * 1e3, fi / 1e6) for fi, l, r in zip(f, L, R)),
        dt, len(m.segs))
    print(line)
    with open(os.path.join(OUT, "revc_loop_%s_g%.2f%s.txt" % (ph, g, SFX)), "w") as fo:
        fo.write(line + "\n")


if __name__ == "__main__":
    main()
