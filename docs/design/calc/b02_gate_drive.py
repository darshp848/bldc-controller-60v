"""Block 02: gate drive (U4, TI DRV8353FSRTAR) for better-md80.

  python -X utf8 docs/design/calc/b02_gate_drive.py

Prints every number used in tex/02_gate_drive.tex and writes
  calc/out/02_numbers.tex   LaTeX macros (prefix \\gd, letters only)
  tex/fig/02_vm.png         gate-drive voltage against VM, and Rds(on) against VGS
  tex/fig/02_vdrain.png     VDRAIN filter tracking error against frequency

Sources (tags as in docs/design/README.md):
  DRV  = TI DRV8350F/DRV8353F datasheet, SLVSFV1B (Aug 2018, rev. Aug 2021)
  FET  = Infineon ISC022N10NM6 datasheet, Rev. 2.1 (2023-02-14)
  MCU  = ST STM32G491xC/xE datasheet DS13122 Rev 4
  EVM  = TI DRV8353Rx-EVM user's guide SLVUB79A (Nov 2018)
  BOARD = tools/design.py at 85cb311 (line numbers given), hardware/better-md80.kicad_pcb
  STUDY = docs/simulation.md and sim/out/double_pulse_revc_*.txt
Curves read from FET Diagrams 8, 9, 10 and 15 were traced from the PDF by a pixel script (black curve pixels on a
400 dpi render, axes calibrated on the tick labels); the traced points are typed below with that note.
"""
import json
import math
import os

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
FIG = os.path.join(HERE, "..", "tex", "fig")
os.makedirs(OUT, exist_ok=True)
os.makedirs(FIG, exist_ok=True)
REQ = json.load(open(os.path.join(OUT, "requirements.json")))
RI, RD = REQ["inputs"], REQ["derived"]

M = {}


def put(name, value, fmt="%.2f"):
    assert name.isalpha(), name
    s = fmt % value if not isinstance(value, str) else value
    M["gd" + name] = s
    print("%-22s %s" % ("gd" + name, s))
    return value


def sec(t):
    print("\n---- " + t)


# =====================================================================================================================
# Inputs
# =====================================================================================================================
F_PWM = RI["f_pwm"]["value"]                       # 50 kHz, STUDY via requirements.json
V_BUS_MIN, V_BUS_NOM, V_BUS_MAX = RI["V_bus_min"]["value"], RI["V_bus_nom"]["value"], RI["V_bus_max"]["value"]
I_PK_AMP = RD["I_leg_lr_if_amp"]                   # 80 A
I_PK_RMS = RD["I_leg_lr_if_rms"]                   # 113 A
TJ_LIM = RI["Tj_design"]["value"]                  # 150 C
RIPPLE_PP_MAX = max(m["ripple_pp_bound_60V_A"] for m in RD["motors"].values())   # current ripple, A p-p

# --- DRV Table 7.5 p.8-9: VGSH (= VCP - VDRAIN at the HS gate) and VGSL against VM; test load current per row
VM_ROWS = np.array([9.0, 10.0, 12.0, 15.0])
VGSH_MIN = np.array([5.5, 6.0, 7.5, 9.0]); VGSH_TYP = np.array([7.5, 8.0, 10.0, 10.5]); VGSH_MAX = np.array([8.5, 9.5, 11.5, 12.0])
VGSL_MIN = np.array([6.5, 7.5, 9.0, 9.5]); VGSL_TYP = np.array([8.0, 9.0, 10.5, 11.0]); VGSL_MAX = np.array([9.5, 10.5, 12.0, 12.5])
I_ROW = np.array([10e-3, 15e-3, 20e-3, 25e-3])     # IVCP / IVGLS test range upper end per row
VGLS_REG = (13.0, 14.5, 16.0)                      # VGLS at VM 15 V, p.8-9
DRV_VM_ABS, DRV_VGLS_ABS, DRV_VDRAIN_ABS, DRV_SLEW = 80.0, 18.0, 102.0, 2.0   # p.6
DRV_VCP_ABS_OVER = 16.0                            # VCP <= VDRAIN + 16, p.6
SHX_CONT, SHX_200NS = 5.0, 10.0                    # SHx <= VDRAIN + 5 V / + 10 V for 200 ns, p.6
DRV_VM_REC = (9.0, 75.0)                           # p.7
I_VDRAIN = (1.9e-3, 4e-3); I_VM = (8.5e-3, 13e-3)  # p.8, VM = VDRAIN = 48 V, not switching
I_CP_CAP = 25e-3                                   # p.27: VCP and VGLS support 25 mA average
PSI_JB = 8.4                                       # p.7, RTA package
T_DEAD = 100e-9; T_PD = 200e-9; T_HS_EXTRA = 200e-9   # p.10, p.9, p.31 (handshake +100-200 ns)
TDRIVE_SET = 1000e-9
VDS_CODES = [(0.2, 0.18, 0.22), (0.3, 0.27, 0.33), (0.4, 0.36, 0.44), (0.5, 0.45, 0.55), (0.6, 0.54, 0.66),
             (0.7, 0.63, 0.77), (0.8, 0.72, 0.88), (0.9, 0.81, 0.99), (1.0, 0.90, 1.10)]   # p.13
OCP_DEGS = [1e-6, 2e-6, 4e-6, 8e-6]
I_SOFT = 0.100                                     # p.43-44: OCP soft shutdown uses the minimum IDRIVEN code
I_OD_MAX, V_OL = 5e-3, 0.125                       # p.7 (IOD), p.9 (VOL at 5 mA)
T_D_SDO, T_CLK_MIN, T_HI_NSCS = 30e-9, 100e-9, 400e-9   # p.14
SHX_SLEW_REC = 2.0e9                               # p.7: SHx slew 0-2 V/ns

# --- FET (ISC022N10NM6 Rev 2.1)
RDS_MAX10, RDS_TYP10 = 2.24e-3, 1.8e-3             # Table 4, VGS 10 V, 50 A
RDS_MAX8, RDS_TYP8 = 2.7e-3, 2.2e-3                # Table 4, VGS 8 V, 25 A
QG_TYP, QG_MAX = 73e-9, 91e-9                      # Table 6, 0-10 V
QGS_TYP, QGS_MAX = 24e-9, 32e-9
QGD_TYP, QGD_MAX = 11.9e-9, 18e-9
QGTH_TYP = 15.1e-9
V_PLAT = 4.4
VTH_MIN25 = 2.3                                    # Table 4
RG_MIN, RG_TYP, RG_MAX = 0.7, 1.4, 2.1             # Table 4
CISS_TYP = 5400e-12                                # Table 5, 50 V
VSD_MAX = 1.0                                      # Table 7, 50 A
ID_PULSE = 920.0                                   # Table 2
# Traced (pixel script) from Diagram 8, Rds(on) typ at 25 C, ID 50 A:
D8_VGS = np.array([5.5, 6.0, 6.5, 7.0, 7.5, 8.0, 8.5, 9.0, 9.5, 10.0])
D8_R25 = np.array([5.17, 3.84, 3.16, 2.75, 2.46, 2.26, 2.11, 1.99, 1.90, 1.84]) * 1e-3
# Diagram 9, Rds(on)(Tj)/Rds(on)(25 C), VGS 10 V:
D9 = {-40: 0.742, 25: 1.0, 100: 1.463, 125: 1.679, 150: 1.934, 175: 2.228}
# Diagram 10, VGS(th) typ (147 uA): 2.793 V at 25 C, 2.016 V at 150 C
VTH_SHIFT150 = 2.016 - 2.793
# Diagram 15, V(BR)DSS typ: 95.5 V at -40 C, 100.0 V at 25 C
VBR_M40 = 95.5

