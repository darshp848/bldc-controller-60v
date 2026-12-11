"""MCU block: STM32G491 (U5, F.Cu, LQFP-48 at 158.0, 94.5) placement of its support parts, pin fan-out and the
driver <-> MCU signals.

Fan-out: every U5 pin that leaves the top side drops to a via in a staggered ring around the package (near row
0.40 mm beyond the pad tips, far row 0.85 mm; a trace to a far via runs between two near vias). Pins 11 and 12
drop to vias just inside the pad row instead (the B.Cu encoder lanes and U7's pads sit outside the bottom-left
corner), the supply pins join on F.Cu (1 to 48 under the body, 36 to a +3V3 via in the top-right corner) and the
ground pins run inward to GND vias under the body. Bottom-side parts under U5 sit inside the ring.
The CAN transceiver U6 sits above U5 (where MAB has it, between U4 and U5, its pads sat on both via rings).
"""
from rconst import VS, WE, WS, U4p, U5p

TIP = {"L": 153.1, "R": 162.9, "T": 89.6, "B": 99.4}      # LQFP-48 pad tips (body 7 x 7, 9.8 mm tip to tip)
NEAR = {"L": 152.7, "R": 163.3, "T": 89.2, "B": 99.8}
FAR = {"L": 152.25, "R": 163.75, "T": 88.75, "B": 100.25}
# pin -> ring ("n" near / "f" far). F.Cu only: 2 / 3 (LEDs), 8-10 (SO), 16 (FET NTC), 20 / 21 (VDDA, VREF+),
# 37 / 38 (SWD), 45 (BOOT0), 46 (AUX_nCS); 1 joins 48 and 36 joins J3V3 on F.Cu; 19 / 23 / 35 / 47 are VSS.
FAN = {4: "f", 5: "n", 6: "f", 7: "n",
       13: "n", 14: "f", 15: "n", 17: "n", 18: "f", 22: "f", 24: "f",
       25: "f", 26: "n", 27: "f", 28: "n", 29: "f", 30: "n", 31: "f", 32: "n", 33: "f", 34: "n",
       39: "f", 40: "n", 41: "f", 42: "n", 43: "f", 44: "n", 48: "f"}
VIA = {11: (155.4, 96.75), 12: (155.05, 97.55)}      # pin -> fan-out via (11 / 12 inside the pad row)
J3V3 = (161.85, 89.45)     # +3V3 hub in the top-right corner: pin 36, C64, C60 / C63 / C73 / U8, J6, In2 link
V24B = (161.0, 93.5)       # +3V3 via under the body: In4 lane from pin 24 to C63
GND_UNDER = ((157.6, 91.95), (158.8, 91.95), (160.0, 91.95), (158.2, 97.05), (159.4, 97.05), (160.4, 96.85))
LED_V = (155.25, 87.75)    # +3V3: green LED anode (F.Cu) <-> C71's +3V3 pad (B.Cu)
C71_GV = (153.5, 87.35)    # GND via for C71 (U6 VIO cap)
V36 = (161.6, 91.7)        # +3V3: pin 36's via onto C60 (B.Cu)
LDO_V = (149.35, 89.75)    # +3V3: LDO output (R40.1, B.Cu) <-> red LED anode (F.Cu) <-> In2 link to pin 48
CANH_V = (155.1, 80.35)    # CAN pair vias north-west of U6 (B.Cu stubs from pins 7 / 6)
CANL_V = (154.2, 81.2)
CTE_V = (134.5, 89.45)     # CAN_TERM_EN at R70 (In4 lane from pin 26)


def side(n):
    return "L" if n <= 12 else "B" if n <= 24 else "R" if n <= 36 else "T"


