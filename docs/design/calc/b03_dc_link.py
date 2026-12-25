"""Block 03, DC link and protection: bus capacitors, ripple, resonance, TVS and surge, regenerated energy, VBUS sense.

  python -X utf8 docs/design/calc/b03_dc_link.py

Prints every number in tex/03_dc_link.tex and writes
  calc/out/03_numbers.tex   LaTeX macros (prefix \\dl), read by the note
  tex/fig/03_*.png          the plots

Tags as in docs/design/README.md. Every DATASHEET constant names its document and page; BOARD values cite
tools/design.py by line (main @ c8ca438). stdlib + numpy + matplotlib only.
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
OUT = os.path.join(HERE, "out")
FIG = os.path.join(HERE, "..", "tex", "fig")
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
os.makedirs(OUT, exist_ok=True)
os.makedirs(FIG, exist_ok=True)

REQ = json.load(open(os.path.join(OUT, "requirements.json")))
RI, RD = REQ["inputs"], REQ["derived"]
SQ2, SQ3 = math.sqrt(2), math.sqrt(3)

MAC = {}


def mac(name, val, fmt="%.3g", label=""):
    """Store a macro \\dl<name>; print it with a label."""
    assert re.fullmatch("[A-Za-z]+", name), name
    s = val if isinstance(val, str) else (fmt % val)
    assert name not in MAC, name
    MAC[name] = s
    if label:
        print("  %-58s %s" % (label, s))
    return val


def head(t):
    print("\n" + t)


# =====================================================================================================================
# INPUTS
# =====================================================================================================================
V_MIN, V_NOM, V_MAX = RI["V_bus_min"]["value"], RI["V_bus_nom"]["value"], RI["V_bus_max"]["value"]
V_PART = RI["V_part_class"]["value"]
I_IN = RI["I_in_max"]["value"]
F_PWM = RI["f_pwm"]["value"]
M_USE = RI["m_svpwm_usable"]["value"]
T_AMB = RI["T_amb_max"]["value"]
T_SHUT = RI["T_fet_shutdown"]["value"]
MOTORS = RI["motors"]["value"]
I_CONT_RMS = RI["I_cont"]["value"]
I_PK = RI["I_peak"]["value"]
M_MAX = M_USE * 2 / SQ3          # largest modulation index M = U_ph,pk / (V_bus / 2) the SVPWM inverter is run at;
#                                  M_USE (fraction of the SVPWM linear limit) is read from requirements.json

# operating points (00_requirements section 2): name -> (phase rms, phase amplitude)
OPS = [("P1", I_CONT_RMS, RD["I_cont_amp"]),
       ("P2a", RD["I_pk_rms_if_amp"], RD["I_pk_amp_if_amp"]),
       ("P2r", RD["I_pk_rms_if_rms"], RD["I_pk_amp_if_rms"])]
OPNAME = {"P1": "P1, 20 A rms", "P2a": "P2, 80 A amplitude", "P2r": "P2, 80 A rms"}

# ---- BOARD (tools/design.py) ----
N_BANK = 24            # L88-89: C100-C123, 2.2 uF 100 V 1206, BULK_MPN (L56) = TDK C3216X7S2A225K160AE
N_TOP, N_BOT = 8, 16   # board file @ c8ca438: C100-C107 on F.Cu, C108-C123 on B.Cu
N_TDK_EXTRA = 1        # L112: C5, same TDK part, VBUS-GND at U1
N_100N = 6             # C2 (L110), C6 (L113), C22/C26/C30 (L200), C42 (L244): 100 nF 100 V 0603 X7R, Murata
#                        GRM188R72A104KA35D, all VBUS-GND
R1, R2, C4 = 100e3, 3.65e3, 10e-9    # L90-94: R1 CRCW0603100KFKEA, R2 Panasonic ERJ-2RKF3651X, C4 10 nF
R2_OLD = 5.1e3         # R2 before 11 Dec 2026 (ERJ-2RKF5101X), the value the second check reviewed
R82, C76 = 1.8, 2.2e-9  # L252-256: VDRAIN filter, Rohm ESR03EZPF1R80 + KEMET C1206C222J1GACTU (C0G 100 V); not in
#                         the bank. DECISION (owner, 13 Dec 2026; block 02 owns it). History: 22 ohm / 2.2 uF, then
#                         1 ohm / 47 nF
R82_HIST = ((22.0, 2.2e-6), (1.0, 47e-9))
TOL_R = 0.01           # R1 CRCW0603 1 %, R2 ERJ-2RKF 1 %
TCR_R = 100e-6         # both +/-100 ppm/K (Vishay doc 20035 p.2; DigiKey parametric for ERJ-2RKF)

# ---- DATASHEET: TDK C3216X7S2A225K160AB, TDK Product Center characteristic data (read 11 Dec 2026) ----
TDK_DCB = [(0, 2.2), (1, 2.27516), (2, 2.29057), (4, 2.2826), (6.3, 2.22586), (10, 2.10624), (16, 1.87162),
           (25, 1.47592), (30, 1.28593), (40, 0.98224), (50, 0.758772), (65, 0.54422), (80, 0.413086), (100, 0.311796)]
TDK_TOL = 0.10                     # +/-10 % (K)
TDK_T50 = [(-55, 0.712126), (-25, 0.732577), (-10, 0.736392), (10, 0.743236), (20, 0.740773), (25, 0.735318),
           (40, 0.740467), (60, 0.743246), (85, 0.744156), (105, 0.75325), (125, 0.782766)]   # uF at 50 V bias
TDK_ESR = [(25.1365e3, 0.0393886), (31.6404e3, 0.0327077), (39.8272e3, 0.027187), (50.1322e3, 0.0230578),
           (63.1036e3, 0.0196696), (79.4313e3, 0.0167096), (99.9837e3, 0.0144397), (125.854e3, 0.0128096),
           (158.418e3, 0.0111124), (199.407e3, 0.00986284), (251.003e3, 0.00865806), (315.948e3, 0.00783847),
           (397.698e3, 0.00714174), (500.599e3, 0.00650343), (630.126e3, 0.00611535), (793.168e3, 0.00595807),
           (998.395e3, 0.00571768), (1.25672e6, 0.00578993), (1.99120e6, 0.00607636), (3.15492e6, 0.00692416)]
TDK_RIP = [(100e3, 1.00236, 5.5125), (500e3, 1.02397, 2.592), (1e6, 1.00185, 2.178)]  # (f, A rms, K rise)
TDK_RIP_END = [(100e3, 1.89016, 19.602), (500e3, 2.81592, 19.602), (1e6, 3.00556, 19.602)]
TDK_VPROOF = 2.5                   # x rated, 1 s (TDK spec GC11010030, Sep 2026, table 1 item 3, p.7)
TDK_TMAX = 125.0                   # operating temperature range -55 to 125 C (product page)
# Same source, two alternates (read 11 Dec 2026):
#  C3216X7S2A225K160AE (soft termination): DC-bias data identical to the AB part; ESR 25.7 mOhm at 47.9 kHz;
#    20 K rise at 1.81 A (100 kHz); T 1.6 +0.3/-0.2 mm
#  C3216X7S2A335K160AB (3.3 uF, same 1206 footprint): DC bias below; ESR 12.9 mOhm at 47.9 kHz, 8.0 mOhm at 95.5 kHz;
#    20 K rise at 2.62 A (100 kHz); T 1.6 +0.3/-0.1 mm
ALT_AE_ESR50 = 0.0256979
ALT33_DCB = [(0, 3.3), (4, 3.3779), (6.3, 3.28078), (10, 3.08129), (16, 2.70422), (25, 2.12070), (35, 1.57445),
             (50, 1.03857), (75, 0.612873), (100, 0.42726)]
ALT33_ESR50 = 0.0129303
# DigiKey API, 11 Dec 2026 (stock on hand, all package types). The two 3.3 uF parts were read again later the same
# day for O10: C3216X7S2A335K160AB 0 (445-15454-1/2/6-ND, all 0), CGA5L3X7S2A335K160AB 227 (cut tape 445-15583-1-ND)
STOCK = {"C3216X7S2A225K160AB": 0, "C3216X7S2A225K160AE": 14863, "C3216X7S2A335K160AB": 0,
         "CGA5L3X7S2A335K160AB": 227, "ERJ-2RKF3651X": 384578}
# thermal mass of one 1206 part (ASSUMED: BaTiO3-Ni body, density 5.9 g/cm3, specific heat 0.45 J/(g K))
CAP_VOL_CM3 = 0.32 * 0.16 * 0.16
CAP_RHO, CAP_CP = 5.9, 0.45

# ---- DATASHEET: Murata GRM188R72A104KA35D, Murata SimSurfing C-DC bias (25 C, 1 Vrms), traced from the vector chart
MUR_DCB = [(0, 0), (10, -4.54), (12, -6.12), (20, -14.68), (30, -27.96), (40, -40.84), (48, -49.75), (50, -51.75),
           (60, -60.44), (70, -67.17), (80, -72.35), (90, -76.34), (100, -79.43)]   # % change
MUR_C0 = 0.1e-6

# ---- DATASHEET: Littelfuse 5.0SMDJ Series, revised GK 07/02/26 v.4 ----
TVS_VR, TVS_VBR_MIN, TVS_VBR_MAX = 60.0, 66.7, 73.7   # p.2 table, 5.0SMDJ60A, VBR at IT = 1 mA
TVS_VC, TVS_IPP = 96.8, 51.7                          # p.2, 10/1000 us
TVS_IR = 5e-6                                         # p.2, at VR
TVS_ALPHA = 0.103e-2                                  # p.2, max temperature coefficient of VBR, %/C
TVS_PPPM = 5000.0                                     # p.1, 10/1000 us at TJ = 25 C
TVS_PD = 6.5                                          # p.1, steady state on infinite heat sink at TL = 50 C
TVS_TJMAX = 150.0                                     # p.1
# p.4 Fig. 3: 100 % up to 25 C, straight line to 50 % at 150 C
# p.3 Fig. 2 (log-log), traced from the PDF vector path: axis x 348.06 pt = 0.001 ms, 544.87 pt = 10 ms;
# y 595.33 pt = 1 kW, 476.21 pt = 1000 kW; curve vertices (x, y) in pt:
TVS_FIG2_PTS = [(348.06, 513.65), (405.51, 534.31), (452.47, 552.30), (475.54, 560.67), (500.94, 570.30),
                (520.79, 577.74), (544.87, 586.69)]


def fig2_kw(td_ms):
    xs = [(math.log10(0.001) + (x - 348.06) / (544.87 - 348.06) * 4) for x, _ in TVS_FIG2_PTS]
    ys = [((595.33 - y) / (595.33 - 476.21) * 3) for _, y in TVS_FIG2_PTS]
    return 10 ** float(np.interp(math.log10(td_ms), xs, ys))


def tvs_derate(tj):
    return 1.0 if tj <= 25 else max(0.0, 1.0 - 0.5 * (tj - 25) / (150 - 25))


# ---- DATASHEET: limits of every part on the bus ----
LIM = [("FET VDS (Infineon ISC022N10NM6, Rev 2.1 p.1)", 100.0),
       ("LM5017 VIN, UVLO, RON to RTN (TI SNVS783K 6.1)", 100.0),
       ("DRV8353F VDRAIN, SHx (TI SLVSFV1B 7.1)", 102.0),
       ("bus capacitors, rated voltage (TDK, Murata)", 100.0)]
DRV_SLEW = 2.0                    # V/us, DRV8353F VDRAIN slew rate abs max (SLVSFV1B 7.1, p.6)

# ---- DATASHEET: STM32G491 DS13122 Rev 4 ----
PIN_ABS = 4.0                     # Table 14 p.71: input voltage on TT_xx pins, max 4.0 V
VREF = 3.3                        # VREF+ = VDDA = +3V3A
ADC_BITS = 12
C_ADC = 5e-12                     # Table 60 p.121, CADC typ
F_ADC = 60e6                      # Table 61 p.123 is given at 60 MHz

# ---- DATASHEET: Vishay D/CRCW e3, doc 20035, rev 14-Apr-2026 ----
CRCW0603_UMAX = 75.0              # p.2 operating voltage, 0603
CRCW0603_P70 = 0.10               # p.2 rated dissipation, 0603 (standard)
CRCW_OVL = 2.0                    # p.9 tests 8.1 / 8.2: short-term overload and 10/700 us pulses at <= 2 x Umax

# ---- STUDY ----
ST_SURGE = {  # sim/out/bus_surge.txt
    "hp05_smbj": 97.9, "hp2_smbj": 106.2, "hp2_none": 108.2, "hp2_ecap": 72.3, "hp2_smcj": 103.7, "hp2_smdj": 96.4,
    "hp2_smdj_I": 50.3, "rg5": 88.3, "rg20": 146.8, "rg20_ext": 70.9, "rg20_smdj": 80.7}
# sim/bus_surge.py model: step 0 -> 60 V in 10 ns, Lc 2 uH + 40 mOhm + 1 mOhm, Cbus 20 uF, Rload 1 kOhm,
# 5.0SMDJ60A as diode BV 70 V, Rs 0.52 Ohm
ST_HP = dict(L=2e-6, R=41e-3, C=20e-6, Rl=1e3, bv=70.0, rs=0.52, tr=10e-9)
ST_POLES = os.path.join(REPO, "sim", "out", "bus_poles.log")
ST_SWEEP = os.path.join(REPO, "sim", "out", "bus_sweep.json")
ST_FE, ST_VDC, ST_N = 200.0, 48.0, 24        # sim/bus_ripple.py L278-279, bank_n L36
# STUDY, 50 kHz runs of sim/bus_ripple.py (build, solve_stack) with sim/inverter_ripple.py (run, pts 400, f_e 200 Hz),
# 13 Dec 2026, not saved in sim/out. Harmonics to 1 MHz; the cable branch current and the board-port voltage as in
# bus_ripple.sweep(). (a) The review's check point: 60 V, AK70-9 V3 at 12.8 A amplitude, M 1.0, PDS, 1 m, 0.70 uH/m,
# bank 15.631 uF (as 24 equal parts). Results agree with verify_sch M2 (10.051 / 10.629 A).
ST_CONN = dict(cbank=15.631, idc=9.5484, iac_nom=3.1378, iac_least=4.6687)
# (b) Sweep: 4 example motors x M (0.5, 0.8, 1.0, 1.0483) x bus (48, 60 V) x bank C(V) of this note (25 TDK + 6 Murata,
# nominal and low corner) x source (PDS; battery, 3 L; bench, 4 C/L) x lead (1, 2 m) x L' 0.50-1.30 uH/m in 0.05 x
# damping (nominal, least). 34 816 cases. Per case a = I_DC / I_amp and b = I_ac,cable / I_amp.
ST_CONN_RATIO = {"least": 0.6386, "nominal": 0.6260}   # max b / a: 60 V, AK60-6 V3, M 0.5, PDS, 1 m, 0.50 uH/m,
#                                                        low-corner bank (both dampings)
ST_CONN_A = 0.3603         # a at that case
ST_CONN_B_MAX = 0.4948     # max b (least damped): 60 V, AK60-6 V3, M 1.048, bench, 1 m, 0.65 uH/m, low corner
ST_Q50 = {"least": 8.356, "nominal": 5.657}   # max (v_pp / I_amp) x C used, V uF / A, 1-2 m: 60 V, AK60-6 V3,
#                                               low corner (least: M 1.048, bench, 1 m, 0.65 uH/m; nominal: M 1.0, PDS,
#                                               1 m, 0.75 uH/m)

# ---- ASSUMED ----
L_LEAD_PER_M = 1e-6               # as sim/bus_surge.py (2 m -> 2 uH); bundled-pair formula gives 0.5-1.3 uH/m
R_LEAD = 41e-3
TJ_LIST = [25.0, T_AMB, 85.0, T_SHUT]   # TVS junction = local board temperature; 100 C = MAB's FET shutdown
RISE_LIM = 20.0                   # K, MLCC self-heating limit (TDK curves end at 19.6 K)
T_COLD = -55.0                    # coldest point of TDK's bias curve, used for the low-capacitance corner
DT_R = 60.0                       # K, resistor temperature excursion from a 25 C calibration (25 -> 85 C)
# Firmware OV reaction, PWM periods after the filtered VBUS reading crosses 63 V (firmware/src @ c8ca438, read only,
# not measured): the VBUS conversion started in one PWM interrupt is read in the next (control/motor.c,
# ADC1_2_IRQHandler); the trip needs 2 consecutive readings above 63 V (control/protection.c, OV_SAMPLES 2); every
# 64th slot converts the die sensor instead of VBUS (motor.c, reg_div & 63); pwm_zero_vector() acts at once.
# A crossing just after a sample: next sample 1 T later, read 2 T later (count 1), next read 3 T later (count 2).
LAT_PERIODS_TYP = 3               # without the sensor slot
LAT_PERIODS = 4                   # with the sensor slot in between: the worst case, used below
V_PRE_LIM = 64.0                  # V, hot-plug peak the note asks for: 2.7 V under VBR min, so the TVS stays off

# =====================================================================================================================
# 1. Capacitance
# =====================================================================================================================
head("1. CAPACITANCE")
dv, dc = np.array(TDK_DCB).T
dc = dc * 1e-6


def c_tdk(v):
    return float(np.interp(v, dv, dc))


def c_mur(v):
    mv, mc = np.array(MUR_DCB).T
    return MUR_C0 * (1 + float(np.interp(v, mv, mc)) / 100)


t50 = np.array(TDK_T50)
k_t_min = float(t50[:, 1].min() / 0.735318)
k_t_max = float(t50[:, 1].max() / 0.735318)
k_lo = (1 - TDK_TOL) * k_t_min
k_hi = (1 + TDK_TOL) * k_t_max


def c_bank(v, k=1.0, n_tdk=N_BANK + N_TDK_EXTRA, n_mur=N_100N):
    return n_tdk * c_tdk(v) * k + n_mur * c_mur(v)


for v, nm in ((V_MIN, "Twelve"), (V_NOM, "FortyEight"), (V_MAX, "Sixty")):
    mac("Cpart" + nm, c_tdk(v) * 1e6, "%.3f", "TDK part at %g V, uF" % v)
    mac("CpartRatio" + nm, 100 * c_tdk(v) / 2.2e-6, "%.0f", "  as %% of 2.2 uF")
    mac("Cmur" + nm, c_mur(v) * 1e9, "%.0f", "Murata 100 nF at %g V, nF" % v)
    mac("Cbank" + nm, c_bank(v) * 1e6, "%.1f", "bank (25 TDK + 6 x 100 nF) at %g V, uF" % v)
    mac("CbankLo" + nm, c_bank(v, k_lo) * 1e6, "%.1f", "  low corner, uF")
    mac("CbankHi" + nm, c_bank(v, k_hi) * 1e6, "%.1f", "  high corner, uF")
mac("CbankZero", c_bank(0) * 1e6, "%.1f", "bank at 0 V, uF")
mac("CrowFortyEight", N_BANK * c_tdk(V_NOM) * 1e6, "%.1f", "24-part row alone at 48 V, uF")
mac("CrowSixty", N_BANK * c_tdk(V_MAX) * 1e6, "%.1f", "24-part row alone at 60 V, uF")
mac("KtMin", k_t_min, "%.3f", "TDK 50 V-bias temperature factor, min (-55 C)")
mac("KtMax", k_t_max, "%.3f", "TDK 50 V-bias temperature factor, max (125 C)")
mac("KtTwentyFive", 0.740467 / 0.735318, "%.3f", "  at 40 C")
mac("Klo", k_lo, "%.3f", "low corner factor (-10 %, cold)")
mac("Khi", k_hi, "%.3f", "high corner factor (+10 %, 125 C)")
C48, C60 = c_bank(V_NOM), c_bank(V_MAX)
C48L, C60L = c_bank(V_NOM, k_lo), c_bank(V_MAX, k_lo)
mac("SimCheckFE", abs(c_tdk(V_NOM) * 1e6 - 0.80) / 0.80 * 100, "%.1f", "docs/simulation.md 0.80 uF at 48 V, diff %")
mac("SimCheckSixty", abs(c_tdk(V_MAX) * 1e6 - 0.62) / 0.62 * 100, "%.1f", "docs/simulation.md 0.62 uF at 60 V, diff %")
mac("MurDropFE", -float(np.interp(48, *np.array(MUR_DCB).T)), "%.0f")
mac("MurDropSixty", -float(np.interp(60, *np.array(MUR_DCB).T)), "%.0f")
mac("TauVdrain", R82 * C76 * 1e9, "%.1f", "VDRAIN filter R82 x C76, ns (C0G: no bias loss)")
mac("Rvd", R82, "%.1f")
mac("Cvd", C76 * 1e9, "%.1f")
mac("CvdShareBank", C76 / C60 * 100, "%.3f", "C76 as share of the bank at 60 V, %")
mac("Nmur", N_100N, "%d")
mac("Ntdk", N_BANK + N_TDK_EXTRA, "%d")
mac("Ntop", N_TOP, "%d")
mac("Nbot", N_BOT, "%d")


TRAP = getattr(np, "trapezoid", None) or np.trapz


def charge(v0, v1, k=1.0):
    vv = np.linspace(v0, v1, 2001)
    return float(TRAP([c_bank(x, k) for x in vv], vv))


def energy(v0, v1, k=1.0):
    vv = np.linspace(v0, v1, 2001)
    return float(TRAP([c_bank(x, k) * x for x in vv], vv))


# fast lookup of the bank capacitance for the transient runs (10 mV grid, 0-150 V)
_VG = np.arange(0, 150.0, 0.01)
_CTAB = {k: [c_bank(v, k) for v in _VG] for k in (1.0, k_lo)}


def c_fast(k):
    tab, n = _CTAB[k], len(_VG) - 1
    return lambda v: tab[min(n, int(v * 100))] if v > 0 else tab[0]


# =====================================================================================================================
# 2. Ripple current (Kolar & Round, IEE Proc. EPA 153(4) 2006, eq. for I_C,rms of a PWM VSI)
# =====================================================================================================================
head("2. RIPPLE CURRENT")
KA, KB = SQ3 / (4 * math.pi), SQ3 / math.pi


def kr(i_rms, M, c):
    """Capacitor rms current with the source taking only DC: I_rms sqrt(2M[sqrt3/4pi + cos^2 phi (sqrt3/pi - 9M/16)])."""
    return i_rms * math.sqrt(max(0.0, 2 * M * (KA + c ** 2 * (KB - 9 * M / 16))))


M_STAR = 8 * (KA + KB) / 9
G_STAR = math.sqrt(2 * M_STAR * (KA + KB - 9 * M_STAR / 16))
mac("KA", KA, "%.4f")
mac("KB", KB, "%.4f")
mac("Muse", M_USE * 100, "%.1f", "share of the SVPWM linear limit used (requirements.json m_svpwm_usable), %")
mac("Mmax", M_MAX, "%.3f", "largest M in use (m x 2/sqrt3)")
mac("Mstar", M_STAR, "%.3f", "M of the maximum at cos phi = 1")
mac("Gstar", G_STAR, "%.3f", "I_C,rms / I_rms at that maximum")
mac("Gzero", kr(1, M_MAX, 0.0), "%.3f", "I_C,rms / I_rms at cos phi = 0, M max")


# ---- switched SVPWM model: checks the closed form, gives the spectrum and the cap-only voltage ripple ----
def svpwm(M, cphi, i_amp, nper=50, pts=800):
    n = nper * pts
    t = (np.arange(n) + 0.5) / n                       # one fundamental period, normalised
    th = 2 * np.pi * t
    phi = math.acos(max(-1.0, min(1.0, cphi)))
    v = np.array([0.5 * M * np.cos(th - 2 * np.pi * k / 3) for k in range(3)])
    v0 = -(v.max(0) + v.min(0)) / 2
    d = 0.5 + v + v0
    car = np.abs(((t * nper) % 1.0) * 2 - 1)              # triangle 1 -> 0 -> 1, centre-aligned
    s = (d > car).astype(float)
    i = np.array([i_amp * np.cos(th - 2 * np.pi * k / 3 - phi) for k in range(3)])
    idc = (s * i).sum(0)
    return t, idc


def cap_only_vpp(idc, f1, C):
    dt = 1.0 / (f1 * len(idc))
    q = np.cumsum(idc - idc.mean()) * dt
    return float((q.max() - q.min()) / C)


selftest = []
for M, c in ((0.3, 1.0), (0.6, 1.0), (0.9, 0.8), (1.1, 1.0), (0.6, 0.0)):
    _, idc = svpwm(M, c, SQ2)
    num = float(idc.std())
    selftest.append((M, c, num, kr(1.0, M, c)))
    print("  self-test M %.2f cos %.1f: switched %.4f, closed form %.4f (%+.2f %%)"
          % (M, c, num, kr(1.0, M, c), 100 * (num / kr(1.0, M, c) - 1)))
mac("SelfTestMaxErr", max(abs(a / b - 1) * 100 for _, _, a, b in selftest), "%.1f", "closed form vs switched, max %")


def kr_max(i_rms, i_amp, limit_in=None):
    best = (0.0, 0, 0)
    for M in np.linspace(0.01, M_MAX, 120):
        for c in np.linspace(0, 1, 101):
            if limit_in is not None and 0.75 * M * i_amp * c > limit_in:
                continue
            g = kr(i_rms, M, c)
            if g > best[0]:
                best = (g, M, c)
    return best


def lr_max(i_amp, limit_in=None):
    """Locked rotor, one leg at I and two at -I/2: one active state of duty D carries I. I_C = I sqrt(D(1-D))."""
    D = 0.5 if limit_in is None else min(0.5, limit_in / i_amp)
    return i_amp * math.sqrt(D * (1 - D)), D


fe = np.array([f for f, _ in TDK_ESR])
fr = np.array([r for _, r in TDK_ESR])


def esr(f):
    return float(10 ** np.interp(math.log10(f), np.log10(fe), np.log10(fr)))


# The fitted part is the soft-termination AE (BULK_MPN). TDK gives its ESR at one point near f_pwm (47.9 kHz); the
# AB curve is scaled by the ratio there (ASSUMED: same shape). Rth is the AB's (same 1206 body).
K_AE = ALT_AE_ESR50 / esr(47.9e3)


def esr_fit(f):
    return esr(f) * K_AE


ESR_FSW = esr_fit(F_PWM)
rth = [k / (i * i) / esr(f) for (f, i, k) in TDK_RIP]
RTH = float(np.mean(rth))
mac("EsrFsw", esr(F_PWM) * 1e3, "%.1f", "AB part: ESR at f_pwm, mOhm")
mac("EsrAeFortyEight", ALT_AE_ESR50 * 1e3, "%.1f", "AE part: ESR at 47.9 kHz, mOhm (TDK)")
mac("EsrAbFortyEight", esr(47.9e3) * 1e3, "%.1f", "AB part: ESR at 47.9 kHz, mOhm (TDK curve)")
mac("Kae", K_AE, "%.3f", "AE / AB ESR at 47.9 kHz")
mac("EsrFswFit", ESR_FSW * 1e3, "%.1f", "fitted AE part: ESR at f_pwm, AB curve x %.3f, mOhm" % K_AE)
mac("EsrHundred", esr(100e3) * 1e3, "%.1f", "ESR at 100 kHz, mOhm")
mac("EsrFortyK", esr(40e3) * 1e3, "%.1f", "ESR at 40 kHz, mOhm (simulation.md says 27)")
mac("KHundred", TDK_RIP[0][2] / TDK_RIP[0][1] ** 2, "%.2f", "TDK rise / I^2 at 100 kHz, K/A^2")
mac("Rth", RTH, "%.0f", "part thermal resistance from TDK data, K/W")
mac("RthSpread", (max(rth) - min(rth)) / RTH * 100, "%.1f", "  spread over 100k/500k/1M, %")
mac("IripHundred", TDK_RIP_END[0][1], "%.2f", "TDK curve end at 100 kHz, A rms")
mac("IripLimFsw", math.sqrt(RISE_LIM / (RTH * ESR_FSW)), "%.2f", "current for 20 K at f_pwm ESR, A rms")


def spectrum_esr(M, c, i_amp):
    f1 = F_PWM / 50
    _, idc = svpwm(M, c, i_amp)
    X = np.fft.rfft(idc - idc.mean()) / len(idc)
    p = 2 * np.abs(X[1:]) ** 2
    f = np.arange(1, len(X)) * f1
    keep = f >= 1e3
    w = np.array([esr_fit(max(x, 25e3)) for x in f[keep]])
    return float((p[keep] * w).sum() / p[keep].sum()), float(p[f < 0.75 * F_PWM].sum() / p.sum())


esr_eff_r, lf_frac = spectrum_esr(M_STAR, 1.0, 1.0)
esr_eff_q, _ = spectrum_esr(M_MAX, 0.0, 1.0)
ESR_EFF = max(esr_eff_r, esr_eff_q)
mac("EsrEff", ESR_EFF * 1e3, "%.1f", "spectrum-weighted ESR, worst of the two cases, mOhm")
mac("LfFrac", lf_frac * 100, "%.2f", "share of I_C^2 below 0.75 f_pwm, %")

# STUDY: resonance amplification of the per-part current, sim/out/bus_sweep.json
amp = {"long": [], "short": [], "long_least": [], "short_least": []}
for r in json.load(open(ST_SWEEP)):
    if r["fsw"] != 48e3:
        continue
    mp = MOTORS[r["motor"]]
    M = 0.5 if "M0.5" in r["op"] else 1.0
    ipk = mp["I_rated"] if r["op"].startswith("rated") else mp["I_peak"]
    L, R = mp["L_LL"] / 2, mp["R_LL"] / 2
    v1 = M * ST_VDC / 2
    xl = 2 * math.pi * ST_FE * L * ipk
    e = math.sqrt(v1 ** 2 - xl ** 2) - R * ipk
    cph = math.cos(math.atan2(xl, e + R * ipk))
    ref = kr(ipk / SQ2, M, cph) / ST_N
    key = ("short" if " 0.3m" in r["net"] else "long") + ("_least" if r["damping"] == "least" else "")
    amp[key].append(r["i_part"] / ref)
K_RES = {k: max(v) for k, v in amp.items()}
mac("KresLong", K_RES["long"], "%.2f", "STUDY amplification, 1-2 m leads, nominal damping")
mac("KresShort", K_RES["short"], "%.2f", "STUDY amplification, 0.3 m lead, nominal damping")
mac("KresLongLeast", K_RES["long_least"], "%.2f", "  1-2 m, least damped")
mac("KresShortLeast", K_RES["short_least"], "%.2f", "  0.3 m, least damped")
mac("KresMedian", float(np.median(amp["long"])), "%.2f", "  median, 1-2 m nominal")


def rise(i_part, r=ESR_FSW):
    return RTH * r * i_part ** 2


rip_rows, rip_res = [], {}
for key, i_rms, i_amp in OPS:
    g_u, Mu, cu = kr_max(i_rms, i_amp)
    g_c, Mc, cc = kr_max(i_rms, i_amp, I_IN)
    l_u, _ = lr_max(i_amp)
    l_c, Dc = lr_max(i_amp, I_IN)
    tot_u, tot_c = max(g_u, l_u), max(g_c, l_c)
    rip_res[key] = (tot_u, tot_c)
    K = key.replace("P", "P").replace("2a", "TwoA").replace("2r", "TwoR").replace("1", "One")
    mac("Ic" + K, tot_u, "%.1f", "%s: I_C,rms total, unconstrained, A" % key)
    mac("IcCon" + K, tot_c, "%.1f", "%s: I_C,rms total, input <= 10 A, A" % key)
    mac("IcKr" + K, g_u, "%.1f", "  sinusoidal (Kolar) part, A")
    mac("IcLr" + K, l_u, "%.1f", "  locked-rotor bound, A")
    for tag, tot in (("u", tot_u), ("c", tot_c)):
        for kn, kres in (("1", 1.0), ("long", K_RES["long"]), ("short", K_RES["short"])):
            ip = tot * kres / N_BANK
            rip_res[(key, tag, kn)] = (ip, rise(ip), rise(ip, ESR_EFF))

# P2 lasts t_pk and must rest t_rest (00_requirements R2). A part heats with tau = Rth * C_th; its own body is the
# smallest thermal mass it can have, so tau below is a lower bound and the 2 s factor an upper bound.
CTH = CAP_VOL_CM3 * CAP_RHO * CAP_CP
TAU_TH = RTH * CTH
T_PK = RI["t_peak"]["value"]
F2S = 1 - math.exp(-T_PK / TAU_TH)
DUTY = {"P1": 1.0, "P2a": T_PK / (T_PK + RD["t_rest_if_amp"]), "P2r": T_PK / (T_PK + RD["t_rest_if_rms"])}
mac("Cth", CTH * 1e3, "%.1f", "thermal mass of one part, mJ/K")
mac("TauTh", TAU_TH, "%.1f", "thermal time constant, lower bound, s")
mac("FtwoS", F2S, "%.2f", "fraction of steady rise reached in 2 s, upper bound")
mac("DutyA", DUTY["P2a"] * 100, "%.1f", "P2 duty, amplitude reading, %")
mac("DutyR", DUTY["P2r"] * 100, "%.1f", "P2 duty, rms reading, %")


def burst(key, dt_ss):
    return dt_ss if key == "P1" else dt_ss * (DUTY[key] + F2S)


def verdict(dt):
    return r"\ok" if dt <= RISE_LIM else r"\bad"


for key, _, _ in OPS:
    K = key.replace("2a", "TwoA").replace("2r", "TwoR").replace("1", "One")
    tot_u, tot_c = rip_res[key]
    row = [OPNAME[key], "%.1f" % tot_c]
    for kn, kk in (("1", "Eq"), ("long", "Long"), ("short", "Short")):
        ip, dt1, dt2 = rip_res[(key, "c", kn)]
        db = burst(key, dt1)
        mac("Ip" + K + kk, ip, "%.2f")
        mac("Dt" + K + kk, dt1, "%.0f", "%s, %s sharing: per part %.2f A, steady rise %.1f K, with burst %.1f K "
            "(spectrum ESR %.1f K)" % (key, kn, ip, dt1, db, dt2))
        mac("DtB" + K + kk, db, "%.0f")
        mac("DtEff" + K + kk, dt2, "%.0f")
        mac("V" + K + kk, verdict(db))
        ipu, dtu, _ = rip_res[(key, "u", kn)]
        mac("DtU" + K + kk, dtu, "%.0f", "  unconstrained: %.2f A, %.1f K" % (ipu, dtu))
        row.append("%.2f & %.0f%s & %s" % (ip, dt1, "" if key == "P1" else " (%.0f)" % db, verdict(db)))
    rip_rows.append(" & ".join(row) + r" \\")
mac("RipRows", "\n".join(rip_rows))
mac("IcHalfLr", 0.5, "%.1f")
# alternates: soft-termination 2.2 uF (stock) and 3.3 uF (more C, lower ESR)
mac("AltAeEsrRatio", ALT_AE_ESR50 / esr(47.9e3), "%.2f", "AE / AB ESR near f_pwm")
d33v, d33c = np.array(ALT33_DCB).T
for v, nm in ((V_NOM, "FortyEight"), (V_MAX, "Sixty")):
    mac("AltThree" + nm, float(np.interp(v, d33v, d33c)), "%.3f", "3.3 uF part at %g V, uF" % v)
    mac("AltThreeGain" + nm, (float(np.interp(v, d33v, d33c)) * 1e-6 / c_tdk(v) - 1) * 100, "%.0f",
        "  gain over 2.2 uF part, %")
mac("AltThreeEsrRatio", ALT33_ESR50 / ALT_AE_ESR50, "%.2f", "3.3 uF / fitted 2.2 uF AE ESR near f_pwm")
g60 = float(np.interp(V_MAX, d33v, d33c)) * 1e-6 / c_tdk(V_MAX)
mac("AltThreeRip", (1 - 1 / g60) * 100, "%.0f", "3.3 uF: bus ripple reduction at 60 V (1 - C_old/C_new), %")
mac("AltThreeMode", (1 - math.sqrt(1 / g60)) * 100, "%.0f", "3.3 uF: lead modes move down by, %")
mac("AltThreeHeat", ALT33_ESR50 / ALT_AE_ESR50 * 100, "%.0f", "3.3 uF: heating relative to the fitted AE part, %")
for nm, k in (("AB", "C3216X7S2A225K160AB"), ("AE", "C3216X7S2A225K160AE"), ("Three", "C3216X7S2A335K160AB"),
              ("ThreeCga", "CGA5L3X7S2A335K160AB"), ("Rtwo", "ERJ-2RKF3651X")):
    mac("Stock" + nm, "{:,}".format(STOCK[k]), "%s", "DigiKey stock " + k)

# =====================================================================================================================
# 2b. Connector rms current (verify_sch M2): I_conn,rms = sqrt(I_DC^2 + I_ac,cable^2)
# =====================================================================================================================
head("2b. CONNECTOR")
c_tot_nom = math.hypot(ST_CONN["idc"], ST_CONN["iac_nom"])
c_tot_least = math.hypot(ST_CONN["idc"], ST_CONN["iac_least"])
mac("ConnCbank", ST_CONN["cbank"], "%.3f")
mac("ConnIdc", ST_CONN["idc"], "%.2f", "check point: DC input current, A")
mac("ConnIacNom", ST_CONN["iac_nom"], "%.2f", "  cable ripple, nominal damping, A rms")
mac("ConnIacLeast", ST_CONN["iac_least"], "%.2f", "  cable ripple, least damped, A rms")
mac("ConnTotNom", c_tot_nom, "%.2f", "  connector rms, nominal, A")
mac("ConnTotLeast", c_tot_least, "%.2f", "  connector rms, least damped, A")
mac("ConnOverPct", (c_tot_least / I_IN - 1) * 100, "%.1f", "  over 10 A by, %")
I_LIM = I_IN / math.sqrt(1 + ST_CONN_RATIO["least"] ** 2)
I_LIM_NOM = I_IN / math.sqrt(1 + ST_CONN_RATIO["nominal"] ** 2)
assert I_LIM / ST_CONN_A < I_PK, "amplitude clamp would bind first"
mac("ConnRatio", ST_CONN_RATIO["least"], "%.3f", "sweep: largest I_ac,cable / I_DC, least damped")
mac("ConnRatioCase", "60 V, AK60-6, $M$ = 0.5, PDS, 1 m, 0.50 \\textmu H/m, low-corner bank", "%s")
mac("ConnA", ST_CONN_A, "%.3f")
mac("ConnAmpAtLim", I_LIM / ST_CONN_A, "%.1f", "  amplitude at which that case reaches the limit, A")
mac("IinLim", math.floor(I_LIM * 10) / 10, "%.1f", "firmware DC input-current limit for 10 A rms, A (rounded down)")
mac("IinLimExact", I_LIM, "%.2f", "  unrounded, A")
mac("IinLimNom", I_LIM_NOM, "%.2f", "  nominal damping, A")
mac("ConnBmax", ST_CONN_B_MAX, "%.3f", "sweep: largest cable ripple per A amplitude, A/A")
mac("ConnAmpReactive", I_IN / ST_CONN_B_MAX, "%.0f", "  amplitude at which cable ripple alone reaches 10 A, A")
# Every modulation and power factor: read from sim/out/connector_ripple.txt (sim/connector_ripple.py, 22 Dec 2026)
rip_txt = open(os.path.join(REPO, "sim", "out", "connector_ripple.txt"), encoding="utf-8").read()
rip_rows = {}
for ln in rip_txt.split("Largest lead ripple")[1].split("The same for leads")[0].splitlines()[2:]:
    if ln.strip():
        x = [float(y) for y in ln.split()]
        rip_rows[x[0]] = x[1:]
L_LEAD_MIN = 1.2
RIP_K0, RIP_K1 = 0.11, 0.33
assert "Bound %.2f + %.2f M |sin phi| for leads of %.1f uH and more: 0 of" % (RIP_K0, RIP_K1, L_LEAD_MIN) in rip_txt
mac("RipLeadRows", " \\\\\n".join("%.1f & %.2f & %.2f & %.2f & %.2f" % (ld, r[0], r[2], r[4], r[-1])
                              for ld, r in rip_rows.items() if ld in (0.5, 0.8, 1.0, 1.2, 1.6, 2.0)) + " \\\\", "%s")
mac("RipLmin", L_LEAD_MIN, "%.1f", "smallest lead loop inductance for the connector rule, uH")
mac("RipAtLmin", rip_rows[L_LEAD_MIN][-1], "%.2f", "  largest ripple there, any angle, A rms per A")
mac("RipLenLong", L_LEAD_MIN / 0.50, "%.1f", "  length at 0.50 uH/m, m")
mac("RipLenShort", L_LEAD_MIN / 1.30, "%.1f", "  length at 1.30 uH/m, m")
mac("RipKzero", RIP_K0, "%.2f")
mac("RipKone", RIP_K1, "%.2f")
mac("RipKq", 2 * RIP_K1, "%.2f", "  as the factor on |vd iq - vq id| / VBUS")
# Short leads: sim/out/connector_short_<kHz>.txt (sim/connector_short_leads.py, 22 Dec 2026), with the firmware's duty shift
sl = {k: open(os.path.join(REPO, "sim", "out", "connector_short_%d.txt" % k), encoding="utf-8").read() for k in (50, 60, 38)}
SL_SET = {"A": (0.3, 0.0, 2.05, 1.325), "B": (0.5, 0.0, 0.85, 1.425), "C": (1.2, 0.11, 0.0, 0.33)}
for nm, (ld, k0, kv, kq) in SL_SET.items():
    pat = (r"Setting %.1f uH and more, k0 %.2f, kv %.2f, kq %.3f \(needed [\d.]+\): (\d+) of (\d+) cases above the estimate; connector ([\d.]+) A at most; "
           r"bus peak ([\d.]+) V .*?; bank ([\d.]+) A per part" % (ld, k0, kv, kq))
    r = [[float(x) for x in re.search(pat, t).groups()] for t in sl.values()]
    assert max(x[2] for x in r) * 0.985 <= I_IN, "the firmware's 1.5 % margin does not cover the connector"
    mac("Sl" + nm + "Lead", ld, "%.1f", "lead setting %s, uH" % nm)
    mac("Sl" + nm + "Kzero", k0, "%.2f")
    mac("Sl" + nm + "Kv", 2 * kv, "%.2f", "  factor on |v||i| / VBUS")
    mac("Sl" + nm + "Kq", 2 * kq, "%.2f", "  factor on |vd iq - vq id| / VBUS")
    mac("Sl" + nm + "Over", sum(x[0] for x in r), "%.0f")
    mac("Sl" + nm + "Cases", "%s" % format(int(sum(x[1] for x in r)), ",").replace(",", "\\,"), "%s")
    mac("Sl" + nm + "Real", max(x[2] for x in r), "%.2f", "  largest connector current when held at 10 A, A rms")
    mac("Sl" + nm + "Peak", max(x[3] for x in r), "%.1f", "  largest steady bus peak, V")
    mac("Sl" + nm + "Part", max(x[4] for x in r), "%.2f", "  largest bank current per part, A rms")
    mac("Sl" + nm + "AmpFw", I_IN / (M_MAX * (k0 / M_MAX + kv + kq)), "%.1f", "  amplitude left at M_max, cos phi 0, A")
    for M, mn in ((0.1, "One"), (0.3, "Three"), (0.5, "Five"), (0.9, "Nine")):
        mac("Sl" + nm + "Amp" + mn, min(45.0, I_IN / math.hypot(0.75 * M, k0 + kv * M), 8.4 / (0.75 * M)), "%.1f")
# What stands at the supply end of the lead: sim/connector_supply_end.py (22 Dec 2026). The full grid ran the board on its own
# lead and a capacitor on a battery; a chain through J2 is in the short grid's file. Least damping unless named.
su_txt = {k: open(os.path.join(REPO, "sim", "out", "connector_supply_end%s.txt" % s), encoding="utf-8").read() for k, s in (("full", "_full"), ("short", ""))}


def su_table(txt, title, damping="least"):
    """{row name: [(A rms, cases over 10 A, cases) per lead setting]} of one table of the sweep file."""
    body = txt.split("%s (%s damping)" % (title, damping))[1].split("\n\n")[0]
    rows = re.findall(r"^  (\S.*?) +([\d.]+) \((\d+) of (\d+)\) +([\d.]+) \((\d+) of (\d+)\) +([\d.]+) \((\d+) of (\d+)\)$", body, re.M)
    return {r[0]: [(float(r[i]), int(r[i + 1]), int(r[i + 2])) for i in (1, 4, 7)] for r in rows}


SU_T = ("Own lead for each board: supply, number of other boards on it", "Battery with a capacitor where the lead starts: uF",
        "One board through another board's J2: boards in the chain")
su_own, su_cap, su_thr = su_table(su_txt["full"], SU_T[0]), su_table(su_txt["full"], SU_T[1]), su_table(su_txt["short"], SU_T[2])
su_nom = su_table(su_txt["full"], SU_T[0], "nominal")
assert (len(su_own), len(su_cap), len(su_thr)) == (12, 11, 2)


def su_worst(rows):
    return [max(r[i][0] for r in rows) for i in range(3)]


SU_ROWS = [("Own lead, bare battery, no other board", [su_own["bare battery, 0"]]),
           ("Own lead, bare battery, 1 other board", [su_own["bare battery, 1"]]),
           ("Own lead, bare battery, 3 or 6 other boards", [su_own["bare battery, 3"], su_own["bare battery, 6"]]),
           ("Own lead, bench supply, 0 to 6 other boards", [v for k, v in su_own.items() if k.startswith("bench")]),
           ("Own lead, 282 \\textmu F distribution board, 0 to 6 other boards", [v for k, v in su_own.items() if k.startswith("282")])]
SU_ROWS += [("Battery and one %s \\textmu F capacitor" % c, [su_cap[c]]) for c in ("10", "22", "47", "68", "100", "150")]
SU_ROWS += [("Battery and one capacitor of 220 to 470 \\textmu F", [su_cap[c] for c in ("220", "330", "470")]),
            ("Fed through another board's J2, 2 or 3 boards", list(su_thr.values()))]
mac("SuRows", " \\\\ ".join("%s & %s" % (n, " & ".join(("%.2f" if v <= I_IN else "\\textbf{%.2f}") % v for v in su_worst(r))) for n, r in SU_ROWS) + " \\\\", "%s")
su_a, su_h = su_worst(su_own.values()), su_worst([su_cap[c] for c in ("100", "150", "220", "330", "470")])
for i, nm in enumerate("ABC"):
    mac("SuOwn" + nm, su_a[i], "%.2f", "own lead, any of the three supplies, A rms")
    mac("SuCap" + nm, su_h[i], "%.2f", "  battery and 100 uF or more, A rms")
    mac("SuThr" + nm, su_worst(su_thr.values())[i], "%.1f", "  through another board's J2, A rms")
mac("SuCOver", sum(r[2][1] for r in su_own.values()), "%d", "own lead, 1.2 uH setting: cases over 10 A")
mac("SuCCases", sum(r[2][2] for r in su_own.values()), "%d")
mac("SuCNom", su_worst(su_nom.values())[2], "%.2f", "  the same with nominal damping, A rms")
assert su_a[0] <= I_IN and su_a[1] <= I_IN and max(su_h) <= I_IN and su_worst([v for k, v in su_own.items() if not k.startswith("bare battery, 1")])[2] <= I_IN
# One board alone on a finer grid: leads every 0.01 uH from 0.20 to 1.30, 13 bank values, 12 to 60 V. Run on 22 Dec 2026; its log is not
# in the repository. Values are the largest connector current with the estimate held at 10 A and no ripple cap; the firmware aims at 9.85 A.
SU_FINE = (9.939, 10.132, 10.113)
assert max(SU_FINE) * 0.985 <= I_IN
for v, nm in zip(SU_FINE, "ABC"):
    mac("SuFine" + nm, 0.985 * v, "%.2f", "one board, fine lead grid, x 0.985, A rms")
C_FAR = 13.7e-6 / 2                                          # two low 60 V banks in series
mac("SuFres", 1e-3 / (2 * math.pi * math.sqrt(0.37e-6 * C_FAR)), "%.0f", "hand check: they resonate with 0.37 uH at, kHz")
mac("SuCmin", 150 * 0.8, "%.0f", "150 uF less 20 % tolerance, uF")
C_SER = 13.7e-6 * 282e-6 / (13.7e-6 + 282e-6)               # low 60 V bank in series with the PDS output capacitor
X_RES = (2 * math.pi * F_PWM) ** 2 * C_SER
mac("RipLres", 1e6 / X_RES, "%.2f", "hand check: lead that resonates with them at 50 kHz, uH")
mac("RipGain", 1 / (X_RES * L_LEAD_MIN * 1e-6 - 1), "%.2f", "  gain at 50 kHz of a lead of L_LEAD_MIN")
mac("RipHand", 0.25 / (X_RES * L_LEAD_MIN * 1e-6 - 1), "%.2f", "  x 0.25 A rms per A at 50 kHz (cos phi 0, M 1.0)")

# =====================================================================================================================
# 3. Bus voltage ripple and resonance
# =====================================================================================================================
head("3. BUS VOLTAGE RIPPLE")
vr_rows = []
f1 = F_PWM / 50
worst_sim = {}
for key, i_rms, i_amp in OPS:
    b48 = i_amp / (8 * C48L * F_PWM)
    b60 = i_amp / (8 * C60L * F_PWM)
    best = 0.0
    for M in (0.3, 0.6, 0.9, M_MAX):
        for c in (0.0, 0.5, 1.0):
            _, idc = svpwm(M, c, i_amp)
            best = max(best, cap_only_vpp(idc, f1, C60L))
    worst_sim[key] = best
    K = key.replace("2a", "TwoA").replace("2r", "TwoR").replace("1", "One")
    mac("VbFE" + K, b48, "%.1f", "%s bound I/(8Cf) at 48 V, V p-p" % key)
    mac("VbSixty" + K, b60, "%.1f", "%s bound at 60 V, V p-p" % key)
    mac("VqSixty" + K, 2 * b60, "%.1f", "%s bound I/(4Cf) at 60 V, V p-p" % key)
    mac("VsSixty" + K, best, "%.1f", "%s switched cap-only, worst M/phi, 60 V, V p-p" % key)
mac("RatioSimBound", worst_sim["P1"] / (OPS[0][2] / (8 * C60L * F_PWM)), "%.2f", "switched / (I/8Cf)")
mac("RatioSimQuarter", worst_sim["P1"] / (OPS[0][2] / (4 * C60L * F_PWM)), "%.2f", "switched / (I/4Cf)")
# which corner gives the worst switched ripple
_, idc_r = svpwm(M_STAR, 1.0, 1.0)
_, idc_q = svpwm(M_MAX, 0.0, 1.0)
mac("VsUnity", cap_only_vpp(idc_r, f1, 1.0) * 8 * f1 * 50, "%.2f", "switched ripple x 8Cf/I at M*, cos 1")
mac("VsReactive", cap_only_vpp(idc_q, f1, 1.0) * 4 * f1 * 50, "%.2f", "switched ripple x 4Cf/I at M max, cos 0")

# STUDY ripple per amp of phase amplitude at 48 kHz (sim/out/bus_sweep.json: 48 V, every motor, operating point and
# network corner). Each row's ripple belongs to the bank that row modelled: 24 parts of 0.62 / 0.80 / 0.90 uF by
# corner (sim/bus_ripple.py INPUTS bank_n, bank_c; corners() takes product(bank_c, cable_l_per_m), then the source
# variants: battery 3, pds 1, bench 4). The network is linear and the bank sets the ripple, so for another bank C on
# the same network dV_pp / I = q / C with q = (v_pp / I) x C_row (V uF / A). Scaling by C48 / C(V) instead counted the
# bank loss twice (the worst row already used 0.62 uF per part); verify_sch M3 (13 Dec 2026).
ST_BANK_C = (0.62e-6, 0.80e-6, 0.90e-6)
ST_NVAR = {"battery": 3, "pds": 1, "bench": 4}
vpa, qst = {}, {}
for r in json.load(open(ST_SWEEP)):
    if r["fsw"] != 48e3:
        continue
    mp = MOTORS[r["motor"]]
    ipk = mp["I_rated"] if r["op"].startswith("rated") else mp["I_peak"]
    m_ = re.match(r"(\w+) (\w+) x(\d) ([\d.]+)m c(\d+)", r["net"])
    c_row = ST_N * ST_BANK_C[(int(m_.group(5)) // ST_NVAR[m_.group(2)]) // 3]
    k = ("short" if " 0.3m" in r["net"] else "long", r["damping"])
    vpa[k] = max(vpa.get(k, 0.0), r["v_pp"] / ipk)
    qst[k] = max(qst.get(k, 0.0), r["v_pp"] / ipk * c_row)
mac("VpaLong", vpa[("long", "nominal")], "%.3f", "STUDY V p-p per A amplitude, 1-2 m leads, nominal damping")
mac("VpaLongLeast", vpa[("long", "least")], "%.3f", "  least damped")
mac("VpaShort", vpa[("short", "nominal")], "%.3f", "STUDY V p-p per A amplitude, 0.3 m lead")
mac("CrowStudy", ST_N * ST_BANK_C[0] * 1e6, "%.2f", "bank of the worst STUDY rows, 24 x 0.62 uF, uF")
for k, nm in ((("long", "least"), "QLong"), (("long", "nominal"), "QLongNom"), (("short", "least"), "QShort"),
              (("short", "nominal"), "QShortNom")):
    mac(nm, qst[k] * 1e6, "%.2f", "STUDY q = max (v_pp / I) C_row, %s %s, V uF / A" % k)
mac("QfiftyLeast", ST_Q50["least"], "%.2f", "STUDY 50 kHz: q, least damped, V uF / A")
mac("QfiftyNom", ST_Q50["nominal"], "%.2f", "  nominal")
q50_ok = ST_Q50["least"] <= qst[("long", "least")] * 1e6 and ST_Q50["nominal"] <= qst[("long", "nominal")] * 1e6
mac("QfiftyVerdict", "Both are under the 48 kHz values, so the 48 kHz $q$ covers the board's 50 kHz." if q50_ok else
    r"\textbf{The 50 kHz values are higher; the design uses them.}", "%s")
# design case (the note's rule: low corner for every voltage check; least damping, verify M3-C)
Q_L, Q_S = qst[("long", "least")], qst[("short", "least")]
if not q50_ok:
    Q_L = max(Q_L, ST_Q50["least"] * 1e-6)


def c_lo(v):
    return c_bank(v, k_lo)


def vpa_at(vb, q=Q_L, cb_fn=c_lo):
    """Bus ripple p-p per A of phase amplitude at bus vb: q / C(vb)."""
    return q / cb_fn(vb)


mac("VpaDesFE", vpa_at(V_NOM), "%.3f", "design ripple per A at 48 V (q least / C low corner), V/A")
mac("VpaDesSixty", vpa_at(V_MAX), "%.3f", "  at 60 V, V/A")
vr_rows = []
for key, i_rms, i_amp in OPS:
    K = key.replace("2a", "TwoA").replace("2r", "TwoR").replace("1", "One")
    vl, vs = vpa_at(V_NOM) * i_amp, vpa_at(V_NOM, Q_S) * i_amp
    vl60, vs60 = vpa_at(V_MAX) * i_amp, vpa_at(V_MAX, Q_S) * i_amp
    pk_l, pk_s = V_MAX + vl60 / 2, V_MAX + vs60 / 2
    pk48 = V_NOM + vl / 2
    mac("VstLong" + K, vl, "%.1f", "%s STUDY-scaled ripple, 1-2 m, 48 V, V p-p" % key)
    mac("VstShort" + K, vs, "%.1f", "%s STUDY-scaled ripple, 0.3 m, 48 V, V p-p" % key)
    mac("VpkFE" + K, pk48, "%.1f", "  peak at 48 V, 1-2 m")
    mac("VpkLong" + K, pk_l, "%.1f", "  peak at 60 V, 1-2 m (q / C_lo(60))")
    mac("VpkShort" + K, pk_s, "%.1f", "  peak at 60 V, 0.3 m")

    def vv_(p):
        return r"\ok" if p < TVS_VBR_MIN else (r"\marg" if p < TVS_VBR_MAX else r"\bad")

    mac("VvFE" + K, vv_(pk48))
    mac("VvLong" + K, vv_(pk_l))
    vr_rows.append(r"%s & %.1f & %.1f & %.1f & %.1f %s & %.1f %s & %.1f \\"
                   % (OPNAME[key], 2 * i_amp / (8 * C60L * F_PWM), worst_sim[key], vl, pk48, vv_(pk48), pk_l,
                      vv_(pk_l), pk_s))
mac("VrRows", "\n".join(vr_rows))


def ion_at(vb, cb_fn=c_lo, q=Q_L):
    """Phase amplitude at which the ripple peak vb + I q / (2 C(vb)) reaches VBR min (1-2 m leads unless q = Q_S)."""
    return max(0.0, (TVS_VBR_MIN - vb) * 2 * cb_fn(vb) / q)


# phase amplitude at which the ripple peak reaches VBR min, as a function of bus (design case, 1-2 m leads)
for vb, nm in ((V_NOM, "FortyEight"), (54.0, "FiftyFour"), (V_MAX, "Sixty")):
    mac("Ion" + nm, ion_at(vb), "%.1f", "amplitude at which the ripple peak reaches 66.7 V at %g V bus, 1-2 m, A" % vb)
    mac("IonNom" + nm, ion_at(vb, q=qst[("long", "nominal")]), "%.1f", "  nominal damping, low corner, A")
    mac("IonNomC" + nm, ion_at(vb, c_bank, qst[("long", "nominal")]), "%.1f", "  nominal damping, nominal C, A")
    mac("IonLeastNomC" + nm, ion_at(vb, c_bank), "%.1f", "  least damping, nominal C, A")
mac("IonLong", ion_at(V_MAX), "%.0f", "phase amplitude at which ripple peak reaches 66.7 V at 60 V, 1-2 m, A")
mac("IonShort", ion_at(V_MAX, q=Q_S), "%.0f", "  same, 0.3 m lead, A")
# The earlier scaling (P2 derivation, verify_pwr 13 Dec 2026): dV/I = VpaLong x C48 / C(V), nominal C and damping.
I_CLAMP_FW = 37.0     # firmware hard clamp on the amplitude command (P_I_CLAMP_A), block 04 csIcmd since D37 (24 Dec 2026); was 51


def ion_old(vb):
    return (TVS_VBR_MIN - vb) * 2 / (vpa[("long", "nominal")] * C48 / c_bank(vb))


def v_where(fn, target, lo=V_NOM, hi=V_MAX):
    """Bus voltage at which the falling curve fn crosses target (bisection to 1 mV)."""
    while hi - lo > 1e-4:
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if fn(mid) >= target else (lo, mid)
    return (lo + hi) / 2


v51_old = v_where(ion_old, I_CLAMP_FW)
v51 = v_where(ion_at, I_CLAMP_FW)
mac("IclampFw", I_CLAMP_FW, "%.0f")
mac("CbankFiftyFive", c_bank(55.0) * 1e6, "%.3f", "bank at 55 V, nominal, uF")
mac("CbankFortyEightX", C48 * 1e6, "%.3f", "bank at 48 V, nominal, uF (3 decimals)")
mac("VoldFiftyFive", 55.0 + vpa[("long", "nominal")] * I_CLAMP_FW / 2 * C48 / c_bank(55.0), "%.2f",
    "earlier scaling: ripple peak at 55 V bus, 51 A, V")
mac("IonOldFiftyFive", ion_old(55.0), "%.2f", "earlier scaling: Ion at 55 V, A")
mac("IonOldSixty", ion_old(V_MAX), "%.1f", "earlier scaling: Ion at 60 V, A")
mac("VfiftyOneOld", v51_old, "%.2f", "earlier scaling: bus above which Ion < 51 A clamp, V")
mac("VfiftyOne", v51, "%.2f", "design case: bus above which Ion < 51 A clamp, V")

# ---- O10 against the derated peak (00_requirements R2, DECISION 11 Dec 2026): the board's 2 s rating is block 01's
# locked-rotor limit with the via arrays, read from calc/out/01_numbers.tex (block 01 runs first in build.sh).
# Locked rotor puts the phase amplitude on one leg as DC, so the limit is a phase AMPLITUDE. Read as rms (O1), the
# amplitude would be sqrt(2) larger; both readings are compared.
_n01 = dict(re.findall(r"\\newcommand\{\\(\w+)\}\{([^}]*)\}", open(os.path.join(OUT, "01_numbers.tex"),
                                                                    encoding="utf-8").read()))
assert I_CLAMP_FW == float(_n01["psIlimViasHalfFortyEight"]), "firmware clamp differs from block 01"
DER = {V_NOM: (float(_n01["psIlimViasNineFortyEight"]), float(_n01["psIlimViasHalfFortyEight"])),
       V_MAX: (float(_n01["psIlimViasNineSixty"]), float(_n01["psIlimViasHalfSixty"]))}


def der_at(vb, k):
    """Derated 2 s limit at bus vb (k 0: duty 0.9, the lower; 1: duty 0.5), linear between 48 and 60 V."""
    return float(np.interp(vb, [V_NOM, V_MAX], [DER[V_NOM][k], DER[V_MAX][k]]))


mac("DerSixtyLo", DER[V_MAX][0], "%.0f", "derated 2 s limit at 60 V, duty 0.9 (block 01), A")
mac("DerSixtyHi", DER[V_MAX][1], "%.0f", "  duty 0.5, A")
mac("DerFortyEightLo", DER[V_NOM][0], "%.0f"); mac("DerFortyEightHi", DER[V_NOM][1], "%.0f")
mac("DerSixtyRmsLo", DER[V_MAX][0] * math.sqrt(2), "%.0f", "  the 60 V limit read as rms, as an amplitude, A")
mac("DerOverIon", DER[V_MAX][0] / ion_at(V_MAX), "%.1f", "lowest derated limit / Ion at 60 V")
# bus voltage above which the TVS threshold, not the 2 s limit, bounds the amplitude (lower derated limit)
vs_ = np.linspace(V_NOM, V_MAX, 1201)
v_cross = float(vs_[np.argmax([ion_at(v) < der_at(v, 0) for v in vs_])])
mac("Vcross", v_cross, "%.1f", "bus above which Ion < derated limit (duty 0.9), V")
v_cross_hi = float(vs_[np.argmax([ion_at(v) < der_at(v, 1) for v in vs_])])
mac("VcrossHi", v_cross_hi, "%.1f", "  same against the duty-0.5 limit, V")


# the 3.3 uF option: same count, its DC-bias curve (TDK Product Center data above)
def c_bank33(v, k=1.0):
    return (N_BANK + N_TDK_EXTRA) * float(np.interp(v, d33v, d33c)) * 1e-6 * k + N_100N * c_mur(v)


def c_lo33(v):
    return c_bank33(v, k_lo)


mac("IonSixtyThree", ion_at(V_MAX, c_lo33), "%.0f", "3.3 uF bank: Ion at 60 V, A")
mac("IonFiftyFourThree", ion_at(54.0, c_lo33), "%.0f", "3.3 uF bank: Ion at 54 V, A")
mac("CbankSixtyThree", c_bank33(V_MAX) * 1e6, "%.1f", "3.3 uF bank at 60 V, nominal, uF")
c_need = DER[V_MAX][0] / ion_at(V_MAX) * C60L
mac("CbankNeed", c_need * 1e6, "%.1f", "bank at 60 V (low corner) for Ion = lowest derated limit, uF")
mac("CbankNeedRatio", c_need / C60L, "%.2f")
v_cross3 = float(vs_[np.argmax([ion_at(v, c_lo33) < der_at(v, 0) for v in vs_])])
mac("VcrossThree", v_cross3, "%.1f", "3.3 uF bank: bus above which Ion < derated limit (duty 0.9), V")
mac("NbankParts", N_BANK + N_TDK_EXTRA, "%d")
mac("HeightThree", 1.9, "%.1f", "C3216X7S2A335K160AB max height, mm (T 1.6 +0.3/-0.1, TDK)")
print("  O10: derated 2 s limit at 60 V %.0f-%.0f A amplitude (rms reading %.0f A); Ion60 %.1f A (2.2 uF), %.1f A "
      "(3.3 uF); bank %.1f -> %.1f uF at 60 V, %.1f uF needed; TVS governs above %.1f V (2.2 uF), %.1f V (3.3 uF)"
      % (DER[V_MAX][0], DER[V_MAX][1], DER[V_MAX][0] * math.sqrt(2), ion_at(V_MAX), ion_at(V_MAX, c_lo33),
         C60 * 1e6, c_bank33(V_MAX) * 1e6, c_need * 1e6, v_cross, v_cross3))
# check of the docs/simulation.md hand-bound claim (about 1.0 V at 40 kHz, AK10-9 at 10.6 A)
mac("DocBoundCheck", MOTORS["AK10-9 V2 KV60"]["I_rated"] / (8 * N_BANK * 0.80e-6 * 40e3), "%.2f",
    "I/(8Cf), AK10-9 10.6 A, 19.2 uF, 40 kHz, V p-p")

head("3b. RESONANCE")
for nm, lpm in (("Lo", 0.5e-6), ("Hi", 1.3e-6)):
    for ln, length in (("Short", 0.3), ("Long", 2.0)):
        for cn, cc in (("FE", C48), ("SixtyLo", C60L)):
            L = lpm * length
            mac("Fz" + nm + ln + cn, 1 / (2 * math.pi * math.sqrt(L * cc)) / 1e3, "%.0f")
            mac("Zz" + nm + ln + cn, math.sqrt(L / cc) * 1e3, "%.0f")
mot_rows = []
for name, mp in MOTORS.items():
    f_mb = 1 / (2 * math.pi * math.sqrt(mp["L_LL"] * N_BANK * 0.80e-6))
    f_mb2 = 1 / (2 * math.pi * math.sqrt(mp["L_LL"] * C60L))
    mot_rows.append(r"%s & %.0f & %.2f & %.2f & %.0f \\" % (name, mp["L_LL"] * 1e6, f_mb / 1e3, f_mb2 / 1e3,
                                                            10 * f_mb2 / 1e3))
mac("MotModeRows", "\n".join(mot_rows))
polelines = [ln.strip() for ln in open(ST_POLES) if "worst mode" in ln]
qn = [float(re.findall(r"nominal: (.*)", ln)[0].split("Q ")[-1]) for ln in polelines]
qw = [float(re.findall(r"worst mode [\d.]+ kHz Q ([\d.]+)", ln)[0]) for ln in polelines]
fw = [float(re.findall(r"worst mode ([\d.]+) kHz", ln)[0]) for ln in polelines]
x1 = [i for i, ln in enumerate(polelines) if " x1 " in ln]
mac("StQnomMin", min(qn[i] for i in x1), "%.1f", "STUDY one board, nominal Q of the lead mode, min")
mac("StQnomMax", max(qn[i] for i in x1), "%.1f", "  max")
mac("StQworstMin", min(qw[i] for i in x1), "%.1f", "STUDY one board, least damped Q, min")
mac("StQworstMax", max(qw[i] for i in x1), "%.1f", "  max")
mac("StQchainMax", max(qw), "%.1f", "STUDY chained boards, least damped Q, max")
mac("StFworstMin", min(fw[i] for i in x1), "%.1f", "STUDY one board, worst mode, kHz min")
mac("StFworstMax", max(fw[i] for i in x1), "%.1f", "  max")

# =====================================================================================================================
# 4. TVS and hot plug
# =====================================================================================================================
head("4. TVS")
RD_TVS = (TVS_VC - TVS_VBR_MAX) / TVS_IPP
mac("TvsRd", RD_TVS, "%.3f", "dynamic resistance, max part, Ohm")
mac("TvsRdMin", (TVS_VC - TVS_VBR_MIN) / TVS_IPP, "%.3f", "  through VBR min, Ohm")


def s_t(tj):
    return 1 + TVS_ALPHA * (tj - 25)


def v_tvs(i, tj):
    return (TVS_VBR_MAX + RD_TVS * i) * s_t(tj)


T100_FULL = 25 + (V_PART / TVS_VC - 1) / TVS_ALPHA
T100_VBR = 25 + ((V_PART - RD_TVS * TVS_IPP) / TVS_VBR_MAX - 1) / TVS_ALPHA
mac("TvsMargin", (V_PART - TVS_VC) / V_PART * 100, "%.1f", "margin VC to 100 V at 25 C, %")
mac("TvsTcross", T100_FULL, "%.0f", "TJ where VC(IPP) reaches 100 V, whole curve scaled, C")
mac("TvsTcrossVbr", T100_VBR, "%.0f", "  VBR term only scaled, C")
mac("TvsScaleHundred", s_t(T_SHUT), "%.4f")
for tj in TJ_LIST:
    nm = {25.0: "TwentyFive", T_AMB: "Forty", 85.0: "EightyFive", T_SHUT: "Hundred"}[tj]
    mac("TvsVcT" + nm, v_tvs(TVS_IPP, tj), "%.1f", "VC at IPP, TJ %g C, V" % tj)
    mac("TvsVbrT" + nm, TVS_VBR_MAX * s_t(tj), "%.1f", "  VBR max, V")
    mac("TvsVbrMinT" + nm, TVS_VBR_MIN * s_t(tj), "%.1f", "  VBR min, V")
    mac("TvsIsafeT" + nm, (V_PART / s_t(tj) - TVS_VBR_MAX) / RD_TVS, "%.0f", "  current at which clamp = 100 V, A")
E_REF = TVS_VBR_MAX * TVS_IPP * 1e-3 / math.log(2) + RD_TVS * TVS_IPP ** 2 * 1e-3 / math.log(2) / 2
mac("TvsEref", E_REF, "%.1f", "energy of the 10/1000 us rating pulse, J")
mac("TvsTau", 1e3 / math.log(2), "%.0f", "10/1000 us decay time constant, us")
mac("TvsDerHundred", tvs_derate(T_SHUT) * 100, "%.0f", "Fig. 3 derating at 100 C, %")
for td, nm in ((0.001, "A"), (0.01, "B"), (0.1, "C"), (1.0, "D"), (10.0, "E")):
    mac("FigTwo" + nm, fig2_kw(td), "%.1f", "Fig. 2 peak pulse power at td %g ms, kW" % td)


def run_ode(src, tstop, dt, C_fn, tvs_fn, L, R, i_w0=0.0, L_w=None, i_l0=0.0, v0=0.0, rl=1e3, src_on=True):
    """States: lead current i, bus voltage v, winding current iw (into bus through the diodes while > 0).
    L di/dt = vs - R i - v ;  C(v) dv/dt = i + iw - itvs(v) - v/rl ;  L_w diw/dt = -v."""
    n = int(tstop / dt)
    i, v, iw = i_l0, v0, i_w0
    vmax = v
    itmax = 0.0
    e_tvs = 0.0
    dvdt_max = 0.0
    tv, vv = [], []
    dec = max(1, n // 4000)

    def f(t_, i_, v_, iw_):
        if src_on:
            di = (src(t_) - R * i_ - v_) / L
            il = i_
        else:
            di = il = 0.0
        iwp = iw_ if iw_ > 0 else 0.0
        dv = (il + iwp - tvs_fn(v_) - v_ / rl) / C_fn(v_)
        diw = (-v_ / L_w) if (L_w and iw_ > 0) else 0.0
        return di, dv, diw

    for k in range(n):
        t = k * dt
        k1 = f(t, i, v, iw)
        k2 = f(t + dt / 2, i + dt / 2 * k1[0], v + dt / 2 * k1[1], iw + dt / 2 * k1[2])
        k3 = f(t + dt / 2, i + dt / 2 * k2[0], v + dt / 2 * k2[1], iw + dt / 2 * k2[2])
        k4 = f(t + dt, i + dt * k3[0], v + dt * k3[1], iw + dt * k3[2])
        i += dt / 6 * (k1[0] + 2 * k2[0] + 2 * k3[0] + k4[0])
        v += dt / 6 * (k1[1] + 2 * k2[1] + 2 * k3[1] + k4[1])
        iw += dt / 6 * (k1[2] + 2 * k2[2] + 2 * k3[2] + k4[2])
        iw = max(iw, 0.0)
        it = tvs_fn(v)
        e_tvs += it * v * dt
        itmax = max(itmax, it)
        vmax = max(vmax, v)
        dvdt_max = max(dvdt_max, abs(k1[1]))
        if k % dec == 0:
            tv.append(t)
            vv.append(v)
    return dict(vmax=vmax, itmax=itmax, e=e_tvs, dvdt=dvdt_max, t=np.array(tv), v=np.array(vv), i_end=i)


def step(vf, tr):
    return lambda t: vf * min(1.0, t / tr)


# (a) reproduce the STUDY
st_tvs = lambda v: max(0.0, (v - ST_HP["bv"]) / ST_HP["rs"])
rep = run_ode(step(V_MAX, ST_HP["tr"]), 60e-6, 2e-9, lambda v: ST_HP["C"], st_tvs, ST_HP["L"], ST_HP["R"])
rep_none = run_ode(step(V_MAX, ST_HP["tr"]), 60e-6, 2e-9, lambda v: ST_HP["C"], lambda v: 0.0, ST_HP["L"],
                   ST_HP["R"])
mac("RepVmax", rep["vmax"], "%.1f", "this note's ODE, STUDY parameters, 2 m, 5.0SMDJ60A model: V")
mac("RepImax", rep["itmax"], "%.1f", "  TVS peak, A")
mac("RepNone", rep_none["vmax"], "%.1f", "  no TVS: V")
zeta = ST_HP["R"] / 2 / math.sqrt(ST_HP["L"] / ST_HP["C"])
mac("RepClosed", V_MAX * (1 + math.exp(-math.pi * zeta / math.sqrt(1 - zeta ** 2))), "%.1f",
    "  closed form, no TVS, V")
mac("RepZeta", zeta, "%.3f")
mac("RepZo", math.sqrt(ST_HP["L"] / ST_HP["C"]) * 1e3, "%.0f")

# (b) design cases: nonlinear bank C(V), datasheet-maximum TVS, temperature
hp_rows, hp = [], {}
for ln, length in (("Half", 0.5), ("Two", 2.0)):
    for tj in TJ_LIST:
        for kc, kn in ((k_lo, "lo"), (1.0, "nom")):
            r = run_ode(step(V_MAX, 10e-9), 80e-6, 5e-9, c_fast(kc),
                        lambda v, tj=tj: max(0.0, (v / s_t(tj) - TVS_VBR_MAX) / RD_TVS),
                        L_LEAD_PER_M * length, R_LEAD)
            hp[(ln, tj, kn)] = r
    for tj in TJ_LIST:
        r = hp[(ln, tj, "lo")]
        rn = hp[(ln, tj, "nom")]
        hp_rows.append(r"%.1f m & %.0f & %.1f & %.1f & %.1f & %.2f & %.0f \\"
                       % (length, tj, rn["vmax"], r["vmax"], r["itmax"], r["e"] * 1e3, r["dvdt"] / 1e6))
mac("HpRows", "\n".join(hp_rows))
HPW = max(r["vmax"] for r in hp.values())
mac("HpWorst", HPW, "%.1f", "hot plug, worst over cases, V")
mac("HpWorstTwentyFive", max(hp[("Two", 25.0, "lo")]["vmax"], hp[("Two", 25.0, "nom")]["vmax"]), "%.1f")
mac("HpWorstHundred", max(hp[("Two", T_SHUT, "lo")]["vmax"], hp[("Two", T_SHUT, "nom")]["vmax"]), "%.1f")
mac("HpWorstForty", max(hp[("Two", T_AMB, "lo")]["vmax"], hp[("Two", T_AMB, "nom")]["vmax"]), "%.1f")
mac("HpEmax", max(r["e"] for r in hp.values()) * 1e3, "%.1f", "TVS energy per hot plug, max, mJ")
mac("HpImax", max(r["itmax"] for r in hp.values()), "%.0f", "TVS peak current, max, A")
mac("HpDvdt", max(r["dvdt"] for r in hp.values()) / 1e6, "%.0f", "bus dV/dt, max, V/us")
mac("HpEratio", E_REF / (max(r["e"] for r in hp.values())), "%.0f", "TVS rating energy / event energy")
# temperature at which the 2 m hot plug reaches 100 V (low C corner)
def hp_peak(tj):
    return run_ode(step(V_MAX, 10e-9), 50e-6, 5e-9, c_fast(k_lo),
                   lambda v: max(0.0, (v / s_t(tj) - TVS_VBR_MAX) / RD_TVS), 2e-6, R_LEAD)["vmax"]


lo_t, hi_t = 25.0, 150.0
if hp_peak(lo_t) >= V_PART:
    tcross = lo_t
elif hp_peak(hi_t) < V_PART:
    tcross = None
else:
    while hi_t - lo_t > 0.5:
        mid = (lo_t + hi_t) / 2
        lo_t, hi_t = (lo_t, mid) if hp_peak(mid) >= V_PART else (mid, hi_t)
    tcross = hi_t
mac("HpTcross", tcross if tcross else 999, "%.0f", "TJ at which the 2 m hot plug reaches 100 V, C")
lim_rows = []
for nm, lim in LIM:
    lim_rows.append(r"%s & %.0f & %.1f & %.1f & %s \\" % (
        nm, lim, hp[("Two", 25.0, "lo")]["vmax"], max(hp[("Two", T_SHUT, "lo")]["vmax"], hp[("Two", T_SHUT, "nom")]["vmax"]),
        r"\ok" if HPW <= lim else (r"\bad" if hp[("Two", 25.0, "lo")]["vmax"] > lim else r"\bad\ hot")))
mac("LimRows", "\n".join(lim_rows))

# (c) pre-charge requirement: linear ramp through 2 m of lead
pc_rows = []
TR_MIN = None
for tr in (1e-6, 3e-6, 10e-6, 30e-6, 60e-6, 100e-6, 200e-6, 300e-6, 1e-3):
    r = run_ode(step(V_MAX, tr), tr + 80e-6, 10e-9, c_fast(k_lo),
                lambda v: max(0.0, (v / s_t(T_SHUT) - TVS_VBR_MAX) / RD_TVS), 2e-6, R_LEAD)
    ok = r["vmax"] <= V_PRE_LIM and r["dvdt"] / 1e6 <= DRV_SLEW
    if ok and TR_MIN is None:
        TR_MIN = tr
    pc_rows.append(r"%.0f & %.2f & %.1f & %.2f & %s \\" % (tr * 1e6, V_MAX / tr / 1e6, r["vmax"], r["dvdt"] / 1e6,
                                                          r"\ok" if ok else r"\bad"))
mac("PcRows", "\n".join(pc_rows))
# series pre-charge resistor in the lead (step source, 2 m)
pr_rows = []
R_PC_MIN = None
for rpc in (0.25, 0.5, 1.0, 2.0, 5.0):
    r = run_ode(step(V_MAX, 10e-9), 200e-6 + 6 * rpc * c_bank(0.0) , 10e-9, c_fast(k_lo),
                lambda v: max(0.0, (v / s_t(T_SHUT) - TVS_VBR_MAX) / RD_TVS), 2e-6, R_LEAD + rpc)
    ok = r["vmax"] <= V_PRE_LIM and r["dvdt"] / 1e6 <= DRV_SLEW
    if ok and R_PC_MIN is None:
        R_PC_MIN = rpc
    pr_rows.append(r"%.2f & %.1f & %.2f & %s \\" % (rpc, r["vmax"], r["dvdt"] / 1e6, r"\ok" if ok else r"\bad"))
mac("PrRows", "\n".join(pr_rows))
mac("PrMin", R_PC_MIN, "%.1f", "smallest series pre-charge resistor meeting both, Ohm")
mac("PrPower", V_MAX ** 2 / R_PC_MIN, "%.0f", "  its peak power at the instant of connection, W")
mac("PrEnergy", energy(0, V_MAX, k_hi) * 1e3, "%.0f", "  energy it dissipates = bank energy, high corner, mJ")

# energy-method hand check of the hot plug (lossless, no TVS): at v = 60 V the lead holds W_L = V Q(60) - E(60);
# above 60 V the bank absorbs it: int_60^Vpk (v - 60) C(v) dv = W_L
for kc, nm in ((1.0, "Nom"), (k_lo, "Lo")):
    q60, e60 = charge(0, V_MAX, kc), energy(0, V_MAX, kc)
    wl = V_MAX * q60 - e60
    vgrid = np.linspace(V_MAX, V_PART, 2001)
    e_abs = float(TRAP([(x - V_MAX) * c_bank(x, kc) for x in vgrid], vgrid))
    mac("Qsixty" + nm, q60 * 1e3, "%.2f", "bank charge 0 -> 60 V (%s), mC" % nm)
    mac("Esixty" + nm, e60 * 1e3, "%.1f", "bank energy 0 -> 60 V, mJ")
    mac("Wl" + nm, wl * 1e3, "%.1f", "lead energy at the 60 V crossing, lossless, mJ")
    mac("Eabs" + nm, e_abs * 1e3, "%.1f", "energy the bank absorbs from the lead between 60 and 100 V, mJ")
    mac("Wratio" + nm, wl / e_abs, "%.1f", "  ratio lead energy / that")
# sensitivity to the loop resistance (battery 25-80 mOhm + lead 2 x 20.9 mOhm + contacts, STUDY input table)
rs_rows = []
for rl_ in (R_LEAD, 0.100, 0.160):
    rr = [run_ode(step(V_MAX, 10e-9), 80e-6, 5e-9, c_fast(1.0),
                  lambda v, tj=tj: max(0.0, (v / s_t(tj) - TVS_VBR_MAX) / RD_TVS), 2e-6, rl_)
          for tj in (25.0, T_SHUT)]
    rs_rows.append(r"%.0f & %.1f & %.1f & %.0f \\" % (rl_ * 1e3, rr[0]["vmax"], rr[1]["vmax"], rr[1]["itmax"]))
    if rl_ == 0.160:
        mac("HpRhiHundred", rr[1]["vmax"], "%.1f", "hot plug, 160 mOhm loop, 100 C, V")
mac("RsRows", "\n".join(rs_rows))
mac("WlLinCheck", 0.5 * ST_HP["C"] * V_MAX ** 2 * 1e3, "%.0f")
mac("WlLin", 0.5 * ST_HP["C"] * V_MAX ** 2 * 1e3, "%.0f", "same for the STUDY's linear 20 uF, mJ")
mac("ChargeEquiv", charge(0, V_MAX) / V_MAX * 1e6, "%.1f", "charge-equivalent capacitance 0-60 V, uF")
# highest bus that can be hot-plugged without pre-charge: peak <= 100 V, 2 m, low C, TVS at 100 C
def hp_peak_v(vs):
    return run_ode(step(vs, 10e-9), 60e-6, 5e-9, c_fast(k_lo),
                   lambda v: max(0.0, (v / s_t(T_SHUT) - TVS_VBR_MAX) / RD_TVS), 2e-6, R_LEAD)["vmax"]


lo_v, hi_v = 12.0, V_MAX
while hi_v - lo_v > 0.25:
    mid = (lo_v + hi_v) / 2
    lo_v, hi_v = (mid, hi_v) if hp_peak_v(mid) <= V_PART else (lo_v, mid)
mac("HpVsafe", lo_v, "%.0f", "highest bus that hot-plugs under 100 V (2 m, low C, 100 C), V")
# hot plug onto 48 V
for tj, nm in ((25.0, "TwentyFive"), (T_SHUT, "Hundred")):
    r = run_ode(step(V_NOM, 10e-9), 80e-6, 5e-9, c_fast(k_lo),
                lambda v, tj=tj: max(0.0, (v / s_t(tj) - TVS_VBR_MAX) / RD_TVS), 2e-6, R_LEAD)
    mac("HpFE" + nm, r["vmax"], "%.1f", "hot plug onto 48 V, 2 m, TJ %g C: V" % tj)
    mac("HpFEI" + nm, r["itmax"], "%.0f", "  TVS peak, A")
mac("PcTrMin", TR_MIN * 1e6, "%.0f", "shortest linear ramp meeting both, us")
mac("PcSlope", V_MAX / TR_MIN / 1e6, "%.1f", "  its slope, V/us")
mac("PreLim", V_PRE_LIM, "%.0f")
mac("DrvSlew", DRV_SLEW, "%.0f")
mac("PcRmin", V_MAX / (DRV_SLEW * 1e6 * c_bank(0.0, k_lo)), "%.1f",
    "pre-charge resistor for 2 V/us into one board's bank at 0 V, Ohm")

# =====================================================================================================================
# 5. Regenerated energy
# =====================================================================================================================
head("5. REGEN")
E_HEAD_ON = energy(V_MAX, TVS_VBR_MIN, k_lo)
E_HEAD_100 = energy(V_MAX, V_PART, k_lo)
Q_HEAD_ON = charge(V_MAX, TVS_VBR_MIN, k_lo)
Q_HEAD_TRIP = charge(V_MAX, 63.0, k_lo)
mac("EheadOn", E_HEAD_ON * 1e3, "%.2f", "bank energy 60 -> 66.7 V, low corner, mJ")
mac("EheadHundred", E_HEAD_100 * 1e3, "%.1f", "bank energy 60 -> 100 V, low corner, mJ")
mac("QheadOn", Q_HEAD_ON * 1e6, "%.0f", "bank charge 60 -> 66.7 V, uC")
mac("Cavg", Q_HEAD_ON / (TVS_VBR_MIN - V_MAX) * 1e6, "%.1f", "  average C over that step, uF")
w_rows = []
for name, mp in MOTORS.items():
    lph = mp["L_LL"] / 2
    cells = [name, "%.0f" % (lph * 1e6)]
    for key, i_rms, i_amp in OPS:
        e = 0.75 * lph * i_amp ** 2
        v2 = math.sqrt(V_MAX ** 2 + 2 * e / C60L)
        cells.append("%.2f / %.0f" % (e, v2))
    cells.append("%.2f" % (1.5 * lph * OPS[2][2] ** 2))
    w_rows.append(" & ".join(cells) + r" \\")
mac("WindRows", "\n".join(w_rows))
mp0 = MOTORS["AK70-10 KV100"]
mac("WexE", 0.75 * mp0["L_LL"] / 2 * OPS[2][2] ** 2, "%.2f")
mac("WexV", math.sqrt(V_MAX ** 2 + 2 * 0.75 * mp0["L_LL"] / 2 * OPS[2][2] ** 2 / C60L), "%.0f")
mac("WexLph", mp0["L_LL"] / 2 * 1e6, "%.1f")
mac("WexReq", 1.5 * mp0["L_LL"] / 2 * OPS[2][2] ** 2, "%.2f")

# Hi-Z (all six FETs off) at current I: the winding current returns through the body diodes into the bus.
hz_rows, hz = [], {}
for key, i_rms, i_amp in OPS:
    for name in ("AK70-10 KV100", "AK60-6 V3 KV80"):
        lw = 0.75 * MOTORS[name]["L_LL"]          # a + (b || c) = 1.5 L_ph
        for sup in ("open", "batt"):
            res = {}
            for tj in (25.0, T_SHUT):
                tvsf = lambda v, tj=tj: max(0.0, (v / s_t(tj) - TVS_VBR_MAX) / RD_TVS)
                tstop = min(3e-3, 1.6 * lw * i_amp / 70.0 + 50e-6)
                r = run_ode(lambda t: V_MAX, tstop, 20e-9, c_fast(k_lo), tvsf,
                            2e-6, R_LEAD, i_w0=i_amp, L_w=lw, i_l0=I_IN, v0=V_MAX, src_on=(sup == "batt"))
                res[tj] = r
            hz[(key, name, sup)] = res
            r25, r100 = res[25.0], res[T_SHUT]
            td = 0.75 * MOTORS[name]["L_LL"] * i_amp / v_tvs(i_amp, T_SHUT) / 2 * 1e3   # ms to half current
            pk = r100["vmax"] * r100["itmax"] / 1e3
            allow = fig2_kw(max(td, 1e-3)) * tvs_derate(T_SHUT)
            hz_rows.append(r"%s & %s & %s & %.0f & %.0f & %.0f & %.2f & %.0f / %.0f & %s \\" % (
                OPNAME[key].split(", ")[1], name.split(" ")[0], "open" if sup == "open" else "battery, 2 m",
                r25["vmax"], r100["vmax"], r100["itmax"], r100["e"], pk, allow,
                r"\ok" if (r100["vmax"] <= V_PART and pk <= allow) else r"\bad"))
mac("HzRows", "\n".join(hz_rows))
# largest current at which Hi-Z is safe, battery through 2 m, 100 C, AK60-6 (largest L)
def hz_peak(ia):
    lw = 0.75 * MOTORS["AK60-6 V3 KV80"]["L_LL"]
    return run_ode(lambda t: V_MAX, 150e-6, 10e-9, c_fast(k_lo),
                   lambda v: max(0.0, (v / s_t(T_SHUT) - TVS_VBR_MAX) / RD_TVS), 2e-6, R_LEAD, i_w0=ia, L_w=lw,
                   i_l0=I_IN, v0=V_MAX)["vmax"]


lo_i, hi_i = 0.0, 150.0
while hi_i - lo_i > 0.5:
    mid = (lo_i + hi_i) / 2
    lo_i, hi_i = (mid, hi_i) if hz_peak(mid) <= V_PART else (lo_i, mid)
isafe = lo_i
mac("HzIsafeBatt", isafe, "%.1f", "largest Hi-Z current, battery 2 m, 100 C, V <= 100 V, A")
mac("HzIsafeOpen", (V_PART / s_t(T_SHUT) - TVS_VBR_MAX) / RD_TVS, "%.0f",
    "largest Hi-Z current, open supply, 100 C (clamp = 100 V), A")

# braking into a supply that cannot sink. The firmware cannot start counting before the bus reaches 63 V, and its
# filtered reading lags a ramp by tau; it acts LAT_PERIODS later. Caught if t(66.7 V) - t(63 V) > tau + n T.
TAU_DIV = (R1 * R2 / (R1 + R2)) * C4
LAT = TAU_DIV + LAT_PERIODS / F_PWM
LAT_TYP = TAU_DIV + LAT_PERIODS_TYP / F_PWM
reg_rows = []
for ireg in (0.25, 0.5, 1.0, 5.0, 20.0):
    t_trip = Q_HEAD_TRIP / ireg
    t_on = Q_HEAD_ON / ireg
    vs = v_tvs(ireg, T_SHUT)
    p = vs * ireg
    # time the TVS survives at that power: Fig. 2 rectangular-equivalent, derated at 100 C
    tds = np.logspace(-3, 1, 400)
    ok = [td for td in tds if fig2_kw(td) * tvs_derate(T_SHUT) * 1e3 >= p]
    t_surv = max(ok) if ok else 0.0
    caught = (t_on - t_trip) > LAT
    reg_rows.append(r"%.2g & %.0f & %.0f & %.0f & %s & %.1f & %.0f & %s \\" % (
        ireg, t_trip * 1e6, t_on * 1e6, (t_on - t_trip) * 1e6, "yes" if caught else "no", vs, p,
        ("$>$10 ms" if t_surv >= 9.99 else "%.1f ms" % t_surv) if p > TVS_PD else "steady"))
mac("RegRows", "\n".join(reg_rows))
mac("QtripOn", (Q_HEAD_ON - Q_HEAD_TRIP) * 1e6, "%.1f", "bank charge 63 -> 66.7 V, low corner, uC")
mac("Lat", LAT * 1e6, "%.1f", "firmware OV latency tau + 4 T, us")
mac("LatTyp", LAT_TYP * 1e6, "%.1f", "  tau + 3 T (no sensor slot), us")
mac("LatPeriodsTyp", LAT_PERIODS_TYP, "%d")
mac("IcatchMax", (Q_HEAD_ON - Q_HEAD_TRIP) / LAT, "%.2f",
    "largest braking current the firmware catches before 66.7 V (tau + 4 T), A")
mac("IcatchTyp", (Q_HEAD_ON - Q_HEAD_TRIP) / LAT_TYP, "%.2f", "  with tau + 3 T, A")
mac("RegOnFive", Q_HEAD_ON / 5.0 * 1e6, "%.0f", "5 A braking: time from 60 V to TVS breakdown, us")
# winding energy against the bank headroom
ratios = [0.75 * mp["L_LL"] / 2 * ia ** 2 / E_HEAD_ON for mp in MOTORS.values() for _, _, ia in OPS]
mac("EwRatioMin", min(ratios), "%.0f", "winding energy / bank headroom to VBR min, min")
mac("EwRatioMax", max(ratios), "%.0f", "  max")
# zero-vector (all low sides on) short-circuit current at 48 V no-load speed: psi / L_ph,
# psi = back-EMF phase amplitude / omega_e, back-EMF at no-load taken as the SVPWM phase limit V/sqrt3
isc = []
for name, mp in MOTORS.items():
    fe_ = RD["motors"][name]["f_elec_max_hz"]
    psi = (V_NOM / SQ3) / (2 * math.pi * fe_)
    isc.append(psi / (mp["L_LL"] / 2))
mac("IscMin", min(isc), "%.0f", "zero-vector short-circuit current, example motors, min, A")
mac("IscMax", max(isc), "%.0f", "  max, A")
mac("TrestA", RD["t_rest_if_amp"], "%.0f")
mac("TrestR", RD["t_rest_if_rms"], "%.0f")
mac("TvsPdI", TVS_PD / TVS_VBR_MAX, "%.2f", "steady regen current the TVS can carry at 6.5 W, A")

# =====================================================================================================================
# 6. VBUS sense divider
# =====================================================================================================================
head("6. VBUS SENSE")


def kdiv(r1, r2):
    return r2 / (r1 + r2)


def kdiv_max(r1, r2):
    d = TOL_R + TCR_R * DT_R
    return kdiv(r1 * (1 - d), r2 * (1 + d))


def kdiv_min(r1, r2):
    d = TOL_R + TCR_R * DT_R
    return kdiv(r1 * (1 + d), r2 * (1 - d))


V_DESIGN = v_tvs(TVS_IPP, T_SHUT)
R2_NEW = R2            # 3.65 k: this note's value of 11 Dec 2026, now fitted (design.py L92)
d_tot = TOL_R + TCR_R * DT_R
r2_max_allowed = PIN_ABS * R1 * (1 - d_tot) / (V_DESIGN - PIN_ABS) / (1 + d_tot)
mac("VDesign", V_DESIGN, "%.1f", "design maximum bus: VC at IPP, TJ 100 C, V")
mac("RtwoMaxAllowed", r2_max_allowed / 1e3, "%.2f", "largest R2 nominal for 4.0 V at that bus, k")
for nm, r2 in (("Old", R2_OLD), ("New", R2_NEW), ("Rev", 4.3e3)):
    k = kdiv(R1, r2)
    mac("Kdiv" + nm, 1 / k, "%.2f", "R2 %.2fk: division ratio" % (r2 / 1e3))
    mac("Vfs" + nm, VREF / k, "%.1f", "  bus at 3.3 V (full scale), V")
    mac("Vabs" + nm, PIN_ABS / k, "%.1f", "  bus at 4.0 V, nominal, V")
    mac("VabsW" + nm, PIN_ABS / kdiv_max(R1, r2), "%.1f", "  bus at 4.0 V, worst tolerance + TCR, V")
    mac("PinVc" + nm, TVS_VC * k, "%.2f", "  pin at 96.8 V, V")
    mac("PinHot" + nm, V_DESIGN * kdiv_max(R1, r2), "%.2f", "  pin at design max, worst, V")
    mac("Lsb" + nm, VREF / 2 ** ADC_BITS / k * 1e3, "%.1f", "  ADC LSB in bus mV")
    rth_ = R1 * r2 / (R1 + r2)
    mac("Rth" + nm, rth_ / 1e3, "%.2f", "  source resistance, k")
    mac("Fc" + nm, 1 / (2 * math.pi * rth_ * C4) / 1e3, "%.2f", "  filter corner, kHz")
    mac("Tau" + nm, rth_ * C4 * 1e6, "%.1f", "  time constant, us")
    e_ratio = (kdiv_max(R1, r2) / k - 1)
    mac("Err" + nm, e_ratio * 100, "%.2f", "  worst ratio error (1 % + TCR over 60 K), %")
    mac("ErrTol" + nm, (kdiv(R1 * (1 - TOL_R), r2 * (1 + TOL_R)) / k - 1) * 100, "%.2f")
    mac("ErrSixty" + nm, e_ratio * V_MAX, "%.2f", "  at 60 V, V")
    # charge sharing with the ADC sample capacitor
    kick = VREF * C_ADC / (C4 + C_ADC)
    mac("Kick" + nm, kick * 1e3, "%.2f", "  charge-sharing kick, worst, mV at pin")
    mac("KickLsb" + nm, kick / (VREF / 2 ** ADC_BITS), "%.1f", "  in LSB")
    rep_err = C_ADC * F_PWM * rth_ * VREF
    mac("RepErr" + nm, rep_err * 1e3, "%.2f", "  repeated-sampling error at 50 kHz, worst, mV")
    mac("RepErrBus" + nm, rep_err / k, "%.2f", "  in bus volts")
    mac("Lag" + nm, (rth_ * C4 + LAT_PERIODS / F_PWM) * 1e6, "%.0f", "  detection latency tau + 4 T, us")
E_NEW = kdiv_max(R1, R2_NEW) / kdiv(R1, R2_NEW) - 1
mac("OvLo", V_MAX * (1 + E_NEW), "%.1f", "OV trip, lowest setting that never trips at 60 V, V")
mac("OvHi", TVS_VBR_MIN * (1 - E_NEW), "%.1f", "OV trip, highest setting that trips before 66.7 V, V")
e_cal = TCR_R * DT_R * 2 * R1 / (R1 + R2_NEW)
mac("ErrCal", e_cal * 100, "%.2f", "ratio error after a 25 C calibration, %")
mac("OvLoCal", V_MAX * (1 + e_cal), "%.1f")
mac("OvHiCal", TVS_VBR_MIN * (1 - e_cal), "%.1f")
mac("Rone", R1 / 1e3, "%.0f")
mac("Rtwo", R2_OLD / 1e3, "%.1f")
mac("RtwoNew", R2_NEW / 1e3, "%.2f")
mac("Cfour", C4 * 1e9, "%.0f")
mac("DtR", DT_R, "%.0f")
# R1 voltage and power
v_r1 = V_MAX * R1 / (R1 + R2_NEW)
mac("VroneSixty", v_r1, "%.1f", "R1 voltage at 60 V, V")
mac("VroneClamp", V_DESIGN * R1 / (R1 + R2_NEW), "%.1f", "R1 voltage at design max, V")
mac("PdivSixty", V_MAX ** 2 / (R1 + R2_NEW) * 1e3, "%.2f", "divider power V^2/(R1 + R2) at 60 V, mW")
mac("ProneSixty", v_r1 ** 2 / R1 * 1e3, "%.2f", "R1 power V_R1^2/R1 at 60 V, mW")
mac("CrcwUmax", CRCW0603_UMAX, "%.0f")
mac("CrcwOvl", CRCW_OVL * CRCW0603_UMAX, "%.0f")
mac("CrcwPseventy", CRCW0603_P70 * 1e3, "%.0f")
# firmware: bulk capacitance a supply that cannot sink must provide, per A of regen, with ASC after detection
c_per_a = LAT / (TVS_VBR_MIN - 63.0)
mac("CperA", c_per_a * 1e6, "%.1f", "external C per A of regen so ASC lands before 66.7 V, uF/A (tau + 4 T)")
mac("CtwentyA", 20 * c_per_a * 1e6, "%.0f", "  for 20 A, uF")
mac("CtwentyATyp", 20 * LAT_TYP / (TVS_VBR_MIN - 63.0) * 1e6, "%.0f", "  for 20 A with tau + 3 T, uF")
mac("StudyCapShort", (1 - 470e-6 / (20 * c_per_a)) * 100, "%.0f", "STUDY 470 uF for 20 A: short of C_ext by, %")
mac("SlopeMax", (TVS_VBR_MIN - 63.0) / LAT / 1e6, "%.3f", "bus slope the firmware can catch, V/us")

# =====================================================================================================================
# 6b. Ripple-cap table for the firmware (O10)
# =====================================================================================================================
head("6b. RIPPLE CAP TABLE")
# DECISION (owner, 13 Dec 2026): the firmware follows this table, built on the complete worst case (least damping,
# low-corner bank, consistent 1/C scaling, uncalibrated VBUS error). The board is derated at 60 V accordingly. The
# earlier scaling (onset 53.39 V, review P2) is kept only for comparison.
# The cap holds at every bus voltage. The firmware compares a VBUS reading; the true bus can be up to
# V_read / (1 - E_NEW) (uncalibrated ratio error, section 6). Between table points the firmware interpolates linearly;
# the curve bends upward, so a chord between two points on it lies above it. Each point is lowered in 0.5 A steps until
# every chord is at or under the curve (checked on a 200-step grid per segment).


def cap_true(vr):
    return ion_at(vr / (1 - E_NEW))


V_ZERO_R = TVS_VBR_MIN * (1 - E_NEW)          # reading at which the true bus may already be at VBR min
TAB_V = [V_NOM] + [float(v) for v in range(50, int(V_ZERO_R) + 1)] + [math.floor(V_ZERO_R * 10) / 10]
tab_a = [math.floor(cap_true(v) * 2) / 2 for v in TAB_V[:-1]] + [0.0]
for _ in range(500):
    worst_ex = 0.0
    for i in range(len(TAB_V) - 1):
        vv = np.linspace(TAB_V[i], TAB_V[i + 1], 201)
        ex = float(np.max(np.interp(vv, TAB_V[i:i + 2], tab_a[i:i + 2]) - np.array([cap_true(x) for x in vv])))
        if ex > 1e-9:
            d = math.ceil(ex * 2) / 2
            tab_a[i] = max(0.0, tab_a[i] - d)
            tab_a[i + 1] = max(0.0, tab_a[i + 1] - d)
            worst_ex = max(worst_ex, ex)
    if worst_ex == 0.0:
        break
vfine = np.linspace(TAB_V[0], TAB_V[-1], 20001)
tab_margin = float(np.min(np.array([cap_true(x) for x in vfine]) - np.interp(vfine, TAB_V, tab_a)))
assert tab_margin >= 0, tab_margin


def fw_now(v):
    """The firmware's present cap, firmware/src/control/protection.c ripple_cap_a() @ c8ca438 (read only)."""
    if v <= 55.0:
        return None
    a = 81 + (v - 48) * (48 - 81) / 6 if v <= 54 else 48 + (v - 54) * (22 - 48) / 6
    return max(a, 0.0)


