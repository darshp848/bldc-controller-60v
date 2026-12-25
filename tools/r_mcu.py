"""MCU block: STM32G491 (U5, F.Cu, LQFP-48 at 160.75, 94.5) placement of its support parts, pin fan-out and the
driver <-> MCU signals. Nothing may sit under L1's body on F.Cu and no via anywhere under it (L1's footprint rule area,
x 143.03-154.73, y 80.65-91.65); bottom-side and inner-layer tracks pass under it.

Fan-out: every U5 pin that leaves the top side drops to a via in a staggered ring around the package (near row
0.40 mm beyond the pad tips, far row 0.85 mm; a trace to a far via runs between two near vias). Pins 11 and 12
drop to vias just inside the pad row instead (the B.Cu encoder lanes and U7's pads sit outside the bottom-left
corner), the supply pins join on F.Cu (1 to 48 under the body, 36 to a +3V3 via in the top-right corner) and the
ground pins run inward to GND vias under the body. Bottom-side parts under U5 sit inside the ring.
The CAN transceiver U6 sits above U5 (where MAB has it, between U4 and U5, its pads sat on both via rings).
"""
from rconst import VS, WE, WS, U4p, U5p

# U5 and its private parts sit DX east of the first issue's spot (158.0, 94.5): L1's Panasonic body (D12) needs
# its courtyard (x <= 155.16) clear of U5's (x >= 152.805 before the move) and its F.Cu / via keep-out
# (x 143.03-154.73, y 80.65-91.65) clear of U5's pads and fan-out vias. 2.36 mm is the courtyard minimum; 2.75 mm
# (the owner's figure, 11 Dec 2026) leaves 1.1 mm between the keep-out and U5's left pad tips for lanes.
DX = 2.75


def S(x):
    """x of a U5-group item, given its first-issue value"""
    return round(x + DX, 4)


TIP = {"L": S(153.1), "R": S(162.9), "T": 89.6, "B": 99.4}      # LQFP-48 pad tips (body 7 x 7, 9.8 mm tip to tip)
NEAR = {"L": S(152.7), "R": S(163.3), "T": 89.2, "B": 99.8}
FAR = {"L": S(152.25), "R": S(163.75), "T": 88.75, "B": 100.25}
# pin -> ring ("n" near / "f" far). F.Cu only: 2 / 3 (LEDs), 8-10 (SO), 16 (FET NTC), 20 / 21 (VDDA, VREF+),
# 37 / 38 (SWD), 45 (BOOT0), 46 (AUX_nCS); 1 joins 48 and 36 joins J3V3 on F.Cu; 19 / 23 / 35 / 47 are VSS.
FAN = {4: "f", 5: "n", 6: "f", 7: "n",
       13: "n", 14: "f", 15: "n", 17: "n", 18: "f", 22: "f", 24: "f",
       25: "f", 26: "n", 27: "f", 28: "n", 29: "f", 30: "n", 31: "f", 32: "n", 33: "f", 34: "n",
       39: "f", 40: "n", 41: "f", 42: "n", 43: "f", 44: "n", 48: "f"}
VIA = {11: (S(155.4), 96.75), 12: (S(155.05), 97.55)}      # pin -> fan-out via (11 / 12 inside the pad row)
J3V3 = (164.35, 89.45)     # +3V3 hub north of the right pad row: pin 48's In3 lane, C64 (F.Cu), V36 (B.Cu)
V24B = (S(161.0), 93.5)    # +3V3 via under the body: In4 lane from pin 24 to C63
GND_UNDER = tuple((S(x), y) for x, y in ((157.6, 91.95), (158.8, 91.95), (160.0, 91.95), (158.2, 97.05),
                                         (159.4, 97.05), (160.4, 96.85)))
V36 = (164.35, 91.7)       # +3V3: via in pin 36's pad (0.4 mm off pin 35's) onto C60 / C63 / U8.1 (B.Cu)
P1V = (155.2, 91.75)       # +3V3: pin 1's via, In3 lane from the LDO / LED anode via
LEDV = (149.412, 92.75)    # +3V3: in D60's anode pad; D61's anode (F.Cu), R40.1 / C15 (B.Cu, LDO output), In3
#                            east to P1V, In4 south to U7
J6V = (157.75, 86.45)      # +3V3: J6.1's In3 lane onto the C62 -> U6.5 lane (B.Cu)
C71GV = (155.0, 88.75)     # GND: C71, C62, C15 / U3 returns, east of L1's keep-out (x >= 154.96)
C10GV = (156.6, 82.7)      # GND: in C10.2 (F.Cu) and U6.8 (B.Cu)
CANH_V = (158.0, 83.965)   # CAN pair vias under U6's body, east of pins 7 / 6 and of C10's pads
CANL_V = (157.75, 85.235)
CRXV = (164.15, 87.6)      # CAN_RX via east of the SWD lanes, south-west of MECH1's screw-head ring
CTE_V = (134.5, 89.45)     # CAN_TERM_EN at R70 (In4 lane from pin 26)
C48GV = (154.25, 93.75)    # 470 pF returns (block 04): C48 north of its GND pad, C50 in its GND pad
C50GV = (153.76, 97.1)
R60GV = (159.6, 82.0)      # GND: stitches the top-side fill island that holds R60.2 (BOOT0 pull-down)
C67GV = (157.3, 98.8)      # NRST cap return
R41V = (156.64, 99.3)      # +3V3 onto R41.1 from pin 24's In4 lane
U7X = 154.0                # encoder SPI via column beside U7's east pad ends
RXV = (168.0, 90.595)      # RS-422 logic vias under U8's body, west of the In4 +5V_AUX lane (x 168.6)
TXV = (168.0, 89.325)
U8GV = (165.4, 87.85)      # GND: U8.4 (B.Cu) and C64.2 (F.Cu)
UGV = (169.3, 93.2)        # GND: C74 / C73 (B.Cu), R84 (F.Cu)
C75GV = (167.85, 100.95)   # GND: C75 (motor NTC filter)