def place(B):
    mv = B.move
    # CAN transceiver above U5 (pins 1-4 east: TX, GND, +5V, RX; 5-8 west: +3V3, CANL, CANH, GND)
    mv("U6", 158.5, 84.6, 180, "B")
    # SWD tag-connect rotated so SWDIO / SWCLK are on the row facing U5 (reached on F.Cu); +3V3, NRST, GND row
    # faces the board edge and is reached through vias. Moved 2.55 mm east of MAB's spot: its west hole sat on
    # J3.1 and its courtyard on J3's.
    mv("J6", 158.75, 79.3, 180, "F")
    # NRST cap next to pin 7 (block 07): bottom side below pin 7's via, NRST pad west, GND pad east
    mv("C67", 153.6, 96.65, 0, "B")
    for ref, x in (("R74", 148.05), ("R72", 149.95)):
        mv(ref, x, 80.9, 0, "B")
    mv("R73", 146.15, 80.9, 180, "B")   # SPI3_MISO pad east, clear of the buck's feedback parts above it on F
    mv("R75", 151.85, 80.9, 180, "F")   # AUX_nCS reaches it on F.Cu; AUX_nCS_C pad west toward J3.3
    # status LEDs north-west of U5 (top side), both sinking into PC13 / PC14 (they must not source):
    # +3V3 -> anode (north) -> cathode -> resistor -> pin; green over x 154.35, red over x 152.45
    mv("R61", 154.35, 87.8, 90, "F")
    mv("D60", 154.35, 84.95, 90, "F")
    # red pair south of C77 / L1 (L1 took its old site): resistor beside pin 3's lane, LED west of it
    mv("R62", 151.3, 91.3, 270, "F")    # LED_RED pad north, cathode pad south
    mv("D61", 150.0, 91.4, 90, "F")     # anode north (via onto R40's +3V3), cathode south
    mv("R60", 156.6, 88.2, 90, "F")     # BOOT0 pull-down, BOOT0 pad south toward pin 45
    # 8 MHz crystal and load caps under U5's left half
    mv("Y1", 156.3, 94.3, 270, "B")     # HSE_IN pad top-right, HSE_OUT pad bottom-left
    mv("C68", 155.0, 91.05, 90, "B")
    mv("C69", 157.15, 97.6, 270, "B")
    # VDD decoupling on B.Cu: pins 1 / 48 at C62, pins 24 / 36 at C60 / C63 (+3V3 pads north, inside the ring)
    mv("C62", 154.1, 89.6, 180, "B")
    mv("C64", 163.4, 88.6, 90, "F")     # 4.7 uF bulk
    mv("C60", 161.2, 92.3, 270, "B")
    mv("C63", 161.2, 94.6, 270, "B")
    # RS-422 / aux GPIO: U8 decoupling west of U8 clear of the RS-422 vias, series resistors south of U8,
    # termination resistor on F.Cu beside J4's A / B pins
    mv("C73", 163.45, 90.6, 90, "B")
    mv("R78", 166.25, 94.25, 0, "B")    # AUX_GPIO2 pad west
    mv("R77", 165.75, 100.0, 0, "B")    # AUX_GPIO1 pad west
    mv("R76", 167.9, 94.475, 90, "F")
    # CAN termination: R71 turned so TERM_MID faces K1.3's lane; R70 (switch LED) beside K1.1
    mv("R71", 135.25, 103.5, 0, "B")
    mv("R70", 143.6, 91.5, 180, "B")
    # current-sense outputs (block 04): 47 ohm at U4 (R43-R45, pad 1 south on the driver side, pad 2 north at the
    # foot of each line's riser), 470 pF at the MCU end (see so_lines)
    mv("R43", 150.2, 98.7, 90, "F")
    mv("R44", 151.75, 99.25, 90, "F")
    mv("R45", 152.8, 100.25, 90, "F")
    mv("C48", 151.3, 94.77, 90, "F")    # pad 1 south on SOA's run into pin 8, GND pad north
    mv("C49", 151.27, 96.9, 180, "F")   # pad 1 east on SOB's riser, GND pad west at the strip's GND via
    mv("C50", 153.28, 98.5, 0, "F")     # pad 1 west on SOC's riser, GND pad east under pin 12's corner
    # encoder supply (block 08): R81 (0 ohm, VDD3V3 to +3V3) bridging pins 12 / 11, C72 (100 nF) beside it on +3V3
    mv("R81", 145.6, 99.6, 90, "B")     # +3V3 pad south at pin 11's row, ENC_V3 pad north at pin 12's
    mv("C72", 144.55, 99.6, 90, "B")    # +3V3 pad south beside R81's, GND pad north
    # crystal drive-level link (block 07): 0 ohm between pin 6's via and the Y1.3 / C69 node, bottom side
    mv("R63", 153.75, 95.15, 270, "B")
    # below U5 on F.Cu: FET-NTC filter and pull-up, VDDA ferrite and caps, VDD (pin 24) cap
    mv("C32", 156.75, 101.4, 270, "F")  # TEMP_FET pad north on pin 16's lane
    mv("R33", 157.8, 101.45, 90, "F")   # TEMP_FET pad north, +3V3A pad south toward FB1
    mv("FB1", 159.9, 102.0, 180, "F")
    for ref, x in (("C16", 156.3), ("C65", 158.3), ("C17", 159.3)):
        mv(ref, x, 103.9, 270, "F")
    # block 07: C61 (VDD pin 24) on the bottom with its +3V3 pad on pin 24's via; C66 (VREF+) on the bottom under
    # the pins 19-21 corner, its +3V3A pad on a via at the pins 20 / 21 junction, its GND pad to pin 19's GND via
    mv("C61", 161.23, 100.25, 0, "B")
    mv("C66", 159.0, 98.85, 90, "B")
    # VBUS sense divider and filter on B.Cu beside the bus cap C108 (VBUS pad shared)
    mv("R1", 161.1, 103.25, 0, "B")
    mv("R2", 163.9, 102.7, 0, "B")
    mv("C4", 163.9, 104.0, 0, "B")
    # motor-NTC series resistor, filter and pull-up, on F.Cu right of U5's bottom side
    mv("R80", 162.6, 101.0, 90, "F")    # TEMP_MOTOR pad top, TEMP_MOTOR_C pad bottom
    mv("C75", 164.0, 100.49, 0, "F")
    mv("R79", 164.0, 101.51, 180, "F")
    # pull-ups / pull-down at the driver end of their lines
    mv("R40", 149.4, 90.4, 0, "B")      # nFAULT pull-up, on a B.Cu stub from U4's nFAULT via, fed from C15
    mv("R42", 147.75, 92.35, 90, "B")   # DRV EN pull-down beside EN's U4 escape via
    mv("R41", 154.4, 100.6, 0, "F")     # DRV MISO pull-up west of MISO's fan-out via, +3V3 pad west
    mv("C108", 157.2, 103.25, 180, "B")  # bus cap 0.2 mm east: room for the +3V3A via west of its GND pad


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
    # pins 11 / 12: vias just inside the left pad row (Y1's pads end at y 96.1 above them, pin 13's pad below)
    B.trk("VBUS_SENSE", [U5p(11), (154.85, 96.75), VIA[11]], WE)
    B.trk("DRV_nCS", [U5p(12), (154.75, 97.25), VIA[12]], WE)
    for n in (11, 12):
        B.via(B.net_of("U5", str(n)), *VIA[n], **VS)
    # VSS pins inward to GND vias under the body; the inner-layer lanes under U5 (In3 y 90.7-92.75, In2
    # y 95.25-95.95 and 97.6, In3 97.55) pass between the rows
    for x, y in GND_UNDER:
        B.via("GND", x, y)
    B.trk("GND", [U5p(47), (155.75, 91.5), (157.15, 91.5), GND_UNDER[0]], 0.2)
    B.trk("GND", [U5p(35), (160.3, 92.25), GND_UNDER[2]], 0.2)
    B.trk("GND", [U5p(19), GND_UNDER[3]], 0.2)
    B.trk("GND", [U5p(23), GND_UNDER[5]], 0.2)
    # VBAT (pin 1) to VDD (pin 48) under the body
    B.trk("+3V3", [U5p(1), (154.95, 91.75), (155.25, 91.45), U5p(48)], 0.25)


