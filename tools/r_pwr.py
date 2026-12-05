"""Supplies: 12 V buck U1 (LM5017, F.Cu), 5 V buck U2 (TPS62163, B.Cu), 3.3 V LDO U3 (B.Cu) and the rails out of them.

Layer use in the north half:
  In4    +12V lanes (L1 / C11 / C10 -> R6, C8, C12 / U2, and the gate driver's VM via) and a +5V pour from the
         LDO's input to J3.1, U6 VCC and the lane to J4.1 (the north half of In4 carried only GND fill before)
  In3    VBUS from the buck's input cap to the UVLO divider's top resistor
  B.Cu   U2 / L2 / C12 / C13 / U3 power loop, the SW12 feed to the ripple network, C7 (bootstrap)
U2 is turned so SW and VOS face L2 and VIN faces C12; MECH1's screw-head ring keeps copper off its west side.
"""
from rconst import VS, WE, WS


def place(B):
    mv = B.move
    mv("U2", 139.25, 84.5, 270, "B")     # VIN pins 2/3 north, SW (7) and VOS (6) south toward L2
    mv("C12", 141.9, 84.5, 270, "B")     # +12V pad north beside VIN
    mv("C10", 139.3, 77.6, 180, "B")     # +12V pad under L1's +12V pad
    mv("C7", 139.2, 79.85, 180, "B")     # bootstrap cap between C10 and the SW12 lane
    mv("R7", 144.0, 82.2, 270, "F")      # FB pad north (in line with R6 / C9 FB pads), GND pad south to U1's pad
    mv("C8", 146.0, 86.0, 180, "F")      # RIPL pad east toward R8, +12V pad west over its via
    mv("R3", 146.8, 89.4, 180, "F")      # VBUS pad east (via to In3 just south of it, off the pad), UVLO west
    mv("R4", 142.85, 89.4, 270, "F")     # UVLO pad north
    mv("R5", 144.25, 87.65, 90, "F")     # LM5017 RON resistor (to VIN): RON pad north, VBUS pad south
    mv("C3", 143.6, 80.05, 0, "B")       # LM5017 VCC cap, north of the SW12 lane, east of the +12V via
    mv("C70", 161.75, 84.0, 90, "F")     # U6 VCC decoupling, +5V pad south onto U6's VCC via, east of the SWD lanes
    mv("C71", 143.9, 100.0, 90, "B")     # encoder supply decoupling beside R81
    mv("C74", 168.0, 97.0, 270, "B")     # U8 supply decoupling, fed under U8


