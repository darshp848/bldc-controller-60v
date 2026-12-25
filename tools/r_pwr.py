"""Supplies: 16 V buck U1 (LM5017, F.Cu), 5 V buck U2 (TPS62932, B.Cu), 3.3 V LDO U3 (B.Cu), AUX 5 V limiter U9
(TPS2552, F.Cu) and the rails out of them.

Placement (block 05 sec. 4.9, block 06 sec. 12.1):
  U1 turned so its VIN / RTN pins (2 / 1) face the board edge, where C2 sits across their tips and C5 behind it with
  its GND pad toward pin 1; SW (pin 8) faces L1 pad 1; FB (pin 5) is the far corner from L1. R8 hangs off the SW
  pin's bootstrap cap, so no SW12 copper leaves the top side.
  L1 (Panasonic ETQ-P4M101KVC, 10.7 x 10.0 mm) east of U1, under J3. Panasonic: no via under the part, and no
  top-side copper under its body, so its footprint carries a rule area (L_UNDER_BODY, F.Cu, every layer for vias);
  everything under L1 is on the bottom side or inner layers. C10 on top at L1 pad 2.
  U2 and its whole circuit on B.Cu under U1 / L1: C18 across pins 3 / 4, C12 beside it, L2 on the SW pin, the
  feedback divider at pin 8 fed from the output caps by its own trace, the output caps C13 / C21 at L2 pad 2.
Layer use in the north half:
  In3    VBUS from J1.6 up the west side to the buck's input via V0; +5V from the output caps east along the board
         edge to the +5V pour; +16V from L1 pad 2's vias (V16, east of L1) west under L1 to the gate driver's VM via
  In4    +5V pour north-east (U6 VCC, a lane to U9's input), +5V_AUX from U9 to J3.1 and J4.1
  B.Cu   U2 / L2 / C12 / C13 / U3 power loops, the UVLO divider, the 16 V feedback network
60 V spacing (D5): every VBUS / SW12 / BST12 item on the outer layers keeps 0.6 mm from other nets inside the
BUCK_HV / TVS_HV rule areas (rules.kicad_dru); the exceptions are U1's own pads and C7 (see the rule).
"""
from rconst import VS, WE, WS

V0 = (136.6, 77.0)       # VBUS into the buck: In3 lane from J1.6 -> F.Cu (R5, C5, C2, U1.2) and B.Cu (R3)
V5 = (142.0, 77.6)       # +5V from the output caps (B.Cu, past R9) onto the In3 lane east; 1.1 mm from C5 / C2 VBUS
V5B = (153.9, 77.6)      # ... and down into the In4 +5V pour
V16 = ((155.75, 88.8), (156.45, 88.8))   # +16V: C10.1 / L1 pad 2 (F.Cu) <-> In3 lane west to the VM via
V16N = (147.025, 80.1)   # +16V north of L1's keep-out: In3 tee -> C12 / C18 (B.Cu)
V16R = (145.35, 80.1)    # +16V onto R11.1 (EN divider top)
UVLO_V = (138.95, 78.35)  # 0.6 mm from C2 / C5 (VBUS) and R5 (RON12)
FB_V = (137.845, 87.5)
VCC_V = (139.115, 87.5)
RIPL_V = (138.75, 91.6)
V5AUX = (168.7, 83.6)    # +5V_AUX from U9's output cap onto In4
V5U9 = (168.0, 88.14)    # +5V from the In4 lane up to U9 pin 1 (west of the In4 +5V_AUX lane at x 168.6)


