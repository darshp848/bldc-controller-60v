"""Ranges quoted in the docs/simulation.md fsw table: bus ripple (rated current, nominal damping) over all four
motors, for 'battery or PDS on a 1-2 m lead' and 'one board on a 0.3 m lead to a bench supply or PDS'."""
import collections
import json
import os
import re

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
rows = json.load(open(os.path.join(OUT, "bus_sweep.json")))
grp = collections.defaultdict(list)
for r in rows:
    if not r["op"].startswith("rated") or r["damping"] != "nominal":
        continue
    net = re.sub(r" c\d+$", "", r["net"].replace("nominal ", ""))
    if re.match(r"(battery|pds) x1 (1\.0|2\.0)m", net):
        g = "long"
    elif re.match(r"(bench|pds) x1 0\.3m", net):
        g = "short-stiff"
    else:
        continue
    # worst over corners and M, per motor
    grp[(g, r["fsw"], r["motor"])].append(r["v_pp"])
for g in ("long", "short-stiff"):
    for fsw in sorted({k[1] for k in grp}):
        per_motor = [max(v) for (gg, f, m), v in grp.items() if gg == g and f == fsw]
        print("%-12s %2.0f kHz: worst-per-motor range %.2f-%.2f V p-p" % (g, fsw / 1e3, min(per_motor), max(per_motor)))
