"""Make the parts-only base board that tools/make_pcb.py builds on.

  <KiCad python> tools/strip_board.py <routed.kicad_pcb> <base.kicad_pcb>

Keeps the outline, footprints (positions, sides, rotations), board text, stack-up and design settings of a routed
board; removes every track, via and zone (copper pours and rule areas), and clears pad zone-connection overrides.
Rev C was made from the rev B board (commit 8f09384) this way, so the MD80 mechanical fit of rev B carries over.
"""
import sys

import pcbnew

src, dst = sys.argv[1:3]
b = pcbnew.LoadBoard(src)
for t in list(b.GetTracks()):
    b.RemoveNative(t)
for i in reversed(range(b.GetAreaCount())):
    b.RemoveNative(b.GetArea(i))
for f in b.GetFootprints():
    f.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_INHERITED)
    for p in f.Pads():
        p.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_INHERITED)
b.Save(dst)
print("tracks", len(b.GetTracks()), "zones", len(list(b.Zones())), "footprints", len(b.GetFootprints()), "->", dst)