cap_rows = []
for v, a in zip(TAB_V, tab_a):
    fw = fw_now(v)
    fw_s = "none (%.0f A clamp)" % I_CLAMP_FW if fw is None else "%.1f" % fw
    over = min(I_CLAMP_FW, fw if fw is not None else I_CLAMP_FW) > cap_true(v)
    cap_rows.append(r"%.1f & %.1f & %.1f & %.1f & %s%s \\" % (v, v / (1 - E_NEW), cap_true(v), a, fw_s,
                                                                r" \bad" if over else ""))
    print("  reading %5.1f V (true <= %5.1f V): curve %6.2f A, table %5.1f A, firmware now %s"
          % (v, v / (1 - E_NEW), cap_true(v), a, fw_s))
mac("CapRows", "\n".join(cap_rows))
mac("CapMargin", tab_margin, "%.2f", "smallest curve - table over the whole range, A")
mac("VzeroRead", V_ZERO_R, "%.1f", "reading at which the cap reaches 0 A, V")
mac("EdivPct", E_NEW * 100, "%.2f", "uncalibrated divider ratio error used, %")
v51_read = float(vfine[np.argmax(np.interp(vfine, TAB_V, tab_a) < I_CLAMP_FW)])
mac("VfiftyOneRead", v51_read, "%.2f", "reading above which the table is below the 51 A clamp, V")
mac("CapSixty", float(np.interp(V_MAX, TAB_V, tab_a)), "%.1f", "table value at a 60 V reading, A")
fw_excess = max(min(I_CLAMP_FW, fw_now(v) if fw_now(v) is not None else I_CLAMP_FW) - cap_true(v)
                for v in np.linspace(V_NOM, V_MAX, 1201))
