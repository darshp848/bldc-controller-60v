"""Supplies: 16 V buck U1 (LM5017, F.Cu), 5 V buck U2 (TPS62932, B.Cu), 3.3 V LDO U3 (B.Cu), AUX 5 V limiter U9
(TPS2552, F.Cu) and the rails out of them.

Placement (block 05 sec. 4.9, block 06 sec. 12.1):
  U1 turned so its VIN / RTN pins (2 / 1) face the board edge, where C2 sits across their tips and C5 behind it with
  its GND pad toward pin 1; SW (pin 8) faces L1 pad 1; FB (pin 5) is the far corner from L1. R8 hangs off the SW
  pin's bootstrap cap, so no SW12 copper leaves the top side.
  L1 (8 x 8 mm) east of U1, under J3. C10 on the bottom at L1 pad 2.
  U2 and its whole circuit on B.Cu under U1 / L1: C18 across pins 3 / 4, C12 beside it, L2 on the SW pin, the
  feedback divider at pin 8 fed from the output caps by its own trace, the output caps C13 / C21 at L2 pad 2.
Layer use in the north half:
  In3    VBUS from J1.6 up the west side to the buck's input via V0; +5V from the output caps east along the board
         edge to the +5V pour; +16V from L1's gap to the gate driver's VM via
  In4    +5V pour north-east (U6 VCC, a lane to U9's input), +5V_AUX from U9 to J3.1 and J4.1
  B.Cu   U2 / L2 / C12 / C13 / U3 power loops, the UVLO divider, the 16 V feedback network
60 V spacing (D5): every VBUS / SW12 / BST12 item on the outer layers keeps 0.6 mm from other nets inside the
BUCK_HV / TVS_HV rule areas (rules.kicad_dru); the exceptions are U1's own pads and C7 (see the rule).
"""
from rconst import VS, WE, WS

V0 = (136.6, 77.0)       # VBUS into the buck: In3 lane from J1.6 -> F.Cu (R5, C5, C2, U1.2) and B.Cu (R3)
V5 = (137.15, 79.8)      # +5V from the output caps (B.Cu) onto the In3 lane east
V5B = (153.9, 77.6)      # ... and down into the In4 +5V pour
V16 = ((148.1, 85.4), (148.1, 86.4))   # +16V: L1 pad 2 (F.Cu) <-> C10 / C12 (B.Cu) <-> In3 lane to the VM via
UVLO_V = (138.45, 79.7)
FB_V = (137.845, 87.5)
VCC_V = (139.115, 87.5)
RIPL_V = (138.75, 91.6)
V5AUX = (168.7, 83.6)    # +5V_AUX from U9's output cap onto In4
V5U9 = (168.0, 90.0)     # +5V from the In4 lane up to U9's input cap


