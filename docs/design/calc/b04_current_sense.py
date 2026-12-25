"""Block 04: current sense (shunts RS1 / RS3, DRV8353F current-sense amplifiers, SOx filter, ADC).

Run: python -X utf8 docs/design/calc/b04_current_sense.py
Prints every number with a label and writes calc/out/04_numbers.tex (macros \\cs...), read by tex/04_current_sense.tex.
Figures: tex/fig/04_pulse.png, tex/fig/04_duty.png.
Sources of every constant are given in the note's Inputs table; the tags are repeated here as comments.
"""
import json
import math
import os
import re

import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
OUTD = os.path.join(HERE, "out")
FIGD = os.path.join(HERE, "..", "tex", "fig")
REQ = json.load(open(os.path.join(OUTD, "requirements.json"), encoding="utf-8"))
RI, RD = REQ["inputs"], REQ["derived"]


def macros(path):
    """Values of another block's \\newcommand macros (its calc/out/NN_numbers.tex), as strings."""
    import re
    txt = open(path, encoding="utf-8").read()
    return dict(re.findall(r"\\newcommand\{\\([A-Za-z]+)\}\{([^{}]*)\}", txt))


# Block 01's 2 s locked-rotor limits with the via arrays (the derated peak, DECISION 11 Dec 2026)
PS = macros(os.path.join(OUTD, "01_numbers.tex"))
ILIM_VIAS = {k: float(PS["psIlimVias" + k]) for k in ("HalfFortyEight", "HalfSixty", "NineFortyEight", "NineSixty")}

M = {}


def put(name, value, fmt="%.3g", unit=""):
    assert name.isalpha(), name
    s = fmt % value if not isinstance(value, str) else value
    M["cs" + name] = s
    print("%-26s %s %s" % (name, s, unit))
    return value


def section(t):
    print("\n== " + t)


# =============================================================== requirements (calc/out/requirements.json)
section("requirements")
I_CONT = put("Icont", RI["I_cont"]["value"], "%.0f", "A rms")
I_PK = put("Ipk", RI["I_peak"]["value"], "%.0f", "A")
T_PK = put("tpk", RI["t_peak"]["value"], "%.0f", "s")
I_PK_RMS_AMP = put("IpkRmsIfAmp", RD["I_pk_rms_if_amp"], "%.1f", "A rms (80 A amplitude reading)")
I_LR_AMP = put("IlrAmp", RD["I_leg_lr_if_amp"], "%.0f", "A DC locked rotor (amplitude reading)")
I_LR_RMS = put("IlrRms", RD["I_leg_lr_if_rms"], "%.1f", "A DC locked rotor (rms reading)")
I_NEED_AMP = put("InAmp", RD["sense_range_needed_if_amp"], "%.0f", "A sense range needed (amplitude)")
I_NEED_RMS = put("InRms", RD["sense_range_needed_if_rms"], "%.0f", "A sense range needed (rms)")
F_PWM = put("fpwm", RI["f_pwm"]["value"] / 1e3, "%.0f", "kHz") * 1e3
T_PWM = 1 / F_PWM
put("Tpwm", T_PWM * 1e6, "%.0f", "us")
M_USE = put("musable", RI["m_svpwm_usable"]["value"], "%.2f", "(R4, ASSUMED)")
T_FET_OFF = put("Tfetoff", RI["T_fet_shutdown"]["value"], "%.0f", "C")
T_AMB_TEST = RI["T_amb_test"]["value"]
DUTY_DIFF = max(m["duty_diff_lr_80A_48V"] for m in RD["motors"].values())
put("dutydiff", DUTY_DIFF, "%.2f", "largest locked-rotor duty difference, example motors, 80 A, 48 V")

# =============================================================== shunt RS1 / RS3 (Bourns CSS2H-2512R-L500FE)
section("shunt")
R0 = 0.5e-3                 # BOARD design.py l.182-184; DATASHEET Bourns CSS2H-2512 REV 01/26 p.1
TOL_R = 0.01                # F suffix, +/-1 %, p.1 How to Order
TCR = 100e-6                # +/-100 ppm/K including copper terminals, L500, p.1
P_RATED = 6.0               # W at 70 C terminal, p.1
T_KNEE, T_ZERO = 70.0, 170.0  # derating 100 % to 70 C, linear to 0 % at 170 C (p.3 curve, straight lines)
T_CAL = T_AMB_TEST          # calibration temperature (ASSUMED: firmware zero-cal at 25 C board)
T_TERM = T_FET_OFF          # hottest steady terminal temperature: the 100 C FET thermistor cut-off (ASSUMED)
# Maximum pulse power / energy, p.4, traced from the PDF's vector paths (log-log). (t s, P W, E J)
PULSE_1M = [(1e-3, 373, 0.342), (1e-2, 111, 1.05), (0.1, 30.6, 2.85), (1, 9.84, 9.31), (2, 7.22, 13.7),
            (5, 4.92, 23.8), (10, 3.93, 37.6)]
PULSE_03M = [(1e-3, 811, 0.764), (1e-2, 231, 2.19), (0.1, 50.8, 4.67), (1, 15.0, 14.2), (2, 10.4, 19.9),
             (5, 6.49, 32.0), (10, 5.04, 49.4)]
put("Rs", R0 * 1e3, "%.1f", "mOhm")
put("tolR", TOL_R * 100, "%.0f", "%")
put("TCR", TCR * 1e6, "%.0f", "ppm/K")
put("Prated", P_RATED, "%.0f", "W at 70 C")
put("Tcal", T_CAL, "%.0f", "C")
put("Tterm", T_TERM, "%.0f", "C")
R_HOT = R0 * (1 + TOL_R) * (1 + TCR * (T_TERM - T_CAL))
put("Rhot", R_HOT * 1e3, "%.3f", "mOhm, +1 % and +TCR at the hot terminal")

P_DER = P_RATED * (T_ZERO - T_TERM) / (T_ZERO - T_KNEE)
put("Pder", P_DER, "%.1f", "W rating at the hot terminal")
put("PderPct", 100 * (T_ZERO - T_TERM) / (T_ZERO - T_KNEE), "%.0f", "% of rating")
P_DER130 = P_RATED * (T_ZERO - 130) / (T_ZERO - T_KNEE)
put("Pderlife", P_DER130, "%.1f", "W at 130 C (load-life test temperature)")

PP1, EP1 = 7.22, 13.7       # 1 mOhm curve at 2 s (governing, lower than 0.5 mOhm's)
PP03, EP03 = 10.4, 19.9     # 0.3 mOhm curve at 2 s
put("PpulseOne", PP1, "%.1f", "W at 2 s, 1 mOhm curve")
put("EpulseOne", EP1, "%.1f", "J at 2 s, 1 mOhm curve")
put("PpulseThree", PP03, "%.1f", "W at 2 s, 0.3 mOhm curve")
put("EpulseThree", EP03, "%.1f", "J at 2 s, 0.3 mOhm curve")
w = math.log(R0 / 0.3e-3) / math.log(1e-3 / 0.3e-3)
put("wint", w, "%.3f", "log-R interpolation weight 0.3 -> 1 mOhm")
P_INT = PP03 * (PP1 / PP03) ** w
put("Pint", P_INT, "%.1f", "W at 2 s, log-interpolated to 0.5 mOhm")
put("PpulseTwo", 4.78, "%.1f", "W at 2 s, 2 mOhm curve (traced)")
put("PpulseDer", PP1 * (T_ZERO - T_TERM) / (T_ZERO - T_KNEE), "%.1f", "W 1 mOhm pulse limit derated like the rating")
P_OVL = 5 * P_RATED
put("Povl", P_OVL, "%.0f", "W short-time overload test, 5 s")
put("Eovl", P_OVL * 5, "%.0f", "J short-time overload test")
put("PcurveFive", 6.49, "%.1f", "W 0.3 mOhm pulse curve at 5 s")