mac("FwExcess", fw_excess, "%.1f", "present firmware cap above the curve, worst point 48-60 V, A")

# =====================================================================================================================
# 7. Small parts on VBUS: rating and stress
# =====================================================================================================================
head("7. SMALL PARTS")
mac("VproofTdk", TDK_VPROOF * 100, "%.0f", "TDK voltage proof, V for 1 s")
mac("Delta", (TOL_R + TCR_R * DT_R) * 100, "%.1f", "resistor tolerance + TCR, %")
# BOARD (hardware/better-md80.kicad_pcb @ c8ca438): pad centre to pad centre, mm. Each capacitor's pad 1 (VBUS) to
# U1 pad 2 (VIN), and C2's pad 2 (GND) to U1 pad 1 (RTN).
U1_VIN, U1_RTN = (140.385, 80.80), (141.655, 80.80)
for ref, nm, xy in (("C2", "Two", (140.245, 78.90)), ("C5", "Five", (140.275, 76.90)),
                    ("C6", "Six", (130.625, 98.60)), ("C42", "FortyTwo", (130.625, 100.40))):
    mac("DistC" + nm, math.hypot(xy[0] - U1_VIN[0], xy[1] - U1_VIN[1]), "%.1f", "%s pad 1 to U1 pad 2 (VIN), mm" % ref)