def route(B):
    w = WS
    # ---- 12 V buck switch node: U1.8 -> L1.1 (F.Cu), via to C7 and the ripple network (B.Cu, north of U2)
    B.trk("SW12", [("U1", "8"), (138.6, 80.4), ("L1", "1")], 0.6)
    B.trk("SW12", [(138.6, 80.4), (137.0, 80.8)], 0.3)
    B.via("SW12", 137.0, 80.8, **VS)
    B.trk("SW12", [(137.0, 80.8), ("C7", "2")], 0.25, "B.Cu")
    B.trk("SW12", [(137.0, 80.8), (137.1, 80.9), (144.6, 80.9), (144.9, 81.2), (144.9, 84.6)], 0.2, "B.Cu")
    B.via("SW12", 144.9, 84.6, **VS)
    B.trk("SW12", [(144.9, 84.6), ("R8", "1")], 0.2)
    # LM5017 VCC (pin 6): a via just north of the pin row between pins 6 and 5, then C3 on B.Cu north of the
    # SW12 lane
    B.trk("VCC12", [("U1", "6"), (141.135, 80.3), (141.6, 80.0)], 0.2)
    B.via("VCC12", 141.6, 80.0, **VS)
    B.trk("VCC12", [(141.6, 80.0), ("C3", "1")], 0.25, "B.Cu")
    # bootstrap: U1.7 -> via between L1 and U1 -> C7.1 (B.Cu)
    B.trk("BST12", [("U1", "7"), (140.35, 80.25)], 0.25)
    B.via("BST12", 140.35, 80.25, **VS)          # 0.2 mm (60 V class) south of L1's +12V pad
    B.trk("BST12", [(140.35, 80.25), ("C7", "1")], 0.25, "B.Cu")

    # ---- +12V: L1.2 / C11 (F.Cu) and C10 (B.Cu) meet at via E1; In4 lanes to R6 (E2), C12 / U2 (E3), C8 (E4)
    # and the gate driver's VM via (XI, 140.9 / 96.05)
    B.trk("+12V", [("L1", "2"), (142.05, 79.375), ("C11", "1")], 0.6)
    B.via("+12V", 142.05, 79.2)
    B.trk("+12V", [(142.05, 79.2), ("C10", "1")], 0.6, "B.Cu")
    # (x 143.6 keeps 0.2 mm, the HV class clearance, from the SW12 via at 144.3 / 84.6)
    B.trk("+12V", [(142.05, 79.2), (143.6, 80.75), (143.6, 83.55), (145.55, 83.5)], 0.4, "In4.Cu")
    B.trk("+12V", [(143.6, 83.55), (143.4, 83.6)], 0.4, "In4.Cu")
    B.trk("+12V", [(143.6, 83.55), (143.6, 87.0), (145.52, 87.0)], 0.4, "In4.Cu")
    B.trk("+12V", [(143.6, 87.0), (141.4, 87.0), (141.4, 93.0), (140.9, 93.5), (140.9, 96.05)], 0.4, "In4.Cu")
    # (east of the SW12 lane's B.Cu drop at x 144.9)
    B.via("+12V", 145.55, 83.5)
    B.trk("+12V", [(145.55, 83.5), ("R6", "1")], 0.25)
    B.via("+12V", 143.4, 83.6)
    B.trk("+12V", [(143.4, 83.6), ("C12", "1")], 0.4, "B.Cu")
    B.via("+12V", 145.52, 87.0)
    B.trk("+12V", [(145.52, 87.0), ("C8", "2")], 0.25)
    B.trk("+12V", [("U2", "2"), (139.0, 82.8), (141.5, 82.8), ("C12", "1")], 0.4, "B.Cu")
    B.trk("+12V", [("U2", "3"), (139.5, 82.8)], 0.3, "B.Cu")

    # ---- U1 feedback, ripple injection, RON, UVLO (F.Cu)
    B.trk("FB12", [("U1", "5"), (143.3, 81.3), ("R7", "1"), ("R6", "2"), ("C9", "2")], w)
    B.trk("GND", [("R7", "2"), (143.5, 83.0), (142.75, 83.0)], 0.25)
    B.no_pour("R7", {"2"})      # on its trace to U1's pad only, like pad 1 (avoids tombstoning)
    B.trk("RIPL12", [("C9", "1"), (146.6, 83.3), ("R8", "2"), ("C8", "1")], 0.2)
    # LM5017 RON: U1.4 -> R5 (north pad) -> R5 VBUS pad -> via just west of it (north of the UVLO lane, west of
    # U3's bottom-side pads) -> In3 stub to the VBUS lane
    B.trk("RON12", [("U1", "4"), (142.405, 87.2), ("R5", "2")], 0.2)
    B.trk("VBUS", [("R5", "1"), (143.6, 87.95)], 0.25)
    B.via("VBUS", 143.6, 87.95, **VS)
    B.trk("VBUS", [(143.6, 87.95), (143.6, 89.45)], 0.3, "In3.Cu")
    # the LDO's GND pin sits in a pocket the fills cannot reach: its own via (beside U3.2's pad, not in it: a via in
    # the pad wicks solder)
    B.via("GND", 145.95, 87.59, **VS)
    B.trk("GND", [(145.95, 87.59), ("U3", "2")], 0.3, "B.Cu")
    # U1's exposed pad: solid, two vias to In1 east of U2 (under it on the bottom); U1's input cap C5 its own via
    B.solid("U1", pads={"9"})
    for y in (83.95, 84.95):
        B.via("GND", 140.75, y, **VS)
    B.via("GND", 140.53, 90.1, **VS)
    B.trk("GND", [("C5", "2"), (140.53, 90.1)], 0.3)
    # C15's GND pad is boxed in by U3, R40 and the +5V via: its own via
    B.via("GND", 148.3, 86.9, **VS)
    B.trk("GND", [(148.3, 86.9), ("C15", "2")], 0.3, "B.Cu")
    B.trk("UVLO12", [("U1", "3"), (141.135, 87.95), (142.75, 87.95), ("R4", "1"), (143.3, 89.37), (145.5, 89.37),
                     ("R3", "2")], w)

    # ---- VBUS: U1 VIN, C5, C6, C42 on F.Cu, into the In4 VBUS plane at C42 and D1; In3 lane to R3's top end
    B.trk("VBUS", [("U1", "2"), (139.865, 87.75), ("C5", "1"), ("C6", "1"), ("C42", "1")], 0.5)
    B.trk("VBUS", [("C42", "1"), (133.6, 93.8), (133.6, 94.9)], 0.5)
    B.via("VBUS", 133.6, 94.9)
    # TVS D1 (51.6 A clamp): four 0.6/0.3 vias into the In4 VBUS plane, two each side of its VBUS pad
    for x, y in ((133.6, 101.5), (133.6, 102.4), (138.4, 101.7), (138.4, 102.6)):
        B.trk("VBUS", [("D1", "1"), (x, y)], 0.6)
        B.via("VBUS", x, y)
    B.zone("VBUS", "F.Cu", [(133.0, 100.95), (139.0, 100.95), (139.0, 103.2), (138.2, 104.0), (133.0, 104.0)],
           priority=3, thermal=False, name="VBUS_D1")
    B.trk("VBUS", [("C5", "1"), (139.9, 89.45)], 0.4)
    B.via("VBUS", 139.9, 89.45)
    # (a 0.45 via just south of R3's pad, not in it; the divider draws microamps)
    B.trk("VBUS", [(139.9, 89.45), (147.325, 89.45), (147.325, 90.15)], 0.3, "In3.Cu")
    B.via("VBUS", 147.325, 90.15, **VS)
    B.trk("VBUS", [(147.325, 90.15), ("R3", "1")], 0.3)

    # ---- 5 V buck loop (B.Cu): U2 SW -> L2.1, VOS -> L2.2, L2.2 -> C13 -> LDO input pins and C14
    B.trk("SW5", [("U2", "7"), (139.0, 86.2), ("L2", "1")], 0.3, "B.Cu")
    B.trk("+5V", [("U2", "6"), (139.5, 86.0), ("L2", "2")], 0.3, "B.Cu")
    B.trk("+5V", [("L2", "2"), ("C13", "1"), ("U3", "3")], 0.5, "B.Cu")
    B.trk("+5V", [("U3", "3"), (144.55, 89.5), (146.45, 89.5), ("U3", "1")], 0.3, "B.Cu")
    B.trk("+5V", [(145.02, 89.5), ("C14", "1")], 0.3, "B.Cu")
    # +5V into the In4 pour beside the LDO; pour out to J3.1 (through-hole), U6 VCC (via V5U) and C70
    B.via("+5V", 147.3, 88.3)
    B.trk("+5V", [("U3", "1"), (147.3, 88.3)], 0.3, "B.Cu")
    # The pour is notched (x 149.6-153.0, y > 83.4) under the bottom-side encoder / SPI3 / nFAULT lanes and ends at
    # y 87.0 east of them, so those lanes and the AUX GPIO lanes run over In4 GND fill without crossing a pour edge;
    # the two halves join north of y 83.4, where no bottom lane runs.
    B.zone("+5V", "In4.Cu", [(144.0, 75.0), (163.0, 75.0), (163.0, 87.0), (153.0, 87.0), (153.0, 83.4),
                             (149.6, 83.4), (149.6, 88.6), (144.0, 88.6)], priority=2, thermal=True, name="P5V_In4")
    # U6 VCC via; C70 stays on top (a bottom-side cap across U6 pins 2 / 3 overlaps U6's courtyard or puts +5V
    # inside MECH1's (165.5, 84.5) screw-head ring)
    B.via("+5V", 162.45, 85.2, **VS)
    B.trk("+5V", [(162.45, 85.2), ("U6", "3")], 0.3, "B.Cu")
    B.trk("+5V", [("C70", "1"), (162.45, 85.2)], 0.25)
    # J4.1 (+5V for the AUX2 port): In4 lane east of MECH1's hole, down the east side
    B.trk("+5V", [(162.45, 85.2), (163.9, 86.65), (166.9, 86.65), (167.2, 86.95), (167.2, 101.4), (168.4, 102.6),
                  ("J4", "1")], 0.3, "In4.Cu")

    # ---- +3V3 south of U5: the In4 lane from U5 pin 24's via (r_mcu) ends at U7 / R81 / C71
    B.via("+3V3", 148.3, 100.6, **VS)
    B.trk("+3V3", [(148.3, 100.6), (148.3, 100.0), ("U7", "11"), ("R81", "1"), ("C71", "1")], 0.2, "B.Cu")
    B.trk("ENC_V3", [("U7", "12"), ("R81", "2")], 0.2, "B.Cu")
    # U8 decoupling C74 under U8 from U8.1
    B.trk("+3V3", [("U8", "1"), (168.0, 92.505), (168.0, 96.3), ("C74", "1")], 0.25, "B.Cu")
    B.via("GND", 168.65, 97.13, **VS)                      # C74's own return via
    B.trk("GND", [("C74", "2"), (168.65, 97.13)], 0.3, "B.Cu")
    B.solid("C74", pads={"2"})


