"""Rev C board script: hand placement changes and hand routing of hardware/better-md80.kicad_pcb.

  <KiCad python> tools/make_pcb.py            (vibe_pcb.py hardware pcb review   runs it and every check)

Starts from hardware/base/revB_parts.kicad_pcb (rev B's parts, outline and MD80-fixed positions, no copper) and
the netlist hardware/better-md80.net. Every track and via below is written out by hand: no autorouter.
Layer use: F.Cu parts + power pours | In1 solid GND | In2, In3 signals + GND fill | In4 VBUS plane + phase copper +
GND fill | B.Cu parts + low-side/GND pours. Units mm, KiCad page coordinates (rotor axis at 150, 100).
"""
import os
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from pcbbase import Board  # noqa: E402
sys.path.insert(0, HERE)   # pcbbase puts the vibe-pcb scripts first; its silk.py / stackup.py must not shadow ours
import chamfer  # noqa: E402
import r_gate  # noqa: E402
import r_mcu  # noqa: E402
import r_pwr  # noqa: E402
import silk  # noqa: E402
import stackup  # noqa: E402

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
    # DC-link: three extra bulk caps under Q3 / Q5, VBUS pad on the drain-tab via array, GND pad just south of the
    # tab (0.25 mm from the array's last row)
    for ref, x in (("C109", 148.4), ("C110", 150.9), ("C111", 158.5)):
        mv(ref, x, 113.6, 270, "B")
    # 100 nF high-frequency caps: phases A and C at the inner end of their capacitor row, phase B's on the bottom
    # VBUS strip (the RS3 Kelvin lane channel takes its row-end spot)
    mv("C22", 141.7, 106.6, 90, "F")
    mv("C26", 145.2, 111.0, 270, "B")    # phase B's: VBUS pad on the bottom VBUS strip, GND pad to its own via
    mv("C30", 158.6, 106.6, 90, "F")
    # snubbers (DNP): R's phase pad on the low-side tab's via array, its snubber pad and the C south of the tab
    # (C to the bottom GND fill)
    for r, c, x in (("R30", "C23", 138.2), ("R32", "C31", 159.6)):
        mv(r, x, 121.25, 270, "B")
        mv(c, x + 2.75, 122.71, 0, "B")
    # phase B: J11's lug pad sits close below the tab, so R31 goes to the east half of the tab and C27 stands
    # between the J11 and J12 lugs
    mv("R31", 152.45, 121.15, 270, "B")   # pad 1 clear of the tab via at (151.55, 120.5): no 0.06 mm sliver joint
    mv("C27", 152.9, 125.0, 270, "B")
    # FET temperature NTC under the phase A low-side source copper
    mv("TH1", 144.9, 120.8, 90, "B")
    # gate resistors: bottom side, next to each FET's gate pin (as on the MD80), between the gate-lane via and
    # the via at the gate pin
    mv("R20", 142.8, 115.4, 270, "B")    # GHA -> Q1 gate (pad 1, driver side, on top)
    mv("R21", 143.85, 114.0, 270, "B")   # GLA -> Q2 gate
    mv("R22", 152.95, 115.45, 270, "B")  # GHB -> Q3 gate
    mv("R23", 146.95, 123.6, 180, "B")   # GLB -> Q4 gate (pad 1 east)
    mv("R24", 162.25, 115.1, 270, "B")   # GHC -> Q5 gate (south-east of Q5's drain-tab via array, out of the
                                         # (165.5, 115.5) screw-head ring)
    mv("R25", 155.1, 120.0, 270, "B")    # GLC -> Q6 gate
    # gate driver: rotated so pins 1-10 (charge pump, VDRAIN, phase A) face the bridge, 11-20 (phase B/C) face
    # their channel, 21-30 (current-sense outputs, SPI) face the MCU. Support caps on the pins they serve.
    mv("U4", 145.0, 97.3, 0, "F")
    mv("C43", 140.4, 92.8, 0, "F")       # CPH/CPL, pins 2/1 (top-left corner)
    mv("C46", 143.0, 93.15, 180, "F")    # DVDD, pin 38 (pad 1 east, GND pad over pin 39)
    mv("C45", 142.0, 91.2, 0, "F")       # VGLS, pin 40
    mv("C44", 138.3, 97.05, 180, "B")    # VCP/VBUS, pins 5/4 through vias
    mv("C41", 138.9, 95.3, 270, "B")     # VM 100 nF, pin 3 through a via (pad 1 +12V on top)
    mv("R82", 138.45, 99.9, 180, "B")    # VDRAIN filter: 1 ohm from VBUS (pad 1 east) ...
    mv("C76", 135.65, 100.35, 90, "B")   # ... and 47 nF to GND (VDRAIN pad 1 south); values in tools/design.py
    # VM bulk C40 / C77 / C78 (three 1206, block 02) are placed in r_pwr.place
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
    mv("D70", 129.45, 85.9, 0, "B")     # (its CANL lead runs down x 131.45, outside MECH1's screw-head ring)
    B.solid("J5", "U7", pads={"2", "5", "13"})
    mv("C72", 149.6, 90.6, 0, "B")       # U6 decoupling
    mv("C73", 163.9, 90.6, 90, "B")      # U8 decoupling
    mv("R81", 145.5, 99.9, 90, "B")      # encoder supply link, between U7 pins 11 and 12
    mv("R40", 160.0, 88.0, 0, "F")       # nFAULT pull-up, at the MCU end (pin 39 via)
    mv("R41", 157.6, 101.6, 0, "F")      # MISO pull-up, at the MCU end
    mv("C47", 145.2, 95.4, 90, "B")      # AREF bypass, under U4 beside U6's GND pin (fed from pin 24's via)
    # the 16 V buck, the 5 V buck, the LDO and the AUX resistors are placed in r_pwr.place
    # analogue 3.3 V ferrite and caps by the MCU's VDDA pins
    mv("FB1", 163.6, 97.6, 0, "B")
    mv("C16", 161.05, 97.6, 0, "B")
    mv("C17", 159.15, 97.6, 0, "B")


