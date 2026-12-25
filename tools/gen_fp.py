"""Write the project footprint library (hardware/lib/better_md80.pretty).

All MD80-specific geometry comes from mech/md80_v3_mech.json, which
tools/analyze_step.py extracted from MAB's MD80_V3.0_simplified.step.
STEP coordinates are y-up; KiCad footprints are y-down, hence the sign flips.
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "hardware", "lib", "better_md80.pretty")
MECH = json.load(open(os.path.join(HERE, "..", "mech", "md80_v3_mech.json")))


def holes(r_min, r_max):
    return [(w[0]["center"][0], w[0]["center"][1], w[0]["r"]) for w in MECH["wires"][1:]
            if len(w) == 1 and r_min <= w[0]["r"] <= r_max]


# Board-edge screw notches (half holes) of the MD80 v3.0 outline
NOTCHES = [(26.56, -7.12), (-7.12, 26.57), (-19.45, -19.45)]
PEG_ODD = (-26.3, -7.0)  # non-circular Micro-Fit peg cut-out, modelled as a 3.0 mm hole


def txt(ref_y, val_y, name, layer="F"):
    return ('\t(property "Reference" "REF**" (at 0 %.3f 0) (layer "%s.SilkS")\n'
            '\t\t(effects (font (size 1 1) (thickness 0.15))))\n'
            '\t(property "Value" "%s" (at 0 %.3f 0) (layer "%s.Fab")\n'
            '\t\t(effects (font (size 1 1) (thickness 0.15))))\n') % (ref_y, layer, name, val_y, layer)


def circle(x, y, r, layer, w=0.05):
    return '\t(fp_circle (center %.3f %.3f) (end %.3f %.3f) (stroke (width %.3f) (type solid)) (fill no) (layer "%s"))\n' % (
        x, y, x + r, y, w, layer)


def rect(x1, y1, x2, y2, layer, w=0.05):
    return '\t(fp_rect (start %.3f %.3f) (end %.3f %.3f) (stroke (width %.3f) (type solid)) (fill no) (layer "%s"))\n' % (
        x1, y1, x2, y2, w, layer)


def tht(num, x, y, size, drill):
    return '\t(pad "%s" thru_hole circle (at %.3f %.3f) (size %.3f %.3f) (drill %.3f) (layers "*.Cu" "*.Mask"))\n' % (
        num, x, y, size, size, drill)


def npth(x, y, d):
    return '\t(pad "" np_thru_hole circle (at %.3f %.3f) (size %.3f %.3f) (drill %.3f) (layers "*.Cu" "*.Mask"))\n' % (
        x, y, d, d, d)


def write(name, descr, body, attr="through_hole"):
    s = ('(footprint "%s"\n\t(version 20241229)\n\t(generator "better_md80_gen")\n\t(generator_version "9.0")\n'
         '\t(layer "F.Cu")\n\t(descr "%s")\n\t(attr %s)\n') % (name, descr, attr)
    s += body + "\t(embedded_fonts no)\n)\n"
    with open(os.path.join(OUT, name + ".kicad_mod"), "w", newline="\n") as f:
        f.write(s)


def main():
    os.makedirs(OUT, exist_ok=True)

    # Micro-Fit 3.0 2x3 right-angle, pads only (pegs live in MD80_V3_Mechanical).
    b = txt(-6.2, 6.2, "MD80_MicroFit_2x03_RA")
    for i, dy in enumerate((-3, 0, 3)):
        b += tht(str(i + 1), 0, dy, 1.9, 1.07)
        b += tht(str(i + 4), 3, dy, 1.9, 1.07)
    b += npth(-4.32, 0, 3.0)  # housing peg; MD80 STEP has it at x = -26.3 for both connectors
    b += rect(-7.3, -5.2, 4.3, 5.2, "F.CrtYd") + rect(-7.0, -4.95, 1.8, 4.95, "F.Fab", 0.1)
    b += rect(-1.2, -4.3, 4.2, 4.3, "B.CrtYd")
    write("MD80_MicroFit_2x03_RA",
          "Molex Micro-Fit 3.0 43045-06xx 2x3 R/A with 3.0 mm peg, MD80 v3.0 geometry; pad 1-3 edge row, origin pad 2", b)

    b = txt(-2.6, 2.6, "MD80_Phase_Pad") + tht("1", 0, 0, 3.0, 1.9)
    b += circle(0, 0, 1.75, "F.CrtYd") + circle(0, 0, 1.75, "B.CrtYd")
    write("MD80_Phase_Pad", "Motor phase wire solder hole, 1.9 mm drill as on MD80 v3.0", b)

    b = txt(-1.8, 3.6, "MD80_NTC_Pads") + tht("1", 0, 0, 1.3, 0.8) + tht("2", 0, 1.7, 1.3, 0.8)
    b += rect(-0.9, -0.9, 0.9, 2.6, "F.CrtYd") + rect(-0.9, -0.9, 0.9, 2.6, "B.CrtYd")
    write("MD80_NTC_Pads", "Motor thermistor solder pads, 1.7 mm pitch, MD80 v3.0 position", b)

    # Bourns CSS2H-2512 (2-terminal metal strip, 6.35 x 3.05 mm) with Kelvin taps, from the datasheet's Recommended
    # Pad Layout: solder pads 1.80 (along the current) x 3.40, 3.40 apart; the sense traces leave each pad's inner
    # edge (no current flows there) and run out through the gap. Local x is the current axis. Pads 1 / 4 are the
    # solder pads; 2 (on pad 1) and 3 (on pad 4) are copper-only taps on the inner edges, both on the +y side,
    # joined to their solder pad by net ties so the Kelvin nets stay separate in the schematic.
    b = txt(-2.6, 2.6, "Bourns_CSS2H-2512_Kelvin")
    b += '\t(net_tie_pad_groups "1, 2" "3, 4")\n'
    for num, x in (("1", -2.6), ("4", 2.6)):
        b += ('\t(pad "%s" smd roundrect (at %.3f 0) (size 1.8 3.4) (layers "F.Cu" "F.Paste" "F.Mask") '
              '(roundrect_rratio 0.05))\n') % (num, x)
    for num, x in (("2", -1.55), ("3", 1.55)):
        b += '\t(pad "%s" smd rect (at %.3f 1.1) (size 0.5 0.5) (layers "F.Cu"))\n' % (num, x)
    b += rect(-3.75, -1.95, 3.75, 1.95, "F.CrtYd") + rect(-3.175, -1.525, 3.175, 1.525, "F.Fab", 0.1)
    b += ('\t(fp_text user "${REFERENCE}" (at 0 0 0) (layer "F.Fab")\n'
          '\t\t(effects (font (size 0.8 0.8) (thickness 0.12))))\n')
    b += ('\t(model "${KICAD10_3DMODEL_DIR}/Resistor_SMD.3dshapes/R_2512_6332Metric.step"\n'
          '\t\t(offset (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))\n')
    write("R_Shunt_Bourns_CSS2H-2512_Kelvin", "Bourns CSS2H-2512 current sense resistor, Bourns recommended pad "
          "layout (1.80 x 3.40 pads, 3.40 gap) with Kelvin taps on the inner pad edges; pads 1 / 4 current, "
          "2 / 3 sense (net-tied)", b, attr="smd")

    # Omron G3VM-61UR/81UR/101UR VSON-4 (datasheet K269, "Actual Mounting Pad Dimensions (Recommended Value, Top
    # View)"): four 1.0 x 0.55 mm pads, 0.75 mm gap between the columns, 0.25 mm between the rows, so centres at
    # x +/-0.875 and y +/-0.4. Body 2.45 x 1.45 x 1.3 mm. Top view: pin 1 top-left (pin 1 mark), 2 below it, 3
    # bottom-right, 4 top-right; 1 LED anode, 2 cathode, 3 / 4 MOSFET output.
    b = txt(-1.75, 1.75, "Omron_VSON-4_2.45x1.45mm")
    for num, x, y in (("1", -0.875, -0.4), ("2", -0.875, 0.4), ("3", 0.875, 0.4), ("4", 0.875, -0.4)):
        b += ('\t(pad "%s" smd roundrect (at %.3f %.3f) (size 1.0 0.55) (layers "F.Cu" "F.Paste" "F.Mask") '
              '(roundrect_rratio 0.1))\n') % (num, x, y)
    b += rect(-1.225, -0.725, 1.225, 0.725, "F.Fab", 0.1)
    b += rect(-1.65, -0.95, 1.65, 0.95, "F.CrtYd")
    b += '\t(fp_line (start -1.225 -0.425) (end -0.925 -0.725) (stroke (width 0.1) (type solid)) (layer "F.Fab"))\n'
    b += circle(-1.55, -0.95, 0.06, "F.SilkS", 0.12)                     # pin 1 dot outside the pad corner
    b += ('\t(fp_text user "${REFERENCE}" (at 0 0 0) (layer "F.Fab")\n'
          '\t\t(effects (font (size 0.4 0.4) (thickness 0.06))))\n')
    write("Omron_VSON-4_2.45x1.45mm", "Omron G3VM-61UR/81UR/101UR MOS FET relay, VSON 4-pin 2.45 x 1.45 mm, "
          "Omron recommended pads (datasheet K269); no 3D model", b, attr="smd")

    # Infineon PG-TSON-8 (ISC022N10NM6, Q1-Q6; 22 Dec 2026). That datasheet (rev 2.1 p.10, Z8B00187559) gives the outline
    # only; ISC007N06NM6 rev 2.2 has the same outline, dimension for dimension (p.11), and the land pattern (p.12). The
    # stock TDSON-8-1 footprint used before has three 0.5 mm source fingers further out, under 44 % of the source bar.
    # Source side from the drawing: opening 3.08 x 1.0 mm at x -3.25 to -2.25, y -2.175 to +0.905: a continuous bar
    # 0.55 mm deep on the inner side, its outer 0.45 mm split into three 0.54 mm fingers by mask over copper (detail B); gate 0.54 x 1.0 mm at y 1.905; stencil apertures F, G,
    # H. Pins 1-3 keep one pad each (the fingers); the bar that joins them is a second pad "2" with the copper under the
    # mask notches as a third, all on the source net. Drain side: pad, mask, stencil and origin of TDSON-8-1 as before
    # (drain copper from x -1.225, so 1.025 mm to the source pad; Infineon draws 1.10).
    b = txt(-3.5, 3.5, "Infineon_PG-TSON-8")

    def smd(num, x, y, w, h, layers, shape="rect", extra=""):
        return '\t(pad "%s" smd %s (at %.4f %.4f) (size %.4f %.4f) (layers %s)%s)\n' % (
            num, shape, x, y, w, h, " ".join('"%s"' % v for v in layers), extra)
    rr = ' (roundrect_rratio 0.25)'
    for num, y in (("1", -1.905), ("2", -0.635), ("3", 0.635), ("4", 1.905)):
        b += smd(num, -2.75, y, 1.0, 0.54, ("F.Cu", "F.Mask"))
    b += smd("2", -2.525, -0.635, 0.55, 3.08, ("F.Cu", "F.Mask"))
    b += smd("2", -2.75, -0.635, 1.0, 3.08, ("F.Cu",))
    for y in (-1.905, -0.635, 0.635):
        b += smd("", -2.75, y, 0.9, 0.44, ("F.Paste",))           # F
    for y in (-1.27, 0.0):
        b += smd("", -2.525, y, 0.45, 0.43, ("F.Paste",))         # G
    b += smd("", -2.81, 1.905, 0.78, 0.44, ("F.Paste",))          # H
    b += smd("5", 1.05, 0, 4.55, 4.41, ("F.Cu",))
    b += smd("", 0.65, 0, 3.75, 4.41, ("F.Mask",))
    for y in (-1.905, -0.635, 0.635, 1.905):
        b += smd("", 2.925, y, 0.8, 0.6, ("F.Mask",))
        b += smd("", 2.905, y, 0.75, 0.5, ("F.Paste",), "roundrect", rr)
    for x in (-0.2, 1.5):
        for y in (-0.85, 0.85):
            b += smd("", x, y, 1.5, 1.5, ("F.Paste",), "roundrect", rr)
    for x1, x2, y in ((-2.62, 3.06, -2.685), (-3.06, 3.06, 2.685)):
        b += ('\t(fp_line (start %.3f %.3f) (end %.3f %.3f) (stroke (width 0.12) (type solid)) (layer "F.SilkS"))\n'
              % (x1, y, x2, y))
    b += ('\t(fp_poly (pts (xy -3.1316 -2.4203) (xy -3.3716 -2.7503) (xy -2.8916 -2.7503)) (stroke (width 0.12) '
          '(type solid)) (fill yes) (layer "F.SilkS"))\n')
    b += rect(-3.58, -2.83, 3.58, 2.83, "F.CrtYd")
    b += rect(-3.0, -2.5, 3.0, 2.5, "F.Fab", 0.1)
    b += '\t(fp_line (start -3.0 -1.5) (end -2.0 -2.5) (stroke (width 0.1) (type solid)) (layer "F.Fab"))\n'
    b += ('\t(fp_text user "${REFERENCE}" (at 0 0 0) (layer "F.Fab")\n'
          '\t\t(effects (font (size 1 1) (thickness 0.15))))\n')
    b += ('\t(model "${KICAD10_3DMODEL_DIR}/Package_TO_SOT_SMD.3dshapes/TDSON-8-1.step"\n'
          '\t\t(offset (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))\n')
    write("Infineon_PG-TSON-8", "Infineon PG-TSON-8, 5.0 x 6.0 mm (ISC022N10NM6): source and gate lands and stencil from "
          "ISC007N06NM6 rev 2.2 p.12 (same package outline), drain side as KiCad TDSON-8-1", b, attr="smd")

    # (The first L1 pick's footprint, Eaton SDCHA1V8040, was removed with the part, D12; block 05 keeps the record.)

    # Panasonic ETQP4M***KVC (PCC-M1040M-LP, L1 from D12), datasheet AGL0000C63 p.11 "Recommended land pattern":
    # outer 12.065, gap 5.187, pad height 3.251 mm (the 1R0 value has its own, larger pattern), so each pad is
    # (12.065 - 5.187) / 2 = 3.439 mm long, centred at +/-(5.187 + 3.439) / 2 = +/-4.313 mm. The shaded area,
    # 11.7 x 11.0 mm, is "don't wire"; p.15 asks for no pattern or via under the body (MC series). That is a keep-out
    # rule area on F.Cu for tracks, vias, other parts' pads and pours, notched around this part's own pads (they reach
    # 0.18 mm past the shaded area at each end, where the tracks land). Body 10.7 +/-0.4 (pad axis) x 10.0 +/-0.4 x
    # 4.0 max mm (p.10). Courtyard: pads + 0.25 in x, the 11.0 mm keep-out in y (body max 10.4 + 0.25 is smaller).
    pl, pc, ph = (12.065 - 5.187) / 2, (5.187 + (12.065 - 5.187) / 2) / 2, 3.251
    xi, xo, yh = pc - pl / 2, pc + pl / 2, ph / 2
    b = txt(-6.3, 6.3, "L_Panasonic_PCC-M1040M-LP_ETQP4M")
    for num, x in (("1", -pc), ("2", pc)):
        b += '\t(pad "%s" smd rect (at %.4f 0) (size %.4f %.4f) (layers "F.Cu" "F.Paste" "F.Mask"))\n' % (num, x, pl, ph)
    b += rect(-5.35, -5.0, 5.35, 5.0, "F.Fab", 0.1)
    b += rect(-xo - 0.25, -5.5, xo + 0.25, 5.5, "F.CrtYd")
    for y in (-5.3, 5.3):
        b += ('\t(fp_line (start -5.0 %.2f) (end 5.0 %.2f) (stroke (width 0.12) (type solid)) '
              '(layer "F.SilkS"))\n') % (y, y)
    b += ('\t(fp_text user "${REFERENCE}" (at 0 0 0) (layer "F.Fab")\n'
          '\t\t(effects (font (size 1 1) (thickness 0.15))))\n')
    ko = [(-5.85, -5.5), (5.85, -5.5), (5.85, -yh), (xi, -yh), (xi, yh), (5.85, yh), (5.85, 5.5), (-5.85, 5.5),
          (-5.85, yh), (-xi, yh), (-xi, -yh), (-5.85, -yh)]
    b += ('\t(zone (layers "F.Cu") (name "L_UNDER_BODY") (hatch edge 0.5) (connect_pads (clearance 0)) '
          '(min_thickness 0.25)\n\t\t(keepout (tracks not_allowed) (vias not_allowed) (pads not_allowed) '
          '(copperpour not_allowed) (footprints allowed))\n\t\t(placement (enabled no) (sheetname ""))\n'
          '\t\t(fill (thermal_gap 0.5) (thermal_bridge_width 0.5) (island_removal_mode 0))\n'
          '\t\t(polygon (pts %s)))\n') % " ".join("(xy %.4f %.4f)" % p for p in ko)
    b += ('\t(model "${KICAD10_3DMODEL_DIR}/Inductor_SMD.3dshapes/L_Panasonic_PCC-M1040ML.step"\n'
          '\t\t(offset (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))\n')
    write("L_Panasonic_PCC-M1040M-LP_ETQP4M", "Panasonic ETQP4M***KVC (PCC-M1040M-LP) power inductor, 10.7 x 10.0 x "
          "4.0 mm max, Panasonic recommended land pattern (AGL0000C63 p.11: 12.065 / 5.187 / 3.251 mm) with the "
          "11.7 x 11.0 mm no-wiring area under the body as an F.Cu keep-out (p.11, p.15)", b, attr="smd")

    b = txt(0, 2.0, "MD80_V3_Mechanical")
    for (x, y, r) in holes(1.55, 1.65):
        b += npth(x, -y, 2 * r)
        b += circle(x, -y, 2.4, "F.CrtYd") + circle(x, -y, 2.4, "B.CrtYd")  # 4.8 mm standoff
        b += circle(x, -y, 2.4, "F.SilkS", 0.15)
    for (x, y) in NOTCHES:
        b += circle(x, -y, 2.25, "F.CrtYd") + circle(x, -y, 2.25, "B.CrtYd")  # DIN912 M2.5 head
    write("MD80_V3_Mechanical",
          "MD80 v3.0 mounting: 4x 3.2 mm holes for M2.5 DIN912 and screw keep-outs; origin = rotor axis",
          b, attr="board_only exclude_from_pos_files exclude_from_bom")
    print("footprints written to", os.path.normpath(OUT))


if __name__ == "__main__":
    main()
