"""Block 05: the gate-drive rail buck (U1, TI LM5017) from the 12-60 V bus.

Run: python -X utf8 docs/design/calc/b05_supply_12v.py
Prints every number in docs/design/tex/05_supply_12v.tex and writes calc/out/05_numbers.tex (LaTeX macros, prefix
\\bk) plus the figures tex/fig/05_*.png. Inputs are tagged in the note; the source of each constant is given here.

Main source: TI LM5017 datasheet SNVS783K (Aug 2021), cited below as DS with page / table / equation.
"""
import json
import math
import os

import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
OUTD = os.path.join(HERE, "out")
FIGD = os.path.join(HERE, "..", "tex", "fig")
os.makedirs(OUTD, exist_ok=True)
os.makedirs(FIGD, exist_ok=True)
REQ = json.load(open(os.path.join(OUTD, "requirements.json"), encoding="utf-8"))["inputs"]

M = {}


def put(name, value, fmt="%.2f"):
    """Store a macro \\bk<name>; name must be letters only (TeX)."""
    assert name.isalpha(), name
    s = fmt % value if not isinstance(value, str) else value
    M["bk" + name] = s
    print("%-26s %s" % ("bk" + name, s))
    return value


def section(t):
    print("\n==== " + t)


# =====================================================================================================================
section("inputs")
VBUS_MIN = REQ["V_bus_min"]["value"]          # 12 V, DECISION
VBUS_NOM = REQ["V_bus_nom"]["value"]          # 48 V, PUBLISHED
VBUS_MAX = REQ["V_bus_max"]["value"]          # 60 V, PUBLISHED
F_PWM = REQ["f_pwm"]["value"]                 # 50 kHz, STUDY
T_AMB = REQ["T_amb_max"]["value"]             # 40 C, ASSUMED
I_AUX5 = REQ["I_aux_5V"]["value"]             # 0.15 A, PUBLISHED
V_TVS = 96.8                                  # Littelfuse 5.0SMDJ60A VC at 51.6 A (design.py line 82; datasheet rev 07/02/26 v.4)
put("Vbmin", VBUS_MIN, "%.0f"); put("Vbnom", VBUS_NOM, "%.0f"); put("Vbmax", VBUS_MAX, "%.0f")
put("Vtvs", V_TVS, "%.1f"); put("Tamb", T_AMB, "%.0f"); put("fpwm", F_PWM / 1e3, "%.0f")

# ---- LM5017, SNVS783K
VREF = (1.200, 1.225, 1.250)        # V, Table 6.5 p.5, FB regulation level
IFB = 60e-9                         # A, FB bias current, Table 6.5 p.5 (one value given)
VFB_OV = 1.62                       # V, FB over-voltage threshold, Table 6.5 p.5
ILIM = (0.70, 1.02, 1.30)           # A, current limit threshold, Table 6.5 p.5
T_RES = 150e-9                      # s, current-limit response time, Table 6.5 p.5
RDS1 = (0.8, 1.8)                   # ohm typ/max, buck switch, Table 6.5 p.5
RDS2 = (0.45, 1.0)                  # ohm typ/max, sync switch, Table 6.5 p.5
VCC_REG = (6.25, 7.6, 8.55)         # V, VCC regulator, Table 6.5 p.5
VCC_ABS = 13.0                      # V, VCC to RTN abs max, Table 6.1 p.4
VIN_ABS = 100.0                     # V, VIN to RTN abs max, Table 6.1 p.4
I_OP = 1.75e-3                      # A, IIN operating, non-switching, Table 6.5 p.5 (one value)
I_VCC_HF = 7e-3                     # A, "VCC regulator may supply up to 7 mA" at 48 V, high frequency, Sec. 7.3.2 p.11
VUV = (1.19, 1.225, 1.26)           # V, UVLO threshold rising, Table 6.5 p.5
IHYS = (10e-6, 20e-6, 29e-6)        # A, UVLO hysteresis current, Table 6.5 p.5
TOFF_MIN_TYP = 144e-9               # s, minimum off-timer, Table 6.6 p.6 (single value)
TOFF_MIN_DES = 200e-9               # s, value TI uses for TOFF(MIN) in eq. 10, p.16
TON_MIN = 100e-9                    # s, minimum recommended on-time at max VIN, pin table p.3 and Sec. 7.3.5
DFB_MIN = 25e-3                     # V, minimum ripple at FB, Sec. 7.3.1 p.10 and Table 7-1 eq. 7
THETA_JA = 41.1                     # C/W, DDA package, Table 6.4 p.4
TJ_MAX = 125.0                      # C, recommended operating junction, Table 6.3 p.4
K_EQ1 = 9e-11                       # eq. 1 / eq. 12 constant
# tON test points, Table 6.6 p.5: (VIN, RON, min, typ, max) -> K = tON VIN / RON
TON_TAB = [(10, 250e3, 1880e-9, 3200e-9, 4425e-9), (32, 100e3, 270e-9, 350e-9, 460e-9),
           (48, 100e3, 188e-9, 250e-9, 336e-9), (75, 250e3, 250e-9, 370e-9, 500e-9)]
KV = np.array([r[0] for r in TON_TAB], float)
KTAB = np.array([[r[c] * r[0] / r[1] for r in TON_TAB] for c in (2, 3, 4)])  # rows min, typ, max
for j, r in enumerate(TON_TAB):
    nm = ["Ka", "Kb", "Kc", "Kd"][j]
    put(nm + "min", KTAB[0, j] * 1e10, "%.2f"); put(nm + "typ", KTAB[1, j] * 1e10, "%.2f")
    put(nm + "max", KTAB[2, j] * 1e10, "%.2f")


def K(vin, c):
    """On-time constant at VIN, corner c = 0 min, 1 typ, 2 max (linear in VIN between test points, held outside)."""
    return float(np.interp(vin, KV, KTAB[c]))


put("Ksixtymin", K(60, 0) * 1e10); put("Ksixtytyp", K(60, 1) * 1e10); put("Ksixtymax", K(60, 2) * 1e10)

# ---- L1 Wurth 74438356220 (WE-MAPI 4020), datasheet rev 003.002, 2026-09-01
L_NOM, L_TOL = 22e-6, 0.20
RDC = (0.250, 0.280)                # ohm typ/max at 20 C
ISAT10, ISAT30, IRP = 1.1, 2.45, 1.85
L_VOP = 80.0                        # V, operating voltage DC max
CU_HOT = 1 + 0.00393 * (100 - 20)   # copper resistance at a 100 C winding, ASSUMED winding temperature
# L(I)/L(0), traced from the vector curve on datasheet page 2 (script trace in the scratch folder; linear axes)
LI_I = [0.0, 0.5, 0.7, 1.0, 1.1, 1.3, 1.5, 1.8, 2.0, 2.45]
LI_F = [1.000, 0.962, 0.941, 0.909, 0.898, 0.873, 0.847, 0.805, 0.774, 0.695]


OLD = dict(name="WE 74438356220", L=L_NOM, tol=L_TOL, rdc=RDC, I=LI_I, F=LI_F, isat=ISAT10, irp=IRP)
# ---- first pick for the larger L1 (owner decision D4, 11 Dec 2026): Eaton SDCHA1V8040-101-R. Replaced by the
# Panasonic part below (D12, 11 Dec 2026) because it fails Eaton's 20 V rated voltage and reaches Isat in current
# limit. Kept for the record and as the curve family of the 82 uH and 68 uH comparison cases.
# Eaton Technical Data ELX1097 (effective December 2022), downloaded 11 Dec 2026 from
#   https://www.eaton.com/content/dam/eaton/products/electronic-components/resources/data-sheet/
#   eaton-sdcha1v80-automotive-semi-shielded-power-inductor-data-sheet-elx1097-en.pdf
#   sha256 3ae6a4d98f2cc2f06a80f694fc13f33e67dc0e084badc988b37b40c5467d6b56 (1 684 407 bytes, 11 pages)
# p.2 table: OCL 100 uH +/-20 % (100 kHz, 1 Vrms, 0 A, 25 C, note 1); FLL min 56 uH at Isat (note 2);
#   Irms 1.2 A (DC for ~40 C rise, note 3); Isat 1.45 A (peak for ~30 % max roll-off at 25 C, note 4);
#   DCR 300 mohm +/-20 % at 25 C -> typ 0.300, max 0.360 ohm; note 6: "rated operating voltage (across inductor)
#   20 V ref."; p.1: operating -55..+125 C (ambient plus self-rise); p.3: A = B = 8.0 +/-0.3, C (height) 3.7 +/-0.3
#   (4.0 max) mm, land pattern L 8.5 (outer), G 2.8 (gap), H 6.6 (pad width) mm.
# L(I)/L(0): traced from the raster curve on p.7 ("SDCHA1V8040-101-R", typical part; linear axes 0-1.6 A, 0-120 uH;
#   axis grid located by pixel, curve read every 0.1-0.2 A; scratch script trace101.py). The curve ends at 1.6 A;
#   the 2.0 A point (0.40) is ASSUMED, kept from the first issue (steeper than the curve's last slope).
#   The same ratio is applied to the -20 % part: 80 uH x 0.70 = 56 uH at Isat, Eaton's FLL minimum.
EATON = dict(name="Eaton SDCHA1V8040-101-R", L=100e-6, tol=0.20, rdc=(0.30, 0.36),
             I=[0.0, 0.2, 0.4, 0.6, 0.8, 1.0, 1.2, 1.3, 1.4, 1.45, 1.5, 1.6, 2.0],
             F=[1.0, 0.994, 0.968, 0.936, 0.889, 0.831, 0.771, 0.739, 0.709, 0.693, 0.677, 0.649, 0.40],
             isat=1.45, irp=1.2, vrated=20.0)
# SDCHA1V8040-820-R, same p.2 table (82 uH, Irms 1.4 A, Isat 1.6 A, DCR 230 mohm +/-20 %) and p.7 curve (0-1.8 A)
ALT82 = dict(EATON, name="Eaton SDCHA1V8040-820-R", L=82e-6, rdc=(0.23, 0.276), isat=1.6, irp=1.4,
             I=[0.0, 0.2, 0.4, 0.6, 0.8, 1.0, 1.2, 1.4, 1.6, 1.8, 2.2],
             F=[1.0, 1.0, 0.985, 0.960, 0.921, 0.872, 0.817, 0.757, 0.694, 0.633, 0.40])
