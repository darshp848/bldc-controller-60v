"""Rev C board script: hand placement changes and hand routing of hardware/better-md80.kicad_pcb.

  <KiCad python> tools/make_pcb.py            (vibe_pcb.py hardware pcb review   runs it and every check)

Starts from hardware/base/revB_parts.kicad_pcb (rev B's parts, outline and MD80-fixed positions, no copper) and
the netlist hardware/better-md80.net. Every track and via below is written out by hand: no autorouter.
Layer use: F.Cu parts + power pours | In1 solid GND | In2, In3 signals + GND fill | In4 VBUS plane + phase copper +
GND fill | B.Cu parts + low-side/GND pours. Units mm, KiCad page coordinates (rotor axis at 150, 100).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from pcbbase import Board  # noqa: E402

HW = os.path.normpath(os.path.join(HERE, "..", "hardware"))
B = Board(os.path.join(HW, "base", "revB_parts.kicad_pcb"), os.path.join(HW, "better-md80.net"),
          os.path.join(HW, "better-md80.kicad_pcb"))
P = B.P
STOP = os.environ.get("STOP", "")   # stop after a named section while developing


BOARD_BOX = [(119.0, 71.0), (179.0, 71.0), (179.0, 129.0), (119.0, 129.0)]   # fills clip to the outline
# Screw keep-outs (MD80: no copper but GND inside the standoff / screw-head area). Power pours below are drawn to
# stay >= 3.0 mm from the hole centres at (134.5, 115.5) and (165.5, 115.5) and from the notch at (130.55, 119.45).


def placement():
    """Rev B kept the MD80-fixed parts; rev C moves parts so each sits next to the pins it serves, and clears the
    bottom side under the power stage for via arrays."""
    mv = B.move
    # DC-link: three extra bulk caps under Q3, VBUS pad up on the bottom VBUS strip
    for ref, x in (("C109", 148.4), ("C110", 150.9), ("C111", 153.4)):
        mv(ref, x, 111.9, 270, "B")
    # 100 nF high-frequency caps at the inner end of each half-bridge's capacitor row
    mv("C22", 141.7, 106.6, 90, "F")
    mv("C26", 153.3, 106.6, 90, "F")
    mv("C30", 158.6, 106.6, 90, "F")
    # snubbers (DNP): R on a phase via under the low-side tab, C to the bottom GND fill
    mv("R30", 138.2, 119.9, 90, "B")
    mv("C23", 140.4, 121.4, 0, "B")
    mv("R31", 149.5, 119.9, 90, "B")
    mv("C27", 151.5, 121.4, 0, "B")
    mv("R32", 160.05, 119.9, 90, "B")
    mv("C31", 162.05, 121.4, 0, "B")
    # FET temperature NTC under the phase A low-side source copper
    mv("TH1", 144.4, 120.0, 90, "B")
    # parked until their own sections place them
    for i, ref in enumerate(("R20", "R21", "R22", "R23", "R24", "R25")):
        mv(ref, 137.0 + 1.2 * i, 101.6, 0, "B")
    for i, ref in enumerate(("C48", "C49", "C50", "C68", "R79", "R80", "C75")):
        mv(ref, 155.0 + 1.3 * i, 99.6, 0, "B")
    # gate driver: rotated so pins 1-10 (charge pump, VDRAIN, phase A) face the bridge, 11-20 (phase B/C) face
    # their channel, 21-30 (current-sense outputs, SPI) face the MCU
    mv("U4", 145.0, 98.8, 90, "F")
    mv("C43", 138.9, 94.3, 0, "F")
    mv("C44", 138.9, 96.1, 0, "F")
    mv("C45", 141.2, 92.5, 0, "F")


def power_stage():
    """DC link, half-bridges, shunts and phase pads. All power copper is pours with solid pad connections; layers
    change through 0.8/0.4 mm via arrays. Polygons keep >= 0.25 mm between different nets."""
    B.solid("Q1", "Q2", "Q3", "Q4", "Q5", "Q6", "RS1", "RS3", "J10", "J11", "J12", "D1")
    B.solid(*[f"C{n}" for n in range(100, 124)])
    for j in ("J1", "J2"):
        B.solid(j, pads={"2", "3", "5", "6"})
    # ---- F.Cu: VBUS islands (caps + high-side tab), one per half-bridge
    B.zone("VBUS", "F.Cu", [(127.2, 107.9), (141.0, 107.9), (141.0, 107.0), (142.45, 107.0), (142.45, 115.2),
                            (137.6, 115.2), (136.3, 112.6), (132.5, 112.6), (130.0, 111.8), (127.2, 111.8)],
           priority=3, thermal=False, name="VBUS_FA")
    B.zone("VBUS", "F.Cu", [(147.2, 107.85), (152.8, 107.85), (152.8, 107.0), (153.85, 107.0), (153.85, 107.85),
                            (152.9, 107.85), (152.9, 115.2), (147.2, 115.2)],
           priority=3, thermal=False, name="VBUS_FB")
    B.zone("VBUS", "F.Cu", [(157.55, 107.0), (159.3, 107.0), (159.3, 107.85), (171.5, 107.9), (171.5, 111.8),
                            (170.0, 111.8), (167.5, 112.6),
                            (163.7, 112.6), (162.4, 115.2), (157.55, 115.2)], priority=3, thermal=False,
           name="VBUS_FC")
    # ---- F.Cu: phase copper from HS sources / LS drain tab to the phase-wire pad
    B.zone("PHA", "F.Cu", [(137.55, 115.55), (141.35, 115.55), (141.35, 117.05), (142.1, 117.05), (142.1, 122.7),
                           (146.3, 122.7), (146.3, 127.8), (133.4, 127.8), (133.4, 118.4), (134.5, 118.6),
                           (135.7, 118.4), (136.65, 117.7)], priority=3, thermal=False, name="PHA_F")
    B.zone("PHB", "F.Cu", [(147.55, 115.55), (151.35, 115.55), (151.35, 117.25), (153.9, 117.25), (153.9, 122.7),
                           (153.3, 122.7), (153.3, 127.8), (147.75, 127.8), (147.75, 122.75), (148.4, 122.75),
                           (148.4, 116.9), (147.55, 116.9)], priority=3, thermal=False, name="PHB_F")
    B.zone("PHC", "F.Cu", [(157.6, 115.55), (161.35, 115.55), (161.35, 117.25), (162.5, 117.25), (163.4, 117.7),
                           (164.3, 118.5), (164.3, 127.8), (153.8, 127.8), (153.8, 122.7), (158.0, 122.7),
                           (158.0, 116.95), (157.6, 116.95)], priority=3, thermal=False, name="PHC_F")
    # ---- F.Cu: low-side source copper (shunt top) and phase B's grounded source
    B.zone("LSA", "F.Cu", [(143.2, 113.25), (145.55, 113.25), (145.55, 122.4), (142.4, 122.4), (142.4, 118.75),
                           (143.5, 118.75), (143.5, 117.0), (143.2, 117.0)], priority=3, thermal=False, name="LSA_F")
    B.zone("LSC", "F.Cu", [(154.2, 113.25), (155.6, 113.25), (155.6, 117.0), (157.65, 117.0), (157.65, 121.35),
                           (154.2, 121.35)], priority=3, thermal=False, name="LSC_F")
    B.zone("GND", "F.Cu", [(145.95, 117.15), (148.1, 117.15), (148.1, 122.45), (145.95, 122.45)],
           priority=3, thermal=False, name="GND_Q4")
    for x in (144.3, 154.3):   # shunt ground ends
        B.zone("GND", "F.Cu", [(x, 106.3), (x + 2.6, 106.3), (x + 2.6, 112.85), (x, 112.85)],
               priority=3, thermal=False, name=f"GND_RS{1 if x < 150 else 3}")
    # ---- In4: VBUS plane from the Micro-Fits to the bridge, phase copper under the FETs
    B.zone("VBUS", "In4.Cu", [(125.5, 94.4), (137.0, 94.4), (137.0, 102.0), (145.0, 102.0), (145.0, 104.4),
                              (155.0, 104.4), (155.0, 102.0), (173.0, 102.0), (173.0, 111.0), (168.3, 112.6),
                              (163.7, 112.6), (162.4, 115.2), (137.6, 115.2), (136.3, 112.6), (131.5, 112.6),
                              (125.5, 111.5)], priority=3, thermal=False, name="VBUS_In4")
    B.zone("PHA", "In4.Cu", [(137.55, 115.55), (146.0, 115.55), (146.0, 127.8), (133.4, 127.8), (133.4, 118.4),
                             (134.5, 118.6), (135.7, 118.4), (136.65, 117.7)], priority=3, thermal=False,
           name="PHA_In4")
    B.zone("PHB", "In4.Cu", [(146.5, 115.55), (153.6, 115.55), (153.6, 127.8), (146.5, 127.8)],
           priority=3, thermal=False, name="PHB_In4")
    B.zone("PHC", "In4.Cu", [(154.1, 115.55), (162.4, 115.55), (163.4, 117.7), (164.3, 118.5), (164.3, 127.8),
                             (154.1, 127.8)], priority=3, thermal=False, name="PHC_In4")
    # ---- B.Cu: VBUS strip under the second capacitor row and to the J2 VBUS pins
    B.zone("VBUS", "B.Cu", [(125.5, 107.85), (171.5, 107.85), (171.5, 109.95), (125.5, 109.95)],
           priority=3, thermal=False, name="VBUS_B")
    # ---- via arrays (0.8/0.4): VBUS F <-> In4 <-> B, phase F <-> In4, ground ends -> In1
    V8 = dict(d=0.8, drill=0.4)
    for x in [132.9 + i for i in range(9)] + [148.0 + i for i in range(5)] + [158.0 + i for i in range(10)]:
        B.via("VBUS", round(x, 2), 109.7, **V8)
    for x in (135.0, 138.0, 150.0, 162.0, 165.0):
        B.via("VBUS", x, 108.7, **V8)
    for x0, x1, n in ((137.3, 140.9, 5), (148.6, 151.3, 4), (158.25, 160.95, 4)):
        net = "PHA" if x0 < 145 else ("PHB" if x0 < 155 else "PHC")
        for i in range(n):
            B.via(net, round(x0 + (x1 - x0) * i / (n - 1), 3), 117.36, **V8)
    for y in (119.0, 120.0, 121.0, 122.0):
        B.via("PHA", 135.9, y, **V8)
        B.via("PHB", 153.6, y - 0.5, **V8)
        B.via("PHC", 163.7, y - 0.4, **V8)
    for x in (144.7, 145.5, 146.3):
        B.via("GND", x, 106.9, **V8)
        B.via("GND", x + 10.0, 106.9, **V8)
        B.via("GND", x, 112.45, **V8)
        B.via("GND", x + 10.0, 112.45, **V8)
    for y in (118.2, 119.15, 120.1, 121.05, 122.0):
        B.via("GND", 146.15, y, **V8)
    for x in (131.9, 135.0, 138.0, 150.0, 162.0, 165.0):   # DC-link capacitor ground ends -> In1
        B.via("GND", x, 105.72, **V8)


def planes():
    """In1 solid GND reference plane; GND fill on every other layer at the lowest priority."""
    B.zone("GND", "In1.Cu", BOARD_BOX, priority=1, thermal=False, name="GND_In1")
    for layer in ("F.Cu", "In2.Cu", "In3.Cu", "In4.Cu", "B.Cu"):
        B.zone("GND", layer, BOARD_BOX, priority=0, thermal=True, name=f"GND_fill_{layer[:-3]}")


SECTIONS = [("placement", placement), ("power", power_stage), ("planes", planes)]

for name, fn in SECTIONS:
    fn()
    if STOP == name:
        break

DRU = open(os.path.join(HERE, "rules.kicad_dru"), encoding="utf-8").read()
B.save(rules=DRU, fill=False)