mac("DistCTwoRtn", math.hypot(141.795 - U1_RTN[0], 78.90 - U1_RTN[1]), "%.1f", "C2 pad 2 to U1 pad 1 (RTN), mm")
mac("WorkRatio", V_MAX / 100 * 100, "%.0f", "60 V working / 100 V rated, %")
mac("HotRatio", HPW / 100 * 100, "%.0f", "worst hot-plug / rated, %")

# misc macros used in the text
for nm, val, fmt in (("Vmax", V_MAX, "%.0f"), ("Vnom", V_NOM, "%.0f"), ("Vmin", V_MIN, "%.0f"),
                     ("Iin", I_IN, "%.0f"), ("Fpwm", F_PWM / 1e3, "%.0f"), ("Nbank", N_BANK, "%d"),
                     ("TvsVbrMin", TVS_VBR_MIN, "%.1f"), ("TvsVbrMax", TVS_VBR_MAX, "%.1f"), ("TvsVc", TVS_VC, "%.1f"),
                     ("TvsIpp", TVS_IPP, "%.1f"), ("TvsAlpha", TVS_ALPHA * 100, "%.3f"), ("TvsPd", TVS_PD, "%.1f"),
                     ("TvsIr", TVS_IR * 1e6, "%.0f"), ("TvsVr", TVS_VR, "%.0f"), ("TvsPppm", TVS_PPPM / 1e3, "%.0f"),
                     ("RiseLim", RISE_LIM, "%.0f"), ("Tshut", T_SHUT, "%.0f"), ("Tamb", T_AMB, "%.0f"),
                     ("LatPeriods", LAT_PERIODS, "%d"), ("Cadc", C_ADC * 1e12, "%.0f"), ("PinAbs", PIN_ABS, "%.1f"),
                     ("Vref", VREF, "%.1f"), ("Rlead", R_LEAD * 1e3, "%.0f"),
                     ("StHpTwo", ST_SURGE["hp2_smdj"], "%.1f"), ("StHpTwoI", ST_SURGE["hp2_smdj_I"], "%.1f"),
                     ("StHpNone", ST_SURGE["hp2_none"], "%.1f"), ("StHpSmbj", ST_SURGE["hp2_smbj"], "%.1f"),
                     ("StRgFive", ST_SURGE["rg5"], "%.1f"), ("StRgTwenty", ST_SURGE["rg20"], "%.1f"),
                     ("StRgTwentyExt", ST_SURGE["rg20_ext"], "%.1f"), ("StRgTwentySmdj", ST_SURGE["rg20_smdj"], "%.1f"),
                     ("Tcold", T_COLD, "%.0f"), ("Mstarpct", M_STAR, "%.2f")):
    mac(nm, val, fmt)

