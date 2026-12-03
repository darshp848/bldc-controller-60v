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
# pin -> ring ("n" near / "f" far). Pins that stay on F.Cu: 8-10 (SO), 2 (LED_GREEN), 36 / 37 (SWD), 39 (nFAULT,
# to its own via north of the ring), 40 (LED_RED), 46 (BOOT0), 47 (AUX_nCS); 3, 4, 16, 19 are not connected.
FAN = {1: "n", 5: "n", 6: "f", 7: "n", 11: "n",
       13: "n", 14: "f", 15: "n", 18: "f", 22: "f", 24: "f",
       25: "f", 26: "n", 27: "f", 28: "n", 29: "f", 30: "n", 31: "f", 32: "n", 33: "f", 34: "n", 35: "f",
       38: "f", 41: "n", 42: "f", 43: "n", 44: "f", 45: "n", 48: "f"}
VIA = {}      # pin -> fan-out via position


def side(n):
    return "L" if n <= 12 else "B" if n <= 24 else "R" if n <= 36 else "T"


def place(B):
    mv = B.move
    # CAN transceiver above U5 (pins 1-4 east: TX, GND, +5V, RX; 5-8 west: +3V3, CANL, CANH, GND)
    mv("U6", 158.5, 84.6, 180, "B")
    mv("C72", 154.0, 86.3, 90, "B")
    # SWD tag-connect rotated so SWDIO / SWCLK are on the row facing U5 (reached on F.Cu); +3V3, NRST, GND row
    # faces the board edge and is reached through vias. Moved 2.55 mm east of MAB's spot: its west hole sat on
    # J3.1 and its courtyard on J3's.
    mv("J6", 158.75, 79.3, 180, "F")
    mv("C67", 158.11, 76.7, 180, "F")   # NRST cap between the NRST and GND vias above J6
    for ref, x in (("R74", 148.05), ("R72", 149.95)):
        mv(ref, x, 80.9, 0, "B")
    mv("R73", 146.15, 80.9, 180, "B")   # SPI3_MISO pad east, clear of the buck's feedback parts above it on F
    mv("R75", 151.85, 80.9, 180, "F")   # AUX_nCS reaches it on F.Cu; AUX_nCS_C pad west toward J3.3
    # status LEDs beside their MCU pins (top side): green pair over pin 2, red pair over pin 40
    mv("R61", 154.35, 87.8, 90, "F")
    mv("D60", 154.35, 84.95, 90, "F")     # cathode (pad 1) south to R61: PC13 sinks the LED current
    mv("R62", 159.0, 88.1, 90, "F")
    mv("D61", 159.0, 85.35, 270, "F")
    mv("R60", 156.4, 88.4, 90, "F")     # BOOT0 pull-down, BOOT0 pad toward pin 46
    # 8 MHz crystal and load caps under U5's left half
    mv("Y1", 156.3, 94.3, 270, "B")     # HSE_IN pad top-right, HSE_OUT pad bottom-left
    mv("C68", 155.0, 91.05, 90, "B")
    mv("C69", 157.15, 97.6, 270, "B")
    # VDD decoupling on B.Cu next to each VDD pin's via
    mv("C62", 154.1, 89.6, 180, "B")    # pins 1 / 48
    mv("C64", 163.4, 88.6, 90, "F")     # 4.7 uF bulk
    mv("C60", 161.5, 92.3, 90, "B")     # pin 35, inside the ring
    mv("C63", 161.5, 94.6, 270, "B")
    # RS-422 / aux GPIO: U8 decoupling west of U8 clear of the RS-422 vias, series resistors south of U8,
    # termination resistor on F.Cu beside J4's A / B pins
    mv("C73", 163.45, 90.6, 90, "B")
    mv("R78", 166.25, 94.25, 0, "B")    # AUX_GPIO2 pad west
    mv("R77", 165.75, 100.0, 0, "B")    # AUX_GPIO1 pad west
    mv("R76", 167.9, 94.475, 90, "F")
    # CAN termination: R71 turned so TERM_MID faces K1.3's lane; R70 (switch LED) beside K1.1
    mv("R71", 135.25, 103.5, 0, "B")
    mv("R70", 143.6, 91.5, 180, "B")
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
    mv("R40", 149.4, 90.4, 0, "B")      # nFAULT pull-up, beside nFAULT's bottom-side lane, fed from C15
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
    # +3V3 on B.Cu: pins 1 and 48 -> C62 -> C72 -> U6 VIO (J6's supply pin branches off in north())
    B.trk("+3V3", [VIA[48], ("C62", "1")], 0.3, "B.Cu")
    B.trk("+3V3", [VIA[1], (153.67, 90.7), ("C62", "1")], 0.3, "B.Cu")
    B.trk("+3V3", [("C62", "1"), (154.58, 86.8), ("C72", "1"), ("U6", "5")], 0.3, "B.Cu")
    # +3V3 pin 35 -> C60 -> C63 (inside the ring), their GND pads to the exposed-pad vias
    B.trk("+3V3", [VIA[35], (162.0, 92.25), (161.6, 92.65), ("C60", "1")], WE, "B.Cu")
    B.trk("+3V3", [("C60", "1"), ("C63", "1")], 0.3, "B.Cu")
    B.trk("GND", [("C60", "2"), (160.0, 91.95)], 0.3, "B.Cu")
    B.trk("GND", [("C63", "2"), (160.4, 96.85)], 0.3, "B.Cu")
    B.trk("GND", [("C68", "2"), (155.31, 90.7), (156.0, 91.2), (157.3, 91.2), (157.6, 91.95)], 0.2, "B.Cu")
    # DRV EN pull-down beside EN's fan-out via
    B.trk("DRV_EN", [VIA[29], ("R42", "1")], 0.2, "B.Cu")
    # F.Cu below U5: BOOT0, FET NTC (pin 17) filter and pull-up, VDDA (pins 20/21) ferrite and caps, VDD pin 23
    B.trk("TEMP_FET", [U5p(17), ("C32", "1"), ("R33", "2")], 0.2)
    B.trk("+3V3A", [U5p(20), (158.75, 98.75), (159.16, 99.15), ("R33", "1")], 0.2)
    B.trk("+3V3A", [U5p(21), (159.25, 98.75), (159.16, 99.15)], 0.2)
    B.trk("+3V3A", [("R33", "1"), ("FB1", "2")], 0.3)
    B.trk("+3V3A", [("FB1", "2"), (159.3, 102.75), ("C17", "1")], 0.3)
    B.trk("+3V3A", [("C16", "1"), ("C17", "1")], 0.3)
    B.trk("+3V3", [U5p(23), (160.25, 99.9), (160.69, 100.35), ("FB1", "1")], 0.2)
    B.trk("+3V3", [("FB1", "1"), (160.69, 102.75), ("C61", "1")], 0.3)


