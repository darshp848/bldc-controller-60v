"""Block 01, power stage: FET voltage class, losses, junction temperature, thermal requirement, copper, snubbers,
gate resistors.

  python -X utf8 docs/design/calc/b01_power_stage.py

Prints every number in docs/design/tex/01_power_stage.tex and writes
  docs/design/calc/out/01_numbers.tex      LaTeX macros (prefix \\ps), read by the note
  docs/design/tex/fig/01_*.png             plots

Datasheet curves are not read by eye. The tables below marked "traced" were taken from the vector paths of the
Infineon ISC022N10NM6 datasheet PDF (Rev. 2.1, 2023-02-14): every curve is a chain of short line segments, and the
grid lines give the axis calibration. Figure 01_trace.png shows the traced points drawn over the datasheet page.
Tags: DATASHEET, BOARD (tools/design.py line or hardware/better-md80.kicad_pcb at 85cb311), STUDY (sim/out, docs),
ASSUMED, DECISION, PUBLISHED, CALC.
"""
import glob
import json
import math
import os
import re

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
OUT = os.path.join(HERE, "out")
FIG = os.path.join(HERE, "..", "tex", "fig")
os.makedirs(OUT, exist_ok=True)
os.makedirs(FIG, exist_ok=True)
REQ = json.load(open(os.path.join(OUT, "requirements.json")))
RI, RD = REQ["inputs"], REQ["derived"]

MAC = {}


def put(name, value, fmt="%.1f", note=""):
    """Store a macro \\ps<name> and print it."""
    assert re.fullmatch(r"[A-Za-z]+", name), name
    s = fmt % value if not isinstance(value, str) else value
    MAC["ps" + name] = s
    print("%-26s %-14s %s" % ("ps" + name, s, note))
    return value


def put_raw(name, text):
    assert re.fullmatch(r"[A-Za-z]+", name), name
    MAC["ps" + name] = text


def lerp(tab, x, logx=False, logy=False):
    a = np.array(tab, float)
    xs, ys = a[:, 0], a[:, 1]
    o = np.argsort(xs)
    xs, ys = xs[o], ys[o]
    X = np.log10(xs) if logx else xs
    Y = np.log10(ys) if logy else ys
    v = np.interp(np.log10(x) if logx else x, X, Y)
    return 10 ** v if logy else v


# =====================================================================================================================
# 1. Inputs
# =====================================================================================================================
V_NOM, V_MAX = RI["V_bus_nom"]["value"], RI["V_bus_max"]["value"]
I_CONT, I_PK, T_PK = RI["I_cont"]["value"], RI["I_peak"]["value"], RI["t_peak"]["value"]
T_AMB, T_AMB_TEST, TJ_LIM, T_OFF = (RI["T_amb_max"]["value"], RI["T_amb_test"]["value"], RI["Tj_design"]["value"],
                                    RI["T_fet_shutdown"]["value"])
F_PWM = RI["f_pwm"]["value"]
V_MAB_TEST = 42.0          # PUBLISHED: MAB thermal plot '42V' (00_requirements.md R3)
MAB_PTS = [(22.0, 107.0), (26.0, 54.0), (30.0, 37.0)]   # PUBLISHED, read by eye in 00_requirements.md (A, s)

# ---- ISC022N10NM6, Infineon datasheet Rev. 2.1, 2023-02-14 (DATASHEET; page and table in the note)
VBR_MIN = 100.0            # V, Table 4, 25 C, ID 1 mA
RDS_MAX_10 = 2.24e-3       # Table 4, VGS 10 V, ID 50 A, 25 C
RDS_TYP_10 = 1.8e-3
RDS_MAX_8 = 2.7e-3         # Table 4, VGS 8 V, ID 25 A
RDS_TYP_8 = 2.2e-3
RG_INT = (0.7, 1.4, 2.1)   # Table 4, min/typ/max
RTHJC = 0.59               # K/W max, Table 3 (bottom)
RTHJC_TYP = 0.29
QGS = (24e-9, 32e-9)       # typ, max  Table 6 (50 V, 25 A)
QGTH = (15.1e-9, 19e-9)
QGD = (11.9e-9, 18e-9)
QG = (73e-9, 91e-9)
QSW = 21e-9
VPLAT = 4.4
QOSS50 = (135e-9, 169e-9)  # Table 6, 50 V
QRR1000 = (325e-9, 488e-9)  # Table 7, VR 50 V, IF 25 A, 1000 A/us
QRR100 = (70e-9, 105e-9)    # Table 7, 100 A/us
IF_QRR = 25.0
VSD50 = (0.80, 1.0)        # Table 7, IF 50 A, 25 C
CISS50, COSS50, CRSS50 = 5400e-12, 1200e-12, 19e-12   # Table 5, typ
TJ_ABS = 175.0
ID_PULSE = 920.0

# ---- traced curves (see module docstring)
ZTH_JC = [  # Diagram 4, single pulse, (s, K/W)
    (1e-05, 0.01418), (1.585e-05, 0.01968), (2.512e-05, 0.02664), (3.981e-05, 0.03508), (6.31e-05, 0.04522),
    (0.0001, 0.0576), (0.00015849, 0.07286), (0.00025119, 0.09174), (0.00039811, 0.1148), (0.00063096, 0.141),
    (0.001, 0.1679), (0.00158489, 0.1939), (0.00251189, 0.2226), (0.00398107, 0.2604), (0.00630957, 0.3121),
    (0.01, 0.3778), (0.0158489, 0.4517), (0.0251189, 0.5198), (0.0398107, 0.566), (0.0630957, 0.5856),
    (0.1, 0.5898), (0.158489, 0.5901), (0.251189, 0.5901), (0.398107, 0.5901), (0.630957, 0.5901), (1, 0.5901),
]
K_RDS_T = [  # Diagram 9, RDS(on)(Tj)/RDS(on)(25 C), ID 50 A, VGS 10 V
    (-55, 0.6959), (-45, 0.7273), (-35, 0.7602), (-25, 0.7948), (-15, 0.8313), (-5, 0.87), (5, 0.9111),
    (15, 0.9548), (25, 1.001), (35, 1.051), (45, 1.103), (55, 1.159), (65, 1.22), (75, 1.284), (85, 1.354),
    (95, 1.428), (105, 1.507), (115, 1.592), (125, 1.682), (135, 1.779), (145, 1.883), (155, 1.994),
    (165, 2.112), (175, 2.235),
]
RDS_VGS_25C = [  # Diagram 8, typ, ID 50 A, Tj 25 C (V, mOhm)
    (5.5, 5.139), (5.75, 4.364), (6, 3.834), (6.25, 3.449), (6.5, 3.156), (6.75, 2.925), (7, 2.738),
    (7.25, 2.584), (7.5, 2.457), (7.75, 2.348), (8, 2.255), (8.25, 2.174), (8.5, 2.104), (8.75, 2.043),
    (9, 1.989), (9.25, 1.942), (9.5, 1.899), (9.75, 1.863), (10, 1.83),
]
RDS_VGS_175C = [  # Diagram 8, typ, ID 50 A, Tj 175 C
    (6.25, 5.8), (6.5, 5.512), (6.75, 5.278), (7, 5.085), (7.25, 4.926), (7.5, 4.788), (7.75, 4.67), (8, 4.568),
    (8.25, 4.479), (8.5, 4.401), (8.75, 4.332), (9, 4.275), (9.25, 4.22), (9.5, 4.171), (9.75, 4.127),
    (10, 4.088),
]
RDS_ID = {  # Diagram 6, typ, Tj 25 C (A, mOhm)
    10.0: [(0, 1.785), (20, 1.801), (40, 1.82), (60, 1.839), (80, 1.858), (100, 1.878), (120, 1.898),
           (140, 1.919), (160, 1.94), (200, 1.984), (300, 2.101), (400, 2.233)],
    8.0: [(0, 2.175), (20, 2.205), (40, 2.239), (60, 2.276), (80, 2.313), (100, 2.354), (120, 2.395),
          (140, 2.438), (160, 2.483), (200, 2.578), (300, 2.855), (400, 3.214)],
    7.0: [(0, 2.601), (20, 2.649), (40, 2.71), (60, 2.777), (80, 2.847), (100, 2.922), (120, 3.003),
          (140, 3.087), (160, 3.181), (200, 3.385), (300, 4.096), (400, 5.672)],
}
ID_VGS_25C = [  # Diagram 7, typ transfer, Tj 25 C (V, A)
    (3, 0.004432), (3.1, 0.02573), (3.2, 0.09111), (3.3, 0.2434), (3.4, 0.4983), (3.5, 0.8448), (3.6, 1.269),
    (3.7, 1.784), (3.8, 2.418), (3.9, 3.313), (4, 4.71), (4.1, 6.989), (4.2, 10.68), (4.3, 15.7), (4.4, 21.67),
    (4.5, 28.55), (4.6, 36.35), (4.7, 45.04), (4.8, 54.6), (4.9, 65.02), (5, 76.27), (5.1, 88.33), (5.2, 101.2),
    (5.3, 114.8), (5.4, 129.1), (5.5, 144.2), (5.6, 160), (5.7, 176.4), (5.8, 193.4), (5.9, 211.1), (6, 229.4),
]
COSS_PF = [  # Diagram 11 (V, pF)
    (0, 5916), (0.5, 5723), (1, 5536), (2, 5194), (3, 4994), (4, 4802), (5, 4630), (6, 4464), (8, 4153),
    (10, 3868), (12.5, 3544), (15, 3253), (17.5, 2991), (20, 2755), (25, 2351), (30, 2021), (35, 1753),
    (40, 1534), (45, 1355), (50, 1208), (55, 1088), (60, 989.7), (65, 908.9), (70, 842.3), (80, 742.8),
    (90, 675.4), (100, 630.1),
]
CRSS_PF = [  # Diagram 11 (V, pF)
    (0, 630), (0.5, 566.5), (1, 509.4), (2, 417.3), (3, 388.6), (4, 361.8), (5, 337), (6, 313.9), (8, 272.4),
    (10, 236.5), (12.5, 198.4), (15, 166.5), (17.5, 139.9), (20, 117.7), (25, 83.77), (30, 60.09), (35, 43.61),
    (40, 32.11), (45, 24.12), (50, 18.54), (55, 14.66), (60, 11.95), (65, 10.07), (70, 8.749), (80, 7.196),
    (90, 6.443), (100, 6.079),
]
VBR_T = [(-55, 94.42), (-40, 95.47), (-20, 96.87), (0, 98.27), (25, 100.0), (50, 101.8), (100, 105.3),
         (150, 108.8), (175, 110.5)]   # Diagram 15, typ, ID 10 mA
VSD_25C_MAX = [(10, 0.894), (30, 0.959), (40, 0.981), (50, 1.000), (60, 1.017), (80, 1.049), (100, 1.078),
               (150, 1.144), (200, 1.204)]   # Diagram 12, '25 C, max' curve (crossings of the dashed curve)
VSD_175C_TYP = [(10, 0.489), (30, 0.547), (60, 0.594), (80, 0.618), (113, 0.653), (200, 0.729)]

# ---- gate driver and firmware (block 02 owns these; values from docs/firmware.md lines 53, 69-76)
IDRV_P, IDRV_N = 0.100, 0.100          # A, IDRIVEP / IDRIVEN (D37, 24 Dec 2026; was 150 / 300 mA)
IDRV_P_OLD, IDRV_N_OLD = 0.150, 0.300  # A, until D37, for comparison only
IG_TOL = 0.30                          # ASSUMED: SLVSFV1B gives IDRIVE as a typical value only, no minimum or maximum
IG_K = 1.0                             # factor on both gate currents: 1 nominal, 1 - IG_TOL in the slow-gate corner
T_DEAD_DRV, T_DEAD_MCU = 100e-9, 150e-9
VGS_CASES = (10.0, 8.0, 7.5)           # block 02 decides which the driver guarantees

# ---- BOARD: tools/design.py and hardware/better-md80.kicad_pcb (85cb311)
FETS = {"Q1": (140.0, 113.5, "HS A"), "Q2": (140.0, 120.1, "LS A"), "Q3": (150.0, 113.5, "HS B"),
        "Q4": (150.0, 120.1, "LS B"), "Q5": (160.0, 113.5, "HS C"), "Q6": (160.0, 120.1, "LS C")}
TH1 = (144.9, 120.8)                   # B.Cu
A_PAD5 = 20.07e-6                      # m^2, drain tab (pad 5) copper area, all six FETs
PAD5_W, PAD5_H = 4.42e-3, 4.55e-3       # pad 5 bounding box
A_BOARD = 2382.9e-6                    # m^2, board outline
# Stack-up (O5, DECISION 11 Dec 2026 under the fab's offer): 2 oz finished copper on all six layers. JLCPCB offers
# 1 / 2 oz outer and 0.5 / 1 / 2 oz inner on multilayer boards, one inner weight for all inner layers
# (jlcpcb.com/capabilities/pcb-capabilities, "Inner Layer Finished Copper"; 6-layer order options), so In4's 2 oz
# sets In1-In3 to 2 oz. Was In1-In3 35 um (board file) against 2 oz in hardware/fab/README.md. Middle prepreg
# 0.45 -> 0.36 mm keeps the board at 1.60 mm (tools/stackup.py).
T_CU = {"F.Cu": 70e-6, "In1.Cu": 70e-6, "In2.Cu": 70e-6, "In3.Cu": 70e-6, "In4.Cu": 70e-6, "B.Cu": 70e-6}
T_DIEL = [0.2e-3, 0.2e-3, 0.36e-3, 0.2e-3, 0.2e-3]
R_SHUNT = 0.5e-3                       # RS1, RS3 (design.py line 182)
TH1_VIA_DRILL, TH1_VIA_N = 0.4e-3, 4    # GND vias 1.25 mm from TH1
TH1_VIA_DIST = 1.25e-3

# ---- material constants (handbook values, ASSUMED where noted)
K_CU, RHO_C_CU = 390.0, 3.45e6          # W/mK, J/m^3K
K_FR4, RHO_C_FR4 = 0.30, 2.0e6
RHO_CU20, ALPHA_CU = 1.72e-8, 0.00393
CU_FILL = 0.8                           # ASSUMED copper fraction per layer (heat capacity)
CU_CONT = 0.7                           # ASSUMED in-plane continuity factor (pour gaps, plane cuts)
H_AIR = 12.0                            # ASSUMED W/m^2K, still air, convection + radiation, each face
C_PARTS = 2.0                           # ASSUMED J/K, parts on the board (connectors, capacitors, FETs, leads)
A_STAGE = 30e-3 * 18e-3                 # ASSUMED node-1 area: x 135-165 mm, y 109.5-127.5 mm (BOARD outline of FETs)
D_LR = (0.5, 0.9)                       # active-switch conduction fraction at locked rotor (see note)
R_CU_PHASE = 0.25e-3                    # STUDY docs/simulation.md section 6, per phase, 20 C
P_CAPS = 0.1                            # ASSUMED, block 03
P_REG_OLD = 0.5                         # the ASSUMED regulator allocation used until 13 Dec 2026, for the record
# Regulator heat, CALC from the supply blocks' own loss numbers (review findings S2/P5, 13 Dec 2026; was P_REG_OLD).
# Read from their outputs; build.sh runs block 01 before 05 and 06, so rerun block 01 after a change there.
#   U1 LM5017 + L1, block 05 at its worst load (DRV8353 VM maximum, highest switching frequency):
#     \bkPicff + \bkPlff at 48 V, \bkPicsx + \bkPlsx at 60 V (mW, 05_numbers.tex)
#   U2 5 V buck, block 06 at its design load, from TI's efficiency curve (inductor included): \rlPdes (mW)
#   U3 3.3 V LDO, block 06: \rlPUthree = (V5,hi - V3,lo)(I3 + I_gnd) (W)
#   P_reg(V) = P_U1+L1(V) + P_U2 + P_U3. U2 and U3 run from the +16V rail and +5V, so they do not depend on the bus.
#   Between 48 and 60 V P_U1+L1 is interpolated; below 48 V the 48 V value is kept. U1's loss rises with its input
#   voltage (block 05 gives more at 60 V than at 48 V), so the 48 V value overstates it at 42 V.
# All of it is heat on node 2 of the board model (U1, U2, U3 sit outside the power stage).


