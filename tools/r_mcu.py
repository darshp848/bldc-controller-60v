"""MCU block: STM32G474 (U5, F.Cu, QFN48 at 158.0, 94.5) placement of its support parts, pin fan-out and the
driver <-> MCU signals.

Fan-out: every U5 pin that leaves the top side drops to a via in a staggered ring around the package
(near row 0.45 mm beyond the pad ends, far row 1.15 mm; a trace to a far via runs between two near vias).
Bottom-side parts under U5 sit inside the ring; nothing on B.Cu sits on the ring itself.
The CAN transceiver U6 moved from between U4 and U5 (where MAB has it) to above U5: its pads sat on both
packages' via rings.
"""
from rconst import VS, WE, WS, WP, U4p, U5p

NEAR = {"L": 153.67, "R": 162.33, "T": 90.17, "B": 98.83}
FAR = {"L": 152.97, "R": 163.03, "T": 89.47, "B": 99.53}
# pin -> ring ("n" near / "f" far); pins 8-10 (SO), 16, 19 (nc), 3, 4 (nc), 46 (BOOT0) stay on F.Cu
FAN = {1: "n", 2: "f", 5: "n", 6: "f", 7: "n", 11: "n",
       13: "n", 14: "f", 15: "n", 18: "f", 22: "f", 24: "f",
       25: "f", 26: "n", 27: "f", 28: "n", 29: "f", 30: "n", 31: "f", 32: "n", 33: "f", 34: "n", 35: "f",
       36: "n", 37: "n", 38: "f", 40: "f", 41: "n", 42: "f", 43: "n", 44: "f", 45: "n", 47: "n",
       48: "f"}      # 39 (nFAULT) leaves on F.Cu between the far vias of 38 and 40
VIA = {}      # pin -> fan-out via position


def side(n):
    return "L" if n <= 12 else "B" if n <= 24 else "R" if n <= 36 else "T"


def place(B):
    mv = B.move
    # CAN transceiver above U5 (pins 1-4 east: TX, GND, +5V, RX; 5-8 west: +3V3, CANL, CANH, GND)
    mv("U6", 158.5, 85.4, 180, "B")
    mv("C72", 154.1, 86.6, 90, "B")
    # 8 MHz crystal and load caps under U5's left half; NRST cap on the NRST lane
    mv("Y1", 156.3, 94.3, 270, "B")     # HSE_IN pad top-right, HSE_OUT pad bottom-left
    mv("C68", 155.0, 91.05, 90, "B")
    mv("C69", 157.15, 97.6, 270, "B")
    mv("C67", 151.75, 86.55, 0, "B")    # beside NRST's via to J6.3
    mv("R60", 156.25, 88.3, 90, "F")
    # VDD decoupling on B.Cu next to each VDD pin's via
    mv("C62", 154.1, 89.6, 180, "B")    # pins 1 / 48
    mv("C64", 163.4, 88.6, 90, "F")     # 4.7 uF bulk
    mv("C60", 161.5, 92.3, 90, "B")     # pin 35, inside the ring
    mv("C63", 161.5, 94.6, 270, "B")
    # current-sense filters on F.Cu in the strip between the SO lines (see so_lines)
    mv("C48", 150.68, 98.1, 0, "F")     # pad 1 on SOA's vertical at x 150.2
    mv("C49", 151.22, 96.6, 180, "F")   # pad 1 on SOB's vertical at x 151.7
    mv("C50", 151.0, 100.08, 270, "F")  # pad 1 on SOC's horizontal at y 99.55
    # below U5 on F.Cu: FET-NTC filter, VDDA ferrite and caps, VDD (pin 23) cap
    mv("C32", 157.25, 100.9, 270, "F")
    mv("R33", 158.65, 100.42, 180, "F")
    mv("FB1", 159.9, 102.0, 180, "F")
    for ref, x in (("C16", 156.3), ("C66", 157.3), ("C65", 158.3), ("C17", 159.3), ("C61", 160.3)):
        mv(ref, x, 103.9, 270, "F")
    # VBUS sense divider and filter on B.Cu beside the bus cap C108 (VBUS pad shared)
    mv("R1", 161.1, 103.25, 0, "B")
    mv("R2", 163.9, 102.7, 0, "B")
    mv("C4", 163.9, 104.0, 0, "B")
    # motor-NTC series resistor, filter and pull-up, on F.Cu right of U5's bottom side
    mv("R80", 162.6, 101.0, 90, "F")    # TEMP_MOTOR pad top, TEMP_MOTOR_C pad bottom
    mv("C75", 164.0, 100.49, 0, "F")
    mv("R79", 164.0, 101.51, 180, "F")
    # pull-ups / pull-down at the MCU end of their lines
    mv("R40", 151.4, 91.75, 180, "B")   # nFAULT, on nFAULT's bottom-side lane
    mv("R41", 152.7, 102.3, 0, "F")     # DRV MISO
    mv("R42", 164.35, 94.7, 0, "B")     # DRV EN pull-down, beside EN's fan-out via