L68 = dict(EATON, name="68 uH (test)", L=68e-6)
# ---- L1 as approved (D12, owner 11 Dec 2026): Panasonic ETQ-P4M101KVC (PCC-M1040M-LP, metal composite, AEC-Q200).
# Panasonic "Power Choke Coil for Automotive, LP series" AGL0000C63 (dated 1-Jul-26 on its pages), downloaded
# 11 Dec 2026 from https://industrial.panasonic.com/cdbs/www-data/pdf/AGL0000/AGL0000C63.pdf
#   sha256 3181caa00e4f342cbcccd4adabed32e007abd62172fe56d5eab0e52c58b53ee2 (15 pages)
# p.8 table, ETQP4M101KVC: L0 100.0 uH +/-20 % at 100 kHz (*1); DCR at 20 C 242.0 typ (266.20 max) mohm, +/-10 %;
#   rated current 2.5 A (dT 40 K, high-dissipation board, *2) / 2.0 A (dT 40 K, 4-layer FR4 1.6 mm, *3);
#   3.5 A at dL = -30 % (*4, "saturation rated current"); size 10.0 x 10.7 x 4.0 mm.
# p.1: operating voltage 80 V0-p max; operating -55..+170 C including self-heating (Tc).
# p.10: 10.7 +/-0.4 (terminal axis) x 10.0 +/-0.4 mm, 4.0 max height; p.11: land pattern; p.15: no pattern or via
#   under the body (MC series).
# L(I)/L(0): traced from the curve on p.8 ("ETQP4M101KVC", typical part; the curve is a raster image over a vector
#   grid 0-7 A / 0-120 uH; grid located in a 600 dpi render, curve read by colour). Normalised to its 0 A value
#   (99.7 uH). Curve reaches 69.4 % at 3.5 A, matching *4. The same ratio is applied to the -20 % part.
NEW = dict(name="Panasonic ETQ-P4M101KVC", L=100e-6, tol=0.20, rdc=(0.242, 0.2662),
           I=[0.0, 0.2, 0.4, 0.6, 0.7, 0.8, 1.0, 1.2, 1.3, 1.4, 1.5, 1.6, 1.8, 2.0, 2.5, 3.0, 3.5, 4.0],
           F=[1.0, 0.995, 0.988, 0.982, 0.977, 0.971, 0.963, 0.945, 0.932, 0.924, 0.911, 0.902, 0.877, 0.856,
              0.797, 0.746, 0.696, 0.658],
           isat=3.5, irp=2.0, vrated=80.0)


def lfac(i, ind=None):
    ind = ind or NEW
    return float(np.interp(abs(i), ind["I"], ind["F"]))


put("Lnom", L_NOM * 1e6, "%.0f"); put("Lmin", L_NOM * (1 - L_TOL) * 1e6, "%.1f")
put("Lnewnom", NEW["L"] * 1e6, "%.0f"); put("Lnewmin", NEW["L"] * 0.8 * 1e6, "%.0f")
put("Rdcnew", NEW["rdc"][1] * 1e3, "%.0f"); put("Rdcnewhot", NEW["rdc"][1] * CU_HOT * 1e3, "%.0f")
put("Isatnew", NEW["isat"], "%.2f"); put("Irpnew", NEW["irp"], "%.1f")
put("Rdcnewtyp", NEW["rdc"][0] * 1e3, "%.0f"); put("Vratednew", NEW["vrated"], "%.0f")
put("Lfacnewpsevn", lfac(0.7) * 100, "%.0f"); put("Lfacnewone", lfac(1.0) * 100, "%.0f")
put("Lfacnewonethree", lfac(1.3) * 100, "%.0f"); put("Lfacnewsat", lfac(NEW["isat"]) * 100, "%.0f")
put("Lfllnew", NEW["L"] * (1 - NEW["tol"]) * lfac(NEW["isat"]) * 1e6, "%.0f")
put("Rdctyp", RDC[0] * 1e3, "%.0f"); put("Rdcmax", RDC[1] * 1e3, "%.0f"); put("Rdchot", RDC[1] * CU_HOT * 1e3, "%.0f")
put("CuHot", CU_HOT, "%.2f")
put("Lfaconethree", lfac(1.3, OLD) * 100, "%.0f"); put("Lfacpsevn", lfac(0.7, OLD) * 100, "%.0f")

# ---- MLCC DC bias, Samsung web datasheets (weblib.samsungsem.com, read 11 Dec 2026), delta C in % at 25 C.
# Own part where Samsung makes it; same size/voltage/dielectric Samsung part as a proxy otherwise (ASSUMED proxy).
DCB_V = [0, 7.6, 8, 10, 11, 12, 13, 14, 15, 16, 17, 18]
DCB = {
    "CL31B106KLHNNN": [0, -32.1, -34.83, -45.59, -49.59, -53.54, -57.22, -60.59, -63.56, -66.12, -68.26, -70.19],
    "CL32B226KAJNNN": [0, -38.9, -41.45, -51.94, -55.68, -59.34, -62.74, -65.83, -68.53, -70.84, -72.68, -74.25],
    "CL21B106KAYQNN": [0, -56.9, -58.84, -67.47, -70.79, -73.64, -76.11, -78.28, -80.14, -81.72, -83.09, -84.30],
    "CL10B105KA8NNN": [0, -31.6, -33.87, -43.79, -47.81, -51.82, -55.61, -59.09, -62.17, -64.84, -67.02, -68.92],
}
DCB_HV_V = [0, 7.6, 12, 24, 48, 60, 80, 96]
DCB_HV = {"CL31B225KCHSNN": [0, -4.31, -10.94, -30.61, -62.56, -71.38, -79.82, -83.92],
          "CL10B104KC8NNN": [0, -1.86, -6.97, -25.50, -59.21, -67.85, -77.40, -83.20]}
# the 7.6 V entries of DCB are interpolated between 0 and 8 V from the same curves


def dcb(part, v):
    if part in DCB:
        return 1 + float(np.interp(v, DCB_V, DCB[part])) / 100
    return 1 + float(np.interp(v, DCB_HV_V, DCB_HV[part])) / 100


X7R_T = 0.85                         # -15 % X7R temperature limit (EIA X7R definition)

# ---- DRV8353F (TI SLVSFV1B) and ISC022N10NM6 (Infineon rev 2.1)
I_VM_Q = (8.5e-3, 13e-3)             # A, IVM operating, Table 7.5 p.8
VM_REC_MIN = 9.0                     # V, recommended VM min, Table 7.3 p.7
VM_UV_FALL_MAX = 8.8                 # V, VM UVLO falling max (DRV835xF), Table 7.5 protection circuits
VM_UV_RISE_MAX = 9.0
QG10 = (73e-9, 91e-9)                # C, Qg 0-10 V typ/max, ISC022N10NM6 Table 6
QGS, QGD, VPL = (24e-9, 32e-9), (11.9e-9, 18e-9), 4.4
VG_DRV = 12.0                        # V, highest gate swing (VGSH/VGSL max at VM 15 V: 12 / 12.5 V), Table 7.5 p.9
put("QgTentyp", QG10[0] * 1e9, "%.0f"); put("QgTenmax", QG10[1] * 1e9, "%.0f")


def qg(vg, c):
    slope = (QG10[c] - QGS[c] - QGD[c]) / (10 - VPL)
    return QG10[c] + (vg - 10) * slope


QGV = (qg(VG_DRV, 0), qg(VG_DRV, 1))
put("Qgtwtyp", QGV[0] * 1e9, "%.0f"); put("Qgtwmax", QGV[1] * 1e9, "%.0f")
put("Qgslope", (QG10[1] - QGS[1] - QGD[1]) / (10 - VPL) * 1e9, "%.1f")

# ---- the 5 V buck U2 and its loads (block 06 owns them and is replacing the TPS62163 with a >= 28 V part,
# DECISION 11 Dec 2026). The TPS62163 UVLO (TI SLVSAM2E) is kept as an early, conservative start for the model.
TPS_VIN_MAX, TPS_VIN_ABS = 17.0, 20.0
TPS_UVLO_ON = 2.7 + 0.18
I_CAN = 70e-3                        # A, TCAN1044AEV ICC dominant max, RL 60 ohm (TI SLLSFN9 Table 6.5)
ETA5 = 0.85                          # 5 V buck efficiency, ASSUMED (block 06)
# The +5V load is block 06's (calc/out/06_numbers.tex: its +3V3 / +3V3A load table with 20 % margin, the LDO's ground
# current, CAN dominant and AUX 150 mA). build.sh runs block 05 before 06, so run the calcs twice after a block 06
# change. Until the Codex review (12 Dec 2026) this block used its own 150 + 70 + 150 = 370 mA.
_B6 = dict(__import__("re").findall(r"\\newcommand\{\\([A-Za-z]+)\}\{([^{}]*)\}",
                                    open(os.path.join(OUTD, "06_numbers.tex"), encoding="utf-8").read()))
I5 = float(_B6["rlIfive"]) * 1e-3          # A, normal design current
I5_WORST = float(_B6["rlIfiveW"]) * 1e-3   # A, CAN bus fault and AUX at the TPS2552's top (306 mA)
I_AKS = 0.193                              # A, AksIM-2 on AUX (decision D9, block 08), in place of the 150 mA
I_3V3 = I5 - I_AUX5 - I_CAN                # A, what the 3.3 V side takes from +5V (block 06)
P5 = 5.0 * I5
P5IN = P5 / ETA5
put("Ican", I_CAN * 1e3, "%.0f"); put("Ithree", I_3V3 * 1e3, "%.0f"); put("Ifive", I5 * 1e3, "%.0f")
put("Pfive", P5, "%.2f"); put("etafive", ETA5 * 100, "%.0f"); put("Pfivein", P5IN, "%.2f")

# ---- gate-drive (VM) current
I_GATE = (6 * QGV[0] * F_PWM, 6 * QGV[1] * F_PWM)
I_VGLS = (3 * QGV[0] * F_PWM, 3 * QGV[1] * F_PWM)
I_VCP = I_VGLS
I_VM_TYP = I_VM_Q[0] + I_VGLS[0] + 1 * I_VCP[0]
I_VM_MAX = I_VM_Q[1] + I_VGLS[1] + 2 * I_VCP[1]
put("Igatetyp", I_GATE[0] * 1e3, "%.1f"); put("Igatemax", I_GATE[1] * 1e3, "%.1f")
put("Ivglsmax", I_VGLS[1] * 1e3, "%.1f"); put("Ivmtyp", I_VM_TYP * 1e3, "%.0f"); put("Ivmmax", I_VM_MAX * 1e3, "%.0f")


def i_load(v, r_div=600e3):
    """Worst-case rail load at rail voltage v: VM bound + 5 V buck input (constant power) + feedback divider."""
    return I_VM_MAX + P5IN / v + v / r_div


# ---- board values, tools/design.py at 85cb311 (line numbers in the note)
TODAY = dict(RON=178e3, R6=422e3, R7=49.9e3, RR=56.2e3, CR=3.3e-9, CAC=100e-9, C10="CL32B226KAJNNN", C10NOM=22e-6,
             R3=100e3, R4=12.7e3)