D_EX = 0.5 + DUTY_DIFF / 2
put("Dlowex", D_EX, "%.2f", "largest low-side duty, example motors, locked rotor 80 A, 48 V")
cases = [  # name, current for I^2 (rms or DC), typical low-side duty, bound
    ("PoneA", I_CONT, 0.5, 1.0),
    ("PtwoAmp", I_PK_RMS_AMP, 0.5, 1.0),
    ("PtwoRms", I_PK, 0.5, 1.0),
    ("PthreeAmp", I_LR_AMP, 0.5, 1.0),
    ("PthreeRms", I_LR_RMS, 0.5, 1.0),
]
SH = {}
for name, i, d_typ, d_max in cases:
    p_typ = R_HOT * i * i * d_typ
    p_max = R_HOT * i * i * d_max
    SH[name] = (p_typ, p_max)
    put(name + "typ", p_typ, "%.2f", "W, D_low = %.2f" % d_typ)
    put(name + "max", p_max, "%.2f", "W, D_low = %.2f (bound)" % d_max)
put("PthreeAmpex", R_HOT * I_LR_AMP ** 2 * D_EX, "%.2f", "W at the example-motor duty")
put("PthreeRmsex", R_HOT * I_LR_RMS ** 2 * D_EX, "%.2f", "W at the example-motor duty")
put("EthreeAmp", SH["PthreeAmp"][1] * T_PK, "%.1f", "J over 2 s, bound")
put("EthreeRms", SH["PthreeRms"][1] * T_PK, "%.1f", "J over 2 s, bound")
put("EtwoRms", SH["PtwoRms"][1] * T_PK, "%.1f", "J over 2 s, bound")
put("marPthreeAmp", PP1 / SH["PthreeAmp"][1], "%.1f", "x pulse margin")
put("marPthreeRms", PP1 / SH["PthreeRms"][1], "%.2f", "x pulse margin")
put("marEthreeRms", EP1 / (SH["PthreeRms"][1] * T_PK), "%.2f", "x energy margin")
put("marPone", P_DER / SH["PoneA"][1], "%.0f", "x continuous margin")
E_TCR = TCR * (T_TERM - T_CAL)
put("eTCR", E_TCR * 100, "%.2f", "% resistance change cal -> hot terminal")

# Resistance between the sense taps on the board (STUDY, 22 Dec 2026: DC copper solve of LSA / GND, the shunt and its
# solder, 0.1 mm grid, six 70 um layers, via wall 20 um ASSUMED, terminals 0.86 mm copper ASSUMED, board 65b37ddf, before
# the new FET lands and before RS3's ground pad got two more vias, D27 and D22). mOhm: (between the taps, board copper at 20 C; at 100 C;
# between the shunt's own feet, 20 C; 100 C).
KEL = {"A": (0.49670, 0.50199, 0.49179, 0.49737), "C": (0.50102, 0.50735, 0.49177, 0.49734)}
DT_KEL = 80.0
E_TAP, K_ALL, K_OUT = {}, {}, {}
for ph, (s20, s100, f20, f100) in KEL.items():
    E_TAP[ph] = s20 * 1e-3 / R0 - 1                                    # constant, removed by the gain calibration
    K_ALL[ph] = (s100 / s20 - 1) * (T_TERM - T_CAL) / DT_KEL           # all copper in the model, shunt terminals too
    K_OUT[ph] = ((s100 - s20) - (f100 - f20)) / s20 * (T_TERM - T_CAL) / DT_KEL   # only what lies outside the shunt
    put("Rtap" + ph, s20, "%.4f", "mOhm between the taps, 20 C")
    put("RtapHot" + ph, s100, "%.4f", "mOhm, board copper 100 C")
    put("Rfeet" + ph, f20, "%.4f", "mOhm between the shunt's feet, 20 C")
    put("RfeetHot" + ph, f100, "%.4f", "mOhm, 100 C")
    put("eTap" + ph, E_TAP[ph] * 100, "%+.2f", "% against 0.5 mOhm")
    put("eTapAbs" + ph, abs(E_TAP[ph]) * 100, "%.2f", "%")
    put("eAllEighty" + ph, (s100 / s20 - 1) * 100, "%.2f", "% for 80 K")
    put("eAll" + ph, K_ALL[ph] * 100, "%.2f", "% cal -> hot terminal, terminals included")
    put("eOut" + ph, K_OUT[ph] * 100, "%+.2f", "% cal -> hot terminal, outside the shunt")
    put("eOutAbs" + ph, abs(K_OUT[ph]) * 100, "%.2f", "%")
put("tcFeet", (KEL["C"][3] / KEL["C"][2] - 1) / DT_KEL * 1e6, "%.0f", "ppm/K, the model's own shunt with its terminals")

# land pattern (BOARD hardware/lib/better_md80.pretty/R_Shunt_Bourns_CSS2H-2512_Kelvin.kicad_mod)
PAD_W, PAD_H, PAD_X = 1.8, 3.4, 2.6
TAP_X, TAP_Y, TAP_S = 1.55, 1.1, 0.5
put("padgap", 2 * PAD_X - PAD_W, "%.2f", "mm, inner edge to inner edge (Bourns 3.40)")
put("padspan", 2 * PAD_X + PAD_W, "%.2f", "mm, outer edge to outer edge")
put("tapover", (TAP_X + TAP_S / 2) - (PAD_X - PAD_W / 2), "%.2f", "mm tap overlap into the solder pad (along x)")
put("tapout", (PAD_X - PAD_W / 2) - (TAP_X - TAP_S / 2), "%.2f", "mm the tap sticks out of the pad into the gap")
put("tapjoin", TAP_S, "%.2f", "mm length of the tap / pad joint (along y, the tap's full side)")
put("tapy", TAP_Y, "%.2f", "mm tap offset from pad centre line (Bourns: 0)")
put("termhalf", 3.05 / 2, "%.3f", "mm half terminal width")

# =============================================================== DRV8353F current-sense amplifier
section("CSA")
GAINS = [5, 10, 20, 40]
TOL_G = 0.03                # G 19.4-20.6 etc., SLVSFV1B Sec 7.5 p.11
TSET = {5: 250e-9, 10: 500e-9, 20: 1000e-9, 40: 2000e-9}  # to +/-1 %, 0.5 V step, typ, p.11
SR = 10e6                   # V/s, 60 pF load, typ, p.12
VOFF = 3e-3                 # input offset error max, p.11
VDRIFT = 10e-6              # V/K typ (no max), p.11
VLIN = 0.25                 # SOx linear range 0.25 .. VREF-0.25, p.11
VDIFF = 0.3                 # differential input range, p.11
VCOM = 0.15                 # common-mode input range, p.11
IBIAS = 250e-6              # SPx/SNx input bias current max, p.12
ISO = 5e-3                  # SOx output current, recommended max, p.9
UGB = 10e6                  # 60 pF load, typ, p.12
TPD = 200e-9                # INHx/INLx to GHx/GLx propagation delay typ, p.10
VREF = 3.3                  # +3V3A (BOARD design.py l.199 pin 24; l.241 VREF+)
TOL_VREF = 0.015            # TLV755P SBVS320D Sec 5.5, TJ -40..125 C
NBIT = 12
put("Gtol", TOL_G * 100, "%.0f", "%")
put("Voff", VOFF * 1e3, "%.0f", "mV")
put("Vdrift", VDRIFT * 1e6, "%.0f", "uV/K")
put("Vref", VREF, "%.1f", "V")
put("tolVref", TOL_VREF * 100, "%.1f", "%")
put("Vbias", VREF / 2, "%.2f", "V")
VSW = VREF / 2 - VLIN
put("Vswing", VSW, "%.2f", "V each way, nominal")
VSW_MIN = VREF * (1 - TOL_VREF) / 2 - VLIN
put("Vswingmin", VSW_MIN, "%.3f", "V each way at the lowest VREF")
put("Vrefhalfmin", VREF * (1 - TOL_VREF) / 2, "%.3f", "V lowest VREF/2")
put("Vrefmin", VREF * (1 - TOL_VREF), "%.2f", "V lowest +3V3A")
LSB = VREF / 2 ** NBIT
put("LSB", LSB * 1e3, "%.3f", "mV")