def place(B):
    mv = B.move
    # ---- 16 V buck, top side
    mv("U1", 139.75, 83.5, 270, "F")     # pins 1-4 north (1 RTN at the east end), 5-8 south (8 SW at the east end)
    # pad 1 (SW) west, beside U1 pin 8; pad 2 (+16V) east. Panasonic land pattern (AGL0000C63 p.11): pad 1 holds
    # 0.6 mm (D5) off U1's exposed pad; pad 2 ends at x 154.91, west of U5's group (r_mcu DX)
    mv("L1", 148.88, 86.15, 0, "F")
    mv("C2", 141.02, 78.9, 0, "F")       # 100 nF across the tips of pins 2 (VIN) and 1 (RTN)
    mv("C5", 141.75, 76.9, 0, "F")       # 2.2 uF behind C2: VBUS pad over pin 2's side, GND pad over pin 1's
    mv("R5", 137.5, 78.15, 270, "F")     # RON: VBUS pad north beside the input via, RON pad south at pin 4
    mv("C7", 141.02, 87.83, 0, "F")      # bootstrap across pins 7 / 8, south of the pins
    mv("R8", 141.0, 89.6, 180, "F")      # ripple injection from C7's SW pad (pad 1 east)
    # gate-driver caps at U4's top-left corner (C46 is an 0603 now), clear of R8's SW pad by 0.6 mm
    # (all three west of the first issue's spots: C46's GND pad sat inside L1's keep-out; C46 is now pad 1 east
    # over pin 38, west of INHC's escape via; C45 and C43 make room for its courtyard)
    mv("C43", 138.525, 92.8, 0, "F")
    mv("C45", 140.825, 91.95, 90, "F")
    mv("C46", 143.125, 92.45, 180, "F")
    # ---- UVLO divider on the bottom between the input via and the UVLO via north of pin 3
    mv("R3", 137.6, 77.6, 0, "B")        # VBUS pad west at V0
    mv("R4", 138.05, 79.0, 180, "B")     # UVLO pad east by the UVLO via, GND pad west to C21
    # ---- 5 V buck, bottom side: L2 and the output caps under U1, U2 and its input caps under L1 pad 1
    mv("U2", 143.3, 83.6, 180, "B")      # VIN / GND pins east toward C18 / C12, SW west toward L2
    mv("L2", 139.55, 84.3, 180, "B")     # pad 1 (SW5) east
    mv("C18", 145.2, 84.1, 270, "B")     # across pins 3 / 4
    mv("C12", 145.9, 86.3, 180, "B")     # +16V pad east, GND pad west under C18's
    mv("C19", 142.9, 85.55, 180, "B")    # BST pad east (under U2's body), SW pad west at pin 5
    mv("C13", 138.85, 81.25, 0, "B")
    mv("C21", 136.05, 80.2, 90, "B")
    mv("R9", 141.15, 81.25, 270, "B")    # +5V pad north (sense trace), FB pad south
    mv("R10", 142.2, 81.25, 90, "B")     # FB pad south over pin 8, GND pad north
    mv("C20", 143.25, 81.25, 90, "B")    # SS pad south, GND pad north
    # EN divider under L1's body (bottom side): +16V and GND pads north at vias outside L1's keep-out (y <= 80.43),
    # EN pads south joined straight across
    mv("R11", 145.35, 81.25, 270, "B")
    mv("R12", 146.4, 81.25, 90, "B")
    # 16 V output cap on top beside L1 pad 2 (no via may sit under L1's body): +16V pad south, GND pad north
    mv("C10", 156.4, 84.5, 90, "F")
    # ---- 16 V feedback network and VCC cap under U1's south pins (B.Cu)
    mv("C3", 139.35, 88.8, 270, "B")     # VCC pad north, on the VCC via under pin 6: 1.84 mm to pin 6 (block 05: 2 mm)
    mv("R7", 136.6, 87.6, 180, "B")      # FB pad east at the FB via under pin 5
    mv("R6", 136.75, 89.0, 0, "B")       # FB pad east, +16V pad west
    mv("C9", 137.6, 90.35, 180, "B")     # RIPL pad east, FB pad west
    mv("C8", 137.6, 91.4, 180, "B")      # RIPL pad east, +16V pad west
    # ---- LDO
    mv("U3", 144.6, 90.2, 0, "B")
    mv("C14", 141.5, 90.2, 90, "B")      # +5V pad south at U3 pin 1, GND pad north
    mv("C15", 147.6, 89.3, 90, "B")
    # ---- AUX SPI series resistors under J3's pins (B.Cu): SCK east, MISO middle, MOSI west, so the bottom-side
    # SPI3 lanes from U6's gaps nest; R73 (MISO) crosses to J3.6 on In2. R75 (AUX_nCS) on F.Cu north of U5.
    mv("R73", 148.7, 81.45, 90, "B")
    mv("R74", 147.65, 81.45, 90, "B")
    mv("R72", 149.75, 81.45, 90, "B")
    mv("R75", 158.5, 82.6, 90, "F")      # north of U5 on pin 46's lane, clear of J6's courtyard and C10
    # ---- AUX 5 V limiter in the east wedge north of U8 (outside MECH1's screw-head ring)
    mv("U9", 169.8, 87.0, 90, "F")
    mv("C79", 169.33, 90.0, 0, "F")      # +5V pad west under pin 1, GND pad east
    mv("C80", 169.8, 84.2, 0, "F")       # +5V_AUX pad west, GND pad east
    mv("R85", 172.1, 87.5, 270, "F")     # ILIM pad north, GND pad south
    # ---- CAN: U6 decoupling (C70 VCC on top, C71 VIO beside pin 5, block 08), U8's
    mv("C70", 161.75, 84.0, 90, "F")     # +5V pad south onto U6's VCC via, east of the SWD lanes
    mv("C71", 154.2, 87.3, 270, "B")     # beside U6 pin 5 under L1 edge, +3V3 pad north
    mv("C74", 167.75, 93.2, 0, "B")      # U8 supply decoupling south of pin 1
    # CAN termination west of the VM caps, beside J1's CAN pins: LED resistor north, switch, R71 south
    mv("R70", 133.4, 89.55, 180, "B")    # TERM_LED pad west at K1.1, CAN_TERM_EN pad east at its via
    mv("K1", 133.4, 91.8, 270, "B")      # TERM_LED NW, GND NE, CANH SW, TERM_MID SE
    mv("R71", 133.4, 95.3, 270, "B")     # TERM_MID pad north at K1.3, CANL pad south to its In2 via
    # VBUS HF bypass beside J1.6 / J2 (bottom side), off the termination parts
    mv("C6", 131.4, 98.6, 0, "B")
    mv("C42", 131.4, 100.4, 0, "B")
    # ---- VM bulk (block 02): three 10 uF 1206 within about 10 mm of U4 pin 3 (142.0, 96.05); C11 beside them
    mv("C40", 135.6, 95.6, 270, "B")     # 6.4 mm, +16V pad north
    mv("C78", 140.9, 93.15, 0, "B")      # 3.2 mm, +16V pad west beside C41
    mv("C77", 135.9, 90.75, 180, "F")    # 7.0 mm, west of U1's south pins: +16V pad east on a via into C8.2
    mv("C11", 137.6, 94.0, 270, "B")     # +16V pad north on the C78 -> C40 lane
    # RS-422 fail-safe bias (block 08): A to +3V3 (R83, B.Cu) beside J4.7, B to GND (R84, F.Cu) at R76.2
    # R83: A pad north beside J4.7, +3V3 pad south; south of C73's courtyard. 0.7 mm west of its first spot (22 Dec
    # 2026): its pads sat 0.38 mm from J4.6 / J4.7, which are soldered by hand from this side; now 1.08 mm
    mv("R83", 168.4, 95.7, 270, "B")
    mv("R84", 168.0, 92.4, 0, "F")       # B pad west at R76.2, GND pad east
    # +3V3A damper (block 06 sec. 13): 1.0 ohm then 4.7 uF to GND, west of C16 at the end of the analog cap row
    mv("R13", 155.25, 103.2, 270, "F")
    mv("C1", 155.0, 105.75, 270, "F")


