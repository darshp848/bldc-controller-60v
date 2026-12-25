"""Hand placement of every schematic sheet (used by gen_sch.py through schem.Layout).

Connectivity still comes only from design.py: schem.Layout refuses a wire that joins two nets and names every
wired group with its design.py net. This file decides only where things sit and which pins are drawn wired.
Units: mm, y down. Keep parts on the 2.54 mm grid so pin ends land on it.
"""

BLUE = (225, 236, 255)
GREEN = (226, 245, 228)
ORANGE = (255, 238, 220)
PURPLE = (240, 230, 252)
GREY = (238, 238, 238)
YELLOW = (255, 250, 215)
RED = (255, 228, 228)

# wire colours by function
C_CAN = (0, 110, 160)
C_SPI = (150, 60, 160)
C_PWM = (190, 90, 0)
C_SENSE = (0, 130, 60)
C_GATE = (200, 0, 0)


def power_input(L):
    L.paper = "A3"
    # ---------------------------------------------------------------- connectors
    L.BOX(12.7, 17.78, 129.54, 105.41, "Power + CAN input: 2 x Micro-Fit 3.0 2x3 (MD80 daisy chain)", BLUE)
    for ref, y in (("J1", 38.1), ("J2", 76.2)):
        L.P(ref, 60.96, y, 0, f=(-2.54, -8.89, "left"))
        L.L(ref + ".1", stub=2.54, color=C_CAN)
        L.PWR(ref + ".3", stub=17.78)
        L.PWR(ref + ".5", stub=2.54)
        L.PWR(ref + ".2", stub=17.78)
        L.L(ref + ".4", stub=2.54, color=C_CAN)
        L.PWR(ref + ".6", stub=27.94)
    L.T(17.78, 96.52, "J1 and J2 are wired pin for pin: bus power and CAN pass through to the next drive.")
    L.T(17.78, 100.33, "Pads 1-3: row at the board edge; column order CAN / GND / VBUS (MAB connector drawing).")

    # ---------------------------------------------------------------- surge clamp + DC link
    L.BOX(137.16, 17.78, 401.32, 140.97, "Bus surge clamp and DC-link capacitors (VBUS 12-60 V)", ORANGE)
    x0, top, bot = 147.32, 40.64, 58.42
    L.P("D1", x0, 49.53, 270, f=(3.81, -0.635, "left"))
    L.PWR((x0, top - 5.08), net="VBUS")
    L.W((x0, top - 5.08), "D1.1")
    L.W("D1.2", (x0, bot + 5.08))
    L.PWR((x0, bot + 5.08), net="GND")
    L.P("#FLG01", x0 + 10.16, top - 5.08)
    L.P("#FLG02", x0 + 10.16, bot + 5.08)
    L.T(x0 - 6.35, 71.12, "D1: 5 kW TVS, VRWM 60 V,")
    L.T(x0 - 6.35, 74.93, "VC 96.8 V at 51.7 A")
    L.T(x0 - 6.35, 78.74, "(sized by sim/bus_surge.py)")
    caps = ["C%d" % (100 + k) for k in range(24)]
    for row, ys in enumerate((49.53, 105.41)):
        xs = x0 + 33.02
        refs = caps[row * 12:(row + 1) * 12]
        L.bank(refs, xs, ys, pitch=17.78)
        if row == 0:
            L.W((x0, top - 5.08), (xs, top - 5.08), "C100.1")
            L.W((x0, bot + 5.08), (xs, bot + 5.08), "C100.2")
        else:
            L.W((xs - 7.62, ys - 8.89), "C112.1")
            L.PWR((xs - 7.62, ys - 8.89), net="VBUS")
            L.W((xs - 7.62, ys + 8.89), "C112.2")
            L.PWR((xs - 7.62, ys + 8.89), net="GND")
    L.T(x0 + 27.94, 83.82, "24 x 2.2 uF 100 V X7S 1206 (TDK C3216X7S2A225K160AE): 12 on the top side, 12 on the "
                          "bottom, in the MD80 DC-link row")

    # ---------------------------------------------------------------- bus sense divider
    L.BOX(12.7, 113.03, 129.54, 172.72, "Bus voltage sense (ADC PA3, 28.4 : 1)", GREEN)
    xs, ys = 40.64, 130.81
    L.P("R1", xs, ys, 0)
    L.PWR("R1.1")
    L.P("R2", xs, ys + 12.7, 0)
    L.W("R1.2", "R2.1")
    L.PWR("R2.2")
    L.P("C4", xs + 12.7, ys + 12.7, 0)
    node = L.at("R1.2")
    L.W(node, (xs + 12.7, node[1]), "C4.1")
    L.W((xs + 12.7, node[1]), (xs + 25.4, node[1]), color=C_SENSE)
    L.L((xs + 25.4, node[1]), net="VBUS_SENSE", angle=0)
    L.PWR("C4.2")
    L.T(17.78, 160.02, "93.7 V full scale -> 3.30 V. PA3 stays <= 4.0 V with the TVS clamping (104.3 V hot).")
    L.T(17.78, 163.83, "R1 0603 for its 75 V rating.")