GN = {5: "Five", 10: "Ten", 20: "Twenty", 40: "Forty"}
RANGE = {}
for g in GAINS:
    nom = VSW / (g * R0)
    gmax = g * (1 + TOL_G)
    worst = (VSW_MIN - gmax * VOFF) / (gmax * R_HOT)
    RANGE[g] = (nom, worst)
    put("rng" + GN[g], nom, "%.0f", "A nominal range, G=%d" % g)
    put("rngw" + GN[g], worst, "%.0f", "A worst-case range, G=%d" % g)
    put("res" + GN[g], LSB / (g * R0) * 1e3, "%.0f", "mA per LSB, G=%d" % g)
    put("fs" + GN[g], (VREF / 2) / (g * R0), "%.0f", "A ADC full scale (+/-), G=%d" % g)
    put("Voffout" + GN[g], gmax * VOFF * 1e3, "%.0f", "mV output offset, G=%d" % g)
G_AMP = max(g for g in GAINS if RANGE[g][1] >= I_NEED_AMP)
G_RMS = max(g for g in GAINS if RANGE[g][1] >= I_NEED_RMS)
put("Gamp", G_AMP, "%d", "chosen gain, amplitude reading")
put("Grms", G_RMS, "%d", "chosen gain, rms reading")
put("vdiffpk", I_NEED_RMS * R_HOT * 1e3, "%.0f", "mV across the shunt at the rms-reading trip current")
put("vdiffmax", VDIFF * 1e3, "%.0f", "mV VDIFF limit")
put("icsaFull", VDIFF / R0, "%.0f", "A at the VDIFF limit")
put("UGBclG", UGB / 21 / 1e3, "%.0f", "kHz loop crossover, noise gain 21")
# a check on the gain-20 numbers quoted in docs/firmware.md: 10 mV/A, +/-140 A, ~80 mA/LSB
put("mVperA", 20 * R0 * 1e3, "%.0f", "mV/A at G=20")

# ---- error budget
section("error budget")
DT_DRIFT = 80.0             # K, CSA die from calibration to hottest (ASSUMED; cal at 25 C, die up to 105 C)
EO_LSB, EG_LSB = 6.0, 8.1   # DS13122 Rev 4 Table 63, fast channel single-ended, max
E_CALSRC = 0.005            # bench reference current accuracy for gain cal (ASSUMED)
E_VREFINT = 7.5e-3 / 1.212  # DS13122 Table 20: VREFINT spread 7.5 mV over temperature, typical 1.212 V
put("dTdrift", DT_DRIFT, "%.0f", "K")
put("EOlsb", EO_LSB, "%.0f", "LSB")
put("EGlsb", EG_LSB, "%.1f", "LSB")
put("eEG", EG_LSB / 2 ** NBIT * 100, "%.2f", "% ADC gain error")
put("eCal", E_CALSRC * 100, "%.1f", "% bench current accuracy")
put("eVrefint", E_VREFINT * 100, "%.2f", "% VREFINT spread")
put("IVoff", VOFF / R0, "%.0f", "A input offset as current")
put("IVdrift", VDRIFT * DT_DRIFT / R0, "%.1f", "A drift over dT")
GAIN_SUM = TOL_G + TOL_R + E_TCR + TOL_VREF + EG_LSB / 2 ** NBIT      # the five part terms
# The board copper adds a known sign per phase (KEL above). Bourns' TCR covers the shunt with its terminals, so only the
# drift outside the shunt is added to it; adding all of K_ALL would count the terminals twice (GAIN_DBL, upper bound).
GAIN_HI = GAIN_SUM + max(E_TAP[p] + max(K_OUT[p], 0) for p in KEL)     # reads high
GAIN_LO = GAIN_SUM + max(-E_TAP[p] - min(K_OUT[p], 0) for p in KEL)    # reads low
GAIN_RAW = max(GAIN_HI, GAIN_LO)
E_CU = max(abs(v) for v in K_OUT.values())
GAIN_RSS = math.sqrt(TOL_G ** 2 + TOL_R ** 2 + E_TCR ** 2 + TOL_VREF ** 2 + (EG_LSB / 2 ** NBIT) ** 2
                     + (GAIN_RAW - GAIN_SUM) ** 2)
GAIN_CAL = E_TCR + E_CU + E_VREFINT + E_CALSRC
GAIN_CAL_DBL = E_TCR + max(K_ALL.values()) + E_VREFINT + E_CALSRC
GAIN_HI_DBL = GAIN_SUM + max(E_TAP[p] + K_ALL[p] for p in KEL)
put("egSum", GAIN_SUM * 100, "%.2f", "% sum of the five part terms")
put("egHi", GAIN_HI * 100, "%.2f", "% reads high, worst phase")
put("egLo", GAIN_LO * 100, "%.2f", "% reads low, worst phase")
put("eCu", E_CU * 100, "%.2f", "% board copper outside the shunt, worst phase")
put("egCalDbl", GAIN_CAL_DBL * 100, "%.2f", "% calibrated, terminals counted twice")
put("egHiDbl", GAIN_HI_DBL * 100, "%.2f", "% reads high, terminals counted twice")
put("egRaw", GAIN_RAW * 100, "%.2f", "% gain error, worst-case sum, uncalibrated")
put("egRss", GAIN_RSS * 100, "%.2f", "% gain error, RSS, uncalibrated")
put("egCal", GAIN_CAL * 100, "%.2f", "% gain error after bench gain cal + VREFINT tracking")


def budget(g, i):
    ilsb = LSB / (g * R0)
    off_raw = VOFF / R0 + EO_LSB * ilsb
    off_cal = VDRIFT * DT_DRIFT / R0 + 0.5 * ilsb
    return (off_raw + GAIN_RAW * i, off_cal + GAIN_RAW * i, off_cal + GAIN_CAL * i, off_raw, off_cal)


for g in (G_AMP, G_RMS):
    for i, iname in ((20.0, "Tw"), (80.0, "Ei")):
        raw, zc, full, off_raw, off_cal = budget(g, i)
        tag = GN[g] + iname
        put("bRaw" + tag, raw, "%.1f", "A, G=%d, %g A, as built" % (g, i))
        put("bZc" + tag, zc, "%.1f", "A, G=%d, %g A, after zero-cal" % (g, i))
        put("bFull" + tag, full, "%.1f", "A, G=%d, %g A, after zero+gain cal" % (g, i))
        put("pRaw" + tag, 100 * raw / i, "%.0f", "%")
        put("pZc" + tag, 100 * zc / i, "%.0f", "%")
        put("pFull" + tag, 100 * full / i, "%.0f", "%")
    put("offRaw" + GN[g], budget(g, 0)[3], "%.2f", "A offset as built, G=%d" % g)
    put("offCal" + GN[g], budget(g, 0)[4], "%.2f", "A offset after zero-cal, G=%d" % g)
    put("IEO" + GN[g], EO_LSB * LSB / (g * R0), "%.2f", "A ADC offset, G=%d" % g)
    put("Ihalf" + GN[g], 0.5 * LSB / (g * R0), "%.3f", "A half LSB, G=%d" % g)

# ---- bias current through mismatched sense traces (BOARD lengths, board_geom.py; 2 oz (70 um) on every layer, O5)
RHO = 1.72e-8
def r_tr(segs):  # (length mm, width mm, thickness um)
    return sum(RHO * L * 1e-3 / (w * 1e-3 * t * 1e-6) for L, w, t in segs)


R_SPA = r_tr([(1.163, 0.15, 70), (0.971, 0.2, 70), (17.69, 0.2, 70)])
R_SNA = r_tr([(9.37, 0.2, 70), (9.21, 0.2, 70)])
put("RSPA", R_SPA * 1e3, "%.0f", "mOhm SPA trace")
put("RSNA", R_SNA * 1e3, "%.0f", "mOhm SNA trace")
put("Vbiaserr", IBIAS * abs(R_SPA - R_SNA) * 1e6, "%.1f", "uV bias-current error")
put("Ibiaserr", IBIAS * abs(R_SPA - R_SNA) / R0 * 1e3, "%.0f", "mA bias-current error")

