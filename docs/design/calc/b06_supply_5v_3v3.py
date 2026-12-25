"""Block 06: 5 V and 3.3 V supplies (U2 TPS62932 buck from +16V, U3 TLV757P LDO, FB1 analogue 3.3 V filter, load budget).

Run: python -X utf8 docs/design/calc/b06_supply_5v_3v3.py
Prints every number with a label and writes calc/out/06_numbers.tex (macros \\rl...), read by tex/06_supply_5v_3v3.tex.
Figures: tex/fig/06_filter.png, tex/fig/06_buck.png.
Every constant carries its tag and source in a comment; the note's Inputs table repeats them.
Curve data from maker tools (Murata SimSurfing) and traced datasheet figures are typed in here as constants, with the
retrieval date, so the script needs no network.

Revision of 11 Dec 2026 (owner decisions): the rail feeding U2 is +16V (15.2-16.64 V, about 9 V worst at a 12 V bus);
U2 becomes a buck rated >= 28 V (TPS62932, chosen here); the AUX 5 V port gets a TPS2552 limiter (block 08).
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
os.makedirs(FIGD, exist_ok=True)
REQ = json.load(open(os.path.join(OUTD, "requirements.json"), encoding="utf-8"))
RI, RD = REQ["inputs"], REQ["derived"]

M = {}


def put(name, value, fmt="%.3g", unit=""):
    assert name.isalpha(), name
    s = fmt % value if not isinstance(value, str) else value
    M["rl" + name] = s
    print("%-24s %s %s" % (name, s, unit))
    return value


def section(t):
    print("\n== " + t)


# =============================================================== requirements and contract
section("requirements and contract")
T_AMB = put("Tamb", RI["T_amb_max"]["value"], "%.0f", "C ambient (ASSUMED, O2)")
F_PWM = put("fpwm", RI["f_pwm"]["value"] / 1e3, "%.0f", "kHz PWM") * 1e3
F_TQ = put("ftq", RI["f_torque_loop"]["value"] / 1e3, "%.0f", "kHz torque loop") * 1e3
I_AUX = put("Iaux", RI["I_aux_5V"]["value"] * 1e3, "%.0f", "mA AUX 5 V (R5)") / 1e3
# DECISION 11 Dec 2026 (owner, via block 05): +16V is 15.2-16.64 V worst case above a 21.7 V bus, about 9 V worst at
# a 12 V bus; overshoot and ripple come on top.
VIN_LO = put("VinLo", 9.0, "%.1f", "V, +16V worst at a 12 V bus")
VIN_SETLO = put("VinSetLo", 15.2, "%.1f", "V, +16V lowest in regulation")
VIN_MAX = put("VinMax", 16.64, "%.2f", "V, +16V highest DC")
VINS = [VIN_LO, 12.0, VIN_SETLO, VIN_MAX]
# DECISION 11 Dec 2026 (block 08): AUX 5 V through a TI TPS2552 limiter set to 232-306 mA
I_AUX_LIM_LO = put("IauxLimLo", 232, "%.0f", "mA") / 1e3
I_AUX_LIM = put("IauxLim", 306, "%.0f", "mA, highest current the limiter passes") / 1e3
I_RATE = put("Irate", 0.8, "%.1f", "A, owner's sizing floor for U2")

# =============================================================== datasheet constants
# TPS62932: TI SLUSEA4D (Aug 2022)
TPS_VIN_REC, TPS_VIN_ABS = 30.0, 32.0    # V, 8.3 p.5 / 8.1 p.5
TPS_VEN_REC = 5.5                        # V, EN max recommended, 8.3
TPS_IOUT = 2.0                           # A, TPS62932 rating, 8.3
VFB_MIN, VFB_NOM, VFB_MAX = 0.784, 0.800, 0.816  # V, 8.5 p.6, TJ -40..150 C
IHS_MIN, IHS_TYP, IHS_MAX = 2.8, 3.4, 4.0        # A, high-side limit, TPS62932, 8.5 p.6
ILS_MIN, ILS_MAX = 2.0, 3.0                       # A, low-side limit, TPS62932, p.7
IPEAK_MIN = 0.53                                  # A typ, minimum peak inductor current (PFM), TPS62932, p.7
RDS_HS, RDS_LS = 0.076, 0.032                     # ohm typ, 8.5 p.6
F_LO, F_NOM, F_HI = 1.000e6, 1.200e6, 1.350e6    # Hz, RT = GND, p.7
TON_MIN, TOFF_MIN = 70e-9, 140e-9                 # s, p.7
DMAX = 0.98                                       # p.1 "maximum 98 % duty cycle"
VEN_RISE, VEN_RISE_MAX = 1.21, 1.28               # V, p.6
VEN_FALL_MIN, VEN_FALL = 1.10, 1.17               # V, p.6
IP, IH = 0.7e-6, 1.4e-6                           # A typ, EN pull-up and hysteresis currents, p.6
IP_TOL = 0.5                                      # ASSUMED +/-50 % on Ip, Ih (TI gives typical values only)
ISS_MIN, ISS_NOM, ISS_MAX = 4.5e-6, 5.5e-6, 6.5e-6  # A, p.7
CSS_MIN = 6.8e-9                                  # F, pin table p.4
UVLO_RISE_MAX = 3.8                               # V, internal VIN UVLO, p.6
TH_JEDEC, TH_EVM = 112.2, 60.2                    # C/W, 8.4 p.6
TJ_MAX = 150.0
FSS = 0.06                                        # +/-6 % spread, 9.3.10 p.23
L_TAB, C_TAB_TYP, C_TAB_MIN = 3.3e-6, 20e-6, 10e-6   # Table 10-2 p.32: 5 V, 1200 kHz (effective capacitances)
K_LO, K_HI = 0.2, 0.6                             # 10.2.2.7: ripple ratio 20-60 % of the rated current
VOUT5 = 5.0
# Efficiency, traced from the PDF vector paths (log current axis, by script, 11 Dec 2026), {VIN: {I: eta %}}
FIG821 = {12: {0.6: 96.51, 0.8: 96.74}, 19: {0.6: 94.55, 0.8: 95.17}}   # TPS62932, 5 V, 500 kHz, 10 uH
FIG818 = {12: {0.6: 93.77, 0.8: 94.38}, 19: {0.6: 91.31, 0.8: 92.42}}   # TPS62933, 3.3 V, 500 kHz, 4.7 uH
FIG819 = {12: {0.6: 92.41, 0.8: 93.04}, 19: {0.6: 89.01, 0.8: 90.18}}   # TPS62933, 3.3 V, 1200 kHz, 2.2 uH

# L2 Wurth 74438336033 (WE-MAPI 3020) data sheet rev 003.001, 2024-03-12 (we-online.com, read 11 Dec 2026)
L2_NOM, L2_TOL = 3.3e-6, 0.20
L2_DCR = 0.114           # ohm max at 20 C
L2_ISAT30, L2_ISAT10 = 5.35, 2.85   # A typ, 30 % / 10 % inductance drop
L2_IRP = 2.9             # A max, 40 K rise
L2_H = 2.0               # mm max height

# TLV755P: TI SBVS320D (Sep 2024); TLV757P: TI SBVS322C (Mar 2024)
TLV_VIN_REC, TLV_VIN_ABS = 5.5, 6.0
TLV_ACC = 0.015
TLV_IGND = 40e-6
TLV_ICL_MIN, TLV_ISC = 0.560, 0.355
TLV_VDO, TLV_IVDO = 0.238, 0.500
TLV_UVLO = 1.44
TLV_CEFF_MIN = 0.47e-6
TLV_COUT_MAX = 200e-6
TLV_TH_EVM, TLV_TH_JEDEC = 100.8, 231.1
TLV_TJ_MAX = 125.0
PSRR_MIN = {0.010: 39.3, 0.050: 33.7, 0.100: 31.0, 0.500: 26.7}   # SBVS320D Fig. 5-1, traced, 100 kHz-3 MHz minimum
T7_VDO, T7_IVDO = 0.475, 1.0
T7_ICL_MIN, T7_ISC = 1.2, 0.755

# Loads (DATASHEET unless noted)
I_MCU_CORE = 33.0e-3
K_MCU_PER = 278e-6
F_HCLK = 170.0
I_ADC_A, I_ADC_V = 730e-6, 140e-6
N_ADC = 3
I_AS5147 = 15e-3
I_MAX_CC = 2.2e-3
R_RS422 = 100.0
I_TCAN_DOM = 70e-3
I_TCAN_REC = 7.5e-3
I_TCAN_FAULT = 130e-3
I_TCAN_IO = 300e-6
I_VREF_DRV = 2.5e-3
R_NTC_PULL = 10e3
VF_LED_MIN = 1.7
R_LED = (1e3, 1.5e3)                 # BOARD: R61 (green D60) 1 k, R62 (red D61) 1.5 k (tools/design.py)
VF_K1 = 1.2
R_K1 = 270.0                         # BOARD: R70 (block 08 lowered it from 680 ohm)
R_PULL = (10e3, 1e3)                 # BOARD: R40 (nFAULT) 10 k, R41 (DRV SDO) 1.0 k; each draws only when pulled low
R_BIAS = (680.0, 120.0, 680.0)       # BOARD: R83 +3V3 -> RS422_A, R76 A -> B, R84 B -> GND (idle fail-safe path)
I_IO_DYN = 5e-3
I_VDDA_MISC = 1e-3
MARGIN = 0.20

# MLCC capacitance at DC bias, Murata SimSurfing, 25 C, retrieved 11 Dec 2026 (proxies where the board part is Cal-Chip)
CB = {
    "GRM21BZ71A226ME15": {0.0: 21.48e-6, 4.8: 10.38e-6, 5.0: 9.964e-6, 5.17: 9.625e-6},   # 22u 10V 0805 (C13, C21)
    "GRM21BZ71E106KE15": {0.0: 10.41e-6, 9.0: 3.793e-6, 15.2: 2.147e-6, 16.64: 1.942e-6},  # 10u 25V 0805 (C12)
    "GRM155Z71A105KE01": {0.0: 1.069e-6, 3.3: 0.7716e-6, 5.0: 0.5642e-6, 5.17: 0.5471e-6},  # 1u 10V 0402 proxy
    "GRM188R71A225KE15": {0.0: 2.406e-6, 3.3: 1.752e-6, 5.17: 1.183e-6},                   # 2.2u 10V 0603
    "GRM188R71A225KE15@85": {3.3: 1.58e-6},
    "GRM155R71C104KA88": {3.3: 0.1018e-6, 5.0: 0.09708e-6, 5.17: 0.0965e-6},              # 100n 16V 0402
    "GRM188Z71A475ME15": {0.0: 5.044e-6, 3.3: 3.587e-6},                                  # 4.7u 10V 0603 proxy
    "GRM155R71H104KE14": {9.0: 0.0838e-6, 15.2: 0.0631e-6, 16.64: 0.0584e-6},             # 100n 50V 0402 (C18)
}
TOL_K, TOL_M = 0.10, 0.20
TEMP_X7R = 0.15
AGING = 0.05

FB_DCR = 0.100
FB_IR = 1.4
FB_F = np.array([1, 1.5, 2, 2.25, 3, 5, 10, 30, 100]) * 1e6
FB_R = np.array([1.03, 2.208, 3.796, 4.728, 7.982, 18.69, 44.53, 97.92, 209.7])
FB_X = np.array([10.87, 16.11, 21.12, 23.53, 30.29, 44.65, 62.92, 88.39, 96.72])
ESR_BANK = 0.005
ESR13 = 0.005            # ohm ASSUMED per 22 uF output capacitor
VDDA_OVER = 0.3
E_PD_MAX = 1e-3
ADC_LSB = 3.3 / 4096

E96 = [1.00, 1.02, 1.05, 1.07, 1.10, 1.13, 1.15, 1.18, 1.21, 1.24, 1.27, 1.30, 1.33, 1.37, 1.40, 1.43, 1.47, 1.50,
       1.54, 1.58, 1.62, 1.65, 1.69, 1.74, 1.78, 1.82, 1.87, 1.91, 1.96, 2.00, 2.05, 2.10, 2.15, 2.21, 2.26, 2.32,
       2.37, 2.43, 2.49, 2.55, 2.61, 2.67, 2.74, 2.80, 2.87, 2.94, 3.01, 3.09, 3.16, 3.24, 3.32, 3.40, 3.48, 3.57,
       3.65, 3.74, 3.83, 3.92, 4.02, 4.12, 4.22, 4.32, 4.42, 4.53, 4.64, 4.75, 4.87, 4.99, 5.11, 5.23, 5.36, 5.49,
       5.62, 5.76, 5.90, 6.04, 6.19, 6.34, 6.49, 6.65, 6.81, 6.98, 7.15, 7.32, 7.50, 7.68, 7.87, 8.06, 8.25, 8.45,
       8.66, 8.87, 9.09, 9.31, 9.53, 9.76]


def e96(x):
    dec = 10 ** math.floor(math.log10(x))
    return min((v * dec for v in E96 + [10.0]), key=lambda v: abs(v - x))


def cworst(c, tol=TOL_K, temp=TEMP_X7R, aging=AGING):
    return c * (1 - tol) * (1 - temp) * (1 - aging)


# =============================================================== load budget
section("load budget")
loads = []


def load(rail, key, label, amps, tag):
    loads.append((rail, key, label, amps, tag))
    put("L" + key, amps * 1e3, "%.2f" if amps < 0.01 else "%.1f", "mA %s %s" % (rail, label))
    return amps


load("3V3", "mcu", "MCU core 170 MHz", I_MCU_CORE, "DATASHEET")
load("3V3", "mcuper", "MCU peripherals all on", K_MCU_PER * F_HCLK, "DATASHEET")
load("3V3", "led", "LEDs D60 D61", sum((3.3 - VF_LED_MIN) / r for r in R_LED), "ASSUMED Vf")
load("3V3", "kone", "K1 LED via CAN_TERM_EN", (3.3 - VF_K1) / R_K1, "ASSUMED Vf")
load("3V3", "pull", "R40 R41 pull-ups", sum(3.3 / r for r in R_PULL), "BOARD")
load("3V3", "bias", "RS-422 fail-safe bias R83 R76 R84", 3.3 / sum(R_BIAS), "BOARD")
load("3V3", "io", "MCU I/O switching", I_IO_DYN, "ASSUMED")
load("3V3", "canio", "TCAN1044AEV VIO", I_TCAN_IO, "DATASHEET")
load("3V3", "enc", "AS5147P", I_AS5147, "DATASHEET")
load("3V3", "rs", "MAX3490 + line", I_MAX_CC + 3.3 / R_RS422, "DATASHEET")
i_adc = load("3V3A", "adc", "3 ADCs at 4 Msps", N_ADC * (I_ADC_A + I_ADC_V), "DATASHEET")
load("3V3A", "vdda", "VDDA other", I_VDDA_MISC, "ASSUMED")
load("3V3A", "vref", "DRV8353 VREF", I_VREF_DRV, "DATASHEET")
load("3V3A", "ntc", "thermistor bias R33 R79", 2 * 3.3 / R_NTC_PULL, "BOARD")
I3A = put("IthreeA", sum(a for r, k, l, a, t in loads if r == "3V3A") * 1e3, "%.1f", "mA +3V3A total") / 1e3
I3_RAW = put("IthreeRaw", sum(a for r, k, l, a, t in loads) * 1e3, "%.0f", "mA +3V3 total incl. +3V3A") / 1e3
put("margin", MARGIN * 100, "%.0f", "% margin")
I3 = put("Ithree", I3_RAW * (1 + MARGIN) * 1e3, "%.0f", "mA +3V3 design current") / 1e3
load("5V", "ldo", "U3 input", I3 + TLV_IGND, "CALC")
load("5V", "can", "TCAN1044AEV VCC dominant 60 ohm", I_TCAN_DOM, "DATASHEET")
load("5V", "aux", "AUX 5 V (R5)", I_AUX, "PUBLISHED")
I5 = put("Ifive", (I3 + TLV_IGND + I_TCAN_DOM + I_AUX) * 1e3, "%.0f", "mA +5V normal design current") / 1e3
I5W = put("IfiveW", (I3 + TLV_IGND + I_TCAN_FAULT + I_AUX_LIM) * 1e3, "%.0f",
          "mA +5V worst: CAN bus fault, AUX at the limiter's top") / 1e3
put("Lcanf", I_TCAN_FAULT * 1e3, "%.0f", "mA CAN fault")
put("Lcanrec", I_TCAN_REC * 1e3, "%.1f", "mA CAN recessive")
I_DES = put("Ides", max(I_RATE, I5W), "%.2f", "A, U2 design current (sizing floor)")
put("ratingMargin", (I_RATE / I5W - 1) * 100, "%.0f", "% sizing floor above the worst load")

# =============================================================== U2 candidates (DigiKey API, 11 Dec 2026)
section("U2 candidates")
CANDS = [("TPS62932DRLR", "TI", "3.8-30 (32)", 2.0, "1.2 (RT to GND)", "SOT-583, 1.6x2.1", 42023),
         ("LMR51420YDDCR", "TI", "4.5-36 (38)", 2.0, "1.1 fixed", "SOT-23-6 thin, 2.9x1.6", 6159),
         ("LMR50410XDBVR", "TI", "4-36", 1.0, "0.7 fixed", "SOT-23-6, 2.9x1.6", 16820)]
for k, c in zip(("A", "B", "C"), CANDS):
    put("candStock" + k, "{:,}".format(c[6]), "%s", c[0])
for mpn, q in (("TPS560430YFDBVR", 3), ("TPS560430XDBVR", 0), ("TPS62175DQCR", 0), ("LMR33620CRNXR", 0),
               ("AP63205WU-7", 0)):
    print("  rejected on stock:", mpn, q)

# =============================================================== U2 TPS62932: input voltage and timing
section("U2 input voltage")
put("TpsVinRec", TPS_VIN_REC, "%.0f")
put("TpsVinAbs", TPS_VIN_ABS, "%.0f")
put("headRec", TPS_VIN_REC - VIN_MAX, "%.1f", "V to the recommended maximum")
put("headRecPct", (TPS_VIN_REC / VIN_MAX - 1) * 100, "%.0f", "%")
put("headAbs", TPS_VIN_ABS - VIN_MAX, "%.1f", "V to the absolute maximum")
put("headAbsPct", (TPS_VIN_ABS / VIN_MAX - 1) * 100, "%.0f", "%")
d_hi = VOUT5 / VIN_MAX
d_lo = VOUT5 / VIN_LO
put("Dhi", d_hi, "%.3f", "duty at 16.64 V")
put("Dlo", d_lo, "%.3f", "duty at 9 V")
ton_hi = d_hi / F_HI
toff_lo = (1 - d_lo) / F_HI
put("tonHi", ton_hi * 1e9, "%.0f", "ns on-time at 16.64 V, 1.35 MHz")
put("tonMin", TON_MIN * 1e9, "%.0f")
put("toffLo", toff_lo * 1e9, "%.0f", "ns off-time at 9 V, 1.35 MHz")
put("toffMin", TOFF_MIN * 1e9, "%.0f")
put("VinTonLim", VOUT5 / (TON_MIN * F_HI), "%.0f", "V: input at which tON would reach its minimum")
put("Dmax", DMAX * 100, "%.0f")
vin_reg = (VOUT5 + I_DES * (RDS_HS + L2_DCR)) / DMAX
put("VinReg", vin_reg, "%.2f", "V lowest input that holds 5 V at the design current")
put("fLo", F_LO / 1e6, "%.2f")
put("fNom", F_NOM / 1e6, "%.1f")
put("fHi", F_HI / 1e6, "%.2f")
put("fss", FSS * 100, "%.0f", "% spread")
put("fm", F_NOM / 128 / 1e3, "%.1f", "kHz spread modulation")
put("harmLo", F_LO * (1 - FSS) / F_PWM, "%.0f", "PWM harmonic number at the bottom of the band")
put("harmHi", F_HI * (1 + FSS) / F_PWM, "%.0f")

section("U2 output voltage (FB divider)")
RFBB = put("Rfbb", 10.0, "%.1f", "kOhm") * 1e3
RFBT_IDEAL = put("RfbtIdeal", (VOUT5 - VFB_NOM) / VFB_NOM * RFBB / 1e3, "%.1f", "kOhm (eq. 1)") * 1e3
RFBT = put("Rfbt", e96(RFBT_IDEAL) / 1e3, "%.1f", "kOhm E96") * 1e3
V5_NOM = put("Vfive", VFB_NOM * (1 + RFBT / RFBB), "%.3f", "V nominal")
V5_LO = put("VfiveLo", VFB_MIN * (1 + RFBT * 0.99 / (RFBB * 1.01)), "%.2f", "V lowest (VFB min, 1 % parts)")
V5_HI = put("VfiveHi", VFB_MAX * (1 + RFBT * 1.01 / (RFBB * 0.99)), "%.2f", "V highest")
put("VfbMin", VFB_MIN * 1e3, "%.0f")
put("VfbMax", VFB_MAX * 1e3, "%.0f")
put("Ifb", V5_NOM / (RFBT + RFBB) * 1e6, "%.0f", "uA divider current")

section("U2 inductor L2")
L_MIN = put("Lmin", L2_NOM * (1 - L2_TOL) * 1e6, "%.2f", "uH") * 1e-6
put("Ltab", L_TAB * 1e6, "%.1f", "uH TI Table 10-2")
l_eq16 = (VIN_MAX - VOUT5) / (F_NOM * 0.4 * TPS_IOUT) * VOUT5 / VIN_MAX
put("LeqSixteen", l_eq16 * 1e6, "%.1f", "uH from eq. 16, K = 0.4 of 2 A")
rows = {}
for vin in VINS:
    d = VOUT5 / vin
    dn = VOUT5 * (1 - d) / (L2_NOM * F_NOM)
    dw = VOUT5 * (1 - d) / (L_MIN * F_LO)
    rows[vin] = dict(d=d, dn=dn, dw=dw)
    print("VIN %5.2f D %.3f dI nom %.3f worst %.3f  K nom %.2f  peak(design) %.2f" % (
        vin, d, dn, dw, dn / TPS_IOUT, I_DES + dw / 2))
R = rows[VIN_MAX]
put("dInom", R["dn"], "%.2f", "A p-p at 16.64 V nominal")
put("dImax", R["dw"], "%.2f", "A p-p worst (L -20 %, f 1.0 MHz)")
put("dIlo", rows[VIN_LO]["dn"], "%.2f", "A p-p nominal at 9 V")
put("Knom", R["dn"] / TPS_IOUT * 100, "%.0f", "% of 2 A")
put("Kmin", rows[VIN_LO]["dn"] / TPS_IOUT * 100, "%.0f", "% of 2 A at 9 V (>= 10 % rule)")
IPK = put("Ipk", I_DES + R["dw"] / 2, "%.2f", "A peak at the design current (eq. 17)")
put("IpkW", I5W + R["dw"] / 2, "%.2f", "A peak at the worst load")
put("Iavail", IHS_MIN - R["dw"] / 2, "%.2f", "A output before the minimum HS limit")
put("IhsMin", IHS_MIN, "%.1f")
put("IhsMax", IHS_MAX, "%.1f")
put("IsatThirty", L2_ISAT30, "%.2f")
put("IsatTen", L2_ISAT10, "%.2f")
put("IsatRatio", L2_ISAT30 / IHS_MAX, "%.2f")
IRMS = math.sqrt(I_DES ** 2 + R["dw"] ** 2 / 12)
put("ILrms", IRMS, "%.2f", "A rms (eq. 18)")
put("Irp", L2_IRP, "%.1f")
put("Ldcr", L2_DCR * 1e3, "%.0f")
put("PL", IRMS ** 2 * L2_DCR * 1e3, "%.0f", "mW DCR loss at the design current")
put("PLw", (I5W ** 2 + R["dw"] ** 2 / 12) * L2_DCR * 1e3, "%.0f", "mW at the worst load")
put("LH", L2_H, "%.1f")
put("hBot", RI["h_bottom"]["value"], "%.1f", "mm envelope below the board (R6)")
# PFM (eq. as in 9.3: minimum peak IPEAK_MIN; triangle pulse)
ton_p = L2_NOM * IPEAK_MIN / (VIN_MAX - VOUT5)
tfa_p = L2_NOM * IPEAK_MIN / VOUT5
Q_PFM = 0.5 * IPEAK_MIN * (ton_p + tfa_p)
put("IpeakMin", IPEAK_MIN, "%.2f")
put("tonPfm", ton_p * 1e9, "%.0f", "ns")
put("tfallPfm", tfa_p * 1e9, "%.0f", "ns")
put("Qpfm", Q_PFM * 1e9, "%.0f", "nC per PFM pulse")
put("Ipfm", Q_PFM * F_NOM * 1e3, "%.0f", "mA: load above which pulses come at the full 1.2 MHz")
for il, nm in ((0.03, "Thirty"), (0.1, "Hundred")):
    put("fpfm" + nm, il / Q_PFM / 1e3, "%.0f", "kHz PFM rate at %.0f mA" % (il * 1e3))

section("U2 output capacitors C13, C21")
c13 = CB["GRM21BZ71A226ME15"]
put("CthirteenFive", c13[5.0] * 1e6, "%.2f")
put("CthirteenHi", c13[5.17] * 1e6, "%.2f")
C1W = cworst(c13[5.17], TOL_M)
put("CthirteenW", C1W * 1e6, "%.1f", "uF one part worst")
COUT_W = 2 * C1W
COUT_N = 2 * c13[5.0]
put("CoutW", COUT_W * 1e6, "%.1f", "uF two parts worst")
put("CoutN", COUT_N * 1e6, "%.1f", "uF two parts nominal at 5 V")
put("CtabMin", C_TAB_MIN * 1e6, "%.0f")
put("CtabTyp", C_TAB_TYP * 1e6, "%.0f")
# C13 / C21 are Cal-Chip GMC21X7R226M10NT; no Cal-Chip DC-bias curve was available, so the Murata GRM21BZ71A226ME15
# curve stands in (ASSUMED proxy, review S6). Its uncertainty is not known. Break-even: the DC-bias value one part
# must keep at 5.17 V for two worst-case parts to give the Table 10-2 minimum, C = C_min / (2 x 0.8 x 0.85 x 0.95).
C1_NEED = C_TAB_MIN / 2 / cworst(1.0, TOL_M)
put("CthirteenNeed", C1_NEED * 1e6, "%.2f", "uF per part at 5.17 V for the 10 uF minimum")
put("CthirteenNeedPct", C1_NEED / 22e-6 * 100, "%.1f", "% of 22 uF")
put("CthirteenProxyPct", c13[5.17] / 22e-6 * 100, "%.1f", "% of 22 uF, Murata proxy at 5.17 V")
put("CthirteenSlack", (1 - C1_NEED / c13[5.17]) * 100, "%.0f", "% less than the proxy the part may keep")
put("TpsIout", TPS_IOUT, "%.0f", "A TPS62932 rating (SLUSEA4D 8.3)")
put("CbypFiveW", cworst(CB["GRM155R71C104KA88"][5.17]) * 1e9, "%.0f", "nF, a 100 nF 16 V 0402 at 5.17 V worst (C79)")
put("CbypFive", CB["GRM155R71C104KA88"][5.17] * 1e9, "%.1f", "nF at 5.17 V, 25 C")
dv_c = R["dw"] / (8 * F_LO * COUT_W)
dv_esr = R["dw"] * ESR13 / 2
put("dVc", dv_c * 1e3, "%.1f", "mV p-p (eq. 20)")
put("dVesr", dv_esr * 1e3, "%.1f", "mV p-p (eq. 19), 2 x 5 mOhm in parallel")
put("dVpfm", Q_PFM / COUT_W * 1e3, "%.0f", "mV p-p PFM bound")
DI_STEP = put("dIstep", I_AUX_LIM, "%.2f", "A load step: AUX device plugged in, up to the limit")
DV_STEP = put("dVstep", 0.05 * VOUT5 * 1e3, "%.0f", "mV allowed (5 %)") / 1e3
K_T = R["dn"] / TPS_IOUT
cmin = DI_STEP / (F_LO * DV_STEP * K_T) * ((1 - d_hi) * (1 + K_T) + K_T ** 2 / 12 * (2 - d_hi))
put("CminStep", cmin * 1e6, "%.1f", "uF (eq. 21)")
put("fLC", 1 / (2 * math.pi * math.sqrt(L2_NOM * COUT_N)) / 1e3, "%.0f", "kHz output LC corner, nominal")

section("U2 input capacitors C12, C18")
c12 = CB["GRM21BZ71E106KE15"]
put("CtwelveZero", c12[0.0] * 1e6, "%.1f")
put("CtwelveLo", c12[9.0] * 1e6, "%.2f", "uF at 9 V")
put("CtwelveSet", c12[15.2] * 1e6, "%.2f", "uF at 15.2 V")
put("CtwelveMax", c12[16.64] * 1e6, "%.2f", "uF at 16.64 V")
C12W = cworst(c12[16.64])
put("CtwelveW", C12W * 1e6, "%.2f", "uF worst at 16.64 V")
put("CtwelveLossPct", (1 - c12[16.64] / 10e-6) * 100, "%.0f", "%")
c18 = CB["GRM155R71H104KE14"]
put("ChfMax", c18[16.64] * 1e9, "%.0f", "nF at 16.64 V")
put("ChfW", cworst(c18[16.64]) * 1e9, "%.0f", "nF worst")
CIN_W = C12W + cworst(c18[16.64])
dvin = I_DES * 0.25 / (CIN_W * F_LO)
put("dVin", dvin * 1e3, "%.0f", "mV p-p at the design current (eq. 23, ESR neglected)")
put("dVinW", I5W * 0.25 / (CIN_W * F_LO) * 1e3, "%.0f", "mV p-p at the worst load")
put("Icinrms", I_DES * math.sqrt(d_lo * (1 - d_lo)), "%.2f", "A rms (eq. 22) at 9 V")

section("U2 EN undervoltage lockout")
V_START_T, V_STOP_T = 7.6, 6.8   # targets: start near 8 V typ but its worst high corner under 9 V
r1_i = (V_START_T * VEN_FALL / VEN_RISE - V_STOP_T) / (IP * (1 - VEN_FALL / VEN_RISE) + IH)
r2_i = r1_i * VEN_FALL / (V_STOP_T - VEN_FALL + r1_i * (IP + IH))
R1 = e96(r1_i)
R2 = e96(r2_i)


def thresholds(r1, r2, vr, vf, ip, ih):
    k = 1 + r1 / r2
    return vr * k - ip * r1, vf * k - (ip + ih) * r1


st_t, sp_t = thresholds(R1, R2, VEN_RISE, VEN_FALL, IP, IH)
st_hi, _ = thresholds(R1 * 1.01, R2 * 0.99, VEN_RISE_MAX, VEN_FALL, IP * (1 - IP_TOL), IH)
st_lo, _ = thresholds(R1 * 0.99, R2 * 1.01, VEN_FALL, VEN_FALL, IP * (1 + IP_TOL), IH)
_, sp_lo = thresholds(R1 * 0.99, R2 * 1.01, VEN_RISE, VEN_FALL_MIN, IP * (1 + IP_TOL), IH * (1 + IP_TOL))
_, sp_hi = thresholds(R1 * 1.01, R2 * 0.99, VEN_RISE, VEN_RISE_MAX, IP * (1 - IP_TOL), IH * (1 - IP_TOL))
put("VstartT", V_START_T, "%.1f")
put("VstopT", V_STOP_T, "%.1f")
put("Rone", R1 / 1e3, "%.0f", "kOhm E96 (ideal %.1f)" % (r1_i / 1e3))
put("Rtwo", R2 / 1e3, "%.1f", "kOhm E96 (ideal %.1f)" % (r2_i / 1e3))
put("RoneIdeal", r1_i / 1e3, "%.1f")
put("RtwoIdeal", r2_i / 1e3, "%.1f")
put("Vstart", st_t, "%.2f", "V start, typ")
put("VstartHi", st_hi, "%.2f", "V start, worst high")
put("VstartLo", st_lo, "%.2f", "V start, worst low")
put("Vstop", sp_t, "%.2f", "V stop, typ")
put("VstopLo", sp_lo, "%.2f", "V stop, worst low")
put("VstopHi", sp_hi, "%.2f", "V stop, worst high")
put("startMargin", VIN_LO - st_hi, "%.2f", "V between the worst start and the 9 V low-bus rail")
venmax = (R2 * 17.0 + R1 * R2 * (IP + IH)) / (R1 + R2)
put("VenMax", venmax, "%.2f", "V on EN with 17 V in (eq. 5)")
put("VenRec", TPS_VEN_REC, "%.1f")
put("Ien", 17.0 / (R1 + R2) * 1e6, "%.0f", "uA divider current at 17 V")
put("VenRise", VEN_RISE, "%.2f")
put("VenRiseMax", VEN_RISE_MAX, "%.2f")
put("VenFall", VEN_FALL, "%.2f")
put("VenFallMin", VEN_FALL_MIN, "%.2f")
put("Ip", IP * 1e6, "%.1f")
put("Ih", IH * 1e6, "%.1f")
put("IpTol", IP_TOL * 100, "%.0f")
put("UvloInt", UVLO_RISE_MAX, "%.1f")

section("U2 soft start and inrush")
CSS = put("Css", 10.0, "%.0f", "nF") * 1e-9
# C20 (Murata GRM155R71H103KA88D): tolerance letter K = +/-10 % (DATASHEET, Murata part-number code). Corners
# (review S5, 13 Dec 2026): shortest ramp with the block's worst capacitance, cworst() = C (1 - 10 %) (1 - 15 % X7R
# temperature) (1 - 5 % ageing), and the largest I_SS; longest ramp with C +10 % and the smallest I_SS. DC bias at
# 0.8 V on a 50 V part is neglected.
CSS_LO = put("CssLo", cworst(CSS) * 1e9, "%.2f", "nF C20 worst low") * 1e-9
CSS_HI = put("CssHi", CSS * (1 + TOL_K) * 1e9, "%.1f", "nF C20 +10 %") * 1e-9
TSS = put("tss", CSS * VFB_NOM / ISS_NOM * 1e3, "%.2f", "ms (eq. 6)") / 1e3
TSS_MIN = put("tssMin", CSS_LO * VFB_NOM / ISS_MAX * 1e3, "%.2f", "ms") / 1e3
put("tssMax", CSS_HI * VFB_NOM / ISS_MIN * 1e3, "%.2f", "ms")
put("tssMinNom", CSS * VFB_NOM / ISS_MAX * 1e3, "%.2f", "ms, nominal C20 (as until 13 Dec 2026)")
put("tssMaxNom", CSS * VFB_NOM / ISS_MIN * 1e3, "%.2f", "ms, nominal C20")
put("IssMin", ISS_MIN * 1e6, "%.1f"); put("IssMax", ISS_MAX * 1e6, "%.1f")
put("CssMin", CSS_MIN * 1e9, "%.1f")
C_AUX = 10e-6   # ASSUMED AUX device capacitance
# +5V at 0 V: C13, C21, C14, C70, and U9's C79 (IN) and C80 (OUT, on +5V_AUX; counted, since U9 is enabled from the
# start). 100 nF parts at nominal; C80 (Cal-Chip 1 uF 10 V 0402) by its Murata proxy at 0 V.
C5_0V = (2 * c13[0.0] + CB["GRM188R71A225KE15"][0.0] + 0.1e-6       # C13, C21, C14, C70
         + 0.1e-6 + CB["GRM155Z71A105KE01"][0.0])                    # C79, C80 (added 13 Dec 2026, review S5)
put("Caux", C_AUX * 1e6, "%.0f")
put("Cfivezero", C5_0V * 1e6, "%.1f", "uF on +5V at 0 V")
put("Cauxbyp", (0.1e-6 + CB["GRM155Z71A105KE01"][0.0]) * 1e6, "%.2f", "uF C79 + C80 at 0 V")
SLOPE = VOUT5 / TSS_MIN
put("slope", SLOPE * 1e-6 * 1e3, "%.2f", "mV/us fastest 5 V ramp")
inr5 = (C5_0V + C_AUX) * SLOPE
put("Iinrfive", inr5 * 1e3, "%.0f", "mA into +5V capacitance")
C3_0V = 2.406e-6 + 4.7e-6 + 1.069e-6 + 7 * 0.1e-6 + 2 * 1.069e-6 + 3 * 0.1e-6 + 5.044e-6   # incl. damper 4.7 uF
put("Cthreezero", C3_0V * 1e6, "%.1f", "uF on +3V3 and +3V3A at 0 V (incl. damper)")
inr3 = C3_0V * SLOPE
put("Iinrthree", inr3 * 1e3, "%.0f", "mA")
put("Itotstart", (inr5 + inr3) * 1e3, "%.0f", "mA U2 output during the ramp, before loads")

section("U2 dissipation and efficiency")


def interp(tab, i):
    xs = sorted(tab)
    return float(np.interp(i, xs, [tab[x] for x in xs]))


eff = {}
for vin in (12, 19):
    for i in (I5W, I_DES):
        p500 = 5.0 * i * (100 / interp(FIG821[vin], i) - 1)
        dpf = 3.3 * i * (100 / interp(FIG819[vin], i) - 1) - 3.3 * i * (100 / interp(FIG818[vin], i) - 1)
        p = p500 + max(0.0, dpf)
        eff[(vin, i)] = (p500, dpf, p)
        print("VIN %d V, %.3f A: 5 V/500 kHz loss %.3f W, 1.2 MHz penalty %.3f W, total %.3f W, eta %.1f %%" % (
            vin, i, p500, dpf, p, 100 * 5 * i / (5 * i + p)))
P_W = eff[(19, I5W)][2]
P_D = eff[(19, I_DES)][2]
put("etaFive", interp(FIG821[19], I_DES), "%.1f", "% Fig. 8-21, 19 V, design current")
put("etaFiveHundred", interp(FIG818[19], I_DES), "%.1f")
put("etaTwelveHundred", interp(FIG819[19], I_DES), "%.1f")
put("PfiveHundred", eff[(19, I_DES)][0] * 1e3, "%.0f", "mW")
put("Pfreq", eff[(19, I_DES)][1] * 1e3, "%.0f", "mW frequency penalty")
put("Pdes", P_D * 1e3, "%.0f", "mW at the design current")
put("Pw", P_W * 1e3, "%.0f", "mW at the worst load")
put("etaDes", 100 * VOUT5 * I_DES / (VOUT5 * I_DES + P_D), "%.0f")
put("TjEvm", T_AMB + TH_EVM * P_D, "%.0f", "C, EVM theta, design current")
put("TjJedec", T_AMB + TH_JEDEC * P_D, "%.0f", "C, JEDEC theta")
put("thEvmTps", TH_EVM, "%.1f")
put("thJedecTps", TH_JEDEC, "%.1f")
put("TjMaxTps", TJ_MAX, "%.0f")
for v, nm in ((VIN_SETLO, "Set"), (VIN_MAX, "Max")):
    put("Iin" + nm, (VOUT5 * I5W + P_W) / v * 1e3, "%.0f", "mA from +16V at %.2f V, worst load" % v)
p12 = eff[(12, I5W)][2]
put("IinLo", (VOUT5 * I5W + p12) / VIN_LO * 1e3, "%.0f", "mA from +16V at 9 V, worst load (12 V-curve loss)")
put("IinNorm", (VOUT5 * I5 + P_W * (I5 / I5W) ** 2) / VIN_MAX * 1e3, "%.0f", "mA at 16.64 V, normal load (approx.)")

# =============================================================== U3 TLV757P (replacement)
section("U3 LDO")
V3_LO = put("VthreeLo", 3.3 * (1 - TLV_ACC), "%.3f")
V3_HI = put("VthreeHi", 3.3 * (1 + TLV_ACC), "%.3f")
put("TlvAcc", TLV_ACC * 100, "%.1f")
R_DO = put("Rdo", T7_VDO / T7_IVDO, "%.3f", "ohm, TLV757P")
VDO = put("Vdo", R_DO * I3 * 1e3, "%.0f", "mV") / 1e3
put("VdoMax", T7_VDO * 1e3, "%.0f")
put("VdoFive", TLV_VDO * 1e3, "%.0f", "mV TLV755P at 500 mA (same R)")
VIN_NEED = put("VinNeed", V3_HI + VDO, "%.2f")
put("headLdo", V5_LO - VIN_NEED, "%.2f")
put("TlvVinRec", TLV_VIN_REC, "%.1f")
put("TlvVinAbs", TLV_VIN_ABS, "%.1f")
P_U3 = put("PUthree", (V5_HI - V3_LO) * (I3 + TLV_IGND), "%.2f", "W")
put("TjUthreeEvm", T_AMB + TLV_TH_EVM * P_U3, "%.0f")
put("TjUthreeJedec", T_AMB + TLV_TH_JEDEC * P_U3, "%.0f")
put("TjUthreeJedecRaw", T_AMB + TLV_TH_JEDEC * (V5_HI - V3_LO) * (I3_RAW + TLV_IGND), "%.0f")
put("thEvm", TLV_TH_EVM, "%.1f")
put("thJedec", TLV_TH_JEDEC, "%.1f")
put("TaMaxJedec", TLV_TJ_MAX - TLV_TH_JEDEC * P_U3, "%.0f")
put("IclSeven", T7_ICL_MIN, "%.1f")
put("IclRatio", T7_ICL_MIN / I3, "%.1f")
put("IscSeven", T7_ISC * 1e3, "%.0f")
put("PshortSeven", V5_HI * T7_ISC, "%.1f")

section("C14 / C15")
c14 = CB["GRM155Z71A105KE01"]
put("CfourteenHi", c14[5.17] * 1e6, "%.2f", "uF old 1u at 5.17 V")
put("CfourteenW", cworst(c14[5.17]) * 1e6, "%.2f", "uF old part worst")
put("CeffMin", TLV_CEFF_MIN * 1e6, "%.2f")
c14n = CB["GRM188R71A225KE15"][5.17]
put("CfourteenNew", c14n * 1e6, "%.2f", "uF 2.2u 0603 at 5.17 V")
put("CfourteenNewW", cworst(c14n) * 1e6, "%.2f")
c15 = CB["GRM188R71A225KE15"][3.3]
c15h = CB["GRM188R71A225KE15@85"][3.3]
put("CfifteenThree", c15 * 1e6, "%.2f")
put("CfifteenHot", c15h * 1e6, "%.2f")
put("CfifteenW", min(c15h, c15 * (1 - TEMP_X7R)) * (1 - TOL_K) * (1 - AGING) * 1e6, "%.2f")
put("CoutTot", C3_0V * 1e6, "%.1f")
put("CoutMax", TLV_COUT_MAX * 1e6, "%.0f")

section("PSRR")
att = 10 ** (-PSRR_MIN[0.500] / 20)
put("psrrHundred", PSRR_MIN[0.100], "%.1f")
put("psrrFiveHundred", PSRR_MIN[0.500], "%.1f")
dv5 = max(dv_c + dv_esr, Q_PFM / COUT_W)
put("rippFive", dv5 * 1e3, "%.0f", "mV p-p +5V ripple bound used")
put("rippThree", dv5 * att * 1e3, "%.2f", "mV p-p on +3V3")

# =============================================================== +3V3A filter
section("+3V3A filter")
L_FB = FB_X[0] / (2 * math.pi * FB_F[0])
put("Lfb", L_FB * 1e6, "%.2f")
put("Rfbone", FB_R[0], "%.2f")
put("Xfbone", FB_X[0], "%.1f")
put("Rfbdc", FB_DCR, "%.2f")
put("Ifbr", FB_IR, "%.1f")
put("Vdropfb", I3A * FB_DCR * 1e3, "%.2f")
c1u = CB["GRM155Z71A105KE01"][3.3]
c100 = CB["GRM155R71C104KA88"][3.3]
put("Coneuthree", c1u * 1e6, "%.3f")
put("Chundredthree", c100 * 1e9, "%.0f")
C_A = 2 * c1u + 3 * c100
C_A_LO = cworst(C_A)
C_A_HI = C_A * (1 + TOL_K)
put("CA", C_A * 1e6, "%.2f")
put("CAlo", C_A_LO * 1e6, "%.2f")
put("CAhi", C_A_HI * 1e6, "%.2f")
put("fzero", 1 / (2 * math.pi * math.sqrt(L_FB * C_A)) / 1e3, "%.0f")
put("fzeroHi", 1 / (2 * math.pi * math.sqrt(L_FB * C_A_LO)) / 1e3, "%.0f")
put("fzeroLo", 1 / (2 * math.pi * math.sqrt(L_FB * C_A_HI)) / 1e3, "%.0f")
Z0 = put("Zzero", math.sqrt(L_FB / C_A), "%.2f")
put("ESRbank", ESR_BANK * 1e3, "%.0f")
put("Qzero", Z0 / (FB_DCR + ESR_BANK), "%.1f")
put("QzeroHalf", Z0 / (FB_DCR / 2 + ESR_BANK), "%.0f")
put("harmTwo", 2 * F_PWM / 1e3, "%.0f")
put("harmTq", 2 * F_TQ / 1e3, "%.0f")


def zbead(f):
    f = np.asarray(f, float)
    lowr = FB_DCR + FB_R[0] * (f / FB_F[0]) ** 2
    r = np.where(f < FB_F[0], lowr, np.interp(np.log10(f), np.log10(FB_F), FB_R) + FB_DCR)
    x = np.where(f < FB_F[0], 2 * np.pi * f * L_FB, np.interp(np.log10(f), np.log10(FB_F), FB_X))
    return r + 1j * x


def zcap(f, c, esr):
    return esr + 1 / (1j * 2 * np.pi * f * c)


def network(f, c, damp=None, rser=0.0, nobead=False):
    zb = (np.zeros_like(np.asarray(f, float)) + 0j if nobead else zbead(f)) + rser
    zc = zcap(f, c, ESR_BANK)
    if damp is not None:
        rd, cd = damp
        zd = zcap(f, cd, rd)
        zc = zc * zd / (zc + zd)
    return zc / (zb + zc), zb * zc / (zb + zc)


fr = np.logspace(3, 7, 4000)
CD = CB["GRM188Z71A475ME15"][3.3]
best = None
for rd in [0.47, 0.68, 1.0, 1.2, 1.5, 1.8, 2.2, 2.7, 3.3]:
    worst = max(np.abs(network(fr, c, (rd, cd))[1]).max()
                for c in (C_A_LO, C_A, C_A_HI) for cd in (cworst(CD), CD, CD * 1.1))
    print("  damper %.2f ohm + 4.7 uF: worst peak Zout %.2f ohm" % (rd, worst))
    if best is None or worst < best[1]:
        best = (rd, worst)
RD_SEL = 1.0
put("Rd", RD_SEL, "%.1f")
put("Cd", CD * 1e6, "%.2f")
nrat = CD / C_A
put("nrat", nrat, "%.2f")
put("Ropt", Z0 * math.sqrt((2 + nrat) * (4 + 3 * nrat) / (2 * nrat ** 2 * (4 + nrat))), "%.2f")
put("Zpkopt", Z0 * math.sqrt(2 * (2 + nrat) / nrat), "%.2f")
cases = {"built": dict(), "damped": dict(damp=(RD_SEL, CD)), "series": dict(rser=1.0),
         "resonly": dict(rser=1.0, nobead=True)}
peaks = {}
for k, kw in cases.items():
    pk = dict(H=0, Z=0, fH=0)
    for c in (C_A_LO, C_A, C_A_HI):
        for cd in ((cworst(CD), CD, CD * 1.1) if k == "damped" else (None,)):
            kk = dict(kw)
            if cd is not None:
                kk["damp"] = (RD_SEL, cd)
            h, z = network(fr, c, **kk)
            if np.abs(h).max() > pk["H"]:
                pk["H"], pk["fH"] = np.abs(h).max(), fr[np.abs(h).argmax()]
            pk["Z"] = max(pk["Z"], np.abs(z).max())
    h, z = network(np.array([F_LO * (1 - FSS), 1e7]), C_A, **kw)
    pk["Hsw"], pk["H10M"] = abs(h[0]), abs(h[1])
    peaks[k] = pk
    print("%-7s peak |H| %.2f at %.0f kHz, peak |Zout| %.2f; |H| at 0.94 MHz %.4f, 10 MHz %.5f" % (
        k, pk["H"], pk["fH"] / 1e3, pk["Z"], pk["Hsw"], pk["H10M"]))
for k, nm in (("built", "Built"), ("damped", "Damp"), ("series", "Ser"), ("resonly", "Res")):
    put("Hpk" + nm, 20 * math.log10(peaks[k]["H"]), "%.0f")
    put("fHpk" + nm, peaks[k]["fH"] / 1e3, "%.0f")
    put("Zpk" + nm, peaks[k]["Z"], "%.1f")
    put("Hsw" + nm, 20 * math.log10(peaks[k]["Hsw"]), "%.0f", "dB at the bottom of U2's band")
    put("Hten" + nm, 20 * math.log10(peaks[k]["H10M"]), "%.0f")
for k, nm in (("built", "Built"), ("damped", "Damp")):
    v = 1e-3 * peaks[k]["Z"]
    put("vmA" + nm, v * 1e3, "%.1f")
    put("lsb" + nm, v / ADC_LSB, "%.1f")
put("lsb", ADC_LSB * 1e3, "%.2f")
put("RdP", 0.010 ** 2 / RD_SEL * 1e6, "%.0f")
put("Vdropser", I3A * (1.0 + FB_DCR) * 1e3, "%.1f")
put("Vstepser", i_adc * 1.0 * 1e3, "%.1f")

section("sequencing")
put("overshoot", SLOPE * math.sqrt(L_FB * C_A_HI) * 1e3, "%.0f", "mV VDDA overshoot bound")
put("VddaOver", VDDA_OVER * 1e3, "%.0f")
put("Epd", 0.5 * C_A_HI * 3.3 ** 2 * 1e6, "%.0f", "uJ")
put("Epdmax", E_PD_MAX * 1e3, "%.0f")
put("TlvUvlo", TLV_UVLO, "%.2f")
put("IcLmin", T7_ICL_MIN * 1e3, "%.0f")

section("board geometry (pcbnew, better-md80.kicad_pcb @ 85cb311)")
put("dViaCthirteen", 2.59, "%.2f")
put("dViaCfourteen", 2.81, "%.2f")
put("dViaUthree", 1.75, "%.2f", "mm, pad centre (143.46, 90.20) to via centre (143.05, 91.90); board of 22 Dec 2026")
put("dViaUthreeB", 1.83, "%.2f", "mm, second via at (142.35, 91.65)")
put("dViaVbus", 0.334, "%.3f")
put("clrBtwo", RD["clr_B2_mm"], "%.1f")
put("dCtwelvePgnd", math.hypot(141.90 - 138.50, 85.45 - 83.55), "%.1f", "mm old C12 GND pad to old PGND pin")

# =============================================================== stock (DigiKey API v4, 11 Dec 2026)
section("stock")
STOCK = {"Tps": ("TPS62932DRLR", 42023), "Ltwo": ("74438336033", 7625), "Cthirteen": ("GMC21X7R226M10NT", 148303),
         "Ctwelve": ("GMC21X7R106K25NT", 483000), "Hf": ("GRM155R71H104KE14J", 177036),
         "Bst": ("GRM155R71C104KA88J", 5432332), "Ss": ("GRM155R71H103KA88D", 2192665),
         "Rfbt": ("ERJ-2RKF5232X", 259180), "Rfbb": ("CRCW040210K0FKED", 13987663),
         "Rone": ("ERJ-2RKF3833X", 43319), "Rtwo": ("CRCW040269K8FKED", 69606),
         "TlvSeven": ("TLV75733PDBVR", 30405), "TlvFive": ("TLV75533PDBVR", 0),
         "Cfifteen": ("GRM188R71A225KE15D", 760279), "Rd": ("CRCW04021R00FKED", 40862),
         "Cd": ("GMC10X7R475K10NT", 3632000), "Fb": ("BLM18PG221SN1D", 94517)}
for k, (mpn, q) in STOCK.items():
    put("stock" + k, "{:,}".format(q), "%s", mpn)

# =============================================================== figures
section("figures")
fig, ax = plt.subplots(1, 2, figsize=(10, 3.6))
for k, lab, col in (("built", "as built (FB1 + caps)", "C3"),
                    ("damped", "proposed: + %.1f $\\Omega$ in series with 4.7 $\\mu$F, to GND" % RD_SEL, "C0"),
                    ("series", "alternative: 1 $\\Omega$ in series with FB1", "C2")):
    h, z = network(fr, C_A, **cases[k])
    ax[0].semilogx(fr, 20 * np.log10(np.abs(h)), color=col, label=lab)
    ax[1].loglog(fr, np.abs(z), color=col, label=lab)
for a in ax:
    for n in range(1, 5):
        a.axvline(n * F_PWM, color="0.6", lw=0.6, ls=":")
    a.axvspan(F_LO * (1 - FSS), F_HI * (1 + FSS), color="0.85")
    a.set_xlabel("frequency (Hz)")
    a.grid(True, which="both", lw=0.3)
ax[0].set_ylabel("$|V_{3V3A}/V_{3V3}|$ (dB)")
ax[0].set_ylim(-70, 25)
ax[1].set_ylabel("$|Z_{out}|$ seen by +3V3A loads ($\\Omega$)")
ax[0].legend(fontsize=7, loc="lower left")
ax[0].set_title("transfer +3V3 to +3V3A", fontsize=9)
ax[1].set_title("impedance of +3V3A", fontsize=9)
fig.text(0.5, 0.01, "dotted: 50 kHz PWM and harmonics; grey band: U2 switching band (RT = GND, with spread spectrum)",
         ha="center", fontsize=7)
fig.tight_layout(rect=(0, 0.04, 1, 1))
fig.savefig(os.path.join(FIGD, "06_filter.png"), dpi=180)

vv = np.linspace(VIN_LO, 20.0, 80)
dmax = VOUT5 * (1 - VOUT5 / vv) / (L_MIN * F_LO)
fig, ax = plt.subplots(figsize=(6.4, 3.3))
ax.plot(vv, I_DES + dmax / 2, label="peak at %.1f A (worst L, f)" % I_DES)
ax.plot(vv, I5W + dmax / 2, label="peak at the worst load %.2f A" % I5W)
ax.axhline(IHS_MIN, color="k", ls="--", lw=0.8, label="HS limit min %.1f A" % IHS_MIN)
ax.axhline(IHS_MAX, color="k", ls="-.", lw=0.8, label="HS limit max %.1f A" % IHS_MAX)
ax.axhline(L2_ISAT30, color="C3", ls=":", lw=1, label="L2 Isat (30 %%) %.2f A" % L2_ISAT30)
ax.axvspan(VIN_SETLO, VIN_MAX, color="0.9", label="+16V in regulation")
ax.set_xlabel("U2 input voltage (V)")
ax.set_ylabel("inductor current (A)")
ax.set_ylim(0, 6)
ax.grid(True, lw=0.3)
ax.legend(fontsize=7, loc="upper left", ncol=2)
fig.tight_layout()
fig.savefig(os.path.join(FIGD, "06_buck.png"), dpi=180)
print("wrote figures")

with open(os.path.join(OUTD, "06_numbers.tex"), "w", encoding="utf-8") as fh:
    fh.write("% written by docs/design/calc/b06_supply_5v_3v3.py; do not edit\n")
    for k, v in M.items():
        fh.write("\\newcommand{\\%s}{%s}\n" % (k, v))
print("\nwrote", os.path.join(OUTD, "06_numbers.tex"), len(M), "macros")
