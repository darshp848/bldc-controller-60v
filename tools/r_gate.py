"""Gate drive: DRV8353 (U4, F.Cu, rot 0 at 145.0, 97.3) to the six FETs and both shunts.

Escapes: pins 1-10 (left column) to two via columns at x 140.2 (outer) / 140.9 (inner); pins 13-17 (bottom row) to
vias at y 101.2 / 101.9; pins 18-20 on F.Cu to vias (GLC, SPC) or straight to the RS3 Kelvin pad (SNC).
Lanes through the DC-link via band (y 104-113):
  channel A  x 141.4-144.3: In2 GHA 141.9, GLA 142.6; In3 SHA 141.9
  channel B1 x 146.7-148.6: In2 SPA 147.05, GLB 147.75
  channel B2 x 152.4-155.0: In2 GHB 152.85; In3 SHB 152.85, GLC 153.5, SPC 154.05
  channel C  x 157.6-159.6: In2 GHC 158.1, SHC 158.9, then east under Q5
In2 lanes from the bottom-row vias drop, then turn right: the leftmost via drops deepest, so no two cross.
Gate resistors sit on B.Cu between a lane via and a via at the FET gate pin.
"""
from rconst import VS, WE, WG, WK, U4p


def gate_drive(B):
    B.solid("U4", pads={"11", "12", "25", "39", "41"})
    # HV nets keep 0.15 mm (not 0.2) inside the 0.5 mm-pitch fan-out: rules.kicad_dru selects this area by name
    B.rule_area("FINEPITCH_U4", "*", [(138.9, 93.5), (148.6, 93.5), (148.6, 104.5), (138.9, 104.5)])

    # ---- GND pins and the exposed pad (7 vias to In1)
    B.trk("GND", [U4p(11), (142.75, 99.6), (143.0, 99.35)], WE)
    B.trk("GND", [U4p(12), (143.25, 99.3)], WE)
    B.trk("GND", [U4p(39), (143.25, 95.3)], WE)
    B.trk("GND", [U4p(25), (147.0, 97.55)], WE)
    for x, y in ((143.6, 96.0), (143.6, 97.0), (144.6, 97.0), (143.6, 98.0), (144.6, 98.0), (145.6, 98.0)):
        B.via("GND", x, y)

    # ---- top-row supply pins: DVDD and VGLS caps on F
    B.trk("DVDD", [U4p(38), (143.75, 92.7)], 0.2)                            # ends inside C46.1
    B.trk("VGLS", [U4p(40), (142.75, 94.1), (141.6, 94.1), (141.1, 93.6), (141.1, 93.0)], 0.2)   # into C45.1
    # their GND pads join on top and return through a via into C78's GND pad (B.Cu), south of both, clear of R8's
    # SW pad and of the In3 +16V lane (x 141.4)
    B.trk("GND", [("C45", "2"), (141.55, 91.175), (142.35, 91.975)], 0.25)
    B.trk("GND", [("C46", "2"), (142.35, 93.3), (142.5, 93.45)], 0.25)

    # ---- left column: charge pump on F to C43; pins 3-9 to the via columns
    B.trk("CPL", [U4p(1), (141.62, 95.05), (139.37, 92.8)], WE)           # into C43.2's centre (F2, 13 Dec 2026)
    B.trk("CPH", [U4p(2), (140.8, 95.55), (138.1, 92.85)], WE)            # into C43.1
    XO, XI = 140.2, 140.9
    for n, net, x in ((3, "+16V", XI), (4, "VDRAIN", XO), (5, "VCP", XI), (6, "GHA", XO), (7, "PHA", XI),
                      (8, "GLA", XO), (9, "SPA", XI)):
        y = 95.05 + 0.5 * (n - 1)
        B.trk(net, [U4p(n), (x, y)], WE)
        B.via(net, x, y, **VS)
    # SNA: F.Cu to a via north of the shunt, In3 down over SPA (In2) as a stacked Kelvin pair, east under the shunt's
    # gap to a via beside its tap on the GND pad's inner edge
    # (the via sits south of GLB's In2 corner at 143.75 / 104.65 and east of SPA's In2 jog)
    B.trk("SNA", [U4p(10), (141.55, 99.55), (141.1, 100.0), (141.1, 104.6), (143.18, 104.6), (143.73, 105.15)], WK)
    B.via("SNA", 143.73, 105.15, **VS)
    B.trk("SNA", [(143.73, 105.15), (143.73, 112.0), (146.3, 112.0)], WK, "In3.Cu")
    B.via("SNA", 146.3, 112.0, **VS)
    B.trk("SNA", [(146.3, 112.0), ("RS1", "3")], WK)
    # VM (pin 3) caps on B.Cu (block 02: C40 / C77 / C78 10 uF 1206, C41 100 nF, C11 1 uF): pin 3's via -> C41 ->
    # C78 -> C11 -> C40, and C11 on to the 16 V feedback divider's top (C8 / R6, r_pwr); C77 is at L1 (r_pwr)
    B.trk("+16V", [(XI, 96.05), (XI, 95.4), (140.35, 94.85), ("C41", "1")], 0.3, "B.Cu")
    B.trk("+16V", [("C41", "1"), (139.0, 94.0)], 0.3, "B.Cu")
    B.trk("+16V", [("C78", "1"), ("C11", "1"), (136.6, 93.225), (136.2, 93.625), ("C40", "1")], 0.4, "B.Cu")
    B.trk("+16V", [("C8", "2"), (137.12, 92.745), ("C11", "1")], 0.25, "B.Cu")
    B.trk("+16V", [("R6", "1"), (135.925, 90.9), (136.4, 91.375), ("C8", "2")], 0.25, "B.Cu")
    B.via("GND", 137.6, 95.6, **VS)                        # C11 return (D1's GND pad above)
    B.trk("GND", [("C11", "2"), (137.6, 95.6)], 0.3, "B.Cu")
    B.via("GND", 142.5, 93.45, **VS)                       # C78 return (between C45 / C46 and U4's top row)
    B.trk("GND", [("C78", "2"), (142.5, 93.45)], 0.4, "B.Cu")
    B.trk("VCP", [(XI, 97.05), ("C44", "1")], WE, "B.Cu")
    # VDRAIN filter (B.Cu, west of the via columns): pin 4's via -> C44 (VCP cap) -> R82 (1 ohm to VBUS,
    # whose VBUS end joins TVS D1's east via) and C76 (47 nF to GND); one GND via serves C76 and C40
    # (In3 under C41 / K1, then a via east of TVS D1's GND pad)
    B.trk("VDRAIN", [(XO, 96.55), (137.95, 96.2)], 0.2, "In3.Cu")
    B.via("VDRAIN", 137.95, 96.2, **VS)
    B.trk("VDRAIN", [(137.95, 96.2), ("C44", "2")], 0.25, "B.Cu")
    B.trk("VDRAIN", [("C44", "2"), (137.625, 97.6), ("R82", "2"), (137.625, 101.825), ("C76", "1")], 0.25, "B.Cu")
    B.trk("VBUS", [("R82", "1"), (138.4, 101.7)], 0.3, "B.Cu")
    B.via("GND", 135.65, 97.95, **VS)
    B.via("GND", 138.25, 95.43, **VS)                       # C41 (VM 100 nF) return
    B.trk("GND", [("C41", "2"), (138.25, 95.43)], 0.25, "B.Cu")
    B.trk("GND", [("C40", "2"), (135.65, 97.95), ("C76", "2")], 0.3, "B.Cu")

    # ---- phase A lanes
    # (GHA / SHA at x 142.1 pass 0.2 mm east of Q1's drain-tab via array)
    B.trk("GHA", [(XO, 97.55), (139.3, 98.45), (139.3, 101.0), (142.1, 103.8), (142.1, 113.95), (142.4, 114.25),
                  (142.82, 114.25)], WG, "In2.Cu")
    B.trk("GLA", [(XO, 98.55), (139.9, 98.85), (139.9, 100.6), (142.6, 103.3), (142.6, 113.0), (142.82, 113.3)],
          WG, "In2.Cu")
    # SPA on In2 directly under SNA (F.Cu, x 143.73) down to the shunt, then south of RS1's GND vias to its pad's
    # via: the Kelvin pair encloses no more area than phase C's
    B.trk("SPA", [(XI, 99.05), (XI, 100.3), (143.2, 102.6), (143.2, 105.35), (143.73, 105.88), (143.73, 113.2),
                  (146.3, 113.2)], WK, "In2.Cu")
    B.trk("PHA", [(XI, 98.05), (141.5, 98.65), (141.5, 101.0), (142.1, 101.6), (142.1, 116.8), (141.54, 117.36), (140.3, 117.36)],
          WG, "In3.Cu")
    B.via("GHA", 142.82, 114.25, **VS)
    B.via("GLA", 142.82, 113.3, **VS)
    B.via("SPA", 146.3, 113.2, **VS)
    B.trk("SPA", [(146.3, 113.2), ("RS1", "2")], WK)
    B.trk("GHA", [(142.82, 114.25), ("R20", "1")], WG, "B.Cu")
    B.trk("GHA_G", [("R20", "2"), (142.75, 116.5)], WG, "B.Cu")
    B.via("GHA_G", 142.75, 116.5, **VS)
    B.trk("GHA_G", [(142.75, 116.5), ("Q1", "4")], WG)
    B.trk("GLA", [(142.82, 113.3), ("R21", "1")], WG, "B.Cu")
    # (GLA_G keeps 0.2 mm west of the LSA via below RS1 at (144.25, 116.56))
    B.trk("GLA_G", [("R21", "2"), (143.85, 114.93), (143.5, 115.28), (143.5, 116.8), (142.9, 117.4)], WG, "B.Cu")
    B.via("GLA_G", 142.9, 117.4, **VS)
    B.trk("GLA_G", [(142.9, 117.4), ("Q2", "4")], WG)

    # ---- bottom row, pins 13-17: vias at y 101.2 (GLB, GHB, SHC) and 101.9 (SHB, GHC)
    for n, net, y in ((13, "GLB", 101.2), (14, "PHB", 101.9), (15, "GHB", 101.2), (16, "GHC", 101.9),
                      (17, "PHC", 101.2)):
        x = 143.75 + 0.5 * (n - 13)
        B.trk(net, [U4p(n), (x, y)], WE)
        B.via(net, x, y, **VS)
    # In2: drop (narrow, between the vias), then right; depths GLB 104.65, GHB 104.1, GHC 103.55, SHC 103.0
    for net, x, y, rest, w in (
            ("GLB", 143.75, 104.65, [(147.75, 104.65), (147.75, 117.9), (147.45, 118.2), (147.45, 122.9)], 0.25),
            ("GHB", 144.75, 104.1, [(152.85, 104.1), (152.85, 113.6)], WG),
            # GHC and SHC run east of Q5's drain-tab via array (between the DC-link GND via at x 162.0 and the VBUS
            # via at x 164.0), GHC inside: SHC turns down east of GHC's column, so they do not cross
            ("GHC", 145.25, 103.55, [(162.75, 103.55), (162.75, 113.49), (162.64, 113.6)], WG),
            # SHC lands on the row via beside Q5's source pin 3, like SHA and SHB, not out in the phase pour
            # (from y 114.2, below GHC's end, it runs at x 163.14: 0.61 mm from the wall of the (165.5, 115.5) hole)
            ("PHC", 145.75, 103.0, [(163.25, 103.0), (163.25, 114.09), (163.14, 114.2), (163.14, 117.9), (161.8, 117.9),
                                    (161.25, 117.36)], WG)):
        y0 = 101.2 if net in ("GLB", "GHB", "PHC") else 101.9
        B.trk(net, [(x, y0), (x, y - 0.3)], WE, "In2.Cu")
        B.trk(net, [(x, y - 0.3), (x, y)] + rest, w, "In2.Cu")
    # In3: SHB to the row via beside Q3's source pin 3, like SHA and SHC (22 Dec 2026: its own via at (151.0, 116.2) lay
    # partly under the wider PG-TSON-8 source pad)
    # (stepping west round GHB's gate-resistor via at 152.85 / 113.6, 0.25 mm east of Q3's drain-tab via array)
    B.trk("PHB", [(144.25, 101.9), (144.25, 103.0), (152.85, 103.0), (152.85, 112.25), (152.2, 112.9),
                  (152.2, 116.76), (151.6, 117.36)], WG, "In3.Cu")

    # ---- pins 18-20 on F.Cu: GLC and SPC to In3 vias, SNC straight to the RS3 Kelvin pad
    B.trk("GLC", [U4p(18), (146.25, 102.3), (148.6, 102.3)], WE)
    B.via("GLC", 148.6, 102.3, **VS)
    B.trk("SPC", [U4p(19), (146.75, 101.8), (149.4, 101.8)], WE)
    B.via("SPC", 149.4, 101.8, **VS)
    # SNC: F.Cu to a via, In3 down beside SPC (0.35 mm apart; In2 is walled off by the PHC / GHC lanes at y 103),
    # east to a via beside its tap
    B.trk("SNC", [U4p(20), (147.25, 101.3), (154.25, 101.3)], WK)
    B.via("SNC", 154.25, 101.3, **VS)
    B.trk("SNC", [(154.25, 101.3), (154.25, 112.0), (156.3, 112.0)], WK, "In3.Cu")
    B.via("SNC", 156.3, 112.0, **VS)
    B.trk("SNC", [(156.3, 112.0), ("RS3", "3")], WK)
    # GLC's via sits at the west edge of the LSC pour (0.2 mm from the PHB via column), not in its middle
    B.trk("GLC", [(148.6, 102.3), (153.5, 102.3), (153.5, 117.2), (154.45, 118.15), (154.45, 118.4)], 0.25,
          "In3.Cu")
    B.trk("SPC", [(149.4, 101.8), (153.9, 101.8), (153.9, 113.2), (156.3, 113.2)], WK, "In3.Cu")

    # ---- FET ends: lane via -> gate resistor (B.Cu) -> via at the gate pin -> F.Cu to the pin
    # (R24 sits 0.72 mm west of its lane via, which clears Q5's drain pad by 0.21 mm, and 0.62 mm west of its
    # gate via, clear of the (165.5, 115.5) screw: one 45-degree bend each side. The gate via's edge is 3.01 mm from the screw's centre.)
    bends = {"R24": ([(162.64, 114.02)], [(161.92, 116.18)])}
    for lane, res, gvia, fet, net in (((152.85, 113.6), "R22", (152.85, 116.5), "Q3", "GHB"),
                                      ((162.64, 113.6), "R24", (162.54, 116.8), "Q5", "GHC"),
                                      ((154.45, 118.4), "R25", (156.0, 122.15), "Q6", "GLC"),
                                      ((147.45, 122.9), "R23", (146.1, 122.9), "Q4", "GLB")):
        pre, post = bends.get(res, ([], []))
        B.via(net, *lane, **VS)
        B.trk(net, [lane, *pre, (res, "1")], WG, "B.Cu")
        B.trk(net + "_G", [(res, "2"), *post, gvia], WG, "B.Cu")
        B.via(net + "_G", *gvia, **VS)
        B.trk(net + "_G", [gvia, (fet, "4")], WG)
    B.via("SPC", 156.3, 113.2, **VS)
    B.trk("SPC", [(156.3, 113.2), ("RS3", "2")], WK)
