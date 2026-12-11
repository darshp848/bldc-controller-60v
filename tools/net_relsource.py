"""Rewrite the netlist's (source "...") line to the repo-relative schematic path.

kicad-cli writes the absolute path of the schematic, which would put a local directory (and a user name) into the
committed netlist. The file's modification time is kept, so the pipeline's "board newer than netlist" gate (G5)
sees the same order as before.
  python tools/net_relsource.py hardware/better-md80.net
"""
import os
import re
import sys

path = sys.argv[1]
st = os.stat(path)
s = open(path, encoding="utf-8", newline="").read()
new, n = re.subn(r'\(source "[^"]*?([^"\\/]+\.kicad_sch)"\)', r'(source "hardware/\1")', s, count=1)
if n and new != s:
    open(path, "w", encoding="utf-8", newline="").write(new)
    os.utime(path, ns=(st.st_atime_ns, st.st_mtime_ns))
print("netlist source:", "rewritten" if new != s else "already relative" if n else "no (source) line found")