put("RonToday", 178, "%.0f"); put("RsixToday", 422, "%.0f"); put("RsevToday", 49.9, "%.1f")
put("RrToday", 56.2, "%.1f")

E96 = [1.00, 1.02, 1.05, 1.07, 1.10, 1.13, 1.15, 1.18, 1.21, 1.24, 1.27, 1.30, 1.33, 1.37, 1.40, 1.43, 1.47, 1.50,
       1.54, 1.58, 1.62, 1.65, 1.69, 1.74, 1.78, 1.82, 1.87, 1.91, 1.96, 2.00, 2.05, 2.10, 2.15, 2.21, 2.26, 2.32, 2.37,
       2.43, 2.49, 2.55, 2.61, 2.67, 2.74, 2.80, 2.87, 2.94, 3.01, 3.09, 3.16, 3.24, 3.32, 3.40, 3.48, 3.57, 3.65, 3.74,
       3.83, 3.92, 4.02, 4.12, 4.22, 4.32, 4.42, 4.53, 4.64, 4.75, 4.87, 4.99, 5.11, 5.23, 5.36, 5.49, 5.62, 5.76, 5.90,
       6.04, 6.19, 6.34, 6.49, 6.65, 6.81, 6.98, 7.15, 7.32, 7.50, 7.68, 7.87, 8.06, 8.25, 8.45, 8.66, 8.87, 9.09, 9.31,
       9.53, 9.76]
E96ALL = sorted(m * 10 ** e for e in range(3, 7) for m in E96)

# =====================================================================================================================
# converter model


def lmin_at(i, ind=None):
    ind = ind or NEW
    return ind["L"] * (1 - ind["tol"]) * lfac(i, ind)


def dfb(vin, vout, k, ron, rr, cr):
    """Type-3 injected FB ripple, p-p: integral of (VIN-VOUT)/Rr over tON on Cr (DS Table 7-1 eq. 7 rearranged)."""
    return max(vin - vout, 0) * (k * ron / vin) / (rr * cr)


def dropout(vin, ron, worst=True, i_fn=i_load, ind=None):
    """Highest rail voltage the converter can make at VIN (max duty from the minimum off-time)."""
    c = 0 if worst else 1
    toff = TOFF_MIN_DES if worst else TOFF_MIN_TYP
    r1, r2 = (RDS1[1], RDS2[1]) if worst else (RDS1[0], RDS2[0])
    ind = ind or NEW
    rl = ind["rdc"][1] * CU_HOT if worst else ind["rdc"][0]
    ton = K(vin, c) * ron / vin
    d = ton / (ton + toff)
    v = d * vin
    for _ in range(40):
        v = d * vin - i_fn(v) * (d * r1 + (1 - d) * r2 + rl)
    return v, d, ton


class Design:
    def __init__(self, name, ron, r6, r7, rr, cr, vm_req=None, c10="CL31B106KLHNNN", c10nom=10e-6, tol=0.001,
                 ind=None):
        self.ind = ind or NEW
        self.name, self.ron, self.r6, self.r7, self.rr, self.cr = name, ron, r6, r7, rr, cr
        self.c10, self.c10nom, self.tol = c10, c10nom, tol
        g = 1 + r6 / r7
        self.g = (1 + r6 * (1 - tol) / (r7 * (1 + tol)), g, 1 + r6 * (1 + tol) / (r7 * (1 - tol)))
        self.rrcr = (rr * cr * 0.99 * 0.95, rr * cr, rr * cr * 1.01 * 1.05)   # 1 % Rr, 5 % C0G Cr
        self.vm_req = vm_req
        self.solve()

    def vout(self, vin, c):
        """Regulated output at VIN, corner c (0 low, 1 typ, 2 high): (VREF + dFB/2) G -/+ IFB R6."""
        v = VREF[c] * self.g[c]
        kc = {0: 0, 1: 1, 2: 2}[c]
        rc = {0: 2, 1: 1, 2: 0}[c]           # low corner: largest Rr Cr (least ripple)
        for _ in range(30):
            d = max(vin - v, 0) * K(vin, kc) * self.ron / vin / self.rrcr[rc]
            v = (VREF[c] + d / 2) * self.g[c] + (-1, 0, 1)[c] * IFB * self.r6
        return v, d

    def solve(self):
        vins = np.linspace(14, VBUS_MAX, 461)
        self.vnom48, self.dfb48 = self.vout(VBUS_NOM, 1)
        # low corner over the regulating range: find VIN_ok first (worst unit reaches its own low setpoint)
        vlo_guess = self.vout(VBUS_MAX, 0)[0]
        req = self.vm_req if self.vm_req else vlo_guess
        self.vin_ok = self.vin_for(req, worst=True)
        self.vin_ok_typ = self.vin_for(self.vout(30, 1)[0], worst=False)
        reg = vins[vins >= self.vin_ok]
        lo = [self.vout(v, 0)[0] for v in reg]
        hi = [self.vout(v, 2)[0] for v in reg]
        self.vlo, self.vhi = min(lo), max(hi)
        self.vlo_at, self.vhi_at = reg[int(np.argmin(lo))], reg[int(np.argmax(hi))]
        # ripple at FB: least at VIN_ok (K min, high setpoint, largest RrCr), most at 60 V (K max, low setpoint)
        vset_hi = VREF[2] * self.g[2]
        self.dfb_min = dfb(self.vin_ok, vset_hi, K(self.vin_ok, 0), self.ron, 1, self.rrcr[2])
        self.dfb_max = dfb(VBUS_MAX, self.vlo, K(VBUS_MAX, 2), self.ron, 1, self.rrcr[0])
        self.dfb_tvs = dfb(V_TVS, self.vlo, K(V_TVS, 2), self.ron, 1, self.rrcr[0])
        self.fb_peak = VREF[2] + self.dfb_max
        # frequency
        self.fsw_nom = self.vnom48 / (K(VBUS_NOM, 1) * self.ron)
        self.fsw_eq1 = self.vnom48 / (K_EQ1 * self.ron)
        self.fsw_min = min(self.vlo / (K(v, 2) * self.ron) for v in reg)
        self.fsw_max = max(self.vhi / (K(v, 0) * self.ron) for v in reg)
        self.ton60min = K(VBUS_MAX, 0) * self.ron / VBUS_MAX
        self.ton_tvs = K(V_TVS, 0) * self.ron / V_TVS
        # dropout at 12 V bus
        self.v12w, self.d12w, self.ton12w = dropout(VBUS_MIN, self.ron, True, ind=self.ind)
        self.v12t, self.d12t, self.ton12t = dropout(VBUS_MIN, self.ron, False, ind=self.ind)
        # inductor at 60 V: K max, L min at the peak, low setpoint, worst load
        self.ipk, self.di60, self.leff = self.peak(VBUS_MAX)
        self.ipk_tvs, self.di_tvs, _ = self.peak(V_TVS)
        self.iload60 = i_load(self.vlo)
        self.di60_typ = (VBUS_MAX - self.vnom48) * K(VBUS_MAX, 1) * self.ron / VBUS_MAX / (self.ind["L"] * lfac(0.5, self.ind))
        # current-limit fold-back: fall of the inductor current during the forced off-time at regulation, 60 V
        self.toff_ilim = 0.07e-6 * VBUS_MAX / (VREF[1] + 0.2)
        self.ifall = self.vnom48 * self.toff_ilim / lmin_at(ILIM[0], self.ind)
        # output capacitors at the high setpoint
        v = self.vhi
        self.c10eff = self.c10nom * dcb(self.c10, v) * 0.9 * X7R_T
        self.c12eff = 10e-6 * dcb("CL21B106KAYQNN", v) * 0.9 * X7R_T
        self.c11eff = 1e-6 * dcb("CL10B105KA8NNN", v) * 0.9 * X7R_T
        self.cout = self.c10eff + self.c12eff + self.c11eff
        self.c40eff = self.c12eff
        f60 = self.vlo / (K(VBUS_MAX, 2) * self.ron)
        self.dvout = self.di60 / (8 * f60 * self.cout)
        self.cap_ratio = self.dvout / self.dfb_max

    def vin_for(self, vreq, worst):
        lo, hi = vreq, 80.0
        for _ in range(60):
            mid = 0.5 * (lo + hi)
            if dropout(mid, self.ron, worst, ind=self.ind)[0] >= vreq:
                hi = mid
            else:
                lo = mid
        return hi

    def peak(self, vin):
        ipk = 0.7
        for _ in range(40):
            l = lmin_at(ipk, self.ind)
            di = (vin - self.vlo) * K(vin, 2) * self.ron / vin / l
            ipk = i_load(self.vlo) + di / 2
        return ipk, di, l


def e96_ge(x):
    return min(v for v in E96ALL if v >= x * 0.9999)


def e96_le(x):
    return max(v for v in E96ALL if v <= x * 1.0001)


# =====================================================================================================================
section("RON: largest E96 value with the 60 V peak <= 95 % of the minimum current limit")
CR = 3.3e-9
R7 = 49.9e3
scan = []
# This scan records the first issue's 22 uH result, which used a 370 mA +5V load; it keeps that load (i_load reads
# the global P5IN), so the history reproduces. Every later design uses block 06's load.
_P5IN_NOW, P5IN = P5IN, 5.0 * 0.370 / ETA5
for ron in [v for v in E96ALL if 90e3 <= v <= 200e3]:
    d = Design("scan", ron, 580e3, R7, 30e3, CR, vm_req=15.0, ind=OLD)
    scan.append((ron, d.ipk, d.fsw_max, d.v12w, d.vin_ok))
P5IN = _P5IN_NOW
RON_OK = [s for s in scan if s[1] <= 0.95 * ILIM[0]]
RON_22 = max(s[0] for s in RON_OK)          # what the 22 uH inductor allows (first issue of this note)
RON = 130e3                                 # R5: DECISION 11 Dec 2026 (owner kept 130 k with the larger inductor)
assert RON_22 == RON
for s in scan:
    if s[0] in (100e3, 124e3, 130e3, 140e3, 150e3, 178e3):
        print("  22 uH, RON %5.0fk: Ipk %.3f A, fsw max %.2f MHz, VM at 12 V bus %.2f V" %
              (s[0] / 1e3, s[1], s[2] / 1e6, s[3]))