def _macros(fn):
    with open(os.path.join(OUT, fn), encoding="utf-8") as f:
        return dict(re.findall(r"\\newcommand\{\\([A-Za-z]+)\}\{([^{}]*)\}", f.read()))


_B5, _B6 = _macros("05_numbers.tex"), _macros("06_numbers.tex")
P_U1 = {48.0: (float(_B5["bkPicff"]) + float(_B5["bkPlff"])) * 1e-3,
        60.0: (float(_B5["bkPicsx"]) + float(_B5["bkPlsx"])) * 1e-3}
P_U2 = float(_B6["rlPdes"]) * 1e-3
P_U3 = float(_B6["rlPUthree"])


REG_OLD = False                         # True only to rerun the steady state with P_REG_OLD (section 8)


def p_reg(v):
    """Heat of U1 + L1, U2 and U3 at bus voltage v (W)."""
    if REG_OLD:
        return P_REG_OLD
    w = min(1.0, max(0.0, (v - 48.0) / 12.0))
    return (1 - w) * P_U1[48.0] + w * P_U1[60.0] + P_U2 + P_U3


L_LOOP = (2.0e-9, 3.0e-9)               # STUDY docs/simulation.md, phase B and A estimates

# =====================================================================================================================
# 2. Voltage class
# =====================================================================================================================
print("\n== voltage class")
put("VbrMin", VBR_MIN, "%.0f")
put("VbusMax", V_MAX, "%.0f")
put("VoltRatio", 100 * V_MAX / VBR_MIN, "%.0f", "% of V(BR)DSS")
V_OV = 63.0                                     # firmware overvoltage fault, docs/firmware.md protection table
put("Vov", V_OV, "%.0f")
TVS_VC, TVS_IPP, TVS_VBRMIN, TVS_TC = 96.8, 51.7, 66.7, 0.103   # Littelfuse 5.0SMDJ60A
put("TvsVc", TVS_VC, "%.1f"); put("TvsIpp", TVS_IPP, "%.1f"); put("TvsVbr", TVS_VBRMIN, "%.1f")
put("TvsMargin", VBR_MIN - TVS_VC, "%.1f")
for T, nm in ((-40, "M"), (-20, "Mtw"), (0, "Z"), (85, "Hot")):
    put("VbrAt" + nm, VBR_MIN * lerp(VBR_T, T) / lerp(VBR_T, 25), "%.1f", "V(BR)DSS min scaled by Diagram 15 at %d C" % T)
put("VbrTc", (lerp(VBR_T, 100) - lerp(VBR_T, 0)) / 100 * 1000, "%.0f", "mV/K")

# STUDY: double-pulse peaks from sim/out/double_pulse_revc_*.txt
dp = {}
for fn in sorted(glob.glob(os.path.join(REPO, "sim", "out", "double_pulse_revc_*.txt"))):
    ph, est = re.match(r".*double_pulse_revc_([ABC])_(best|high)\.txt", fn).groups()
    for line in open(fn):
        f = line.split("\t")
        if len(f) == 5 and f[0][0].isdigit():
            dp[(ph, est, f[0])] = (float(f[1]), float(f[2]), float(f[4]))


def dpmax(case, col):
    v = [dp[(ph, e, case)][col] for ph in "ABC" for e in ("best", "high") if (ph, e, case) in dp]
    return max(v)


def dpph(case, col, ph):
    return max(dp[(ph, e, case)][col] for e in ("best", "high") if (ph, e, case) in dp)


rows = []
for case, lab in (("60V_80A_I150", "150/300 mA"), ("60V_80A_I150_vendor", "150/300 mA, vendor model"),
                  ("60V_80A_I150_TT18", "150/300 mA, slow recovery (TT 18 ns)"),
                  ("60V_80A_I150_snub", "150/300 mA, snubbers fitted"),
                  ("60V_80A_I300", "300/600 mA"), ("60V_80A_I300_vendor", "300/600 mA, vendor model"),
                  ("60V_20A_I150", "150/300 mA, 20 A"), ("48V_80A_I300", "300/600 mA, 48 V")):
    lo = [dpph(case, 0, ph) for ph in "ABC"]
    hs = [dpph(case, 1, ph) for ph in "ABC"]
    rows.append("%s & %s & %s & %.0f V \\\\" % (lab, " / ".join("%.0f" % x for x in lo),
                                                " / ".join("%.0f" % x for x in hs),
                                                VBR_MIN - max(lo + hs)))
put_raw("TabDp", "\n".join(rows))
PK150 = put("PkOneFifty", max(dpmax("60V_80A_I150", 0), dpmax("60V_80A_I150", 1)), "%.0f", "model, 150/300")
PK150V = put("PkOneFiftyVendor", dpmax("60V_80A_I150_vendor", 0), "%.0f")
PK150TT = put("PkOneFiftyTT", dpmax("60V_80A_I150_TT18", 1), "%.0f")
PK300 = put("PkThreeHundred", max(dpmax("60V_80A_I300", 0), dpmax("60V_80A_I300", 1)), "%.0f")
put("MarginOneFiftyVendor", VBR_MIN - PK150V, "%.0f")
put("MarginOneFiftyTT", VBR_MIN - PK150TT, "%.0f")
put("PkAtOv", PK150V - V_MAX + V_OV, "%.0f", "vendor peak shifted to the 63 V OV threshold")
put("MarginAtOvCold", VBR_MIN * lerp(VBR_T, -20) / lerp(VBR_T, 25) - (PK150V - V_MAX + V_OV), "%.1f")

# =====================================================================================================================
# 3. RDS(on) model
# =====================================================================================================================
print("\n== RDS(on)")
K_MAXTYP = RDS_MAX_10 / (lerp(RDS_VGS_25C, 10.0) * 1e-3)
put("KmaxTyp", K_MAXTYP, "%.3f")
k175 = lerp(K_RDS_T, 175.0)


def rds_id_ratio(vgs, i):
    """Diagram 6: R(ID)/R(50 A) at VGS; 7.5 V and 9 V interpolated linearly between curves."""
    def r(v):
        return lerp(RDS_ID[v], i) / lerp(RDS_ID[v], 50.0)
    if vgs >= 10:
        return r(10.0)
    if vgs >= 8:
        w = (vgs - 8) / 2
        return (1 - w) * r(8.0) + w * r(10.0)
    w = max(0.0, vgs - 7)
    return (1 - w) * r(7.0) + w * r(8.0)


def rds(vgs, i, tj, corner="max"):
    """RDS(on) in ohm. Max: the 10 V / 50 A / 25 C max scaled by the typical curves (Diagrams 6, 8, 9)."""
    r25 = lerp(RDS_VGS_25C, vgs) * 1e-3 * rds_id_ratio(vgs, abs(i))
    r175ratio = lerp(RDS_VGS_175C, vgs) / lerp(RDS_VGS_25C, vgs)
    g = (lerp(K_RDS_T, tj) - 1) / (k175 - 1)
    return r25 * (1 + (r175ratio - 1) * g) * (K_MAXTYP if corner == "max" else 1.0)


for T in (25, 100, 125, 150):
    put("Kt" + {25: "TwentyFive", 100: "Hundred", 125: "OneTwentyFive", 150: "OneFifty"}[T], lerp(K_RDS_T, T), "%.3f")
put("KtOneSevenFive", k175, "%.3f")
for v, nm in zip(VGS_CASES, ("Ten", "Eight", "SevenHalf")):
    put("RdsTwentyFive" + nm, lerp(RDS_VGS_25C, v), "%.2f", "typ, 50 A, 25 C, mOhm")
    put("RdsOneSevenFive" + nm, lerp(RDS_VGS_175C, v), "%.2f")
    put("RatioHot" + nm, lerp(RDS_VGS_175C, v) / lerp(RDS_VGS_25C, v), "%.3f")
    for T, tn in ((100, "Hundred"), (150, "OneFifty")):
        put("RdsMax" + nm + tn, rds(v, 50, T) * 1e3, "%.2f", "max, 50 A")
    put("RdsMax" + nm + "OneFiftyEighty", rds(v, 80, 150) * 1e3, "%.2f", "max, 80 A, 150 C")
    put("RdsMax" + nm + "OneFiftyHundredThirteen", rds(v, 113.1, 150) * 1e3, "%.2f")
put("RdsCheckEight", rds(8.0, 25, 25) * 1e3, "%.2f", "model at 8 V 25 A 25 C, vs Table 4 max 2.7")
put("IdRatioTenEighty", rds_id_ratio(10, 80), "%.3f")
put("IdRatioSevenHalfHundredThirteen", rds_id_ratio(7.5, 113.1), "%.3f")

# =====================================================================================================================
# 4. Switching energy model
# =====================================================================================================================
print("\n== switching model")
vgrid = np.linspace(0, 100, 4001)
coss = np.array([lerp(COSS_PF, v, logy=True) for v in vgrid]) * 1e-12
crss = np.array([lerp(CRSS_PF, v, logy=True) for v in vgrid]) * 1e-12
Qoss_cum = np.concatenate([[0], np.cumsum((coss[1:] + coss[:-1]) / 2 * np.diff(vgrid))])
Qcrss_cum = np.concatenate([[0], np.cumsum((crss[1:] + crss[:-1]) / 2 * np.diff(vgrid))])
vc = vgrid * crss
Jcrss_cum = np.concatenate([[0], np.cumsum((vc[1:] + vc[:-1]) / 2 * np.diff(vgrid))])
Qoss_curve50 = np.interp(50, vgrid, Qoss_cum)
put("QossCurveFifty", Qoss_curve50 * 1e9, "%.0f", "nC, integral of traced Coss 0-50 V")
QC50 = np.interp(50, vgrid, Qcrss_cum)
put("QcrssFifty", QC50 * 1e9, "%.2f", "nC, integral of Crss 0-50 V")
CORNERS = {
    "typ": dict(ciss=QGS[0] / VPLAT, kq=QGD[0] / QC50, koss=QOSS50[0] / Qoss_curve50, qrr=QRR1000[0]),
    "max": dict(ciss=QGS[1] / VPLAT, kq=QGD[1] / QC50, koss=QOSS50[1] / Qoss_curve50, qrr=QRR1000[1]),
}
put("CissEff", CORNERS["typ"]["ciss"] * 1e9, "%.2f", "nF = Qgs/Vplateau")
put("CissEffMax", CORNERS["max"]["ciss"] * 1e9, "%.2f")
put("Kq", CORNERS["typ"]["kq"], "%.2f", "Qgd / integral Crss")
put("KqMax", CORNERS["max"]["kq"], "%.2f")
put("Koss", CORNERS["typ"]["koss"], "%.3f")

vg7 = np.linspace(3.0, 6.0, 3001)
id7 = np.array([lerp(ID_VGS_25C, v) for v in vg7])
int_id = np.concatenate([[0], np.cumsum((id7[1:] + id7[:-1]) / 2 * np.diff(vg7))])


def vpl(i):
    return float(np.interp(i, id7, vg7))


def int_idv(i):
    return float(np.interp(vpl(i), vg7, int_id))


def qoss(v, c="typ"):
    return CORNERS[c]["koss"] * float(np.interp(v, vgrid, Qoss_cum))


def jv(v):
    return float(np.interp(v, vgrid, Jcrss_cum))


def qgd_v(v, c="typ"):
    return CORNERS[c]["kq"] * float(np.interp(v, vgrid, Qcrss_cum))


def energies(v, i, c="typ", ip=IDRV_P, inn=IDRV_N):
    """Turn-on and turn-off energy of the hard-switched FET (J). Returns dict of parts."""
    ip, inn = ip * IG_K, inn * IG_K
    k = CORNERS[c]
    e_ir = v * k["ciss"] / ip * int_idv(i)
    e_vf = i * k["kq"] * jv(v) / ip
    e_rr = k["qrr"] * (i / IF_QRR) * v
    e_oss = qoss(v, c) * v
    e_if = v * k["ciss"] / inn * int_idv(i)
    e_vr = i * k["kq"] * jv(v) / inn
    return dict(ir=e_ir, vf=e_vf, rr=e_rr, oss=e_oss, on=e_ir + e_vf + e_rr + e_oss, iff=e_if, vr=e_vr,
                off=e_if + e_vr, tot=e_ir + e_vf + e_rr + e_oss + e_if + e_vr)


def energies_linear(v, i, c="typ"):
    qgs2 = (QGS[0] - QGTH[0]) if c == "typ" else (QGS[1] - QGTH[1])
    qgd = QGD[0] if c == "typ" else QGD[1]
    on = v * i * (qgs2 + qgd) / (2 * IDRV_P) + CORNERS[c]["qrr"] * i / IF_QRR * v + qoss(v, c) * v
    off = v * i * (qgs2 + qgd) / (2 * IDRV_N)
    return on, off


put("QossFortyEight", qoss(48) * 1e9, "%.0f"); put("QossSixty", qoss(60) * 1e9, "%.0f")
put("QgdSixty", qgd_v(60) * 1e9, "%.1f"); put("QgdFortyEight", qgd_v(48) * 1e9, "%.1f")
put("JvSixty", jv(60) * 1e9, "%.0f", "nJ, integral v Crss dv to 60 V")
put("JvFortyEight", jv(48) * 1e9, "%.0f")
for i, nm in ((20, "Twenty"), (28.3, "TwentyEight"), (80, "Eighty"), (113.1, "HundredThirteen")):
    put("Vpl" + nm, vpl(i), "%.2f", "V, Diagram 7 at %g A" % i)
    put("IntId" + nm, int_idv(i), "%.1f", "A V")
put("VplTwentyFiveCheck", vpl(25), "%.2f", "vs Vplateau 4.4 V")
put("TvfSixty", qgd_v(60) / IDRV_P * 1e9, "%.0f", "ns, Miller time at turn-on")
put("DidtRatio", IDRV_P / IDRV_P_OLD, "%.2f", "new over old turn-on gate current: scales the model di/dt")
put("TvrSixty", qgd_v(60) / IDRV_N * 1e9, "%.0f")
# current-rise time and di/dt, 10-90 %, against the STUDY double-pulse di/dt
for i, nm, case in ((80, "Eighty", "60V_80A_I150"), (20, "Twenty", "60V_20A_I150")):
    dt = CORNERS["typ"]["ciss"] * (vpl(0.9 * i) - vpl(0.1 * i)) / IDRV_P_OLD   # the STUDY runs are at 150 mA
    put("Didt" + nm, 0.8 * i / dt / 1e9, "%.2f", "A/ns, model at 150 mA")
    put("DidtNew" + nm, 0.8 * i / dt / 1e9 * IDRV_P / IDRV_P_OLD, "%.2f", "A/ns, model at IDRV_P")
    put("DidtStudyMin" + nm, min(dp[(ph, e, case)][2] for ph in "ABC" for e in ("best", "high")), "%.2f")
    put("DidtStudyMax" + nm, max(dp[(ph, e, case)][2] for ph in "ABC" for e in ("best", "high")), "%.2f")