# --- STUDY: docs/simulation.md, rev C, 60 V / 80 A double pulse, worst of best and high estimates
L11 = {"A": 3.57e-9, "B": 2.28e-9, "C": 3.53e-9}      # full-board FastHenry loop
LM = {"A": 1.53e-9, "B": 0.27e-9, "C": 1.14e-9}       # inductance the LS gate loop shares with the power loop
L22 = {"A": 16.9e-9, "B": 18.6e-9, "C": 21.7e-9}      # LS turn-on gate loop
PK = {  # (IDRIVEP, IDRIVEN) mA -> {"hs": (A,B,C) recovery spike, "ls": LS turn-off, "ven": vendor-model turn-off}
    (150, 300): {"hs": (60, 70, 61), "ls": (77, 72, 78), "ven": (86, 80, 87)},
    (300, 600): {"hs": (75, 101, 84), "ls": (86, 79, 88), "ven": (99, 91, 101)},
}
PK_SLOW_B = (88, 98)                                  # 150/300, slow-recovery bracket, phase B HS spike
RIPPLE_BUS_PP = 3.4                                   # V p-p, 48-50 kHz, worst 1-2 m network (simulation.md)
RIPPLE_BUS_PP_SHORT = 5.6                             # 0.3 m lead to a stiff supply
C_BANK_PART = {48: 0.80e-6, 60: 0.62e-6}              # TDK C3216X7S2A225K160AB at bias (STUDY inputs table)
N_BANK = 24
L_CABLE = (0.5e-6, 2e-6)                              # hot-plug study leads

# --- BOARD (tools/design.py @ 85cb311)
R6, R7, VREF5017 = 422e3, 49.9e3, 1.225              # lines 118-120
VM_NOW_RIPPLE = 11.9                                  # line 119 note: with FB ripple offset at 48 V in
R82, C76_NOM = 22.0, 2.2e-6                           # lines 221-222 (C76 = TDK C3216X7S2A225K160AB)
R41, R40, R42 = 10e3, 10e3, 100e3                     # lines 227-229
# board geometry (hardware/better-md80.kicad_pcb, KiCad python): gate lanes = GHx/GLx + GHx_G/GLx_G track length
LANE = {"GHA": 22.7, "GHB": 24.0, "GHC": 33.6, "GLA": 23.3, "GLB": 29.3, "GLC": 29.7}
L_MISO_MM, N_MISO_VIA = 14.0, 2
L_VDRAIN_MM = 11.6

# --- ASSUMED
ERR_BUDGET = 0.10          # V, total HS VDS monitor error allowed from the VDRAIN network (DC + ripple)
F_RIP_HI = 100e3           # highest bus-ripple component to track (2 x fsw)
V_MARGIN_RULE = 90.0       # V, peak VDS limit for picking IDRIVE (10 % under the 100 V rating)
L_PKG_HS = 0.5e-9          # HS package share of the loop (drain tab to source)
C_BIAS_KEEP = 0.4          # fraction of nominal capacitance an X7R 0402/0603 keeps at the applied DC bias (lower bound)
R_PD = 1.0                 # ohm, driver strong pull-down output resistance
L_TRACE_PER_MM = 0.6e-9    # H/mm, a 0.2-0.25 mm trace over a plane
L_FAULT = 0.5e-6           # H, phase short at the end of a 0.5 m motor lead
COLD_SPREAD = 0.9          # Rds(on) min / typ at -40 C
C_PER_MM, C_VIA, C_SDO = 0.14e-12, 0.3e-12, 5e-12   # trace, via, DRV SDO pin
V3V3_MAX = 3.3 * 1.05
T_BOARD_U4 = 100.0         # board temperature at U4, C (at most the FET shutdown thermistor reading)
VM_CEIL = 20.0             # V, highest VM for the 25 V parts left on the rail (C11, C12), 80 % of rating;
                           # C9 and C41 are 50 V since 12 Dec 2026 (the 25 V part had no stock)
C41_RATING = 50.0          # V, Murata GRM155R71H104KE14J

# --- block 05 final design (owner decisions of 11 Dec 2026): +16V rail, R6 576k / R7 49.9k 0.1 %, TPS62932 (30 V)
# read from block 05's calc/out/05_numbers.tex so the two notes cannot drift apart
_B5 = dict(__import__("re").findall(r"\\newcommand\{\\([A-Za-z]+)\}\{([^{}]*)\}",
                                     open(os.path.join(OUT, "05_numbers.tex"), encoding="utf-8").read()))
VM_RANGE = (float(_B5["bkVloR"]), float(_B5["bkVhiR"]))            # V, worst case, bus >= BUS_REG
VM_BUS12 = (float(_B5["bkVtwelvewR"]), float(_B5["bkVtwelvetR"]))  # V at the 12 V bus: worst, typical (dropout)
BUS_REG = float(_B5["bkVinokR"])                                    # V, worst-case bus above which VM is in range

# --- C40, the VM bulk capacitor. Murata SimSurfing (ds.murata.com/simserve), retrieved 2026-12-11:
#   GRM21BZ71E106KE15 (0805 10 uF 25 V X7R, the Murata equivalent of today's C40): C-DC bias, 25 C, AC 1 Vrms
#     -> 1.94 uF at 16.64 V (sha256 15b23e46...)
#   GRM31CD71H106KE11 (1206 10 uF 50 V X7T, +/-10 %): C-DC bias, 25 C, AC 1 Vrms -> 5.63 uF at 16.64 V (sha 6c368ade...)
#     C-Temp at DC 16.64 V, AC 0.1 Vrms: 5.42 uF at 25 C, minimum 4.73 uF at 125 C over -40..125 C (sha ba084f03...)
#     C-Temp at DC 15.16 V: 5.81 uF at 25 C, minimum 4.99 uF at 125 C (sha 0745641d...)
C40_OLD_EFF = 1.94e-6
C40_NEW_DCB = 5.63e-6
C40_NEW_25, C40_NEW_TMIN = 5.42e-6, 4.73e-6
C40_TOL = 0.10
C_VM_REQ = 10e-6           # DRV p.5 / p.58 / p.69: >= 10 uF local capacitance on VM

# MCU (DS13122 Rev 4): Table 53 p.113 VIH = 0.7 VDD, CIO 5 pF; Table 83 p.153 tsu(MI) 4 ns
C_MCU, T_SU_MI, VIH_FRAC = 5e-12, 4e-9, 0.7


def interp(v, xs, ys):
    return float(np.interp(v, xs, ys))


def macros(path):
    """Values of another block's \\newcommand macros (its calc/out/NN_numbers.tex), as strings."""
    import re
    txt = open(path, encoding="utf-8").read()
    return dict(re.findall(r"\\newcommand\{\\([A-Za-z]+)\}\{([^{}]*)\}", txt))


def k_vgs(vgs):
    """Rds(on) at VGS relative to 10 V, from the traced 25 C curve (Diagram 8)."""
    return interp(vgs, D8_VGS, D8_R25) / D8_R25[-1]


SLOPE_MAX = (QG_MAX - QGS_MAX - QGD_MAX) / (10.0 - V_PLAT)
SLOPE_TYP = (QG_TYP - QGS_TYP - QGD_TYP) / (10.0 - V_PLAT)


def qg(vgs, worst=True):
    return (QG_MAX + SLOPE_MAX * (vgs - 10.0)) if worst else (QG_TYP + SLOPE_TYP * (vgs - 10.0))


def tri(v):
    """(min, typ, max) VGSH and VGSL at VM = v, linear between the table rows, held at the 15 V row above it."""
    vv = min(max(v, VM_ROWS[0]), VM_ROWS[-1])
    return ([interp(vv, VM_ROWS, a) for a in (VGSH_MIN, VGSH_TYP, VGSH_MAX)],
            [interp(vv, VM_ROWS, a) for a in (VGSL_MIN, VGSL_TYP, VGSL_MAX)])


# =====================================================================================================================
sec("1  VM: gate-drive voltage against VM")
VM_NOW = put("VMnow", VREF5017 * (1 + R6 / R7), "%.2f")
put("VMnowRip", VM_NOW_RIPPLE, "%.1f")
put("kVgsEight", RDS_MAX8 / RDS_MAX10, "%.3f")             # table ratio check
put("kDEightTable", k_vgs(8.0), "%.3f")
put("ratioMaxTypTen", RDS_MAX10 / RDS_TYP10, "%.3f")
put("ratioMaxTypEight", RDS_MAX8 / RDS_TYP8, "%.3f")
put("RtwentyfiveTen", D8_R25[-1] * 1e3, "%.2f")
pts = {"BusW": VM_BUS12[0], "BusT": VM_BUS12[1], "Now": VM_NOW, "Lo": VM_RANGE[0], "Hi": VM_RANGE[1]}
for n, vm in pts.items():
    h, l = tri(vm)
    put("VM" + n, vm, "%.2f")
    put("VgshMin" + n, h[0]); put("VgshTyp" + n, h[1]); put("VgshMax" + n, h[2])
    put("VgslMin" + n, l[0]); put("VgslTyp" + n, l[1]); put("VgslMax" + n, l[2])
    put("kHs" + n, k_vgs(h[0]), "%.2f"); put("kLs" + n, k_vgs(l[0]), "%.2f")
    put("kHsTyp" + n, k_vgs(h[1]), "%.2f")
    put("RhsMax" + n, RDS_MAX10 * k_vgs(h[0]) * 1e3, "%.2f")