def fab_rings():
    """Widen through-hole pads whose annular ring is under JLCPCB's 0.254 mm for 2 oz copper.
    J3 / J4 (PicoBlade 53048): the stock footprint has 0.8 x 1.3 mm pads on Molex's 0.5 +/-0.05 mm hole (drawing
    530480001-SD), a 0.15 mm ring. 1.02 x 1.4 mm gives 0.26 mm and leaves 0.23 mm between pads at the 1.25 mm pitch,
    over JLC's 0.20 mm solder-mask bridge for 2 oz. J5 (motor NTC): 0.25 -> 0.30 mm."""
    def widen(ref, size):
        for p in B.fp[ref].Pads():
            if p.GetDrillSizeX() == 0:
                continue
            s = p.GetSize(pcbnew.F_Cu)
            ox, oy = s.x, s.y     # copy: GetSize returns a reference that SetSize overwrites
            new = pcbnew.VECTOR2I(max(ox, pcbnew.FromMM(size[0])), max(oy, pcbnew.FromMM(size[1])))
            p.SetSize(pcbnew.F_Cu, new)
            print(f"fab_rings: {ref}.{p.GetNumber()} {pcbnew.ToMM(ox):.3f} x {pcbnew.ToMM(oy):.3f} -> "
                  f"{pcbnew.ToMM(new.x):.3f} x {pcbnew.ToMM(new.y):.3f}, drill {pcbnew.ToMM(p.GetDrillSizeX()):.3f}")
    widen("J3", (1.02, 1.4))
    widen("J4", (1.02, 1.4))
    j5 = next(p for p in B.fp["J5"].Pads() if p.GetDrillSizeX() > 0)
    d = pcbnew.ToMM(j5.GetDrillSizeX())
    widen("J5", (d + 0.6, d + 0.6))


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
                           (135.7, 118.4), (136.65, 117.7), (137.55, 116.6)], priority=3, thermal=False,
           name="PHA_F")   # (137.55, 116.6) keeps the chamfer 3.0 mm from the (134.5, 115.5) screw
    # (NE corner chamfered so LSC can reach RS3.1 at full pad width, as LSA reaches RS1.1)
    B.zone("PHB", "F.Cu", [(147.55, 115.55), (151.35, 115.55), (151.35, 117.25), (153.0, 117.25), (153.9, 118.15),
                           (153.9, 122.7),
                           (153.3, 122.7), (153.3, 127.8), (147.75, 127.8), (147.75, 122.75), (148.4, 122.75),
                           (148.4, 116.9), (147.55, 116.9)], priority=3, thermal=False, name="PHB_F")
    B.zone("PHC", "F.Cu", [(157.6, 115.55), (161.35, 115.55), (161.35, 117.25), (162.5, 117.25), (163.4, 117.7),
                           (164.3, 118.5), (164.3, 127.8), (153.8, 127.8), (153.8, 122.7), (158.0, 122.7),
                           (158.0, 116.95), (157.6, 116.95)], priority=3, thermal=False, name="PHC_F")
    # ---- F.Cu: low-side source copper (shunt top) and phase B's grounded source
    # Shunts RS1 / RS3 (Bourns CSS2H-2512, 2-terminal) at (145 / 155, 112.6), rot 90: low-side solder pad y 114.3-116.1,
    # GND pad y 109.1-110.9, Kelvin taps on the inner pad edges (east side). The pours meet each solder pad only on
    # its outer half and a pour keep-out fills the gap between the pads, so no load current flows past a tap.
    B.zone("LSA", "F.Cu", [(143.2, 115.2), (146.85, 115.2), (146.85, 116.75), (145.55, 116.75), (145.55, 122.4),
                           (142.4, 122.4), (142.4, 118.75), (143.5, 118.75), (143.5, 117.0), (143.2, 117.0)],
           priority=3, thermal=False, name="LSA_F")
    B.zone("LSC", "F.Cu", [(153.35, 115.2), (156.9, 115.2), (156.9, 116.9), (157.65, 116.9), (157.65, 121.35),
                           (154.2, 121.35), (154.2, 118.1), (153.35, 117.25)], priority=3, thermal=False,
           name="LSC_F")
    for cx in (145.0, 155.0):
        B.keepout("F.Cu", [(cx - 1.75, 110.95), (cx + 1.75, 110.95), (cx + 1.75, 114.25), (cx - 1.75, 114.25)],
                  tracks=False, vias=False, pours=True)
    # ... doubled on the inner layers (F.Cu alone was a 2 mm, 70 um neck at 80 A): LSA on In2 and In3, LSC on In2
    # (In3 carries the GLC / SPC / TEMP_FET lanes there), tied by 0.6/0.3 vias at the shunt end and the FET end
    for lay in ("In2.Cu", "In3.Cu"):
        B.zone("LSA", lay, [(143.4, 116.9), (145.5, 116.9), (145.5, 121.85), (143.4, 121.85)], priority=3,
               thermal=False, name="LSA_" + lay[:3])
    B.zone("LSC", "In2.Cu", [(154.2, 113.6), (157.2, 113.6), (157.2, 121.3), (154.2, 121.3)], priority=3,
           thermal=False, name="LSC_In2")
    for x, y in ((144.3, 117.4), (145.0, 117.4), (143.85, 118.5), (143.85, 119.5), (143.85, 120.5),
                 (143.85, 121.5)):
        B.via("LSA", x, y)
    for x, y in ((155.0, 117.2), (156.2, 117.25), (156.0, 119.0), (156.0, 120.2)):
        B.via("LSC", x, y)
    B.zone("GND", "F.Cu", [(145.95, 117.15), (148.1, 117.15), (148.1, 122.45), (145.95, 122.45)],
           priority=3, thermal=False, name="GND_Q4")
    B.zone("GND", "F.Cu", [(143.3, 106.3), (146.9, 106.3), (146.9, 109.6), (143.3, 109.6)],
           priority=3, thermal=False, name="GND_RS1")
    B.zone("GND", "F.Cu", [(153.3, 106.3), (156.9, 106.3), (156.9, 109.6), (153.3, 109.6)],
           priority=3, thermal=False, name="GND_RS3")
    # ---- In4: VBUS plane from the Micro-Fits to the bridge, phase copper under the FETs
    B.zone("VBUS", "In4.Cu", [(125.5, 94.4), (140.55, 94.4), (140.55, 102.0), (145.0, 102.0), (145.0, 104.4),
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
    # D5 at J2 (review 13 Dec 2026, F3a): J2 is masked from the coating, and inside its courtyard the VBUS pours sat
    # 0.2 mm from the GND fills. A clearance rule cannot single out this stretch (each pour is one object), so these
    # pour-only keep-outs (tracks and vias allowed) hold the GND fill 0.62 mm off the VBUS_FA / VBUS_B outlines there.
    # The north strips reach y 108.56, into the VBUS outlines: J2's GND pins (y 107.0) stick into them, the 0.6 mm
    # rule moats the VBUS fill off those pins to y 108.54, and without the keep-out the GND fill filled that moat
    # and sat 0.2 mm from VBUS again. The pins still reach the GND fill north of the strip and the inner planes.
    B.keepout("F.Cu", [(126.58, 107.28), (132.91, 107.28), (132.91, 108.56), (127.2, 108.56), (127.2, 111.8),
                       (130.0, 111.8), (132.5, 112.6), (132.91, 112.6), (132.91, 113.22), (132.3, 113.22),
                       (129.9, 112.42), (126.58, 112.42)], tracks=False, vias=False, pours=True)
    for y0, y1 in ((107.23, 108.56), (109.95, 110.57)):
        B.keepout("B.Cu", [(126.21, y0), (132.84, y0), (132.84, y1), (126.21, y1)], tracks=False, vias=False,
                  pours=True)
    # ---- via arrays (0.8/0.4): VBUS F <-> In4 <-> B, phase F <-> In4, ground ends -> In1
    V8 = dict(d=0.8, drill=0.4)
    # VBUS row under the HS tabs; gaps left at x 140.3-148.6, 152.4-155 and 157.6-159.6 for the gate lanes
    # (channels A, B1, B2, C), and at x 162.4-163.6 for the phase C gate lane.
    # Pitch 1.5 mm (and the second row 1.5 mm away): each 0.8 mm via clears In1 by 0.2 mm (60 V class), so at
    # 1.0 mm pitch the antipads merged into slots across the commutation loop; 1.5 mm leaves 0.3 mm In1 webs.
    for x in (132.9, 134.4, 135.9, 137.4, 138.9, 149.0, 150.5, 152.0, 160.0, 161.5, 164.0, 165.5, 167.0):
        B.via("VBUS", x, 109.7, **V8)
    for x in (135.0, 138.0, 150.0, 165.0):
        B.via("VBUS", x, 108.2, **V8)
    # phase F <-> In4 rows under the high-side sources, also at 1.5 mm pitch
    for net, xs in (("PHA", (137.3, 138.8, 140.3)), ("PHB", (148.6, 150.1, 151.6)), ("PHC", (158.25, 159.75, 161.25))):
        for x in xs:
            B.via(net, x, 117.36, **V8)
    for y in (119.0, 120.0, 121.0, 122.0):
        B.via("PHA", 135.9, y, **V8)
        B.via("PHB", 153.6, y - 0.5, **V8)
        B.via("PHC", 163.7, y - 0.4, **V8)
    # shunt ground ends: vias north of the GND pad only (south of it is the Kelvin gap; the bottom VBUS strip runs
    # under the pad), clear of the Kelvin lanes at x 143.73 / 154.05 on In2 / In3
    for x, y in ((144.7, 106.9), (145.5, 106.9), (146.3, 106.9), (145.1, 106.1), (145.9, 106.1)):   # RS1
        B.via("GND", x, y, **V8)
    for x, y in ((155.4, 106.9), (156.2, 106.9), (155.0, 106.1), (155.8, 106.1)):                  # RS3
        B.via("GND", x, y, **V8)
    for y in (118.2, 119.15, 120.1, 121.05):   # phase B low-side source -> In1, 0.8/0.4 west of the pins ...
        B.via("GND", 146.15, y, **V8)
    for y in (118.83, 120.1, 121.37):            # ... and 0.6/0.3 between pins and tab
        B.via("GND", 148.05, y)
    for x in (131.9, 135.0, 138.0, 150.0, 162.0, 165.0):   # DC-link capacitor ground ends -> In1
        B.via("GND", x, 105.72, **V8)
    # 100 nF commutation caps: solid pads, each GND end with its own via (thermal spokes and fill alone were
    # 0.4 mm wide); phase B's C26 sits on the bottom VBUS strip, its GND pad to a via in RS1's Kelvin gap (the
    # via's F.Cu ring is inside the pour keep-out, so it does not reach the shunt's GND pad on top)
    B.solid("C22", "C26", "C30")
    for ref, x, y, side in (("C22", 140.85, 105.62, "F.Cu"), ("C30", 157.5, 105.62, "F.Cu")):
        B.via("GND", x, y, d=0.45, drill=0.2)
        B.trk("GND", [(ref, "2"), (x, y)], 0.3, side)
    B.via("GND", 145.2, 112.6)
    B.trk("GND", [("C26", "2"), (145.2, 112.6)], 0.3, "B.Cu")
    # ---- drain-tab via arrays (block 01 sec. 9): 4 x 4 vias, 0.6/0.3 at 1.0 mm pitch, inside pad 5 of each FET with
    # centres >= 0.6 mm from the pad edge; epoxy filled and capped (board setup, below). High side VBUS (F.Cu tab,
    # In4 plane, the B.Cu bulk caps' VBUS pads), low side the phase (F.Cu tab, In4 phase copper, the snubber R's
    # pad). Q1's array sits 0.1 mm west of centre: the GHA / SHA lanes pass 0.2 mm east of it.
    for net, cx, cy in (("VBUS", 139.9, 112.45), ("VBUS", 150.0, 112.45), ("VBUS", 160.0, 112.45),
                        ("PHA", 138.95, 120.1), ("PHB", 151.05, 120.0), ("PHC", 161.05, 120.1)):
        for i in range(4):
            for j in range(4):
                B.via(net, round(cx - 1.5 + i, 3), round(cy - 1.5 + j, 3))
    # bulk caps C109 / C110 / C111: GND pads to vias south of the tabs
    for v in ((149.65, 115.2), (159.75, 115.2)):
        B.via("GND", *v, d=0.45, drill=0.2)
    B.trk("GND", [("C109", "2"), (149.65, 115.075), (149.65, 115.2)], 0.4, "B.Cu")
    B.trk("GND", [("C110", "2"), (149.65, 115.075)], 0.4, "B.Cu")
    B.trk("GND", [("C111", "2"), (159.75, 115.075), (159.75, 115.2)], 0.4, "B.Cu")


def gate_drive():
    r_gate.gate_drive(B)


def fiducials():
    """Three global fiducials per side (0.5 mm-pitch QFNs on top, WSON / TSSOP on the bottom), board-only parts,
    at the widest triangle of clear spots tools/fid_spots.py found (no pad within 1.6 mm, no track or via within
    1.3 mm, 4.5 mm from the screws)."""
    lib = os.path.join(os.path.dirname(os.path.dirname(sys.executable)), "share", "kicad", "footprints",
                       "Fiducial.pretty")
    spots = {"F": ((122.5, 99.8), (164.5, 78.8), (172.0, 113.3)), "B": ((125.0, 111.3), (156.0, 75.3), (172.0, 113.3))}
    n = 1
    for side, pts in spots.items():
        for x, y in pts:
            f = pcbnew.FootprintLoad(lib, "Fiducial_1mm_Mask2mm")
            f.SetFPID(pcbnew.LIB_ID("Fiducial", "Fiducial_1mm_Mask2mm"))
            f.SetReference(f"FID{n}")
            f.SetBoardOnly(True)
            f.SetExcludedFromBOM(True)
            f.Reference().SetVisible(False)
            B.b.Add(f)
            if side == "B":
                f.Flip(f.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
            f.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y)))
            n += 1