def so_lines(B):
    """DRV8353 current-sense outputs to the ADC pins on F.Cu, nested so no two cross; each filter cap's pad 1
    sits on its line and its GND pad in the strip between two lines, with a GND via."""
    B.trk("SOA", [U4p(23), (150.2, 98.55), (150.2, 95.25), U5p(8)], WE)
    B.trk("SOB", [U4p(22), (151.7, 99.05), (151.7, 95.75), U5p(9)], WE)
    B.trk("SOC", [U4p(21), (152.5, 99.55), (152.5, 96.25), U5p(10)], WE)
    # GND via between the SOA and SOB lines, kept west so the encoder lanes (B.Cu, x >= 151.26) pass east of it
    B.trk("GND", [("C48", "2"), (150.8, 97.35), ("C49", "2")], 0.2)
    B.via("GND", 150.8, 97.35, **VS)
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


def north(B):
    """Everything north of U5. Layer use, so no two lanes cross:
      F.Cu   SWDIO / SWCLK up to J6's near row, AUX_nCS up to R75, LEDs, BOOT0, nFAULT stub to its via
      In3    west-bound group from the top ring: ENC_nCS, nFAULT, SPI3 SCK / MISO / MOSI (nested: the
             westmost pin turns west first), CAN_TX north to U6
      In2    SPI3 branch north to the J3 series resistors, NRST to J6, CAN_RX north to U6, AUX_GPIO1/2 south
      B.Cu   encoder lanes south into U7, nFAULT south to U4, AUX_GPIO1/2 east, +3V3 to J6, CAN stubs at U6
    """
    w = WS
    # ---- LEDs and BOOT0 on F.Cu
    B.trk("LED_GREEN", [U5p(2), (153.0, 92.25), (153.0, 89.4), (153.6, 88.8), ("R61", "1")], w)
    # green LED sinks into PC13 (it must not source): +3V3 -> D60 anode (north) -> cathode -> R61 -> pin 2;
    # the anode joins the LDO's +3V3 lane at its via (153.5, 87.0)
    B.trk("LED_G_K", [("R61", "2"), ("D60", "1")], 0.2)
    B.trk("+3V3", [("D60", "2"), (153.4, 84.16), (153.4, 86.9), (153.5, 87.0)], 0.2)
    B.trk("LED_RED", [U5p(40), (159.25, 89.3), ("R62", "1")], w)
    B.trk("LED_R_A", [("R62", "2"), ("D61", "2")], 0.2)
    B.trk("GND", [("D61", "1"), (159.0, 83.4)], 0.25)
    B.via("GND", 159.0, 83.4, **VS)
    B.trk("BOOT0", [U5p(46), (156.25, 90.75), (156.15, 90.65), (156.15, 89.6), ("R60", "1")], WE)
    B.trk("GND", [("R60", "2"), (156.25, 87.2)], 0.25)
    B.via("GND", 156.25, 87.2, **VS)

    # ---- SWD on F.Cu to J6's near row (pad 2 SWDIO, pad 4 SWCLK)
    B.trk("SWDIO", [U5p(36), (161.9, 91.75), (161.9, 81.0), (160.35, 81.0), ("J6", "2")], w)
    B.trk("SWCLK", [U5p(37), (160.75, 81.6), (159.35, 81.6), (158.75, 81.0), ("J6", "4")], w)
    # J6 far row through vias above it: NRST (In2 from pin 7), GND, +3V3 (B.Cu from U6 VIO / C72)
    B.trk("NRST", [VIA[7], (154.15, 94.27), (154.15, 82.6), (157.6, 82.6), (157.6, 78.75), (158.75, 77.6)], w,
          "In2.Cu")
    B.via("NRST", 158.75, 77.6, **VS)
    B.trk("NRST", [(158.75, 77.6), ("J6", "3")], 0.2)
    B.trk("NRST", [(158.75, 77.6), ("C67", "1")], 0.2)
    B.trk("GND", [("J6", "5"), ("C67", "2"), (156.75, 76.7)], 0.25)
    B.via("GND", 156.75, 76.7, **VS)
    # J6's +3V3 pin: In3 west of J6's east hole, down between SWCLK and SWDIO to the +3V3 link under the top
    # ring (via at 161.3, 89.0)
    B.via("+3V3", 160.02, 77.6, **VS)
    B.trk("+3V3", [(160.02, 77.6), ("J6", "1")], 0.2)
    B.trk("+3V3", [(160.02, 77.6), (160.4, 78.0), (160.4, 80.6), (161.3, 81.5), (161.3, 89.0)], 0.2, "In3.Cu")
    B.via("+3V3", 161.3, 89.0, **VS)

    # ---- +3V3 links. In2 under the top ring joins pin 48's side (C62, C72, U6) to pin 35's (C60 / C63 / C64,
    # C73, U8); F.Cu from the LDO's output cap C15 (via, then past D60 / R61) joins it to C72 / U6 VIO.
    B.trk("+3V3", [VIA[48], (155.25, 88.25), (161.3, 88.25), (161.3, 90.52), VIA[35]], 0.2, "In2.Cu")
    B.trk("+3V3", [("U3", "5"), (148.95, 86.26), (149.3, 86.61), (149.3, 88.3)], 0.3, "B.Cu")
    B.trk("+3V3", [("C15", "1"), (149.3, 88.3)], 0.3, "B.Cu")
    B.via("+3V3", 149.3, 88.3, **VS)
    B.trk("+3V3", [(149.3, 88.3), (152.1, 88.3), (152.4, 88.0), (152.4, 87.4), (152.8, 87.0), (153.5, 87.0)], 0.2)
    B.via("+3V3", 153.5, 87.0, **VS)
    B.trk("+3V3", [(153.5, 87.0), ("C72", "1")], 0.25, "B.Cu")

    # ---- AUX_nCS on F.Cu to R75 (F), R75 -> J3.3
    B.trk("AUX_nCS", [U5p(47), (155.75, 82.6), (152.36, 82.6), ("R75", "1")], w)
    B.trk("AUX_nCS_C", [("R75", "2"), ("J3", "3")], 0.2)

    # ---- nFAULT: pin 39 on F.Cu to a via north of the top ring, In3 west, B.Cu south past R40 to U4's XB via
    B.trk("DRV_nFAULT", [U5p(39), (159.75, 88.77)], WE)
    B.via("DRV_nFAULT", 159.75, 88.77, **VS)
    B.trk("DRV_nFAULT", [(159.75, 88.77), (159.75, 84.6), (150.2, 84.6)], w, "In3.Cu")
    B.via("DRV_nFAULT", 150.2, 84.6, **VS)
    B.trk("DRV_nFAULT", [(150.2, 84.6), (150.2, 96.5), (149.65, 97.05)], w, "B.Cu")
    B.trk("DRV_nFAULT", [(150.2, 90.4), ("R40", "2")], w, "B.Cu")
    B.trk("+3V3", [("C15", "1"), ("R40", "1")], 0.25, "B.Cu")

    # ---- encoder SPI: In3 west to transfer vias, then B.Cu south into U7 pins 1-4 (east column, rot 180)
    for net, pin, ytop, xt in (("ENC_nCS", 38, 84.0, 152.5), ("SPI3_SCK", 41, 85.2, 152.05),
                               ("SPI3_MISO", 42, 85.8, 151.56), ("SPI3_MOSI", 43, 86.4, 151.11)):
        B.trk(net, [VIA[pin], (VIA[pin][0], ytop), (xt, ytop)], w, "In3.Cu")
        B.via(net, xt, ytop, **VS)
    B.trk("ENC_nCS", [(152.5, 84.0), (152.5, 97.9), ("U7", "1")], w, "B.Cu")
    B.trk("SPI3_SCK", [(152.05, 85.2), (152.05, 86.95), (151.86, 87.14), (151.86, 98.7), ("U7", "2")], w, "B.Cu")
    B.trk("SPI3_MISO", [(151.56, 85.8), (151.56, 99.35), ("U7", "3")], w, "B.Cu")
    B.trk("SPI3_MOSI", [(151.11, 86.4), (151.11, 86.95), (151.26, 87.1), (151.26, 100.0), ("U7", "4")], w, "B.Cu")
    # SPI3 branch to the J3 series resistors: In2 north, west, via, B.Cu up into each resistor's MCU-side pad
    # (MISO's via sits east of R73's pad, clear of the 12 V buck feedback parts R6 / C9 on F.Cu)
    for net, xt, yt, yh, ref, v in (("SPI3_SCK", 152.05, 85.2, 82.4, "R72", (149.44, 82.4)),
                                    ("SPI3_MISO", 151.56, 85.8, 83.0, "R73", (146.7, 82.45)),
                                    ("SPI3_MOSI", 151.11, 86.4, 83.6, "R74", (147.54, 83.6))):
        bend = [(v[0] + 0.55, yh)] if v[1] != yh else []
        B.trk(net, [(xt, yt), (xt, yh)] + bend + [v], w, "In2.Cu")
        B.via(net, *v, **VS)
        B.trk(net, [v, (ref, "1")], w, "B.Cu")
    for ref, conn in (("R72", "4"), ("R74", "5"), ("R73", "6")):
        x2 = B.P(ref, "2")[0]
        B.trk(B.net_of(ref, "2"), [(ref, "2"), (x2, 80.3), ("J3", conn)], 0.2, "B.Cu")

    # ---- CAN logic to U6 (B.Cu, rot 180: TX pin 1 north-east, RX pin 4 south-east)
    B.trk("CAN_TX", [VIA[34], (163.55, 92.75), (163.55, 83.35), (162.9, 82.7)], w, "In3.Cu")
    B.via("CAN_TX", 162.9, 82.7, **VS)
    B.trk("CAN_TX", [(162.9, 82.7), ("U6", "1")], w, "B.Cu")
    B.trk("CAN_RX", [VIA[33], (163.6, 93.25), (163.6, 87.1), (163.0, 86.5), (162.9, 86.5)], w, "In2.Cu")
    B.via("CAN_RX", 162.9, 86.5, **VS)
    B.trk("CAN_RX", [(162.9, 86.5), ("U6", "4")], w, "B.Cu")

    can_bus(B)

    # ---- +3V3 bulk cap C64 (F) from pin 35's via; its GND pad on a trace to its own via, kept out of the fill
    # (one pad solid in the fill and the other on a 0.2 mm trace risks tombstoning)
    B.trk("+3V3", [VIA[35], (163.4, 91.88), ("C64", "1")], 0.2)
    B.via("GND", 162.6, 87.03, **VS)
    B.trk("GND", [("C64", "2"), (162.6, 87.03)], 0.25)
    B.no_pour("C64", {"2"})