VM_MIN = put("VMmin", 15.0, "%.1f")
put("VMceil", VM_CEIL, "%.0f")
put("BusReg", BUS_REG, "%.1f")
put("RsixNew", 576, "%.0f")
put("VglsRegMax", VGLS_REG[2], "%.0f"); put("VglsAbs", DRV_VGLS_ABS, "%.0f")
put("VMabs", DRV_VM_ABS, "%.0f")
put("VMmargLo", VM_RANGE[0] - VM_MIN, "%.2f")
put("RatioCfortyOne", 100 * VM_RANGE[1] / C41_RATING, "%.0f")
put("RatioCfortyThree", 100 * VM_RANGE[1] / 100.0, "%.0f")
# old-filter ripple lowers VGSH at bus peaks (section 3), at the 85cb311 rail:
h12, _ = tri(VM_NOW)
# at the 12 V bus: current that keeps I^2 R equal to the in-range case (worst: VGSH min; typical: VGSH typ)
kLo, kLoTyp = k_vgs(tri(VM_RANGE[0])[0][0]), k_vgs(tri(VM_RANGE[0])[0][1])
kW, kT = k_vgs(tri(VM_BUS12[0])[0][0]), k_vgs(tri(VM_BUS12[1])[0][1])
put("DerateBusW", math.sqrt(kLo / kW), "%.2f"); put("DerateABusW", I_PK_AMP * math.sqrt(kLo / kW), "%.0f")
put("DerateBusT", math.sqrt(kLoTyp / kT), "%.2f"); put("DerateABusT", I_PK_AMP * math.sqrt(kLoTyp / kT), "%.0f")
put("VcpUvMargBusW", tri(VM_BUS12[0])[0][0] - 5.0, "%.2f")
put("UvloRiseMarg", VM_BUS12[0] - 9.0, "%.2f"); put("UvloFallMarg", VM_BUS12[0] - 8.8, "%.2f")
put("RecMinMarg", VM_BUS12[0] - DRV_VM_REC[0], "%.2f")

# C40: DRV VM capacitance
put("CfortyOld", C40_OLD_EFF * 1e6, "%.2f")
put("CfortyNewDcb", C40_NEW_DCB * 1e6, "%.2f"); put("CfortyNewTwentyFive", C40_NEW_25 * 1e6, "%.2f")
put("CfortyNewTmin", C40_NEW_TMIN * 1e6, "%.2f")
per_worst = C40_NEW_TMIN * (1 - C40_TOL)
put("CfortyPerWorst", per_worst * 1e6, "%.2f")
n_need = math.ceil(C_VM_REQ / per_worst)
put("CfortyN", n_need, "%d")
put("CfortyTwoWorst", 2 * per_worst * 1e6, "%.1f"); put("CfortyTwoTyp", 2 * C40_NEW_25 * 1e6, "%.1f")
put("CfortyThreeWorst", 3 * per_worst * 1e6, "%.1f"); put("CfortyThreeTyp", 3 * C40_NEW_25 * 1e6, "%.1f")
put("CfortyOldN", C_VM_REQ / C40_OLD_EFF, "%.1f")

# =====================================================================================================================
sec("2  charge pump and VGLS budget, 6 FETs at 50 kHz")
put("SlopeMax", SLOPE_MAX * 1e9, "%.2f"); put("SlopeTyp", SLOPE_TYP * 1e9, "%.2f")
put("fpwm", F_PWM / 1e3, "%.0f")
budget_rows = []
for key, vm in (("Hi", VM_RANGE[1]), ("Now", VM_NOW), ("BusW", VM_BUS12[0])):
    h, l = tri(vm)
    cap = interp(min(vm, 15.0), VM_ROWS, I_ROW)
    qh, ql = qg(h[2]), qg(l[2])
    ih, il = 3 * qh * F_PWM, 3 * ql * F_PWM
    put("QgH" + key, qh * 1e9, "%.1f"); put("QgL" + key, ql * 1e9, "%.1f")
    put("Ivcp" + key, ih * 1e3, "%.1f"); put("Ivgls" + key, il * 1e3, "%.1f")
    put("Icap" + key, cap * 1e3, "%.0f")
    put("UseH" + key, 100 * ih / cap, "%.0f"); put("UseL" + key, 100 * il / cap, "%.0f")
    budget_rows.append((vm, ih, il, cap))
hW, lW = tri(VM_BUS12[0])
put("FpwmBusW", interp(VM_BUS12[0], VM_ROWS, I_ROW) / (3 * max(qg(hW[2]), qg(lW[2]))) / 1e3, "%.0f")
capT = interp(VM_BUS12[1], VM_ROWS, I_ROW)
hT, lT = tri(VM_BUS12[1])
put("IcapBusT", capT * 1e3, "%.1f")
put("UseHBusT", 100 * 3 * qg(hT[1], worst=False) * F_PWM / capT, "%.0f")
put("UseLBusT", 100 * 3 * qg(lT[1], worst=False) * F_PWM / capT, "%.0f")
QG12 = qg(12.0); QG125 = qg(12.5)
put("QgTwelve", QG12 * 1e9, "%.1f"); put("QgTwelveHalf", QG125 * 1e9, "%.1f")
put("IgateAvg", QG125 * F_PWM * 1e3, "%.1f")
I_VCP15 = 3 * QG12 * F_PWM; I_VGLS15 = 3 * QG125 * F_PWM
VH = VM_RANGE[1]
P_DRV = I_VCP15 * (VH + V_BUS_MAX) + I_VGLS15 * VH + I_VM[1] * VH
put("Pvcp", I_VCP15 * (VH + V_BUS_MAX), "%.2f"); put("Pvgls", I_VGLS15 * VH, "%.2f"); put("Pvm", I_VM[1] * VH, "%.2f")
put("Pdrv", P_DRV, "%.2f"); put("TjDrv", T_BOARD_U4 + PSI_JB * P_DRV, "%.0f"); put("TboardUfour", T_BOARD_U4, "%.0f")
# storage caps
C44_EFF = 1e-6 * C_BIAS_KEEP; C45_EFF = 1e-6 * C_BIAS_KEEP
put("CbiasKeep", 100 * C_BIAS_KEEP, "%.0f")
put("DroopVcp", QG12 / C44_EFF, "%.2f"); put("DroopVcpThree", 3 * QG12 / C44_EFF, "%.2f")
put("DroopVgls", QG125 / C45_EFF, "%.2f")
put("DroopVcpNom", QG12 / 1e-6, "%.2f")