def tap(L, pt, dx, dy, net, color=None):
    """Short wire from a point on a net, ending in that net's label (horizontal taps read best)."""
    end = (round(pt[0] + dx, 4), round(pt[1] + dy, 4))
    L.W(pt, end, color=color)
    ang = {(1, 0): 0, (-1, 0): 180, (0, -1): 90, (0, 1): 270}[((dx > 0) - (dx < 0), (dy > 0) - (dy < 0))]
    L.L(end, net=net, angle=ang)
    return end


def regulators(L):
    L.paper = "A3"
    # ================================================================ 60 V -> +16V (LM5017)
    L.BOX(12.7, 30.48, 262.89, 119.38, "VBUS -> +16V: LM5017 100 V COT buck, ~1 MHz, 600 mA (gate drive and 5 V buck)",
          ORANGE)
    rail = 45.72
    L.PWR((20.32, rail), net="VBUS")
    L.bank(["C2", "C5", "C6"], 25.4, rail + 2.54, pitch=15.24)
    L.PWR("C2.2")
    L.P("U1", 127, 76.2)
    L.W((20.32, rail), (111.76, rail), (111.76, 71.12), "U1.2")
    # UVLO divider
    L.P("R3", 73.66, 71.12)
    L.P("R4", 73.66, 86.36)
    L.W("R3.1", (73.66, rail))
    L.W("R3.2", "R4.1")
    L.PWR("R4.2")
    L.W((73.66, 78.74), "U1.3")
    tap(L, (73.66, 78.74), -5.08, 0, "UVLO12")
    # RON to VIN
    L.P("R5", 96.52, 63.5, f="left")
    L.W("R5.1", (96.52, rail))
    L.W("R5.2", (96.52, 73.66), "U1.4")
    L.L((104.14, 73.66), net="RON12", angle=90)
    L.W("U1.1", "U1.9")
    L.PWR("U1.9")
    # bootstrap
    L.P("C7", 144.78, 66.04)
    L.W("U1.7", (139.7, 71.12), (139.7, 63.5), "C7.1")
    tap(L, (139.7, 63.5), -5.08, 0, "BST12")
    # switch node, inductor, ripple injection
    L.P("L1", 175.26, 73.66, 90, f="above2")
    L.W("U1.8", "L1.1")
    L.W("C7.2", (144.78, 73.66))
    L.L((152.4, 73.66), net="SW12", angle=270)
    L.P("R8", 160.02, 76.2)
    L.P("C9", 160.02, 83.82)
    L.W("R8.2", "C9.1")
    L.P("C8", 187.96, 78.74, 180)
    L.W("C8.1", (160.02, 81.28))
    L.W("C8.2", (187.96, 73.66))
    L.L((172.72, 81.28), net="RIPL12", angle=270)
    # output, feedback divider
    L.W("L1.2", (254, 73.66))
    L.P("R6", 205.74, 76.2)
    L.P("R7", 205.74, 99.06)
    L.W("R6.2", "R7.1")
    L.PWR("R7.2")
    L.W("C9.2", (160.02, 93.98), (205.74, 93.98))
    tap(L, (205.74, 88.9), 5.08, 0, "FB12")
    L.L("U1.5", stub=2.54)
    L.P("C3", 144.78, 86.36)
    L.W("U1.6", "C3.1")
    L.PWR("C3.2")
    L.L((139.7, 83.82), net="VCC12", angle=270)
    L.bank(["C10", "C11"], 218.44, 76.2, pitch=15.24)
    L.PWR("C10.2")
    L.PWR((248.92, 73.66), net="+16V")
    L.P("#FLG03", 254, 73.66)
    L.T(17.78, 104.14, "UVLO on at 10.9 V, off at 8.9 V (R3 / R4). RON 130 k to VIN: 723-1576 kHz. Vout 15.16-16.64 V "
                       "(R6 / R7, 0.1 %), 15.96 V typical.")
    L.T(17.78, 107.95, "Type 3 ripple injection R8 / C8 / C9 gives >= 25 mV at FB. Below a 21.8 V bus the rail follows "
                       "the bus (9.0 V at 12 V).")
    L.T(17.78, 111.76, "L1 Panasonic ETQ-P4M101KVC 100 uH, Isat 3.5 A. Block 05 of docs/design has every value's "
                       "derivation.")

    # ================================================================ +16V -> +5V (TPS62932)
    L.BOX(12.7, 127, 232.41, 200.66, "+16V -> +5V: TPS62932 buck, 1.2 MHz, 2 A", GREEN)
    rail = 142.24
    L.PWR((30.48, rail), net="+16V")
    L.bank(["C12", "C18"], 38.1, rail + 2.54, pitch=15.24)
    L.PWR("C12.2")
    L.P("U2", 127, 162.56)
    L.W((30.48, rail), (111.76, rail), (111.76, 154.94), "U2.3")
    L.P("R11", 76.2, 152.4)
    L.P("R12", 76.2, 165.1)
    L.W("R11.1", (76.2, rail))
    L.W("R11.2", "R12.1")
    L.PWR("R12.2")
    L.W((76.2, 157.48), "U2.2")
    tap(L, (76.2, 157.48), -5.08, 0, "EN5")
    L.P("C20", 91.44, 167.64)
    L.W("U2.7", "C20.1")
    L.PWR("C20.2")
    L.L((106.68, 165.1), net="SS5", angle=270)
    L.P("C19", 142.24, 157.48, f="left")
    L.W("U2.6", "C19.1")
    L.L((137.16, 154.94), net="BST5", angle=90)
    L.P("L2", 157.48, 162.56, 90, f="above2")
    L.W("U2.5", "L2.1")
    L.W("C19.2", (142.24, 162.56))
    L.L((148.59, 162.56), net="SW5", angle=90)
    L.W("L2.2", (226.06, 162.56))
    L.P("R9", 172.72, 165.1)
    L.P("R10", 172.72, 177.8)
    L.W("R9.2", "R10.1")
    L.PWR("R10.2")
    L.W("U2.8", (172.72, 170.18))
    tap(L, (172.72, 172.72), 5.08, 0, "FB5")
    L.bank(["C13", "C21"], 190.5, 165.1, pitch=15.24)
    L.PWR("C13.2")
    L.PWR((220.98, 162.56), net="+5V")
    L.P("#FLG04", 226.06, 162.56)
    L.T(17.78, 187.96, "Start 7.58 V, stop 6.79 V on +16V (R11 / R12). Soft start 1.45 ms (C20). Vout 4.98 V (R9 / R10). "
                       "RT to GND: 1.2 MHz.")
    L.T(17.78, 191.77, "C13 + C21 keep >= 10 uF effective at 5 V (TI Table 10-2). Block 06 of docs/design.")

    # ================================================================ +5V -> +3V3 (TLV75733) and +3V3A
    L.BOX(240.03, 127, 401.32, 200.66, "+5V -> +3V3 LDO (TLV75733, 1 A) and the +3V3A analog rail", PURPLE)
    rail = 154.94
    L.P("U3", 281.94, 157.48, f=(-7.62, -8.89, "left"))
    L.PWR((248.92, rail), net="+5V")
    L.W((248.92, rail), "U3.1")
    L.P("C14", 256.54, 157.48)
    L.PWR("C14.2")
    L.W("U3.3", (269.24, 157.48), (269.24, rail))
    L.P("C15", 297.18, 157.48)
    L.PWR("C15.2")
    L.P("FB1", 314.96, rail, 90, f="below2")
    L.W("U3.5", "FB1.1")
    L.PWR((304.8, rail), net="+3V3")
    L.bank(["C16", "C17"], 330.2, 157.48, pitch=15.24)
    L.PWR("C16.2")
    L.W("FB1.2", (360.68, rail))
    L.P("R13", 360.68, 157.48, f="left")
    L.P("C1", 360.68, 167.64, f="left")
    L.W("R13.2", "C1.1")
    L.PWR("C1.2")
    tap(L, (360.68, 162.56), 5.08, 0, "DAMP3V3A")
    L.PWR((320.04, rail), net="+3V3A")
    L.P("#FLG05", 322.58, rail)
    L.T(245.11, 184.15, "+3V3A feeds VDDA / VREF+, the DRV8353 VREF and the thermistor dividers.")
    L.T(245.11, 187.96, "R13 + C1 damp the FB1 / capacitor resonance (Q 9.2; peak Zout 11.1 -> 1.3 ohm). "
                        "Block 06 sec. 10-13.")