def can_bus(B):
    """CANH on In2, CANL on In3 (broadside pair), from U6's west pins west along y 81.9 / 81.3 north of the SPI3
    vias, south east of MECH1's (134.5, 84.5) hole, west under it to J1, and J1 -> J2 between the pin columns
    (x 129.5). Stubs: TVS D70 (B.Cu), termination switch K1.4 (CANH) and R71 (CANL, B.Cu)."""
    w = 0.2
    # U6 pins to vias north-west of U6 (B.Cu, west of U6's GND pin 8)
    B.trk("CANH", [("U6", "7"), (154.75, 83.965), (154.75, 82.15), (155.0, 81.9)], w, "B.Cu")
    B.via("CANH", 155.0, 81.9, **VS)
    B.trk("CANL", [("U6", "6"), (154.4, 85.235), (154.4, 81.3)], w, "B.Cu")
    B.via("CANL", 154.4, 81.3, **VS)
    # CANH: In2 west, south past MECH1, west to J1.1; branch to K1.4 through a via
    B.trk("CANH", [(155.0, 81.9), (137.0, 81.9), (137.0, 87.5), (129.5, 87.5), (128.02, 88.98), ("J1", "1")], w,
          "In2.Cu")
    B.trk("CANH", [(135.6, 87.5), (135.6, 89.75)], w, "In2.Cu")
    B.via("CANH", 135.6, 89.75, **VS)
    B.trk("CANH", [(135.6, 89.75), ("K1", "4")], w, "B.Cu")
    B.trk("CANH", [("D70", "1"), ("J1", "1")], w, "B.Cu")
    B.trk("CANH", [("J1", "1"), (129.5, 91.48), (129.5, 102.52), ("J2", "1")], w, "In2.Cu")
    # CANL: In3 west, south past MECH1, west to J1.4; branch to D70.2 through a via
    B.trk("CANL", [(154.4, 81.3), (137.6, 81.3), (137.6, 86.9), (131.6, 86.9), (131.02, 87.48), ("J1", "4")], w,
          "In3.Cu")
    B.trk("CANL", [(131.6, 86.9), (128.66, 83.96)], w, "In3.Cu")
    B.via("CANL", 128.66, 83.96, **VS)
    B.trk("CANL", [(128.66, 83.96), ("D70", "2")], w, "B.Cu")
    B.trk("CANL", [("J1", "4"), (129.5, 91.52), (129.5, 102.48), ("J2", "4")], w, "In3.Cu")
    # termination: K1.3 -> R71 (TERM_MID) on B.Cu west of C40; R71's CANL pad from J2.4 on In3 through a via
    B.trk("TERM_MID", [("K1", "3"), (134.43, 93.27), ("R71", "1")], w, "B.Cu")
    B.trk("CANL", [("J2", "4"), (132.5, 104.0), (133.0, 103.5), (137.9, 103.5)], w, "In3.Cu")
    B.via("CANL", 137.9, 103.5, **VS)    # east of D1's VBUS pad (F.Cu above R71)
    B.trk("CANL", [(137.9, 103.5), ("R71", "2")], w, "B.Cu")
    # termination switch LED: K1.1 -> R70 (moved beside K1)
    B.trk("TERM_LED", [("K1", "1"), (142.4, 90.73), ("R70", "2")], w, "B.Cu")
    # termination enable: U5 pin 25's via -> In4 up the east side of U5's east via ring (x 163.6), west at y 91.15
    # (between the north ring and the GND vias at y 91.95) -> via north of R70, outside the INH / INL lane nest.
    # It crosses under the bottom-side encoder / SPI3 / nFAULT lanes (x 150.2-152.5), a 0.45 mm gap in their In4
    # reference: an In2 hop there has no via site (LED_GREEN on top, ENC_nCS below, NRST and the INH lanes inside).
    B.trk("CAN_TERM_EN", [(163.03, 97.25), (163.6, 96.68), (163.6, 91.6), (163.15, 91.15), (144.71, 91.15),
                          (144.11, 90.55)], w, "In4.Cu")
    B.via("CAN_TERM_EN", 144.11, 90.55, **VS)
    B.trk("CAN_TERM_EN", [(144.11, 90.55), ("R70", "1")], w, "B.Cu")