def t_dd(ip=IDRV_P):
    """Diode conduction per edge (ASSUMED composition): MCU and driver dead time and the charge to the threshold."""
    return T_DEAD_MCU + T_DEAD_DRV + QGTH[0] / (ip * IG_K)


T_DD = t_dd()
put("Tdd", T_DD * 1e9, "%.0f", "ns diode conduction per edge")
put("TgthOn", QGTH[0] / IDRV_P * 1e9, "%.0f")
put("QrrScaleEighty", 80 / IF_QRR, "%.1f")


def vsd(i):
    return lerp(VSD_25C_MAX, max(i, 10.0), logx=True)


# energy table at the four corners of interest
etab = []
for v in (48.0, 60.0):
    for i in (20.0, 28.3, 56.6, 80.0, 113.1):
        for c in ("typ", "max"):
            e = energies(v, i, c)
            etab.append((v, i, c, e))
            if c == "typ":
                lo, lf = energies_linear(v, i)
                print("  E %2.0f V %5.1f A typ: on %.1f (ir %.1f vf %.1f rr %.1f oss %.1f) off %.1f (if %.1f vr %.1f) uJ;"
                      " linear method on %.1f off %.1f" % (v, i, e["on"] * 1e6, e["ir"] * 1e6, e["vf"] * 1e6,
                                                          e["rr"] * 1e6, e["oss"] * 1e6, e["off"] * 1e6,
                                                          e["iff"] * 1e6, e["vr"] * 1e6, lo * 1e6, lf * 1e6))
rows = []
for v, i, c, e in etab:
    if c == "typ" or i in (80.0, 113.1):
        rows.append("%.0f & %.1f & %s & %.1f & %.1f & %.1f & %.1f & %.1f & %.1f & %.1f & %.0f \\\\" % (
            v, i, c, e["ir"] * 1e6, e["vf"] * 1e6, e["rr"] * 1e6, e["oss"] * 1e6, e["iff"] * 1e6, e["vr"] * 1e6,
            e["tot"] * 1e6, e["tot"] * F_PWM))
put_raw("TabEnergy", "\n".join(rows))
e48 = energies(48, 80); e60 = energies(60, 80)
put("EonFortyEightEighty", e48["on"] * 1e6, "%.0f"); put("EoffFortyEightEighty", e48["off"] * 1e6, "%.0f")
put("EonSixtyEighty", e60["on"] * 1e6, "%.0f"); put("EoffSixtyEighty", e60["off"] * 1e6, "%.0f")
put("EirSixtyEighty", e60["ir"] * 1e6, "%.0f"); put("EvfSixtyEighty", e60["vf"] * 1e6, "%.0f")
put("ErrSixtyEighty", e60["rr"] * 1e6, "%.0f"); put("EossSixtyEighty", e60["oss"] * 1e6, "%.1f")
put("EifSixtyEighty", e60["iff"] * 1e6, "%.0f"); put("EvrSixtyEighty", e60["vr"] * 1e6, "%.0f")
lo, lf = energies_linear(60, 80)
put("EonLinSixtyEighty", lo * 1e6, "%.0f"); put("EoffLinSixtyEighty", lf * 1e6, "%.0f")
put("PswSixtyEighty", e60["tot"] * F_PWM, "%.1f", "W at 50 kHz, 60 V, 80 A, typ")
put("PswSixtyEightyMax", energies(60, 80, "max")["tot"] * F_PWM, "%.1f")
put("ErrShare", 100 * e60["rr"] / e60["tot"], "%.0f", "% of total from Qrr")

# =====================================================================================================================
# 5. Loss assembly
# =====================================================================================================================
print("\n== losses")
TH = (np.arange(90) + 0.5) * np.pi / 90          # half electrical cycle, midpoints
_SWC = {}
_RC = {}


def rds_c(vgs, i, tj):
    k = (vgs, round(i, 2), round(tj, 1))
    if k not in _RC:
        _RC[k] = rds(vgs, i, tj)
    return _RC[k]


def sw_run(irms, v, c, ip=IDRV_P, inn=IDRV_N, f=F_PWM):
    """Cycle-average switching and dead-time loss of one FET (independent of Tj in this model)."""
    k = (round(irms, 3), v, c, ip, inn, f, IG_K)
    if k not in _SWC:
        ia = math.sqrt(2) * irms * np.sin(TH)
        esum = np.mean([energies(v, x, c, ip, inn)["tot"] for x in ia])
        _SWC[k] = (0.5 * f * esum, 0.5 * f * 2 * t_dd(ip) * np.mean([vsd(x) * x for x in ia]))
    return _SWC[k]


def p_run_fet(irms, v, tj, vgs=10.0, c="typ"):
    """Average loss of one FET over an electrical cycle, sinusoidal current, synchronous rectification.
    Returns (cond, sw, dead)."""
    ipk = math.sqrt(2) * irms
    cond = 0.5 * irms ** 2 * rds_c(vgs, ipk, tj)
    sw, dead = sw_run(irms, v, c)
    return cond, sw, dead


_EC = {}


def e_tot(v, i, c):
    k = (v, round(i, 3), c, IG_K)
    if k not in _EC:
        _EC[k] = energies(v, i, c)["tot"]
    return _EC[k]


def p_lr(i, v, tj, d, role, vgs=10.0, c="typ"):
    """Locked rotor, DC current i in a leg. role 'act' = hard-switched FET, 'syn' = synchronous rectifier."""
    r = rds_c(vgs, i, tj)
    if role == "act":
        return d * i ** 2 * r, F_PWM * e_tot(v, i, c), 0.0
    return (1 - d) * i ** 2 * r, 0.0, F_PWM * 2 * t_dd() * vsd(i) * i


# Gate drive: everything the DRV8353 draws from VM and VDRAIN, which covers the driver itself and the gate resistors.
# TI DRV835xF SLVSFV1B p.66 eqs. 36-39: P = I_VCP (VM + VDRAIN) + I_VGLS VM + I_VM VM, with I_VCP = I_VGLS =
# 3 Qg f (three high-side and three low-side gates, one charge each per period). VDRAIN = the bus. VM = 16 V, the
# gate-drive rail (decision D3; block 05 sets it 15.0-16.9 V, block 02 takes its worst case). I_VM = 8.5 / 13 mA
# typ / max (p.8). Qg 0-10 V typ / max. Block 02 evaluates the same equation at its worst corner (Qg at the 12 V
# gate swing, VM 16.64 V, 60 V): gdPdrv. Until the Codex review (12 Dec 2026) this was 6 Qg 12 V f = 0.26 W.
VM_GATE = 16.0
I_VM_DRV = (8.5e-3, 13e-3)


def gate_power(v, c="typ"):
    k = 0 if c == "typ" else 1
    i_cp = 3 * QG[k] * F_PWM
    return i_cp * (VM_GATE + v) + i_cp * VM_GATE + I_VM_DRV[k] * VM_GATE


def nonfet_run(irms, v=None, c="typ"):
    v = V_MAX if v is None else v
    sh = 2 * 0.5 * irms ** 2 * R_SHUNT
    cu = 3 * irms ** 2 * R_CU_PHASE * (1 + ALPHA_CU * 80)
    return sh, cu, gate_power(v, c), p_reg(v), P_CAPS


def nonfet_lr(i, d, v=None, c="typ"):
    v = V_MAX if v is None else v
    sh = 2 * d * (i / 2) ** 2 * R_SHUNT          # loaded leg = phase B (no shunt), A and C return I/2
    cu = 1.5 * i ** 2 * R_CU_PHASE * (1 + ALPHA_CU * 80)
    return sh, cu, gate_power(v, c), p_reg(v), P_CAPS


POINTS = []   # (key, label, kind, current, d)
POINTS.append(("Pone", "P1 20 A rms", "run", I_CONT, None))
POINTS.append(("PtwoA", "P2 80 A amplitude (56.6 A rms)", "run", RD["I_pk_rms_if_amp"], None))
POINTS.append(("PtwoR", "P2 80 A rms (113 A amplitude)", "run", RD["I_pk_rms_if_rms"], None))
for d in D_LR:
    POINTS.append(("PthreeA" + ("Half" if d == 0.5 else "Nine"), "P3 80 A DC, d %.1f" % d, "lr", RD["I_leg_lr_if_amp"], d))
for d in D_LR:
    POINTS.append(("PthreeR" + ("Half" if d == 0.5 else "Nine"), "P3 113 A DC, d %.1f" % d, "lr", RD["I_leg_lr_if_rms"], d))


def loss_row(pt, v, tj=TJ_LIM, vgs=10.0, c="typ"):
    key, lab, kind, cur, d = pt
    if kind == "run":
        cnd, sw, dd = p_run_fet(cur, v, tj, vgs, c)
        fets = {"hot": (cnd, sw, dd)}
        fet_hot = cnd + sw + dd
        phase = 2 * fet_hot
        board_fets = 6 * fet_hot
        nf = nonfet_run(cur, v, c)
    else:
        a = p_lr(cur, v, tj, d, "act", vgs, c)
        s = p_lr(cur, v, tj, d, "syn", vgs, c)
        a2 = p_lr(cur / 2, v, tj, d, "act", vgs, c)
        s2 = p_lr(cur / 2, v, tj, d, "syn", vgs, c)
        fets = {"hot": a, "syn": s, "act2": a2, "syn2": s2}
        fet_hot = sum(a)
        phase = sum(a) + sum(s)
        board_fets = phase + 2 * (sum(a2) + sum(s2))
        nf = nonfet_lr(cur, d, v, c)
    return dict(fets=fets, hot=fet_hot, phase=phase, bfets=board_fets, nonfet=sum(nf), nf=nf,
                board=board_fets + sum(nf))


LOSS = {}
for corner, vgs, tag in (("typ", 10.0, "A"), ("max", 7.5, "B")):
    rows = []
    for pt in POINTS:
        for v in (V_NOM, V_MAX):
            r = loss_row(pt, v, TJ_LIM, vgs, corner)
            LOSS[(tag, pt[0], v)] = r
            h = r["fets"]["hot"]
            rows.append("%s & %.0f & %.1f & %.1f & %.1f & \\textbf{%.1f} & %.1f & %.1f & %.1f & %.1f \\\\" % (
                pt[1], v, h[0], h[1], h[2], r["hot"], r["phase"], r["bfets"], r["nonfet"], r["board"]))
            print("  [%s] %-32s %2.0f V: hot FET cond %.2f sw %.2f dead %.2f = %.2f W; phase %.1f; FETs %.1f; "
                  "non-FET %.1f; board %.1f" % (tag, pt[1], v, h[0], h[1], h[2], r["hot"], r["phase"], r["bfets"],
                                                r["nonfet"], r["board"]))
    put_raw("TabLoss" + tag, "\n".join(rows))

# headline macros from table A (typ charges, 10 V, Tj 150 C)
for pt in POINTS:
    for v, vn in ((V_NOM, "FortyEight"), (V_MAX, "Sixty")):
        r = LOSS[("A", pt[0], v)]
        put(pt[0] + vn + "Hot", r["hot"], "%.1f")
        put(pt[0] + vn + "Board", r["board"], "%.1f")
        put(pt[0] + vn + "Fets", r["bfets"], "%.1f")
        put(pt[0] + vn + "HotB", LOSS[("B", pt[0], v)]["hot"], "%.1f")
        put(pt[0] + vn + "BoardB", LOSS[("B", pt[0], v)]["board"], "%.1f")
r = LOSS[("A", "Pone", V_NOM)]
put("PoneSh", r["nf"][0], "%.2f"); put("PoneCu", r["nf"][1], "%.2f"); put("Pgate", r["nf"][2], "%.2f")
put("PgateSixty", gate_power(V_MAX), "%.2f"); put("PgateMaxSixty", gate_power(V_MAX, "max"), "%.2f")
put("PgateOld", 6 * QG[0] * 12.0 * F_PWM, "%.2f"); put("VmGate", VM_GATE, "%.0f")
put("IvmTyp", I_VM_DRV[0] * 1e3, "%.1f"); put("IvmMax", I_VM_DRV[1] * 1e3, "%.0f")
put("Icp", 3 * QG[0] * F_PWM * 1e3, "%.2f")
put("Pcaps", P_CAPS, "%.1f")
put("PregOld", P_REG_OLD, "%.1f", "W, ASSUMED until 13 Dec 2026")
put("PicFortyEight", float(_B5["bkPicff"]), "%.0f", "mW, U1 at 48 V (block 05 bkPicff)")
put("PicSixty", float(_B5["bkPicsx"]), "%.0f", "mW, U1 at 60 V (block 05 bkPicsx)")
put("PlFortyEight", float(_B5["bkPlff"]), "%.0f", "mW, L1 at 48 V (block 05 bkPlff)")
put("PlSixty", float(_B5["bkPlsx"]), "%.0f", "mW, L1 at 60 V (block 05 bkPlsx)")
put("PuOneFortyEight", P_U1[48.0] * 1e3, "%.0f", "mW, U1 + L1 at 48 V")
put("PuOneSixty", P_U1[60.0] * 1e3, "%.0f", "mW, U1 + L1 at 60 V")
put("PuTwo", P_U2 * 1e3, "%.0f", "mW, U2 at its design load (block 06 rlPdes)")
put("PuThree", P_U3 * 1e3, "%.0f", "mW, U3 (block 06 rlPUthree)")
put("PregFortyEight", p_reg(48.0), "%.2f", "W, U1 + L1 + U2 + U3 at 48 V")
put("PregSixty", p_reg(60.0), "%.2f", "W, at 60 V")
put("PoneFortyEightCond", r["fets"]["hot"][0], "%.2f"); put("PoneFortyEightSw", r["fets"]["hot"][1], "%.2f")
put("PoneFortyEightDead", r["fets"]["hot"][2], "%.2f")
put("PoneFortyEightSwShare", 100 * r["fets"]["hot"][1] / r["hot"], "%.0f")
# D37: the same P1 row with the gate currents used until 24 Dec 2026, and with both gate currents IG_TOL low
put("IgP", IDRV_P * 1e3, "%.0f", "mA"); put("IgN", IDRV_N * 1e3, "%.0f", "mA"); put("IgTol", IG_TOL * 100, "%.0f", "% ASSUMED")
for v, vn in ((V_NOM, "FortyEight"), (V_MAX, "Sixty")):
    _c = p_run_fet(I_CONT, v, TJ_LIM)[0]
    _s, _d = sw_run(I_CONT, v, "typ")
    put("SwNew" + vn, _s, "%.2f", "W switching per FET, 20 A rms"); put("DeadNew" + vn, _d, "%.2f")
    _so, _do = sw_run(I_CONT, v, "typ", IDRV_P_OLD, IDRV_N_OLD)
    put("SwOld" + vn, _so, "%.2f", "W, 150/300 mA"); put("DeadOld" + vn, _do, "%.2f"); put("HotOld" + vn, _c + _so + _do, "%.2f")
    IG_K = 1 - IG_TOL
    _sl, _dl = sw_run(I_CONT, v, "typ")
    IG_K = 1.0
    put("SwLow" + vn, _sl, "%.2f", "W, 70/70 mA"); put("HotLow" + vn, _c + _sl + _dl, "%.2f")
    put("HotNew" + vn, _c + _s + _d, "%.2f")
    put("BoardOld" + vn, 6 * (_c + _so + _do) + sum(nonfet_run(I_CONT, v)), "%.1f", "W board, 150/300 mA")