def fanout(B):
    for n, ring in FAN.items():
        x, y = B.P("U5", str(n))
        s = side(n)
        r = NEAR if ring == "n" else FAR
        v = (r[s], y) if s in "LR" else (x, r[s])
        net = B.net_of("U5", str(n))
        B.trk(net, [U5p(n), v], WE)
        B.via(net, *v, **VS)
        VIA[n] = v
    # pin 12 (last of the left column) escapes down to a corner via; VDDA pins 20/21 share one via
    B.trk("DRV_nCS", [U5p(12), (154.56, 97.7), (154.3, 98.85)], WE)
    B.via("DRV_nCS", 154.3, 98.85, **VS)
    VIA[12] = (154.3, 98.85)
    # exposed pad: GND vias in two rows along its top and bottom edges, so the inner-layer lanes that cross
    # under U5 (y 90.7-96.0) pass between them
    for x, y in ((157.6, 91.95), (158.8, 91.95), (160.0, 91.95),
                 (158.2, 97.05), (159.4, 97.05), (160.4, 96.85)):
        B.via("GND", x, y)
    B.solid("U5", pads={"49"})


def local(B):
    """Short connections at U5: crystal, VDD / VDDA decoupling, BOOT0, FET NTC filter, nFAULT, NRST."""
    # crystal (B.Cu): HSE_IN to the top-right pad and C68, HSE_OUT to the bottom-left pad and C69
    B.trk("HSE_IN", [VIA[5], (154.0, 93.42), (154.0, 92.2), (156.45, 92.2), ("Y1", "1")], 0.2, "B.Cu")
    B.trk("HSE_IN", [(155.0, 92.2), ("C68", "1")], 0.2, "B.Cu")
    B.trk("HSE_OUT", [VIA[6], (154.3, 94.25)], WE, "B.Cu")
    B.trk("HSE_OUT", [(154.3, 94.25), (154.85, 94.8), ("Y1", "3")], 0.2, "B.Cu")
    B.trk("HSE_OUT", [("Y1", "3"), (155.45, 96.6), (156.7, 96.6), ("C69", "1")], 0.2, "B.Cu")
    # +3V3 on B.Cu: pins 1 and 48 -> C62 -> C72 -> U6 VIO and J6 (debug connector supply)
    B.trk("+3V3", [VIA[48], ("C62", "1")], 0.3, "B.Cu")
    B.trk("+3V3", [VIA[1], (153.67, 90.7), ("C62", "1")], 0.3, "B.Cu")
    B.trk("+3V3", [("C62", "1"), (154.58, 86.8), ("C72", "1"), ("U6", "5")], 0.3, "B.Cu")
    B.trk("+3V3", [("C72", "1"), (153.0, 85.6), ("J6", "1")], 0.3, "B.Cu")
    # +3V3 pin 35 -> C60 -> C63 (inside the ring), their GND pads to the exposed-pad vias
    B.trk("+3V3", [VIA[35], (162.0, 92.25), (161.6, 92.65), ("C60", "1")], WE, "B.Cu")
    B.trk("+3V3", [("C60", "1"), ("C63", "1")], 0.3, "B.Cu")
    B.trk("GND", [("C60", "2"), (160.0, 91.95)], 0.3, "B.Cu")
    B.trk("GND", [("C63", "2"), (160.4, 96.85)], 0.3, "B.Cu")
    B.trk("GND", [("C68", "2"), (155.31, 90.7), (156.0, 91.2), (157.3, 91.2), (157.6, 91.95)], 0.2, "B.Cu")
    # DRV EN pull-down beside EN's fan-out via
    B.trk("DRV_EN", [VIA[29], ("R42", "1")], 0.2, "B.Cu")
    # F.Cu below U5: BOOT0, FET NTC (pin 17) filter and pull-up, VDDA (pins 20/21) ferrite and caps, VDD pin 23
    B.trk("BOOT0", [U5p(46), ("R60", "1")], WE)
    B.trk("TEMP_FET", [U5p(17), ("C32", "1"), ("R33", "2")], 0.2)
    B.trk("+3V3A", [U5p(20), (158.75, 98.75), (159.16, 99.15), ("R33", "1")], 0.2)
    B.trk("+3V3A", [U5p(21), (159.25, 98.75), (159.16, 99.15)], 0.2)
    B.trk("+3V3A", [("R33", "1"), ("FB1", "2")], 0.3)
    B.trk("+3V3A", [("FB1", "2"), (159.3, 102.75), ("C17", "1")], 0.3)
    B.trk("+3V3A", [("C16", "1"), ("C17", "1")], 0.3)
    B.trk("+3V3", [U5p(23), (160.25, 99.9), (160.69, 100.35), ("FB1", "1")], 0.2)
    B.trk("+3V3", [("FB1", "1"), (160.69, 102.75), ("C61", "1")], 0.3)
    # nFAULT: U4 pin 26 via (XB) -> B.Cu north past R40 (pull-up) -> F.Cu east at y 86.25 -> down to pin 39
    B.trk("DRV_nFAULT", [(149.65, 97.05), (150.2, 96.5), (150.2, 86.7)], 0.2, "B.Cu")
    B.trk("DRV_nFAULT", [(150.2, 91.75), ("R40", "2")], 0.2, "B.Cu")
    B.trk("+3V3", [("R40", "1"), VIA[1]], 0.2, "B.Cu")
    B.via("DRV_nFAULT", 150.2, 86.7, **VS)
    B.trk("DRV_nFAULT", [(150.2, 86.7), (150.65, 86.25), (159.75, 86.25), U5p(39)], WS)
    # NRST: pin 7 via -> In2 north along x 154.15 -> west to a via under J6.3, C67 beside it
    B.trk("NRST", [VIA[7], (154.15, 94.27), (154.15, 85.6), (151.0, 85.6)], WS, "In2.Cu")
    B.via("NRST", 151.0, 85.6, **VS)
    B.trk("NRST", [(151.0, 85.6), ("J6", "3")], 0.2, "B.Cu")
    B.trk("NRST", [(151.0, 85.6), ("C67", "1")], 0.2, "B.Cu")