def buck16(B):
    """LM5017 (U1) and its parts. Every VBUS / SW12 / BST12 copper item keeps 0.6 mm from other nets (D5)."""
    # ---- VBUS: In3 lane from J1.6 (through-hole) north up the west side to V0; F.Cu V0 -> R5 -> C5 -> C2 -> pin 2
    # The jog to x 136.95 keeps the lane 0.70 mm from the wall of the screw hole at (134.5, 84.5) (it was 0.30; D19).
    B.trk("VBUS", [("J1", "6"), (132.6, 94.4), (136.55, 90.45), (136.55, 88.9), (136.95, 88.5), (136.95, 81.2),
                   (136.55, 80.8), (136.55, 77.45), V0], 0.3, "In3.Cu")
    B.via("VBUS", *V0)
    B.trk("VBUS", [V0, ("R5", "1"), (137.975, 77.3), (139.7, 77.3)], 0.4)
    B.trk("VBUS", [("C5", "1"), (140.25, 78.6), ("C2", "1")], 0.4)
    B.trk("VBUS", [("C2", "1"), (140.385, 79.6), ("U1", "2")], 0.4)
    B.trk("VBUS", [V0, ("R3", "1")], 0.3, "B.Cu")
    # TVS D1 (51.7 A clamp): its VBUS pour on top and four 0.6/0.3 vias into the In4 VBUS plane, two each side
    for x, y in ((133.6, 101.5), (133.6, 102.4), (138.4, 101.7), (138.4, 102.6)):
        B.trk("VBUS", [("D1", "1"), (x, y)], 0.6)
        B.via("VBUS", x, y)
    B.zone("VBUS", "F.Cu", [(133.0, 100.95), (139.0, 100.95), (139.0, 103.2), (138.2, 104.0), (133.0, 104.0)],
           priority=3, thermal=False, name="VBUS_D1")
    # VBUS HF bypass C6 / C42 on B.Cu below J1.6, their GND pads to their own vias (under D1's body)
    B.trk("VBUS", [("J1", "6"), (130.62, 97.6), ("C6", "1"), ("C42", "1")], 0.4, "B.Cu")
    for ref, y in (("C6", 98.6), ("C42", 100.4)):
        B.via("GND", 133.0, y, **VS)
        B.trk("GND", [(ref, "2"), (133.0, y)], 0.3, "B.Cu")
    # GND: C2 / C5 return pads to pin 1 (RTN) on top
    B.trk("GND", [("C2", "2"), (141.655, 79.6), ("U1", "1")], 0.4)
    B.trk("GND", [("C5", "2"), (142.65, 78.0), (142.245, 78.4)], 0.4)
    B.via("GND", 142.95, 79.2)                            # C2 (100 nF across pins 2 / 1) return to In1
    B.trk("GND", [("C2", "2"), (142.65, 78.9), (142.95, 79.2)], 0.4)
    # ---- UVLO: pin 3 -> via north of the pin -> R3.2 / R4.1 (B.Cu)
    # RON12 (pin 4, R5) counts as a 60 V net (22 Dec 2026), so this via and the +5V via moved from beside R5.2 (0.22 and
    # 0.17 mm) to where D5's 0.6 mm fits
    B.trk("UVLO12", [("U1", "3"), (139.115, 80.0), (138.95, 79.835), UVLO_V], 0.2)
    B.via("UVLO12", *UVLO_V, **VS)
    B.trk("UVLO12", [UVLO_V, (138.56, 78.74), ("R4", "1")], 0.2, "B.Cu")
    B.trk("UVLO12", [(138.45, 77.6), (138.45, 78.89), ("R4", "1")], 0.2, "B.Cu")
    B.trk("GND", [("R4", "2"), (136.8, 79.0), (136.55, 79.25)], 0.25, "B.Cu")
    B.no_pour("R4", {"2"})      # the +5V lane leaves room for one spoke; the track to C21.2 and its via carries it
    # ---- RON: pin 4 -> R5.2 (F.Cu)
    B.trk("RON12", [("U1", "4"), ("R5", "2")], 0.2)
    # ---- SW12 on F.Cu only: pin 8 -> L1.1 (wide), pin 8 -> C7.2 -> R8.1
    B.trk("SW12", [("U1", "8"), (142.85, 86.2)], 0.6)
    # (the C7 leads enter each pad on its outer side, so BST12 and SW12 copper keep 0.6 mm apart outside C7)
    B.trk("SW12", [("U1", "8"), (141.655, 87.6), (141.655, 88.3), (141.825, 88.47), ("R8", "1")], 0.25)
    B.trk("BST12", [("U1", "7"), (140.385, 87.6)], 0.25)
    # ---- VCC: pin 6 -> via -> C3 (B.Cu); FB: pin 5 -> via -> R7 / R6 / C9 (B.Cu)
    B.trk("VCC12", [("U1", "6"), VCC_V], 0.25)
    B.via("VCC12", *VCC_V, **VS)
    B.trk("VCC12", [VCC_V, (139.35, 87.735), ("C3", "1")], 0.25, "B.Cu")
    B.trk("FB12", [("U1", "5"), FB_V], 0.2)
    B.via("FB12", *FB_V, **VS)
    B.trk("FB12", [FB_V, ("R7", "1")], 0.2, "B.Cu")
    B.trk("FB12", [FB_V, (137.845, 88.6), ("R6", "2")], 0.2, "B.Cu")
    B.trk("FB12", [("R6", "2"), (137.575, 89.8), (137.12, 90.255), ("C9", "2")], 0.2, "B.Cu")
    B.via("GND", 135.6, 88.1, **VS)                       # R7.2, south of the In2 CAN lanes
    B.trk("GND", [("R7", "2"), (135.6, 88.1)], 0.25, "B.Cu")
    # ---- ripple injection: R8.2 (F.Cu) -> via -> C9.1 / C8.1 (B.Cu)
    B.trk("RIPL12", [("R8", "2"), (139.6, 89.6), (138.75, 90.45), RIPL_V], 0.2)
    B.via("RIPL12", *RIPL_V, **VS)
    B.trk("RIPL12", [RIPL_V, ("C8", "1")], 0.2, "B.Cu")
    B.trk("RIPL12", [("C8", "1"), ("C9", "1")], 0.2, "B.Cu")
    # ---- exposed pad: solid, GND vias between L2's pads and east of L2 (U2 on the bottom)
    B.solid("U1", pads={"9"})
    for x, y in ((139.55, 82.3), (139.55, 83.3), (139.55, 84.3), (141.73, 82.6), (141.73, 83.5)):
        B.via("GND", x, y, **VS)
    # ---- VCC cap C3 GND and C14 GND (B.Cu) to a via clear of R8's SW pad
    B.trk("GND", [("C14", "2"), (140.475, 89.975), (139.6, 89.975)], 0.25, "B.Cu")    # ends inside C3.2
    B.via("GND", 139.3, 90.65, **VS)
    B.trk("GND", [("C3", "2"), (139.35, 90.6), (139.3, 90.65)], 0.25, "B.Cu")
    # ---- +16V out: L1.2 -> C10.1 (F.Cu) -> two vias east of L1's keep-out (V16) -> In3 lane west under L1 (no via
    # there) to the gate driver's VM via (XI 140.9 / 96.05); the B.Cu VM caps hang off that via (r_gate). A tee
    # north on x 147.025 to vias north of the keep-out feeds the 5 V buck's input caps C12 / C18 and R11 (B.Cu).
    B.trk("+16V", [(154.5, 86.0), (155.9, 86.0)], 0.6)                    # L1.2 -> C10.1
    B.trk("+16V", [(156.1, 86.4), (156.1, 88.45), V16[0]], 0.5)
    B.trk("+16V", [(156.1, 88.45), V16[1]], 0.5)
    for v in V16:
        B.via("+16V", *v, **VS)
    B.trk("+16V", [V16[0], (V16[0][0], 89.4)], 0.4, "In3.Cu")
    B.trk("+16V", [V16[1], (V16[1][0], 89.4), (143.5, 89.4), (141.4, 91.5), (141.4, 95.5), (140.9, 96.0),
                   (140.9, 96.05)], 0.4, "In3.Cu")
    B.trk("+16V", [(V16N[0], 89.4), V16N], 0.3, "In3.Cu")
    B.trk("+16V", [(V16N[0], 81.0), (145.8, 81.0), (V16R[0], 80.55), V16R], 0.25, "In3.Cu")
    B.via("+16V", *V16N, **VS)
    B.via("+16V", *V16R, **VS)
    # C77 (VM bulk, F.Cu): +16V pad on a via into C8.2's +16V pad (B.Cu); GND pad on K1's GND via (r_mcu)
    B.via("+16V", 137.12, 91.3, **VS)
    # C10's GND pad sits on U6.8's via (r_mcu)