def side(n):
    return "L" if n <= 12 else "B" if n <= 24 else "R" if n <= 36 else "T"


def place(B):
    mv = B.move
    mv("U5", S(158.0), 94.5, 0, "F")
    # CAN transceiver above U5 (pins 1-4 east: TX, GND, +5V, RX; 5-8 west: +3V3, CANL, CANH, GND)
    mv("U6", 158.5, 84.6, 180, "B")
    # SWD tag-connect rotated so SWDIO / SWCLK are on the row facing U5 (reached on F.Cu); +3V3, NRST, GND row
    # faces the board edge and is reached through vias. Moved 2.55 mm east of MAB's spot: its west hole sat on
    # J3.1 and its courtyard on J3's.
    mv("J6", 158.75, 79.3, 180, "F")
    # NRST cap next to pin 7 (block 07): bottom side below pin 7's via, NRST pad west, GND pad east
    mv("C67", S(153.6), 96.65, 0, "B")
    # status LEDs west of U5 (top side) between L1's keep-out and U4, both sinking into PC13 / PC14 (they must not
    # source): pin -> resistor -> cathode, anode -> +3V3. Green on pin 2's row, red one row lower.
    # (south of L1's courtyard; the anodes share one via, LEDV, in D60's anode pad)
    mv("R61", 152.85, 92.4, 180, "F")
    mv("D60", 150.2, 92.4, 180, "F")    # cathode east toward R61, anode west
    mv("R62", 152.85, 94.0, 180, "F")
    mv("D61", 150.2, 94.0, 180, "F")
    mv("R60", S(156.6), 88.2, 90, "F")     # BOOT0 pull-down, BOOT0 pad south toward pin 45
    # 8 MHz crystal and load caps under U5's left half
    mv("Y1", S(156.3), 94.3, 270, "B")     # HSE_IN pad top-right, HSE_OUT pad bottom-left
    mv("C68", S(155.0), 91.05, 90, "B")
    mv("C69", S(157.15), 97.6, 270, "B")
    # VDD decoupling on B.Cu: pins 1 / 48 at C62, pins 24 / 36 at C60 / C63 (+3V3 pads north, inside the ring)
    mv("C62", S(154.1), 89.6, 180, "B")
    mv("R86", 167.35, 89.5, 90, "F")         # RS422_TX pull-up: +3V3 pad south beside C64.1, TX pad north at TXV
    # SPI3 pull-downs on the B.Cu lanes under L1: signal pads on the lanes, GND pads in the bottom fill
    mv("R87", 152.2, 82.82, 90, "B")
    mv("R88", 152.0, 86.38, 270, "B")
    mv("C64", S(163.4), 88.98, 90, "F")    # 4.7 uF bulk; GND pad top y 87.755, 3.255 mm from the (165.5, 84.5) screw
    mv("C60", S(161.2), 92.3, 270, "B")
    mv("C63", S(161.2), 94.6, 270, "B")
    # RS-422 group north-east of U5 (U8 0.64 mm north of the first issue's spot, its west pins 1.4 mm east of U5's
    # moved right ring; its pin 4 pad top at y 87.755 is 3.255 mm from the (165.5, 84.5) screw: standoff radius 2.4
    # + M2.5 shift 0.35 + 0.5 mm margin = 3.25); decoupling C74 / C73 south of pin 1, series resistors R77 / R78
    # west of J4.3 / J4.4 (pad 2 straight onto the pin), termination R76 on F.Cu beside J4's A / B pins
    mv("U8", 168.2, 89.96, 0, "B")
    mv("C74", 167.75, 93.2, 0, "B")
    mv("C73", 167.75, 94.2, 0, "B")
    mv("R78", 168.0, 98.85, 0, "B")
    mv("R77", 168.0, 100.1, 0, "B")
    mv("R76", 167.9, 94.475, 90, "F")
    # CAN termination: R71 turned so TERM_MID faces K1.3's lane; R70 (switch LED) beside K1.1
    mv("R71", 135.25, 103.5, 0, "B")
    mv("R70", 143.6, 91.5, 180, "B")
    # current-sense outputs (block 04): 47 ohm at U4 (R43-R45, pad 1 south on the driver side, pad 2 north at the
    # foot of each line's riser), 470 pF at the MCU end (see so_lines)
    mv("R43", 150.2, 98.7, 90, "F")
    mv("R44", 151.75, 99.25, 90, "F")
    mv("R45", 152.8, 100.25, 90, "F")
    mv("C48", S(151.5), 94.7, 90, "F")     # pad 1 south on SOA's run into pin 8, GND pad north
    mv("C49", 151.27, 96.9, 180, "F")   # pad 1 east on SOB's riser, GND pad west at the strip's GND via
    mv("C50", 153.28, 97.1, 0, "F")     # pad 1 west on SOC's riser, GND pad east on its own via (north of U7's)
    # encoder supply (block 08): R81 (0 ohm, VDD3V3 to +3V3) bridging pins 12 / 11, C72 (100 nF) beside it on +3V3
    mv("R81", 145.6, 99.6, 90, "B")     # +3V3 pad south at pin 11's row, ENC_V3 pad north at pin 12's
    mv("C72", 144.55, 99.6, 90, "B")    # +3V3 pad south beside R81's, GND pad north
    # crystal drive-level link (block 07): 0 ohm between pin 6's via and the Y1.3 / C69 node, bottom side
    mv("R63", S(153.75), 95.15, 270, "B")
    # below U5 on F.Cu: FET-NTC filter and pull-up, VDDA ferrite and caps, VDD (pin 24) cap
    mv("C32", S(156.75), 101.4, 270, "F")  # TEMP_FET pad north on pin 16's lane
    mv("R33", S(157.8), 101.45, 90, "F")   # TEMP_FET pad north, +3V3A pad south toward FB1
    mv("FB1", S(159.9), 102.0, 180, "F")
    for ref, x in (("C16", 156.3), ("C65", 158.3), ("C17", 159.3)):
        mv(ref, S(x), 103.9, 270, "F")
    # block 07: C61 (VDD pin 24) on the bottom with its +3V3 pad on pin 24's via; C66 (VREF+) on the bottom under
    # the pins 19-21 corner, its +3V3A pad on a via at the pins 20 / 21 junction, its GND pad to pin 19's GND via
    mv("C61", S(160.75), 99.77, 90, "B")   # vertical: +3V3 pad on pin 24's via, GND pad north toward pin 23's via
    mv("C66", S(159.0), 98.85, 90, "B")
    # VBUS sense divider and filter on B.Cu beside the bus cap C108 (VBUS pad shared)
    mv("R1", 161.1, 103.25, 0, "B")
    mv("R2", 163.9, 102.7, 0, "B")
    mv("C4", 163.9, 104.0, 0, "B")
    # motor-NTC series resistor, filter and pull-up, on F.Cu right of U5's bottom side
    mv("R80", S(162.6), 101.0, 90, "F")    # TEMP_MOTOR pad top, TEMP_MOTOR_C pad bottom
    mv("C75", S(164.0), 100.49, 0, "F")
    mv("R79", S(164.0), 101.51, 180, "F")
    # pull-ups / pull-down at the driver end of their lines
    mv("R40", 149.4, 90.4, 0, "B")      # nFAULT pull-up, on a B.Cu stub from U4's nFAULT via, fed from C15
    mv("R42", 147.75, 92.35, 90, "B")   # DRV EN pull-down beside EN's U4 escape via
    mv("R41", S(154.4), 100.6, 0, "F")     # DRV MISO pull-up west of MISO's fan-out via, +3V3 pad west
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
    B.trk("VBUS_SENSE", [U5p(11), (S(154.85), 96.75), VIA[11]], WE)
    B.trk("DRV_nCS", [U5p(12), (S(154.75), 97.25), VIA[12]], WE)
    for n in (11, 12):
        B.via(B.net_of("U5", str(n)), *VIA[n], **VS)
    # VSS pins inward to GND vias under the body
    for x, y in GND_UNDER:
        B.via("GND", x, y)
    B.trk("GND", [U5p(47), (S(155.75), 91.5), (S(157.15), 91.5), GND_UNDER[0]], 0.2)
    B.trk("GND", [U5p(35), (S(160.3), 92.25), GND_UNDER[2]], 0.2)
    B.trk("GND", [U5p(19), GND_UNDER[3]], 0.2)
    B.trk("GND", [U5p(23), GND_UNDER[5]], 0.2)
    # VBAT (pin 1) to VDD (pin 48) under the body
    B.trk("+3V3", [U5p(1), (S(154.95), 91.75), (S(155.25), 91.45), U5p(48)], 0.25)