def models():
    """KiCad 10's stock footprints for these packages point at 3D files its library does not ship; use the shipped
    model of the same package outline (body and pins match; the exposed pad size differs slightly). J3 / J4
    (PicoBlade 53048 right-angle) have no stock model at all."""
    fix = {"U1": "Package_SO.3dshapes/HSOP-8-1EP_3.9x4.9mm_P1.27mm_EP2.41x3.1mm.step",
           "U4": "Package_DFN_QFN.3dshapes/QFN-40-1EP_6x6mm_P0.5mm_EP4.6x4.6mm.step"}
    for ref, path in fix.items():
        ms = B.b.FindFootprintByReference(ref).Models()
        for i in range(len(ms)):     # by index: iterating yields copies
            ms[i].m_Filename = "${KICAD10_3DMODEL_DIR}/" + path


def planes():
    """In1 solid GND reference plane; GND fill on every other layer at the lowest priority."""
    B.zone("GND", "In1.Cu", BOARD_BOX, priority=1, thermal=False, name="GND_In1")
    for layer in ("F.Cu", "In2.Cu", "In3.Cu", "In4.Cu", "B.Cu"):
        B.zone("GND", layer, BOARD_BOX, priority=0, thermal=True, name=f"GND_fill_{layer[:-3]}")