for ron, tag in [(130e3, "onethirty"), (178e3, "oneseventyeight")]:
    d = Design("scan", ron, 580e3, R7, 30e3, CR, vm_req=15.0, ind=NEW)
    print("  100 uH, RON %5.0fk: Ipk %.3f A, VM at 12 V bus %.2f V, fsw max %.0f kHz" % (ron / 1e3, d.ipk, d.v12w,
                                                                                     d.fsw_max / 1e3))
    put("Ipknew" + tag, d.ipk, "%.3f"); put("Vtwnew" + tag, d.v12w, "%.2f"); put("fmaxnew" + tag, d.fsw_max / 1e3,
                                                                              "%.0f")
put("RonNew", RON / 1e3, "%.0f")
put("ilimmargin", 95, "%.0f")
# R5 tolerance: Panasonic ERJ-3EKF1303V, tolerance letter F = +/-1 % (DATASHEET, Panasonic part-number code; design.py
# R5). The shortest on-time takes R5 at its low limit: tON = K_min R5 (1 - tol) / VIN (review S3, 13 Dec 2026).
R5_TOL = 0.01
put("RfiveTol", R5_TOL * 100, "%.0f")

section("R6 and Rr for the recommended design (VM >= 14.0 V worst case)")
VM_REQ = 15.0                  # block 02 contract (coordinator, 11 Dec 2026): VM 15.0-16.0 V at U4
VM_CEIL = 16.0
put("VMreq", VM_REQ, "%.1f"); put("VMceil", VM_CEIL, "%.1f")
rr = 30e3
r6 = 560e3
for _ in range(6):
    # Rr: largest E96 giving >= 25 mV at the lowest regulating bus voltage
    d = Design("it", RON, r6, R7, rr, CR, vm_req=VM_REQ)
    rr_need = rr * d.dfb_min / DFB_MIN
    rr = e96_le(rr_need)
    # R6: smallest E96 giving VOUT low corner >= 14.0 V
    for cand in [v for v in E96ALL if 400e3 <= v <= 800e3]:
        d = Design("it", RON, cand, R7, rr, CR, vm_req=VM_REQ)
        if d.vlo >= VM_REQ:
            r6 = cand
            break
REC = Design("recommended", RON, r6, R7, rr, CR, vm_req=VM_REQ)
put("RsixNew", r6 / 1e3, "%.0f"); put("RrNew", rr / 1e3, "%.1f")

section("the sweep: today, 14.0 V and 15.0 V nominal (exact divider), recommended (E96)")


def design_for_nominal(vnom):
    """Exact (non-E96) divider so the typical output at 48 V is vnom, with RON and Cr of the new design and Rr
    re-sized for >= 25 mV at its own lowest regulating bus voltage."""
    r6x, rrx = 560e3, 30e3
    for _ in range(8):
        d = Design("x", RON, r6x, R7, rrx, CR)
        g_need = vnom / (VREF[1] + d.dfb48 / 2)
        r6x = (g_need - 1) * R7
        d = Design("x", RON, r6x, R7, rrx, CR)
        rrx = e96_le(rrx * d.dfb_min / DFB_MIN)
    return Design("V%.1f" % vnom, RON, r6x, R7, rrx, CR)


TOD = Design("today", TODAY["RON"], TODAY["R6"], TODAY["R7"], TODAY["RR"], TODAY["CR"], c10=TODAY["C10"],
             c10nom=TODAY["C10NOM"], tol=0.01, ind=OLD)
D14 = design_for_nominal(15.0)
D15 = design_for_nominal(15.5)
CASES = [("T", TOD), ("F", D14), ("G", D15), ("R", REC)]
# the same recommended values with 1 % resistors, to show what 0.1 % buys
REC1 = Design("rec 1%", REC.ron, REC.r6, REC.r7, REC.rr, REC.cr, vm_req=VM_REQ, tol=0.01)
put("VloRone", REC1.vlo, "%.2f"); put("VhiRone", REC1.vhi, "%.2f")
# spread budget of the recommended design: each term's share of VOUT max - VOUT min
SPREAD = dict(ref=(VREF[2] - VREF[0]) * REC.g[1], div=VREF[1] * (REC.g[2] - REC.g[0]),
              rip=(REC.dfb_max - DFB_MIN) / 2 * REC.g[1], ifb=2 * IFB * REC.r6)
for k_, v_ in SPREAD.items():
    put("spr" + k_, v_, "%.2f")
put("sprtot", REC.vhi - REC.vlo, "%.2f")
put("sprnorip", REC.vhi - REC.vlo - SPREAD["rip"], "%.2f")
for tag, d in CASES:
    print("--", d.name)
    put("Ron" + tag, d.ron / 1e3, "%.0f"); put("Rsix" + tag, d.r6 / 1e3, "%.1f"); put("Rr" + tag, d.rr / 1e3, "%.1f")
    put("G" + tag, d.g[1], "%.3f"); put("Gmin" + tag, d.g[0], "%.3f"); put("Gmax" + tag, d.g[2], "%.3f")
    put("Vset" + tag, VREF[1] * d.g[1], "%.2f")
    put("Vnom" + tag, d.vnom48, "%.2f"); put("dfbnom" + tag, d.dfb48 * 1e3, "%.0f")
    put("Vlo" + tag, d.vlo, "%.2f"); put("Vhi" + tag, d.vhi, "%.2f")
    put("Vloat" + tag, d.vlo_at, "%.1f")
    put("Vinok" + tag, d.vin_ok, "%.1f"); put("Vinoktyp" + tag, d.vin_ok_typ, "%.1f")
    put("dfbmin" + tag, d.dfb_min * 1e3, "%.1f"); put("dfbmax" + tag, d.dfb_max * 1e3, "%.0f")
    put("dfbtvs" + tag, d.dfb_tvs * 1e3, "%.0f"); put("fbpk" + tag, d.fb_peak, "%.3f")
    put("offlo" + tag, DFB_MIN / 2 * d.g[1], "%.2f")
    put("offhi" + tag, d.dfb_max / 2 * d.g[1], "%.2f")
    put("fnom" + tag, d.fsw_nom / 1e3, "%.0f"); put("feq" + tag, d.fsw_eq1 / 1e3, "%.0f")
    put("fmin" + tag, d.fsw_min / 1e3, "%.0f"); put("fmax" + tag, d.fsw_max / 1e3, "%.0f")
    put("tonsixty" + tag, d.ton60min * 1e9, "%.0f"); put("tontvs" + tag, d.ton_tvs * 1e9, "%.0f")
    put("Vtwelvew" + tag, d.v12w, "%.2f"); put("Vtwelvet" + tag, d.v12t, "%.2f")
    put("Dtwelvew" + tag, d.d12w, "%.3f"); put("Dtwelvet" + tag, d.d12t, "%.3f")
    put("tontwelvew" + tag, d.ton12w * 1e9, "%.0f"); put("tontwelvet" + tag, d.ton12t * 1e9, "%.0f")
    put("Iload" + tag, d.iload60 * 1e3, "%.0f")
    put("dIsixty" + tag, d.di60, "%.3f"); put("dItyp" + tag, d.di60_typ, "%.2f")
    put("Leff" + tag, d.leff * 1e6, "%.1f")
    put("Ipk" + tag, d.ipk, "%.3f"); put("Ipktvs" + tag, d.ipk_tvs, "%.2f")
    put("Ifall" + tag, d.ifall, "%.2f"); put("toffilim" + tag, d.toff_ilim * 1e6, "%.2f")
    put("Ctendc" + tag, d.c10eff * 1e6, "%.1f"); put("Ctwdc" + tag, d.c12eff * 1e6, "%.1f")
    put("Celdc" + tag, d.c11eff * 1e6, "%.2f"); put("Cout" + tag, d.cout * 1e6, "%.1f")
    put("dVout" + tag, d.dvout * 1e3, "%.0f"); put("capratio" + tag, d.cap_ratio, "%.2f")
    put("Ratingpct" + tag, d.vhi / 25 * 100, "%.0f")
    put("Cfdc" + tag, d.c40eff * 1e6, "%.1f")

# shortest on-time with R5 at -1 % (review S3): at 60 V and at the TVS clamp, where K is held at the 75 V test point's
# minimum (no table point above 75 V, so this is an extrapolation); and the nominal R5 that would give 100 ns there
put("Ktvsmin", K(V_TVS, 0) * 1e10)
put("tontvsRx", K(V_TVS, 0) * REC.ron / V_TVS * 1e9, "%.1f")
put("tonsixtyRlo", K(VBUS_MAX, 0) * REC.ron * (1 - R5_TOL) / VBUS_MAX * 1e9, "%.0f")
put("tontvsRlo", K(V_TVS, 0) * REC.ron * (1 - R5_TOL) / V_TVS * 1e9, "%.1f")
put("tontvsshort", (1 - K(V_TVS, 0) * REC.ron * (1 - R5_TOL) / V_TVS / TON_MIN) * 100, "%.1f")
put("RonNeedTvs", TON_MIN * V_TVS / K(V_TVS, 0) / (1 - R5_TOL) / 1e3, "%.2f")
put("tonsixtymarg", (K(VBUS_MAX, 0) * REC.ron * (1 - R5_TOL) / VBUS_MAX / TON_MIN - 1) * 100, "%.0f")

# ripple at the reviewer's 16 V point for today's parts, eq. 3 K and the table K
put("dfbsixteeneq", dfb(16, 11.9, 1e-10, 178e3, 56.2e3, 3.3e-9) * 1e3, "%.1f")
put("dfbsixteentyp", dfb(16, 11.9, K(16, 1), 178e3, 56.2e3, 3.3e-9) * 1e3, "%.1f")
put("dfbsixteenmin", dfb(16, 11.9, K(16, 0), 178e3, 56.2e3, 3.3e-9) * 1e3, "%.1f")
put("Ksixteenmin", K(16, 0) * 1e10); put("Ksixteentyp", K(16, 1) * 1e10)
put("tonsixteentyp", K(16, 1) * 178e3 / 16 * 1e9, "%.0f")
# today's divider, no ripple
put("VdivToday", 1.225 * (1 + 422 / 49.9), "%.2f")
# reviewer's 0.25 A peak with today's parts, typical K and nominal L
di_t = (60 - 11.9) * K(60, 1) * 178e3 / 60 / L_NOM
put("dIrevtyp", di_t, "%.2f"); put("Ipkrevtyp", 0.25 + di_t / 2, "%.2f")
# TI design rule for the inductor ripple (15-40 % of the load, DS 8.2.1.2.4 p.16)
put("dIratio", REC.di60 / REC.iload60 * 100, "%.0f")
L_ti = (VBUS_MAX - REC.vnom48) * K(VBUS_MAX, 1) * REC.ron / VBUS_MAX / (0.4 * REC.iload60)
put("Lti", L_ti * 1e6, "%.0f")
put("Lfoldfree", REC.vnom48 * REC.toff_ilim / ILIM[0] / (1 - L_TOL) * 1e6, "%.0f")