def local(B):
    """Short connections at U5: crystal, VDD / VDDA decoupling, the +3V3 hub, VDDA and FET NTC parts."""
    b = "B.Cu"
    # crystal (B.Cu): HSE_IN to the top-right pad and C68, HSE_OUT to the bottom-left pad and C69
    B.trk("HSE_IN", [VIA[5], (S(153.45), 93.0), (S(154.25), 92.2), (S(156.15), 92.2), ("Y1", "1")], 0.2, b)
    B.trk("HSE_IN", [(S(155.0), 92.2), ("C68", "1")], 0.2, b)
    B.trk("HSE_OUT", [VIA[6], (S(153.33), 94.25), ("R63", "1")], WE, b)
    B.trk("HSE_OUT_X", [("R63", "2"), ("Y1", "3")], 0.2, b)
    B.trk("HSE_OUT_X", [("Y1", "3"), (S(157.15), 97.1)], 0.2, b)           # 45 deg into C69.1
    B.trk("GND", [("C69", "2"), GND_UNDER[3]], 0.2, b)
    B.trk("GND", [("C68", "2"), (S(155.31), 90.7), (S(156.0), 91.2), (S(157.3), 91.2), (S(157.6), 91.5), GND_UNDER[0]], 0.2, b)
    # +3V3 on B.Cu: pin 48's via -> C62 -> U6 pin 5 (VIO); C71 at pin 5's west end; J6's +3V3 via (J6V) on the
    # C62 -> U6.5 lane
    B.trk("+3V3", [VIA[48], ("C62", "1")], 0.3, b)
    B.trk("+3V3", [("C62", "1"), (157.33, 86.9), (156.95, 86.52)], 0.3, b)
    B.trk("+3V3", [("C71", "1"), (154.52, 86.505), ("U6", "5")], 0.3, b)
    B.via("+3V3", *J6V, **VS)
    B.trk("+3V3", [J6V, (157.0, J6V[1])], 0.25, b)
    # C71 and C62 returns, and the LDO's C15 / U3 return: one GND via east of L1's keep-out (x >= 154.96)
    B.via("GND", *C71GV, **VS)
    B.trk("GND", [("C71", "2"), (154.2, 88.5), (154.75, 88.5), C71GV], 0.25, b)
    B.trk("GND", [("C62", "2"), (155.3, 89.6), (155.0, 89.3), C71GV], 0.25, b)
    # +3V3 hub J3V3 (top-right corner, north of the In3 INH rows): pin 48's In3 lane, C64 on F.Cu, V36 on B.Cu
    B.via("+3V3", *J3V3, **VS)
    B.via("+3V3", *V36, **VS)                                       # in pin 36's pad
    B.trk("+3V3", [J3V3, (164.655, 89.755), ("C64", "1")], 0.25)
    B.trk("+3V3", [J3V3, V36], 0.25, b)
    B.trk("+3V3", [V36, (164.23, V36[1])], 0.25, b)                 # into C60.1
    B.trk("+3V3", [V36, (164.6, 91.95), (164.6, 93.85), (164.35, 94.1), ("C63", "1")], 0.2, b)
    B.trk("GND", [("C60", "2"), (S(160.6), 92.78), (S(160.0), 92.18), GND_UNDER[2]], 0.25, b)
    B.trk("GND", [("C63", "2"), (S(160.4), 95.98), GND_UNDER[5]], 0.25, b)
    # U8 supply: V36 -> U8.1 -> C74 (100 nF) -> C73 (1 uF) south of pin 1; their returns to one GND via (UGV)
    B.trk("+3V3", [V36, (165.725, V36[1])], 0.25, b)                # straight east into U8.1 (pad y 91.565-92.165)
    B.trk("+3V3", [("U8", "1"), (166.9, 91.865), (167.27, 92.235), ("C74", "1"), ("C73", "1")], 0.25, b)
    B.via("GND", *UGV, **VS)
    B.trk("GND", [("C74", "2"), UGV], 0.25, b)
    B.trk("GND", [("C73", "2"), (169.23, 93.2)], 0.25, b)
    # pin 24 (VDD): far via -> F.Cu to FB1 / C61; In4 north to C63 (V24B) and west to R41's +3V3 via
    B.trk("+3V3", [VIA[24], (S(160.75), 101.2), ("FB1", "1")], 0.3)
    B.trk("GND", [("C61", "2"), (S(160.75), 97.2), GND_UNDER[5]], 0.25, b)   # straight north beside pins 23/24
    B.via("+3V3", *V24B, **VS)
    B.trk("+3V3", [V24B, ("C63", "1")], 0.2, b)
    B.trk("+3V3", [VIA[24], (S(161.6), 99.4), (S(161.6), 94.1), V24B], 0.2, "In4.Cu")
    B.trk("+3V3", [VIA[24], (S(160.25), 99.75), (S(159.8), 99.3), R41V], 0.2, "In4.Cu")
    B.via("+3V3", *R41V, **VS)
    B.trk("+3V3", [R41V, ("R41", "1")], 0.2)
    # VDDA / VREF+ (pins 20 / 21) -> trunk -> FB1.2 -> analog cap row; FET NTC pull-up R33 on the trunk
    B.trk("+3V3A", [U5p(20), (S(158.75), 99.6), (S(159.0), 99.85)], 0.25)
    B.trk("+3V3A", [U5p(21), (S(159.25), 99.6), (S(159.0), 99.85), (S(159.0), 101.6), ("FB1", "2")], 0.25)
    B.via("+3V3A", S(159.0), 99.85, **VS)                  # C66 (B.Cu) at the pins 20 / 21 junction
    B.trk("+3V3A", [("C66", "1"), (S(159.0), 99.85)], 0.25, b)
    B.trk("GND", [("C66", "2"), (S(159.0), 97.85), GND_UNDER[3]], 0.25, b)
    B.trk("+3V3A", [("R33", "1"), ("FB1", "2")], 0.3)
    B.trk("+3V3A", [("FB1", "2"), (S(159.3), 102.75), ("C17", "1")], 0.3)
    B.trk("+3V3A", [("C16", "1"), ("C17", "1")], 0.3)
    B.trk("TEMP_FET", [U5p(16), ("C32", "1"), ("R33", "2")], 0.2)
    B.trk("DRV_MISO", [("R41", "2"), VIA[14]], 0.15)