def buck5(B):
    """TPS62932 (U2) on B.Cu: C18 across pins 3 / 4, C12 beside it. No via may sit under L1 (keep-out x 143.03-
    154.73, y 80.65-91.65): pin 1's return runs north to the C20 / R10 via; pin 4, C18 and C12 return through the
    bottom GND fill; the LDO's GND pin runs east with C15's to C71's via (r_mcu)."""
    b = "B.Cu"
    # input loop
    B.trk("+16V", [("C18", "1"), (144.9, 83.85), ("U2", "3")], 0.25, b)
    B.trk("GND", [("U2", "4"), ("C18", "2")], 0.3, b)
    B.trk("GND", [("C18", "2"), (145.2, 85.6)], 0.4, b)          # onto C12.2
    B.trk("+16V", [V16N, (V16N[0], 85.6)], 0.25, b)               # onto C12.1
    B.trk("+16V", [(V16N[0], 83.62), ("C18", "1")], 0.25, b)
    # SW node: pin 5 -> L2.1, pin 5 -> C19.2; BST: pin 6 east under the body -> C19.1
    B.trk("SW5", [("U2", "5"), ("L2", "1")], 0.3, b)
    B.trk("SW5", [("U2", "5"), (142.42, 84.95), ("C19", "2")], 0.25, b)
    B.trk("BST5", [("U2", "6"), (143.3, 83.85), (143.3, 85.47), ("C19", "1")], 0.2, b)
    # soft start: pin 7 east under the body, north to C20.1
    B.trk("SS5", [("U2", "7"), (143.15, 83.35), (143.15, 82.0)], 0.15, b)
    # feedback: pin 8 -> R10.1 -> R9.2; R9.1 taps the +5V lane from C13.1 to V5 (north of C13)
    B.trk("FB5", [("U2", "8"), (142.2, 82.49), ("R10", "1")], 0.15, b)
    B.trk("FB5", [("R10", "1"), ("R9", "2")], 0.15, b)
    B.trk("+5V", [("C13", "1"), (137.9, 80.9), (138.65, 80.15), (140.65, 80.15), (141.15, 79.65), (141.15, 78.45), V5],
          0.4, b)
    B.trk("+5V", [(141.15, 79.65), ("R9", "1")], 0.2, b)
    # enable divider: pin 2 -> x 144.65 -> R11.2 -> R12.1; R11.1 (+16V) and R12.2 (GND) on vias north of L1
    B.trk("EN5", [("U2", "2"), (144.65, 83.35), (144.65, 82.5), (145.15, 82.0)], 0.15, b)
    B.trk("EN5", [("R11", "2"), ("R12", "1")], 0.15, b)
    B.trk("+16V", [V16R, ("R11", "1")], 0.25, b)
    B.via("GND", 146.0, 80.1, **VS)      # west of the In2 AUX_MISO lane into J3.6 (x 146.5)
    B.trk("GND", [("R12", "2"), (146.0, 80.34), (146.0, 80.1)], 0.2, b)
    B.solid("R12", pads={"2"})            # one thermal spoke only without it (starved_thermal, 22 Dec 2026)
    # RT (pin 1) and the SS / FB-divider grounds on one trace north of the row
    B.trk("GND", [("U2", "1"), (144.04, 81.0), (143.81, 80.77), ("C20", "2"), ("R10", "2")], 0.2, b)
    B.via("GND", 142.7, 79.8, **VS)                             # C20 / R10 return (north of the In2 CAN pair)
    B.trk("GND", [("R10", "2"), (142.2, 80.3), (142.7, 79.8)], 0.2, b)
    # output: L2.2 -> C13.1 -> C21.1; C13.2 to its via; V5 (fed above) onto the In3 lane east
    B.trk("+5V", [("L2", "2"), (138.2, 82.6), (138.2, 81.6)], 0.6, b)
    B.trk("+5V", [("C13", "1"), ("C21", "1")], 0.5, b)
    B.trk("GND", [("C13", "2"), (139.55, 82.3)], 0.3, b)
    B.trk("GND", [("C21", "2"), (135.3, 78.6)], 0.3, b)
    B.via("GND", 135.3, 78.6, **VS)
    B.via("+5V", *V5, **VS)
    B.trk("+5V", [V5, (V5B[0], 77.6)], 0.4, "In3.Cu")
    B.via("+5V", *V5B, **VS)
    # +5V south to the LDO (B.Cu, south of L2 and C19), U3.3 -> U3.1 -> C14.1
    B.trk("+5V", [("L2", "2"), (138.5, 86.75), (143.46, 86.75), ("U3", "3")], 0.3, b)
    B.trk("+5V", [("U3", "3"), (142.8, 89.25), (142.5, 89.55), (142.5, 90.85), (142.8, 91.15), ("U3", "1")], 0.3, b)
    B.trk("+5V", [(142.5, 90.975), ("C14", "1")], 0.3, b)
    # LDO GND pin east under the body and north-east onto C15.2, then east along y 88.5 to C71's via (r_mcu)
    # U3.2 also runs south under the body to two GND vias just below L1's no-via area, its heat path to In1 (22 Dec 2026;
    # a via west of the pin at (142.41, 88.8) would sit 0.15 mm from R8's SW12 pad, D5 wants 0.6)
    B.solid("U3", pads={"2"})
    B.trk("GND", [("U3", "2"), (146.35, 90.2)], 0.8, b)
    B.trk("GND", [(146.35, 90.2), (146.75, 90.2), (146.75, 89.35), (147.6, 88.5), (154.2, 88.5)], 0.3, b)
    B.trk("GND", [(144.2, 90.2), (144.6, 90.6), (144.6, 91.5), (144.2, 91.9), (143.05, 91.9)], 0.5, b)
    B.trk("GND", [(143.05, 91.9), (142.6, 91.9), (142.35, 91.65)], 0.3, b)
    B.via("GND", 143.05, 91.9, **VS)
    B.via("GND", 142.35, 91.65, **VS)
    B.trk("+3V3", [("U3", "5"), (146.6, 91.15), (147.6, 90.15), ("C15", "1")], 0.3, b)