SECTIONS = [("placement", lambda: (placement(), r_mcu.place(B), r_pwr.place(B))), ("rings", fab_rings),
            ("power", power_stage), ("gate", gate_drive),
            ("mcu", lambda: r_mcu.route(B)),
            ("supplies", lambda: (r_pwr.route(B), r_pwr.sense(B))),
            ("planes", planes), ("fiducials", lambda: fiducials()), ("models", models),
            ("silk", lambda: silk.place_refs(B.b))]

for name, fn in SECTIONS:
    fn()
    if name in ("placement", "power", "gate", "mcu", "supplies"):
        # copper checkpoint (vibe-pcb kipcb): each routing stage only adds copper, so any pad pair it disconnects
        # prints CHECKPOINT-FAIL ... LOST
        B.checkpoint(name)
    if STOP == name:
        break

if not STOP:
    print("chamfered %d right-angle corners" % chamfer.chamfer_corners(B.b))
DRU = open(os.path.join(HERE, "rules.kicad_dru"), encoding="utf-8").read()
B.save(rules=DRU, fill=False)
stackup.write(os.path.join(HW, "better-md80.kicad_pcb"))
# Via protection (board setup): every via epoxy filled and copper capped, matching the fab order. Block 03 (vias in
# the bus-cap pads C116 / C119 / C120) and block 01 (the via-in-pad arrays in Q1-Q6's drain tabs) need it.
_pcb = os.path.join(HW, "better-md80.kicad_pcb")
_txt = open(_pcb, encoding="utf-8").read()
if "(capping no)" not in _txt or "(filling no)" not in _txt:
    sys.exit("board setup: via capping / filling entries not found")