def place(B):
    mv = B.move
    # ---- 16 V buck, top side
    mv("U1", 139.75, 83.5, 270, "F")     # pins 1-4 north (1 RTN at the east end), 5-8 south (8 SW at the east end)
    # pad 1 (SW) west, beside U1 pin 8; pad 2 (+16V) east. Eaton's land pattern (2.85 x 6.6 mm pads, 2.8 mm gap):
    # x 147.05 holds pad 1 0.6 mm (D5) off U1's exposed pad; pad 2 then needs the SPI3 transfer vias 0.25 mm east
    mv("L1", 147.05, 85.05, 0, "F")
    mv("C2", 141.02, 78.9, 0, "F")       # 100 nF across the tips of pins 2 (VIN) and 1 (RTN)
    mv("C5", 141.75, 76.9, 0, "F")       # 2.2 uF behind C2: VBUS pad over pin 2's side, GND pad over pin 1's
    mv("R5", 137.5, 78.15, 270, "F")     # RON: VBUS pad north beside the input via, RON pad south at pin 4
    mv("C7", 141.02, 87.83, 0, "F")      # bootstrap across pins 7 / 8, south of the pins
    mv("R8", 141.0, 89.6, 180, "F")      # ripple injection from C7's SW pad (pad 1 east)
    # gate-driver caps at U4's top-left corner (C46 is an 0603 now), clear of R8's SW pad by 0.6 mm
    mv("C43", 139.4, 92.8, 0, "F")
    mv("C45", 141.7, 91.95, 90, "F")
    mv("C46", 143.25, 91.6, 90, "F")
    # ---- UVLO divider on the bottom between the input via and the UVLO via north of pin 3
    mv("R3", 137.6, 77.6, 0, "B")        # VBUS pad west at V0
    mv("R4", 138.05, 79.0, 180, "B")     # UVLO pad east at the UVLO via, GND pad west to C21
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
    mv("R11", 145.35, 81.25, 90, "B")    # +16V pad south over C18, EN pad north
    mv("R12", 146.4, 81.25, 270, "B")    # EN pad north, GND pad south to a via in L1's gap
    mv("C10", 149.6, 86.9, 270, "B")
    # ---- 16 V feedback network and VCC cap under U1's south pins (B.Cu)
    mv("C3", 139.45, 89.2, 270, "B")     # VCC pad north, 0.25 mm from the VCC via under pin 6
    mv("R7", 136.6, 87.6, 180, "B")      # FB pad east at the FB via under pin 5
    mv("R6", 136.75, 89.0, 0, "B")       # FB pad east, +16V pad west
    mv("C9", 137.6, 90.35, 180, "B")     # RIPL pad east, FB pad west
    mv("C8", 137.6, 91.4, 180, "B")      # RIPL pad east, +16V pad west
    # ---- LDO
    mv("U3", 144.6, 90.2, 0, "B")
    mv("C14", 141.5, 90.2, 90, "B")      # +5V pad south at U3 pin 1, GND pad north
    mv("C15", 147.6, 89.3, 90, "B")
    # ---- AUX SPI series resistors under J3's pins (B.Cu); R75 (AUX_nCS) on F.Cu north of the LEDs
    mv("R73", 147.65, 81.45, 90, "B")
    mv("R74", 148.7, 81.45, 90, "B")
    mv("R72", 149.75, 81.45, 90, "B")
    mv("R75", 152.55, 81.75, 180, "F")   # AUX_nCS pad east, AUX_nCS_C pad west toward J3.3; clear of L1's courtyard
    # ---- AUX 5 V limiter in the east wedge north of U8 (outside MECH1's screw-head ring)
    mv("U9", 169.8, 87.0, 90, "F")
    mv("C79", 169.33, 90.0, 0, "F")      # +5V pad west under pin 1, GND pad east
    mv("C80", 169.8, 84.2, 0, "F")       # +5V_AUX pad west, GND pad east
    mv("R85", 172.1, 87.5, 270, "F")     # ILIM pad north, GND pad south
    # ---- CAN: U6 decoupling (C70 VCC on top, C71 VIO beside pin 5, block 08), U8's
    mv("C70", 161.75, 84.0, 90, "F")     # +5V pad south onto U6's VCC via, east of the SWD lanes
    mv("C71", 154.4, 88.0, 180, "B")     # +3V3 pad east toward U6 pin 5 (1.9 mm), GND pad west
    mv("C74", 168.0, 97.0, 270, "B")     # U8 supply decoupling, fed under U8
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
    mv("C77", 146.8, 90.75, 180, "F")    # 7.2 mm, +16V pad east under L1's +16V pad
    mv("C11", 137.6, 94.0, 270, "B")     # +16V pad north on the C78 -> C40 lane
    # RS-422 fail-safe bias (block 08) on F.Cu beside the termination R76: A to +3V3 south, B to GND north
    mv("R83", 168.9, 94.3, 90, "B")      # A pad south toward J4.7, +3V3 pad north onto U8's +3V3 lane
    mv("R84", 168.0, 92.4, 0, "F")       # B pad west at R76.2, GND pad east
    # +3V3A damper (block 06 sec. 13): 1.0 ohm then 4.7 uF to GND, west of C16 at the end of the analog cap row
    mv("R13", 155.25, 103.2, 270, "F")
    mv("C1", 155.0, 105.75, 270, "F")