# =============================================================== firmware over-current trip for the derated peak
section("firmware trip, derated peak")
I_CMD = max(ILIM_VIAS.values())   # A DC: the largest current firmware ever commands (DECISION 11 Dec 2026, block 01)
I_CMD_LO = min(ILIM_VIAS.values())
K_OS = 0.10                       # current-loop overshoot on a step to the limit (ASSUMED: PI tuned to <= 10 %)
I_RIP_PP = max(m["ripple_pp_bound_60V_A"] for m in RD["motors"].values())   # A p-p, AK70-10 at 60 V (CALC, 00 R7)
I_NOISE = 1.0                     # A, sample noise allowance (ASSUMED; TI gives no CSA noise), 12 LSB at G=20
K_RNG = 1.2                       # worst-case CSA range >= 1.2 x the highest true trip current (ASSUMED, 20 %)
put("Icmd", I_CMD, "%.0f", "A largest commanded current (block 01, vias, d 0.5, 48 V)")
put("IcmdLo", I_CMD_LO, "%.0f", "A smallest of block 01's four cases (vias, d 0.9, 60 V)")
put("Kos", K_OS * 100, "%.0f", "% loop overshoot allowance")
put("Irippp", I_RIP_PP, "%.2f", "A p-p largest ripple, 60 V")
put("Iriphalf", I_RIP_PP / 2, "%.2f", "A half ripple")
put("Inoise", I_NOISE, "%.1f", "A noise allowance")
put("Krng", K_RNG, "%.1f", "range margin factor")
I_TRUE_MAX = I_CMD * (1 + K_OS) + I_RIP_PP / 2 + I_NOISE
put("Itruemax", I_TRUE_MAX, "%.2f", "A highest true current at a sample in normal operation")
TRIP = {}
for g in GAINS:
    off = budget(g, 0)[4]                               # zero-cal offset, A
    i_meas = I_TRUE_MAX * (1 + GAIN_HI) + off          # highest reading in normal operation (gain not bench-calibrated)
    i_trip = math.ceil(i_meas)
    hi = (i_trip + off) / (1 - GAIN_LO)                 # highest true current at which the trip may still not fire
    lo = (i_trip - off) / (1 + GAIN_HI)
    ok = RANGE[g][1] >= K_RNG * hi
    TRIP[g] = (i_meas, i_trip, lo, hi, ok)
    put("fwMeas" + GN[g], i_meas, "%.1f", "A highest reading in normal operation, G=%d" % g)
    put("fwTrip" + GN[g], i_trip, "%.0f", "A trip, G=%d" % g)
    put("fwHi" + GN[g], hi, "%.1f", "A highest true current before the trip, G=%d" % g)
    put("fwRngNeed" + GN[g], K_RNG * hi, "%.0f", "A worst-case range needed, G=%d" % g)
    put("fwOk" + GN[g], "\\ok" if ok else "\\bad", "%s", "")
# D37: with the lower command G = 40 can come near its range; its 2 us settling time would cost 5 points of duty, so it stays out.
G_FW = max(g for g in GAINS if TRIP[g][4] and TSET[g] <= 1e-6)
I_TRIP = TRIP[G_FW][1]
OFF_FW = budget(G_FW, 0)[4]
put("Gfw", G_FW, "%d", "chosen CSA gain: best resolution with the trip inside the range and tSET <= 1 us")
put("Itrip", I_TRIP, "%.0f", "A firmware trip (measured |i|)")
put("ItripLo", TRIP[G_FW][2], "%.1f", "A lowest true current that can trip")
put("ItripHi", TRIP[G_FW][3], "%.1f", "A highest true current that may not trip yet")
put("ItripOld", I_NEED_AMP, "%.0f", "A old trip, 1.2 x 80 A")
put("offFw", OFF_FW, "%.2f", "A zero-cal offset at the chosen gain")
put("rngwFw", RANGE[G_FW][1], "%.0f", "A worst-case range at the chosen gain")
put("rngMarg", RANGE[G_FW][1] / TRIP[G_FW][3], "%.2f", "x range over the highest true trip current")
put("resFw", LSB / (G_FW * R0) * 1e3, "%.0f", "mA per LSB at the chosen gain")
put("tripMargCmd", I_TRIP - I_CMD, "%.0f", "A between the largest command and the trip")
put("tripLoOverTrue", TRIP[G_FW][2] - I_TRUE_MAX, "%.2f", "A lowest trip above the highest normal true current")
put("ItripLoDbl", (I_TRIP - OFF_FW) / (1 + GAIN_HI_DBL), "%.1f", "A lowest trip, terminals counted twice")
put("tripLoShort", I_TRUE_MAX - (I_TRIP - OFF_FW) / (1 + GAIN_HI_DBL), "%.1f", "A that lies under the highest normal current")
put("egHiFrac", GAIN_HI, "%.4f", "gain error, reads high, as a fraction (for block 02)")
put("egLoFrac", GAIN_LO, "%.4f", "gain error, reads low, as a fraction (for block 02)")
put("offFwPrec", OFF_FW, "%.3f", "A (for block 02)")

# =============================================================== O11: accuracy requirement (DECISION 11 Dec 2026)
section("O11 accuracy requirement")
# Fixed at the owner's values. They were the budget of 11 Dec 2026 rounded up (1.64 A, 1.87 %, 6.45 %). The board copper
# was added to the budget on 22 Dec 2026 and does not move them.
A_REQ, B_CAL, B_ZC = 1.7, 0.020, 0.065
B_ZC_NEW = math.ceil(GAIN_RAW * 200) / 200            # what the zero-cal-only gain term would have to be now
put("reqBzcNew", B_ZC_NEW * 100, "%.1f", "% zero-cal only, proposed")
put("reqA", A_REQ, "%.1f", "A offset term of the requirement")
put("reqBcal", B_CAL * 100, "%.1f", "% gain term, zero- and gain-calibrated")
put("reqBzc", B_ZC * 100, "%.1f", "% gain term, zero-cal only")
for i, nm in ((I_CONT, "Cont"), (I_CMD, "Cmd")):
    put("reqCal" + nm, A_REQ + B_CAL * i, "%.1f", "A allowed, calibrated, at %g A" % i)
    put("reqZc" + nm, A_REQ + B_ZC * i, "%.1f", "A allowed, zero-cal only, at %g A" % i)
    put("achCal" + nm, OFF_FW + GAIN_CAL * i, "%.2f", "A achieved, calibrated, at %g A" % i)
    put("achZc" + nm, OFF_FW + GAIN_RAW * i, "%.2f", "A achieved, zero-cal only, at %g A" % i)
    put("achDbl" + nm, OFF_FW + GAIN_CAL_DBL * i, "%.2f", "A calibrated, terminals counted twice, at %g A" % i)
    put("okCal" + nm, "\\ok" if OFF_FW + GAIN_CAL * i <= A_REQ + B_CAL * i else "\\bad", "%s", "")
    put("okZc" + nm, "\\ok" if OFF_FW + GAIN_RAW * i <= A_REQ + B_ZC * i else "\\bad", "%s", "")

# =============================================================== settling and duty cap
section("settling")
T_DMCU = 150e-9             # MCU dead time, docs/firmware.md: shorter than the driver's handshake, adds nothing
T_DDRV = 100e-9             # DRV DEAD_TIME = 100 ns, docs/firmware.md; SLVSFV1B p.10; inside block 02's handshake times
GD = macros(os.path.join(OUTD, "02_numbers.tex"))
# D37 (24 Dec 2026): block 02's times for "high side off, low side on, current into the phase", the case in which the shunt gets its
# current last: handshake (detection + DEAD_TIME + 100-200 ns) and the low-side gate's charge to the plateau, Qgs / IDRIVEP.
# Hi: maximum charges, typical gate current. Lo: typical. Sl: maximum charges and the gate current 30 % low (ASSUMED).
T_DT = {"Lo": float(GD["gdDtHsTyp"]) * 1e-9, "Hi": float(GD["gdDtHsMax"]) * 1e-9, "Sl": float(GD["gdDtHsSlow"]) * 1e-9}
T_ON = {"Lo": float(GD["gdTePlTyp"]) * 1e-9, "Hi": float(GD["gdTePlMax"]) * 1e-9, "Sl": float(GD["gdTePlSlow"]) * 1e-9}
T_EDGE = T_ON["Hi"]
T_DIS = float(GD["gdTeDisMin"]) * 1e-9     # s, the low side still conducts this long after its gate starts to fall (block 02)
L_KEL, L_KEL_HI = 0.4e-9, 0.6e-9           # H, seen by the Kelvin taps: STUDY, inductance solve of the board, 0.36-0.46 nH on A and C; 0.6 with the
                                           # current 0.8 mm above the board. With 0.5 mOhm: L/R = 0.8 us, longer than the amplifier's time constant.