def aux5(B):
    """+5V pour (In4) and the TPS2552 AUX limiter with its +5V_AUX lanes to J3.1 and J4.1."""
    # In4 +5V pour north-east: fed by V5B, holds U6 VCC's via; notched (x < 153.5, y > 83.4) under L1
    B.zone("+5V", "In4.Cu", [(152.6, 77.5), (163.0, 77.5), (163.0, 86.7), (153.5, 86.7), (153.5, 83.4),
                             (152.6, 83.4)], priority=2, thermal=True, name="P5V_In4")
    # U6 VCC via; C70 on top
    B.via("+5V", 162.45, 85.2, **VS)
    B.trk("+5V", [(162.45, 85.2), ("U6", "3")], 0.3, "B.Cu")
    B.trk("+5V", [("C70", "1"), (162.45, 85.2)], 0.25)
    # C70.2 and U6.2 (GND) return, outside MECH1's 2.88 mm screw-head ring
    B.via("GND", 162.45, 83.6, **VS)
    B.trk("GND", [("C70", "2"), (162.45, 83.6)], 0.25)
    B.trk("GND", [("U6", "2"), (162.085, 83.965), (162.45, 83.6)], 0.3, "B.Cu")
    # +5V on In4 east past MECH1 (north of the CAN_TERM_EN lane's corner) to a via at U9 pin 1
    # (0.2 mm wide where it passes MECH1's hole, so it keeps 0.6 mm from the hole wall and 0.15 mm from CAN_TERM_EN;
    # it carries U9's 306 mA limit at most)
    B.trk("+5V", [(162.45, 85.2), (163.9, 86.65)], 0.3, "In4.Cu")
    B.trk("+5V", [(163.9, 86.65), (164.06, 86.81), (167.6, 86.81), (168.0, 87.21)], 0.2, "In4.Cu")
    B.trk("+5V", [(168.0, 87.21), V5U9], 0.3, "In4.Cu")
    B.via("+5V", *V5U9, **VS)
    B.trk("+5V", [V5U9, ("U9", "1")], 0.3)
    B.trk("+5V", [(168.75, 90.0), (168.75, 88.14)], 0.2)    # C79.1 -> U9.1, west of U9's GND via
    # GND: pins 2 / 3 (EN tied low) and C79.2 to a via under U8's body; C80.2 to its own via, R85.2 to pin 3
    B.trk("GND", [("U9", "2"), ("U9", "3")], 0.3)
    B.via("GND", 169.25, 89.2, **VS)                      # under U8's body, between its pad columns
    B.trk("GND", [("U9", "2"), (169.8, 88.65), (169.25, 89.2)], 0.3)
    B.trk("GND", [(169.25, 89.2), ("C79", "2")], 0.3)
    B.via("GND", 171.0, 84.2, **VS)
    B.trk("GND", [("C80", "2"), (171.0, 84.2)], 0.3)
    B.trk("GND", [("R85", "2"), (170.9, 88.01)], 0.25)
    # ILIM: pin 5 north, east above pin 4, down to R85.1
    B.trk("ILIM_AUX", [("U9", "5"), (169.8, 84.95), (171.6, 84.95), (172.1, 85.45), ("R85", "1")], 0.15)
    # +5V_AUX: pin 6 -> C80.1 -> via; In4 north-west round MECH1 and along the north edge to J3.1, and south to J4.1
    B.trk("+5V_AUX", [("U9", "6"), (168.85, 84.7), ("C80", "1")], 0.3)
    B.trk("+5V_AUX", [("C80", "1"), V5AUX], 0.3)
    B.via("+5V_AUX", *V5AUX, **VS)
    # (between MECH1's hole and the board's notch at x 167.3: a 45-degree run 0.65 mm from the hole wall and 0.45 mm
    # from the notch's round corner)
    B.trk("+5V_AUX", [V5AUX, (168.45, 83.35), (167.744, 83.35), (166.8, 82.406), (166.8, 81.0), (164.0, 78.2),
                      (163.2, 77.4), (162.8, 77.0), (153.15, 77.0), ("J3", "1")], 0.3, "In4.Cu")
    B.trk("+5V_AUX", [V5AUX, (168.6, 83.7), (168.6, 101.4), (169.8, 102.6), ("J4", "1")], 0.3, "In4.Cu")