def power_stage(L):
    L.paper = "A3"
    rail = 40.64
    L.BOX(12.7, 27.94, 254, 127, "Three-phase bridge: 6 x ISC022N10NM6 (100 V, 2.2 mOhm), shunts on phases A and C",
          RED)
    L.PWR((22.86, rail), net="VBUS")
    L.W((22.86, rail), (50.8 + 2 * 71.12 + 38.1, rail))
    for i, ph in enumerate("ABC"):
        x0 = 50.8 + i * 71.12
        hi, lo = "Q%d" % (2 * i + 1), "Q%d" % (2 * i + 2)
        rh, rl = "R%d" % (20 + 2 * i), "R%d" % (21 + 2 * i)
        cdec, rsn, csn = "C%d" % (22 + 4 * i), "R%d" % (30 + i), "C%d" % (23 + 4 * i)
        pad = "J%d" % (10 + i)
        L.T(x0 - 20.32, 35.56, "Phase %s" % ph, size=1.778, bold=True)
        L.P(hi, x0, 63.5)
        L.P(lo, x0, 83.82)
        L.W("%s.5" % hi, (x0 + 2.54, rail))
        L.W("%s.1" % hi, "%s.5" % lo, color=C_PWM)
        # gate resistors and gate-side labels
        for q, r, y in ((hi, rh, 63.5), (lo, rl, 83.82)):
            L.P(r, x0 - 15.24, y, 90)
            L.W("%s.2" % r, "%s.4" % q, color=C_GATE)
            L.L("%s.1" % r, color=C_GATE)
            L.L((x0 - 8.89, y), net=L.net("%s.4" % q), angle=90)
        # bus decoupling at the high-side drain
        L.P(cdec, x0 + 38.1, rail + 2.54)
        L.PWR("%s.2" % cdec)
        # phase node: snubber (DNP), motor pad, label
        L.W((x0 + 2.54, 73.66), (x0 + 33.02, 73.66), color=C_PWM)
        L.P(rsn, x0 + 25.4, 78.74)
        L.W("%s.1" % rsn, (x0 + 25.4, 73.66))
        L.P(csn, x0 + 25.4, 88.9)
        L.W("%s.2" % rsn, "%s.1" % csn)
        L.PWR("%s.2" % csn)
        tap(L, (x0 + 25.4, 83.82), 5.08, 0, "SNUB%s" % ph)
        L.P(pad, x0 + 38.1, 73.66)
        L.L((x0 + 30.48, 73.66), net="PH%s" % ph, angle=90)
        # low side: shunt or ground
        if ph in "AC":
            rs = "RS%d" % (i + 1)
            L.P(rs, x0 + 2.54, 99.06, f=(-3.81, -0.635, "right"))
            L.W("%s.1" % lo, "%s.1" % rs)
            L.L((x0 + 2.54, 91.44), net="LS%s" % ph, angle=180)
            # D36: capacitor and damping resistor from the high-side drain to the low-side source, before the shunt.
            # The branch crosses the phase wire (y 73.66) without a dot.
            xd, cd, rd = x0 + 20.32, "C%d" % (25 + 4 * i), "R%d" % (34 + i)
            L.P(cd, xd, 48.26)
            L.P(rd, xd, 58.42)
            L.W((xd, rail), "%s.1" % cd)
            L.W("%s.2" % cd, "%s.1" % rd)
            tap(L, (xd, 53.34), 5.08, 0, "DMP%s" % ph)
            L.W("%s.2" % rd, (xd, 91.44), (x0 + 2.54, 91.44))
            L.L("%s.2" % rs, stub=2.54, color=C_SENSE)
            L.L("%s.3" % rs, stub=2.54, color=C_SENSE)
            L.PWR("%s.4" % rs)
        else:
            L.PWR("%s.1" % lo)
    L.T(17.78, 113.03, "Two-shunt sensing (phases A and C, as on ODrive v3): both 0.5 mOhm shunts fit on the top side "
                       "between the high-side FETs, which halves the commutation loop.")
    L.T(17.78, 116.84, "Phase B's low side goes straight to GND; ib = -(ia + ic). RC snubbers R30-R32 / C23, C27, C31 "
                       "are DNP (fit only for the first double-pulse comparison).")
    L.T(17.78, 120.65, "Gate resistors 2.2 ohm: >= 1.43 ohm keeps the gate loop Q <= 1 (blocks 01, 02).")
    L.T(17.78, 124.46, "C25 / R34 and C33 / R36 join VBUS to the low-side source before the shunt: less undershoot at the "
                       "driver's SHx pin (change list 18, D36).")

    # ---------------------------------------------------------------- FET thermistor
    L.BOX(261.62, 27.94, 401.32, 101.6, "FET temperature (NTC on the power stage, ADC PB0)", GREEN)
    L.P("R33", 289.56, 60.96)
    L.P("TH1", 289.56, 73.66)
    L.W("R33.2", "TH1.1")
    L.PWR("R33.1")
    L.PWR("TH1.2")
    L.P("C32", 314.96, 73.66)
    L.W((289.56, 66.04), (314.96, 66.04), "C32.1")
    L.PWR("C32.2")
    tap(L, (314.96, 66.04), 7.62, 0, "TEMP_FET", color=C_SENSE)
    L.T(266.7, 90.17, "TH1 Murata NCU18XH103F60RB, 10 k at 25 C, B 3380 K.")