# =====================================================================================================================
# Figures
# =====================================================================================================================
plt.rcParams.update({"font.size": 9})
# DC bias
fig, ax = plt.subplots(figsize=(6.4, 3.2))
vv = np.linspace(0, 100, 401)
ax.plot(dv, dc * 1e6, "o", ms=4, color="C0", label="TDK data, C3216X7S2A225K160AB")
ax.plot(vv, [c_tdk(x) * 1e6 for x in vv], "-", color="C0", lw=1)
ax.plot(vv, [c_tdk(x) * 1e6 * k_lo for x in vv], "--", color="C0", lw=0.8, label="low corner (-10 %%, %d C)" % T_COLD)
ax.plot(vv, [c_mur(x) * 1e6 * 10 for x in vv], "-", color="C1", lw=1, label="Murata 100 nF x 10 (SimSurfing)")
for x in (V_NOM, V_MAX):
    ax.axvline(x, color="0.6", lw=0.6)
    ax.annotate("%.2f uF" % (c_tdk(x) * 1e6), (x, c_tdk(x) * 1e6), textcoords="offset points", xytext=(4, 6))
ax.set_xlabel("DC bias (V)")
ax.set_ylabel("capacitance per part (uF)")
ax.set_xlim(0, 100)
ax.set_ylim(0, 2.6)
ax.grid(alpha=0.3)
ax.legend(fontsize=7)
fig.tight_layout()
fig.savefig(os.path.join(FIG, "03_dcbias.png"), dpi=170)
plt.close(fig)

