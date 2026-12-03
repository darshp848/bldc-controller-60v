"""Summarise a kicad-cli DRC json: counts per type, then each error with its items and position.
  python tools/drc_summary.py <drc.json> [max_rows]
Warnings that are known and accepted (lib_footprint_mismatch: rev B footprints differ cosmetically from the
current KiCad library copies) are counted but not listed.
"""
import collections
import json
import sys

d = json.load(open(sys.argv[1], encoding="utf-8"))
show = int(sys.argv[2]) if len(sys.argv) > 2 else 60
quiet = {"lib_footprint_mismatch"}
c = collections.Counter((v["severity"], v["type"]) for v in d["violations"])
print("violations:", dict(c))
print("unconnected:", len(d.get("unconnected_items", [])), " parity:", len(d.get("schematic_parity", [])))
rows = [v for v in d["violations"] if v["type"] not in quiet] + d.get("unconnected_items", []) + \
       d.get("schematic_parity", [])
for v in rows[:show]:
    items = " || ".join(f'{i["description"][:55]} @({i["pos"]["x"]:.2f},{i["pos"]["y"]:.2f})' for i in v["items"][:2])
    print(f'  {v["severity"][:4]} {v["type"]}: {v["description"][:70]} | {items}')
if len(rows) > show:
    print(f"  ... {len(rows) - show} more")