def local(B):
    """Short connections at U5: crystal, VDD / VDDA decoupling, the +3V3 hub, VDDA and FET NTC parts."""
    # crystal (B.Cu): HSE_IN to the top-right pad and C68, HSE_OUT to the bottom-left pad and C69
    B.trk("HSE_IN", [VIA[5], (153.45, 93.0), (154.25, 92.2), (156.45, 92.2), ("Y1", "1")], 0.2, "B.Cu")
    B.trk("HSE_IN", [(155.0, 92.2), ("C68", "1")], 0.2, "B.Cu")
    B.trk("HSE_OUT", [VIA[6], (153.33, 94.25), ("R63", "1")], WE, "B.Cu")
    B.trk("HSE_OUT_X", [("R63", "2"), ("Y1", "3")], 0.2, "B.Cu")
    B.trk("HSE_OUT_X", [("Y1", "3"), (156.1, 96.4), (156.8, 96.4), ("C69", "1")], 0.2, "B.Cu")
    B.trk("GND", [("C69", "2"), GND_UNDER[3]], 0.2, "B.Cu")
    B.trk("GND", [("C68", "2"), (155.31, 90.7), (156.0, 91.2), (157.3, 91.2), GND_UNDER[0]], 0.2, "B.Cu")
    # +3V3 on B.Cu: pin 48 -> C62 -> C72 -> U6 VIO
    B.trk("+3V3", [VIA[48], ("C62", "1")], 0.3, "B.Cu")
    B.trk("+3V3", [("C62", "1"), (154.58, 88.3), ("C71", "1"), (154.88, 87.65), ("U6", "5")], 0.3, "B.Cu")
    # +3V3 hub J3V3 (top-right corner): pin 36 and C64 on F.Cu; C73 / U8, C60 and C63 on B.Cu
    B.via("+3V3", *J3V3, **VS)
    # pin 36 (VDD): via at the pad's inner end straight onto C60's +3V3 pad below (block 07); J3V3 then reaches pin 36
    # through C60's B.Cu lane
    B.trk("+3V3", [U5p(36), (161.65, 91.75), V36], 0.25)
    B.via("+3V3", *V36, **VS)
    B.trk("+3V3", [J3V3, ("C64", "1")], 0.25)
    B.trk("+3V3", [J3V3, (161.85, 91.08), ("C73", "1")], 0.25, "B.Cu")
    B.trk("+3V3", [(161.85, 91.08), (161.85, 91.82), ("C60", "1")], 0.25, "B.Cu")
    B.trk("+3V3", [(161.85, 91.82), (161.85, 93.85), (161.6, 94.1), ("C63", "1")], 0.2, "B.Cu")
    B.trk("+3V3", [("C73", "1"), (163.75, 91.38), (163.75, 92.505), ("U8", "1")], 0.25, "B.Cu")
    B.trk("GND", [("C60", "2"), (160.6, 92.78), (160.0, 92.18), GND_UNDER[2]], 0.25, "B.Cu")
    B.trk("GND", [("C63", "2"), (160.4, 95.98), GND_UNDER[5]], 0.25, "B.Cu")
    # pin 24 (VDD): far via -> F.Cu to FB1 / C61; In4 north to C63 (V24B) and west to U7, R81, C71 and R41
    # (under the bottom pad row, y 99.3, between the bottom ring and the GND vias)
    B.trk("+3V3", [VIA[24], (160.75, 101.2), ("FB1", "1")], 0.3)
    # C61 (B.Cu) sits on pin 24's via; its GND pad north under the body to the GND via at pin 23
    B.trk("GND", [("C61", "2"), (161.71, 97.55), (161.01, 96.85), GND_UNDER[5]], 0.25, "B.Cu")
    B.via("+3V3", *V24B, **VS)
    B.trk("+3V3", [V24B, ("C63", "1")], 0.2, "B.Cu")
    B.trk("+3V3", [VIA[24], (161.6, 99.4), (161.6, 94.1), V24B], 0.2, "In4.Cu")
    B.trk("+3V3", [VIA[24], (160.25, 99.75), (159.8, 99.3), (154.1, 99.3), (148.75, 99.3), (148.3, 99.75),
                   (148.3, 100.6)], 0.2, "In4.Cu")
    # DRV MISO pull-up R41 (F.Cu): +3V3 from a via on the In4 lane, MISO pad to MISO's via
    B.via("+3V3", 154.1, 99.3, **VS)
    B.trk("+3V3", [("R41", "1"), (154.1, 99.3)], 0.2)
    # VDDA / VREF+ (pins 20 / 21) -> trunk x 159.0 -> FB1.2 -> analog cap row; FET NTC pull-up R33 on the trunk
    B.trk("+3V3A", [U5p(20), (158.75, 99.6), (159.0, 99.85)], 0.25)
    B.trk("+3V3A", [U5p(21), (159.25, 99.6), (159.0, 99.85), (159.0, 101.6), ("FB1", "2")], 0.25)
    B.via("+3V3A", 159.0, 99.85, **VS)                  # C66 (B.Cu) at the pins 20 / 21 junction
    B.trk("+3V3A", [("C66", "1"), (159.0, 99.85)], 0.25, "B.Cu")
    B.trk("GND", [("C66", "2"), (159.0, 97.85), GND_UNDER[3]], 0.25, "B.Cu")
    B.trk("+3V3A", [("R33", "1"), ("FB1", "2")], 0.3)
    B.trk("+3V3A", [("FB1", "2"), (159.3, 102.75), ("C17", "1")], 0.3)
    B.trk("+3V3A", [("C16", "1"), ("C17", "1")], 0.3)
    # FET NTC (pin 16) on F.Cu between the bottom-ring vias to its filter cap and pull-up
    B.trk("TEMP_FET", [U5p(16), ("C32", "1"), ("R33", "2")], 0.2)
    B.trk("DRV_MISO", [("R41", "2"), VIA[14]], 0.15)