r = LOSS[("A", "PthreeANine", V_MAX)]
put("PthreeANineSixtyCond", r["fets"]["hot"][0], "%.1f"); put("PthreeANineSixtySw", r["fets"]["hot"][1], "%.1f")
put("PthreeANineSixtySyn", sum(r["fets"]["syn"]), "%.1f")
# 40 kHz / IDRIVE 300/600 comparison at P1 (the docs budget basis), for the review finding
cnd, sw, dd = p_run_fet(20, 48, TJ_LIM)
put("PoneFortyEightBoardFets", 6 * (cnd + sw + dd), "%.1f")
sw_fast, dd40 = sw_run(20, 48, "typ", 0.3, 0.6, 40e3)
put("PoneFortyEightBoardFetsFast", 6 * (cnd + sw_fast + dd40), "%.1f", "40 kHz, 300/600 mA")
sw_fast50, _x = sw_run(20, 48, "typ", 0.3, 0.6, F_PWM)
put("PoneFortyEightBoardFetsFastFifty", 6 * (cnd + sw_fast50 + dd), "%.1f", "50 kHz, 300/600 mA")
put("PoneFortyEightCondHundred", 6 * p_run_fet(20, 48, 100)[0], "%.1f")
put("PoneFortyEightBoardFetsHundred", 6 * sum(p_run_fet(20, 48, 100)), "%.1f")

# VGS sensitivity of conduction loss
rows = []
for pt in POINTS:
    if pt[2] == "run":
        vals = [0.5 * pt[3] ** 2 * rds(g, math.sqrt(2) * pt[3], TJ_LIM) for g in VGS_CASES]
        scope = "one FET, cycle average"
    else:
        vals = [pt[4] * pt[3] ** 2 * rds(g, pt[3], TJ_LIM) for g in VGS_CASES]
        scope = "hard-switched FET, loaded leg"
    rows.append("%s & %s & %s \\\\" % (pt[1], scope, " & ".join("%.1f" % x for x in vals)))
put_raw("TabVgs", "\n".join(rows))

# =====================================================================================================================
# 6. Junction temperature over the 2 s peak: ZthJC + sheet model of the board
# =====================================================================================================================
print("\n== transient")


def e1(x):
    x = np.atleast_1d(np.asarray(x, float))
    out = np.zeros_like(x)
    s = x <= 1.0
    xs = x[s]
    term = np.ones_like(xs)
    acc = np.zeros_like(xs)
    for k in range(1, 40):
        term = term * (-xs) / k
        acc += term / k
    out[s] = -0.5772156649 - np.log(xs) - acc
    xl = x[~s]
    f = np.zeros_like(xl)
    for k in range(60, 0, -1):          # continued fraction, backward
        f = k ** 2 / (xl + 2 * k + 1 - f)
    out[~s] = np.exp(-xl) / (xl + 1 - f)
    return out


R0 = math.sqrt(A_PAD5 / math.pi)
put("Rzero", R0 * 1e3, "%.2f", "mm, equivalent pad radius")
cu_all = sum(T_CU.values())
SHEETS = {
    "built": dict(Ks=K_CU * (T_CU["F.Cu"] + T_CU["In1.Cu"]) * CU_CONT,
                  CA=(T_CU["F.Cu"] + T_CU["In1.Cu"]) * CU_FILL * RHO_C_CU + (T_DIEL[0] + T_DIEL[1]) * RHO_C_FR4),
    "vias": dict(Ks=K_CU * cu_all * CU_CONT, CA=cu_all * CU_FILL * RHO_C_CU + sum(T_DIEL) * RHO_C_FR4),
}
for k, s in SHEETS.items():
    s["a"] = s["Ks"] / s["CA"]
    nm = {"built": "Built", "vias": "Vias"}[k]
    put("Ks" + nm, s["Ks"], "%.4f", "W/K"); put("Ca" + nm, s["CA"], "%.0f", "J/m2K")
    put("Diff" + nm, s["a"] * 1e6, "%.1f", "mm2/s")
    put("DiffLen" + nm, 2 * math.sqrt(s["a"] * T_PK) * 1e3, "%.0f", "mm in 2 s")
    put("SelfTwo" + nm, e1(R0 ** 2 / (4 * s["a"] * T_PK))[0] / (4 * math.pi * s["Ks"]), "%.2f",
        "K/W, own pad at 2 s")
put("FrDepth", math.sqrt(K_FR4 / RHO_C_FR4 * T_PK) * 1e3, "%.2f", "mm, FR4 diffusion depth in 2 s")


def zjc(t):
    t = np.asarray(t, float)
    z = np.where(t <= 1e-5, 0.01418 * np.sqrt(np.maximum(t, 0) / 1e-5),
                 np.interp(np.log10(np.clip(t, 1e-5, 1)), np.log10([p[0] for p in ZTH_JC]),
                           np.log10([p[1] for p in ZTH_JC])))
    return np.where(t <= 1e-5, z, np.where(t >= 1, RTHJC, 10 ** z if np.ndim(z) else 10 ** z))


def zjc_fix(t):
    t = np.asarray(t, float)
    lz = np.interp(np.log10(np.clip(t, 1e-5, 1)), np.log10([p[0] for p in ZTH_JC]), np.log10([p[1] for p in ZTH_JC]))
    z = 10 ** lz
    z = np.where(t < 1e-5, 0.01418 * np.sqrt(np.maximum(t, 0) / 1e-5), z)
    z = np.where(t >= 1, RTHJC, z)
    return z


NAMES = ["Q1", "Q2", "Q3", "Q4", "Q5", "Q6"]
POS = np.array([[FETS[n][0], FETS[n][1]] for n in NAMES]) * 1e-3
DIST = np.sqrt(((POS[:, None, :] - POS[None, :, :]) ** 2).sum(-1))
th1_d = np.sqrt(((POS - np.array(TH1) * 1e-3) ** 2).sum(-1))
for n, dd in zip(NAMES, th1_d):
    put("ThDist" + {"Q1": "Qone", "Q2": "Qtwo", "Q3": "Qthree", "Q4": "Qfour", "Q5": "Qfive", "Q6": "Qsix"}[n],
        dd * 1e3, "%.2f")


# ---- layered board model: six copper sheets, axisymmetric about one FET, implicit finite differences
LAYERS = ["F.Cu", "In1.Cu", "In2.Cu", "In3.Cu", "In4.Cu", "B.Cu"]
PHI = {"F.Cu": 0.7, "In1.Cu": 0.9, "In2.Cu": 0.5, "In3.Cu": 0.5, "In4.Cu": 0.7, "B.Cu": 0.6}   # ASSUMED continuity
N_NEAR = 3              # BOARD: drain-net vias 0.3-0.8 mm outside every tab edge (3 to 8 per FET; 3 taken)
VIA_D_NEAR = 0.30e-3    # BOARD: power-via drill
R_OUT_FD = 40e-3
T_LF, T_SOLDER, RHO_C_SN = 0.25e-3, 0.05e-3, 1.67e6   # ASSUMED lead-frame and solder thickness under the tab


def fd_model(n_pad_vias, dt, n):
    """Step response to 1 W into the F.Cu pad (r < R0). Returns rc, T[layer, cell, step]."""
    rf = np.concatenate([np.linspace(0, R0, 7), R0 + np.geomspace(0.1e-3, R_OUT_FD - R0, 70)])
    rc = 0.5 * (rf[1:] + rf[:-1])
    nc, nl = len(rc), len(LAYERS)
    area = math.pi * (rf[1:] ** 2 - rf[:-1] ** 2)
    N = nl * nc
    G = np.zeros((N, N))
    Cv = np.zeros(N)
    idx = lambda l, j: l * nc + j
    for l, name in enumerate(LAYERS):
        t = T_CU[name]
        above = T_DIEL[l - 1] if l > 0 else 0.0
        below = T_DIEL[l] if l < nl - 1 else 0.0
        for j in range(nc):
            Cv[idx(l, j)] = area[j] * (t * CU_FILL * RHO_C_CU + 0.5 * (above + below) * RHO_C_FR4)
        for j in range(nc - 1):
            g = 2 * math.pi * K_CU * t * PHI[name] / math.log(rc[j + 1] / rc[j])
            a, b = idx(l, j), idx(l, j + 1)
            G[a, a] += g; G[b, b] += g; G[a, b] -= g; G[b, a] -= g
        if l < nl - 1:
            for j in range(nc):
                g = area[j] * K_FR4 / T_DIEL[l]
                a, b = idx(l, j), idx(l + 1, j)
                G[a, a] += g; G[b, b] += g; G[a, b] -= g; G[b, a] -= g
    # vias between F.Cu and In4.Cu (the drain net is on both)
    L_fi = sum(T_DIEL[:4]) + T_CU["In1.Cu"] + T_CU["In2.Cu"] + T_CU["In3.Cu"]
    ring = math.pi * ((VIA_D / 2) ** 2 - (VIA_D / 2 - VIA_PLATE) ** 2)
    g1 = K_CU * ring / L_fi
    pad = rf[1:] <= R0 + 1e-9
    near = (rc > R0) & (rc < R0 + 0.8e-3)
    for mask, nv in ((pad, n_pad_vias), (near, N_NEAR)):
        if nv == 0:
            continue
        w = area * mask / (area * mask).sum()
        for j in np.nonzero(mask)[0]:
            g = nv * g1 * w[j]
            a, b = idx(0, j), idx(4, j)
            G[a, a] += g; G[b, b] += g; G[a, b] -= g; G[b, a] -= g
    for j in np.nonzero(pad)[0]:            # package lead frame and solder under the tab (outside ZthJC)
        Cv[idx(0, j)] += area[j] * (T_LF * RHO_C_CU + T_SOLDER * RHO_C_SN)
    q = np.zeros(N)
    q[[idx(0, j) for j in np.nonzero(pad)[0]]] = area[pad] / area[pad].sum()
    M = np.diag(Cv / dt) + G
    Minv = np.linalg.inv(M)
    T = np.zeros(N)
    out = np.zeros((nl, nc, n))
    for k in range(n):
        T = Minv @ (Cv / dt * T + q)
        out[:, :, k] = T.reshape(nl, nc)
    return rc, area, pad, out


VIA_D, VIA_PLATE = 0.30e-3, 20e-6       # ASSUMED fab: 0.3 mm drill, 20 um wall (also used in section 9)
N_PAD_VIAS = 16                          # the array sized in section 9 (4 x 4 at 1.0 mm)
FD = {}


def kernels(sheet, dt, n):
    key = (sheet, dt, n)
    if key not in FD:
        FD[key] = fd_model(N_PAD_VIAS if sheet == "vias" else 0, dt, n)
    rc, area, pad, T = FD[key]
    t = np.arange(1, n + 1) * dt
    case = (T[0][pad] * area[pad, None]).sum(0) / area[pad].sum()
    K = np.zeros((6, 6, n))
    for i in range(6):
        for j in range(6):
            if i == j:
                K[i, j] = case + zjc_fix(t)
            else:
                K[i, j] = np.array([np.interp(DIST[i, j], rc, T[0][:, k]) for k in range(n)])
    Kth = np.zeros((6, n))
    for j in range(6):
        Kth[j] = np.array([np.interp(th1_d[j], rc, T[1][:, k]) for k in range(n)])
    return t, K, Kth


KCACHE = {}


def transient(power_fn, sheet, T0, t_end=2.5, dt=4e-3):
    """power_fn(tj_vector) -> P vector (6). Returns t, Tj (6 x n), T at TH1 copper (n)."""
    n = int(round(t_end / dt))
    key = (sheet, dt, n)
    if key not in KCACHE:
        KCACHE[key] = kernels(sheet, dt, n)
    t, K, Kth = KCACHE[key]
    dP = np.zeros((6, n + 1))
    Tj = np.zeros((6, n + 1))
    Tth = np.zeros(n + 1)
    Tj[:, 0] = T0
    Tth[0] = T0
    prevP = np.zeros(6)
    for m in range(n + 1):
        if m > 0:
            # temperature at t_m from increments applied at t_0..t_{m-1}
            lag = m - np.arange(m)            # in steps, >= 1
            Tj[:, m] = T0 + np.einsum("ijk,jk->i", K[:, :, lag - 1], dP[:, :m])
            Tth[m] = T0 + np.einsum("jk,jk->", Kth[:, lag - 1], dP[:, :m])
        P = power_fn(Tj[:, m])
        dP[:, m] = P - prevP
        prevP = P
    return np.concatenate([[0], t]), Tj, Tth


for sheet, sn in (("built", "Built"), ("vias", "Vias")):
    t_, K_, Kth_ = kernels(sheet, 4e-3, 500)
    put("FdSelf" + sn, np.interp(T_PK, t_, K_[2, 2]) - RTHJC, "%.2f", "K/W, own tab at 2 s, layered model")
    put("FdLeg" + sn, np.interp(T_PK, t_, K_[2, 3]), "%.2f", "K/W at 6.6 mm (leg partner)")
    put("FdNext" + sn, np.interp(T_PK, t_, K_[2, 0]), "%.2f", "K/W at 10 mm")
    put("FdTh" + sn, np.interp(T_PK, t_, Kth_[3]), "%.2f", "K/W, In1 at TH1 from Q4")
    put("FdSelfHalf" + sn, np.interp(0.5, t_, K_[2, 2]) - RTHJC, "%.2f")
L_fi_ = sum(T_DIEL[:4]) + T_CU["In1.Cu"] + T_CU["In2.Cu"] + T_CU["In3.Cu"]
put("ViaRfi", L_fi_ / (K_CU * math.pi * ((0.15e-3) ** 2 - (0.13e-3) ** 2)), "%.0f", "K/W per via F.Cu to In4")
for l in LAYERS:
    put("Phi" + l.replace(".Cu", "").replace("F", "Fc").replace("B", "Bc").replace("In", "In")
        .replace("1", "One").replace("2", "Two").replace("3", "Three").replace("4", "Four"), PHI[l], "%.1f")


def lr_powers(i, v, d, vgs=10.0, c="typ"):
    """Loaded leg = phase B (Q3 HS active, Q4 LS synchronous); A and C return i/2 (LS active, HS synchronous)."""
    def fn(tj):
        p = np.zeros(6)
        p[2] = sum(p_lr(i, v, tj[2], d, "act", vgs, c))
        p[3] = sum(p_lr(i, v, tj[3], d, "syn", vgs, c))
        for a, s in ((1, 0), (5, 4)):
            p[a] = sum(p_lr(i / 2, v, tj[a], d, "act", vgs, c))
            p[s] = sum(p_lr(i / 2, v, tj[s], d, "syn", vgs, c))
        return p
    return fn


def run_powers(irms, v, vgs=10.0, c="typ"):
    cache = {}

    def fn(tj):
        p = np.zeros(6)
        for k in range(6):
            key = round(float(tj[k]) / 2) * 2
            if key not in cache:
                cache[key] = sum(p_run_fet(irms, v, key, vgs, c))
            p[k] = cache[key]
        return p
    return fn