# =====================================================================================================================
sec("3  VDRAIN")
I_VCP_NOW = 3 * qg(tri(VM_NOW)[0][2]) * F_PWM
I_VD_NOW_MAX = I_VDRAIN[1] + I_VCP_NOW
I_VD_NOW_TYP = I_VDRAIN[0] + 3 * qg(tri(VM_NOW)[0][1], worst=False) * F_PWM
I_VD_NEW_MAX = I_VDRAIN[1] + I_VCP15
put("IvdNowMax", I_VD_NOW_MAX * 1e3, "%.1f"); put("IvdNowTyp", I_VD_NOW_TYP * 1e3, "%.1f")
put("IvdNewMax", I_VD_NEW_MAX * 1e3, "%.1f")
put("OffNowMax", R82 * I_VD_NOW_MAX, "%.2f"); put("OffNowTyp", R82 * I_VD_NOW_TYP, "%.2f")
put("OffDocLo", R82 * I_VDRAIN[0] * 1e3, "%.0f"); put("OffDocHi", R82 * I_VDRAIN[1] * 1e3, "%.0f")
C76_48, C76_60 = C_BANK_PART[48], C_BANK_PART[60]
TAU48, TAU60 = R82 * C76_48, R82 * C76_60
put("CsevenSixFE", C76_48 * 1e6, "%.2f"); put("CsevenSixSZ", C76_60 * 1e6, "%.2f")
put("TauOldFE", TAU48 * 1e6, "%.1f"); put("TauOldSZ", TAU60 * 1e6, "%.1f")
put("FcOldFE", 1 / (2 * math.pi * TAU48) / 1e3, "%.1f"); put("FcOldSZ", 1 / (2 * math.pi * TAU60) / 1e3, "%.1f")
A_RIP = RIPPLE_BUS_PP / 2
put("RipPP", RIPPLE_BUS_PP, "%.1f"); put("RipA", A_RIP, "%.2f"); put("RipPPShort", RIPPLE_BUS_PP_SHORT, "%.1f")


def err(tau, f, a=A_RIP):
    x = 2 * math.pi * f * tau
    return a * x / math.sqrt(1 + x * x)


put("ErrOldFifty", err(TAU60, 50e3), "%.2f"); put("ErrOldHundred", err(TAU60, 100e3), "%.2f")
# time per 20 us period in which the dip exceeds the 0.45 V minimum trip of the 0.5 V code (at zero current)
x_thr = 0.45 / err(TAU60, 50e3)
t_dip = (math.pi - 2 * math.asin(x_thr)) / (2 * math.pi) / F_PWM
put("TdipOld", t_dip * 1e6, "%.1f")
put("ShxContOld", A_RIP + R82 * I_VD_NOW_MAX, "%.1f")
put("ShxContOldShort", RIPPLE_BUS_PP_SHORT / 2 + R82 * I_VD_NOW_MAX, "%.1f")
put("VgshDipOld", h12[0] - A_RIP, "%.1f")
put("kDipOld", k_vgs(h12[0] - A_RIP), "%.2f")
# switching spike at LS turn-off: share of loop inductance above SHx
spike = {}
for ph in "ABC":
    fu = (L11[ph] - LM[ph]) / L11[ph]
    fl = L_PKG_HS / L11[ph]
    i = "ABC".index(ph)
    dv_b = PK[(150, 300)]["ls"][i] - V_BUS_MAX
    dv_v = PK[(150, 300)]["ven"][i] - V_BUS_MAX
    put("Fup" + ph, fu, "%.2f"); put("Flo" + ph, fl, "%.2f")
    put("DvB" + ph, dv_b, "%.0f"); put("DvV" + ph, dv_v, "%.0f")
    put("ShxB" + ph, fu * dv_b + VSD_MAX, "%.1f"); put("ShxV" + ph, fu * dv_v + VSD_MAX, "%.1f")
    put("ShxLo" + ph, fl * dv_v + VSD_MAX, "%.1f")
    spike[ph] = (fu * dv_b + VSD_MAX, fu * dv_v + VSD_MAX, fl * dv_v + VSD_MAX)
DV_MAX = max(PK[(150, 300)]["ven"]) - V_BUS_MAX
put("DvMax", DV_MAX, "%.0f")
put("TauSlewSpike", DV_MAX / DRV_SLEW, "%.1f")           # us, first-order: slew = dV / tau
put("SlewOldSpike", DV_MAX / (TAU60 * 1e6), "%.2f")
# hot-plug
C_BUS60 = N_BANK * C_BANK_PART[60]
put("CbusSZ", C_BUS60 * 1e6, "%.1f")
for nm, L in (("Short", L_CABLE[0]), ("Long", L_CABLE[1])):
    w = 1 / math.sqrt(L * C_BUS60)
    s_in = V_BUS_MAX * w
    s_old = V_BUS_MAX * w / math.sqrt(1 + (w * TAU60) ** 2)
    put("Lcab" + nm, L * 1e6, "%.1f")
    put("SlewHp" + nm, s_in / 1e6, "%.1f"); put("SlewHpOld" + nm, s_old / 1e6, "%.1f")
put("Iinrush", C_BUS60 * DRV_SLEW * 1e6, "%.0f")
put("Rpc", V_BUS_MAX / (C_BUS60 * DRV_SLEW * 1e6), "%.1f")
put("RpcDamp", 2 * math.sqrt(L_CABLE[1] / C_BUS60), "%.2f")
# requirements for the new network
put("ErrBudget", ERR_BUDGET * 1e3, "%.0f")
R_MAXDC = 0.5 * ERR_BUDGET / I_VD_NEW_MAX
R_NEW, C_NEW = 1.0, 47e-9
xr = (ERR_BUDGET - R_NEW * 1.01 * I_VD_NEW_MAX) / A_RIP          # ripple share left after the DC offset of R_NEW
TAU_MAX = xr / math.sqrt(1 - xr * xr) / (2 * math.pi * F_RIP_HI)
put("RmaxDc", R_MAXDC, "%.1f"); put("TauMax", TAU_MAX * 1e9, "%.0f"); put("FripHi", F_RIP_HI / 1e3, "%.0f")
put("ErrRipLeft", xr * A_RIP * 1e3, "%.0f")
put("CmaxNew", TAU_MAX / R_NEW * 1e9, "%.0f")
put("SlewRegen", 3.0 / 12.4, "%.2f")      # sim/out/bus_surge.txt: 5 A regen, 60 -> 63 V in 12.4 us (STUDY)
TAU_NEW = R_NEW * C_NEW * 1.05 * 1.01
put("Rnew", R_NEW, "%.0f"); put("Cnew", C_NEW * 1e9, "%.0f"); put("TauNew", TAU_NEW * 1e9, "%.0f")
put("FcNew", 1 / (2 * math.pi * R_NEW * C_NEW) / 1e6, "%.1f")
E_DC_NEW = R_NEW * 1.01 * I_VD_NEW_MAX
E_RIP_NEW = err(TAU_NEW, F_RIP_HI)
put("EdcNew", E_DC_NEW * 1e3, "%.0f"); put("EripNew", E_RIP_NEW * 1e3, "%.0f"); put("EtotNew", (E_DC_NEW + E_RIP_NEW) * 1e3, "%.0f")
put("EripNewFifty", err(TAU_NEW, 50e3) * 1e3, "%.0f")
# review's proposal 10 ohm + 47 nF
TAU_REV = 10 * 47e-9
put("FcRev", 1 / (2 * math.pi * TAU_REV) / 1e3, "%.0f")
put("EdcRev", 10 * I_VD_NEW_MAX * 1e3, "%.0f"); put("EripRev", err(TAU_REV, F_RIP_HI) * 1e3, "%.0f")
put("EripRevFifty", err(TAU_REV, 50e3) * 1e3, "%.0f")
put("PulseRev", 0.15 * 10, "%.1f")
# gate-charge pulse through the new R
put("PulseNew", 0.15 * R_NEW, "%.2f"); put("PulseNewMax", 1.0 * R_NEW, "%.1f")
# damping of the trace with C
for nm, Lmm in (("Now", L_VDRAIN_MM), ("Kelvin", 25.0)):
    L = Lmm * L_TRACE_PER_MM
    z0 = math.sqrt(L / C_NEW)
    put("Ltr" + nm, L * 1e9, "%.0f"); put("Lmm" + nm, Lmm, "%.1f"); put("Zo" + nm, z0, "%.2f"); put("Qtr" + nm, z0 / R_NEW, "%.2f")
# slews with the new network (follows the bus)
put("SlewRipFifty", math.pi * F_PWM * RIPPLE_BUS_PP / 1e6, "%.2f")
put("SlewRipHundred", 2 * math.pi * F_RIP_HI * A_RIP / 1e6, "%.2f")
put("SlewRipShort", 2 * math.pi * F_RIP_HI * RIPPLE_BUS_PP_SHORT / 2 / 1e6, "%.2f")
put("SlewSpikeNew", DV_MAX / (TAU_NEW * 1e6), "%.0f")
put("PrNew", (I_VD_NEW_MAX ** 2) * R_NEW * 1e3, "%.2f")