def sense(B):
    """Analog lines south of U5: VBUS sense divider, FET / motor NTCs, +3V3A to R79 and U4's AREF, and the
    DNP snubbers. The two NTC lines run on In3 down channel C (x 157.6-159.6, free of DC-link vias)."""
    w = WS
    # VBUS for the sense divider and the DC-link caps beside it (B.Cu)
    B.trk("VBUS", [("C108", "1"), ("R1", "1")], 0.4, "B.Cu")
    # C108 to the B.Cu bus caps between C120's and C121's GND pads; C26 to its DC-link via; C30 to C105 (F.Cu)
    B.trk("VBUS", [("C108", "1"), (159.0, 104.6), (159.0, 108.2), ("C121", "1")], 0.6, "B.Cu")
    B.trk("VBUS", [(161.0, 109.7), ("C26", "1")], 0.6, "B.Cu")
    B.trk("VBUS", [("C30", "1"), ("C105", "1")], 0.6)
    # VBUS_SENSE: pin 11's via under U5 -> In2 east under U5 (y 97.6), south between the bottom and right rings
    # -> via at R1.2 (x 162.35 clears the TEMP_MOTOR via at 161.75 / 101.6)
    B.trk("VBUS_SENSE", [(155.4, 96.75), (156.25, 97.6), (161.5, 97.6), (162.35, 98.45), (162.35, 102.4)], w,
          "In2.Cu")
    B.via("VBUS_SENSE", 162.35, 102.4, **VS)
    B.trk("VBUS_SENSE", [(162.35, 102.4), ("R1", "2"), ("R2", "1"), ("C4", "1")], 0.2, "B.Cu")
    # FET NTC: R33.2 / C32.1 -> via -> In3 down channel C, west under the FETs south of the PHB via column,
    # via beside TH1.1
    # C32's GND pad sits in an F.Cu pocket walled by the +3V3A cap row and the NTC parts: own via
    B.via("GND", 156.1, 101.9, **VS)
    B.trk("GND", [("C32", "2"), (156.1, 101.9)], 0.3)
    B.via("TEMP_FET", 158.35, 100.85, **VS)
    B.trk("TEMP_FET", [("R33", "2"), (158.35, 100.85)], 0.2)
    # J10-J12 are plated through: the lane stays north of their pads (y 123.3) and south of the PHB via column
    # (153.6 / 121.5), then rises between the GND via (148.05 / 121.37) and the GLB vias (y 122.9)
    B.trk("TEMP_FET", [(158.35, 100.85), (158.5, 101.0), (158.5, 115.8), (157.5, 116.8), (157.5, 122.8),
                       (148.8, 122.8), (148.2, 122.2), (144.9, 122.2)], w, "In3.Cu")
    B.via("TEMP_FET", 144.9, 122.2, **VS)
    B.trk("TEMP_FET", [(144.9, 122.2), ("TH1", "1")], 0.2, "B.Cu")
    # motor NTC: R80.1 / R79.2 -> via -> In3 south past GHC's vias, between MECH1's (165.5, 115.5) hole and the
    # PHC via column, into J5.1 (through-hole)
    B.via("TEMP_MOTOR_C", 163.3, 102.0, **VS)
    B.trk("TEMP_MOTOR_C", [("R79", "2"), (163.3, 102.0)], 0.2)
    B.trk("TEMP_MOTOR_C", [(163.3, 102.0), (163.3, 117.9), (165.43, 117.9), ("J5", "1")], w, "In3.Cu")
    # +3V3A: R79.1 (motor NTC pull-up) -> via -> B.Cu along y 101.0 (between R77 and R1 / R2) -> via -> R33.1
    B.trk("+3V3A", [("R79", "1"), (165.2, 101.9)], w)
    B.via("+3V3A", 165.2, 101.9, **VS)
    B.trk("+3V3A", [(165.2, 101.9), (164.3, 101.0), (159.0, 101.0)], w, "B.Cu")
    B.via("+3V3A", 159.0, 101.0, **VS)     # on the VDDA trunk from U5 pins 20 / 21 (r_mcu)
    # +3V3A to the DRV8353 AREF via (XA 148.95 / 98.05): B.Cu under U7's body, east of C50's GND via, along
    # y 102.55 south of U7, via beside C108, F.Cu to C16.1
    B.trk("+3V3A", [(148.95, 98.05), (149.6, 98.7), (150.75, 99.85), (150.75, 102.55), (154.6, 102.55),
                    (154.75, 102.4)], w, "B.Cu")
    B.via("+3V3A", 154.75, 102.4, **VS)   # east of the SNC Kelvin lane (In3, x 154.25)
    B.trk("+3V3A", [(154.75, 102.4), (155.5, 102.4), ("C16", "1")], w)
    # MCU analog / VDD cap row (C16 C66 C65 C17 C61): its own GND vias straight to In1, so the ADC reference's
    # return does not run through the DC-link capacitors' ground copper 0.5 mm south of it
    for refs, x, y in ((("C16", "C66"), 156.55, 105.03), (("C65",), 157.5, 105.13), (("C17",), 159.85, 104.88),
                       (("C61",), 160.55, 105.03)):
        B.via("GND", x, y, **VS)
        for ref in refs:
            B.trk("GND", [(ref, "2"), (x, y)], 0.25)
    # DNP snubbers: phase via -> R3x -> C2x (B.Cu)
    for ph, r, c, v in (("PHA", "R30", "C23", (138.8, 117.36)), ("PHB", "R31", "C27", (150.1, 117.36)),
                        ("PHC", "R32", "C31", (159.75, 117.36))):
        B.trk(ph, [v, (r, "1")], 0.4, "B.Cu")
        B.trk("SNUB" + ph[-1], [(r, "2"), (c, "1")], 0.4, "B.Cu")