def east(B):
    """AUX GPIOs, RS-422 and the motor NTC east and south-east of U5."""
    w = WS
    # AUX_GPIO1 / 2: B.Cu east north of U6's pins, In2 south past U8, B.Cu into the series resistors
    B.trk("AUX_GPIO1", [VIA[44], (157.25, 88.0), (164.75, 88.0)], w, "B.Cu")
    B.via("AUX_GPIO1", 164.75, 88.0, **VS)
    B.trk("AUX_GPIO2", [VIA[45], (156.75, 87.5), (164.3, 87.5)], w, "B.Cu")
    B.via("AUX_GPIO2", 164.3, 87.5, **VS)
    B.trk("AUX_GPIO2", [(164.3, 87.5), (164.3, 88.5), (165.2, 89.4), (165.2, 93.4)], w, "In2.Cu")
    B.via("AUX_GPIO2", 165.2, 93.4, **VS)
    B.trk("AUX_GPIO2", [(165.2, 93.4), ("R78", "1")], w, "B.Cu")
    B.trk("AUX_GPIO1", [(164.75, 88.0), (164.75, 88.4), (165.65, 89.3), (165.65, 99.2)], w, "In2.Cu")
    B.via("AUX_GPIO1", 165.65, 99.2, **VS)
    B.trk("AUX_GPIO1", [(165.65, 99.2), ("R77", "1")], w, "B.Cu")
    B.trk("AUX_GPIO2_C", [("R78", "2"), (167.3, 94.79), (167.3, 98.2), (167.95, 98.85), ("J4", "4")], 0.2, "B.Cu")
    B.trk("AUX_GPIO1_C", [("R77", "2"), (166.36, 100.1), ("J4", "3")], 0.2, "B.Cu")

    # RS-422 logic: bottom-ring vias -> In3 east under the NTC parts -> north to vias west of U8's pins
    B.trk("RS422_RX", [VIA[24], (160.75, 100.2), (164.3, 100.2), (164.3, 91.235)], w, "In3.Cu")
    B.via("RS422_RX", 164.3, 91.235, **VS)
    B.trk("RS422_RX", [(164.3, 91.235), ("U8", "2")], w, "B.Cu")
    B.trk("RS422_TX", [VIA[22], (159.75, 100.65), (164.75, 100.65), (164.75, 90.4), (164.3, 89.97)], w, "In3.Cu")
    B.via("RS422_TX", 164.3, 89.97, **VS)
    B.trk("RS422_TX", [(164.3, 89.97), ("U8", "3")], w, "B.Cu")
    # U8 supply and decoupling (B.Cu) from pin 35's via; C73's GND to a via west of it
    B.trk("+3V3", [VIA[35], ("C73", "1")], 0.25, "B.Cu")
    B.trk("+3V3", [VIA[35], (163.28, 92.505), ("U8", "1")], 0.25, "B.Cu")
    B.trk("GND", [("C73", "2"), (162.9, 90.5)], 0.25, "B.Cu")
    B.via("GND", 162.9, 90.5, **VS)
    # RS-422 lines to J4, nested on B.Cu east of U8 (Y outermost); B on F.Cu through a via (it crosses A)
    B.trk("RS422_A", [("U8", "8"), (172.3, 92.505), (172.3, 94.6), (171.8, 95.1), ("J4", "7")], 0.2, "B.Cu")
    B.trk("RS422_Z", [("U8", "6"), (172.9, 89.965), (172.9, 95.85), (172.4, 96.35), ("J4", "6")], 0.2, "B.Cu")
    B.trk("RS422_Y", [("U8", "5"), (173.5, 88.695), (173.5, 97.1), (173.0, 97.6), ("J4", "5")], 0.2, "B.Cu")
    B.trk("RS422_B", [("U8", "7"), (171.75, 91.235)], 0.2, "B.Cu")
    B.via("RS422_B", 171.75, 91.235, **VS)
    B.trk("RS422_B", [(171.75, 91.235), (171.75, 93.4), ("J4", "8")], 0.2)
    # termination R76 on F.Cu between J4.7 (A) and J4.8 (B)
    B.trk("RS422_A", [("J4", "7"), ("R76", "1")], 0.2)
    B.trk("RS422_B", [("J4", "8"), ("R76", "2")], 0.2)

    # motor NTC: pin 18 via -> In2 east -> via -> F.Cu to R80 (TEMP_MOTOR pad) and the filter cap C75
    B.trk("TEMP_MOTOR", [VIA[18], (157.75, 100.6), (160.75, 100.6), (161.75, 101.6)], w, "In2.Cu")
    B.via("TEMP_MOTOR", 161.75, 101.6, **VS)
    B.trk("TEMP_MOTOR", [(161.75, 101.6), (161.75, 100.49), ("R80", "2"), ("C75", "1")], 0.2)
    B.trk("TEMP_MOTOR_C", [("R80", "1"), ("R79", "2")], 0.2)


def route(B):
    place(B)
    fanout(B)
    so_lines(B)
    driver_side(B)
    local(B)
    in_bus(B)
    drv_spi(B)
    north(B)
    east(B)
    returns(B)


def returns(B):
    """GND vias for decoupling and ESD parts whose return otherwise ran millimetres through the bottom fill."""
    for ref, pad, x, y in (("C62", "2", 152.97, 88.75),     # U5 pins 1 / 48
                           ("D70", "3", 129.79, 86.55)):    # CAN ESD, solid pad
        B.via("GND", x, y, **VS)
        B.trk("GND", [(ref, pad), (x, y)], 0.3, "B.Cu")
    B.solid("D70", pads={"3"})