# =====================================================================================================================
section("dropout curve (rail vs bus), both designs")
VB = np.linspace(9, 60, 205)


def rail(d, vb, worst):
    vd = dropout(vb, d.ron, worst, ind=d.ind)[0]
    vreg = d.vout(vb, 0 if worst else 1)[0] if vb > 13 else 1e9
    return min(vd, vreg)


put("VinokRtyp", REC.vin_ok_typ, "%.1f")
fig, ax = plt.subplots(figsize=(7.2, 3.6))
for d, col, lab in [(TOD, "0.55", "today (R5 178k, R6 422k)"), (REC, "C0", "recommended")]:
    w = [rail(d, v, True) for v in VB]
    t = [rail(d, v, False) for v in VB]
    ax.plot(VB, t, color=col, lw=1.8, label=lab + ", typical")
    ax.plot(VB, w, color=col, lw=1.2, ls="--", label=lab + ", worst case low")
ax.axhline(VM_REQ, color="k", lw=0.6, ls=":")
ax.axhline(VM_REC_MIN, color="r", lw=0.6, ls=":")
ax.text(59.5, VM_REQ - 0.45, "VM 15.0-16.0 V (block 02)", ha="right", fontsize=8); ax.axhline(VM_CEIL, color="k", lw=0.6, ls=":")
ax.text(25, VM_REC_MIN + 0.15, "DRV8353 VM min 9 V", ha="left", fontsize=8, color="r")
ax.axvline(VBUS_MIN, color="k", lw=0.6)
ax.set_xlabel("bus voltage (V)"); ax.set_ylabel("rail (VM) voltage (V)")
ax.set_xlim(9, 60); ax.set_ylim(7, 17.2); ax.grid(alpha=0.3); ax.legend(fontsize=7.5, loc="lower right")
fig.tight_layout(); fig.savefig(os.path.join(FIGD, "05_rail_vs_bus.png"), dpi=200); plt.close(fig)

# =====================================================================================================================
section("FB ripple and peak current against bus voltage, recommended design")
VR = np.linspace(REC.vin_ok, 60, 120)
fig, (a1, a2) = plt.subplots(1, 2, figsize=(7.2, 2.9))
for c, ls, lab in [(0, "--", "K min"), (1, "-", "K typ"), (2, ":", "K max")]:
    a1.plot(VR, [dfb(v, REC.vout(v, 1)[0], K(v, c), REC.ron, REC.rr, REC.cr) * 1e3 for v in VR], ls=ls, color="C0",
            label=lab)
a1.axhline(25, color="r", lw=0.8); a1.text(VR[-1], 27, "25 mV min", ha="right", fontsize=7, color="r")
a1.set_xlabel("bus (V)"); a1.set_ylabel("FB ripple p-p (mV)"); a1.grid(alpha=0.3); a1.legend(fontsize=7)
for d, col, lab in [(TOD, "0.55", "today"), (REC, "C0", "recommended")]:
    pk = []
    for v in VR:
        ipk = 0.7
        for _ in range(30):
            ipk = i_load(d.vlo) + (v - d.vlo) * K(v, 2) * d.ron / v / lmin_at(ipk, d.ind) / 2
        pk.append(ipk)
    a2.plot(VR, pk, color=col, label=lab + " (worst)")
a2.axhline(ILIM[0], color="r", lw=0.8); a2.text(VR[0] + 1, ILIM[0] + 0.01, "current limit min 0.70 A", fontsize=7,
                                                 color="r")
a2.set_xlabel("bus (V)"); a2.set_ylabel("peak inductor current (A)"); a2.grid(alpha=0.3); a2.legend(fontsize=7)
a2.set_ylim(0.0, 1.0)
fig.tight_layout(); fig.savefig(os.path.join(FIGD, "05_ripple_peak.png"), dpi=200); plt.close(fig)

# =====================================================================================================================
section("loads, today and new rail")
for tag, v in [("T", TOD.vlo), ("R", REC.vlo)]:
    put("Itps" + tag, P5IN / v * 1e3, "%.0f")
    put("Iall" + tag, i_load(v) * 1e3, "%.0f")
put("Itpstwelve", P5IN / REC.v12w * 1e3, "%.0f")

# 12 V bus with heavier +5V loads: the AksIM-2 on AUX (D9), and block 06's worst (CAN fault, AUX at the limiter)
section("12 V bus dropout with other +5V loads")
put("Ifiveworst", I5_WORST * 1e3, "%.0f"); put("Ifiveaks", (I5 - I_AUX5 + I_AKS) * 1e3, "%.0f")
for tag, i5x in (("Aks", I5 - I_AUX5 + I_AKS), ("Fault", I5_WORST)):
    p_in_x = 5.0 * i5x / ETA5
    f_x = (lambda v, p=p_in_x: I_VM_MAX + p / v + v / 600e3)
    put("Vtwelvew" + tag, dropout(VBUS_MIN, REC.ron, True, i_fn=f_x, ind=REC.ind)[0], "%.2f")
    put("Vtwelvet" + tag, dropout(VBUS_MIN, REC.ron, False, i_fn=f_x, ind=REC.ind)[0], "%.2f")
put("VmUvFallMax", VM_UV_FALL_MAX, "%.1f"); put("VmUvRiseMax", VM_UV_RISE_MAX, "%.1f")

# =====================================================================================================================
section("inductor: saturation and current-limit overshoot")
ipk_cl = ILIM[2]
for _ in range(30):
    ipk_cl = ILIM[2] + VBUS_MAX * T_RES / lmin_at(ipk_cl)
put("Ipkcl", ipk_cl, "%.2f"); put("Lfacpkcl", lfac(ipk_cl) * 100, "%.0f")
ipk_tv = ILIM[2]
for _ in range(30):
    ipk_tv = ILIM[2] + V_TVS * T_RES / lmin_at(ipk_tv)
put("Ipkcltvs", ipk_tv, "%.2f")
put("Isatmargin", (NEW["isat"] / ipk_cl - 1) * 100, "%.0f")
put("Lfacpkcltvs", lfac(ipk_tv) * 100, "%.0f")
# the same for today's inductor, for the comparison row
ipk_old = ILIM[2]
for _ in range(30):
    ipk_old = ILIM[2] + VBUS_MAX * T_RES / lmin_at(ipk_old, OLD)
put("Ipkclold", ipk_old, "%.2f"); put("Lfacpkclold", lfac(ipk_old, OLD) * 100, "%.0f")
put("Lfoldratio", REC.ifall / ILIM[0], "%.2f")
# footprint area: body and a 0.25 mm courtyard margin
for tag, (a, b) in [("old", (4.1, 4.1)), ("eaton", (8.0, 8.0)), ("etq", (10.7, 10.0))]:
    put("Abody" + tag, a * b, "%.0f"); put("Acrt" + tag, (a + 0.5) * (b + 0.5), "%.0f")
# Panasonic land pattern (AGL0000C63 p.11, ETQP4M***KVC): outer 12.065, gap 5.187, pad height 3.251 mm; the shaded
# no-wiring area under the body is 11.7 x 11.0 mm. Footprint courtyard: pads + 0.25 in x, 10.4 mm max body + 0.25 in y
# (and at least the 11.0 mm keep-out)
PAD_L = (12.065 - 5.187) / 2
put("Padlen", PAD_L, "%.3f"); put("Padctr", (5.187 + PAD_L) / 2, "%.3f")
put("CrtX", 12.065 + 0.5, "%.2f"); put("CrtY", 11.0, "%.1f")
put("Adelta", (12.065 + 0.5) * 11.0 - 9.0 * 8.8, "%.0f")   # against the SDCHA footprint's 9.0 x 8.8 mm courtyard

# ---- the 82 uH alternative (coordinator request, 11 Dec 2026): every L1 check at 82 uH -20 % = 65.6 uH
DE = Design("82 uH", REC.ron, REC.r6, REC.r7, REC.rr, REC.cr, vm_req=VM_REQ, ind=ALT82)
put("Laltmin", ALT82["L"] * (1 - ALT82["tol"]) * 1e6, "%.1f")
put("IsatE", ALT82["isat"], "%.2f"); put("RdcE", ALT82["rdc"][1] * 1e3, "%.0f")
put("dIsixtyE", DE.di60, "%.3f"); put("IpkE", DE.ipk, "%.3f"); put("ImaxCOTE", ILIM[0] - DE.di60 / 2, "%.3f")
put("IfallE", DE.ifall, "%.3f"); put("IfallratioE", DE.ifall / ILIM[0], "%.2f")
put("IfallexcessE", (DE.ifall - ILIM[0]) * 1e3, "%.0f")
put("dVoutE", DE.dvout * 1e3, "%.0f"); put("capratioE", DE.cap_ratio, "%.2f")
put("VtwelvewE", DE.v12w, "%.2f"); put("VtwelvetE", DE.v12t, "%.2f")
put("IfallRthree", REC.ifall, "%.3f")
# with the 150 ns response the current at the start of the forced off-time is above the 0.70 A threshold; this is
# shown for information only: the datasheet gives 150 ns as one value, not a guaranteed minimum
i_start = ILIM[0] + (VBUS_MAX - DE.vnom48) * T_RES / lmin_at(ILIM[0], ALT82)
put("IstartE", i_start, "%.2f"); put("IendE", i_start - DE.ifall, "%.2f")
ipk_e = ILIM[2]
for _ in range(30):
    ipk_e = ILIM[2] + VBUS_MAX * T_RES / lmin_at(ipk_e, ALT82)
ipk_et = ILIM[2]
for _ in range(30):
    ipk_et = ILIM[2] + V_TVS * T_RES / lmin_at(ipk_et, ALT82)
put("IpkclE", ipk_e, "%.2f"); put("IpkcltvsE", ipk_et, "%.2f")
put("IsatmarginE", (ALT82["isat"] / ipk_e - 1) * 100, "%.0f")
put("IsatmargintvsE", (ALT82["isat"] / ipk_et - 1) * 100, "%.0f")
put("Isatmargintvs", (NEW["isat"] / ipk_tv - 1) * 100, "%.0f")
put("Isatovertvs", (ipk_tv / NEW["isat"] - 1) * 100, "%.0f")
irms_e = math.sqrt(DE.iload60 ** 2 + DE.di60 ** 2 / 12)
put("IrmsE", irms_e, "%.3f")
print("  82 uH: dI60 %.3f A, Ipk %.3f A, Ifall %.3f A (limit 0.70), I at start of forced off %.2f A -> end %.2f A,"
      " Ipk in limit %.2f / %.2f A vs Isat %.2f" % (DE.di60, DE.ipk, DE.ifall, i_start, i_start - DE.ifall, ipk_e,
                                                   ipk_et, ALT82["isat"]))