# =====================================================================================================================
sec("4  IDRIVE and TDRIVE")
IP, IN = 0.150, 0.300
put("Ip", IP * 1e3, "%.0f"); put("In", IN * 1e3, "%.0f")
put("TrTyp", QGD_TYP / IP * 1e9, "%.0f"); put("TrMax", QGD_MAX / IP * 1e9, "%.0f")
put("TfTyp", QGD_TYP / IN * 1e9, "%.0f"); put("TfMax", QGD_MAX / IN * 1e9, "%.0f")
put("DvdtOn", V_BUS_MAX / (QGD_TYP / IP) / 1e9, "%.2f"); put("DvdtOff", V_BUS_MAX / (QGD_TYP / IN) / 1e9, "%.2f")
put("DvdtOffSix", V_BUS_MAX / (QGD_TYP / 0.6) / 1e9, "%.2f")
put("InMax", SHX_SLEW_REC * QGD_TYP / V_BUS_MAX * 1e3, "%.0f")
put("MarginRule", V_MARGIN_RULE, "%.0f"); put("VbrMforty", VBR_M40, "%.1f")
put("TchargeP", QG12 / IP * 1e9, "%.0f"); put("TchargeN", QG125 / IN * 1e9, "%.0f")
put("TdriveMargin", TDRIVE_SET / (QG12 / IP), "%.2f")
put("TdriveMarginNew", 2 * TDRIVE_SET / (QG12 / IP), "%.2f")

# =====================================================================================================================
sec("5  dead time")
qgv_typ = qg(tri(VM_RANGE[0])[0][1], worst=False)
t_det_typ = (qgv_typ - QGTH_TYP) / IN
t_det_hs = (QG12 - QGTH_TYP) / IN
t_det_ls = (QG125 - QGTH_TYP) / IN
put("TdetTyp", t_det_typ * 1e9, "%.0f"); put("TdetHs", t_det_hs * 1e9, "%.0f"); put("TdetLs", t_det_ls * 1e9, "%.0f")
dt_lo = t_det_typ + T_DEAD
dt_hi = max(t_det_hs, t_det_ls) + T_DEAD + T_HS_EXTRA
put("DtLo", dt_lo * 1e9, "%.0f"); put("DtHi", dt_hi * 1e9, "%.0f")
put("DvDtHi", V_BUS_MAX * dt_hi * F_PWM, "%.2f"); put("DutyDtHi", 100 * dt_hi * F_PWM, "%.1f")
put("DvDtLo", V_BUS_MAX * dt_lo * F_PWM, "%.2f"); put("DutyDtLo", 100 * dt_lo * F_PWM, "%.1f")
put("McuDt", 150, "%.0f")

# =====================================================================================================================
sec("6  gate resistors and gate loop")
LMM = max(L22[p] / LANE["GL" + p] for p in "ABC")
put("LperMm", LMM * 1e9, "%.2f")
rows = []
for n in ("GHA", "GHB", "GHC", "GLA", "GLB", "GLC"):
    L = L22[n[-1]] if n.startswith("GL") else LANE[n] * LMM
    z0 = math.sqrt(L / CISS_TYP)
    q0 = z0 / RG_MIN
    rneed = max(0.0, z0 - RG_MIN)
    q22 = z0 / (RG_MIN + 2.2)
    put("Lg" + n, L * 1e9, "%.1f"); put("Lane" + n, LANE[n], "%.1f"); put("Zg" + n, z0, "%.2f")
    put("Qz" + n, q0, "%.1f"); put("Rneed" + n, rneed, "%.2f"); put("Qtt" + n, q22, "%.2f")
    rows.append((n, L, z0, q0, rneed, q22))
put("RneedMax", max(r[4] for r in rows), "%.2f"); put("QttMax", max(r[5] for r in rows), "%.2f")
put("QzMax", max(r[3] for r in rows), "%.1f")
VTH_HOT = VTH_MIN25 + VTH_SHIFT150
put("VthShift", VTH_SHIFT150, "%.2f"); put("VthHot", VTH_HOT, "%.2f")
for nm, rx in (("Zero", 0.0), ("TT", 2.2)):
    rt = RG_MAX + rx + R_PD
    put("Rtot" + nm, rt, "%.1f"); put("Dvg" + nm, IP * rt, "%.2f"); put("IpAllow" + nm, VTH_HOT / rt * 1e3, "%.0f")
put("DvgTTThree", 0.3 * (RG_MAX + 2.2 + R_PD), "%.2f")

# =====================================================================================================================
sec("7  VDS over-current monitor")
R_HOT10 = RDS_MAX10 * D9[150]
put("Dnine", D9[150], "%.3f"); put("DnineCold", D9[-40], "%.3f")
put("RhotTen", R_HOT10 * 1e3, "%.2f")
h15, l15 = tri(VM_RANGE[0])
R_HOT_HS = R_HOT10 * k_vgs(h15[0]); R_HOT_LS = R_HOT10 * k_vgs(l15[0])
put("RhotHs", R_HOT_HS * 1e3, "%.2f"); put("RhotLs", R_HOT_LS * 1e3, "%.2f")
R_HOT_NOW = R_HOT10 * k_vgs(tri(VM_NOW)[0][0])
put("RhotNow", R_HOT_NOW * 1e3, "%.2f")
R_COLD = RDS_TYP10 * D9[-40] * COLD_SPREAD
put("Rcold", R_COLD * 1e3, "%.2f")
I_RIP = RIPPLE_PP_MAX / 2
put("Irip", I_RIP, "%.2f")
choice = {}
for nm, ipk in (("Amp", I_PK_AMP), ("Rms", I_PK_RMS)):
    i_leg = ipk + I_RIP
    v_need = i_leg * R_HOT_HS + E_RIP_NEW
    put("Ileg" + nm, i_leg, "%.1f"); put("Vneed" + nm, v_need, "%.3f")
    code = next(c for c in VDS_CODES if c[1] > v_need)
    choice[nm] = code
    put("Code" + nm, code[0], "%.1f"); put("CodeMin" + nm, code[1], "%.2f"); put("CodeMax" + nm, code[2], "%.2f")
    put("Marg" + nm, 100 * (code[1] / v_need - 1), "%.0f")
    i_trip_max = (code[2] + E_DC_NEW) / R_COLD
    put("ItripMax" + nm, i_trip_max, "%.0f")
    put("ItripMinHot" + nm, code[1] / R_HOT_HS, "%.0f")
    didt = V_BUS_MAX / L_FAULT
    t_off = QG12 / I_SOFT
    for d in OCP_DEGS:
        put("Ipk%s%s" % (nm, ["One", "Two", "Four", "Eight"][OCP_DEGS.index(d)]), i_trip_max + didt * (d + t_off), "%.0f")
put("Didt", V_BUS_MAX / L_FAULT / 1e6, "%.0f"); put("Toff", QG12 / I_SOFT * 1e9, "%.0f"); put("Idpulse", ID_PULSE, "%.0f")
put("Lfault", L_FAULT * 1e6, "%.1f")
# present board with the firmware setting (0.45 V does not exist; nearest codes 0.4 / 0.5)
for code in (VDS_CODES[2], VDS_CODES[3]):
    tag = "Four" if code[0] == 0.4 else "Five"
    put("ItripNowHot" + tag, code[1] / R_HOT_NOW, "%.0f")
    put("ItripNowHotHs" + tag, (code[1] + R82 * I_VD_NOW_MAX) / R_HOT_NOW, "%.0f")
put("VlegNowAmp", (I_PK_AMP + I_RIP) * R_HOT_NOW, "%.2f")
put("ItripColdFw", 0.45 / (RDS_MAX10), "%.0f")
put("ItripHotFw", 0.45 / (RDS_MAX10 * 1.5), "%.0f")