def so_lines(B):
    """DRV8353 current-sense outputs to the ADC pins on F.Cu, nested so no two cross; each filter cap's pad 1
    sits on its line and its GND pad in the strip between two lines, with a GND via."""
    B.trk("SOA_DRV", [U4p(23), (148.6, 98.55), (149.23, 99.18), ("R43", "1")], WE)
    B.trk("SOB_DRV", [U4p(22), (148.45, 99.05), (149.13, 99.73), ("R44", "1")], WE)
    B.trk("SOC_DRV", [U4p(21), (148.45, 99.55), (149.63, 100.73), ("R45", "1")], WE)
    # MCU side: risers x 150.2 / 151.75 / 152.8 at the resistors, then east along the pins' rows into 8 / 9 / 10
    B.trk("SOA", [("R43", "2"), (150.2, 95.6), (150.55, 95.25), U5p(8)], WE)
    B.trk("SOB", [("R44", "2"), (151.75, 96.25), (152.25, 95.75), U5p(9)], WE)
    B.trk("SOC", [("R45", "2"), (152.8, 96.25), U5p(10)], WE)
    # 470 pF returns: C48 to a via north of its GND pad (south of DRV_EN's In3 row; the In4 encoder columns pass
    # west of it), C49 to a via in the SOA / SOB strip, C50 on a via in its GND pad (south of DRV_nCS's In3 row,
    # north of U7's SPI vias)
    B.trk("GND", [("C48", "2"), C48GV], 0.2)
    B.trk("GND", [("C49", "2"), (150.7, 97.55)], 0.2)
    for v in (C48GV, (150.7, 97.55), C50GV):
        B.via("GND", *v, **VS)


def driver_side(B):
    """U4 right column: SPI, nFAULT and AREF to two staggered via columns (XA 148.95, XB 149.65)."""
    XA, XB = 148.95, 149.65
    for n, net, x in ((30, "DRV_nCS", XB), (29, "DRV_SCK", XA), (28, "DRV_MOSI", XB), (27, "DRV_MISO", XA),
                      (26, "DRV_nFAULT", XB), (24, "+3V3A", XA)):
        y = 95.05 + 0.5 * (30 - n)
        B.trk(net, [U4p(n), (x, y)], WE)
        B.via(net, x, y, **VS)
    B.trk("+3V3A", [(XA, 98.05), (148.25, 97.35), (145.6, 97.35), (145.2, 96.95), ("C47", "1")], 0.2, "B.Cu")
    B.trk("GND", [("C47", "2"), (144.3, 95.6)], 0.2, "B.Cu")
    B.via("GND", 144.3, 95.6)            # inside U4's exposed pad
    # nFAULT pull-up R40 (B.Cu) on a stub north from the XB via; R40's +3V3 pad from the LDO's C15 (and LEDV)
    B.trk("DRV_nFAULT", [(XB, 97.05), (150.2, 96.5), (150.2, 90.7), ("R40", "2")], WS, "B.Cu")
    B.trk("+3V3", [(147.9, 90.4), ("R40", "1")], 0.25, "B.Cu")