# ripple vs M
fig, ax = plt.subplots(figsize=(6.4, 3.0))
Ms = np.linspace(0, M_MAX, 200)
for c in (1.0, 0.87, 0.5, 0.0):
    ax.plot(Ms, [kr(1, m, c) for m in Ms], label="cos phi = %.2f" % c)
ax.plot(selftest and [s[0] for s in selftest], [s[2] for s in selftest], "kx", label="switched SVPWM model")
ax.set_xlabel("modulation index M = U_ph,pk / (V_bus / 2)")
ax.set_ylabel("I_C,rms / I_ph,rms")
ax.grid(alpha=0.3)
ax.legend(fontsize=7)
fig.tight_layout()
fig.savefig(os.path.join(FIG, "03_ripple.png"), dpi=170)
plt.close(fig)

# hot plug and Hi-Z waveforms
fig, (a1, a2) = plt.subplots(1, 2, figsize=(7.2, 3.0))
a1.plot(rep["t"] * 1e6, rep["v"], color="0.5", lw=1, label="STUDY model reproduced")
for tj, col in ((25.0, "C0"), (T_SHUT, "C3")):
    r = hp[("Two", tj, "lo")]
    a1.plot(r["t"] * 1e6, r["v"], color=col, lw=1, label="2 m, low C, TJ %g C" % tj)