# ---- 7b  VDS_LVL and OCP_DEG for the derated peak (DECISION 11 Dec 2026), from block 04's firmware trip
sec("7b VDS_LVL for the derated peak")
CS = macros(os.path.join(OUT, "04_numbers.tex"))
I_TRIP = float(CS["csItrip"])                # A, firmware trip (measured), block 04
I_TRIP_HI = float(CS["csItripHi"])           # A, highest true current the firmware trip may miss, block 04
EG_RAW = float(CS["csegRawFrac"])            # gain error, zero-cal only, block 04
OFF_FW = float(CS["csoffFwPrec"])            # A, zero-cal offset at the chosen gain, block 04
K_OS = float(CS["csKos"]) / 100              # loop overshoot allowance (ASSUMED in block 04)
I_NOISE = float(CS["csInoise"])              # A (ASSUMED in block 04)
I_CMD = float(CS["csIcmd"])                  # A, largest command (DECISION, block 01 via block 04)
L_LL_MIN = min(m["L_LL"] for m in RI["motors"]["value"].values())   # H, smallest example winding (AK70-10)
T_PWM = 1 / F_PWM
put("ItripFw", I_TRIP, "%.0f"); put("ItripFwHi", I_TRIP_HI, "%.1f"); put("Icmd", I_CMD, "%.0f")
put("LllMin", L_LL_MIN * 1e6, "%.0f")
# one PWM period of the full bus across the smallest line-line winding: the rise the firmware's one-period lag allows
DI_LAG = V_BUS_MAX * T_PWM / L_LL_MIN
put("DiLag", DI_LAG, "%.1f")
I_VDS = I_TRIP_HI + I_RIP + DI_LAG           # instantaneous: highest missed sample + half ripple + lag rise
put("Ivds", I_VDS, "%.1f")
V_NEED_N = I_VDS * R_HOT_HS + E_RIP_NEW
put("VneedN", V_NEED_N, "%.3f"); put("VneedNls", I_VDS * R_HOT_LS, "%.3f")
CODE_N = next(c for c in VDS_CODES if c[1] > V_NEED_N)
put("CodeN", CODE_N[0], "%.1f"); put("CodeNmin", CODE_N[1], "%.2f"); put("CodeNmax", CODE_N[2], "%.2f")
put("MargN", 100 * (CODE_N[1] / V_NEED_N - 1), "%.0f")
# sensitivity: the largest command for which this code still holds (block 04's rule run backwards, no rounding)
_i_vds = (CODE_N[1] - E_RIP_NEW) / R_HOT_HS
_i_hi = _i_vds - I_RIP - DI_LAG
_i_trip = _i_hi * (1 - EG_RAW) - OFF_FW
_i_true = (_i_trip - OFF_FW) / (1 + EG_RAW)
put("IcmdMaxN", (_i_true - I_RIP - I_NOISE) / (1 + K_OS), "%.1f")
CODE_BELOW = VDS_CODES[VDS_CODES.index(CODE_N) - 1]
put("CodeBelow", CODE_BELOW[0], "%.1f"); put("CodeBelowMin", CODE_BELOW[1], "%.2f")
put("ItripMinHotN", CODE_N[1] / R_HOT_HS, "%.0f")            # lowest current it can trip at (hot HS, VGSH min)
put("ItripMinHotNls", CODE_N[1] / R_HOT_LS, "%.0f")
I_TRIPMAX_N = (CODE_N[2] + E_DC_NEW) / R_COLD
put("ItripMaxN", I_TRIPMAX_N, "%.0f")
put("ItripTypN", CODE_N[0] / (RDS_TYP10 * k_vgs(tri(VM_RANGE[0])[0][1])), "%.0f")   # typ code, 25 C, VGSH typ
DIDT60 = V_BUS_MAX / L_FAULT
for d, nm in zip(OCP_DEGS, ["One", "Two", "Four", "Eight"]):
    put("IpkN" + nm, I_TRIPMAX_N + DIDT60 * (d + QG12 / I_SOFT), "%.0f")

# VBUS measurement error (index 0: uncalibrated, 1: one-point calibrated at 25 C with VREFINT tracking)
DL = macros(os.path.join(OUT, "03_numbers.tex"))
K_DIV = float(DL["dlKdivNew"])               # VBUS / V(PA3), block 03 (R1 100k / R2 3.65k)
E_DIV = (float(DL["dlErrNew"]) / 100, float(DL["dlErrCal"]) / 100)   # divider ratio error, block 03
E_VREF = (0.015, 7.5e-3 / 1.212)             # +3V3A (TLV755P SBVS320D 5.5) / VREFINT spread (DS13122 Table 20)
E_ADC_G = (8.1 / 4096, 0.0)                  # ADC gain error, 8.1 LSB max (DS13122 Table 63); removed by the 1-point cal
N_ADC_OFF = (6.0, 0.5)                       # ADC offset 6 LSB max (DS13122 Table 63); after cal: half an LSB
LSB_BUS = K_DIV * 3.3 / 4096
D_VB = tuple(E_DIV[i] + E_VREF[i] + E_ADC_G[i] for i in (0, 1))
E_VB_OFF = tuple(N_ADC_OFF[i] * LSB_BUS for i in (0, 1))
put("Kdiv", K_DIV, "%.2f"); put("LsbBus", LSB_BUS * 1e3, "%.1f")
put("EdivU", 100 * E_DIV[0], "%.2f"); put("EdivC", 100 * E_DIV[1], "%.2f")
put("EvrefU", 100 * E_VREF[0], "%.1f"); put("EvrefC", 100 * E_VREF[1], "%.2f"); put("EadcG", 100 * E_ADC_G[0], "%.2f")
put("DvbU", 100 * D_VB[0], "%.2f"); put("DvbC", 100 * D_VB[1], "%.2f")
put("EvbOffU", E_VB_OFF[0], "%.3f"); put("EvbOffC", E_VB_OFF[1], "%.3f")

# low bus: VM 9.05 V worst at a 12 V bus (block 05), current limit scaled by DerateBusW (section 1)
# VBUS reading below which firmware uses the low-bus limit and code: at or above the highest reading of a true
# BUS_REG bus (uncalibrated), so every bus below the knee is covered
VLB_SW = math.ceil(BUS_REG * (1 + D_VB[0]) + E_VB_OFF[0])
D_LB = math.sqrt(kLo / kW)
put("VlbSw", VLB_SW, "%.0f")
VGSH_LB = tri(VM_BUS12[0])[0][0]
R_HOT_LB = R_HOT10 * k_vgs(VGSH_LB)
put("VgshLb", VGSH_LB, "%.2f"); put("kLb", k_vgs(VGSH_LB), "%.2f"); put("RhotLb", R_HOT_LB * 1e3, "%.2f")
I_CMD_LB = I_CMD * D_LB
put("IcmdLbT", I_CMD * math.sqrt(kLoTyp / kT), "%.0f")
I_TRUE_LB = I_CMD_LB * (1 + K_OS) + I_RIP + I_NOISE
I_TRIP_LB = math.ceil(I_TRUE_LB * (1 + EG_RAW) + OFF_FW)
I_TRIP_LB_HI = (I_TRIP_LB + OFF_FW) / (1 - EG_RAW)
put("IcmdLb", I_CMD_LB, "%.1f"); put("ItrueLb", I_TRUE_LB, "%.1f"); put("ItripLb", I_TRIP_LB, "%.0f")
put("ItripLbHi", I_TRIP_LB_HI, "%.1f")
F_PWM_LB = interp(VM_BUS12[0], VM_ROWS, I_ROW) / (3 * max(qg(hW[2]), qg(lW[2])))   # = gdFpwmBusW
VLB_HYS = 1.0                # V, hysteresis of the low-bus switch: leave it above VLB_SW + 1 V (ASSUMED)
put("VlbHys", VLB_HYS, "%.0f"); put("VlbLeave", VLB_SW + VLB_HYS, "%.0f")
VB_LB_TRUE = (VLB_SW + VLB_HYS + E_VB_OFF[0]) / (1 - D_VB[0])   # highest true bus with the low-bus code in use
DI_LAG_LB = VB_LB_TRUE / F_PWM_LB / L_LL_MIN
put("VbLbTrue", VB_LB_TRUE, "%.1f"); put("DiLagLb", DI_LAG_LB, "%.1f")
I_VDS_LB = I_TRIP_LB_HI + I_RIP + DI_LAG_LB
V_NEED_LB = I_VDS_LB * R_HOT_LB + E_RIP_NEW
put("IvdsLb", I_VDS_LB, "%.1f"); put("VneedLb", V_NEED_LB, "%.3f")
put("VneedLbAtN", I_VDS_LB * R_HOT_LB + E_RIP_NEW, "%.3f")
CODE_LB = next(c for c in VDS_CODES if c[1] > V_NEED_LB)
put("CodeLb", CODE_LB[0], "%.1f"); put("CodeLbMin", CODE_LB[1], "%.2f"); put("CodeLbMax", CODE_LB[2], "%.2f")
put("MargLb", 100 * (CODE_LB[1] / V_NEED_LB - 1), "%.0f")
put("NcodeFailsLb", "\\bad" if CODE_N[1] <= V_NEED_LB else "\\ok")
put("ItripNAtLb", CODE_N[1] / R_HOT_LB, "%.0f")
put("ItripMinHotLb", CODE_LB[1] / R_HOT_LB, "%.0f")
I_TRIPMAX_LB = (CODE_LB[2] + E_DC_NEW) / R_COLD
put("ItripMaxLb", I_TRIPMAX_LB, "%.0f")
put("DidtLb", VB_LB_TRUE / L_FAULT / 1e6, "%.0f")
for d, nm in zip(OCP_DEGS, ["One", "Two", "Four", "Eight"]):
    put("IpkLb" + nm, I_TRIPMAX_LB + VB_LB_TRUE / L_FAULT * (d + QG12 / I_SOFT), "%.0f")