def in_bus(B):
    """INHx / INLx / EN from U4's top row to U5's right ring. In3 carries INHC / INHB / INHA east under L1 and U5
    (y 90.4 / 90.8 / 91.2), down columns just inside the right ring; In2 carries INLC / INLB / INLA
    (y 95.25 / 95.6 / 95.95) straight east."""
    for n, net in ((37, "INLC"), (36, "INHC"), (35, "INLB"), (34, "INHB"), (33, "INLA"), (32, "INHA"),
                   (31, "DRV_EN")):
        x = 144.25 + 0.5 * (37 - n)
        y = 93.45 if n % 2 else 92.75
        B.trk(net, [U4p(n), (x, y)], WE)
        B.via(net, x, y, **VS)
    w = WS
    B.trk("INHC", [(144.75, 92.75), (144.75, 90.4), (S(162.8), 90.4), (S(162.8), 93.75), VIA[32]], w, "In3.Cu")
    B.trk("INHB", [(145.75, 92.75), (145.75, 90.8), (S(162.45), 90.8), (S(162.45), 94.25), VIA[31]], w,
          "In3.Cu")
    B.trk("INHA", [(146.75, 92.75), (146.75, 91.2), (S(162.1), 91.2), (S(162.1), 94.75), VIA[30]], w, "In3.Cu")
    # DRV_EN: In3 east along y 93.3 (south of the LED anode via) into pin 4's far via; pull-down R42 on B.Cu
    B.trk("DRV_EN", [(147.25, 93.45), (147.4, 93.3), VIA[4]], w, "In3.Cu")
    B.trk("DRV_EN", [(147.25, 93.45), ("R42", "1")], 0.2, "B.Cu")
    B.trk("INLC", [(144.25, 93.45), (144.25, 91.25), (150.9, 91.25), (150.9, 95.25), VIA[29]], w, "In2.Cu")
    B.trk("INLB", [(145.25, 93.45), (145.25, 91.75), (150.55, 91.75), (150.55, 95.6), (S(162.95), 95.6),
                   VIA[28]], w, "In2.Cu")
    B.trk("INLA", [(146.25, 93.45), (146.25, 92.25), (150.2, 92.25), (150.2, 95.95), (S(162.85), 95.95),
                   (S(163.15), 96.25), VIA[27]], w, "In2.Cu")


def drv_spi(B):
    """DRV8353 SPI and nFAULT from the XA / XB vias to U5's bottom-left vias. In3: nCS east, down x 152.25, east
    along y 96.6 under the left pad row into pin 12's inner via; SCK / MOSI down nested columns (x 151.9 / 151.55)
    and east south of the bottom ring, up into it. In2: MISO and nFAULT the same way (columns 151.75 / 151.4),
    nFAULT outermost. The rows south of U7's SPI vias (x 154.0) clear them by 0.15 mm or more."""
    w = WS
    B.trk("DRV_nCS", [(149.65, 95.05), (152.25, 95.05), (152.25, 96.6), (S(154.1), 96.6), VIA[12]], w, "In3.Cu")
    B.trk("DRV_SCK", [(148.95, 95.55), (151.9, 95.55), (151.9, 100.45), (S(155.25), 100.45), VIA[13]], w,
          "In3.Cu")
    B.trk("DRV_MOSI", [(149.65, 96.05), (151.55, 96.05), (151.55, 100.8), (S(156.25), 100.8), VIA[15]], w,
          "In3.Cu")
    B.trk("DRV_MISO", [(148.95, 96.55), (151.75, 96.55), (151.75, 100.45), (S(155.55), 100.45), VIA[14]], w,
          "In2.Cu")
    B.trk("DRV_nFAULT", [(149.65, 97.05), (151.4, 97.05), (151.4, 100.8), (S(157.75), 100.8), VIA[18]], w,
          "In2.Cu")


def leds(B):
    """Status LEDs south of L1's keep-out, west of U5 (top side): pin -> resistor -> cathode; both anodes on one
    via (LEDV), which is also the LDO's +3V3 (R40.1, B.Cu): In3 east to pin 1's via (P1V), In4 south to U7's
    +3V3 via (r_pwr)."""
    w = WS
    B.trk("LED_GREEN", [U5p(2), (153.1, 92.25)], w)
    B.trk("LED_RED", [U5p(3), (154.2, 92.75), (153.2, 93.75), (153.2, 93.9)], w)
    B.trk("LED_G_K", [("R61", "2"), ("D60", "1")], 0.2)
    B.trk("LED_R_K", [("R62", "2"), ("D61", "1")], 0.2)
    B.via("+3V3", *LEDV, **VS)
    B.trk("+3V3", [("D60", "2"), LEDV, ("D61", "2")], 0.25)
    B.trk("+3V3", [("R40", "1"), (148.89, 90.7), (LEDV[0], 91.222), LEDV], 0.25, "B.Cu")
    B.trk("+3V3", [LEDV, (149.912, 92.25), (154.7, 92.25), P1V], 0.25, "In3.Cu")
    B.via("+3V3", *P1V, **VS)
    B.trk("+3V3", [P1V, U5p(1)], 0.25)
    B.trk("+3V3", [LEDV, (150.2, 93.538), (150.2, 99.3), (148.75, 99.3), (148.3, 99.75), (148.3, 100.6)], 0.25,
          "In4.Cu")