def gate_driver(L):
    L.paper = "A3"
    L.BOX(165.1, 50.8, 266.7, 147.32, "DRV8353FS gate driver, 3 current-sense amplifiers, SPI", ORANGE)
    L.P("U4", 215.9, 106.68, f=(-12.7, -40.64, "left"))
    colors = {}
    for n in ("INHA", "INLA", "INHB", "INLB", "INHC", "INLC"):
        colors[n] = C_PWM
    for n in ("DRV_nCS", "DRV_SCK", "DRV_MOSI", "DRV_MISO"):
        colors[n] = C_SPI
    for n in ("GHA", "GLA", "GHB", "GLB", "GHC", "GLC"):
        colors[n] = C_GATE
    for n in ("SPA", "SNA", "SPC", "SNC", "SOA_DRV", "SOB_DRV", "SOC_DRV"):
        colors[n] = C_SENSE
    L.pin_labels("U4", stub=2.54, colors=colors)
    L.PWR("U4.3", stub=2.54)
    L.PWR("U4.24", stub=17.78)
    L.W("U4.39", (195.58, 132.08), (195.58, 137.16), "U4.41")
    L.W("U4.25", (195.58, 134.62))
    L.PWR((195.58, 137.16), net="GND")
    L.W("U4.12", (251.46, 96.52), (251.46, 99.06), "U4.11")
    L.PWR((251.46, 99.06), net="GND")

    # ---------------------------------------------------------------- supplies and charge pump
    L.BOX(12.7, 30.48, 157.48, 147.32, "Driver supply, VDRAIN filter, charge pump and regulator capacitors", BLUE)
    rail = 50.8
    L.PWR((22.86, rail), net="+16V")
    L.bank(["C40", "C77", "C78", "C41"], 27.94, rail + 2.54, pitch=17.78)
    L.W((22.86, rail), "C40.1")
    L.PWR("C40.2")
    L.T(17.78, 74.93, "VM: 3 x 10 uF 50 V keep >= 10 uF effective at 16.64 V, -40 to 125 C (block 02).")
    # VDRAIN filter
    L.P("R82", 111.76, 50.8)
    L.PWR("R82.1")
    L.P("C76", 111.76, 63.5)
    L.W("R82.2", "C76.1")
    L.PWR("C76.2")
    L.W((111.76, 58.42), (127, 58.42))
    L.P("#FLG06", 119.38, 58.42)
    L.L((127, 58.42), net="VDRAIN", angle=0)
    L.T(17.78, 78.74, "VDRAIN: R82 / C76 tau 47 ns, so VDRAIN tracks the bus; R82 stays small because the "
                      "charge-pump current flows in it.")
    # charge pump and internal regulators
    L.P("C43", 35.56, 88.9)
    L.end("C43.1", -1)
    L.end("C43.2", -1)
    L.P("C44", 60.96, 88.9)
    L.end("C44.1", -1)
    L.end("C44.2", -1)
    L.P("C45", 86.36, 88.9)
    L.end("C45.1", -1)
    L.P("C46", 111.76, 88.9)
    L.end("C46.1", -1)
    L.P("C47", 134.62, 88.9)
    L.P("C42", 134.62, 106.68)
    # logic pull-ups / pull-down
    L.P("R40", 35.56, 124.46)
    L.end("R40.2", -1, color=C_SPI)
    L.P("R41", 60.96, 124.46)
    L.end("R41.2", -1, color=C_SPI)
    L.P("R42", 86.36, 124.46)
    L.end("R42.1", -1)
    L.T(17.78, 104.14, "C42: VBUS HF bypass next to U1's input.  C47: VREF (+3V3A).")
    L.T(17.78, 140.97, "R41 1 k: SDO is open drain; 1 k allows 5 MHz SPI (10 k limited it to 2.3 MHz).")

    # ---------------------------------------------------------------- CSA output filters
    L.BOX(274.32, 50.8, 401.32, 147.32, "Current-sense amplifier output filters (block 04)", GREEN)
    for k, (r, c) in enumerate((("R43", "C48"), ("R44", "C49"), ("R45", "C50"))):
        y = 71.12 + 22.86 * k
        L.P(r, 302.26, y, 90)
        L.L("%s.1" % r, color=C_SENSE)
        L.P(c, 322.58, y + 2.54)
        L.W("%s.2" % r, "%s.1" % c, color=C_SENSE)
        L.PWR("%s.2" % c)
        L.W("%s.1" % c, (340.36, y), color=C_SENSE)
        L.L((340.36, y), net=L.net("%s.1" % c), angle=0)
    L.T(279.4, 137.16, "47 ohm at U4 isolates each amplifier from the 470 pF at the MCU's ADC pin.")