# the low-bus code used at 60 V by mistake (fault peak), to show why it must not stay set above the knee
put("IpkLbAtSixty", I_TRIPMAX_LB + DIDT60 * (OCP_DEGS[0] + QG12 / I_SOFT), "%.0f")

# =====================================================================================================================
sec("8  logic pins and SPI")
C_LINE = C_MCU + C_SDO + L_MISO_MM * C_PER_MM + N_MISO_VIA * C_VIA
C_DES = 1.2 * C_LINE
put("Cline", C_LINE * 1e12, "%.1f"); put("Cdes", C_DES * 1e12, "%.1f")
K_VIH = math.log(1 / (1 - VIH_FRAC))
put("Kvih", K_VIH, "%.3f")


def fmax(r):
    return 1 / (2 * (T_D_SDO + K_VIH * r * C_DES + T_SU_MI))


put("TrNow", K_VIH * R41 * C_DES * 1e9, "%.0f")
put("FmaxNow", fmax(R41) / 1e6, "%.1f")
R_MIN = V3V3_MAX / I_OD_MAX
put("Vpu", V3V3_MAX, "%.2f"); put("Rmin", R_MIN, "%.0f")
for nm, f in (("Ten", 10e6), ("Five", 5e6)):
    rmax = (0.5 / f - T_D_SDO - T_SU_MI) / (K_VIH * C_DES)
    put("RmaxSpi" + nm, rmax, "%.0f")
R41_NEW = 1000.0
put("RfourOneNew", R41_NEW, "%.0f"); put("FmaxNew", fmax(R41_NEW) / 1e6, "%.1f")
put("IsinkNew", V3V3_MAX / R41_NEW * 1e3, "%.2f"); put("TrNew", K_VIH * R41_NEW * C_DES * 1e9, "%.0f")
put("FspiNew", 5.0, "%.0f"); put("SpiMargin", fmax(R41_NEW) / 5e6, "%.1f")
put("IsinkFault", V3V3_MAX / R40 * 1e3, "%.2f")
put("IenSrc", (3.3 / R42 + 3.3 / 100e3) * 1e6, "%.0f")

# =====================================================================================================================
sec("9  firmware undervoltage trip (O13)")
BK = macros(os.path.join(OUT, "05_numbers.tex"))
# block 05's dropout model (its section "Dropout", eq. V = D VIN - I [D RDS1 + (1-D) RDS2 + RL]), with its inputs:
# LM5017 SNVS783K Table 6.6 tON test points -> K = tON VIN / RON (min, typ, max), linear in VIN between points
TON_TAB = [(10, 250e3, 1880e-9, 3200e-9, 4425e-9), (32, 100e3, 270e-9, 350e-9, 460e-9),
           (48, 100e3, 188e-9, 250e-9, 336e-9), (75, 250e3, 250e-9, 370e-9, 500e-9)]
KV = np.array([r[0] for r in TON_TAB], float)
KTAB = np.array([[r[c] * r[0] / r[1] for r in TON_TAB] for c in (2, 3, 4)])
TOFF5017 = (200e-9, 144e-9)             # worst (TI's eq. 10 value) / typ (Table 6.6), as block 05
RDS1_5017, RDS2_5017 = (1.8, 0.8), (1.0, 0.45)   # ohm worst (max) / typ, Table 6.5
RL1 = (float(BK["bkRdcnewhot"]) * 1e-3, float(BK["bkRdcnewtyp"]) * 1e-3)  # ohm, L1 DCR max at 100 C / typ, block 05
RON5017 = 130e3                          # R5, DECISION 11 Dec 2026 (block 05)
I_VM_B5 = float(BK["bkIvmmax"]) * 1e-3   # A, VM load bound (block 05)
P5IN_B5 = float(BK["bkPfivein"])         # W, 5 V buck input power (block 05)
R_FB_B5 = 600e3                          # ohm, feedback divider, as block 05's load function
put("IvmBfive", I_VM_B5 * 1e3, "%.0f"); put("PfiveBfive", P5IN_B5, "%.2f")
put("RlW", RL1[0] * 1e3, "%.0f"); put("RlT", RL1[1] * 1e3, "%.0f"); put("RonFs", RON5017 / 1e3, "%.0f")
put("VlbSwExact", BUS_REG * (1 + D_VB[0]) + E_VB_OFF[0], "%.2f")


def vm_bus(vb, worst=True):
    """VM in dropout at bus vb (block 05's model); capped at the lowest regulated VM above the knee."""
    c = 0 if worst else 1
    ton = float(np.interp(vb, KV, KTAB[0 if worst else 1])) * RON5017 / vb
    d = ton / (ton + TOFF5017[c])
    v = d * vb
    for _ in range(40):
        v = d * vb - (I_VM_B5 + P5IN_B5 / v + v / R_FB_B5) * (d * RDS1_5017[c] + (1 - d) * RDS2_5017[c] + RL1[c])
    return v


def bus_for_vm(vreq, worst=True):
    lo, hi = 6.0, 30.0
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        if vm_bus(mid, worst) >= vreq:
            hi = mid
        else:
            lo = mid
    return hi


V12W, V12T = vm_bus(12.0, True), vm_bus(12.0, False)
put("VmTwelveW", V12W, "%.2f"); put("VmTwelveT", V12T, "%.2f")
put("VmTwelveWbk", float(BK["bkVtwelvewR"]), "%.2f"); put("VmTwelveTbk", float(BK["bkVtwelvetR"]), "%.2f")
CHECK_05 = max(abs(V12W - float(BK["bkVtwelvewR"])), abs(V12T - float(BK["bkVtwelvetR"])))
put("CheckFive", CHECK_05 * 1e3, "%.0f")
if CHECK_05 > 0.02:
    print("WARNING: dropout model differs from block 05's published 12 V values by %.3f V" % CHECK_05)
put("SlopeW", (vm_bus(12.5, True) - vm_bus(11.5, True)), "%.2f")
put("SlopeT", (vm_bus(12.5, False) - vm_bus(11.5, False)), "%.2f")
UV_F = (8.0, 8.8)            # V, DRV VM UVLO falling, min / max (DRV p.12)
UV_R = (8.2, 9.0)            # V, DRV VM UVLO rising, min / max (DRV p.12)
VON5017 = (float(BK["bkVonmin"]), float(BK["bkVonmax"]))    # LM5017 UVLO turn-on, block 05
VOFF5017 = (float(BK["bkVoffmin"]), float(BK["bkVoffmax"]))  # LM5017 UVLO turn-off, block 05
put("UvlofMax", UV_F[1], "%.1f"); put("UvlofMin", UV_F[0], "%.1f"); put("UvlorMax", UV_R[1], "%.1f")
put("VonFsMax", VON5017[1], "%.2f"); put("VoffFsMax", VOFF5017[1], "%.2f")
for nm, v in (("FallMax", UV_F[1]), ("FallMin", UV_F[0]), ("RiseMax", UV_R[1])):
    put("Bus" + nm + "W", bus_for_vm(v, True), "%.2f"); put("Bus" + nm + "T", bus_for_vm(v, False), "%.2f")