irms = math.sqrt(REC.iload60 ** 2 + REC.di60 ** 2 / 12)
put("Irms", irms, "%.3f"); put("PL", irms ** 2 * NEW["rdc"][1] * CU_HOT * 1e3, "%.0f")
put("Vlsixty", VBUS_MAX - REC.vlo, "%.1f"); put("Vltvs", V_TVS - REC.vlo, "%.1f")
# Rated voltage across L1 (Panasonic AGL0000C63 p.1: 80 V0-p max). During the on-time L1 sees VIN - VOUT; worst at
# the low output setpoint. Three bus cases: 60 V running, the firmware over-voltage trip (block 03, read from
# 03_numbers.tex: OV trip <= 64.6 V), and the TVS clamp (V_TVS).
_B3 = dict(__import__("re").findall(r"\\newcommand\{\\([A-Za-z]+)\}\{([^{}]*)\}",
                                    open(os.path.join(OUTD, "03_numbers.tex"), encoding="utf-8").read()))
V_OV = float(_B3["dlOvHi"])
put("Vovtrip", V_OV, "%.1f"); put("Vlov", V_OV - REC.vlo, "%.1f")
put("Vlratio", (VBUS_MAX - REC.vlo) / NEW["vrated"], "%.2f")
put("Vltvsratio", (V_TVS - REC.vlo) / NEW["vrated"], "%.2f")
put("Vltvsover", V_TVS - REC.vlo - NEW["vrated"], "%.1f")
# The same with D1's clamp at 100 C, block 03's design maximum (03_numbers.tex dlTvsVcTHundred, 0.103 %/C on the
# whole clamp curve). At that voltage the FETs and U1 (100 V) are already over their ratings (block 03), so L1 is
# not the first part to see too much. Added after the Codex review, 12 Dec 2026.
V_TVS_HOT = float(_B3["dlTvsVcTHundred"])
put("Vtvshot", V_TVS_HOT, "%.1f"); put("Vltvshot", V_TVS_HOT - REC.vlo, "%.1f")
put("Vltvshotover", V_TVS_HOT - REC.vlo - NEW["vrated"], "%.1f")
put("Vbusatrated", REC.vlo + NEW["vrated"], "%.1f")
put("Vltwelve", VBUS_MIN - REC.v12w, "%.1f")

# =====================================================================================================================
section("input capacitors")
I_OUT_DS = REC.iload60
c_in_req = I_OUT_DS / (4 * REC.fsw_min * 0.5)
c5 = 2.2e-6 * dcb("CL31B225KCHSNN", VBUS_MAX) * 0.9 * X7R_T
c100n = 100e-9 * dcb("CL10B104KC8NNN", VBUS_MAX) * 0.9 * X7R_T
put("Cinreq", c_in_req * 1e6, "%.2f"); put("Cfive", c5 * 1e6, "%.2f"); put("Chundred", c100n * 1e9, "%.0f")
put("Cin", (c5 + 2 * c100n) * 1e6, "%.2f")
put("Cinnow", (c5 + c100n) * 1e6, "%.2f")      # the board now: C5 and C2 at U1; C6 and C42 are at the bus input
put("Cthreeeff", 1e-6 * dcb("CL10B105KA8NNN", 7.6) * 1e6, "%.2f")
put("CtenRatingPct", REC.vhi / 35 * 100, "%.0f")
put("Ifallratio", REC.ifall / ILIM[0], "%.1f")
put("CfivedcPct", -dcb("CL31B225KCHSNN", VBUS_MAX) * 100 + 100, "%.0f")
put("ChunddcPct", -dcb("CL10B104KC8NNN", VBUS_MAX) * 100 + 100, "%.0f")
put("ChunddcTvsPct", -dcb("CL10B104KC8NNN", V_TVS) * 100 + 100, "%.0f")

# =====================================================================================================================
section("VCC, losses and temperature")


def i_vcc(fsw):
    q = (I_VCC_HF - I_OP) / 1e6           # ASSUMED: the datasheet's 7 mA is at 1 MHz
    return I_OP + q * fsw


put("Qint", (I_VCC_HF - I_OP) / 1e6 * 1e9, "%.2f")
TRF = 20e-9                                # s, rise + fall of SW, ASSUMED
put("trf", TRF * 1e9, "%.0f")


def losses(d, vin, fsw_corner="nom"):
    v = d.vnom48
    i = i_load(v)
    dd = v / vin
    fsw = d.fsw_nom if fsw_corner == "nom" else d.fsw_max
    di = (vin - v) * K(vin, 1) * d.ron / vin / d.ind["L"]
    ir2 = i ** 2 + di ** 2 / 12
    p_hs = ir2 * dd * RDS1[1]
    p_ls = ir2 * (1 - dd) * RDS2[1]
    p_sw = 0.5 * vin * i * TRF * fsw
    p_vcc = vin * i_vcc(fsw)
    p_l = ir2 * d.ind["rdc"][1] * CU_HOT
    p_out = v * i
    p_ic = p_hs + p_ls + p_sw + p_vcc
    return dict(i=i, phs=p_hs, pls=p_ls, psw=p_sw, pvcc=p_vcc, pl=p_l, pic=p_ic, pout=p_out,
                eta=p_out / (p_out + p_ic + p_l), dt=p_ic * THETA_JA, ivcc=i_vcc(fsw))


for tag, vin in [("ff", 48.0), ("sx", 60.0)]:
    L = losses(REC, vin, "max")
    put("Iout" + tag, L["i"] * 1e3, "%.0f")
    put("Phs" + tag, L["phs"] * 1e3, "%.0f"); put("Pls" + tag, L["pls"] * 1e3, "%.0f")
    put("Psw" + tag, L["psw"] * 1e3, "%.0f"); put("Pvcc" + tag, L["pvcc"] * 1e3, "%.0f")
    put("Ivcc" + tag, L["ivcc"] * 1e3, "%.1f")
    put("Pl" + tag, L["pl"] * 1e3, "%.0f"); put("Pic" + tag, L["pic"] * 1e3, "%.0f")
    put("Pout" + tag, L["pout"], "%.2f"); put("eta" + tag, L["eta"] * 100, "%.0f")
    put("dT" + tag, L["dt"], "%.0f"); put("Tj" + tag, T_AMB + L["dt"], "%.0f")
p_vcc_tvs = V_TVS * i_vcc(REC.fsw_max)
put("Pvcctvs", p_vcc_tvs * 1e3, "%.0f")
# today at 60 V for comparison
LT = losses(TOD, 60.0, "max")
put("PicToday", LT["pic"] * 1e3, "%.0f"); put("PvccToday", LT["pvcc"] * 1e3, "%.0f")
LE = losses(DE, 60.0, "max")
put("PlsxE", LE["pl"] * 1e3, "%.0f"); put("PicsxE", LE["pic"] * 1e3, "%.0f"); put("TjsxE", T_AMB + LE["dt"], "%.0f")
put("etasxE", LE["eta"] * 100, "%.0f")

# VCC diode from the rail (DS Fig. 8-1 D2): VCC would sit at VOUT - VF
VF_MIN = 0.4                                   # V, small-signal silicon diode at a few mA, ASSUMED
put("Vccdiode", REC.vhi - VF_MIN, "%.2f"); put("VccdiodeToday", TOD.vhi - VF_MIN, "%.2f")
put("VFmin", VF_MIN, "%.1f")
put("PvccSave", (60 - REC.vnom48) * i_vcc(REC.fsw_max) * 1e3, "%.0f")

# =====================================================================================================================
section("UVLO R3 / R4")
R3, R4 = TODAY["R3"], TODAY["R4"]
on = [VUV[0] * (1 + R3 * 0.99 / (R4 * 1.01)), VUV[1] * (1 + R3 / R4), VUV[2] * (1 + R3 * 1.01 / (R4 * 0.99))]
hys = [IHYS[0] * R3 * 0.99, IHYS[1] * R3, IHYS[2] * R3 * 1.01]
off_lo = on[0] - hys[2]
off_hi = on[2] - hys[0]
put("Vonmin", on[0]); put("Vonnom", on[1]); put("Vonmax", on[2])
put("Vhysmin", hys[0]); put("Vhysnom", hys[1]); put("Vhysmax", hys[2])
put("Voffmin", off_lo); put("Voffnom", on[1] - hys[1]); put("Voffmax", off_hi)
put("Vuvpin", V_TVS * R4 / (R3 + R4) + IHYS[2] * R3 * R4 / (R3 + R4), "%.1f")
put("Vuvpinsixty", VBUS_MAX * R4 / (R3 + R4) + IHYS[2] * R3 * R4 / (R3 + R4), "%.1f")
put("Iuvdiv", VBUS_MAX / (R3 + R4) * 1e6, "%.0f")

# =====================================================================================================================
RP = REC.r6 * REC.r7 / (REC.r6 + REC.r7)
put("Rp", RP / 1e3, "%.1f")
put("ImaxCOT", ILIM[0] - REC.di60 / 2, "%.3f")
put("ImaxCOTToday", ILIM[0] - TOD.di60 / 2, "%.3f")

# =====================================================================================================================
section("start-up model (cycle by cycle): rail voltage against time")


# C9 (DS Cac). 100 nF is TI's example value for a 6.98k / 1k divider (SNVS783K eq. 16, sec. 8.2.1.2.2). With R6 =
# 576k it makes the rail follow C9 (R6 + R8) = 61 ms, found by the re-review of 21 Dec 2026; the model below had no C9
# until then. 2.2 nF since 21 Dec 2026 (owner).
CAC_OLD, CAC_NEW = 100e-9, 2.2e-9


