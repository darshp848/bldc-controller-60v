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
    for ref, x in (("C109", 148.4), ("C110", 150.9), ("C111", 158.5)):
        mv(ref, x, 111.9, 270, "B")
    # 100 nF high-frequency caps: phases A and C at the inner end of their capacitor row, phase B's on the bottom
    # VBUS strip (the RS3 Kelvin lane channel takes its row-end spot)
    mv("C22", 141.7, 106.6, 90, "F")
    mv("C26", 160.5, 111.4, 270, "B")
    mv("C30", 158.6, 106.6, 90, "F")
    # snubbers (DNP): R on a phase via under the low-side tab, C to the bottom GND fill
    mv("R30", 138.2, 119.9, 270, "B")
    mv("C23", 141.0, 122.4, 0, "B")
    mv("R31", 149.5, 119.9, 270, "B")
    mv("C27", 151.9, 121.9, 270, "B")
    mv("R32", 159.6, 120.2, 270, "B")
    mv("C31", 161.9, 120.4, 90, "B")
    # FET temperature NTC under the phase A low-side source copper
    mv("TH1", 144.9, 120.8, 90, "B")
    # gate resistors: bottom side, next to each FET's gate pin (as on the MD80), between the gate-lane via and
    # the via at the gate pin
    mv("R20", 142.8, 115.4, 270, "B")    # GHA -> Q1 gate (pad 1, driver side, on top)
    mv("R21", 143.85, 114.0, 270, "B")   # GLA -> Q2 gate
    mv("R22", 152.95, 115.45, 270, "B")  # GHB -> Q3 gate
    mv("R23", 146.95, 123.6, 180, "B")   # GLB -> Q4 gate (pad 1 east)
    mv("R24", 161.9, 114.9, 270, "B")    # GHC -> Q5 gate
    mv("R25", 155.1, 120.0, 270, "B")    # GLC -> Q6 gate
    # gate driver: rotated so pins 1-10 (charge pump, VDRAIN, phase A) face the bridge, 11-20 (phase B/C) face
    # their channel, 21-30 (current-sense outputs, SPI) face the MCU. Support caps on the pins they serve.
    mv("U4", 145.0, 97.3, 90, "F")
    mv("C43", 142.65, 102.1, 180, "F")   # CPH/CPL, pins 2/1
    mv("C44", 144.4, 103.9, 180, "F")    # VCP/VDRAIN, pins 5/4
    mv("C45", 140.25, 101.8, 270, "F")   # VGLS, pin 40
    mv("C46", 140.7, 99.3, 270, "F")     # DVDD, pin 38
    mv("C40", 141.6, 103.4, 0, "B")      # VM (+12V) 10 uF, pin 3 via
    mv("C41", 139.2, 101.0, 90, "B")     # VM 100 nF
    # MCU support on the bottom side under/around U5 (MD80 keeps its MCU caps there too)
    mv("Y1", 155.0, 94.0, 90, "B")       # 8 MHz crystal under HSE pins 5/6
    mv("C68", 155.0, 91.3, 0, "B")
    mv("C69", 155.0, 96.7, 0, "B")
    mv("C60", 162.6, 92.3, 90, "B")      # VDD pin 35
    mv("C62", 155.9, 89.9, 0, "B")       # VDD pins 1/48
    mv("C63", 160.9, 89.9, 0, "B")
    mv("C64", 158.4, 89.9, 0, "B")       # 4.7 uF bulk
    mv("C67", 153.0, 92.2, 90, "F")      # NRST
    mv("R60", 156.25, 89.4, 90, "F")     # BOOT0
    for ref, x in (("C48", 95.25), ("C49", 96.25), ("C50", 97.25)):   # current-sense ADC filters at the MCU
        mv(ref, 152.85, x, 0, "F")
    row1 = (("C32", 154.9), ("R33", 156.8), ("C66", 158.7), ("C61", 160.6), ("C75", 162.5))
    row2 = (("R2", 154.9), ("C4", 156.8), ("C65", 158.7), ("R79", 160.6), ("R80", 162.5))
    for ref, x in row1:
        mv(ref, x, 99.35, 0, "B")
    for ref, x in row2:
        mv(ref, x, 100.75, 0, "B")
    mv("R1", 164.6, 102.4, 0, "B")       # VBUS sense divider top (100k), next to the In4 VBUS plane
    # CAN transceiver and RS-422 transceiver where the MD80 has them; CAN ESD by the Micro-Fit CAN pins
    mv("U6", 149.4, 94.0, 0, "B")
    mv("U8", 168.2, 90.6, 0, "B")
    mv("D70", 129.6, 85.9, 0, "B")
    B.solid("J5", "U7", pads={"2", "5", "13"})
    mv("C72", 149.6, 90.6, 0, "B")       # U6 decoupling
    mv("C73", 163.9, 90.6, 90, "B")      # U8 decoupling
    mv("R81", 145.5, 99.9, 90, "B")      # encoder supply link, between U7 pins 11 and 12
    mv("R40", 144.7, 92.7, 90, "F")      # nFAULT pull-up, above U4 pin 26
    mv("R41", 143.6, 92.7, 90, "F")      # MISO pull-up, above U4 pin 27
    mv("C47", 145.9, 92.7, 90, "F")
    # 12 V buck (LM5164): inductor at the MD80's inductor spot, SW and BST loops short, feedback network beside
    # pin 5, input caps on VIN
    mv("L1", 139.3, 77.9, 0, "F")
    mv("C10", 139.3, 77.6, 0, "B")       # 22 uF output cap under the inductor
    mv("C11", 143.0, 78.6, 90, "F")
    mv("C7", 139.2, 82.0, 180, "B")      # BST cap under pins 7/8
    mv("C5", 139.9, 89.1, 0, "F")
    mv("C6", 136.7, 88.9, 90, "F")
    mv("R7", 144.0, 82.2, 90, "F")
    mv("R6", 145.0, 82.2, 90, "F")
    mv("C9", 146.0, 82.2, 90, "F")
    mv("R8", 146.4, 84.6, 0, "F")
    mv("C8", 146.0, 86.0, 0, "F")
    mv("R5", 144.4, 88.0, 90, "F")
    mv("R4", 143.2, 89.4, 90, "F")
    mv("R3", 146.5, 89.4, 0, "F")
    # 5 V buck and 3.3 V LDO on the bottom, next to each other; CAN termination relay at the MD80's spot
    mv("L2", 138.8, 87.65, 0, "B")
    B.solid("U2")
    # AUX1 SPI series resistors in a row under the AUX1 connector pins
    for ref, x in (("R73", 146.15), ("R74", 148.05), ("R72", 149.95), ("R75", 151.85)):
        mv(ref, x, 80.9, 0, "B")
    mv("C12", 141.9, 84.5, 90, "B")
    mv("C13", 142.4, 87.9, 90, "B")
    mv("U3", 145.5, 87.4, 90, "B")
    mv("C15", 148.3, 88.4, 90, "B")
    mv("C14", 145.5, 90.4, 0, "B")
    mv("K1", 138.7, 92.0, 180, "B")
    # analogue 3.3 V ferrite and caps by the MCU's VDDA pins
    mv("FB1", 163.6, 97.6, 0, "B")
    mv("C16", 161.05, 97.6, 0, "B")
    mv("C17", 159.15, 97.6, 0, "B")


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
    B.zone("VBUS", "F.Cu", [(147.2, 107.85), (152.55, 107.85), (152.55, 115.2), (147.2, 115.2)],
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
    B.zone("GND", "F.Cu", [(144.3, 106.3), (146.9, 106.3), (146.9, 112.85), (144.3, 112.85)],
           priority=3, thermal=False, name="GND_RS1")
    B.zone("GND", "F.Cu", [(154.9, 106.3), (157.3, 106.3), (157.3, 112.85), (154.3, 112.85), (154.3, 110.3),
                           (154.9, 110.3)], priority=3, thermal=False, name="GND_RS3")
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
    # VBUS row under the HS tabs; gaps left at x 140.3-148.6, 152.4-155 and 157.6-159.6 for the gate lanes
    # (channels A, B1, B2, C), and at x 162.4-163.6 for the phase C gate lane
    for x in [132.9 + i for i in range(8)] + [149.0 + i for i in range(4)] + [160.0, 161.0, 162.0] + \
             [164.0 + i for i in range(4)]:
        B.via("VBUS", round(x, 2), 109.7, **V8)
    for x in (135.0, 138.0, 150.0, 165.0):
        B.via("VBUS", x, 108.7, **V8)
    for x0, x1, n in ((137.3, 140.9, 5), (148.6, 151.3, 4), (158.25, 160.95, 4)):
        net = "PHA" if x0 < 145 else ("PHB" if x0 < 155 else "PHC")
        for i in range(n):
            B.via(net, round(x0 + (x1 - x0) * i / (n - 1), 3), 117.36, **V8)
    for y in (119.0, 120.0, 121.0, 122.0):
        B.via("PHA", 135.9, y, **V8)
        B.via("PHB", 153.6, y - 0.5, **V8)
        B.via("PHC", 163.7, y - 0.4, **V8)
    for x in (144.7, 145.5, 146.3):      # RS1 ground end
        B.via("GND", x, 106.9, **V8)
        B.via("GND", x, 112.45, **V8)
    for x, y in ((155.4, 106.9), (156.2, 106.9), (155.4, 112.45), (156.2, 112.45), (157.0, 112.45)):   # RS3
        B.via("GND", x, y, **V8)
    for y in (118.2, 119.15, 120.1, 121.05):   # phase B low-side source -> In1, 0.8/0.4 west of the pins ...
        B.via("GND", 146.15, y, **V8)
    for y in (118.83, 120.1, 121.37):            # ... and 0.6/0.3 between pins and tab
        B.via("GND", 148.05, y)
    for x in (131.9, 135.0, 138.0, 150.0, 162.0, 165.0):   # DC-link capacitor ground ends -> In1
        B.via("GND", x, 105.72, **V8)


VS = dict(d=0.45, drill=0.2)     # signal via
WE = 0.15                         # escape width at 0.5 mm-pitch pads
WG = 0.3                          # gate / source-return lanes
WK = 0.2                          # Kelvin current-sense lanes


def U4p(n):
    return ("U4", str(n))


def gate_drive():
    """DRV8353 (U4, rot 90 at 145.0, 97.3) to the six FETs and both shunts.
    Lane plan, layers and channels through the DC-link via band (y 104-113):
      channel A  x 141.4-144.3: In2 GHA 141.9, GLA 142.6; In3 SHA 141.9 (under GHA)
      channel B1 x 146.7-148.6: In2 SPA 147.05, GLB 147.75
      channel B2 x 152.4-155.0: In2 GHB 152.85, GLC 153.45, SPC 154.0, SNC 154.5; In3 SHB 152.85
      channel C  x 157.6-159.6: In3 GHC 158.1, SHC 158.9, then east under Q5
    SNA runs on F.Cu. Lanes leave U4's right pin column in the left-to-right order of their destinations, so no
    two lanes on one layer cross. Gate resistors sit on B.Cu between a lane via and a via at the FET gate pin."""
    # ---- bottom row: charge pump, VM, VDRAIN, VCP on F; phase A to vias
    B.solid("U4", pads={"11", "12", "25", "39", "41"})
    B.trk("CPL", [U4p(1), (142.75, 100.9), ("C43", "2")], WE)
    B.trk("CPH", [U4p(2), (143.25, 101.7), ("C43", "1")], WE)
    B.trk("+12V", [U4p(3), (143.75, 101.15)], WE)
    B.via("+12V", 143.75, 101.15, **VS)
    B.trk("VBUS", [U4p(4), (144.25, 103.0), ("C44", "2")], WE)
    B.trk("VCP", [U4p(5), (144.75, 102.4), ("C44", "1")], WE)
    B.trk("VBUS", [("C44", "2"), (140.8, 103.9), (140.8, 107.2), ("C22", "1")], 0.3)
    # phase A escapes: vias kept clear of encoder U7's pads on B.Cu (x >= 146.4 for y < 102.2)
    for n, net, pts in ((6, "GHA", [(145.25, 101.2)]), (7, "PHA", [(145.75, 101.95)]),
                        (8, "GLA", [(146.25, 102.25), (146.0, 102.7)]), (9, "SPA", [(146.75, 103.4)])):
        B.trk(net, [U4p(n)] + pts, WE)
        B.via(net, *pts[-1], **VS)
    B.trk("SNA", [U4p(10), (147.25, 101.6), (147.35, 101.7), (147.35, 104.8), (143.73, 104.8), ("RS1", "3")],
          WK)
    # VM decoupling on B.Cu
    B.trk("+12V", [(143.75, 101.15), (141.0, 101.9), ("C40", "1")], 0.3, "B.Cu")
    B.trk("+12V", [("C41", "1"), ("C40", "1")], 0.3, "B.Cu")
    # phase A lanes
    B.trk("GHA", [(145.25, 101.2), (141.9, 104.55), (141.9, 113.95), (142.52, 114.25), (142.82, 114.25)],
          WG, "In2.Cu")
    B.via("GHA", 142.82, 114.25, **VS)
    B.trk("GLA", [(146.0, 102.7), (142.6, 106.1), (142.6, 113.0), (142.82, 113.3)], WG, "In2.Cu")
    B.via("GLA", 142.82, 113.3, **VS)
    B.trk("PHA", [(145.75, 101.95), (142.2, 105.5), (141.9, 105.8), (141.9, 116.8), (140.9, 117.36)],
          WG, "In3.Cu")
    # gate resistors and gate-pin vias
    B.trk("GHA", [(142.82, 114.25), ("R20", "1")], WG, "B.Cu")
    B.trk("GHA_G", [("R20", "2"), (142.75, 116.5)], WG, "B.Cu")
    B.via("GHA_G", 142.75, 116.5, **VS)
    B.trk("GHA_G", [(142.75, 116.5), ("Q1", "4")], WG)
    B.trk("GLA", [(142.82, 113.3), ("R21", "1")], WG, "B.Cu")
    B.trk("GLA_G", [("R21", "2"), (143.85, 116.9), (142.9, 117.4)], WG, "B.Cu")
    B.via("GLA_G", 142.9, 117.4, **VS)
    B.trk("GLA_G", [(142.9, 117.4), ("Q2", "4")], WG)
    # SPA: In2 down channel B1 to a via under RS1 pad 2
    B.trk("SPA", [(146.75, 103.4), (147.05, 103.7), (147.05, 116.4), (146.3, 117.15)], WK, "In2.Cu")
    B.via("SPA", 146.3, 117.15, **VS)
    B.trk("SPA", [(146.3, 117.15), ("RS1", "2")], WK)

    # ---- right column (pins 11-20): GND pins to the exposed pad; the rest to two staggered via columns
    B.trk("GND", [U4p(11), (147.3, 99.55)], WE)
    B.trk("GND", [U4p(12), (147.3, 99.05)], WE)
    XA, XB = 148.95, 149.65
    esc = {13: ("GLB", XA), 14: ("PHB", XB), 15: ("GHB", XA), 16: ("GHC", XB), 17: ("PHC", XA), 18: ("GLC", XB),
           19: ("SPC", XA), 20: ("SNC", XB)}
    for n, (net, x) in esc.items():
        y = 99.55 - 0.5 * (n - 11)
        B.trk(net, [U4p(n), (x, y)], WE)
        B.via(net, x, y, **VS)
    # In2 (left to right in the order of the destinations): GLB, GHB, GLC, SPC, SNC
    B.trk("GLB", [(XA, 98.55), (XA, 103.4), (147.75, 104.6), (147.75, 117.9), (147.45, 118.2), (147.45, 122.9)],
          0.25, "In2.Cu")
    B.trk("GHB", [(XA, 97.55), (150.1, 97.55)], WE, "In2.Cu")
    B.trk("GHB", [(150.1, 97.55), (152.85, 97.55), (152.85, 113.6)], WG, "In2.Cu")
    B.trk("GLC", [(XB, 96.05), (150.3, 96.05)], WE, "In2.Cu")
    B.trk("GLC", [(150.3, 96.05), (153.5, 96.05), (153.5, 117.2), (155.1, 117.6), (155.1, 118.4)], 0.25, "In2.Cu")
    B.trk("SPC", [(XA, 95.55), (154.05, 95.55), (154.05, 113.3), (156.45, 113.3), (156.45, 113.6)], WK, "In2.Cu")
    B.trk("SNC", [(XB, 95.05), (154.55, 95.05), (154.55, 107.4)], WK, "In2.Cu")
    # In3: SHB, GHC, SHC
    B.trk("PHB", [(XB, 98.05), (150.3, 98.05)], WE, "In3.Cu")
    B.trk("PHB", [(150.3, 98.05), (153.6, 98.05), (153.6, 118.5)], WG, "In3.Cu")
    B.trk("GHC", [(XB, 97.05), (150.3, 97.05)], WE, "In3.Cu")
    B.trk("GHC", [(150.3, 97.05), (158.1, 97.05), (158.1, 112.6), (162.85, 112.6), (162.85, 113.35),
                  (162.6, 113.6)], WG, "In3.Cu")
    B.trk("PHC", [(XA, 96.55), (150.1, 96.55)], WE, "In3.Cu")
    B.trk("PHC", [(150.1, 96.55), (158.9, 96.55), (158.9, 111.9), (163.35, 111.9), (163.35, 118.25),
                  (163.7, 118.6)], WG, "In3.Cu")
    # FET ends: lane via -> gate resistor (B.Cu) -> via at the gate pin -> F.Cu to the pin
    for lane, res, gvia, fet, net in (((152.85, 113.6), "R22", (152.85, 116.5), "Q3", "GHB"),
                                      ((162.6, 113.6), "R24", (162.55, 116.75), "Q5", "GHC"),
                                      ((155.1, 118.4), "R25", (156.0, 122.15), "Q6", "GLC"),
                                      ((147.45, 122.9), "R23", (146.1, 122.9), "Q4", "GLB")):
        B.via(net, *lane, **VS)
        B.trk(net, [lane, (res, "1")], WG, "B.Cu")
        B.trk(net + "_G", [(res, "2"), gvia], WG, "B.Cu")
        B.via(net + "_G", *gvia, **VS)
        B.trk(net + "_G", [gvia, (fet, "4")], WG)
    # Kelvin ends at RS3
    B.via("SPC", 156.45, 113.6, **VS)
    B.trk("SPC", [(156.45, 113.6), (156.3, 114.0), ("RS3", "2")], WK)
    B.via("SNC", 154.55, 107.4, **VS)
    B.trk("SNC", [(154.55, 107.4), (153.73, 108.3), ("RS3", "3")], WK)


def planes():
    """In1 solid GND reference plane; GND fill on every other layer at the lowest priority."""
    B.zone("GND", "In1.Cu", BOARD_BOX, priority=1, thermal=False, name="GND_In1")
    for layer in ("F.Cu", "In2.Cu", "In3.Cu", "In4.Cu", "B.Cu"):
        B.zone("GND", layer, BOARD_BOX, priority=0, thermal=True, name=f"GND_fill_{layer[:-3]}")


SECTIONS = [("placement", placement), ("power", power_stage), ("gate", gate_drive), ("planes", planes)]

for name, fn in SECTIONS:
    fn()
    if STOP == name:
        break

DRU = open(os.path.join(HERE, "rules.kicad_dru"), encoding="utf-8").read()
B.save(rules=DRU, fill=False)
