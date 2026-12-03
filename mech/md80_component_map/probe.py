"""Probe MAB's AK80-8 + MD80 v3.0 STEP: list solids by size, find the MD80 board (thin ~55 mm plate) and the
small bodies sitting on its two faces. Writes solids.json next to this script.
  python -X utf8 probe.py <step>
"""
import json
import os
import sys

import cadquery as cq

shape = cq.importers.importStep(sys.argv[1])
solids = shape.solids().vals()
rows = []
for i, s in enumerate(solids):
    bb = s.BoundingBox()
    rows.append(dict(i=i, min=[bb.xmin, bb.ymin, bb.zmin], max=[bb.xmax, bb.ymax, bb.zmax],
                     size=[bb.xlen, bb.ylen, bb.zlen], vol=s.Volume()))
print(len(rows), "solids")
# board: one dimension 1.4-1.8 mm, the other two 45-65 mm
cands = [r for r in rows if sorted(r["size"])[0] > 1.3 and sorted(r["size"])[0] < 1.9
         and 45 < sorted(r["size"])[1] < 70 and 45 < sorted(r["size"])[2] < 70]
for r in cands:
    print("board candidate", r)
json.dump(rows, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "solids.json"), "w"))
big = sorted(rows, key=lambda r: -r["vol"])[:12]
for r in big:
    print("big", r["i"], [round(v, 1) for v in r["size"]], [round(v, 1) for v in r["min"]])