def t_reach(t, T, lim):
    k = np.argmax(T >= lim)
    if T[k] < lim:
        return float("inf")
    return t[k - 1] + (lim - T[k - 1]) / (T[k] - T[k - 1]) * (t[k] - t[k - 1])


trows = []
TR = {}
cases = [("PthreeAHalf", "P3 80 A, d 0.5", "lr", 80.0, 0.5), ("PthreeANine", "P3 80 A, d 0.9", "lr", 80.0, 0.9),
         ("PthreeRHalf", "P3 113 A, d 0.5", "lr", 113.14, 0.5), ("PthreeRNine", "P3 113 A, d 0.9", "lr", 113.14, 0.9),
         ("PtwoA", "P2 56.6 A rms", "run", 56.57, None), ("PtwoR", "P2 80 A rms", "run", 80.0, None)]
for key, lab, kind, cur, d in cases:
    cells = []
    for v in (V_NOM, V_MAX):
        for sheet in ("built", "vias"):
            for T0 in (T_AMB, 80.0):
                fn = lr_powers(cur, v, d) if kind == "lr" else run_powers(cur, v)
                t, Tj, Tth = transient(fn, sheet, T0, t_end=2.0, dt=4e-3)
                hot = Tj.max(axis=0)
                tr = t_reach(t, hot, TJ_LIM)
                TR[(key, v, sheet, T0)] = (tr, hot[-1], Tth[-1])
                cells.append(tr)
                print("  %-18s %2.0f V %-5s from %3.0f C: t(150 C) %s s; Tj at 2 s %.0f C; TH1 copper %.0f C" % (
                    lab, v, sheet, T0, "%.2f" % tr if tr < 9 else ">2", hot[-1], Tth[-1]))
    fmtc = ["%.2f" % c if c < 9 else "$>$2" for c in cells]
    trows.append("%s & %s \\\\" % (lab, " & ".join(fmtc)))
put_raw("TabTreach", "\n".join(trows))
for key, nm in (("PthreeAHalf", "AHalf"), ("PthreeANine", "ANine"), ("PthreeRHalf", "RHalf"), ("PthreeRNine", "RNine"),
                ("PtwoA", "TwoA"), ("PtwoR", "TwoR")):
    for sheet, sn in (("built", "Built"), ("vias", "Vias")):
        for T0, tn in ((T_AMB, "Forty"), (80.0, "Eighty")):
            tr = TR[(key, V_MAX, sheet, T0)][0]
            put("Tr" + nm + sn + tn, "%.2f" % tr if tr < 9 else "more than 2", "%s")
            put("TjEnd" + nm + sn + tn, TR[(key, V_MAX, sheet, T0)][1], "%.0f")

# largest locked-rotor DC current held 2 s with Tj <= 150 C from 40 C
# D37: the limit is the lower of two rules: (a) nominal gate current, Tj <= TJ_LIM; (b) gate current IG_TOL low,
# Tj <= TJ_ABS. Until D37 only (a) was asked for; the old 45.0 / 42.4 A met (b) by chance (175 / 176 C).
print("  2 s current limits:")


def tj_2s(i, v, d, T0, sheet="vias", ig=1.0, c="typ", vgs=10.0):
    global IG_K
    IG_K = ig
    try:
        _t, Tj, _x = transient(lr_powers(i, v, d, vgs, c), sheet, T0, t_end=2.0, dt=8e-3)
    finally:
        IG_K = 1.0
    return float(Tj.max())


def lim_2s(v, d, T0, sheet="vias", rule="both"):
    def ok(i):
        return (rule == "low" or tj_2s(i, v, d, T0, sheet) <= TJ_LIM) and (
            rule == "nom" or tj_2s(i, v, d, T0, sheet, 1 - IG_TOL) <= TJ_ABS)
    lo_, hi_ = 5.0, 120.0
    for _ in range(14):
        mid = (lo_ + hi_) / 2
        lo_, hi_ = (mid, hi_) if ok(mid) else (lo_, mid)
    return lo_


ILIM = {}
for sheet in ("built", "vias"):
    for d in D_LR:
        for v in (V_NOM, V_MAX):
            ILIM[(sheet, d, v)] = lim_2s(v, d, T_AMB, sheet)
            print("    %s d %.1f %2.0f V: %.1f A" % (sheet, d, v, ILIM[(sheet, d, v)]))
for d, dn in ((0.5, "Half"), (0.9, "Nine")):
    for v, vn in ((V_NOM, "FortyEight"), (V_MAX, "Sixty")):
        put("IlimNom" + dn + vn, lim_2s(v, d, T_AMB, rule="nom"), "%.1f", "A, rule (a) alone, vias")
        put("IlimLow" + dn + vn, lim_2s(v, d, T_AMB, rule="low"), "%.1f", "A, rule (b) alone, vias")
for sheet, sn in (("built", "Built"), ("vias", "Vias")):
    for d, dn in ((0.5, "Half"), (0.9, "Nine")):
        for v, vn in ((V_NOM, "FortyEight"), (V_MAX, "Sixty")):
            put("Ilim" + sn + dn + vn, math.floor(ILIM[(sheet, d, v)]), "%.0f", "A, rounded down")
# The same limit from a warmer board, and the firmware's scale on TH1 (CALC). Specification: hottest junction <= TJ_LIM
# at 2 s from any board temperature T0 from T_AMB to 95 C, 5 K under the TH1 shutdown (T_OFF). Scale s(T0) = 1 - k (T0 - T_AMB); the
# smallest k that keeps s at or under I_lim(T0) / I_lim(T_AMB) is k(T0) = (1 - ratio) / (T0 - T_AMB). PK_SLOPE is the
# largest k(T0) over both buses, rounded up. The base currents are the firmware's 45.0 / 42.4 A. The T_OFF row is a check.
print("  2 s limit against the board temperature at the start (vias, d 0.9):")
# D37: both rules of the 40 C limit hold at every T0 as well. PK_BASE is the 40 C limit at d 0.9 rounded down to 0.1 A; the slope is
# taken against PK_BASE, the number the firmware multiplies.
PK_SLOPE = 0.0075
PK_BASE = {v: math.floor(ILIM[("vias", 0.9, v)] * 10) / 10 for v in (V_NOM, V_MAX)}
PK_BASE_OLD = {V_NOM: 45.0, V_MAX: 42.4}
for v, vn in ((V_NOM, "FortyEight"), (V_MAX, "Sixty")):
    put("PkBase" + vn, PK_BASE[v], "%.1f", "A, the firmware's 2 s limit at 40 C")
    put("PkBaseLow" + vn, tj_2s(PK_BASE[v], v, 0.9, T_AMB, ig=1 - IG_TOL), "%.0f", "C, both gate currents IG_TOL low")
    put("PkBaseMax" + vn, tj_2s(PK_BASE[v], v, 0.9, T_AMB, c="max"), "%.0f", "C, every charge at its maximum")
    put("PkBaseWorst" + vn, tj_2s(PK_BASE[v], v, 0.9, T_AMB, ig=1 - IG_TOL, c="max", vgs=9.0), "%.0f", "C, both, and 9 V gate")
    put("PkOldNow" + vn, tj_2s(PK_BASE_OLD[v], v, 0.9, T_AMB), "%.0f", "C, the old limit with the new gate currents")
    put("PkOldNowLow" + vn, tj_2s(PK_BASE_OLD[v], v, 0.9, T_AMB, ig=1 - IG_TOL), "%.0f")


def tj_end(i, v, T0):
    return tj_2s(i, v, 0.9, T0)


kneed, srows = [], []
for T0, tn in ((T_AMB, "Forty"), (60.0, "Sixty"), (80.0, "Eighty"), (95.0, "NinetyFive"), (T_OFF, "Hundred")):
    s_ = min(1.0, max(0.0, 1 - PK_SLOPE * (T0 - T_AMB)))
    lim_, end_, raw_ = {}, {}, {}
    for v, vn in ((V_NOM, "FortyEight"), (V_MAX, "Sixty")):
        lo_ = lim_2s(v, 0.9, T0)
        lim_[v] = lo_
        put("Pk" + tn + "Low" + vn, tj_2s(s_ * PK_BASE[v], v, 0.9, T0, ig=1 - IG_TOL), "%.0f", "C with the scale, gate current low")
        end_[v], raw_[v] = tj_end(s_ * PK_BASE[v], v, T0), tj_end(PK_BASE[v], v, T0)
        put("Pk" + tn + "Lim" + vn, lo_, "%.1f", "A held 2 s from %.0f C" % T0)
        put("Pk" + tn + "Set" + vn, s_ * PK_BASE[v], "%.1f", "A with the scale")
        put("Pk" + tn + "Tj" + vn, end_[v], "%.0f", "C after 2 s with the scale")
        put("Pk" + tn + "Raw" + vn, raw_[v], "%.0f", "C after 2 s without the scale")
        if T0 > T_AMB:
            kneed.append((1 - lo_ / PK_BASE[v]) / (T0 - T_AMB))
            put("Pk" + tn + "K" + vn, kneed[-1], "%.4f", "1/K, smallest slope for this start")
    put("Pk" + tn + "S", s_, "%.3f", "scale")
    srows.append("%.0f & %.1f / %.1f & %s & %.3f & %.1f / %.1f & %.0f / %.0f & %.0f / %.0f \\\\" % (
        T0, lim_[V_NOM], lim_[V_MAX], "--" if T0 == T_AMB else "%.4f / %.4f" % tuple(kneed[-2:]), s_,
        s_ * PK_BASE[V_NOM], s_ * PK_BASE[V_MAX], end_[V_NOM], end_[V_MAX], raw_[V_NOM], raw_[V_MAX]))
put_raw("TabPkScale", "\n".join(srows))
# hand check of one row: 48 V, 80 C, kernels at 2 s times the end-of-pulse losses (both return legs taken at 10 mm)
ih_ = (1 - PK_SLOPE * 40) * PK_BASE[V_NOM]
th_ = float(MAC["psPkEightyTjFortyEight"])
pa_, ps_ = sum(p_lr(ih_, V_NOM, th_, 0.9, "act")), sum(p_lr(ih_, V_NOM, th_, 0.9, "syn"))
pn_ = 2 * (sum(p_lr(ih_ / 2, V_NOM, 100.0, 0.9, "act")) + sum(p_lr(ih_ / 2, V_NOM, 100.0, 0.9, "syn")))
put("PkHandPa", pa_, "%.1f", "W hard-switched FET"); put("PkHandPs", ps_, "%.1f", "W its leg partner")
put("PkHandPn", pn_, "%.1f", "W four FETs of the return legs")
put("PkHandTj", 80 + pa_ * (float(MAC["psFdSelfVias"]) + RTHJC) + ps_ * float(MAC["psFdLegVias"])
    + pn_ * float(MAC["psFdNextVias"]), "%.0f", "C, hand sum")
put("RthJC", RTHJC, "%.2f", "K/W")
K95 = max(kneed[:-2])                    # the last two are the T_OFF row
put("PkSlopeMax", K95, "%.5f", "1/K, largest slope needed up to 95 C")
put("PkSlope", PK_SLOPE, "%.4f", "1/K, slope used")
put("PkTzero", T_AMB + 1 / PK_SLOPE, "%.0f", "C where the scale would reach 0")
assert K95 <= PK_SLOPE, "peak scale slope too small"
# what the board side would have to be: Zth(case to board) at 2 s for the hottest FET at P3, 80 A
for d, dn in ((0.5, "Half"), (0.9, "Nine")):
    ph_ = sum(p_lr(80.0, V_MAX, TJ_LIM, d, "act"))
    put("Zneed" + dn, (TJ_LIM - T_AMB) / ph_ - RTHJC, "%.2f", "K/W, case to board at 2 s, own heat only")
    put("ZneedEighty" + dn, (TJ_LIM - 80.0) / ph_ - RTHJC, "%.2f")
    for fk, fn_ in ((20e3, "Twenty"), (16e3, "Sixteen")):
        put("PhotF" + fn_ + dn, d * 80 ** 2 * rds(10, 80, TJ_LIM) + fk * e_tot(V_MAX, 80.0, "typ"), "%.1f")
# plot: Tj and TH1 copper over time for P3 80 A d 0.5 and 0.9, 60 V, both sheets, from 40 C
fig, ax = plt.subplots(1, 2, figsize=(11, 4.2), sharey=True)
for a, sheet, title in ((ax[0], "built", "as built at the first issue (no vias in the drain tabs)"),
                        (ax[1], "vias", "with the via-in-pad arrays (the board now)")):
    for d, ls in ((0.5, "-"), (0.9, "--")):
        t, Tj, Tth = transient(lr_powers(80.0, V_MAX, d), sheet, T_AMB, t_end=2.0, dt=4e-3)
        a.plot(t, Tj[2], ls, color="tab:red", label="Q3 junction (hard-switched), d = %.1f" % d)
        a.plot(t, Tj[3], ls, color="tab:orange", label="Q4 junction (synchronous), d = %.1f" % d)
        a.plot(t, Tth, ls, color="tab:blue", label="In1 copper at TH1, d = %.1f" % d)
    a.axhline(TJ_LIM, color="k", lw=0.8)
    a.axhline(T_OFF, color="gray", lw=0.8, ls=":")
    a.set_title(title, fontsize=10)
    a.set_xlabel("time into the 80 A locked-rotor peak, 60 V [s]")
    a.grid(alpha=0.3)
ax[0].set_ylabel("temperature [°C]")
ax[0].set_ylim(30, 260)
ax[1].legend(fontsize=7, loc="upper left")
plt.tight_layout()
plt.savefig(os.path.join(FIG, "01_transient.png"), dpi=150)
plt.close()

# =====================================================================================================================
# 7. TH1
# =====================================================================================================================
print("\n== TH1")
via_a = math.pi * ((TH1_VIA_DRILL / 2) ** 2 - (TH1_VIA_DRILL / 2 - 20e-6) ** 2)
L_v = sum(T_DIEL[1:]) + T_CU["In2.Cu"] + T_CU["In3.Cu"] + T_CU["In4.Cu"]
R_v1 = L_v / (K_CU * via_a)
R_vth = R_v1 / TH1_VIA_N
r_isl = 2e-3
C_th = math.pi * r_isl ** 2 * (T_CU["B.Cu"] * CU_FILL * RHO_C_CU + T_DIEL[-1] * RHO_C_FR4)
TAU_TH1 = R_vth * C_th
put("ThViaR", R_v1, "%.0f"); put("ThViaRgroup", R_vth, "%.0f"); put("ThC", C_th * 1e3, "%.1f", "mJ/K")
put("ThTau", TAU_TH1, "%.2f", "s")
put("ThFrTau", (sum(T_DIEL) + sum(T_CU["In%d.Cu" % k] for k in (1, 2, 3, 4))) ** 2 / (K_FR4 / RHO_C_FR4), "%.0f", "s, L^2/a through bare FR4 (review figure)")
put("ThFrTauModal", 4 * (sum(T_DIEL)) ** 2 / (math.pi ** 2 * K_FR4 / RHO_C_FR4), "%.1f")


def th1_reading(t, Tcu, tau=TAU_TH1):
    y = np.zeros_like(Tcu)
    y[0] = Tcu[0]
    for k in range(1, len(t)):
        dt = t[k] - t[k - 1]
        y[k] = y[k - 1] + (Tcu[k] - y[k - 1]) * (1 - math.exp(-dt / tau))
    return y