def startup(vin, ron, kk, ind, lf, ilim, c, vset, p_in, net, v_en=TPS_UVLO_ON, ls_on=True, t_end=12e-3):
    """Cycle-by-cycle start-up of the LM5017 from a 60 V bus, no soft-start. On-timer (K RON / VIN), minimum off-time
    144 ns, peak current limit with 150 ns response and the eq. 4 forced off-time. During the forced off-time the sync
    switch either stays on (ls_on, the reading of DS 7.3.1: no diode emulation) or acts as a diode (current held at
    zero). Load: the 5 V buck at constant input power p_in once the rail passes v_en (below 5.4 V it passes the 5 V
    loads' current), DRV8353 idle current above 8.5 V. Inductance: nominal x lf x its L(I) curve.
    net = (R6, R7, R8, C8, C9): the feedback node is solved, with a = V - V(RIPL12) across C8 and b = V(RIPL12) - FB
    across C9, both empty at the start. The comparator and eq. 4 use that FB."""
    dt = 4e-9
    t, i, v = 0.0, 0.0, 0.0
    state, timer, trip, ton_end = "off", 0.0, None, 0.0
    r6, r7, r8, c8, c9 = net
    g67, a, b, fb = 1 / r6 + 1 / r7, 0.0, 0.0, 0.0
    rs = 1.3
    ts_, vs_ = [], []
    n, t_stop = 0, None
    k_dec = int(5e-6 / dt)
    i5 = p_in * ETA5 / 5.0
    l0 = ind["L"] * lf
    while t < t_end:
        if v < v_en:
            il = 0.0
        elif v < 5.4:
            il = i5
        else:
            il = p_in / v
        if v > 8.5:
            il += I_VM_Q[1]
        l = l0 * lfac(i, ind)
        if state == "on":
            di = (vin - v - i * rs) / l
            if trip is None and i >= ilim:
                trip = t
            if trip is not None and t - trip >= T_RES:
                state, timer, trip = "ilim", 0.07e-6 * vin / (max(fb, 0.0) + 0.2), None
            elif t >= ton_end:
                state, timer = "off", TOFF_MIN_TYP
        else:
            di = (-v - i * rs) / l
        if state != "on":
            timer -= dt
            if timer <= 0 and fb < VREF[1]:
                state, ton_end = "on", t + kk * ron / vin
        i += di * dt
        if not ls_on and state != "on" and i < 0:
            i = 0.0
        v = max(v + (i - il) / c * dt, 0.0)
        sw = vin if state == "on" else (0.0 if ls_on or i > 0 else v)
        fb = v - a - b
        i9 = fb * g67 - v / r6                     # through C9 into FB
        a += (i9 - (sw - v + a) / r8) / c8 * dt    # KCL at RIPL12: C8 current = C9 current - R8 current
        b += i9 / c9 * dt
        t += dt
        n += 1
        if n % k_dec == 0:
            ts_.append(t)
            vs_.append(v)
            if v >= 0.95 * vset and t_stop is None:
                t_stop = t + 0.5e-3          # started: 0.5 ms more for the plot, then stop
            if t_stop is not None and t > t_stop:
                break
    return np.array(ts_), np.array(vs_)


def envelope(c9, d, slope, v0=0.0, v1=None, marks=()):
    """Averaged feedback network (SW average = rail). Rising (v1 None): the loop holds FB at the reference unless the
    rail would pass `slope` (V/s); returns the times (s) at which the rail passes `marks`. Falling: the rail ramps from
    v0 to v1 at `slope`; returns the lowest FB (V), with no clamp at the pin."""
    dt = min(1e-6, 2e-3 * c9 * (d.r6 * d.r7 / (d.r6 + d.r7)))
    v, a, t, lo, out = v0, 0.0, 0.0, 9.0, {}
    b = 0.0 if v1 is None else v0 - VREF[1]
    while t < 1.0:
        fb = v - a - b
        i9 = fb / d.r7 - (v - fb) / d.r6
        a += (i9 - a / d.rr) / d.cr * dt
        b += i9 / c9 * dt
        t += dt
        if v1 is None:
            v += slope * dt if fb < VREF[1] else 0.0
            for m in marks:
                if v >= m:
                    out.setdefault(m, t)
            if len(out) == len(marks):
                return [out[m] for m in marks]
        else:
            lo = min(lo, fb)
            if v <= v1:
                return lo
            v -= slope * dt
    return [out.get(m) for m in marks] if v1 is None else lo


# Effective +16V capacitance in the start-up model, from the parts fitted on the rail (tools/design.py; review S4,
# 13 Dec 2026): C10, C11, C12 at 8 V, the middle of the ramp (C11 and C12 by their Samsung proxies, as above);
# C40, C77, C78 (Murata GRM31CD71H106KE11, 10 uF 50 V X7T 1206) at 5.42 uF each, their 16.64 V, 25 C value from
# block 02 (Murata SimSurfing, retrieved 11 Dec 2026; read from 02_numbers.tex). No 8 V value is recorded for them and
# DC bias only lowers C, so using the 16.64 V value makes this a lower bound. C18 and C41 (2 x 100 nF) are left out.
# Until 13 Dec 2026 the model used 10 + 1 + 20 uF (C12 plus the old 0805 C40 at 8 V): C_SIM_OLD below.
_B2 = dict(__import__("re").findall(r"\\newcommand\{\\([A-Za-z]+)\}\{([^{}]*)\}",
                                    open(os.path.join(OUTD, "02_numbers.tex"), encoding="utf-8").read()))
C_VM16 = float(_B2["gdCfortyNewTwentyFive"]) * 1e-6      # F per part at 16.64 V, 25 C
C_SIM_PARTS = dict(Cten=10e-6 * dcb("CL31B106KLHNNN", 8), Celeven=1e-6 * dcb("CL10B105KA8NNN", 8),
                   Ctwelve=10e-6 * dcb("CL21B106KAYQNN", 8), Cforty=3 * C_VM16)
C_SIM = sum(C_SIM_PARTS.values())
C_SIM_OLD = 10e-6 * dcb("CL31B106KLHNNN", 8) + 1e-6 * dcb("CL10B105KA8NNN", 8) + 20e-6 * dcb("CL21B106KAYQNN", 8)
# upper check: C40, C77, C78 at their 10 uF nominal and C18, C41 at 100 nF (more than the rail can hold at 8 V)
C_SIM_HI = C_SIM - C_SIM_PARTS["Cforty"] + 3 * 10e-6 + 2 * 100e-9
for k_, v_ in C_SIM_PARTS.items():
    put("sim" + k_, v_ * 1e6, "%.2f")
put("CVMsixteen", C_VM16 * 1e6, "%.2f")
put("Csim", C_SIM * 1e6, "%.1f"); put("Csimold", C_SIM_OLD * 1e6, "%.1f"); put("Csimhi", C_SIM_HI * 1e6, "%.1f")
# STUDY: what the model without C9 gave for design B with C_SIM_OLD (05_numbers.tex at commit c8ca438), worst / typ
put("srBoldworst", "1.22 ms"); put("srBoldtyp", "0.42 ms")
put("Lalt", ALT82["L"] * 1e6, "%.0f"); put("Ltest", L68["L"] * 1e6, "%.0f")
CONFIGS = [
    ("A", "today: 22 uH, R5 178k", dict(ron=TOD.ron, vset=TOD.vnom48, ind=OLD)),
    ("B", "recommended: 100 uH, R5 130k", dict(ron=REC.ron, vset=REC.vnom48, ind=NEW)),
    ("C", "82 uH, R5 130k", dict(ron=REC.ron, vset=REC.vnom48, ind=ALT82)),
    ("D", "68 uH, R5 130k", dict(ron=REC.ron, vset=REC.vnom48, ind=L68)),
]
NETS = {"A": (TOD.r6, TOD.r7, TOD.rr, TOD.cr, CAC_NEW)}        # A with the new C9 too: only the power path differs
NET_B = (REC.r6, REC.r7, REC.rr, REC.cr, CAC_NEW)
runs = []
for cid, lab, kw in CONFIGS:
    for ls_on in (True, False):
        for corner, kk, lf, il in [("w", K(60, 2), 0.8, ILIM[0]), ("t", K(60, 1), 1.0, ILIM[1])]:
            tt, vv = startup(VBUS_MAX, kk=kk, lf=lf, ilim=il, c=C_SIM, p_in=P5IN, ls_on=ls_on,
                             net=NETS.get(cid, NET_B), **kw)
            ok = bool(np.any(vv >= 0.95 * kw["vset"]))
            tr = tt[np.argmax(vv >= 0.95 * kw["vset"])] if ok else None
            print("  %s %-32s LS %-5s %s: end %.2f V, 95 %% %s" % (cid, lab, "on" if ls_on else "diode", corner,
                                                                 vv[-1], "%.2f ms" % (tr * 1e3) if ok else "never"))
            nm = cid + ("on" if ls_on else "dio") + ("worst" if corner == "w" else "typ")
            put("su" + nm, vv[-1], "%.1f")
            put("sr" + nm, ("%.2f ms" % (tr * 1e3)) if ok else "stalls at %.1f V" % vv[-1])
            runs.append((cid, ls_on, corner, tt, vv))
# the fitted design (B) again with the upper capacitance, to show the start-up result does not hang on C_SIM
_kwB = CONFIGS[1][2]
for ls_on in (True, False):
    for corner, kk, lf, il in [("w", K(60, 2), 0.8, ILIM[0]), ("t", K(60, 1), 1.0, ILIM[1])]:
        tt, vv = startup(VBUS_MAX, kk=kk, lf=lf, ilim=il, c=C_SIM_HI, p_in=P5IN, ls_on=ls_on,
                         net=NET_B, **_kwB)
        ok = bool(np.any(vv >= 0.95 * _kwB["vset"]))
        tr = tt[np.argmax(vv >= 0.95 * _kwB["vset"])] if ok else None
        nm = "Bhi" + ("on" if ls_on else "dio") + ("worst" if corner == "w" else "typ")
        print("  B at C_SIM_HI LS %-5s %s: 95 %% %s" % ("on" if ls_on else "diode", corner,
                                                       "%.2f ms" % (tr * 1e3) if ok else "never"))
        put("sr" + nm, ("%.2f ms" % (tr * 1e3)) if ok else "stalls at %.1f V" % vv[-1])
# C9: old against new on the averaged network. Rise: the current limit less the load leaves 0.70 - 0.10 A for the
# rail; the 0.10 A is a round figure (ASSUMED) and does not matter for the old part, which is limited by C9 alone.
put("tauCacOld", CAC_OLD * (REC.r6 + REC.rr) * 1e3, "%.0f"); put("tauCacNew", CAC_NEW * (REC.r6 + REC.rr) * 1e3, "%.1f")
put("tauFbNew", CAC_NEW * RP * 1e6, "%.0f"); put("CacNew", CAC_NEW * 1e9, "%.1f")
put("XcacNew", 1 / (2 * math.pi * REC.fsw_min * CAC_NEW), "%.0f")
for nm_, c9_ in (("Old", CAC_OLD), ("New", CAC_NEW)):
    t9, t15 = envelope(c9_, REC, (ILIM[0] - 0.10) / C_SIM, marks=(9.0, 15.0))
    put("cacNine" + nm_, t9 * 1e3, "%.1f"); put("cacFifteen" + nm_, t15 * 1e3, "%.1f")
    # falls: a bus dip to 12 V (rail to 10.6 V in 2 ms); bus off (rail to 8.9 V in 1.6 ms, about 3 W on C_SIM);
    # rail to 0 V in 50 ms. Times ASSUMED
    for tag_, v1_, tf_ in (("Dip", 10.6, 2e-3), ("Off", 8.9, 1.6e-3), ("Slow", 0.0, 50e-3)):
        put("cacFb" + tag_ + nm_, envelope(c9_, REC, (15.4 - v1_) / tf_, 15.4, v1_), "%.2f")