VBUS_MIN = V_BUS_MIN
I_IN_MAX = RI["I_in_max"]["value"]       # 10 A rms connector limit (PUBLISHED, 00 R1)
R_SRC = 0.05                             # ohm, battery + 2 m lead source resistance (ASSUMED)
V_HYS = math.ceil(I_IN_MAX * R_SRC * 10) / 10
put("Iinmax", I_IN_MAX, "%.0f"); put("Rsrc", R_SRC * 1e3, "%.0f"); put("Vhys", V_HYS, "%.1f")
UV = {}
for i, nm in ((0, "U"), (1, "C")):
    d, e = D_VB[i], E_VB_OFF[i]
    v_on = math.floor((VBUS_MIN * (1 - d) - e) * 10) / 10     # a true 12 V bus always reads >= v_on
    v_off = round(v_on - V_HYS, 1)
    g_trip = (v_off - e) / (1 + d)                            # trip guaranteed at or below this true bus
    g_hi = (v_off + e) / (1 - d)                              # may trip from this true bus
    r_lo = (v_on - e) / (1 + d)                               # lowest true bus at which a restart may happen
    UV[nm] = (v_on, v_off, g_trip, g_hi, r_lo)
    put("Von" + nm, v_on, "%.1f"); put("Voff" + nm, v_off, "%.1f")
    put("Twelve" + nm, VBUS_MIN * (1 - d) - e, "%.2f")
    put("Gtrip" + nm, g_trip, "%.2f"); put("Ghi" + nm, g_hi, "%.2f"); put("Rlo" + nm, r_lo, "%.2f")
    put("VmG" + nm + "W", vm_bus(g_trip, True), "%.2f"); put("VmG" + nm + "T", vm_bus(g_trip, False), "%.2f")
    put("VmR" + nm + "W", vm_bus(r_lo, True), "%.2f"); put("VmR" + nm + "T", vm_bus(r_lo, False), "%.2f")
    put("OkFs" + nm, "\\ok" if g_trip > VOFF5017[1] else "\\bad")
    put("OkT" + nm, "\\ok" if vm_bus(g_trip, False) > UV_F[1] else "\\bad")
    put("OkW" + nm, "\\ok" if vm_bus(g_trip, True) > UV_F[1] else ("\\marg" if vm_bus(g_trip, True) > UV_F[0] else "\\bad"))
    put("OkRT" + nm, "\\ok" if vm_bus(r_lo, False) > UV_R[1] and r_lo > VON5017[1] else "\\bad")
    put("OkRW" + nm, "\\ok" if vm_bus(r_lo, True) > UV_R[1] and r_lo > VON5017[1] else "\\bad")
V_UV_OLD = 10.5              # V, the old docs/firmware.md trip (never derived)
g_old = (V_UV_OLD - E_VB_OFF[0]) / (1 + D_VB[0])
put("UvOld", V_UV_OLD, "%.1f"); put("GtripOld", g_old, "%.2f")
put("VmGOldW", vm_bus(g_old, True), "%.2f"); put("VmGOldT", vm_bus(g_old, False), "%.2f")
T_UV_FILT = 1e-3            # s, debounce of the UV compare (ASSUMED), > 20 PWM periods of bus ripple
put("Tuv", T_UV_FILT * 1e3, "%.0f")
# the low-bus switch reading and the true bus range it covers
put("VlbSwTrue", VB_LB_TRUE, "%.1f")

# =====================================================================================================================
# figures
fig, ax = plt.subplots(1, 2, figsize=(11, 4.2))
vm = np.linspace(9, 17, 161)
hh = np.array([tri(v)[0] for v in vm]); ll = np.array([tri(v)[1] for v in vm])
ax[0].plot(vm, hh[:, 0], "b-", label="VGSH min"); ax[0].plot(vm, hh[:, 1], "b--", label="VGSH typ")
ax[0].plot(vm, ll[:, 0], "r-", label="VGSL min"); ax[0].plot(vm, ll[:, 1], "r--", label="VGSL typ")
ax[0].plot(VM_ROWS, VGSH_MIN, "bo", ms=4); ax[0].plot(VM_ROWS, VGSL_MIN, "ro", ms=4)
ax[0].axhline(10, color="k", lw=0.8, ls=":")
ax[0].text(9.1, 10.1, "Rds(on) specified at 10 V", fontsize=8)
ax[0].axvspan(VM_BUS12[0], VM_BUS12[1], color="0.85"); ax[0].text(VM_BUS12[0] + 0.02, 5.2, "12 V bus", fontsize=7)
ax[0].axvline(VM_NOW, color="0.4", lw=0.8); ax[0].text(VM_NOW + 0.05, 5.2, "85cb311", fontsize=7)
ax[0].axvspan(VM_RANGE[0], VM_RANGE[1], color="g", alpha=0.15); ax[0].text(VM_RANGE[0] + 0.05, 5.2, "+16V", fontsize=7)
ax[0].set_xlabel("VM (V)"); ax[0].set_ylabel("gate-source voltage (V)"); ax[0].set_ylim(5, 13)
ax[0].set_title("DRV8353F Table 7.5 (dots), linear between rows; held above 15 V", fontsize=9)
ax[0].legend(fontsize=7, loc="lower right", bbox_to_anchor=(1.0, 0.1)); ax[0].grid(alpha=0.3)
ax[1].plot(D8_VGS, D8_R25 * 1e3, "ko-", ms=4, label="typ 25 C, traced (Diagram 8)")
ax[1].plot(D8_VGS, D8_R25 * 1e3 * RDS_MAX10 / RDS_TYP10, "k--", label="x 2.24/1.8 (max, ASSUMED scaling)")
ax[1].plot([10, 8], [RDS_MAX10 * 1e3, RDS_MAX8 * 1e3], "rs", label="Table 4 max (10 V, 8 V)")
ax[1].set_xlabel("VGS (V)"); ax[1].set_ylabel("Rds(on) (mOhm)"); ax[1].grid(alpha=0.3); ax[1].legend(fontsize=7)
ax[1].set_title("ISC022N10NM6 Rds(on) against VGS, ID 50 A", fontsize=9)
fig.tight_layout(); fig.savefig(os.path.join(FIG, "02_vm.png"), dpi=150); plt.close(fig)

fig, ax = plt.subplots(figsize=(8, 4.2))
f = np.logspace(3, 7, 400)
for tau, lab, st in ((TAU60, "now: 22 ohm, 2.2 uF (0.62 uF at 60 V)", "r-"), (TAU_REV, "review: 10 ohm, 47 nF", "b--"),
                     (TAU_NEW, "proposed: 1 ohm, 47 nF C0G", "g-")):
    ax.loglog(f, [err(tau, x) for x in f], st, label=lab)
ax.axhline(0.5 * ERR_BUDGET, color="k", ls=":", lw=0.8); ax.text(1.2e3, 0.5 * ERR_BUDGET * 1.1, "ripple share of the error budget", fontsize=7)
ax.axhline(0.45, color="k", ls="--", lw=0.8); ax.text(1.2e3, 0.49, "0.45 V: minimum trip of the 0.5 V code", fontsize=7)
for x in (F_PWM, F_RIP_HI):
    ax.axvline(x, color="0.5", lw=0.6)
ax.set_xlabel("bus ripple frequency (Hz)"); ax.set_ylabel("VDRAIN error (V), 1.7 V ripple amplitude")
ax.set_ylim(1e-3, 3); ax.grid(alpha=0.3, which="both"); ax.legend(fontsize=7, loc="lower right")
fig.tight_layout(); fig.savefig(os.path.join(FIG, "02_vdrain.png"), dpi=150); plt.close(fig)

with open(os.path.join(OUT, "02_numbers.tex"), "w", encoding="utf-8") as fo:
    fo.write("% written by docs/design/calc/b02_gate_drive.py; do not edit\n")
    for k, v in M.items():
        fo.write("\\newcommand{\\%s}{%s}\n" % (k, v))
print("\nwrote", len(M), "macros")