def so_lines(B):
    """DRV8353 current-sense outputs to the ADC pins on F.Cu, nested so no two cross; each filter cap's pad 1
    sits on its line and its GND pad in the strip between two lines, with a GND via."""
    # driver side: three parallel 45-degree drops from pins 23 / 22 / 21 into the 47 ohm resistors' south pads
    B.trk("SOA_DRV", [U4p(23), (148.6, 98.55), (149.23, 99.18), ("R43", "1")], WE)
    B.trk("SOB_DRV", [U4p(22), (148.45, 99.05), (149.13, 99.73), ("R44", "1")], WE)
    B.trk("SOC_DRV", [U4p(21), (148.45, 99.55), (149.63, 100.73), ("R45", "1")], WE)
    # MCU side: risers x 150.2 / 151.75 / 152.8, nested so no two cross, into pins 8 / 9 / 10
    B.trk("SOA", [("R43", "2"), (150.2, 95.6), (150.55, 95.25), U5p(8)], WE)
    B.trk("SOB", [("R44", "2"), (151.75, 96.25), (152.25, 95.75), U5p(9)], WE)
    B.trk("SOC", [("R45", "2"), (152.8, 96.25), U5p(10)], WE)
    # 470 pF returns: C48 north of SOA to a via west of the strip (clear of the In2 INLA column at x 150.2),
    # C49 to the via in the SOA / SOB strip (south of nFAULT's In2 row, west of the B.Cu encoder lanes), C50 to a
    # via in pin 12's corner (north of the In4 +3V3 lane at y 99.3)
    for ref, v in (("C48", (149.65, 94.2)), ("C49", (150.7, 97.55)), ("C50", (154.55, 98.8))):
        B.trk("GND", [(ref, "2"), v], 0.2)
        B.via("GND", *v, **VS)


def driver_side(B):
    """U4 right column: SPI, nFAULT and AREF to two staggered via columns (XA 148.95, XB 149.65)."""
    XA, XB = 148.95, 149.65
    for n, net, x in ((30, "DRV_nCS", XB), (29, "DRV_SCK", XA), (28, "DRV_MOSI", XB), (27, "DRV_MISO", XA),
                      (26, "DRV_nFAULT", XB), (24, "+3V3A", XA)):
        y = 95.05 + 0.5 * (30 - n)
        B.trk(net, [U4p(n), (x, y)], WE)
        B.via(net, x, y, **VS)
    # AREF bypass on B.Cu (C47 under U4), its GND pad to a GND via
    B.trk("+3V3A", [(XA, 98.05), (148.25, 97.35), (145.6, 97.35), (145.2, 96.95), ("C47", "1")], 0.2, "B.Cu")
    B.trk("GND", [("C47", "2"), (144.3, 95.6)], 0.2, "B.Cu")
    B.via("GND", 144.3, 95.6)            # inside U4's exposed pad
    # nFAULT pull-up R40 (B.Cu, fed from C15) on a stub north from the XB via
    B.trk("DRV_nFAULT", [(XB, 97.05), (150.2, 96.5), (150.2, 90.7), ("R40", "2")], WS, "B.Cu")
    B.trk("+3V3", [("C15", "1"), ("R40", "1")], 0.25, "B.Cu")