R_F, C_F, C_ADC = 47.0, 470e-12, 5e-12   # BOARD R43-R45 47 ohm, C48-C50 470 pF (design.py l.261-267); C_ADC DS13122
TAU_RC = R_F * (C_F + C_ADC)
T_RC = math.log(100) * TAU_RC
F_ADC = 40e6                # ADC clock HCLK/4 (ASSUMED; firmware.md does not set it)
N_S, N_LAT = 12.5, 2.5      # sampling cycles chosen here; latency max, DS13122 Table 60
T_S, T_LAT = N_S / F_ADC, N_LAT / F_ADC
put("tdmcu", T_DMCU * 1e9, "%.0f", "ns")
put("tddrv", T_DDRV * 1e9, "%.0f", "ns")
put("tpd", TPD * 1e9, "%.0f", "ns")
put("tedge", T_EDGE * 1e9, "%.0f", "ns, low-side gate to its plateau, block 02")
put("Lkel", L_KEL * 1e9, "%.1f", "nH"); put("LkelHi", L_KEL_HI * 1e9, "%.1f", "nH"); put("LoverR", L_KEL / R0 * 1e9, "%.0f", "ns")
put("SR", SR / 1e6, "%.0f", "V/us")
put("tRC", T_RC * 1e9, "%.0f", "ns, RC settling to 1 %")
put("fadc", F_ADC / 1e6, "%.0f", "MHz")
put("Ns", N_S, "%.1f", "cycles")
put("ts", T_S * 1e9, "%.0f", "ns")
put("tlat", T_LAT * 1e9, "%.1f", "ns")


def err_step(t, g, lk):
    """Relative error at t after a current step: shunt R0 with lk in series, one pole TSET / ln 100 (ASSUMED shape), then R_F C_F."""
    if t <= 0:
        return -1.0                                         # the shunt carries nothing yet
    t1, t2, z = TSET[g] / math.log(100), TAU_RC, lk / R0
    return -(t1 - z) / (t1 - t2) * math.exp(-t / t1) + (t2 - z) / (t1 - t2) * math.exp(-t / t2)


def t_settle(g, lk, lim=0.01):
    """Last time the error of the step is above lim."""
    ts = np.arange(0.0, 8e-6, 1e-9)
    e = np.abs([err_step(x, g, lk) for x in ts])
    return float(ts[np.nonzero(e > lim)[0][-1] + 1])


def t_pre(g, i, case="Hi", lk=L_KEL):
    """Timer edge that opens the low-side window -> output settled to 1 %."""
    dv = i * g * R0
    tset = t_settle(g, lk) + max(0.0, dv - 0.5) / SR
    return TPD + T_DT[case] + T_ON[case] + tset, tset, dv


put("tauAmp", TSET[20] / math.log(100) * 1e9, "%.0f", "ns, amplifier time constant, G=20")
put("tsetNoL", t_settle(20, 0.0) * 1e9, "%.0f", "ns to 1 %, no inductance, with the RC")
put("tsetL", t_settle(20, L_KEL) * 1e9, "%.0f", "ns to 1 %, L_KEL"); put("tsetLhi", t_settle(20, L_KEL_HI) * 1e9, "%.0f", "ns, L_KEL_HI")

DUTY = {}
for g in GAINS:
    # step = the largest current the sample must read settled: the firmware trip (above it the bridge stops)
    tp, tset, dv = t_pre(g, min(I_TRIP, RANGE[g][0]))
    d_c = 1 - 2 * tp / T_PWM
    d_s = 1 - (tp - TPD) / T_PWM                        # the END of sampling is at the settled time (D37; was the trigger)
    DUTY[g] = (d_c, d_s, tp)
    put("tset" + GN[g], tset * 1e9, "%.0f", "ns CSA settling, step %.2f V, G=%d" % (dv, g))
    put("dv" + GN[g], dv, "%.2f", "V output step")
    put("tpre" + GN[g], tp * 1e9, "%.0f", "ns before the sample")
    put("dc" + GN[g], 100 * d_c, "%.1f", "% duty cap, sample at the centre")
    put("ds" + GN[g], 100 * d_s, "%.1f", "% duty cap, sample moved late")
for f, nm in ((40e3, "Forty"), (60e3, "Sixty")):
    for g in (G_AMP, G_RMS):
        tp = DUTY[g][2]
        put("dc" + GN[g] + "f" + nm, 100 * (1 - 2 * tp * f), "%.1f", "%% centre-sample cap at %g kHz, G=%d" % (f / 1e3, g))
put("dfw", 90, "%.0f", "% firmware.md cap at 50 kHz")
put("winfw", (1 - 0.90) * T_PWM * 1e6, "%.1f", "us low-side window at 90 %")
# O12: the cap firmware adopts at the chosen gain (late trigger), against the 90.6 % of the 80 A basis
# D37 DECISION proposed: trigger 2625 ns = 420 timer counts, window 2800 ns = 2 x 224 counts (6.25 ns), both on the grid.
T_TRIG_SET, T_WIN_SET = 2625e-9, 2800e-9
T_TRIG_OLD, T_WIN_OLD = 1668e-9, 1843e-9                   # until D37
assert T_TRIG_SET + T_LAT + T_S >= DUTY[G_FW][2], "sampling ends before the output is settled"
assert abs(T_TRIG_SET + T_LAT + T_S - TPD - T_WIN_SET) < 1e-12
CAP = 1 - T_WIN_SET / T_PWM
put("capFw", 100 * CAP, "%.1f", "% A/C duty cap adopted, late trigger, chosen gain")
put("capOld", 100 * (1 - T_WIN_OLD / T_PWM), "%.1f", "% until D37"); put("winOld", T_WIN_OLD * 1e9, "%.0f"); put("trigOld", T_TRIG_OLD * 1e9, "%.0f")
put("winNeed", (DUTY[G_FW][2] - TPD) * 1e9, "%.0f", "ns, exact need before rounding to the grid")
TICK = 6.25e-9
HALF = math.ceil(math.ceil(T_WIN_SET / TICK - 1e-9) / 2)
HALF_OLD = math.ceil(math.ceil(T_WIN_OLD / TICK - 1e-9) / 2)
put("halfCnt", HALF, "%d", "timer counts"); put("halfCntOld", HALF_OLD, "%d")
put("trigCnt", math.ceil(T_TRIG_SET / TICK - 1e-9), "%d", "timer counts")
for arr, nm in ((1600, "Fifty"), (2106, "Low")):
    put("capGrid" + nm, 100 * (1 - HALF / arr), "%.3f", "%% cap on the grid, ARR %d" % arr)
    put("capGridOld" + nm, 100 * (1 - HALF_OLD / arr), "%.3f")