def north(B):
    """North of U5. F.Cu: SWD to J6, AUX_nCS to R75 and on to J3.3, BOOT0. In3: VIA48 -> J3V3 under the top pad
    row, J6's +3V3 down to the U6 VIO lane (J6V), the SPI3 branch to vias under U6. In2: NRST under U5 and north
    to J6, the CAN pair, AUX_GPIO1 / 2 east. In4: encoder SPI to U7 (u7_spi)."""
    w = WS
    B.trk("BOOT0", [U5p(45), (S(156.75), 88.9)], WE)                     # ends inside R60.1
    B.via("GND", *R60GV, **VS)
    # SWD: north off pins 37 / 38, a 45-degree run west of C70, north to J6's near row
    B.trk("SWDIO", [U5p(37), (163.5, 88.4), (161.0, 85.9), (161.0, 81.0), (160.02, 80.02), ("J6", "2")], w)
    B.trk("SWCLK", [U5p(38), (163.0, 88.4), (160.4, 85.8), (160.4, 81.6), (158.75, 79.95), ("J6", "4")], w)
    # NRST: pin 7's via east under U5 (In2, y 94.75), north on x 158.45 to J6's NRST via
    B.trk("NRST", [VIA[7], (158.45, 94.75), (158.45, 78.4), (158.75, 78.1), (158.75, 77.6)], w, "In2.Cu")
    B.via("NRST", 158.75, 77.6, **VS)
    B.trk("NRST", [(158.75, 77.6), ("J6", "3")], 0.2)
    B.trk("GND", [("J6", "5"), (156.85, 76.4)], 0.25)
    B.via("GND", 156.85, 76.4, **VS)     # north of the In4 +5V_AUX lane (y 77.0), 0.6 mm off FID5
    # NRST cap C67 next to pin 7 (B.Cu, below pin 7's via), its GND pad to its own via
    B.trk("NRST", [VIA[7], (S(152.95), 95.0), (S(152.95), 96.48), ("C67", "1")], 0.2, "B.Cu")
    B.via("GND", *C67GV, **VS)
    B.trk("GND", [("C67", "2"), (S(154.08), 98.33), C67GV], 0.25, "B.Cu")
    # +3V3: J6.1 via -> In3 south (x 159.0) -> J6V on the C62 -> U6.5 lane; pin 48's via -> In3 -> J3V3
    B.via("+3V3", 160.02, 77.6, **VS)
    B.trk("+3V3", [(160.02, 77.6), ("J6", "1")], 0.2)
    B.trk("+3V3", [(160.02, 77.6), (159.0, 78.62), (159.0, 85.7), (158.25, 86.45), J6V], 0.2, "In3.Cu")
    B.trk("+3V3", [VIA[48], (158.0, 89.85), (163.95, 89.85), J3V3], 0.2, "In3.Cu")
    # AUX_nCS: pin 46 north (F.Cu) to R75, R75 north and west along the strip between J3's pins and L1's keep-out
    B.trk("AUX_nCS", [U5p(46), (S(156.25), 89.4), (S(155.75), 88.9), ("R75", "1")], w)
    B.trk("AUX_nCS_C", [("R75", "2"), (158.5, 81.4), (155.9, 81.4), (154.95, 80.45), (150.65, 80.45), ("J3", "3")],
          0.2)
    spi3_branch(B)
    can_bus(B)
    aux_gpio(B)


def spi3_branch(B):
    """SPI3 SCK / MISO / MOSI (pins 40 / 41 / 42) to the AUX series resistors R72 / R73 / R74 under L1 (B.Cu; no
    via may sit under L1). In3 north from the top ring to three vias under U6's body (x 159.5), then B.Cu west
    through the gaps between U6's west pins and on under L1 to each resistor's MCU pad. R73 (MISO) and R74 (MOSI)
    are swapped against J3's pin order so the B.Cu lanes nest; R73's connector pad crosses to J3.6 on In2 through
    a via in the strip north of the keep-out."""
    w = WS
    b = "B.Cu"
    vs = {"SPI3_SCK": (159.5, 83.33), "SPI3_MISO": (159.5, 84.6), "SPI3_MOSI": (159.5, 85.87)}
    B.trk("SPI3_SCK", [VIA[40], (162.0, 83.83), (161.5, 83.33), vs["SPI3_SCK"]], w, "In3.Cu")
    B.trk("SPI3_MISO", [VIA[41], (161.5, 85.1), (161.0, 84.6), vs["SPI3_MISO"]], w, "In3.Cu")
    B.trk("SPI3_MOSI", [VIA[42], (161.0, 86.37), (160.5, 85.87), vs["SPI3_MOSI"]], w, "In3.Cu")
    for net, v in vs.items():
        B.via(net, *v, **VS)
    B.trk("SPI3_SCK", [vs["SPI3_SCK"], (149.75, 83.33), ("R72", "1")], w, b)
    B.trk("SPI3_MISO", [vs["SPI3_MISO"], (148.7, 84.6), ("R73", "1")], w, b)
    B.trk("SPI3_MOSI", [vs["SPI3_MOSI"], (150.9, 85.87), (150.1, 85.07), (147.65, 85.07), ("R74", "1")], w, b)
    # connector side: R72 -> J3.4 and R74 -> J3.5 on B.Cu, R73 -> via -> In2 -> J3.6
    B.trk("AUX_SCK", [("R72", "2"), (149.75, 80.35), (149.4, 80.0), ("J3", "4")], 0.2, b)
    B.trk("AUX_MOSI", [("R74", "2"), (147.65, 80.5), (148.15, 80.0), ("J3", "5")], 0.2, b)
    B.trk("AUX_MISO", [("R73", "2"), (148.7, 80.25)], 0.2, b)
    B.via("AUX_MISO", 148.7, 80.25, **VS)
    # (south of the +16V via V16N, north between it and R12's GND via into J3.6)
    B.trk("AUX_MISO", [(148.7, 80.25), (148.35, 80.6), (146.85, 80.6), (146.5, 80.25), (146.5, 79.0)], w,
          "In2.Cu")