fig, axs = plt.subplots(1, 4, figsize=(7.4, 2.7), sharey=True)
for ax, (cid, lab, kw) in zip(axs, CONFIGS):
    for c2, ls_on, corner, tt, vv in runs:
        if c2 != cid:
            continue
        ax.plot(tt * 1e3, vv, ls="-" if ls_on else "--", color="C3" if corner == "w" else "C0", lw=1.0,
                label="%s, %s" % ("LS on" if ls_on else "LS diode", "worst" if corner == "w" else "typ"))
    ax.set_title(cid + ": " + lab.replace(", ", ",\n"), fontsize=6.5)
    ax.set_xlabel("ms", fontsize=7); ax.grid(alpha=0.3); ax.tick_params(labelsize=6.5)
axs[0].set_ylabel("rail (V), 60 V bus", fontsize=7)
axs[0].legend(fontsize=5.5, loc="center right")
fig.tight_layout(); fig.savefig(os.path.join(FIGD, "05_startup.png"), dpi=200); plt.close(fig)

# =====================================================================================================================
section("board geometry (KiCad, hardware/better-md80.kicad_pcb at 85cb311; scratch script geom.py)")
GEOM = dict(CsixGnd=4.31, CthreeGnd=5.32, CfiveU=2.80, CsixU=4.34, CfortytwoU=7.94, CthreeU=2.10, CsevenU=2.05,
            SWlen=19.2, SWarea=5.48, SWbot=7.5, CtenGndVia=6.99)
for k_, v_ in GEOM.items():
    put("geo" + k_, v_, "%.1f")
# The board now (hardware/better-md80.kicad_pcb at c8ca438, KiCad pad centres, read-only script, 13 Dec 2026): U1 pin 2
# to the VBUS pad of each input capacitor, and C42's neighbours. C2 is the 100 nF this note added across pins 2 / 1.
# C6 and C42 sit together on the bottom by the bus input (C42.1 is 1.8 mm from C6.1, 4.4 mm from J1 pin 6, 5.5 mm from
# D1 pin 1), so they are bus-entry bypasses, not U1's (review N5).
# C3 was moved on 13 Dec 2026 (layout review F8) to (139.35, 88.80) on the bottom: C3.1 to U1 pin 6 and C3.2 to the
# nearest GND via, measured after the move. C7.1 to U1 pin 7 on the same board. (The as-found 2.1 mm for C3, geoCthreeU,
# matched neither the pad-centre 2.25 mm nor the part-centre distance of the board before the move.)
GEOM_NOW = dict(CtwoU=1.905, CfiveU=3.902, CsixU=20.300, CfortytwoU=21.896, CfortytwoCsix=1.800, CfortytwoJone=4.418,
                CfortytwoDone=5.548, CthreeU=1.840, CthreeGnd=1.076, CsevenU=1.637)
for k_, v_ in GEOM_NOW.items():
    put("now" + k_, v_, "%.2f" if k_ in ("CthreeU", "CsevenU") else "%.1f")
put("CthreeUbefore", 2.250, "%.2f")      # C3.1 to U1 pin 6 just before the move (layout review F8, BOARD)

# =====================================================================================================================
section("DigiKey stock, 11 Dec 2026 (scratch script dk.py)")
STOCK = {"CLten": 543582, "Ronnew": 33725, "Byp": 3034748, "Lnew": 5270, "Lalt": 1011, "Letq": 1208, "Lnrs": 2735,
         "Rsix": 6610, "Rsev": 123746, "Rr": 111279, "Rtwo": 21861, "Lbig": 12814,
         "Lone": 21969, "Cten": 250}
for k_, v_ in STOCK.items():
    put("stock" + k_, "{:,}".format(v_))

# =====================================================================================================================
section("circuit figure")
fig, ax = plt.subplots(figsize=(7.4, 3.8))
ax.set_xlim(0, 100); ax.set_ylim(-1.5, 50); ax.axis("off")
RED = "C3"


def w(xs, ys, col="k"):
    ax.plot(xs, ys, color=col, lw=0.9, solid_capstyle="round")


def dot(x, y, col="k"):
    ax.plot([x], [y], "o", ms=2.6, color=col)


def vpart(x, yc, label, new=False, rot=False):
    col = RED if new else "k"
    ax.add_patch(plt.Rectangle((x - 1.0, yc - 2.2), 2.0, 4.4, fill=False, lw=1.0, edgecolor=col,
                               ls="--" if new else "-"))
    if rot:
        ax.text(x + 1.5, yc, label, fontsize=5.6, color=col, rotation=90, ha="left", va="center")
    else:
        ax.text(x + 1.6, yc, label, fontsize=5.8, color=col, ha="left", va="center")


def hpart(xc, y, label, new=False, above=True):
    col = RED if new else "k"
    ax.add_patch(plt.Rectangle((xc - 2.2, y - 1.0), 4.4, 2.0, fill=False, lw=1.0, edgecolor=col,
                               ls="--" if new else "-"))
    ax.text(xc, y + (1.6 if above else -1.6), label, fontsize=5.8, color=col, ha="center",
            va="bottom" if above else "top")


TOP, GND, RAIL = 46.0, 4.0, 29.0
w([2, 30], [TOP, TOP]); ax.text(2, TOP + 1.0, "VBUS 12-60 V", fontsize=6.8)
w([2, 98], [GND, GND]); ax.text(2, GND + 0.8, "GND", fontsize=6.8)
# input capacitors
for x, lab, new in [(5, "C5 2.2u 100V 1206", False), (9, "C6 100n 100V", False), (13, "C42 100n 100V", False),
                    (17, "new 100n 100V at pins 2-1", True)]:
    col = RED if new else "k"
    w([x, x], [TOP, 33.2], col); vpart(x, 31, lab, new, rot=True); w([x, x], [28.8, GND], col)
    dot(x, TOP, col); dot(x, GND, col)
# U1
ax.add_patch(plt.Rectangle((34, 14), 16, 24, fill=False, lw=1.3))
ax.text(42, 36.0, "U1 LM5017", ha="center", fontsize=7, weight="bold")
for y, t in [(33, "2 VIN"), (29, "4 RON"), (22, "3 UVLO"), (17, "1 RTN, EP")]:
    ax.text(34.6, y, t, fontsize=5.8, va="center")
for y, t in [(33, "7 BST"), (29, "8 SW"), (22, "5 FB"), (17, "6 VCC")]:
    ax.text(49.4, y, t, fontsize=5.8, va="center", ha="right")
# VIN, RON
w([30, 30, 34], [TOP, 33, 33]); dot(28, TOP)
w([28, 28], [TOP, 41.2]); vpart(28, 39, ""); ax.text(25.6, 39, "R5\nRON", fontsize=5.8, ha="right", va="center")
w([28, 28, 34], [36.8, 29, 29])
# UVLO
dot(22, TOP); w([22, 22], [TOP, 33.2]); vpart(22, 31, "R3\n100k"); w([22, 22], [28.8, 15.2])
dot(22, 22); w([22, 34], [22, 22]); vpart(22, 13, "R4\n12.7k"); w([22, 22], [10.8, GND]); dot(22, GND)
# RTN
w([34, 32, 32], [17, 17, GND]); dot(32, GND)
# BST cap and SW
w([50, 54, 54], [33, 33, 32.7]); vpart(54, 30.9, "C7 10n"); dot(54, RAIL)
w([50, 59.8], [RAIL, RAIL]); ax.text(52, RAIL - 1.8, "SW", fontsize=5.8)
ax.add_patch(plt.Rectangle((59.8, RAIL - 1.0), 5.4, 2.0, fill=True, lw=1.0, facecolor="0.92", edgecolor=RED, ls="--"))
ax.text(62.5, RAIL - 1.6, "L1 100u 8x8", fontsize=5.8, ha="center", va="top", color=RED)
w([65.2, 98], [RAIL, RAIL]); ax.text(97, RAIL + 1.2, "+12V net (rename +16V)\nto U2 and U4 VM", fontsize=5.8,
                                    ha="right", va="bottom")
# ripple injection
dot(57, RAIL); w([57, 57, 58.8], [RAIL, 44, 44]); hpart(61, 44, "R8 Rr"); w([63.2, 78, 78], [44, 44, 40.2])
dot(70, 44); ax.text(70, 45.0, "RIPL", fontsize=5.6, ha="center")
w([70, 70], [44, 40.2]); vpart(70, 38, "C8 Cr 3.3n"); w([70, 70], [35.8, RAIL]); dot(70, RAIL)
vpart(78, 38, "C9 Cac 2.2n", True); w([78, 78], [35.8, 20]); dot(78, 20)
# feedback divider
dot(84, RAIL); w([84, 84], [RAIL, 26.7]); vpart(84, 24.5, "R6"); w([84, 84], [22.3, 14.2])
dot(84, 20); vpart(84, 12, "R7 49.9k"); w([84, 84], [9.8, GND]); dot(84, GND)
w([50, 53, 53, 84], [22, 22, 20, 20]); ax.text(66, 20.6, "FB", fontsize=5.8, ha="center")
# rail capacitors
dot(90, RAIL); w([90, 90], [RAIL, 19.2]); vpart(90, 17, "", new=True); ax.text(88.6, 17, "C10\n1206\n10u 35V", fontsize=5.6, color=RED, ha="right", va="center"); w([90, 90], [14.8, GND],
                                                                                          RED)
dot(96, RAIL); w([96, 96], [RAIL, 26.7]); vpart(96, 24.5, ""); ax.text(95, 21.0, "C11, C12,\nC40, C41", fontsize=5.4,
                                                                      ha="center", va="top")
w([96, 96], [22.3, GND])
# VCC cap
w([50, 52, 52], [17, 17, 15.2]); dot(52, 17); vpart(52, 13, "C3\n1u"); w([52, 52], [10.8, GND]); dot(52, GND)
ax.text(2, -1.0, "black: board today (tools/design.py lines 98-127, 215); red dashed: added or changed by this note."
        " Values of R5, R6, R8 in the text.", fontsize=5.4)
fig.tight_layout(); fig.savefig(os.path.join(FIGD, "05_circuit.png"), dpi=220); plt.close(fig)

# =====================================================================================================================
with open(os.path.join(OUTD, "05_numbers.tex"), "w", encoding="utf-8") as f:
    f.write("% written by docs/design/calc/b05_supply_12v.py; do not edit\n")
    for k_, v_ in M.items():
        f.write("\\newcommand{\\%s}{%s}\n" % (k_, v_))
print("\nwrote calc/out/05_numbers.tex,", len(M), "macros")