def buck16(B):
    """LM5017 (U1) and its parts. Every VBUS / SW12 / BST12 copper item keeps 0.6 mm from other nets (D5)."""
    # ---- VBUS: In3 lane from J1.6 (through-hole) north up the west side to V0; F.Cu V0 -> R5 -> C5 -> C2 -> pin 2
    B.trk("VBUS", [("J1", "6"), (132.6, 94.4), (136.55, 90.45), (136.55, 77.45), V0], 0.3, "In3.Cu")
    B.via("VBUS", *V0)
    B.trk("VBUS", [V0, ("R5", "1"), (137.975, 77.3), (139.7, 77.3)], 0.4)
    B.trk("VBUS", [("C5", "1"), (140.25, 78.6), ("C2", "1")], 0.4)
    B.trk("VBUS", [("C2", "1"), (140.385, 79.6), ("U1", "2")], 0.4)
    B.trk("VBUS", [V0, ("R3", "1")], 0.3, "B.Cu")
    # TVS D1 (51.6 A clamp): its VBUS pour on top and four 0.6/0.3 vias into the In4 VBUS plane, two each side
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
    B.trk("UVLO12", [("U1", "3"), (139.115, 80.0), (138.815, 79.7), UVLO_V], 0.2)
    B.via("UVLO12", *UVLO_V, **VS)
    B.trk("UVLO12", [UVLO_V, (138.45, 77.6)], 0.2, "B.Cu")
    B.trk("UVLO12", [UVLO_V, (138.45, 79.0), ("R4", "1")], 0.2, "B.Cu")
    B.trk("GND", [("R4", "2"), (136.8, 79.0), (136.55, 79.25)], 0.25, "B.Cu")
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
    B.trk("VCC12", [VCC_V, ("C3", "1")], 0.25, "B.Cu")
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
    B.trk("GND", [("C14", "2"), (140.475, 89.975), ("C3", "2")], 0.25, "B.Cu")
    B.via("GND", 139.3, 90.65, **VS)
    B.trk("GND", [("C3", "2"), (139.3, 90.65)], 0.25, "B.Cu")
    # ---- +16V out: L1.2 (F.Cu) -> two vias in L1's gap -> C10 / C12 (B.Cu); C77 on top at L1.2
    for v in V16:
        B.via("+16V", *v)
        B.trk("+16V", [v, (148.6, v[1])], 0.5)
    B.trk("+16V", [V16[0], ("C10", "1")], 0.5, "B.Cu")
    B.trk("+16V", [V16[0], V16[1]], 0.5, "B.Cu")
    B.trk("+16V", [("C77", "1"), (148.275, 89.2), (149.0, 88.475), (149.0, 88.0)], 0.6)   # into L1.2 (y <= 88.35)
    B.via("GND", 147.9, 88.5, **VS)                       # C10.2 / C15.2 return, in L1's gap
    B.trk("GND", [("C10", "2"), (147.9, 88.5)], 0.3, "B.Cu")
    B.trk("GND", [("C15", "2"), (147.9, 88.5)], 0.3, "B.Cu")
    B.via("GND", 145.9, 90.0, **VS)                       # C77.2 (south of the INH / INL bus on In2 / In3)
    B.trk("GND", [("C77", "2"), (145.9, 90.0)], 0.4)
    # In3 lane to the gate driver's VM via (XI 140.9 / 96.05); the B.Cu VM caps hang off that via (r_gate)
    B.trk("+16V", [V16[1], (146.6, 87.9), (142.4, 87.9), (141.4, 88.9), (141.4, 95.5), (140.9, 96.0),
                   (140.9, 96.05)], 0.4, "In3.Cu")