put("capFwC", 100 * DUTY[G_FW][0], "%.1f", "% same with the sample at the centre")
put("tpreFw", DUTY[G_FW][2] * 1e9, "%.0f", "ns t_pre at the chosen gain")
put("winFw", T_WIN_SET * 1e9, "%.0f", "ns low-side window at the cap")
put("trigFw", T_TRIG_SET * 1e9, "%.0f", "ns from the low-side window start (timer edge) to the trigger")
# The sum in the three cases, and the error of the reading at the end of sampling.
T_TRIG = T_TRIG_SET
T_HOLD = T_TRIG + T_LAT + T_S
put("tholdFw", T_HOLD * 1e9, "%.0f", "ns timer edge to the end of sampling")
for nm in ("Lo", "Hi", "Sl"):
    t_ = t_pre(G_FW, I_TRIP, nm)[0]
    t0_ = TPD + T_DT[nm] + T_ON[nm]                                     # current in the shunt
    put("tdt" + nm, T_DT[nm] * 1e9, "%.0f", "ns driver dead time, block 02")
    put("ton" + nm, T_ON[nm] * 1e9, "%.0f", "ns low-side gate to its plateau")
    put("tpreDt" + nm, t_ * 1e9, "%.0f", "ns settled to 1 % with it")
    put("mTrig" + nm, (T_TRIG - t_) * 1e9, "%.0f", "ns trigger minus settled")
    put("mHold" + nm, (T_HOLD - t_) * 1e9, "%.0f", "ns end of sampling minus settled")
    put("eHold" + nm, 100 * err_step(T_HOLD - t0_, G_FW, L_KEL), "%.1f", "% of the current, reading minus true, end of sampling")
    put("eHoldHiL" + nm, 100 * err_step(T_HOLD - t0_, G_FW, L_KEL_HI), "%.1f", "% the same, L_KEL_HI")
    put("eOld" + nm, 100 * err_step(T_TRIG_OLD + T_LAT + T_S - t0_, G_FW, L_KEL), "%.0f", "% with the old trigger, 1668 ns")
    put("dPeak" + nm, 100 * (1 - 2 * t_ / T_PWM), "%.1f", "% largest A/C duty settled at the counter peak")
    put("capDt" + nm, 100 * (1 - (t_ - TPD) / T_PWM), "%.1f", "% cap if exactly this case is waited for")
# end of the window: the low side leaves the plateau only T_PD + T_DIS after its own timer edge, so the current is still there at T_HOLD
put("mEnd", (T_WIN_SET + TPD + T_DIS - T_HOLD) * 1e9, "%.0f", "ns, low side still conducting after the end of sampling, not used")
put("tdis", T_DIS * 1e9, "%.0f", "ns")
T_BENCH = t_pre(G_FW, I_TRIP, "Lo")[0] - TPD - T_DIS                     # what a board at typical values would allow, both ends measured
put("winBench", T_BENCH * 1e9, "%.0f", "ns"); put("capBench", 100 * (1 - T_BENCH / T_PWM), "%.1f", "%")
for vb, nm in ((12, "Twelve"), (48, "FortyEight"), (60, "Sixty")):
    put("VphCap" + nm, vb / math.sqrt(3) * CAP, "%.1f", "V phase amplitude at the cap, %d V bus" % vb)
    put("VphOld" + nm, vb / math.sqrt(3) * (1 - T_WIN_OLD / T_PWM), "%.1f", "V until D37")
for f, nm in ((40e3, "Forty"), (60e3, "Sixty")):
    put("capFwf" + nm, 100 * (1 - T_WIN_SET * f), "%.1f", "%% late cap at %g kHz" % (f / 1e3))

# Largest speed of two example motors at 48 V (CALC). The maker's no-load speed is taken as the speed at the full SVPWM limit, V / sqrt 3 (ASSUMED);
# resistance left out. Without dead time: speed x cap. With it: the uncompensated dead time (block 02, typical) takes 4/pi V t f from the amplitude,
# as a share of V / sqrt 3: (4 sqrt 3 / pi) t f (motoring, current in phase with the voltage).
for nm, key in (("AKseventy", "AK70-10 KV100"), ("AKten", "AK10-9 V2 KV60")):
    n0 = RI["motors"]["value"][key]["nl_rpm_out_48"]
    for tag, cap_, td_ in (("Old", 1 - HALF_OLD / 1600, 304e-9), ("New", 1 - HALF / 1600, float(GD["gdDtLo"]) * 1e-9)):
        put("spd" + tag + nm, n0 * cap_, "%.0f", "rpm at the output, cap alone")
        put("spdDt" + tag + nm, n0 * (cap_ - 4 * math.sqrt(3) / math.pi * td_ * F_PWM), "%.0f", "rpm, with the dead time")

# =============================================================== output filter and ADC S&H
section("filter")
put("Rf", R_F, "%.0f", "Ohm (R43-R45, fitted, BOARD design.py l.261-263)")
put("Cf", C_F * 1e12, "%.0f", "pF (C48-C50, BOARD design.py l.264-267)")
# BOARD: capacitor signal pad (SOx side) to the U5 ADC pad centre, straight line, KiCad python on
# hardware/better-md80.kicad_pcb at c8ca438 (board loaded read-only): C48 (154.25, 95.18) -> U5.8 (156.588, 95.25)
for nm, v in (("dCfortyEight", 2.34), ("dCfortyNine", 4.97), ("dCfifty", 3.88)):
    put(nm, v, "%.2f", "mm to U5 pin 8 / 9 / 10")
put("Cadc", C_ADC * 1e12, "%.0f", "pF")
put("tauRC", TAU_RC * 1e9, "%.1f", "ns")
put("fcRC", 1 / (2 * math.pi * R_F * C_F) / 1e6, "%.1f", "MHz")
put("Iload", C_F * SR * 1e3, "%.1f", "mA to slew C at SR")
put("Iso", ISO * 1e3, "%.0f", "mA ISO max")
put("Cratio", C_F / 60e-12, "%.1f", "x the 60 pF characterised load")
VKICK = VREF * C_ADC / (C_F + C_ADC)
put("Vkick", VKICK * 1e3, "%.1f", "mV charge-sharing step, worst previous voltage")
put("Vkicklsb", VKICK / LSB, "%.0f", "LSB")
T_NEED = TAU_RC * math.log(VKICK / (0.5 * LSB))
put("tneed", T_NEED * 1e9, "%.0f", "ns to recover to 0.5 LSB")
put("halfLSB", 0.5 * LSB * 1e3, "%.3f", "mV")
TAU_H = 100.0 * (C_F + C_ADC)
put("tneedH", TAU_H * math.log(VKICK / (0.5 * LSB)) * 1e9, "%.0f", "ns to recover with 100 Ohm")
put("dtpreH", math.log(100) * (TAU_H - TAU_RC) * 1e9, "%.0f", "ns added to t_pre by 100 Ohm instead of 47")
put("fpole", 1 / (2 * math.pi * 100 * C_F) / 1e6, "%.1f", "MHz load pole with an assumed 100 Ohm output")
put("xoverratio", 21 / 6, "%.1f", "crossover at G=5 against G=20")
put("nneed", T_NEED * 60e6, "%.1f", "cycles at 60 MHz")
put("Ckick", C_ADC * 2 ** (NBIT + 1) * 1e9, "%.0f", "nF needed for <0.5 LSB kick with no recovery")
put("RainMax", 100, "%.0f", "Ohm RAIN max at 2.5 cycles, fast channel (DS13122 Table 61)")
put("RainTwelve", 680, "%.0f", "Ohm RAIN max at 12.5 cycles")
# corner before / after for the current board (no R): kick at 470 pF still 34.7 mV, recovered by the CSA loop
put("phaseloss", math.degrees(math.atan((UGB / 21) / (1 / (2 * math.pi * 100 * C_F)))), "%.0f",
    "deg lost at crossover if CSA Rout = 100 Ohm (ASSUMED)")

# =============================================================== sense loop geometry (BOARD, board_geom.py)
section("sense loop")
# Copper heights from the stack-up saved in the board file (BOARD hardware/better-md80.kicad_pcb, (stackup ...),
# written by tools/stackup.py): read in order, each copper layer's centre measured down from the top of F.Cu.
_pcb = open(os.path.join(HERE, "..", "..", "..", "hardware", "better-md80.kicad_pcb"), encoding="utf-8").read()
_stk = _pcb[_pcb.index("(stackup"):_pcb.index("(copper_finish", _pcb.index("(stackup"))]
_ly = re.findall(r'\(layer "([^"]+)"\s*\(type "([^"]+)"\)\s*(?:\(thickness ([0-9.]+)\))?', _stk)
STACK = [(n, float(t)) for n, ty, t in _ly if ty in ("copper", "prepreg", "core")]
Z, _top = {}, 0.0
for _n, _t in STACK:
    if _n.endswith(".Cu"):
        Z[_n[:-3]] = _top + _t / 2
    _top += _t
T_CU = put("tcu", dict(STACK)["F.Cu"], "%.3f", "mm copper, every layer (board stack-up)")
DIEL = [t for n, t in STACK if not n.endswith(".Cu")]
for _i, _nm in enumerate(("One", "Two", "Three", "Four", "Five")):
    put("diel" + _nm, DIEL[_i], "%.2f", "mm dielectric %d" % (_i + 1))