def mcu(L):
    L.paper = "A3"
    L.BOX(116.84, 30.48, 266.7, 182.88, "STM32G491CCT6 (LQFP-48, 170 MHz Cortex-M4F)", BLUE)
    L.P("U5", 203.2, 127, f=(-17.78, 43.18, "left"))
    colors = {n: C_SPI for n in ("DRV_nCS", "DRV_SCK", "DRV_MISO", "DRV_MOSI", "SPI3_SCK", "SPI3_MISO", "SPI3_MOSI",
                                 "ENC_nCS", "AUX_nCS")}
    colors.update({n: C_PWM for n in ("INHA", "INHB", "INHC", "INLA", "INLB", "INLC")})
    colors.update({n: C_CAN for n in ("CAN_RX", "CAN_TX", "CAN_TERM_EN")})
    colors.update({n: C_SENSE for n in ("SOA", "SOB", "SOC", "VBUS_SENSE", "TEMP_FET", "TEMP_MOTOR")})
    L.pin_labels("U5", stub=2.54, colors=colors)
    # VDD / VBAT pins joined above the package, decoupling bank on a +3V3 rail
    for n in ("1", "24", "36", "48"):
        L.W("U5." + n, (L.at("U5." + n)[0], 81.28))
    L.W((198.12, 81.28), (205.74, 81.28))
    rail = 71.12
    L.W((198.12, 81.28), (198.12, rail), (121.92, rail))
    L.PWR((121.92, rail), net="+3V3")
    L.bank(["C60", "C61", "C62", "C63", "C64"], 127, rail + 2.54, pitch=15.24)
    L.PWR("C60.2")
    L.T(121.92, 60.96, "C60-C62: one 100 nF per VDD pin, C63 at VBAT, C64 4.7 uF bulk.")
    # VDDA
    L.W("U5.21", (208.28, 81.28), (223.52, 81.28))
    L.PWR((213.36, 81.28), net="+3V3A")
    L.bank(["C65", "C66"], 223.52, 83.82, pitch=15.24)
    L.PWR("C65.2")
    L.T(213.36, 66.04, "C65 VDDA, C66 VREF+ (+3V3A from FB1).")
    L.PWR("U5.20", stub=2.54)
    L.W("U5.23", "U5.19")

    # ---------------------------------------------------------------- clock
    L.BOX(12.7, 30.48, 109.22, 81.28, "8 MHz HSE crystal (FDCAN bit timing)", YELLOW)
    y = 55.88
    L.P("Y1", 63.5, y, f=(-2.54, -6.35, "left"))
    L.P("C68", 50.8, y + 2.54)
    L.P("C69", 76.2, y + 2.54)
    L.W("Y1.1", "C68.1")
    L.PWR("C68.2")
    L.PWR("C69.2")
    tap(L, (50.8, y), -5.08, 0, "HSE_IN")
    L.P("R63", 91.44, y, 270, f="above")
    L.W("Y1.3", "R63.2")
    L.L((83.82, y), net="HSE_OUT_X", angle=90)
    L.T(17.78, 72.39, "ECX-32: CL 10 pF, ESR 400 ohm max; gm_crit 0.91 mA/V < 1.5 mA/V (DS13122).")
    L.T(17.78, 76.2, "R63 0 ohm: footprint for a drive-level resistor (AN2867 sec. 3.5).")

    # ---------------------------------------------------------------- debug, reset, boot
    L.BOX(12.7, 88.9, 109.22, 147.32, "SWD (Tag-Connect TC2030-NL), reset, boot", PURPLE)
    L.P("J6", 33.02, 116.84, f=(-7.62, -1.27, "right"))
    L.pin_labels("J6", stub=0, skip=("3",))
    L.W("J6.3", (55.88, 111.76))
    L.P("C67", 55.88, 114.3)
    L.PWR("C67.2")
    tap(L, (55.88, 111.76), 5.08, 0, "NRST")
    L.P("R60", 91.44, 119.38)
    L.end("R60.1", -1)
    L.T(17.78, 140.97, "BOOT0 low: boot from flash.")

    # ---------------------------------------------------------------- LEDs
    L.BOX(12.7, 154.94, 109.22, 210.82, "Status LEDs (active low: PC13 / PC14 sink)", GREEN)
    for x, d, r in ((33.02, "D60", "R61"), (78.74, "D61", "R62")):
        L.P(d, x, 172.72, 90, f=(5.08, -0.635, "left"))
        L.P(r, x, 185.42, 180)
        L.W("%s.1" % d, "%s.2" % r)
        L.end("%s.1" % r, -1)
        tap(L, (x, 179.07), -5.08, 0, L.net("%s.1" % d))
    L.T(17.78, 201.93, "PC13-PC15 may sink at most 3 mA and must not source (DS13122): about 0.65 mA and 1.0 mA here.")