def hv_areas(B):
    """Rule areas for D5's 0.6 mm (rules.kicad_dru): the buck with L1, J1 / J2 and the termination parts on both
    outer layers (south edge kept north of the gate-driver caps C43 / C45 / C46 east of x 137.8, and west of the
    VDRAIN parts C44 / R82 / C76 below D1), and D1 with its VBUS pour on F.Cu only."""
    B.rule_area("BUCK_HV", "*", [(120.5, 73.0), (155.2, 73.0), (155.2, 91.6), (137.8, 91.6), (137.8, 93.9),
                                 (134.3, 93.9), (134.3, 104.5), (120.5, 104.5)])
    B.rule_area("TVS_HV", "F.Cu", [(132.4, 98.0), (139.3, 98.0), (139.3, 104.5), (132.4, 104.5)])


def route(B):
    hv_areas(B)
    # J3's GND pin sits between the In3 +5V lane and the In2 CAN pair: solid to the inner GND fills, no spokes
    B.solid("J3", pads={"2"})
    buck16(B)
    buck5(B)
    aux5(B)
    # ---- +3V3 south of U5: the In4 lane from the LED anode / LDO via (r_mcu) ends at U7; R81 bridges U7 pins
    # 12 / 11, C72 (block 08) beside it, its GND to U4's exposed-pad via; U7 pin 13 to the same row of vias
    B.via("+3V3", 148.3, 100.6, **VS)
    B.trk("+3V3", [(148.3, 100.6), (148.3, 100.0), ("U7", "11")], 0.2, "B.Cu")
    B.trk("+3V3", [("U7", "11"), ("R81", "1"), ("C72", "1")], 0.2, "B.Cu")
    B.trk("ENC_V3", [("U7", "12"), ("R81", "2")], 0.2, "B.Cu")
    B.trk("GND", [("C72", "2"), (144.55, 98.3), (144.6, 98.0)], 0.25, "B.Cu")
    B.trk("GND", [("U7", "13"), (146.2, 98.7), (145.9, 98.4), (145.6, 98.1), (145.6, 98.0)], 0.25, "B.Cu")
    # (U7 pin 5, GND, returns through the bottom GND fill: the driver SPI rows (In2 / In3 y 100.45 / 100.8) and
    # SNC's via leave no via spot beside it)
    # RS-422 fail-safe bias: R83 (B.Cu) from J4.7 (A) to C73's +3V3 pad; R84 (F.Cu) from R76.2 (B) to U8's
    # decoupling GND via (r_mcu UGV)
    B.trk("RS422_A", [("R83", "1"), (168.49, 95.1), ("J4", "7")], 0.2, "B.Cu")
    B.trk("+3V3", [("R83", "2"), (167.27, 96.21), ("C73", "1")], 0.25, "B.Cu")
    B.trk("RS422_B", [("R76", "2"), (167.49, 93.24), ("R84", "1")], 0.2)
    B.trk("GND", [("R84", "2"), (169.3, 93.19), (169.3, 93.2)], 0.25)