def buck5(B):
    """TPS62932 (U2) on B.Cu: C18 across pins 3 / 4, C12 beside it, GND vias at every cap and pin 4."""
    b = "B.Cu"
    # input loop
    B.trk("+16V", [("C18", "1"), (144.9, 83.85), ("U2", "3")], 0.25, b)
    B.trk("GND", [("U2", "4"), ("C18", "2")], 0.3, b)
    B.trk("GND", [("C18", "2"), (145.2, 85.6)], 0.4, b)          # onto C12.2
    B.trk("+16V", [V16[1], (147.6, 85.9), (147.2, 85.9)], 0.5, b)  # onto C12.1
    B.trk("+16V", [(147.1, 85.6), (147.1, 84.1), (146.6, 83.6), ("C18", "1")], 0.4, b)
    B.via("GND", 146.5, 85.08, **VS)                            # pin 4 / C18.2 / C12.2; 0.6 mm off L1.1 (SW12)
    B.trk("GND", [("C18", "2"), (146.0, 84.58), (146.5, 85.08)], 0.3, b)
    # SW node: pin 5 -> L2.1, pin 5 -> C19.2; BST: pin 6 east under the body -> C19.1
    B.trk("SW5", [("U2", "5"), ("L2", "1")], 0.3, b)
    B.trk("SW5", [("U2", "5"), (142.42, 84.95), ("C19", "2")], 0.25, b)
    B.trk("BST5", [("U2", "6"), (143.3, 83.85), (143.3, 85.47), ("C19", "1")], 0.2, b)
    # soft start: pin 7 east under the body, north to C20.1
    B.trk("SS5", [("U2", "7"), (143.15, 83.35), (143.15, 82.0)], 0.15, b)
    # feedback: pin 8 -> R10.1 -> R9.2; R9.1 from C13.1 by its own trace (north of C13 / R4)
    B.trk("FB5", [("U2", "8"), (142.2, 82.49), ("R10", "1")], 0.15, b)
    B.trk("FB5", [("R10", "1"), ("R9", "2")], 0.15, b)
    B.trk("+5V", [("C13", "1"), (137.9, 80.55), (138.2, 80.25), (140.65, 80.25), ("R9", "1")], 0.15, b)
    # enable divider: pin 2 -> x 144.6 -> R11.2 -> R12.1; R11.1 (+16V) -> C18.1; R12.2 -> GND via in L1's gap
    B.trk("EN5", [("U2", "2"), (144.65, 83.35), (144.65, 81.0), (144.91, 80.74), ("R11", "2")], 0.15, b)
    B.trk("EN5", [("R11", "2"), ("R12", "1")], 0.15, b)
    B.trk("+16V", [("R11", "1"), (145.35, 83.4)], 0.25, b)
    B.via("GND", 146.6, 82.3, **VS)
    B.trk("GND", [("R12", "2"), (146.6, 82.3)], 0.2, b)
    # RT (pin 1) and the SS / FB-divider grounds on one trace north of the row
    B.trk("GND", [("U2", "1"), (144.04, 81.0), (143.81, 80.77), ("C20", "2"), ("R10", "2")], 0.2, b)
    B.via("GND", 142.7, 79.8, **VS)                             # C20 / R10 return (north of the In2 CAN pair)
    B.trk("GND", [("R10", "2"), (142.2, 80.3), (142.7, 79.8)], 0.2, b)
    # output: L2.2 -> C13.1 -> C21.1; C13.2 to its via; V5 onto the In3 lane east
    B.trk("+5V", [("L2", "2"), (138.2, 82.6), (138.2, 81.6)], 0.6, b)
    B.trk("+5V", [("C13", "1"), ("C21", "1")], 0.5, b)
    B.trk("GND", [("C13", "2"), (139.55, 82.3)], 0.3, b)
    B.trk("GND", [("C21", "2"), (135.3, 78.6)], 0.3, b)
    B.via("GND", 135.3, 78.6, **VS)
    B.via("+5V", *V5, **VS)
    B.trk("+5V", [V5, (137.6, 80.25), ("C13", "1")], 0.3, b)
    B.trk("+5V", [V5, (137.15, 78.25), (137.8, 77.6), (V5B[0], 77.6)], 0.4, "In3.Cu")
    B.via("+5V", *V5B, **VS)
    # +5V south to the LDO (B.Cu, south of L2 and C19), U3.3 -> U3.1 -> C14.1
    B.trk("+5V", [("L2", "2"), (138.5, 86.75), (143.46, 86.75), ("U3", "3")], 0.3, b)
    B.trk("+5V", [("U3", "3"), (142.8, 89.25), (142.5, 89.55), (142.5, 90.85), (142.8, 91.15), ("U3", "1")], 0.3, b)
    B.trk("+5V", [(142.5, 90.975), ("C14", "1")], 0.3, b)
    # LDO GND pin to its via under the body; +3V3 out -> C15.1 -> R40.1
    B.via("GND", 144.6, 90.2, **VS)
    B.trk("GND", [("U3", "2"), (144.6, 90.2)], 0.3, b)
    B.trk("+3V3", [("U3", "5"), (146.6, 91.15), (147.6, 90.15), ("C15", "1")], 0.3, b)