def in_bus(B):
    """INHx / INLx / EN from U4's top row. U4 order (west to east) INLC INHC INLB INHB INLA INHA EN; U5's right
    column (north to south) INHC INHB INHA INLC INLB INLA. In3 carries INHC, INHB, INHA east under U5 (y 90.7 /
    91.15 / 92.75), down a column just inside the right ring and east into the ring vias; In2 carries INLC,
    INLB, INLA (y 95.25 / 95.6 / 95.95) straight east. EN (now on the left column, pin 4) ends at the left ring."""
    # U4 top-row escapes: near vias (y 93.45) for INLC INLB INLA EN, far vias (y 92.75) for INHC INHB INHA
    for n, net in ((37, "INLC"), (36, "INHC"), (35, "INLB"), (34, "INHB"), (33, "INLA"), (32, "INHA"),
                   (31, "DRV_EN")):
        x = 144.25 + 0.5 * (37 - n)
        y = 93.45 if n % 2 else 92.75
        B.trk(net, [U4p(n), (x, y)], WE)
        B.via(net, x, y, **VS)
    w = WS
    B.trk("INHC", [(144.75, 92.75), (144.75, 90.7), (162.8, 90.7), (162.8, 93.75), VIA[32]], w, "In3.Cu")
    B.trk("INHB", [(145.75, 92.75), (145.75, 91.15), (162.45, 91.15), (162.45, 94.25), VIA[31]], w, "In3.Cu")
    B.trk("INHA", [(146.75, 92.75), (162.1, 92.75), (162.1, 94.75), VIA[30]], w, "In3.Cu")
    B.trk("DRV_EN", [(147.25, 93.45), (147.45, 93.25), VIA[4]], w, "In3.Cu")
    B.trk("DRV_EN", [(147.25, 93.45), ("R42", "1")], 0.2, "B.Cu")
    B.trk("INLC", [(144.25, 93.45), (144.25, 91.25), (150.9, 91.25), (150.9, 95.25), VIA[29]], w, "In2.Cu")
    B.trk("INLB", [(145.25, 93.45), (145.25, 91.75), (150.55, 91.75), (150.55, 95.6), (162.95, 95.6), VIA[28]], w,
          "In2.Cu")
    B.trk("INLA", [(146.25, 93.45), (146.25, 92.25), (150.2, 92.25), (150.2, 95.95), (162.85, 95.95),
                   (163.15, 96.25), VIA[27]], w, "In2.Cu")


def drv_spi(B):
    """DRV8353 SPI and nFAULT from the XA / XB vias to U5. In3: nCS, SCK, MOSI east, down nested columns (x 152.25
    / 151.9 / 151.55) and east: nCS under the left pad row into pin 12's inner via, SCK / MOSI south of the
    bottom ring and up into it. In2: MISO and nFAULT the same way (columns 151.75 / 151.4), nFAULT outermost.
    The rows from the U4 side clear the left ring's lowest via (pin 7, y 94.75)."""
    w = WS
    B.trk("DRV_nCS", [(149.65, 95.05), (152.25, 95.05), (152.25, 97.55), VIA[12]], w, "In3.Cu")
    B.trk("DRV_SCK", [(148.95, 95.55), (151.9, 95.55), (151.9, 100.45), (155.25, 100.45), VIA[13]], w, "In3.Cu")
    B.trk("DRV_MOSI", [(149.65, 96.05), (151.55, 96.05), (151.55, 100.8), (156.25, 100.8), VIA[15]], w, "In3.Cu")
    B.trk("DRV_MISO", [(148.95, 96.55), (151.75, 96.55), (151.75, 100.3), (155.55, 100.3), VIA[14]], w, "In2.Cu")
    B.trk("DRV_nFAULT", [(149.65, 97.05), (151.4, 97.05), (151.4, 100.75), (157.75, 100.75), VIA[18]], w, "In2.Cu")