def can_bus(B):
    """CANH / CANL together on In2 (block 08: one layer, over the In1 GND plane), 0.65 mm apart: from vias under
    U6's body north, west along y 81.3 / 81.95 under L1 (no via there), north-west to y 80.35 / 81.0 clear of
    U1's exposed-pad vias, south past MECH1's (134.5, 84.5) hole on x 136.8 / 137.25, west along y 86.9 / 87.5
    to J1, and J1 -> J2 between the pin columns (x 129.27 / 129.77). Stubs on B.Cu as before."""
    w = 0.2
    # U6: GND pin 8 on a via in its pad (shared with C10's GND pad above it on F.Cu); CAN pins east under the body
    B.via("GND", *C10GV, **VS)
    B.trk("CANH", [("U6", "7"), CANH_V], w, "B.Cu")
    B.via("CANH", *CANH_V, **VS)
    B.trk("CANL", [("U6", "6"), CANL_V], w, "B.Cu")
    B.via("CANL", *CANL_V, **VS)
    B.trk("CANH", [CANH_V, (158.0, 81.3), (143.0, 81.3), (142.05, 80.35), (136.8, 80.35), (136.8, 87.1),
                   (129.77, 87.1), (129.27, 87.6), (129.27, 103.5), (128.77, 104.0), ("J2", "1")], w, "In2.Cu")
    B.trk("CANH", [("J1", "1"), (129.27, 90.0)], w, "In2.Cu")
    B.trk("CANL", [CANL_V, (157.35, 84.835), (157.35, 81.95), (143.0, 81.95), (142.05, 81.0), (137.25, 81.0),
                   (137.25, 87.5),
                   (131.52, 87.5), (131.02, 88.0), ("J1", "4")], w, "In2.Cu")
    B.trk("CANL", [("J1", "4"), (130.07, 90.0), (129.77, 90.3), (129.77, 103.7), (130.07, 104.0), ("J2", "4")], w,
          "In2.Cu")
    B.trk("CANH", [("D70", "1"), ("J1", "1")], w, "B.Cu")
    # into J1.4's centre: the old end at (131.45, 89.05) overlapped the pad by 7 um (review 13 Dec 2026, F1)
    B.trk("CANL", [("D70", "2"), (131.45, 84.95), (131.45, 89.57), ("J1", "4")], w, "B.Cu")
    B.trk("CANH", [("J1", "1"), (128.97, 90.95), (129.52, 91.5), (132.25, 91.5), (132.45, 91.7), (132.45, 92.675),
                   ("K1", "4")], w, "B.Cu")
    B.trk("TERM_MID", [("K1", "3"), (133.8, 93.6), ("R71", "1")], w, "B.Cu")
    B.via("CANL", 133.4, 97.3, **VS)
    B.trk("CANL", [("R71", "2"), (133.4, 97.3)], w, "B.Cu")
    B.trk("CANL", [(133.4, 97.3), (130.07, 97.3), (129.77, 97.0)], w, "In2.Cu")
    B.trk("TERM_LED", [("R70", "2"), (132.89, 90.15), (133.0, 90.26), ("K1", "1")], w, "B.Cu")
    B.via("GND", 134.65, 90.65, **VS)
    B.trk("GND", [("K1", "2"), (134.65, 90.65)], 0.25, "B.Cu")
    # CAN_TX (In3): pin 34's via north beside U8's pin column, west north of J3V3, north past MECH1's hole to a via
    # at U6.1's east end
    # (x 163.2 keeps it 0.62 mm from the wall of the hole)
    B.trk("CAN_TX", [VIA[34], (166.05, 88.45), (163.2, 88.45), (163.2, 83.6), (162.6, 83.0)], WS, "In3.Cu")
    B.via("CAN_TX", 162.6, 83.0, **VS)
    B.trk("CAN_TX", [(162.6, 83.0), (162.3, 82.7), ("U6", "1")], WS, "B.Cu")
    # CAN_RX (In2): pin 33's via north, west under U8's west pins to a via south-east of U6.4, B.Cu into the pad
    B.trk("CAN_RX", [VIA[33], (166.5, 88.3), (164.85, 88.3), CRXV], WS, "In2.Cu")
    B.via("CAN_RX", *CRXV, **VS)
    B.trk("CAN_RX", [CRXV, (163.25, 86.7), (161.9, 86.7)], WS, "B.Cu")        # into U6.4
    # CAN_TERM_EN (In4): pin 26's via north inside the right pad row, west along y 87.0 north of the encoder rows
    # under U6 and L1 (no via there) to the termination parts
    # (y 87.14 east of x 163.6: room for the +5V lane between it and MECH1's hole)
    B.trk("CAN_TERM_EN", [VIA[26], (165.3, 96.0), (165.3, 90.6), (164.9, 90.2), (164.9, 87.14), (163.6, 87.14),
                          (163.46, 87.0), (143.2, 87.0),
                          (142.0, 88.2), (140.6, 88.2), (140.6, 92.3), (135.85, 92.3), (135.4, 91.85),
                          (135.4, 89.9), (134.95, 89.45), CTE_V], WS, "In4.Cu")
    B.via("CAN_TERM_EN", *CTE_V, **VS)
    B.trk("CAN_TERM_EN", [CTE_V, ("R70", "1")], 0.2, "B.Cu")


def aux_gpio(B):
    """AUX_GPIO1 / 2 (pins 43 / 44) on In2: north off the top ring, east between U6 / MECH1's hole and U8, south
    between the right ring and U8's RS-422 vias to vias at the series resistors R77 / R78 (B.Cu)."""
    w = WS
    # (GPIO2 at y 86.78: 0.6 mm from the hole wall, 0.17 mm from GPIO1)
    B.trk("AUX_GPIO2", [VIA[44], (160.0, 86.78), (167.45, 86.78), (167.45, 98.2)], w, "In2.Cu")
    B.trk("AUX_GPIO1", [VIA[43], (160.5, 87.1), (167.0, 87.1), (167.0, 99.65)], w, "In2.Cu")
    B.via("AUX_GPIO2", 167.45, 98.2, **VS)
    B.via("AUX_GPIO1", 167.0, 99.65, **VS)
    B.trk("AUX_GPIO2", [(167.45, 98.2), (167.45, 98.85)], w, "B.Cu")
    B.trk("AUX_GPIO1", [(167.0, 99.65), (167.45, 100.1)], w, "B.Cu")
    B.trk("AUX_GPIO2_C", [("R78", "2"), ("J4", "4")], 0.2, "B.Cu")
    B.trk("AUX_GPIO1_C", [("R77", "2"), ("J4", "3")], 0.2, "B.Cu")