a1.axhline(100, color="r", ls="--", lw=0.7)
a1.axhline(TVS_VBR_MIN, color="orange", ls=":", lw=0.7)
a1.set_xlim(0, 40)
a1.set_xlabel("us")
a1.set_ylabel("bus (V)")
a1.set_title("hot plug onto 60 V", fontsize=9)
a1.legend(fontsize=6)
for key, col in (("P1", "C0"), ("P2a", "C1"), ("P2r", "C3")):
    r = hz[(key, "AK60-6 V3 KV80", "batt")][T_SHUT]
    a2.plot(r["t"] * 1e6, r["v"], color=col, lw=1, label=OPNAME[key].split(", ")[1])
a2.axhline(100, color="r", ls="--", lw=0.7)
a2.set_xlim(0, 100)
a2.set_xlabel("us")
a2.set_title("all FETs off, battery on 2 m, AK60-6, 100 C", fontsize=8)
a2.legend(fontsize=6)
fig.tight_layout()
fig.savefig(os.path.join(FIG, "03_surge.png"), dpi=170)
plt.close(fig)

# divider
fig, ax = plt.subplots(figsize=(6.4, 2.8))
vb = np.linspace(0, 120, 300)
for r2, col, lab in ((R2_OLD, "C3", "R2 5.1k (before 11 Dec)"), (4.3e3, "C1", "R2 4.3k (review)"),
                     (R2_NEW, "C0", "R2 3.65k (fitted)")):
    ax.plot(vb, vb * kdiv_max(R1, r2), color=col, lw=1, label=lab + ", worst tolerance")
ax.axhline(PIN_ABS, color="r", ls="--", lw=0.7)
ax.axhline(VREF, color="0.5", ls=":", lw=0.7)
ax.axvspan(TVS_VBR_MIN, V_DESIGN, color="orange", alpha=0.15, label="TVS conducting, up to VC at 100 C")
ax.set_xlabel("bus (V)")
ax.set_ylabel("PA3 (V)")
ax.set_ylim(0, 6)
ax.grid(alpha=0.3)
ax.legend(fontsize=7, loc="upper left")
fig.tight_layout()
fig.savefig(os.path.join(FIG, "03_divider.png"), dpi=170)
plt.close(fig)

# =====================================================================================================================
with open(os.path.join(OUT, "03_numbers.tex"), "w", encoding="utf-8") as f:
    f.write("% written by docs/design/calc/b03_dc_link.py; do not edit\n")
    for k, v in MAC.items():
        f.write("\\newcommand{\\dl%s}{%s}\n" % (k, v))
print("\nwrote calc/out/03_numbers.tex (%d macros) and tex/fig/03_*.png" % len(MAC))