def north(B):
    """Everything north of U5. Layer use, so no two lanes cross:
      F.Cu   SWDIO / SWCLK up to J6's near row, AUX_nCS up to R75, LEDs, BOOT0
      In3    encoder SPI north then west from the top ring, CAN_TX north to U6, J6's +3V3 down to J3V3
      In2    SPI3 branch north to the J3 series resistors, NRST to J6, CAN_RX north to U6, +3V3 link from pin 48
             to J3V3 and from the LDO's output via, AUX_GPIO1/2 south
      B.Cu   encoder lanes south into U7, AUX_GPIO1/2 east, CAN stubs at U6
    """
    w = WS
    # ---- LEDs (F.Cu): pins 2 / 3 west out of the pad row, north past the corner to the resistors
    B.trk("LED_GREEN", [U5p(2), (152.8, 92.25), (152.8, 89.0), (153.5, 88.3), ("R61", "1")], w)
    B.trk("LED_G_K", [("R61", "2"), ("D60", "1")], 0.2)
    # red pair south of L1 / C77 (L1 took its old site): pin 3 west, north to R62, R62 -> D61 cathode
    B.trk("LED_RED", [U5p(3), (152.45, 92.75), (152.45, 91.25), (152.02, 90.82), ("R62", "1")], w)
    B.trk("LED_R_K", [("R62", "2"), (151.0, 91.78), (150.6, 92.175), ("D61", "1")], 0.2)
    # green anode: via onto C71's +3V3 pad (B.Cu); red anode: via onto R40's +3V3 pad (B.Cu), also the LDO's
    # In2 link to pin 48
    B.trk("+3V3", [("D60", "2"), (155.1, 84.162), (155.1, 87.6), LED_V], 0.2)
    B.via("+3V3", *LED_V, **VS)                     # lands on C71's +3V3 pad
    B.via("GND", *C71_GV, **VS)          # C71 (U6 VIO) return, block 08
    B.trk("GND", [("C71", "2"), (153.92, 87.77), C71_GV], 0.25, "B.Cu")
    B.trk("+3V3", [("D61", "2"), (149.7, 90.1), LDO_V], 0.2)
    B.via("+3V3", *LDO_V, **VS)
    B.trk("+3V3", [LDO_V, (148.89, 90.21), ("R40", "1")], 0.25, "B.Cu")
    B.trk("+3V3", [LDO_V, (149.55, 89.55), (154.45, 89.55), VIA[48]], 0.2, "In3.Cu")   # In2 has NRST at x 154.15
    B.trk("BOOT0", [U5p(45), (156.75, 89.1), ("R60", "1")], WE)
    B.trk("GND", [("R60", "2"), (156.25, 87.2)], 0.25)
    B.via("GND", 156.25, 87.2, **VS)

    # ---- SWD on F.Cu straight up from the pins to J6's near row (pad 2 SWDIO, pad 4 SWCLK), one 45-degree turn
    # each; C70 sits east of these lanes (r_pwr) so nothing is in the way
    B.trk("SWDIO", [U5p(37), (160.75, 80.65), ("J6", "2")], w)
    B.trk("SWCLK", [U5p(38), (160.25, 81.45), ("J6", "4")], w)
    # J6 far row through vias above it: NRST (In2 from pin 7), GND, +3V3 (In3 to J3V3)
    B.trk("NRST", [VIA[7], (154.15, 93.3), (154.15, 82.6), (157.6, 82.6), (157.6, 78.75), (158.75, 77.6)], w,
          "In2.Cu")
    B.via("NRST", 158.75, 77.6, **VS)
    B.trk("NRST", [(158.75, 77.6), ("J6", "3")], 0.2)
    B.trk("GND", [("J6", "5"), (156.85, 76.4)], 0.25)
    B.via("GND", 156.85, 76.4, **VS)     # north of the In4 +5V_AUX lane (y 77.0), 0.6 mm off FID5
    # NRST cap C67 next to pin 7 (B.Cu, below pin 7's via), its GND pad down to C50's GND via
    B.trk("NRST", [VIA[7], (152.95, 95.0), (152.95, 96.48), ("C67", "1")], 0.2, "B.Cu")
    B.trk("GND", [("C67", "2"), (154.08, 98.33), (154.55, 98.8)], 0.25, "B.Cu")
    B.via("+3V3", 160.02, 77.6, **VS)
    B.trk("+3V3", [(160.02, 77.6), ("J6", "1")], 0.2)
    B.trk("+3V3", [(160.02, 77.6), (160.4, 78.0), (160.4, 80.6), (161.3, 81.5), (161.3, 88.9), J3V3], 0.2,
          "In3.Cu")

    # ---- +3V3 link on In2: pin 48's via east to J3V3 (the LDO's link from LDO_V joins pin 48's via, above)
    B.trk("+3V3", [VIA[48], (155.75, 88.25), (161.6, 88.25), (161.85, 88.5), J3V3], 0.2, "In2.Cu")

    # ---- AUX_nCS on F.Cu to R75 (F), R75 -> J3.3
    B.trk("AUX_nCS", [U5p(46), (156.25, 89.4), (155.75, 88.9), (155.75, 82.25), (155.25, 81.75), ("R75", "1")], w)
    B.trk("AUX_nCS_C", [("R75", "2"), (152.04, 81.22), (151.37, 80.55), (150.65, 79.83), ("J3", "3")], 0.2)

    # ---- encoder SPI: In3 north and west to transfer vias (a 45-degree staircase east of L1's pad 2), then B.Cu
    # south into U7 pins 1-4 (east column, rot 180). Below the staircase the four B.Cu lanes close up to a 0.3 mm
    # pitch in one 45-degree step (x <= 151.75, west of the left ring's vias at y 93.25-94.75), run straight
    # south, and step back east into U7.
    # The staircase sits 0.25 mm further east than in the first issue so the MOSI via clears L1's pad 2 on Eaton's
    # land pattern (pad edge x 151.30; via edge 151.485, hole edge 151.61). Every via-to-lane gap is unchanged.
    for net, pin, ytop, xt in (("ENC_nCS", 39, 84.0, 153.10), ("SPI3_SCK", 40, 85.2, 152.65),
                               ("SPI3_MISO", 41, 85.8, 152.16), ("SPI3_MOSI", 42, 86.4, 151.71)):
        B.trk(net, [VIA[pin], (VIA[pin][0], ytop), (xt, ytop)], w, "In3.Cu")
        B.via(net, xt, ytop, **VS)
    B.trk("ENC_nCS", [(153.10, 84.0), (153.10, 86.95), (151.75, 88.3), (151.75, 95.3), (152.5, 96.05),
                      (152.5, 97.9), ("U7", "1")], w, "B.Cu")         # turns before the GND via at (153.5, 87.35)
    B.trk("SPI3_SCK", [(152.65, 85.2), (152.65, 86.75), (151.45, 87.95), (151.45, 95.45), (151.86, 95.86),
                       (151.86, 98.7), ("U7", "2")], w, "B.Cu")
    B.trk("SPI3_MISO", [(152.16, 85.8), (152.16, 86.8), (151.15, 87.81), (151.15, 95.6), (151.56, 96.01),
                        (151.56, 99.35), ("U7", "3")], w, "B.Cu")
    B.trk("SPI3_MOSI", [(151.71, 86.4), (150.85, 87.26), (150.85, 95.75), (151.26, 96.16),
                        (151.26, 100.0), ("U7", "4")], w, "B.Cu")
    # SPI3 branch to the J3 series resistors (R72 SCK, R74 MOSI, R73 MISO, east to west): In2 north from the
    # transfer vias (nested: SCK east, MISO, MOSI west), vias at the east edge of L1 (SCK) and in L1's pad gap
    # (MISO, MOSI, 0.6 mm or more from the SW pad), B.Cu into each resistor's MCU-side pad
    B.trk("SPI3_SCK", [(152.65, 85.2), (152.65, 83.05), (152.4, 82.8)], w, "In2.Cu")
    B.via("SPI3_SCK", 152.4, 82.8, **VS)
    B.trk("SPI3_SCK", [(152.4, 82.8), (150.15, 82.8), (149.75, 82.4), ("R72", "1")], w, "B.Cu")
    B.trk("SPI3_MISO", [(152.16, 85.8), (152.16, 83.0), (147.6, 83.0), (147.2, 82.6)], w, "In2.Cu")
    B.via("SPI3_MISO", 147.2, 82.6, **VS)
    B.trk("SPI3_MISO", [(147.2, 82.6), ("R73", "1")], w, "B.Cu")
    B.trk("SPI3_MOSI", [(151.71, 86.4), (151.1, 85.79), (151.1, 83.6), (147.85, 83.6)], w, "In2.Cu")
    B.via("SPI3_MOSI", 147.85, 83.6, **VS)
    B.trk("SPI3_MOSI", [(147.85, 83.6), (148.7, 82.75), ("R74", "1")], w, "B.Cu")
    for ref, conn in (("R72", "4"), ("R74", "5"), ("R73", "6")):
        x2 = B.P(ref, "2")[0]
        B.trk(B.net_of(ref, "2"), [(ref, "2"), (x2, 80.3), ("J3", conn)], 0.2, "B.Cu")

    # ---- CAN logic to U6 (B.Cu, rot 180: TX pin 1 north-east, RX pin 4 south-east): CAN_TX In3 and CAN_RX
    # In2 straight north from the right ring's two top vias
    B.trk("CAN_TX", [VIA[34], (163.3, 89.0), (163.55, 88.75), (163.55, 83.35), (162.9, 82.7)], w, "In3.Cu")
    B.via("CAN_TX", 162.9, 82.7, **VS)
    B.trk("CAN_TX", [(162.9, 82.7), ("U6", "1")], w, "B.Cu")
    B.trk("CAN_RX", [VIA[33], (163.75, 87.25), (163.0, 86.5), (162.9, 86.5)], w, "In2.Cu")
    B.via("CAN_RX", 162.9, 86.5, **VS)
    B.trk("CAN_RX", [(162.9, 86.5), ("U6", "4")], w, "B.Cu")

    can_bus(B)

    # ---- C64's GND pad on a trace to its own via, kept out of the fill (one pad solid in the fill and the
    # other on a 0.25 mm trace risks tombstoning)
    B.via("GND", 162.6, 87.03, **VS)
    B.trk("GND", [("C64", "2"), (162.6, 87.03)], 0.25)
    B.no_pour("C64", {"2"})