def aux5(B):
    """+5V pour (In4) and the TPS2552 AUX limiter with its +5V_AUX lanes to J3.1 and J4.1."""
    # In4 +5V pour north-east: fed by V5B, holds U6 VCC's via; notched (x < 153.5, y > 83.4) under the bottom-side
    # encoder / SPI3 lanes so no bottom lane crosses its edge
    B.zone("+5V", "In4.Cu", [(152.6, 77.5), (163.0, 77.5), (163.0, 87.0), (153.5, 87.0), (153.5, 83.4),
                             (152.6, 83.4)], priority=2, thermal=True, name="P5V_In4")
    # U6 VCC via; C70 on top
    B.via("+5V", 162.45, 85.2, **VS)
    B.trk("+5V", [(162.45, 85.2), ("U6", "3")], 0.3, "B.Cu")
    B.trk("+5V", [("C70", "1"), (162.45, 85.2)], 0.25)
    B.via("GND", 162.35, 83.6, **VS)                       # C70.2 and U6.2 (GND) return
    B.trk("GND", [("C70", "2"), (162.35, 83.6)], 0.25)
    B.trk("GND", [("U6", "2"), (162.35, 83.6)], 0.3, "B.Cu")
    # +5V on In4 east past MECH1 to U9's input cap
    B.trk("+5V", [(162.45, 85.2), (163.9, 86.65), (167.6, 86.65), (168.0, 87.05), V5U9], 0.3, "In4.Cu")
    B.via("+5V", *V5U9, **VS)
    B.trk("+5V", [V5U9, ("C79", "1")], 0.3)
    B.trk("+5V", [(168.75, 90.0), (168.75, 88.14)], 0.2)    # C79.1 -> U9.1, west of U9's GND via
    # GND: pins 2 / 3 (EN tied low) and C79.2 to a via under U8's body; C80.2, R85.2 to their own vias
    B.trk("GND", [("U9", "2"), ("U9", "3")], 0.3)
    B.via("GND", 169.25, 89.2, **VS)                      # under U8's body, between its pad columns
    B.trk("GND", [("U9", "2"), (169.8, 88.65), (169.25, 89.2)], 0.3)
    B.trk("GND", [(169.25, 89.2), ("C79", "2")], 0.3)
    B.via("GND", 171.0, 84.2, **VS)
    B.trk("GND", [("C80", "2"), (171.0, 84.2)], 0.3)
    B.via("GND", 172.75, 87.98, **VS)
    B.trk("GND", [("R85", "2"), (172.75, 87.98)], 0.25)
    # ILIM: pin 5 north, east above pin 4, down to R85.1
    B.trk("ILIM_AUX", [("U9", "5"), (169.8, 84.95), (171.6, 84.95), (172.1, 85.45), ("R85", "1")], 0.15)
    # +5V_AUX: pin 6 -> C80.1 -> via; In4 north-west round MECH1 and along the north edge to J3.1, and south to J4.1
    B.trk("+5V_AUX", [("U9", "6"), (168.85, 84.7), ("C80", "1")], 0.3)
    B.trk("+5V_AUX", [("C80", "1"), V5AUX], 0.3)
    B.via("+5V_AUX", *V5AUX, **VS)
    # (between MECH1's hole and the board's notch at x 167.3: 2.0 mm from the hole centre, 0.35 mm from the edge)
    B.trk("+5V_AUX", [V5AUX, (168.45, 83.35), (167.2, 83.35), (166.8, 82.95), (166.8, 81.0), (164.0, 78.2),
                      (163.2, 77.4), (162.8, 77.0), (153.15, 77.0), ("J3", "1")], 0.3, "In4.Cu")
    B.trk("+5V_AUX", [V5AUX, (168.6, 83.7), (168.6, 101.4), (169.8, 102.6), ("J4", "1")], 0.3, "In4.Cu")