def so_lines(B):
    """DRV8353 current-sense outputs to the ADC pins on F.Cu, nested so no two cross; each filter cap's pad 1
    sits on its line and its GND pad in the strip between two lines, with a GND via."""
    B.trk("SOA", [U4p(23), (150.2, 98.55), (150.2, 95.25), U5p(8)], WE)
    B.trk("SOB", [U4p(22), (151.7, 99.05), (151.7, 95.75), U5p(9)], WE)
    B.trk("SOC", [U4p(21), (152.5, 99.55), (152.5, 96.25), U5p(10)], WE)
    B.trk("GND", [("C48", "2"), (150.95, 97.35), ("C49", "2")], 0.2)
    B.via("GND", 150.95, 97.35)
    B.trk("GND", [("C50", "2"), (150.2, 100.55)], 0.2)
    B.via("GND", 150.2, 100.55)


def driver_side(B):
    """U4 right column: SPI, nFAULT and AREF to two staggered via columns (XA 148.95, XB 149.65)."""
    XA, XB = 148.95, 149.65
    for n, net, x in ((30, "DRV_nCS", XB), (29, "DRV_SCK", XA), (28, "DRV_MOSI", XB), (27, "DRV_MISO", XA),
                      (26, "DRV_nFAULT", XB), (24, "+3V3A", XA)):
        y = 95.05 + 0.5 * (30 - n)
        B.trk(net, [U4p(n), (x, y)], WE)
        B.via(net, x, y, **VS)
    # AREF bypass on B.Cu (C47 under U4), its GND pad to U6's old GND... now to a GND via
    B.trk("+3V3A", [(XA, 98.05), (148.25, 97.35), (145.6, 97.35), (145.2, 96.95), ("C47", "1")], 0.2, "B.Cu")
    B.trk("GND", [("C47", "2"), (144.3, 95.6)], 0.2, "B.Cu")
    B.via("GND", 144.3, 95.6)            # inside U4's exposed pad
    B.via("GND", 142.6, 92.35)           # C46 (DVDD) ground pad
    B.trk("GND", [("C46", "2"), (142.6, 92.35)], 0.2)