def can_bus(B):
    """CANH / CANL together on In2 (block 08: one layer, over the In1 GND plane), 0.65 mm apart: from vias
    north-west of U6 west along y 80.35 / 81.0 (south of J3's pins, north of U1's pins), south past MECH1's
    (134.5, 84.5) hole on x 136.8 / 137.25, west along y 86.9 / 87.5 to J1, and J1 -> J2 between the pin columns
    (x 129.27 / 129.77). Stubs on B.Cu: TVS D70 to J1.1 / J1.4, the termination switch K1.4 from J1.1, R71's CANL
    pad through a via onto the In2 CANL lane (south of J1.6; no via in D1's VBUS pour)."""
    w = 0.2
    # U6 pins to vias north-west of U6 (B.Cu, west of U6's GND pin 8)
    B.via("GND", 157.55, 83.35, **VS)    # U6 pin 8 (GND) under U6's body (block 08)
    B.trk("GND", [("U6", "8"), (156.9, 82.695), (157.55, 83.345)], 0.25, "B.Cu")
    B.trk("CANH", [("U6", "7"), (154.75, 83.965), (154.75, 80.7), CANH_V], w, "B.Cu")
    B.via("CANH", *CANH_V, **VS)
    B.trk("CANL", [("U6", "6"), (154.2, 85.235), CANL_V], w, "B.Cu")
    B.via("CANL", *CANL_V, **VS)
    B.trk("CANH", [CANH_V, (136.8, 80.35), (136.8, 87.1), (129.77, 87.1), (129.27, 87.6), (129.27, 103.5),
                   (128.77, 104.0), ("J2", "1")], w, "In2.Cu")
    B.trk("CANH", [("J1", "1"), (129.27, 90.0)], w, "In2.Cu")
    B.trk("CANL", [CANL_V, (154.0, 81.0), (137.25, 81.0), (137.25, 87.5), (131.52, 87.5), (131.02, 88.0),
                   ("J1", "4")], w, "In2.Cu")
    B.trk("CANL", [("J1", "4"), (129.77, 90.3), (129.77, 103.7), (130.07, 104.0), ("J2", "4")], w, "In2.Cu")
    # TVS D70 (B.Cu): CANH pad to J1.1, CANL pad east of its GND pad and down to J1.4
    B.trk("CANH", [("D70", "1"), ("J1", "1")], w, "B.Cu")
    # (x 131.45: outside the (134.5, 84.5) screw-head ring)
    B.trk("CANL", [("D70", "2"), (131.45, 84.95), (131.45, 89.05)], w, "B.Cu")
    # termination switch K1 (B.Cu, rot 270: TERM_LED NW, GND NE, CANH SW, TERM_MID SE): CANH from J1.1 between
    # J1's CAN and GND rows; TERM_MID to R71; R71's CANL pad down to a via onto the In2 CANL lane
    B.trk("CANH", [("J1", "1"), (128.97, 90.95), (129.52, 91.5), (132.25, 91.5), (132.45, 91.7), (132.45, 92.675),
                   ("K1", "4")], w, "B.Cu")
    B.trk("TERM_MID", [("K1", "3"), (133.8, 93.6), ("R71", "1")], w, "B.Cu")
    B.via("CANL", 133.4, 97.3, **VS)
    B.trk("CANL", [("R71", "2"), (133.4, 97.3)], w, "B.Cu")
    B.trk("CANL", [(133.4, 97.3), (130.07, 97.3), (129.77, 97.0)], w, "In2.Cu")
    B.trk("TERM_LED", [("R70", "2"), (132.89, 90.15), (133.0, 90.26), ("K1", "1")], w, "B.Cu")
    B.via("GND", 134.65, 90.65, **VS)
    B.trk("GND", [("K1", "2"), (134.65, 90.65)], 0.25, "B.Cu")
    # termination enable: U5 pin 26's via -> In4 west and up a column just inside the right ring (x 162.65),
    # west at y 91.15 under the INH / INL bus (it crosses under the bottom-side encoder / SPI3 / nFAULT lanes,
    # x 150.2-152.5: a 0.45 mm gap in their In4 reference), down to y 92.3 west of U3 (south of the 16 V feedback
    # parts' bottom-side traces), north on x 135.4 to the via at R70.1
    B.trk("CAN_TERM_EN", [VIA[26], (162.65, 96.1), (162.65, 91.65), (162.15, 91.15), (141.9, 91.15),
                          (140.75, 92.3), (135.85, 92.3), (135.4, 91.85), (135.4, 89.9), (134.95, 89.45), CTE_V], w,
          "In4.Cu")
    B.via("CAN_TERM_EN", *CTE_V, **VS)
    B.trk("CAN_TERM_EN", [CTE_V, ("R70", "1")], w, "B.Cu")