def sense(B):
    """Analog lines south of U5: VBUS sense divider, FET / motor NTCs, +3V3A to R79 and U4's AREF, the +3V3A damper
    and the DNP snubbers. The two NTC lines run on In3 down channel C (x 157.6-159.6, free of DC-link vias)."""
    w = WS
    # VBUS for the sense divider and the DC-link caps beside it (B.Cu)
    B.trk("VBUS", [("C108", "1"), ("R1", "1")], 0.4, "B.Cu")
    B.trk("VBUS", [("C108", "1"), (159.0, 104.6), (159.0, 108.2), (159.475, 108.675), ("C121", "1")], 0.6, "B.Cu")
    # C26 (phase B's 100 nF) cannot move north: its courtyard meets C116's. Its VBUS pad overlaps the VBUS_B strip
    # (bottom edge y 109.95) by only 0.17 mm, so a 0.8 mm tie joins it to the strip and C116's VBUS pad
    B.trk("VBUS", [("C26", "1"), (145.2, 108.975), ("C116", "1")], 0.8, "B.Cu")
    B.trk("VBUS", [("C30", "1"), ("C105", "1")], 0.6)
    # VBUS_SENSE: pin 11's via under U5 -> In2 east under U5 (y 97.6), south east of the motor NTC's lane to a via
    # east of R2 (north of PHC's In2 lane), B.Cu north of R2's GND pad to the divider node, on to C4.1 and R1.2
    B.trk("VBUS_SENSE", [(158.15, 96.75), (159.0, 97.6), (164.25, 97.6), (165.1, 98.45), (165.1, 102.4)], w,
          "In2.Cu")
    B.via("VBUS_SENSE", 165.1, 102.4, **VS)
    B.trk("VBUS_SENSE", [(165.1, 102.4), (164.8, 102.1), (163.39, 102.1), ("R2", "1"), ("C4", "1")], 0.2,
          "B.Cu")
    B.solid("R2", pads={"2"})          # GND pad between the lane and C4: solid into the bottom fill
    B.trk("VBUS_SENSE", [("R2", "1"), (162.95, 102.7), (162.4, 103.25), ("R1", "2")], 0.2, "B.Cu")
    # FET NTC
    B.via("GND", 158.85, 101.88, **VS)
    B.trk("GND", [("C32", "2"), (158.85, 101.88)], 0.3)
    B.via("TEMP_FET", 161.1, 100.85, **VS)
    B.trk("TEMP_FET", [("R33", "2"), (161.1, 100.85)], 0.2)
    # (west of Q5's drain-tab via array, between RS3's ground vias and it)
    B.trk("TEMP_FET", [(161.1, 100.85), (161.1, 101.6), (159.6, 103.1), (158.3, 103.1), (157.025, 104.375),
                       (157.025, 116.325), (157.5, 116.8), (157.5, 122.8), (148.8, 122.8), (148.2, 122.2),
                       (144.9, 122.2)], w, "In3.Cu")
    B.via("TEMP_FET", 144.9, 122.2, **VS)
    B.trk("TEMP_FET", [(144.9, 122.2), ("TH1", "1")], 0.2, "B.Cu")
    # motor NTC: R79.2 / R80.1 on a via between them, In3 south-west to the old channel at x 163.3
    B.via("TEMP_MOTOR_C", 165.8, 101.95, **VS)
    # (x 163.2 keeps it 0.62 mm from the wall of the (165.5, 115.5) hole)
    B.trk("TEMP_MOTOR_C", [(165.8, 101.95), (165.8, 102.4), (163.2, 105.0), (163.2, 117.9), (165.43, 117.9),
                           ("J5", "1")], w, "In3.Cu")
    # +3V3A: R79.1 -> via -> B.Cu along y 101.0 -> via on the VDDA trunk
    B.trk("+3V3A", [("R79", "1"), (167.65, 101.9), (167.95, 101.9)], w)
    B.via("+3V3A", 167.95, 101.9, **VS)
    B.trk("+3V3A", [(167.95, 101.9), (167.05, 101.0), (161.75, 101.0)], w, "B.Cu")
    B.via("+3V3A", 161.75, 101.0, **VS)
    # +3V3A to the DRV8353 AREF via (XA 148.95 / 98.05): B.Cu under U7's body, along y 102.55 south of U7, via
    # beside C108, F.Cu to the damper R13 (block 06 sec. 13) -> C1 -> GND and on to C16.1
    B.trk("+3V3A", [(148.95, 98.05), (149.6, 98.7), (150.75, 99.85), (150.75, 102.55), (154.6, 102.55),
                    (154.75, 102.4)], w, "B.Cu")
    B.via("+3V3A", 154.75, 102.4, **VS)
    B.trk("+3V3A", [(154.75, 102.4), (158.0, 102.4), (158.9, 103.3)], w)
    B.trk("+3V3A", [(155.25, 102.4), ("R13", "1")], 0.2)
    B.trk("DAMP3V3A", [("R13", "2"), (155.0, 104.2), ("C1", "1")], 0.25)
    # MCU analog / VDD cap row GND vias straight to In1
    # (C16's via west of the B.Cu VBUS lane from C108 to C121, x 159.0)
    for ref in ("C65", "C17"):
        x, y = B.P(ref, "2")
        B.via("GND", x, y + 0.62, **VS)
        B.trk("GND", [(ref, "2"), (x, y + 0.62)], 0.25)
    B.via("GND", 158.2, 104.65, **VS)
    B.trk("GND", [("C16", "2"), (158.78, 104.65), (158.2, 104.65)], 0.25)
    B.trk("GND", [("C1", "2"), (155.8, 106.3)], 0.3)
    # DNP snubbers: R3x's phase pad sits on the low-side drain-tab via array (make_pcb); R3x -> C2x (B.Cu)
    for ph, r, c in (("PHA", "R30", "C23"), ("PHC", "R32", "C31")):
        B.trk("SNUB" + ph[-1], [(r, "2"), (c, "1")], 0.4, "B.Cu")
    B.trk("SNUBB", [("R31", "2"), (152.45, 123.775), ("C27", "1")], 0.4, "B.Cu")
    # C27's GND pad sits between J11's and J12's 0.6 mm rings, cut off from GND_fill_B: own via in the pad
    B.via("GND", 152.9, 125.775)