def comms_sensors(L):
    L.paper = "A3"
    # ---------------------------------------------------------------- CAN
    L.BOX(12.7, 30.48, 185.42, 116.84, "CAN-FD transceiver (TCAN1044AEV), ESD clamp, switchable 120 ohm termination",
          BLUE)
    L.P("U6", 76.2, 63.5, f=(-3.81, -11.43, "right"))
    L.L("U6.1", color=C_CAN)
    L.L("U6.4", color=C_CAN)
    L.W("U6.3", (76.2, 45.72), (96.52, 45.72))
    L.PWR((76.2, 45.72), net="+5V")
    L.P("C70", 96.52, 48.26)
    L.PWR("C70.2")
    L.W("U6.5", (50.8, 66.04))
    L.PWR((50.8, 66.04), net="+3V3")
    L.P("C71", 50.8, 76.2)
    L.W((50.8, 66.04), "C71.1")
    L.PWR("C71.2")
    L.PWR("U6.8", stub=2.54)
    L.W("U6.7", (172.72, 60.96), color=C_CAN)
    L.W("U6.6", (172.72, 66.04), color=C_CAN)
    L.L((172.72, 60.96), net="CANH", angle=0)
    L.L((172.72, 66.04), net="CANL", angle=0)
    L.P("D70", 114.3, 78.74, f=(-10.16, 1.27, "right"))
    L.W("D70.1", (105.41, 60.96), color=C_CAN)
    L.W("D70.2", (123.19, 66.04), color=C_CAN)
    L.P("K1", 147.32, 93.98, f=(-6.35, -7.62, "left"))
    L.W("K1.4", (154.94, 60.96), color=C_CAN)
    L.P("R71", 165.1, 91.44, 180)
    L.W("R71.2", (165.1, 66.04), color=C_CAN)
    L.W("R71.1", (165.1, 96.52), "K1.3")
    tap(L, (165.1, 96.52), 5.08, 0, "TERM_MID")
    L.P("R70", 127, 91.44, 90, f="above")
    L.L("R70.1", color=C_CAN)
    L.W("R70.2", "K1.1")
    L.L((134.62, 91.44), net="TERM_LED", angle=90)
    L.PWR("K1.2", stub=2.54)
    L.T(17.78, 109.22, "Termination: K1 G3VM-101UR MOSFET relay (100 V, <= 14 ohm) + R71 107 ohm = 105.9-128.7 ohm, "
                      "switched by CAN_TERM_EN.")

    # ---------------------------------------------------------------- encoder
    d = 22.86
    L.BOX(12.7, 121.92, 120.65, 160.02 + d, "On-axis magnetic encoder AS5147P (SPI3)", PURPLE)
    L.P("U7", 76.2, 132.08 + d)
    for n in ("1", "2", "3", "4"):
        L.L("U7." + n, color=C_SPI)
    L.W("U7.11", (76.2, 114.3 + d), (99.06, 114.3 + d))
    L.PWR((76.2, 114.3 + d), net="+3V3")
    L.bank(["C72", "C73"], 99.06, 116.84 + d, pitch=12.7)
    L.PWR("C72.2")
    L.P("R81", 48.26, 137.16 + d, 90, f="below")
    L.PWR("R81.1", stub=2.54)
    L.W("R81.2", "U7.12")
    L.L((55.88, 137.16 + d), net="ENC_V3", angle=270)
    L.PWR("U7.5", stub=2.54)
    L.T(17.78, 154.94 + d, "3.3 V mode: VDD3V3 tied to VDD through R81 (0 ohm).")

    # ---------------------------------------------------------------- AUX 5 V switch
    L.BOX(125.73, 121.92, 205.74, 160.02 + d, "AUX 5 V current limit (TPS2552, 232-306 mA)", ORANGE)
    L.P("U9", 165.1, 134.62 + d, f=(-7.62, -8.89, "left"))
    L.W("U9.1", (129.54, 132.08 + d))
    L.PWR((129.54, 132.08 + d), net="+5V")
    L.P("C79", 134.62, 134.62 + d)
    L.PWR("C79.2")
    L.W("U9.3", (144.78, 134.62 + d), (144.78, 137.16 + d), "U9.2")
    L.PWR((144.78, 137.16 + d), net="GND")
    L.W("U9.5", (149.86, 139.7 + d), (149.86, 142.24 + d))
    L.P("R85", 149.86, 144.78 + d, f="left")
    L.PWR("R85.2")
    L.L((152.4, 139.7 + d), net="ILIM_AUX", angle=270)
    L.W("U9.6", (195.58, 132.08 + d))
    L.P("C80", 185.42, 134.62 + d)
    L.PWR("C80.2")
    L.PWR((195.58, 132.08 + d), net="+5V_AUX")
    L.T(130.81, 154.94 + d, "A shorted encoder cable cannot pull +5V down.")

    # ---------------------------------------------------------------- AUX1 connector and series resistors
    L.BOX(193.04, 30.48, 401.32, 116.84, "AUX1: SPI encoder port (Molex PicoBlade 6-pin, MD80 pinout)", YELLOW)
    for k, r in enumerate(("R72", "R73", "R74", "R75")):
        L.P(r, 228.6, 53.34 + 12.7 * k, 90, f="above")
        L.L("%s.1" % r, color=C_SPI)
        L.L("%s.2" % r, color=C_SPI)
    L.P("J3", 332.74, 66.04, f=(5.08, -1.27, "left"))
    for n in ("3", "4", "5", "6"):
        L.L("J3." + n, color=C_SPI)
    L.PWR("J3.1", stub=2.54)
    L.PWR("J3.2", stub=25.4)
    L.T(198.12, 106.68, "470 ohm series resistors: a +5V short at the connector puts <= 3.5 mA into the encoder's input "
                        "clamp, <= 58 mW in the resistor.")
    for r, x in (("R87", 261.62), ("R88", 276.86)):
        L.P(r, x, 66.04)
        L.L("%s.1" % r, color=C_SPI)
        L.PWR("%s.2" % r)
    L.T(254, 78.74, "Hold SCK and MOSI low until SPI3 runs.")

    # ---------------------------------------------------------------- RS-422
    L.BOX(210.82, 106.68 + d, 401.32, 200.66 + d, "AUX2: RS-422 encoder port (MAX3490, AksIM-2 / Orbis)", GREEN)
    L.P("U8", 254, 139.7 + d, f=(-2.54, -16.51, "right"))
    L.L("U8.2", color=C_CAN)
    L.L("U8.3", color=C_CAN)
    L.W("U8.1", (254, 119.38 + d), (264.16, 119.38 + d))
    L.PWR((254, 119.38 + d), net="+3V3")
    L.P("C74", 264.16, 121.92 + d)
    L.PWR("C74.2")
    L.W("U8.8", (302.26, 132.08 + d))
    L.W("U8.7", (302.26, 137.16 + d))
    L.L((302.26, 132.08 + d), net="RS422_A", angle=0)
    L.L((302.26, 137.16 + d), net="RS422_B", angle=0)
    L.L("U8.6")
    L.L("U8.5")
    L.P("R76", 274.32, 134.62 + d)
    L.P("R83", 284.48, 127 + d, 180)
    L.W("R83.1", (284.48, 132.08 + d))
    L.PWR("R83.2")
    L.P("R84", 292.1, 139.7 + d)
    L.PWR("R84.2")
    L.P("J4", 368.3, 144.78 + d, f=(5.08, -1.27, "left"))
    for n in ("3", "4", "5", "6", "7", "8"):
        L.L("J4." + n)
    L.PWR("J4.1", stub=2.54)
    L.PWR("J4.2", stub=27.94)
    for k, r in enumerate(("R77", "R78")):
        L.P(r, 241.3, 185.42 + d + 10.16 * k, 90, f="above")
        L.L("%s.1" % r)
        L.L("%s.2" % r)
    L.T(215.9, 168.91 + d, "R76 120 ohm RX termination; R83 / R84 680 ohm fail-safe bias (idle 0.258 V).")
    L.T(215.9, 172.72 + d, "AUX GPIO through 470 ohm: <= 11 mA per pin into a short.")
    L.P("R86", 320.04, 180.34 + d)
    L.PWR("R86.1")
    L.L("R86.2")
    L.T(327.66, 180.34 + d, "R86 holds the driver input high (idle) until USART3 runs.")

    # ---------------------------------------------------------------- motor thermistor
    L.BOX(12.7, 165.1 + d, 120.65, 215.9 + d, "Motor thermistor input (MAB motor NTC, ADC PB1)", RED)
    y = 193.04 + d
    L.P("J5", 101.6, y, f=(-2.54, -5.08, "left"))
    L.W("J5.1", (83.82, y))
    L.PWR("J5.2", stub=2.54)
    L.P("R79", 83.82, y - 5.08)
    L.PWR("R79.1")
    L.W("R79.2", (83.82, y))
    L.P("R80", 73.66, y, 270, f="above")
    L.W("R80.1", (83.82, y))
    L.P("C75", 63.5, y + 2.54)
    L.W("R80.2", "C75.1")
    L.PWR("C75.2")
    tap(L, (63.5, y), -5.08, 0, "TEMP_MOTOR", color=C_SENSE)
    L.L((88.9, y), net="TEMP_MOTOR_C", angle=270)

    L.BOX(125.73, 165.1 + d, 205.74, 215.9 + d, "Mechanical", GREY)
    L.P("MECH1", 165.1, 190.5 + d, f=(-7.62, 5.08, "left"))


LAYOUTS = {
    "power_input": power_input,
    "regulators": regulators,
    "power_stage": power_stage,
    "gate_driver": gate_driver,
    "mcu": mcu,
    "comms_sensors": comms_sensors,
}