t, Tj, Tth = transient(lr_powers(80.0, V_MAX, 0.5), "built", T_AMB, t_end=2.0, dt=4e-3)
yth = th1_reading(t, Tth)
put("ThReadTwo", yth[-1], "%.0f", "C, TH1 at 2 s, P3 80 A d 0.5, 60 V, from 40 C")
put("ThTjTwo", Tj.max(axis=0)[-1], "%.0f")
put("ThRiseShare", 100 * (yth[-1] - T_AMB) / (Tj.max(axis=0)[-1] - T_AMB), "%.0f")
t150 = t_reach(t, Tj.max(axis=0), TJ_LIM)
put("ThAtTjOneFifty", np.interp(t150, t, yth) if t150 < 9 else yth[-1], "%.0f")
# MAB's 78 A / 3 s point: DC 78 A in one leg (static inductor test), 42 V, d 0.5, from 25 C
t, Tj, Tth = transient(lr_powers(78.0, V_MAB_TEST, 0.5), "built", T_AMB_TEST, t_end=3.0, dt=6e-3)
yth = th1_reading(t, Tth)
put("MabSevenEightTh", yth[-1], "%.0f"); put("MabSevenEightTj", Tj.max(axis=0)[-1], "%.0f")
put("MabSevenEightTr", t_reach(t, Tj.max(axis=0), TJ_LIM), "%.2f")
put("MabSevenEightThHundred", t_reach(t, yth, T_OFF), "%.1f", "s, TH1 reaches 100 C")
fig, ax = plt.subplots(figsize=(6.4, 3.6))
ax.plot(t, Tj.max(axis=0), color="tab:red", label="hottest junction (Q3)")
ax.plot(t, Tth, color="tab:blue", ls="--", label="In1 copper under TH1")
ax.plot(t, yth, color="tab:blue", label="TH1 reading (with its %.2f s lag)" % TAU_TH1)
ax.axhline(T_OFF, color="gray", ls=":", lw=0.8)
ax.axhline(TJ_LIM, color="k", lw=0.8)
ax.set_xlabel("time [s]  (78 A DC in one leg, 42 V, from 25 °C: MAB's 3 s point)")
ax.set_ylabel("temperature [°C]")
ax.grid(alpha=0.3)
ax.legend(fontsize=8)
plt.tight_layout()
plt.savefig(os.path.join(FIG, "01_th1.png"), dpi=150)
plt.close()

# =====================================================================================================================
# 8. Board-level (minutes): two-node model, R3, steady state, derating
# =====================================================================================================================
print("\n== board thermal")
CA_full = SHEETS["vias"]["CA"]
KS_full = SHEETS["vias"]["Ks"]
C_board = A_BOARD * CA_full
put("Cboard", C_board, "%.1f"); put("Cparts", C_PARTS, "%.1f")
A1, A2 = A_STAGE, A_BOARD - A_STAGE
C1 = A1 * CA_full + 0.5
C2 = A2 * CA_full + C_PARTS - 0.5
r1 = math.sqrt(A1 / math.pi); r2 = math.sqrt(A_BOARD / math.pi); rc = math.sqrt((r1 ** 2 + r2 ** 2) / 2)
G12 = 2 * math.pi * KS_full / (math.log(rc / r1) + 0.25)
G1a, G2a = H_AIR * 2 * A1, H_AIR * 2 * A2
R_free = 1 / (G1a + G2a)
rs_ = math.sqrt(A1 / 6 / math.pi)
R_SP = max(0.0, (math.log(rs_ / R0) - 0.75) / (2 * math.pi * KS_full))
for nm, val, f in (("Aone", A1 * 1e6, "%.0f"), ("Atwo", A2 * 1e6, "%.0f"), ("Cone", C1, "%.2f"), ("Ctwo", C2, "%.2f"),
                   ("Gtwelve", G12, "%.2f"), ("Rtwelve", 1 / G12, "%.2f"), ("Rfree", R_free, "%.1f"),
                   ("Rsp", R_SP, "%.2f"), ("rOne", r1 * 1e3, "%.1f"), ("rTwo", r2 * 1e3, "%.1f"),
                   ("rC", rc * 1e3, "%.1f"), ("Gonea", G1a, "%.4f"), ("Gtwoa", G2a, "%.4f")):
    put(nm, val, f)
put("Hair", H_AIR, "%.0f")


def board_sim(irms, v, r_out, Ta, t_end=600.0, dt=0.25, stop_th=None, kind="run", d=0.5):
    g_out = 0.0 if r_out is None else 1.0 / r_out
    T1 = T2 = Ta
    t = 0.0
    hist = []
    while t <= t_end:
        if kind == "run":
            pf = sum(p_run_fet(irms, v, T1 + 3.0))
            tj = T1 + pf * (RTHJC + R_SP)
            pf = sum(p_run_fet(irms, v, tj))
            p_stage = 6 * pf + sum(nonfet_run(irms, v)[:2])
            p_rest = sum(nonfet_run(irms, v)[2:])
        else:
            pf = sum(p_lr(irms, v, T1 + 10, d, "act"))
            tj = T1 + pf * (RTHJC + R_SP)
            r = loss_row(("x", "", "lr", irms, d), v, tj)
            pf = r["hot"]
            p_stage = r["bfets"] + sum(r["nf"][:2])
            p_rest = sum(r["nf"][2:])
        hist.append((t, T1, T2, tj, p_stage + p_rest))
        if stop_th is not None and T1 >= stop_th:
            if len(hist) > 1:      # interpolate the crossing inside the last step
                t0_, T10_ = hist[-2][0], hist[-2][1]
                return t0_ + (stop_th - T10_) / (T1 - T10_) * (t - t0_), hist
            return t, hist
        # backward Euler (the R_out branch can be stiff)
        A = np.array([[C1 / dt + G12 + G1a + g_out, -G12], [-G12, C2 / dt + G12 + G2a]])
        b = np.array([C1 / dt * T1 + p_stage + (G1a + g_out) * Ta, C2 / dt * T2 + p_rest + G2a * Ta])
        T1, T2 = np.linalg.solve(A, b)
        t += dt
    return float("inf"), hist


def steady(irms, v, r_out, Ta):
    g_out = 1.0 / r_out
    T1 = T2 = Ta + 20
    for _ in range(200):
        pf = sum(p_run_fet(irms, v, T1 + 5))
        tj = T1 + pf * (RTHJC + R_SP)
        pf = sum(p_run_fet(irms, v, tj))
        ps = 6 * pf + sum(nonfet_run(irms, v)[:2]); pr = sum(nonfet_run(irms, v)[2:])
        # solve linear 2-node with these powers
        A = np.array([[G12 + G1a + g_out, -G12], [-G12, G12 + G2a]])
        b = np.array([ps + (G1a + g_out) * Ta, pr + G2a * Ta])
        T1n, T2n = np.linalg.solve(A, b)
        if abs(T1n - T1) < 1e-3:
            break
        T1, T2 = T1n, T2n
    return T1, T2, tj, ps + pr, pf


def bisect_rout(fn_ok, lo=0.01, hi=100.0):
    if fn_ok(hi):
        return hi
    if not fn_ok(lo):
        return 0.0
    for _ in range(40):
        mid = math.sqrt(lo * hi)
        if fn_ok(mid):
            lo = mid
        else:
            hi = mid
    return lo


# free-air times for the MAB points, and the R_out needed for R3
rows = []
need = {}
for v, vn in ((V_MAB_TEST, "FortyTwo"), (V_NOM, "FortyEight")):
    for I, tm in MAB_PTS:
        tf, _ = board_sim(I, v, None, T_AMB_TEST, stop_th=T_OFF, t_end=900)
        ro = bisect_rout(lambda r: board_sim(I, v, r, T_AMB_TEST, stop_th=T_OFF, t_end=tm + 1)[0] >= tm, 0.05, 200)
        need[(v, I)] = ro
        rows.append("%.0f & %.0f & %.0f & %s & %s \\\\" % (v, I, tm, "%.0f" % tf if tf < 900 else "$>$900",
                                                           "%.1f" % ro if ro > 0.05 else "none suffices"))
        print("  R3 %2.0f V %2.0f A: MD80 %3.0f s; free air %s s; R_out needed %.2f K/W" % (v, I, tm, tf, ro))
put_raw("TabRthree", "\n".join(rows))
put("RoutRthree", min(need[(V_MAB_TEST, I)] for I, _ in MAB_PTS), "%.1f")
put("RoutRthreeFortyEight", min(need[(V_NOM, I)] for I, _ in MAB_PTS), "%.1f")
tf20, _ = board_sim(20.0, V_NOM, None, T_AMB_TEST, stop_th=T_OFF, t_end=900)
put("TfreeTwenty", tf20, "%.0f")
# steady state at 20 A, 40 C
RO_TH = {}
for v, vn in ((V_NOM, "FortyEight"), (V_MAX, "Sixty")):
    ro_tj = bisect_rout(lambda r: steady(20.0, v, r, T_AMB)[2] <= TJ_LIM, 0.01, 100)
    ro_th = bisect_rout(lambda r: steady(20.0, v, r, T_AMB)[0] < T_OFF, 0.01, 100)
    RO_TH[v] = ro_th
    s = steady(20.0, v, ro_tj, T_AMB)
    put("RoutSsTj" + vn, ro_tj, "%.2f"); put("RoutSsTh" + vn, ro_th, "%.2f")
    put("SsPower" + vn, s[3], "%.1f"); put("SsTone" + vn, s[0], "%.0f"); put("SsPfet" + vn, s[4], "%.2f")
# the same steady state with the free-air path alone
s_free = steady(20.0, V_NOM, 1e6, T_AMB)
put("SsFreeTone", s_free[0], "%.0f")
# continuous current with TH1 < 100 C at 40 C for a set of R_out (0 if the fixed losses alone reach 100 C)
def cont_current(ro):
    if steady(0.0, V_NOM, ro if ro else 1e6, T_AMB)[0] >= T_OFF:
        return 0.0
    lo_, hi_ = 0.0, 60.0
    for _ in range(25):
        mid = (lo_ + hi_) / 2
        if steady(mid, V_NOM, ro if ro else 1e6, T_AMB)[0] < T_OFF:
            lo_ = mid
        else:
            hi_ = mid
    return lo_


ROUTS = [None, 10.0, 5.0, 2.0, 1.0]
CONT = {}
for ro in ROUTS:
    CONT[ro] = cont_current(ro)
    print("  continuous at 40 C, 48 V, TH1 < 100 C, R_out %s: %.1f A rms" % (ro, CONT[ro]))
put_raw("TabCont", " \\\\\n".join("%s & %s" % ("free air only" if ro is None else "%.0f K/W" % ro,
                                              "%.1f" % CONT[ro] if CONT[ro] > 0 else "0 (see text)")
                                  for ro in ROUTS) + " \\\\")
for ro, nm in ((None, "Free"), (10.0, "Ten"), (5.0, "Five"), (2.0, "Two"), (1.0, "One")):
    put("Cont" + nm, CONT[ro], "%.1f", "A rms continuous, 48 V, 40 C, TH1 < 100 C")
# no phase current: the fixed losses (gate drive, regulators, capacitors, FET output charge) and where node 1 settles
put("PfixedFortyEight", sum(nonfet_run(0.0, V_NOM)), "%.2f", "W, gate drive + regulators + capacitors, 48 V")
put("SsZeroFreeTone", steady(0.0, V_NOM, 1e6, T_AMB)[0], "%.1f", "C, 48 V, no phase current, free air")
put("SsZeroFreeToneTest", steady(0.0, V_NOM, 1e6, T_AMB_TEST)[0], "%.0f", "C, the same from 25 C air")
put("PfixedFetsFortyEight", 6 * sum(p_run_fet(0.0, V_NOM, TJ_LIM)), "%.2f",
    "W, six FETs at no current (output-charge and dead-time terms), 48 V")

# For the record: the same results with the regulator allocation used until 13 Dec 2026 (P_REG_OLD).
REG_OLD = True
for v, vn in ((V_NOM, "FortyEight"), (V_MAX, "Sixty")):
    put("RoutSsThOld" + vn, bisect_rout(lambda r: steady(20.0, v, r, T_AMB)[0] < T_OFF, 0.01, 100), "%.2f",
        "K/W with the old 0.5 W")
    put("RoutSsTjOld" + vn, bisect_rout(lambda r: steady(20.0, v, r, T_AMB)[2] <= TJ_LIM, 0.01, 100), "%.2f")
    put("PoneBoardOld" + vn, loss_row(POINTS[0], v)["board"], "%.1f", "W, P1 board loss, Table A basis")
put("RoutRthreeOld", min(bisect_rout(lambda r: board_sim(I, V_MAB_TEST, r, T_AMB_TEST, stop_th=T_OFF,
                                                         t_end=tm + 1)[0] >= tm, 0.05, 200) for I, tm in MAB_PTS),
    "%.1f")
put("RoutRthreeFortyEightOld", min(bisect_rout(lambda r: board_sim(I, V_NOM, r, T_AMB_TEST, stop_th=T_OFF,
                                                                   t_end=tm + 1)[0] >= tm, 0.05, 200)
                                   for I, tm in MAB_PTS), "%.1f")
for ro, nm in ((None, "Free"), (10.0, "Ten"), (5.0, "Five")):
    put("Cont" + nm + "Old", cont_current(ro), "%.1f")
put("SsZeroFreeToneOld", steady(0.0, V_NOM, 1e6, T_AMB)[0], "%.1f")
REG_OLD = False
# derating curves: current vs time to TH1 = 100 C, from 25 C, 48 V
fig, ax = plt.subplots(figsize=(7.2, 4.4))
cur = np.array([12, 14, 16, 18, 20, 22, 24, 26, 28, 30, 33, 36, 40, 45, 50, 55, 60, 70, 80])
for ro, col in zip(ROUTS, ("k", "tab:red", "tab:orange", "tab:green", "tab:blue")):
    tt = []
    for I in cur:
        tr, _ = board_sim(float(I), V_NOM, ro, T_AMB_TEST, stop_th=T_OFF, t_end=1500, dt=0.25)
        tt.append(tr)
    tt = np.array(tt)
    m = np.isfinite(tt)
    ax.plot(tt[m], cur[m], "-o", ms=3, color=col, label="free air only (%.0f K/W)" % R_free if ro is None
            else "R_out = %.0f K/W to the outside, plus free air" % ro)
ax.plot([p[1] for p in MAB_PTS], [p[0] for p in MAB_PTS], "s", color="purple", ms=7,
        label="MD80, 42 V, published (read by eye)")
ax.set_xscale("log")
ax.set_xlabel("time from 25 °C to TH1 = 100 °C [s]")
ax.set_ylabel("phase current, sinusoidal [A rms]")
ax.set_xlim(2, 1500)
ax.grid(alpha=0.3, which="both")
ax.legend(fontsize=7.5)
ax.set_title("48 V, 50 kHz, IDRIVE 100/100 mA, VGS 10 V, typical switching charges", fontsize=9)
plt.tight_layout()
plt.savefig(os.path.join(FIG, "01_derating.png"), dpi=150)
plt.close()