open(_pcb, "w", encoding="utf-8", newline="\n").write(
    _txt.replace("(capping no)", "(capping yes)", 1).replace("(filling no)", "(filling yes)", 1))

# Save the board with its pours filled. The fill is done by kicad-cli (a pcbnew fill ignores .kicad_dru rules);
# without this step the board file, its 3D renders and anything that plots it show no pours at all.
if not STOP:
    import subprocess
    cli = os.path.join(os.path.dirname(sys.executable), "kicad-cli.exe" if os.name == "nt" else "kicad-cli")
    rep = os.path.join(HW, "review", "fill_drc.json")
    os.makedirs(os.path.dirname(rep), exist_ok=True)
    r = subprocess.run([cli, "pcb", "drc", "--refill-zones", "--save-board", "--severity-error", "--format", "json",
                        "-o", rep, os.path.join(HW, "better-md80.kicad_pcb")],
                       capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=1200)
    if not os.path.exists(rep):
        sys.exit("zone refill failed (kicad-cli exit %d): %s" % (r.returncode, (r.stderr or r.stdout)[-400:]))
    n = open(os.path.join(HW, "better-md80.kicad_pcb"), encoding="utf-8").read().count("(filled_polygon")
    print("zones refilled by kicad-cli and saved: %d filled polygons" % n)
    if n == 0:
        sys.exit("zone refill saved no filled polygons")