def u7_spi(B):
    """Encoder SPI (pins 39-42) to U7 pins 1-4 on In4: north off the top ring to rows y 87.35-88.25 (pin 39
    northmost), west to columns x 152.4-153.3 under L1's south-east corner (inner layer: allowed; leaves room for
    C48's GND via), south past the LEDs, 2.05 mm east in parallel 45-degree jogs, and west into a via column beside
    U7's pad ends (x 154.0); B.Cu stubs into the pads."""
    rows = {39: 87.35, 40: 87.65, 41: 87.95, 42: 88.25}
    cols = {39: 152.4, 40: 152.7, 41: 153.0, 42: 153.3}
    u7 = {39: "1", 40: "2", 41: "3", 42: "4"}
    for k, pin in enumerate((39, 40, 41, 42)):
        net = B.net_of("U5", str(pin))
        vx, vy = VIA[pin]
        c, r = cols[pin], rows[pin]
        py = B.P("U7", u7[pin])[1]
        s = 95.0 - 0.2 * k            # jog start: parallel 45-degree jogs 0.35 mm apart (centre to centre)
        B.trk(net, [VIA[pin], (vx, r), (c, r), (c, s), (c + 2.05, s + 2.05), (c + 2.05, py), (U7X, py)], WS,
              "In4.Cu")
        B.via(net, U7X, py, **VS)
        B.trk(net, [(U7X, py), ("U7", u7[pin])], WS, "B.Cu")


def east(B):
    """RS-422, U8 and the motor NTC east and south-east of U5."""
    w = WS
    b = "B.Cu"
    # RS-422 logic on In3 to vias under U8's body: RX from the right ring (pin 25) up x 167.95, TX from the
    # bottom ring (pin 22) east along y 100.75 and up x 168.6
    B.trk("RS422_RX", [VIA[25], (166.95, 96.8), (168.0, 95.75), RXV], w, "In3.Cu")
    B.via("RS422_RX", *RXV, **VS)
    B.trk("RS422_RX", [RXV, ("U8", "2")], w, b)
    B.trk("RS422_TX", [VIA[22], (163.0, 100.75), (166.9, 100.75), (168.45, 99.2), (168.45, 89.775), TXV], w,
          "In3.Cu")
    B.via("RS422_TX", *TXV, **VS)
    B.trk("RS422_TX", [TXV, ("U8", "3")], w, b)
    # R86 (100k, holds U8's driver input high) between TXV and C64's +3V3 pad
    B.trk("RS422_TX", [TXV, (167.68, 89.005), ("R86", "2")], w)
    B.trk("+3V3", [("R86", "1"), (166.4, 90.01)], 0.2)
    # U8 GND pin 4 and C64's GND pad on one via (F.Cu stub to C64.2)
    B.via("GND", *U8GV, **VS)
    B.trk("GND", [("C64", "2"), (165.795, 87.85), U8GV], 0.25)
    # RS-422 lines to J4, nested on B.Cu east of U8 (Y outermost); B on F.Cu through a via (it crosses A)
    a, z, y_ = B.P("U8", "8")[1], B.P("U8", "6")[1], B.P("U8", "5")[1]
    B.trk("RS422_A", [("U8", "8"), (172.3, a), (172.3, 94.6), (171.8, 95.1), ("J4", "7")], 0.2, b)
    B.trk("RS422_Z", [("U8", "6"), (172.9, z), (172.9, 95.85), (172.4, 96.35), ("J4", "6")], 0.2, b)
    B.trk("RS422_Y", [("U8", "5"), (173.5, y_), (173.5, 97.1), (173.0, 97.6), ("J4", "5")], 0.2, b)
    yb = B.P("U8", "7")[1]
    B.trk("RS422_B", [("U8", "7"), (171.75, yb)], 0.2, b)
    B.via("RS422_B", 171.75, yb, **VS)
    B.trk("RS422_B", [(171.75, yb), (171.75, 93.25), (171.15, 93.85), ("J4", "8")], 0.2)
    # termination R76 on F.Cu between J4.7 (A) and J4.8 (B)
    B.trk("RS422_A", [("J4", "7"), (167.9, 95.1)], 0.2)
    B.trk("RS422_B", [("J4", "8"), (167.9, 93.85)], 0.2)
    # motor NTC: pin 17's via -> In2 under the bottom pad row, east, south -> via -> F.Cu to R80 and C75
    B.trk("TEMP_MOTOR", [VIA[17], (S(157.7), 99.35), (S(161.75), 99.35), (S(161.75), 101.6)], w, "In2.Cu")
    B.via("TEMP_MOTOR", S(161.75), 101.6, **VS)
    B.trk("TEMP_MOTOR", [(S(161.75), 101.6), (S(161.75), 100.49), ("R80", "2"), ("C75", "1")], 0.2)
    B.via("GND", *C75GV, **VS)           # C75 return (block 08)
    B.trk("GND", [("C75", "2"), (167.69, 100.95), C75GV], 0.25)
    B.solid("C75", pads={"2"})            # one thermal spoke only without it (starved_thermal, 22 Dec 2026)
    B.trk("TEMP_MOTOR_C", [("R80", "1"), ("R79", "2")], 0.2)
    B.trk("TEMP_MOTOR_C", [("R79", "2"), (165.8, 101.95)], 0.2)            # onto the In3 lane's via (r_pwr)


def returns(B):
    """GND vias for decoupling and ESD parts whose return otherwise ran millimetres through the bottom fill."""
    B.via("GND", 130.5, 86.6, **VS)       # CAN ESD D70, solid pad
    B.trk("GND", [("D70", "3"), (130.5, 86.6)], 0.3, "B.Cu")
    B.solid("D70", pads={"3"})


def route(B):
    fanout(B)
    so_lines(B)
    driver_side(B)
    local(B)
    in_bus(B)
    drv_spi(B)
    leds(B)
    north(B)
    u7_spi(B)
    east(B)
    returns(B)