def in_bus(B):
    """INHx / INLx / EN from U4's top row to U5's right column. U4 order (west to east) INLC INHC INLB INHB INLA
    INHA EN; U5 order (north to south) INHC INHB INHA EN INLC INLB INLA. Split over two layers each order
    matches: In3 carries INHC, INHB, INHA, EN; In2 carries INLC, INLB, INLA. Both run east under U5 through the
    gaps in the left via ring (In3 at y 90.7 / 91.15 / 92.75 / 93.25, In2 at 95.25 / 95.6 / 95.95), drop in
    a column just west of the right ring and turn east into the right-ring vias."""
    # U4 top-row escapes: near vias (y 93.45) for INLC INLB INLA EN, far vias (y 92.75) for INHC INHB INHA
    for n, net in ((37, "INLC"), (36, "INHC"), (35, "INLB"), (34, "INHB"), (33, "INLA"), (32, "INHA"),
                   (31, "DRV_EN")):
        x = 144.25 + 0.5 * (37 - n)
        y = 93.45 if n % 2 else 92.75
        B.trk(net, [U4p(n), (x, y)], WE)
        B.via(net, x, y, **VS)
    w = WS
    B.trk("INHC", [(144.75, 92.75), (144.75, 90.7), (161.8, 90.7), (161.8, 93.75), VIA[32]], w, "In3.Cu")
    B.trk("INHB", [(145.75, 92.75), (145.75, 91.15), (161.45, 91.15), (161.45, 94.25), VIA[31]], w, "In3.Cu")
    B.trk("INHA", [(146.75, 92.75), (161.1, 92.75), (161.1, 94.75), VIA[30]], w, "In3.Cu")
    B.trk("DRV_EN", [(147.25, 93.45), (147.45, 93.25), (160.75, 93.25), (160.75, 95.25), VIA[29]], w, "In3.Cu")
    B.trk("INLC", [(144.25, 93.45), (144.25, 91.25), (150.9, 91.25), (150.9, 95.25), (161.8, 95.25), (161.8, 95.75),
                   VIA[28]], w, "In2.Cu")
    B.trk("INLB", [(145.25, 93.45), (145.25, 91.75), (150.55, 91.75), (150.55, 95.6), (161.45, 95.6),
                   (161.45, 96.25), VIA[27]], w, "In2.Cu")
    B.trk("INLA", [(146.25, 93.45), (146.25, 92.25), (150.2, 92.25), (150.2, 95.95), (161.1, 95.95), (161.1, 96.75),
                   VIA[26]], w, "In2.Cu")


def drv_spi(B):
    """DRV8353 SPI from the XA / XB vias to U5's bottom-left vias. nCS, SCK, MOSI on In3 (east, down a column at
    x 151.9-152.6, east under the targets, up into them); MISO crosses them on In2."""
    w = WS
    B.trk("DRV_nCS", [(149.65, 95.05), (152.6, 95.05), (152.6, 100.2), (154.3, 100.2), VIA[12]], w, "In3.Cu")
    B.trk("DRV_SCK", [(148.95, 95.55), (152.25, 95.55), (152.25, 100.55), (155.25, 100.55), VIA[13]], w, "In3.Cu")
    B.trk("DRV_MOSI", [(149.65, 96.05), (151.9, 96.05), (151.9, 100.9), (156.25, 100.9), VIA[15]], w, "In3.Cu")
    B.trk("DRV_MISO", [(148.95, 96.55), (152.4, 96.55), (152.4, 100.2), (155.3, 100.2), (155.75, 99.75),
                       VIA[14]], w, "In2.Cu")


def route(B):
    place(B)
    fanout(B)
    so_lines(B)
    driver_side(B)
    local(B)
    in_bus(B)
    drv_spi(B)