# =====================================================================================================================
# 9. Thermal vias in the drain tabs
# =====================================================================================================================
print("\n== vias")
VIA_D, VIA_PLATE, VIA_PITCH, VIA_EDGE = 0.30e-3, 20e-6, 1.0e-3, 0.6e-3
nx = int((PAD5_W - 2 * VIA_EDGE) / VIA_PITCH) + 1
ny = int((PAD5_H - 2 * VIA_EDGE) / VIA_PITCH) + 1
NV = nx * ny
L_board = sum(T_DIEL) + cu_all
a_ring = math.pi * ((VIA_D / 2) ** 2 - (VIA_D / 2 - VIA_PLATE) ** 2)
R1v = L_board / (K_CU * a_ring)
R_arr = R1v / NV
R_fr = L_board / (K_FR4 * A_PAD5)
R_novia = R_fr
R_with = 1 / (1 / R_arr + 1 / R_fr)
for nm, val, f in (("ViaD", VIA_D * 1e3, "%.2f"), ("ViaPlate", VIA_PLATE * 1e6, "%.0f"), ("ViaPitch", VIA_PITCH * 1e3, "%.1f"),
                   ("ViaNx", nx, "%d"), ("ViaNy", ny, "%d"), ("ViaN", NV, "%d"), ("Lboard", L_board * 1e3, "%.3f"),
                   ("ViaRing", a_ring * 1e6, "%.4f"), ("ViaRone", R1v, "%.0f"), ("ViaRarr", R_arr, "%.1f"),
                   ("ViaRfr", R_fr, "%.0f"), ("ViaRwith", R_with, "%.1f"), ("ViaRsix", R_with / 6, "%.2f"),
                   ("ViaEdge", VIA_EDGE * 1e3, "%.1f")):
    put(nm, val, f)

# =====================================================================================================================
# 10. Copper current capacity
# =====================================================================================================================
print("\n== copper")


def ipc_width(i, dT, t_m, k=0.048):
    a_mil2 = (i / (k * dT ** 0.44)) ** (1 / 0.725)
    return a_mil2 / (t_m / 25.4e-6) * 25.4e-3     # mm


def ipc_dt(i, w_mm, t_m, k=0.048):
    a = w_mm / 25.4e-3 * (t_m / 25.4e-6)
    return (i / (k * a ** 0.725)) ** (1 / 0.44)


for dT, dn in ((10, "Ten"), (20, "Twenty"), (30, "Thirty")):
    put("IpcWtwo" + dn, ipc_width(I_CONT, dT, 70e-6), "%.1f", "mm, 2 oz, 20 A")
    put("IpcWone" + dn, ipc_width(I_CONT, dT, 35e-6), "%.1f", "mm, 1 oz, 20 A")
# neck widths: the second check's runs and this note's re-measurements (below); every layer is 70 um now (O5)
NECKS = [("VBUS, J1 to Q1/Q3/Q5", 3.0, T_CU["F.Cu"]), ("PHA, Q1 to J10", 4.0, T_CU["F.Cu"]),
         ("PHB, Q3 to J11 (re-measured)", 3.2, T_CU["F.Cu"]), ("PHC, Q5 to J12", 3.0, T_CU["F.Cu"]),
         ("LSA, Q2 to RS1 (20 Dec board)", 2.8, T_CU["In2.Cu"]), ("LSC, Q6 to RS3 (20 Dec board)", 3.2, T_CU["In2.Cu"]),
         ("GND, Q4 to bulk capacitors (20 Dec board)", 1.5, T_CU["In1.Cu"])]
rho_hot = RHO_CU20 * (1 + ALPHA_CU * (100 - 20))
put("RhoHot", rho_hot * 1e8, "%.2f")
rows = []
for lab, w, t_c in NECKS:
    A = w * 1e-3 * t_c
    cells = []
    for I in (I_CONT, RD["I_pk_amp_if_amp"], RD["I_pk_amp_if_rms"]):
        J = I / A
        cells.append(rho_hot * J ** 2 * (w * 1e-3) ** 2 / (8 * K_CU))         # L = w
    rows.append("%s & %.1f & %.0f & %.0f & %.1f & %.1f & %.1f \\\\" % (
        lab, w, t_c * 1e6, ipc_dt(I_CONT, w, t_c), cells[0], cells[1], cells[2]))
    print("  neck %-34s w %.1f mm t %.0f um: IPC long-trace dT at 20 A %.0f K; short neck (L=w) %.1f / %.1f / %.1f K"
          % (lab, w, t_c * 1e6, ipc_dt(I_CONT, w, t_c), *cells))
put_raw("TabNeck", "\n".join(rows))
put("NeckEq", (3.2e-3) ** 2 / (math.pi ** 2 * K_CU / RHO_C_CU) * 1e3, "%.0f", "ms, neck thermal time constant")

# Low-side source copper, phase A (Q2 -> RS1) against phase C (Q6 -> RS3), after the 20 Dec 2026 rebuild (change list
# section 14, D15).
# STUDY: DC copper solve of the board of 22 Dec 2026, before D36, file sha256 51050e2f: every layer on a 0.025 mm grid, sheet
# resistance rho20 / 70 um, via barrels 20 um wall (ASSUMED) joined to each layer at the drill wall, refilled zones;
# source = FET pins 1-3, sink = shunt pad 1, 20 C. The two values bracket how the current enters the pins (all pins at
# one potential / injected evenly).
# The board of 20 Dec 2026 (c99b64d0) gave 0.2608-0.2874 (A) and 0.1628-0.2026 (C) mOhm with the same solver. The FET
# footprint of 22 Dec 2026 (D27) is why it moved: a larger source land, 0.15 mm further from the shunt.
# Until 20 Dec 2026 this held 0.299-0.328 (A) and 0.182-0.218 (C) mOhm for the board at c8ca438, from a solve that
# joined each barrel over the whole via pad. With the barrel joined at the drill, that board gives 0.358-0.388 (A) and
# 0.203-0.242 (C) mOhm, so compare the new values with those.
# Geometry (BOARD, pin 2 centre to shunt pad 1 centre): 5.97 mm on A, 4.82 mm on C; A has 7 transfer vias, C 4.
R_LS_A = (0.2642e-3, 0.3005e-3)         # ohm, Q2 pins 1-3 -> RS1 pad 1
R_LS_C = (0.1642e-3, 0.2129e-3)         # ohm, Q6 pins 1-3 -> RS3 pad 1
R_LS_A_TW = (0.2608e-3, 0.2874e-3)      # ohm, the board of 20 Dec 2026, same solver and contact
R_LS_C_TW = (0.1628e-3, 0.2026e-3)
put("RlsATwLo", R_LS_A_TW[0] * 1e3, "%.3f"); put("RlsATwHi", R_LS_A_TW[1] * 1e3, "%.3f")
put("RlsCTwLo", R_LS_C_TW[0] * 1e3, "%.3f"); put("RlsCTwHi", R_LS_C_TW[1] * 1e3, "%.3f")
R_LS_A_OLD = (0.3581e-3, 0.3879e-3)     # ohm, the board before the rebuild, same solver and contact
R_LS_C_OLD = (0.2033e-3, 0.2418e-3)
put("RlsAOldLo", R_LS_A_OLD[0] * 1e3, "%.3f"); put("RlsAOldHi", R_LS_A_OLD[1] * 1e3, "%.3f")
put("RlsCOldLo", R_LS_C_OLD[0] * 1e3, "%.3f"); put("RlsCOldHi", R_LS_C_OLD[1] * 1e3, "%.3f")
LS_DIST_A, LS_DIST_C = 5.97, 4.82       # mm, source pin 2 to shunt pad 1, centres (BOARD, final board)
K_CU100 = 1 + ALPHA_CU * (100 - 20)     # copper at 100 C
put("LsDistA", LS_DIST_A, "%.2f"); put("LsDistC", LS_DIST_C, "%.2f")
put("RlsALo", R_LS_A[0] * 1e3, "%.3f"); put("RlsAHi", R_LS_A[1] * 1e3, "%.3f")
put("RlsCLo", R_LS_C[0] * 1e3, "%.3f"); put("RlsCHi", R_LS_C[1] * 1e3, "%.3f")
put("RlsRatioLo", min(a / c for a, c in zip(R_LS_A, R_LS_C)), "%.2f")
put("RlsRatioHi", max(a / c for a, c in zip(R_LS_A, R_LS_C)), "%.2f")
put("KcuHundred", K_CU100, "%.4f")
# P = I^2 R k100 with the whole current on the path all the time (an upper bound: in running the low side conducts
# only part of each period); the higher (uniform-injection) resistance of each bracket
for I, nm in ((I_CONT, "Twenty"), (40.0, "Forty")):
    pa, pc = I ** 2 * R_LS_A[1] * K_CU100, I ** 2 * R_LS_C[1] * K_CU100
    put("PlsA" + nm, pa, "%.3f", "W, Q2 -> RS1 copper at %g A, 100 C" % I)
    put("PlsC" + nm, pc, "%.3f", "W, Q6 -> RS3 copper")
    put("PlsDiff" + nm, pa - pc, "%.2f", "W, phase A minus phase C")
put("ElsDiffForty", 2.0 * 40.0 ** 2 * (R_LS_A[1] - R_LS_C[1]) * K_CU100, "%.2f", "J over a 2 s, 40 A event")
# steady-state effect on node 1 at the R_out that holds TH1 under 100 C at 60 V: dT1/dP1 of the linear 2-node network
dT1dP1 = 1 / (G1a + 1 / RO_TH[V_MAX] + G12 * G2a / (G12 + G2a))
put("DtOneDpOne", dT1dP1, "%.2f", "K/W, node 1 per watt into node 1")
put("DtLsDiffTwenty", (I_CONT ** 2 * (R_LS_A[1] - R_LS_C[1]) * K_CU100) * dT1dP1, "%.2f", "K on node 1 at 20 A")
put("LsShareTwenty", 100 * I_CONT ** 2 * (R_LS_A[1] - R_LS_C[1]) * K_CU100 / LOSS[("A", "Pone", V_MAX)]["board"],
    "%.1f", "% of the P1 board loss at 60 V")

# =====================================================================================================================
# 11. Snubbers
# =====================================================================================================================
print("\n== snubber")
C_SN, R_SN = 2.2e-9, 2.2
P_R_RATED, T_R_KNEE, T_R_MAX = 0.75, 70.0, 155.0
for v, vn in ((V_NOM, "FortyEight"), (V_MAX, "Sixty")):
    put("SnubP" + vn, C_SN * v ** 2 * F_PWM, "%.2f", "W per phase")
put("SnubBoardSixty", 3 * C_SN * V_MAX ** 2 * F_PWM, "%.2f")
put("SnubRing", 0.5 * L_LOOP[1] * 80 ** 2 * F_PWM, "%.2f", "W, ring energy at 80 A if all taken by the RC")
put("SnubDerate", P_R_RATED * (T_R_MAX - 100) / (T_R_MAX - T_R_KNEE), "%.2f", "W allowed at 100 C")
f_ring = (73e6, 104e6)
c_par = [1 / ((2 * math.pi * f) ** 2 * L) for f, L in zip(f_ring, (L_LOOP[1], L_LOOP[0]))]
put("CparLo", min(c_par) * 1e12, "%.0f"); put("CparHi", max(c_par) * 1e12, "%.0f")
z0 = [math.sqrt(L / c) for L, c in zip((L_LOOP[1], L_LOOP[0]), c_par)]
put("ZringLo", min(z0), "%.1f"); put("ZringHi", max(z0), "%.1f")
put("SnubPeakOn", dpmax("60V_80A_I150_snub", 1), "%.0f"); put("NoSnubPeakOn", dpmax("60V_80A_I150", 1), "%.0f")
put("SnubPeakOff", dpmax("60V_80A_I150_snub", 0), "%.0f"); put("NoSnubPeakOff", dpmax("60V_80A_I150", 0), "%.0f")
put("SnubPeakOnThree", dpmax("60V_80A_I300_snub", 1), "%.0f")

# =====================================================================================================================
# 12. Gate resistors
# =====================================================================================================================
print("\n== gate resistors")
LG = [("phase A low side (STUDY)", 16.9e-9), ("phase B low side (STUDY)", 18.6e-9), ("phase C low side (STUDY)", 21.7e-9),
      ("longest loop, 31 mm at 1 nH/mm (ASSUMED)", 31e-9)]
Q_T = 0.707
rows = []
rext_need = []
for lab, L in LG:
    z = math.sqrt(L / CISS50)
    need_min = z / Q_T - RG_INT[0]
    need_typ = z / Q_T - RG_INT[1]
    q0 = z / RG_INT[0]
    q22 = z / (2.2 + RG_INT[0])
    rext_need.append(need_min)
    rows.append("%s & %.1f & %.2f & %.1f & %.2f & %.2f & %.2f \\\\" % (lab, L * 1e9, z, q0, need_min, need_typ, q22))
put_raw("TabGate", "\n".join(rows))
put("QtTarget", Q_T, "%.2f")
put("GateDrop", IDRV_P * 2.2, "%.2f", "V across 2.2 ohm at IDRIVEP")
put("GateFreq", 1 / (2 * math.pi * math.sqrt(21.7e-9 * CISS50)) / 1e6, "%.0f", "MHz")
qs = [math.sqrt(L / CISS50) / RG_INT[0] for _, L in LG]
put("QzeroLo", min(qs), "%.1f"); put("QzeroHi", max(qs), "%.1f")

# ---- small derived numbers quoted in the text
inc = []
for pt in POINTS:
    i_ = math.sqrt(2) * pt[3] if pt[2] == "run" else pt[3]
    inc.append(rds(7.5, i_, TJ_LIM) / rds(10.0, i_, TJ_LIM) - 1)
put("VgsIncLo", 100 * min(inc), "%.0f"); put("VgsIncHi", 100 * max(inc), "%.0f")
put("DutyAkSix", 0.5 + RD["motors"]["AK60-6 V3 KV80"]["duty_diff_lr_80A_48V"] / 2, "%.2f")
put("TqgOn", QG[0] / IDRV_P * 1e9, "%.0f")
put("SqrtCut", 100 * (1 - math.sqrt(80 / IF_QRR) / (80 / IF_QRR)), "%.0f")
put("CsnRatioLo", C_SN / max(c_par), "%.1f"); put("CsnRatioHi", C_SN / min(c_par), "%.1f")
ls_rows = [n for n in NECKS if n[0].startswith(("LSA", "LSC", "GND"))]
t_ls = ls_rows[0][2]
put("NeckLsEighty", rho_hot * (RD["I_pk_amp_if_amp"] / (ls_rows[0][1] * 1e-3 * t_ls)) ** 2 * (ls_rows[0][1] * 1e-3) ** 2
    / (8 * K_CU), "%.0f")
put("NeckLsHundredThirteen", rho_hot * (RD["I_pk_amp_if_rms"] / (ls_rows[0][1] * 1e-3 * t_ls)) ** 2
    * (ls_rows[0][1] * 1e-3) ** 2 / (8 * K_CU), "%.0f")
# the same short-neck rise at the derated peak, the 2 s limits with the via arrays (lowest and highest case)
put("NeckIlimLo", rho_hot * (min(ILIM[("vias", d, v)] for d in D_LR for v in (V_NOM, V_MAX)) / t_ls) ** 2
    / (8 * K_CU), "%.1f", "K at the lowest 2 s limit")