def hv_areas(B):
    """Rule areas for D5's 0.6 mm (rules.kicad_dru): the buck, J1 / J2 and the termination parts on both outer
    layers (south edge kept north of the gate-driver caps C43 / C45 / C46 east of x 137.8, and west of the
    VDRAIN parts C44 / R82 / C76 below D1), and D1 with its VBUS pour on F.Cu only."""
    B.rule_area("BUCK_HV", "*", [(120.5, 73.0), (152.2, 73.0), (152.2, 91.6), (137.8, 91.6), (137.8, 93.9),
                                 (134.3, 93.9), (134.3, 104.5), (120.5, 104.5)])
    B.rule_area("TVS_HV", "F.Cu", [(132.4, 98.0), (139.3, 98.0), (139.3, 104.5), (132.4, 104.5)])


def route(B):
    hv_areas(B)
    # J3's GND pin sits between the In3 +5V lane and the In2 CAN pair: solid to the inner GND fills, no spokes
    B.solid("J3", pads={"2"})
    buck16(B)
    buck5(B)
    aux5(B)
    # ---- +3V3 south of U5: the In4 lane from U5 pin 24's via (r_mcu) ends at U7; R81 bridges U7 pins 12 / 11,
    # C72 (block 08) beside it, its GND to U4's exposed-pad via; U7 pin 13 to the same row of vias
    B.via("+3V3", 148.3, 100.6, **VS)
    B.trk("+3V3", [(148.3, 100.6), (148.3, 100.0), ("U7", "11")], 0.2, "B.Cu")
    B.trk("+3V3", [("U7", "11"), ("R81", "1"), ("C72", "1")], 0.2, "B.Cu")
    B.trk("ENC_V3", [("U7", "12"), ("R81", "2")], 0.2, "B.Cu")
    B.trk("GND", [("C72", "2"), (144.55, 98.3), (144.6, 98.0)], 0.25, "B.Cu")
    B.trk("GND", [("U7", "13"), (146.2, 98.7), (145.9, 98.4), (145.6, 98.1), (145.6, 98.0)], 0.25, "B.Cu")
    # U7 pin 5 (GND) to C50's return via in pin 12's corner
    B.trk("GND", [("U7", "5"), (153.95, 100.65), (154.75, 99.85), (154.75, 99.0), (154.55, 98.8)], 0.2, "B.Cu")
    # U8 decoupling C74 under U8 from U8.1; its own return via
    B.trk("+3V3", [("U8", "1"), (168.0, 92.505), (168.0, 96.3), ("C74", "1")], 0.25, "B.Cu")
    B.via("GND", 167.95, 98.08, **VS)                      # west of the In4 +5V_AUX lane (x 168.6)
    B.trk("GND", [("C74", "2"), (167.95, 98.08)], 0.3, "B.Cu")
    B.solid("C74", pads={"2"})
    # U8 GND pin 4 to its own via (block 08)
    B.via("GND", 166.9, 89.2, **VS)
    B.trk("GND", [("U8", "4"), (166.9, 89.2)], 0.3, "B.Cu")
    # RS-422 fail-safe bias: R83 (B.Cu) from J4.7 (A) to U8's +3V3 lane; R84 (F.Cu) from R76.2 (B) to a GND via
    B.trk("RS422_A", [("R83", "1"), (169.4, 94.78), ("J4", "7")], 0.2, "B.Cu")
    B.trk("+3V3", [("R83", "2"), (168.0, 93.82)], 0.25, "B.Cu")
    B.trk("RS422_B", [("R76", "2"), (167.49, 93.24), ("R84", "1")], 0.2)
    B.via("GND", 167.8, 91.65, **VS)
    B.trk("GND", [("R84", "2"), (168.2, 91.95), (167.8, 91.65)], 0.2)