put("zF", Z["F"], "%.3f", "mm F.Cu centre below the top of F.Cu")
put("zIntwo", Z["In2"], "%.3f", "mm In2 centre")
put("zInthree", Z["In3"], "%.3f", "mm In3 centre")
put("zFtwo", Z["In2"] - Z["F"], "%.3f", "mm F.Cu to In2")
put("zTwothree", Z["In3"] - Z["In2"], "%.3f", "mm In2 to In3")
# the first version's heights (35 um inner copper, 0.45 mm middle dielectric), kept only to show the change
Z_OLD = {"F": 0.035, "In2": 0.07 + 0.2 + 0.035 + 0.2 + 0.0175, "In3": 0.07 + 0.2 + 0.035 + 0.2 + 0.035 + 0.45 + 0.0175}
put("zFtwoOld", Z_OLD["In2"] - Z_OLD["F"], "%.4f", "mm F.Cu to In2, first version")
put("zTwothreeOld", Z_OLD["In3"] - Z_OLD["In2"], "%.3f", "mm In2 to In3, first version")
LOOPA = [  # SPA shunt -> U4, then SNA U4 -> shunt; closed through the shunt
    (146.1, 114.15, "F"), (146.3, 113.2, "F"), (146.3, 113.2, "In2"), (144.08, 113.2, "In2"),
    (143.73, 112.85, "In2"), (143.73, 105.88, "In2"), (143.2, 105.35, "In2"), (143.2, 102.6, "In2"),
    (140.9, 100.3, "In2"), (140.9, 99.05, "In2"), (140.9, 99.05, "F"), (142.062, 99.05, "F"),
    (142.062, 99.55, "F"), (141.55, 99.55, "F"), (141.1, 100.0, "F"), (141.1, 104.25, "F"), (141.45, 104.6, "F"),
    (143.18, 104.6, "F"), (143.73, 105.15, "F"), (143.73, 105.15, "In3"), (143.73, 111.65, "In3"),
    (144.08, 112.0, "In3"), (146.3, 112.0, "In3"), (146.3, 112.0, "F"), (146.1, 111.05, "F")]
LOOPC = [
    (156.1, 114.15, "F"), (156.3, 113.2, "F"), (156.3, 113.2, "In3"), (154.25, 113.2, "In3"),
    (153.9, 112.85, "In3"), (153.9, 102.15, "In3"), (153.55, 101.8, "In3"), (149.4, 101.8, "In3"),
    (149.4, 101.8, "F"), (147.1, 101.8, "F"), (146.75, 101.45, "F"), (146.75, 100.237, "F"),
    (147.25, 100.237, "F"), (147.25, 100.95, "F"), (147.6, 101.3, "F"), (154.25, 101.3, "F"),
    (154.25, 101.3, "In3"), (154.25, 111.65, "In3"), (154.6, 112.0, "In3"), (156.3, 112.0, "In3"),
    (156.3, 112.0, "F"), (156.1, 111.05, "F")]


def vec_area(loop, z=None):
    z = Z if z is None else z
    p = np.array([(x, y, z[l]) for x, y, l in loop])
    q = np.roll(p, -1, axis=0)
    a = 0.5 * np.cross(p, q).sum(axis=0)
    return a  # mm^2 (x, y, z components)


AA, AC = vec_area(LOOPA), vec_area(LOOPC)
put("Axy", abs(AA[2]), "%.1f", "mm2 phase A loop, flat (vertical field)")
put("Avert", math.hypot(AA[0], AA[1]), "%.2f", "mm2 phase A loop, upright (horizontal field)")
put("Cxy", abs(AC[2]), "%.1f", "mm2 phase C loop, flat")
put("Cvert", math.hypot(AC[0], AC[1]), "%.2f", "mm2 phase C loop, upright")
AAo, ACo = vec_area(LOOPA, Z_OLD), vec_area(LOOPC, Z_OLD)
put("AvertOld", math.hypot(AAo[0], AAo[1]), "%.2f", "mm2 phase A upright, first version's heights")
put("CvertOld", math.hypot(ACo[0], ACo[1]), "%.2f", "mm2 phase C upright, first version's heights")
put("AvertFrac", 100 * math.hypot(AA[0], AA[1]) / abs(AA[2]), "%.0f", "% phase A upright over flat")
put("ACratio", abs(AC[2]) / abs(AA[2]), "%.1f", "phase C flat area over phase A")
# BOARD track lengths by layer (mm), read with pcbnew from hardware/better-md80.kicad_pcb
for nm, v in (("lSPAin", 17.69), ("lSPAf", 2.13), ("lSNAin", 9.21), ("lSNAf", 9.37), ("lSPCin", 17.89),
              ("lSPCf", 4.98), ("lSNCin", 12.54), ("lSNCf", 8.83), ("lSO", 8.79)):
    put(nm, v, "%.1f", "mm")
L_STACK = 112.85 - 105.88
put("Lstack", L_STACK, "%.1f", "mm SPA (In2) over SNA (In3) run")
# Pick-up from a straight current path d away (field mu0 I / (2 pi d), taken uniform over the loop):
# V = A dB/dt = A * 2e-7 / d * di/dt. d ASSUMED; di/dt per unit at the edges, ripple slope at the sample.
D_SRC = 5e-3
L_PH = RI["motors"]["value"]["AK70-10 KV100"]["L_LL"] / 2
V_PH = RD["V_ph_amp_nom"]
DIDT_RIP = V_PH / L_PH      # A/s: largest phase-voltage amplitude at 48 V across the AK70-10 phase inductance
put("Vph", V_PH, "%.1f", "V")
put("Lph", L_PH * 1e6, "%.1f", "uH")
put("dsrc", D_SRC * 1e3, "%.0f", "mm assumed distance to the switched current path")
put("ripslope", DIDT_RIP / 1e6, "%.2f", "A/us")
for area, nm in ((abs(AA[2]), "A"), (abs(AC[2]), "C")):
    k = area * 1e-6 * 2e-7 / D_SRC                    # V per (A/s)
    put("Vedge" + nm, k * 1e9 * 1e3, "%.0f", "mV per A/ns at the edges")
    put("Vsamp" + nm, k * DIDT_RIP * 1e6, "%.0f", "uV at the sample instant")
    put("Isamp" + nm, k * DIDT_RIP / R0 * 1e3, "%.0f", "mA at the sample instant")
# the upright areas in a horizontal field of the same strength (same uniform-field estimate)
for area, nm in ((math.hypot(AA[0], AA[1]), "A"), (math.hypot(AC[0], AC[1]), "C")):
    put("Vedgevert" + nm, area * 1e-6 * 2e-7 / D_SRC * 1e9 * 1e3, "%.0f", "mV per A/ns, upright area")
# Capacitive pick-up of SNA from the VBUS plane under it (In3 over In4, dielectric 4 of the board stack-up,
# er 4.5 ASSUMED), into the low-impedance side (sense trace to the shunt). Edge dv/dt of the bus ASSUMED 1 V/ns.
C_SNA = 8.854e-12 * 4.5 * 0.2e-3 * 9.21e-3 / (DIEL[3] * 1e-3)
put("CSNA", C_SNA * 1e12, "%.2f", "pF SNA to VBUS")
put("VcapSNA", C_SNA * 1e9 * R_SNA * 1e6, "%.0f", "uV per V/ns of bus edge")