put("NeckIlimHi", rho_hot * (max(ILIM[("vias", d, v)] for d in D_LR for v in (V_NOM, V_MAX)) / t_ls) ** 2
    / (8 * K_CU), "%.1f", "K at the highest 2 s limit")
put("NeckTwenty", rho_hot * (I_CONT / t_ls) ** 2 / (8 * K_CU), "%.1f", "K at 20 A, 70 um")
# the same necks on the 35 um inner copper of the first issue, for the record (O5)
put("NeckLsEightyOld", rho_hot * (RD["I_pk_amp_if_amp"] / (35e-6)) ** 2 / (8 * K_CU), "%.0f")
put("NeckLsHundredThirteenOld", rho_hot * (RD["I_pk_amp_if_rms"] / (35e-6)) ** 2 / (8 * K_CU), "%.0f")
put("IpcDtLsaOld", ipc_dt(I_CONT, ls_rows[0][1], 35e-6), "%.0f")
put("IpcDtLsa", ipc_dt(I_CONT, ls_rows[0][1], t_ls), "%.0f")
put("IlimGain", np.mean([ILIM[("vias", d, v)] - ILIM[("built", d, v)] for d in D_LR for v in (V_NOM, V_MAX)]), "%.0f")
put("FdCells", len(np.concatenate([np.linspace(0, R0, 7), R0 + np.geomspace(0.1e-3, R_OUT_FD - R0, 70)])) - 1, "%d")
put("FdRout", R_OUT_FD * 1e3, "%.0f")
put("ThDistCLo", min(th1_d[4:]) * 1e3, "%.0f"); put("ThDistCHi", max(th1_d[4:]) * 1e3, "%.0f")
put("StageDepth", (T_CU["F.Cu"] + T_DIEL[0]) * 1e3, "%.2f")

# TH1 against the FETs in steady state, and holding still against rotating. Redone 24 Dec 2026 (D37) with this script's own
# losses (p_lr's terms at d 0.5 and 150 C) on the influence matrices of the board's heat solve.
# STUDY calc/heat_matrix.json: 1 W in each FET in turn, all copper layers and vias of the board (file sha256 65b37ddf, before D22 and D27; the
# drain tabs are the same), 0.4 / 0.3 / 0.2 mm grids, still air 12 W/m2K, FR4 0.30 W/mK, via wall 20 um (ASSUMED). Key "grid / sink": sink in K/W spread
# over B.Cu under the bridge, or none. Rows Q1-Q6 tab, TH1, board mean. T = T_AMB + Z P + board mean x other losses; junction + RTHJC P.
print("\n== heat solve: TH1, holding still")
with open(os.path.join(HERE, "heat_matrix.json"), encoding="utf-8") as _f:
    HM = json.load(_f)
HS_SINKS, HS_GRIDS = ("3.75", "3.0", "2.5", "2.0", "1.5", "1.0"), ("0.4", "0.3", "0.2")
HI = np.arange(0.0, 60.01, 0.5)                                      # A, table of leg losses
HT = np.linspace(0, 2 * np.pi, 181)[:-1]
HPH = np.stack([np.cos(HT), np.cos(HT - 2 * np.pi / 3), np.cos(HT + 2 * np.pi / 3)])
HA = np.arange(0.5, 60, 0.1)


def hs_table(v, ip, inn, ig):
    """Loss of the hard-switched FET of a leg and of its partner against the leg current (W), 150 C, d 0.5."""
    global IG_K
    IG_K = ig
    cnd = np.array([0.5 * x ** 2 * rds_c(10.0, x, TJ_LIM) for x in HI])
    hard = cnd + F_PWM * np.array([energies(v, x, "typ", ip, inn)["tot"] for x in HI])
    soft = cnd + F_PWM * 2 * t_dd(ip) * np.array([vsd(x) * x for x in HI])
    IG_K = 1.0
    return hard, soft


def hs_power(i, tab):
    h, q = np.interp(np.abs(i), HI, tab[0]), np.interp(np.abs(i), HI, tab[1])
    p = np.zeros((6,) + i.shape[1:])
    p[0::2], p[1::2] = np.where(i >= 0, h, q), np.where(i >= 0, q, h)
    return p


def hs_temps(Z, p, v):
    T = T_AMB + Z @ p + Z[7].mean() * sum(nonfet_run(I_CONT, v))
    return (T[:6] + RTHJC * p).max(0), T[:6].max(0), T[6]


def hs_case(v, sink, ip, inn, ig=1.0):
    """Worst of the grids. Currents are amplitudes; holding = hottest over all rotor angles."""
    tab, out = hs_table(v, ip, inn, ig), []
    for gr in HS_GRIDS:
        Z = np.array(HM[gr + "/" + sink])
        rot = lambda a: hs_temps(Z, hs_power(a * HPH, tab).mean(1), v)
        held = lambda a: hs_temps(Z, hs_power(a * HPH, tab), v)
        r = np.array([rot(a) for a in HA])
        h = np.array([held(a)[0].max() for a in HA])
        at = lambda y, lim: float(np.interp(lim, y, HA))
        x, w = rot(math.sqrt(2) * I_CONT), held(math.sqrt(2) * I_CONT)
        k = int(w[0].argmax())
        out.append(dict(tj=x[0], tab=x[1], th=x[2], htj=w[0][k], hth=w[2][k], i150=at(r[:, 0], TJ_LIM), i175=at(r[:, 0], TJ_ABS), ith=at(r[:, 2], T_OFF),
                        h150=at(h, TJ_LIM), h175=at(h, TJ_ABS), ratio=min(at(h, L) / at(r[:, 0], L) for L in (125.0, TJ_LIM)),
                        gheld=max(((q[1] - q[2]).max() / a) for a in (5, 10, 15, 20) for q in (held(a),)),
                        gturn=max((q[1] - q[2]) / (0.95 * a) for a in (8, 17, 28.3) for q in (rot(a),))))
    lo = ("i150", "i175", "ith", "h150", "h175", "ratio")
    return {k: (min if k in lo else max)(o[k] for o in out) for k in out[0]}


HS = {}
for tag, ip, inn, ig in (("old", IDRV_P_OLD, IDRV_N_OLD, 1.0), ("new", IDRV_P, IDRV_N, 1.0), ("low", IDRV_P, IDRV_N, 1 - IG_TOL)):
    for v in (V_NOM, V_MAX):
        for sk in HS_SINKS:
            HS[(tag, v, sk)] = c_ = hs_case(v, sk, ip, inn, ig)
            print("  %s %2.0f V sink %-4s K/W: 20 A rms Tj %.0f TH1 %.0f | A rms at Tj 150 %.1f, at TH1 100 %.1f | hold/turn %.3f | "
                  "gap/I held %.2f, turning %.2f | held 28.3 A Tj %.0f" % (tag, v, sk, c_["tj"], c_["th"], c_["i150"] / math.sqrt(2),
                                                                      c_["ith"] / math.sqrt(2), c_["ratio"], c_["gheld"], c_["gturn"], c_["htj"]))
# largest solved sink with which 20 A rms turning meets, at 48 and 60 V: Tj <= 150 C, Tj <= 175 C with the gate current low, TH1 < 100 C
SINK_OK = next(sk for sk in HS_SINKS if all(HS[("new", v, sk)]["tj"] <= TJ_LIM and HS[("new", v, sk)]["th"] < T_OFF
                                            and HS[("low", v, sk)]["tj"] <= TJ_ABS for v in (V_NOM, V_MAX)))
put("SinkOk", float(SINK_OK), "%.1f", "K/W, largest solved sink that carries 20 A rms")
HX = [HS[("new", v, SINK_OK)] for v in (V_NOM, V_MAX)]
put("ThLowSink", max(h["tab"] - h["th"] for h in HX), "%.0f", "K, hottest tab above TH1, turning at 20 A rms, that sink")
put("ThSinkLo", min(h["th"] for h in HX), "%.0f", "C, TH1 turning at 20 A rms"); put("ThSinkHi", max(h["th"] for h in HX), "%.0f")
put("TjSinkLo", min(h["tj"] for h in HX), "%.0f", "C, junction turning at 20 A rms"); put("TjSinkHi", max(h["tj"] for h in HX), "%.0f")
put("TjSinkLow", max(HS[("low", v, SINK_OK)]["tj"] for v in (V_NOM, V_MAX)), "%.0f", "C, gate current low")
put("HoldTjLo", min(h["htj"] for h in HX), "%.0f", "C, junction, holding 28.3 A"); put("HoldTjHi", max(h["htj"] for h in HX), "%.0f")
put("HoldThLo", min(h["hth"] for h in HX), "%.0f", "C, TH1 at the same time"); put("HoldThHi", max(h["hth"] for h in HX), "%.0f")
put("HoldIlow", min(h["h150"] for h in HX), "%.1f", "A, lowest holding current that reaches 150 C")
for v, vn in ((V_NOM, "FortyEight"), (V_MAX, "Sixty")):       # the sink the record used until D37, old against new
    for tag, tn in (("old", "Old"), ("new", "New"), ("low", "Low")):
        h = HS[(tag, v, "3.75")]
        put("Hs" + tn + "Tj" + vn, h["tj"], "%.0f", "C, 20 A rms, 3.75 K/W"); put("Hs" + tn + "Th" + vn, h["th"], "%.0f")
        put("Hs" + tn + "Icont" + vn, min(h["i150"], h["ith"]) / math.sqrt(2), "%.1f", "A rms turning, Tj 150 and TH1 100, 3.75 K/W")
    put("HsThree" + vn, HS[("new", v, "3.0")]["tj"], "%.0f", "C, 20 A rms, 3.0 K/W: against the two-node model")
    put("HsThreeOld" + vn, HS[("old", v, "3.0")]["tj"], "%.0f")
    put("NodeThree" + vn, steady(20.0, v, 3.0, T_AMB)[2], "%.0f", "C, two-node model, 3.0 K/W")
# largest continuous setting (amplitude) by sink: turning Tj 150, Tj 175 with the gate current low, TH1 100
put_raw("TabSink", "\n".join("%s & %s \\\\" % (sk, " & ".join("%.1f & %.1f & %.0f" % (
    min(HS[("new", v, sk)]["i150"], HS[("low", v, sk)]["i175"], HS[("new", v, sk)]["ith"]) / math.sqrt(2),
    min(HS[("new", v, sk)]["i150"], HS[("low", v, sk)]["i175"], HS[("new", v, sk)]["ith"]), HS[("new", v, sk)]["tj"])
    for v in (V_NOM, V_MAX))) for sk in HS_SINKS))
_new = [HS[("new", v, sk)]["ratio"] for v in (V_NOM, V_MAX) for sk in HS_SINKS]
_low = [HS[("low", v, sk)]["ratio"] for v in (V_NOM, V_MAX) for sk in HS_SINKS]
_old = [HS[("old", v, sk)]["ratio"] for v in (V_NOM, V_MAX) for sk in HS_SINKS]
put("HoldRatLo", min(_new), "%.3f", "holding / turning current for the same junction, all sinks"); put("HoldRatHi", max(_new), "%.3f")
put("HoldRatLowIg", min(_low), "%.3f", "the same, gate current low"); put("HoldRatOld", min(_old), "%.3f", "the same, 150/300 mA")
K_HOLD = math.floor(min(_new + _low) * 20) / 20    # rule: the smallest solved ratio, gate current low included, rounded down to 0.05
put("Khold", K_HOLD, "%.2f"); put("IholdMax", K_HOLD * math.sqrt(2) * I_CONT, "%.1f", "A, at the 20 A rms setting")
put("HoldAtMaxTj", max(float(np.interp(K_HOLD * math.sqrt(2) * I_CONT, HA, [
    hs_temps(np.array(HM[g_ + "/" + SINK_OK]), hs_power(a * HPH, tb), V_MAX)[0].max() for a in HA])) for tb in (hs_table(V_MAX, IDRV_P, IDRV_N, 1.0),)
    for g_ in HS_GRIDS), "%.0f", "C, junction at that current, 60 V")
# firmware constants of the leg heat estimate: h = K_ABS LP|i| + K_DC |LP i|, turning 0.95 I, holding I / K_HOLD
LEG_ABS, LEG_DC = 0.95 * math.pi / 2, 1 / K_HOLD - 0.95 * math.pi / 2
put("LegAbs", LEG_ABS, "%.7f"); put("LegDc", LEG_DC, "%.7f")
# TH1 below the hottest tab per ampere of h
for tag, tn in (("old", "Old"), ("new", "New"), ("low", "Low")):
    gh = max(HS[(tag, v, sk)]["gheld"] for v in (V_NOM, V_MAX) for sk in HS_SINKS)
    gt = max(HS[(tag, v, sk)]["gturn"] for v in (V_NOM, V_MAX) for sk in HS_SINKS)
    put("GapHeldI" + tn, gh, "%.2f", "K per A held"); put("GapHeld" + tn, gh * K_HOLD, "%.2f", "K per A of h"); put("GapTurn" + tn, gt, "%.2f")
GAP = math.ceil(float(MAC["psGapHeldLow"]) * 10) / 10
put("GapSet", GAP, "%.1f", "K/A, firmware: largest with the gate current low, rounded up")
assert GAP >= float(MAC["psGapTurnLow"]) and LEG_DC > 0
# without a sink (5 A amplitude)
_z = [hs_temps(np.array(HM[g_ + "/none"]), hs_power(5.0 * HPH, hs_table(v, IDRV_P, IDRV_N, 1.0)).mean(1), v) for g_ in HS_GRIDS for v in (V_NOM, V_MAX)]
put("ThLowFree", max(q[1] - q[2] for q in _z), "%.0f", "K, hottest tab above TH1 without a sink, 5 A amplitude")

# low-bus mode, 38 kHz (block 02's limits: R of the hot high side at the lowest gate voltage, command 0.62 of the clamp)
_B2 = _macros("02_numbers.tex")
I_LB = max(math.floor(x) for x in ILIM.values()) * float(_B2["gdDerateBusW"])    # as blocks 04 and 02 form it
R_LB = float(_B2["gdRhotLb"]) * 1e-3
F_LB, V_LB = 38e3, float(_B2["gdVlbSw"])
p_lb = 0.9 * I_LB ** 2 * R_LB + F_LB * energies(V_LB, I_LB)["tot"]
p_ref = sum(p_lr(PK_BASE[V_NOM], V_NOM, TJ_LIM, 0.9, "act"))
put("LbHot", p_lb, "%.1f", "W, hot FET held at the low-bus limit, top of its bus range, gate voltage of a 12 V bus")
put("LbRef", p_ref, "%.1f", "W, hot FET at the 48 V 2 s limit"); put("LbI", I_LB, "%.1f"); put("LbV", V_LB, "%.0f")
put("LbSw", F_LB * energies(V_LB, I_LB)["tot"], "%.1f", "W switching part")
assert p_lb < p_ref, "low-bus limit hotter than the 48 V limit"
put("IcontAmp", math.sqrt(2) * I_CONT, "%.1f", "A amplitude")

# =====================================================================================================================
# write macros
# =====================================================================================================================
with open(os.path.join(OUT, "01_numbers.tex"), "w", encoding="utf-8") as f:
    f.write("% written by docs/design/calc/b01_power_stage.py; do not edit\n")
    for k, v in MAC.items():
        f.write("\\newcommand{\\%s}{%s}\n" % (k, v))
print("\nwrote", os.path.join(OUT, "01_numbers.tex"), len(MAC), "macros")
