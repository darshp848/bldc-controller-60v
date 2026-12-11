"""Physical stack-up written into the saved board file, so a fab builds the copper the design assumes.

6 layers, 1.6 mm, 2 oz (70 um) finished copper on every layer. JLCPCB offers 1 or 2 oz outer and 0.5, 1 or 2 oz
inner copper on multilayer boards, one weight for all inner layers (jlcpcb.com/capabilities/pcb-capabilities and
the 6-layer order options, read 11 Dec 2026), so In4's 2 oz (VBUS plane and phase copper) makes In1-In3 2 oz too
(open item O5, block 01 sec. "Phase and bus copper"). The dielectric split keeps 0.2 mm between F.Cu and In1 (the
ringing study) and thins the middle prepreg so the board stays 1.60 mm; the fab's own stack-up may replace it, the
copper weights are the requirement. KiCad 10's Python API does not expose the stack-up, so the (stackup ...) block
is written into the (setup ...) section of the saved file.
  <KiCad python or python> tools/stackup.py <board.kicad_pcb>
"""
import re
import sys

COPPER_MM = [("F.Cu", 0.070), ("In1.Cu", 0.070), ("In2.Cu", 0.070), ("In3.Cu", 0.070), ("In4.Cu", 0.070),
             ("B.Cu", 0.070)]
DIELECTRIC = [("prepreg", 0.20), ("core", 0.20), ("prepreg", 0.36), ("core", 0.20), ("prepreg", 0.20)]


def block(indent="\t\t"):
    i2 = indent + "\t"
    rows = [f'{i2}(layer "F.SilkS" (type "Top Silk Screen"))', f'{i2}(layer "F.Paste" (type "Top Solder Paste"))',
            f'{i2}(layer "F.Mask" (type "Top Solder Mask") (thickness 0.01))']
    for n, (cu, t) in enumerate(COPPER_MM):
        rows.append(f'{i2}(layer "{cu}" (type "copper") (thickness {t}))')
        if n < len(DIELECTRIC):
            kind, d = DIELECTRIC[n]
            rows.append(f'{i2}(layer "dielectric {n + 1}" (type "{kind}") (thickness {d}) (material "FR4") '
                        f'(epsilon_r 4.5) (loss_tangent 0.02))')
    rows += [f'{i2}(layer "B.Mask" (type "Bottom Solder Mask") (thickness 0.01))',
             f'{i2}(layer "B.Paste" (type "Bottom Solder Paste"))', f'{i2}(layer "B.SilkS" (type "Bottom Silk Screen"))',
             f'{i2}(copper_finish "ENIG")', f'{i2}(dielectric_constraints no)']
    return f"{indent}(stackup\n" + "\n".join(rows) + f"\n{indent})\n"


def total_mm():
    return round(sum(t for _, t in COPPER_MM) + sum(d for _, d in DIELECTRIC) + 0.02, 3)


def write(path):
    s = open(path, encoding="utf-8").read()
    s = re.sub(r"\t\t\(stackup\n.*?\n\t\t\)\n", "", s, count=1, flags=re.S)     # replace an earlier block
    s = s.replace("\t(setup\n", "\t(setup\n" + block(), 1)
    s = re.sub(r"(\t\(general\n\t\t\(thickness )[0-9.]+\)", rf"\g<1>{total_mm()})", s, count=1)
    open(path, "w", encoding="utf-8", newline="\n").write(s)


if __name__ == "__main__":
    write(sys.argv[1])
    print(f"stack-up written, {total_mm()} mm")