def sense(B):
    """Analog lines south of U5: VBUS sense divider, FET / motor NTCs, +3V3A to R79 and U4's AREF, the +3V3A damper
    and the DNP snubbers. The two NTC lines run on In3 down channel C (x 157.6-159.6, free of DC-link vias)."""
    w = WS
    # VBUS for the sense divider and the DC-link caps beside it (B.Cu)
    B.trk("VBUS", [("C108", "1"), ("R1", "1")], 0.4, "B.Cu")
    B.trk("VBUS", [("C108", "1"), (159.0, 104.6), (159.0, 108.2), ("C121", "1")], 0.6, "B.Cu")
    B.trk("VBUS", [(161.0, 109.7), ("C26", "1")], 0.6, "B.Cu")
    B.trk("VBUS", [("C30", "1"), ("C105", "1")], 0.6)
    # VBUS_SENSE: pin 11's via under U5 -> In2 east under U5 (y 97.6), south between the bottom and right rings
    B.trk("VBUS_SENSE", [(155.4, 96.75), (156.25, 97.6), (161.5, 97.6), (162.35, 98.45), (162.35, 102.4)], w,
          "In2.Cu")
    B.via("VBUS_SENSE", 162.35, 102.4, **VS)
    B.trk("VBUS_SENSE", [(162.35, 102.4), ("R1", "2"), ("R2", "1"), ("C4", "1")], 0.2, "B.Cu")
    # FET NTC
    B.via("GND", 156.1, 101.9, **VS)
    B.trk("GND", [("C32", "2"), (156.1, 101.9)], 0.3)
    B.via("TEMP_FET", 158.35, 100.85, **VS)
    B.trk("TEMP_FET", [("R33", "2"), (158.35, 100.85)], 0.2)
    # (west of Q5's drain-tab via array, between RS3's ground vias and it)
    B.trk("TEMP_FET", [(158.35, 100.85), (158.5, 101.0), (158.5, 102.9), (157.025, 104.375), (157.025, 116.325),
                       (157.5, 116.8), (157.5, 122.8), (148.8, 122.8), (148.2, 122.2), (144.9, 122.2)], w, "In3.Cu")
    B.via("TEMP_FET", 144.9, 122.2, **VS)
    B.trk("TEMP_FET", [(144.9, 122.2), ("TH1", "1")], 0.2, "B.Cu")
    # motor NTC
    B.via("TEMP_MOTOR_C", 163.3, 102.0, **VS)
    B.trk("TEMP_MOTOR_C", [("R79", "2"), (163.3, 102.0)], 0.2)
    B.trk("TEMP_MOTOR_C", [(163.3, 102.0), (163.3, 117.9), (165.43, 117.9), ("J5", "1")], w, "In3.Cu")
    # +3V3A: R79.1 -> via -> B.Cu along y 101.0 -> via on the VDDA trunk
    B.trk("+3V3A", [("R79", "1"), (165.2, 101.9)], w)
    B.via("+3V3A", 165.2, 101.9, **VS)
    B.trk("+3V3A", [(165.2, 101.9), (164.3, 101.0), (159.0, 101.0)], w, "B.Cu")
    B.via("+3V3A", 159.0, 101.0, **VS)
    # +3V3A to the DRV8353 AREF via (XA 148.95 / 98.05): B.Cu under U7's body, along y 102.55 south of U7, via
    # beside C108, F.Cu to C16.1 and the damper R13 (block 06 sec. 13) -> C1 -> GND
    B.trk("+3V3A", [(148.95, 98.05), (149.6, 98.7), (150.75, 99.85), (150.75, 102.55), (154.6, 102.55),
                    (154.75, 102.4)], w, "B.Cu")
    B.via("+3V3A", 154.75, 102.4, **VS)
    B.trk("+3V3A", [(154.75, 102.4), (155.5, 102.4), ("C16", "1")], w)
    B.trk("+3V3A", [(155.25, 102.4), ("R13", "1")], 0.2)
    B.trk("DAMP3V3A", [("R13", "2"), (155.0, 104.2), ("C1", "1")], 0.25)
    # MCU analog / VDD cap row GND vias straight to In1
    for refs, x, y in ((("C16",), 156.55, 105.03), (("C65",), 157.5, 105.13), (("C17",), 159.85, 104.88)):
        B.via("GND", x, y, **VS)
        for ref in refs:
            B.trk("GND", [(ref, "2"), (x, y)], 0.25)
    B.trk("GND", [("C1", "2"), (155.8, 106.3)], 0.3)
    # DNP snubbers: R3x's phase pad sits on the low-side drain-tab via array (make_pcb); R3x -> C2x (B.Cu)
    for ph, r, c in (("PHA", "R30", "C23"), ("PHC", "R32", "C31")):
        B.trk("SNUB" + ph[-1], [(r, "2"), (c, "1")], 0.4, "B.Cu")
    B.trk("SNUBB", [("R31", "2"), (152.4, 123.725), ("C27", "1")], 0.4, "B.Cu")