# =============================================================== over-current trips
section("trips")
RDS_TYP, RDS_MAX = 1.8e-3, 2.24e-3        # ISC022N10NM6 Rev 2.1 Table 4, VGS 10 V
RDS_TYP8, RDS_MAX8 = 2.2e-3, 2.7e-3       # VGS 8 V
K150, KM40 = 1.936, 0.744                 # Diagram 9 traced from the vector path, Tj 150 C and -40 C
VDS = [(0.4, 0.36, 0.44), (0.5, 0.45, 0.55), (0.6, 0.54, 0.66), (0.7, 0.63, 0.77), (0.8, 0.72, 0.88)]
put("RdsTyp", RDS_TYP * 1e3, "%.2f", "mOhm")
put("RdsMax", RDS_MAX * 1e3, "%.2f", "mOhm")
put("RdsTypEight", RDS_TYP8 * 1e3, "%.1f", "mOhm")
put("RdsMaxEight", RDS_MAX8 * 1e3, "%.1f", "mOhm")
put("Khot", K150, "%.2f", "")
put("Kcold", KM40, "%.2f", "")
put("RdsHot", RDS_MAX * K150 * 1e3, "%.2f", "mOhm max at 150 C, 10 V")
put("RdsHotEight", RDS_MAX8 * K150 * 1e3, "%.2f", "mOhm max at 150 C, 8 V")
VN = {0.4: "Four", 0.5: "Five", 0.6: "Six", 0.7: "Seven", 0.8: "Eight"}
for v, vmin, vmax in VDS:
    put("ItrLo" + VN[v], vmin / (RDS_MAX * K150), "%.0f", "A lowest trip, 10 V, hot, VDS_LVL %.1f" % v)
    put("ItrHi" + VN[v], vmax / RDS_TYP, "%.0f", "A highest trip, 10 V, 25 C typ")
    put("ItrLoE" + VN[v], vmin / (RDS_MAX8 * K150), "%.0f", "A lowest trip, 8 V, hot")
    put("ItrHiE" + VN[v], vmax / RDS_TYP8, "%.0f", "A highest trip, 8 V, 25 C typ")


def pick(i, r):
    for v, vmin, vmax in VDS:
        if vmin >= i * r * K150:
            return v
    return None


for i, nm in ((I_LR_AMP, "Amp"), (I_LR_RMS, "Rms")):
    put("Vpk" + nm, i * RDS_MAX * K150, "%.3f", "V drop at the peak, hot, 10 V")
    put("VpkE" + nm, i * RDS_MAX8 * K150, "%.3f", "V drop at the peak, hot, 8 V")
    put("lvl" + nm, pick(i, RDS_MAX), "%.1f", "V VDS_LVL, gate 10 V")
    put("lvlE" + nm, pick(i, RDS_MAX8), "%.1f", "V VDS_LVL, gate 8 V")
put("ItrColdFour", 0.44 / (RDS_TYP * KM40), "%.0f", "A highest trip at -40 C, 0.4 V")
put("SenMin", 0.25 / R0, "%.0f", "A VSENSE OCP at SEN_LVL 0.25 V")
put("SenMax", 1.0 / R0, "%.0f", "A VSENSE OCP at SEN_LVL 1 V")
# firmware trip: measured value I_trip; true current at trip with the zero-cal budget
for g, i_tr, nm in ((G_AMP, I_NEED_AMP, "Amp"), (G_RMS, I_NEED_RMS, "Rms")):
    off = budget(g, 0)[4]
    lo = (i_tr - off) / (1 + GAIN_HI)
    hi = (i_tr + off) / (1 - GAIN_LO)
    put("fwLo" + nm, lo, "%.0f", "A true current, lowest at which the firmware trips")
    put("fwHi" + nm, hi, "%.0f", "A true current, highest")
    put("fwTrip" + nm, i_tr, "%.0f", "A firmware threshold")
put("TripMargin", I_NEED_AMP - I_PK, "%.0f", "A between the 80 A peak and the amp-reading trip")
# recommended VDS_LVL: lowest hardware trip (hot, max RDS) at or above the firmware threshold, so the firmware acts
# first on an ordinary overload and the DRV is the backstop
for i_tr, nm in ((I_NEED_AMP, "Amp"), (I_NEED_RMS, "Rms")):
    for r, rt, gn in ((RDS_MAX, RDS_TYP, ""), (RDS_MAX8, RDS_TYP8, "E")):
        v = pick(i_tr, r)
        vmin, vmax = [(a, b) for (x, a, b) in VDS if x == v][0]
        put("rec" + gn + nm, v, "%.1f", "V recommended VDS_LVL (%s gate)" % ("8 V" if gn else "10 V"))
        put("recLo" + gn + nm, vmin / (r * K150), "%.0f", "A lowest trip, hot")
        put("recHi" + gn + nm, vmax / rt, "%.0f", "A highest trip, 25 C typ")
        put("recCold" + gn + nm, vmax / (rt * KM40), "%.0f", "A highest trip, -40 C typ")

# =============================================================== figures
os.makedirs(FIGD, exist_ok=True)
fig, ax = plt.subplots(figsize=(6.4, 3.6))
t1 = [p[0] for p in PULSE_1M]
ax.loglog(t1, [p[1] for p in PULSE_1M], "-o", color="#1f5fa8", ms=3, label="max pulse power, 1 m$\\Omega$ curve")
ax.loglog(t1, [p[1] for p in PULSE_03M], "-o", color="#5a8a2a", ms=3, label="max pulse power, 0.3 m$\\Omega$ curve")
pts = [("P3, %.0f A DC" % I_LR_RMS, SH["PthreeRms"][1], "^"),
       ("P3, %.0f A DC, and P2, %.0f A rms" % (I_LR_AMP, I_PK), SH["PthreeAmp"][1], "s"),
       ("P2, %.1f A rms" % I_PK_RMS_AMP, SH["PtwoAmp"][1], "v")]
for lab, p, mk in pts:
    ax.loglog([2.0], [p], mk, color="#b03030", ms=6)
    ax.annotate(lab + " (%.1f W)" % p, (2.0, p), textcoords="offset points", xytext=(-175, -3), fontsize=7)
ax.axvline(2.0, color="0.6", lw=0.6, ls="--")
ax.set_xlabel("pulse width (s)")
ax.set_ylabel("power in one shunt (W)")
ax.set_xlim(1e-3, 10)
ax.set_ylim(0.5, 1000)
ax.grid(True, which="both", lw=0.3, color="0.85")
ax.legend(fontsize=7, loc="upper right")
ax.set_title("CSS2H-2512 pulse limit (Bourns p.4, traced) and the 2 s peaks, D$_{low}$ = 1", fontsize=8)
fig.tight_layout()
fig.savefig(os.path.join(FIGD, "04_pulse.png"), dpi=200, facecolor="white")
plt.close(fig)

fig, ax = plt.subplots(figsize=(7.8, 3.0))
x = np.arange(len(GAINS))
ax.bar(x - 0.18, [100 * DUTY[g][0] for g in GAINS], 0.36, color="#1f5fa8", label="sample at the PWM centre")
ax.bar(x + 0.18, [100 * DUTY[g][1] for g in GAINS], 0.36, color="#8fb3dd", label="sample moved to the end of the window")
ax.axhline(100 * CAP, color="#b03030", lw=1, ls="--",
           label="adopted cap, G = %d, late trigger, %.1f %%" % (G_FW, 100 * CAP))
ax.axhline(100 * M_USE, color="0.3", lw=1, ls=":", label="R4 usable modulation, 95 %")
for k, g in enumerate(GAINS):
    ax.text(k - 0.18, 100 * DUTY[g][0] + 0.3, "%.1f" % (100 * DUTY[g][0]), ha="center", fontsize=7)
    ax.text(k + 0.18, 100 * DUTY[g][1] + 0.3, "%.1f" % (100 * DUTY[g][1]), ha="center", fontsize=7)
ax.set_xticks(x)
ax.set_xticklabels(["G = %d" % g for g in GAINS])
ax.set_ylim(70, 100)
ax.set_ylabel("highest A / C duty (%)")
ax.legend(fontsize=7, loc="upper left", bbox_to_anchor=(1.01, 1.0))
ax.set_title("Duty cap on phases A and C at 50 kHz from CSA settling to 1 %%, step at the %.0f A trip" % I_TRIP,
             fontsize=8)
fig.tight_layout()
fig.savefig(os.path.join(FIGD, "04_duty.png"), dpi=200, facecolor="white")
plt.close(fig)

with open(os.path.join(OUTD, "04_numbers.tex"), "w", encoding="utf-8") as f:
    f.write("% written by docs/design/calc/b04_current_sense.py; do not edit\n")
    for k, v in M.items():
        f.write("\\newcommand{\\%s}{%s}\n" % (k, v))
print("\nwrote", len(M), "macros")