def east(B):
    """AUX GPIOs, RS-422 and the motor NTC east and south-east of U5."""
    w = WS
    # AUX_GPIO1 / 2: B.Cu east north of the top ring, In2 south past U8, B.Cu into the series resistors
    B.trk("AUX_GPIO1", [VIA[43], (157.75, 88.0), (164.75, 88.0)], w, "B.Cu")
    B.via("AUX_GPIO1", 164.75, 88.0, **VS)
    B.trk("AUX_GPIO2", [VIA[44], (157.25, 87.5), (164.3, 87.5)], w, "B.Cu")
    B.via("AUX_GPIO2", 164.3, 87.5, **VS)
    B.trk("AUX_GPIO2", [(164.3, 87.5), (164.3, 88.5), (165.2, 89.4), (165.2, 93.4)], w, "In2.Cu")
    B.via("AUX_GPIO2", 165.2, 93.4, **VS)
    B.trk("AUX_GPIO2", [(165.2, 93.4), ("R78", "1")], w, "B.Cu")
    B.trk("AUX_GPIO1", [(164.75, 88.0), (164.75, 88.4), (165.65, 89.3), (165.65, 99.2)], w, "In2.Cu")
    B.via("AUX_GPIO1", 165.65, 99.2, **VS)
    B.trk("AUX_GPIO1", [(165.65, 99.2), ("R77", "1")], w, "B.Cu")
    B.trk("AUX_GPIO2_C", [("R78", "2"), (167.3, 94.79), (167.3, 98.2), (167.95, 98.85), ("J4", "4")], 0.2, "B.Cu")
    B.trk("AUX_GPIO1_C", [("R77", "2"), (166.36, 100.1), ("J4", "3")], 0.2, "B.Cu")

    # RS-422 logic on In3: RX from the right ring (pin 25) east and north, TX from the bottom ring (pin 22) east
    # under the NTC parts and north, to vias west of U8's pins
    B.trk("RS422_RX", [VIA[25], (164.3, 96.7), (164.3, 91.235)], w, "In3.Cu")
    B.via("RS422_RX", 164.3, 91.235, **VS)
    B.trk("RS422_RX", [(164.3, 91.235), ("U8", "2")], w, "B.Cu")
    B.trk("RS422_TX", [VIA[22], (160.25, 100.75), (164.75, 100.75), (164.75, 90.4), (164.3, 89.97)], w, "In3.Cu")
    B.via("RS422_TX", 164.3, 89.97, **VS)
    B.trk("RS422_TX", [(164.3, 89.97), ("U8", "3")], w, "B.Cu")
    # U8 decoupling C73's GND to a via west of it, north of the INHC lane's corner and west of the CAN lanes
    # (its +3V3 pad is on the J3V3 lane, local())
    B.trk("GND", [("C73", "2"), (162.45, 90.0)], 0.25, "B.Cu")
    B.via("GND", 162.45, 90.0, **VS)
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

    # motor NTC: pin 17's via -> In2 north-east under the bottom pad row, east, south -> via -> F.Cu to R80
    # (TEMP_MOTOR pad) and the filter cap C75
    B.trk("TEMP_MOTOR", [VIA[17], (157.7, 99.35), (161.75, 99.35), (161.75, 101.6)], w, "In2.Cu")
    B.via("TEMP_MOTOR", 161.75, 101.6, **VS)
    B.trk("TEMP_MOTOR", [(161.75, 101.6), (161.75, 100.49), ("R80", "2"), ("C75", "1")], 0.2)
    B.via("GND", 164.2, 99.6, **VS)      # C75 return (block 08)
    B.trk("GND", [("C75", "2"), (164.48, 99.88), (164.2, 99.6)], 0.25)
    B.trk("TEMP_MOTOR_C", [("R80", "1"), ("R79", "2")], 0.2)


def route(B):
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
    for ref, pad, x, y in (("C62", "2", 153.3, 90.2),        # U5 pins 1 / 48 (south of C62, clear of the LED
                           ("D70", "3", 130.5, 86.6)):    # lanes and the In3 INH rows); CAN ESD, solid pad
        B.via("GND", x, y, **VS)
        B.trk("GND", [(ref, pad), (x, y)], 0.3, "B.Cu")
    B.solid("D70", pads={"3"})
