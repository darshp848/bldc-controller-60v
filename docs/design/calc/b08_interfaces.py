"""Block 08: interfaces. CAN-FD (U6 TCAN1044AEV-Q1, D70 ESD, K1/R70/R71 switched termination), RS-422 (U8 MAX3490E),
on-board encoder (U7 AS5147P), AUX ports (R72-R78, AUX 5 V), thermistors (TH1, motor NTC).

  python -X utf8 docs/design/calc/b08_interfaces.py

Prints every number in tex/08_interfaces.tex and writes
  calc/out/08_numbers.tex   (LaTeX macros, prefix \\io)
  tex/fig/08_ntc.png, tex/fig/08_magnet.png
Inputs carry the tags of the design record (DATASHEET, BOARD, ASSUMED, ...). Datasheet references are given in
the comments as document number, page and table; the note repeats them.
"""
import json
import math
import os
import re

import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
OUTD = os.path.join(HERE, "out")
FIG = os.path.join(HERE, "..", "tex", "fig")
os.makedirs(OUTD, exist_ok=True)
os.makedirs(FIG, exist_ok=True)
REQ = json.load(open(os.path.join(OUTD, "requirements.json"), encoding="utf-8"))
RI, RD = REQ["inputs"], REQ["derived"]

M = {}


def put(name, value, fmt, label=""):
    """Store a macro \\io<name>; print it with a label. Returns value."""
    assert name.isalpha(), name
    s = fmt % value if not isinstance(value, str) else value
    M[name] = s
    print("%-18s %-12s %s" % ("io" + name, s, label))
    return value


def section(t):
    print("\n== " + t)


# =========================================================================== requirements and shared inputs
section("requirements")
V_BUS_MAX = put("Vbusmax", RI["V_bus_max"]["value"], "%.0f", "V bus max (R1)")
V_BUS_NOM = put("Vbusnom", RI["V_bus_nom"]["value"], "%.0f", "V bus nominal (R1)")
CAN_RATE = put("Canrate", RI["can_fd_rate"]["value"] / 1e6, "%.0f", "Mbit/s CAN-FD data phase (R5)") * 1e6
I_AUX = put("Iaux", RI["I_aux_5V"]["value"] * 1e3, "%.0f", "mA AUX 5 V (R5)") / 1e3
T_FET_OFF = put("Tfetoff", RI["T_fet_shutdown"]["value"], "%.0f", "C FET shutdown (R3)")
T_MOT_OFF = put("Tmotoff", RI["T_motor_shutdown_max"]["value"], "%.0f", "C motor shutdown max (R3)")
T_AMB = put("Tamb", RI["T_amb_max"]["value"], "%.0f", "C ambient, ASSUMED (O2)")
F_E = put("Fe", RD["motors"]["AK70-10 KV100"]["f_elec_max_hz"], "%.0f", "Hz top electrical frequency (R7, AK70-10)")
PP = put("Pp", RI["motors"]["value"]["AK70-10 KV100"]["pp"], "%d", "pole pairs AK70-10")
F_MECH = F_E / PP
put("Rpm", F_MECH * 60, "%.0f", "rpm rotor at top speed")
V_TVS = put("Vtvs", 96.8, "%.1f", "V D1 5.0SMDJ60A clamp at 51.6 A (BOARD note, design.py l.82)")

# Rails (block 06 numbers, DEPENDENCY)
V3_LO = put("Vthreelo", 3.250, "%.3f", "V +3V3 min (block 06, TLV755 +/-1.5 %)")
V3_HI = put("Vthreehi", 3.350, "%.3f", "V +3V3 max (block 06)")
V3_NOM = 3.3
_B6 = dict(re.findall(r"\\newcommand\{\\([A-Za-z]+)\}\{([^{}]*)\}",
                      open(os.path.join(OUTD, "06_numbers.tex"), encoding="utf-8").read()))
V5_LO = put("Vfivelo", float(_B6["rlVfiveLo"]), "%.2f", "V +5V min (block 06; 4.825 until 22 Dec 2026)")
V5_HI = put("Vfivehi", float(_B6["rlVfiveHi"]), "%.2f", "V +5V max (block 06; 5.20 until 22 Dec 2026)")

# =========================================================================== U6 CAN transceiver
section("U6 TCAN1044AEV-Q1 supply (SLLSFN9 6.6 p.5)")
ICC_DOM_TYP = put("Iccdomtyp", 45, "%.0f", "mA ICC dominant typ, RL 60")
ICC_DOM = put("Iccdom", 70, "%.0f", "mA ICC dominant max, RL 60")
ICC_DOM50 = put("Iccdomfifty", 80, "%.0f", "mA ICC dominant max, RL 50")
ICC_REC = put("Iccrec", 7.5, "%.1f", "mA ICC recessive max")
ICC_FLT = put("Iccflt", 130, "%.0f", "mA ICC dominant, bus fault +/-25 V")
IIO_DOM = put("Iiodom", 300, "%.0f", "uA IIO dominant max")
IIO_REC = put("Iiorec", 48, "%.0f", "uA IIO recessive max")
put("Iccextra", ICC_DOM50 - ICC_DOM, "%.0f", "mA more than block 06 budgets")
put("Iccavg", (ICC_DOM50 + ICC_REC) / 2, "%.0f", "mA ICC at 50 % dominant, 50 ohm worst")
PD_TCAN = put("Pdtcan", 120, "%.0f", "mW PD max (6.7 p.6, 2.5 MHz, 150 C)")
RTH_TCAN = put("Rthtcan", 127.5, "%.1f", "K/W RthJA SOIC (6.5)")
put("Dttcan", PD_TCAN / 1e3 * RTH_TCAN, "%.0f", "K junction rise")
put("Vcclo", 4.5, "%.1f", "V VCC min (6.4)")
put("Vcchi", 5.5, "%.1f", "V VCC max")

section("bus fault")
V_FAULT = put("Vfault", 58, "%.0f", "V bus pins abs max (6.1)")
put("Mfaultmax", V_FAULT - V_BUS_MAX, "%+.0f", "V margin, CAN shorted to 60 V bus")
put("Mfaultnom", V_FAULT - V_BUS_NOM, "%+.0f", "V margin at 48 V")
V_CANREC = 2.5
put("Vlog", V_CANREC - V_BUS_MAX, "%.1f", "V CAN vs node GND when node GND opens (GND rises to VBUS)")
put("Mlog", V_FAULT - (V_BUS_MAX - V_CANREC), "%.1f", "V margin, lost ground")
put("Vdiffmax", 45, "%.0f", "V CANH-CANL abs max")

section("CAN-FD data-phase timing (SLLSFN9 6.9 p.8-9; RM0440 Rev 9 p.1960-1961, 1995)")
T_BIT = put("Tbit", 1e9 / CAN_RATE, "%.0f", "ns bit time at 8 Mbit/s")
F_KER = put("Fker", 80, "%.0f", "MHz FDCAN kernel clock (docs/firmware.md, block 07)") * 1e6
T_MTQ = put("Tmtq", 1e9 / F_KER, "%.1f", "ns mtq")
put("Ntq", T_BIT / T_MTQ, "%.0f", "tq per bit")
T_LOOP1 = put("Tloopa", 210, "%.0f", "ns tPROP(LOOP1) max, VIO 2.8-5.5 V")
T_LOOP2 = put("Tloopb", 210, "%.0f", "ns tPROP(LOOP2) max")
put("Tloopbits", T_LOOP1 / T_BIT, "%.2f", "bits of loop delay")
TBRXD_MIN = put("Tbrxdmin", 75, "%.0f", "ns tBIT(RXD) min at tBIT(TXD)=125 ns (char., note 1)")
TBRXD_MAX = put("Tbrxdmax", 135, "%.0f", "ns tBIT(RXD) max")
W_START = put("Wstart", T_BIT - TBRXD_MIN, "%.0f", "ns latest start of a received bit after the measured edge")
W_END = put("Wend", T_BIT, "%.0f", "ns end of the received bit after the measured edge")
TDCO_TQ = put("Tdcotq", round(((W_START + W_END) / 2) / T_MTQ), "%d", "mtq TDCO (window centre)")
TDCO = put("Tdco", TDCO_TQ * T_MTQ, "%.1f", "ns TDCO")
put("Mssplo", TDCO - W_START, "%.1f", "ns SSP margin to start of window")
put("Mssphi", W_END - TDCO, "%.1f", "ns SSP margin to end of window")
SSP = put("Ssp", T_LOOP1 + TDCO, "%.1f", "ns SSP position, worst loop")
put("Ssptq", SSP / T_MTQ, "%.1f", "mtq SSP")
put("Ssplim", 127, "%d", "mtq limit (RM0440)")
put("Sspbits", SSP / T_BIT, "%.1f", "bits (limit 6)")
SP_DATA = put("Spdata", TDCO_TQ / (T_BIT / T_MTQ) * 100, "%.0f", "% data sample point if TDCO = DTSEG1+1")

# =========================================================================== D70 ESD
section("D70 ESD")
VBR_OLD = put("Vbrold", 26.2, "%.1f", "V PESD2CAN VBR min (Nexperia PESD2CAN Rev 2 Table 8)")
put("Vrwmold", 24, "%.0f", "V PESD2CAN VRWM")
CD_OLD = put("Cdold", 30, "%.0f", "pF PESD2CAN Cd max at 0 V")
put("Ippold", 5, "%.0f", "A PESD2CAN IPP 8/20")
RTHJA_SOT = 500.0   # K/W, ASSUMED for a SOT-23 small-signal diode on this board
put("Rthsot", RTHJA_SOT, "%.0f", "K/W SOT-23 RthJA ASSUMED")
P_SOT = put("Psot", (150 - T_AMB) / RTHJA_SOT * 1e3, "%.0f", "mW DC the SOT-23 can shed at 40 C")
put("Isot", P_SOT / VBR_OLD, "%.0f", "mA DC that dissipates it at VBR")
CI = put("Ci", 20, "%.0f", "pF TCAN1044AEV CI to GND typ (6.8 p.8)")
CID = put("Cid", 10, "%.0f", "pF TCAN1044AEV CID typ")
CD_LIM = put("Cdlim", CI, "%.0f", "pF ESD diode Cd limit per line (= transceiver CI)")
CD_NEW = put("Cdnew", 6, "%.0f", "pF PESD2CANFD60LT-Q Cd max (23 Jan 2025 Table 6)")
put("Cdnewtyp", 5.2, "%.1f", "pF typ")
put("Cdmatch", 0.5, "%.1f", "% Cd matching typ")
put("Vrwmnew", 60, "%.0f", "V VRWM")
put("Vbrnewlo", 62, "%.0f", "V VBR min")
put("Vbrnewhi", 82, "%.0f", "V VBR max")
put("Vclnew", 77, "%.0f", "V VCL at 4 A 8/20")
put("Vcltlp", 79, "%.0f", "V VCL at 16 A TLP")
put("Irmnew", 50, "%.0f", "nA IRM max at 60 V")
ZODD2 = 30.0   # ohm: a shunt C on one line of a 120 ohm pair sees the line both ways, odd-mode 60 ohm / 2
put("Zhalf", ZODD2, "%.0f", "ohm")
C_NODE_OLD = put("Cnodeold", CI + CD_OLD, "%.0f", "pF per line, U6 + PESD2CAN")
C_NODE_NEW = put("Cnodenew", CI + CD_NEW, "%.0f", "pF per line, U6 + new diode")
put("Tauold", ZODD2 * C_NODE_OLD * 1e-3, "%.1f", "ns per-node time constant old")
put("Taunew", ZODD2 * C_NODE_NEW * 1e-3, "%.2f", "ns new")
N_NODES = put("Nnodes", 16, "%d", "nodes on one short chain, ASSUMED")
put("Tauchainold", ZODD2 * C_NODE_OLD * N_NODES * 1e-3, "%.0f", "ns lumped chain old")
put("Tauchainnew", ZODD2 * C_NODE_NEW * N_NODES * 1e-3, "%.0f", "ns lumped chain new")
put("Trtcan", 28, "%.0f", "ns TCAN tR (6.9)")
put("Esdcontact", 8, "%.0f", "kV TCAN ISO 10605 / IEC 62228-3 contact (6.3)")
put("Esdair", 15, "%.0f", "kV TCAN powered air")
put("Esdhbm", 10, "%.0f", "kV TCAN HBM bus pins")

# =========================================================================== termination K1, R70, R71
section("termination")
RL_LO = put("Rtlo", 100, "%.0f", "ohm per-end termination min (2 x 50 ohm RL, SLLSFN9 6.8 VOD)")
RL_HI = put("Rthi", 130, "%.0f", "ohm per-end termination max (2 x 65 ohm)")
Z0 = put("Zcan", 120, "%.0f", "ohm cable impedance nominal")
R71 = put("Rsevone", 110, "%.0f", "ohm R71 (BOARD l.304)")
R70 = put("Rseventy", 680, "%.0f", "ohm R70 (BOARD l.303)")
TOL = 0.01
ROUT = put("Rout", 0.4 / 8e-3, "%.0f", "ohm GPIO output R max (VOH = VDD-0.4 V at 8 mA, DS13122 Table 54)")
# CPC1017N (Littelfuse CPC1017N_R13): VF 0.9-1.5 V at 5 mA 25 C; typical VF tempco from the 'LED forward voltage
# vs temperature' curve (linear axes, read by eye +/-0.02 V): 5 mA: 1.62 V at -40 C, 1.44 V at 25 C, 1.26 V at 85 C.
VF_C_MAX = put("Vfcmax", 1.5, "%.1f", "V CPC1017N VF max 5 mA 25 C")
VF_C_MIN = put("Vfcmin", 0.9, "%.1f", "V VF min")
DVF_HOT_C = put("Dvfchot", 1.26 - 1.44, "%.2f", "V VF shift 25->85 C (typ curve)")
DVF_COLD_C = put("Dvfccold", 1.62 - 1.44, "%.2f", "V VF shift 25->-40 C")
put("Ifcrec", 3, "%.0f", "mA recommended above 60 C")
put("Ifcon", 1, "%.0f", "mA IF to operate max 25 C")


def i_led(v, vf, r, rout):
    return (v - vf) / (r + rout) * 1e3


put("Ifcminroom", i_led(V3_LO, VF_C_MAX, R70 * (1 + TOL), ROUT), "%.2f", "mA R70 680: min 25 C")
put("Ifcminhot", i_led(V3_LO, VF_C_MAX + DVF_HOT_C, R70 * (1 + TOL), ROUT), "%.2f", "mA min 85 C")
put("Ifctyp", i_led(V3_NOM, 1.37, R70, 25), "%.2f", "mA typ 25 C (VF 1.37 histogram, Rout 25)")
put("Ifcthreeninety", i_led(V3_LO, VF_C_MAX + DVF_HOT_C, 390 * (1 + TOL), ROUT), "%.2f", "mA R70 390: min 85 C")
put("Ifcthreeninetyroom", i_led(V3_LO, VF_C_MAX, 390 * (1 + TOL), ROUT), "%.2f", "mA R70 390: min 25 C")
RON_C = put("Ronc", 16, "%.0f", "ohm CPC1017N RON max 25 C")
K_RON_C = put("Kronc", 12.3 / 7.6, "%.2f", "RON 85 C / 25 C, typ curve (12.3 / 7.6 ohm)")
RT_C_MIN = put("Rtcmin", R71 * (1 - TOL), "%.1f", "ohm total min (RON -> 0)")
RT_C_ROOM = put("Rtcroom", R71 * (1 + TOL) + RON_C, "%.1f", "ohm total max 25 C")
RT_C_HOT = put("Rtchot", R71 * (1 + TOL) + RON_C * K_RON_C, "%.1f", "ohm total max 85 C")


def gamma(r):
    return (r - Z0) / (r + Z0)


put("Gchot", gamma(RT_C_HOT), "%.3f", "reflection coefficient at max")
put("Coutclo", 13.5, "%.1f", "pF CPC1017N COUT at 0 V (curve)")
put("Coutchi", 5, "%.0f", "pF at 50 V (table)")
put("Ileakc", 1, "%.0f", "uA leakage at 60 V")
put("Vdrmc", 60, "%.0f", "V blocking min")
V_SHORT_K1 = put("Vkoneshort", V_BUS_MAX - V_CANREC, "%.1f", "V across an open K1 with CANH on 60 V")
put("Mkoneold", 60 - V_SHORT_K1, "%.1f", "V margin CPC1017N")
I_SHORT_ON = put("Ishorton", (V_BUS_MAX - V_CANREC) / (R71 + 8) * 1e3, "%.0f", "mA through K1+R71 if on during short")
put("Pshorton", ((V_BUS_MAX - V_CANREC) / (R71 + 8)) ** 2 * R71, "%.0f", "W in R71")

# New K1: Omron/Aratas G3VM-101UR (en-g3vm_61ur_81ur_101ur, electrical table p.2; curves p.3, linear axes, by eye)
section("K1 replacement G3VM-101UR")
VOFF_N = put("Voffn", 100, "%.0f", "V G3VM-101UR load voltage")
put("Mkonenew", VOFF_N - V_SHORT_K1, "%.1f", "V margin, open K1 on 60 V short")
put("Mkonetvs", VOFF_N - (V_TVS - V_CANREC), "%.1f", "V margin at TVS clamp")
RON_N = put("Ronn", 14, "%.0f", "ohm RON max 25 C")
put("Ronntyp", 8, "%.0f", "ohm RON typ")
K_RON_N = put("Kronn", 11.8 / 8.0, "%.2f", "RON 85/25 C typ curve")
COFF_N = put("Coffn", 8, "%.0f", "pF COFF max")
put("Coffntyp", 6, "%.0f", "pF COFF typ")
put("Ileakn", 1, "%.0f", "nA leakage max")
IFT_N = put("Iftn", 3, "%.0f", "mA trigger IF max 25 C")
put("Iftnhot", IFT_N * 0.85 / 0.6, "%.1f", "mA trigger IF at 85 C scaled by typ curve 0.85/0.6")
put("Iftrise", (0.85 / 0.6 - 1) * 100, "%.0f", "% rise of the typ trigger current 25->85 C")
IF_REC_LO = put("Ifnreclo", 5, "%.0f", "mA recommended IF min")
put("Ifnrectyp", 7.5, "%.1f", "mA recommended IF typ")
IF_REC_HI = put("Ifnrechi", 20, "%.0f", "mA recommended IF max")
VF_N_MAX = put("Vfnmax", 1.4, "%.1f", "V VF max 10 mA 25 C")
VF_N_MIN = put("Vfnmin", 1.1, "%.1f", "V VF min")
DVF_COLD_N = put("Dvfncold", 1.38 - 1.27, "%.2f", "V VF shift 25->-40 C at 10 mA (curve)")
DVF_HOT_N = put("Dvfnhot", 1.17 - 1.27, "%.2f", "V VF shift 25->85 C")
R70N = put("Rseventynew", 270, "%.0f", "ohm new R70")
R70N_MAXALLOWED = put("Rseventymax", ((V3_LO - (VF_N_MAX + DVF_COLD_N)) / (IF_REC_LO * 1e-3) - ROUT) / (1 + TOL),
                      "%.0f", "ohm largest R70 for 5 mA at -40 C")
put("Ifnmincold", i_led(V3_LO, VF_N_MAX + DVF_COLD_N, R70N * (1 + TOL), ROUT), "%.2f", "mA min -40 C")
put("Ifnminroom", i_led(V3_LO, VF_N_MAX, R70N * (1 + TOL), ROUT), "%.2f", "mA min 25 C")
put("Ifnmax", i_led(V3_HI, VF_N_MIN + DVF_HOT_N, R70N * (1 - TOL), 0), "%.2f", "mA max 85 C, Rout 0")
R71N = put("Rsevonenew", 107, "%.0f", "ohm new R71")
RT_N_MIN = put("Rtnmin", R71N * (1 - TOL), "%.1f", "ohm min")
RT_N_ROOM = put("Rtnroom", R71N * (1 + TOL) + RON_N, "%.1f", "ohm max 25 C")
RT_N_HOT = put("Rtnhot", R71N * (1 + TOL) + RON_N * K_RON_N, "%.1f", "ohm max 85 C")
put("Rtntyp", R71N + 8, "%.0f", "ohm typ 25 C")
put("Rtoldnewr", R71 * (1 + TOL) + RON_N * K_RON_N, "%.1f", "ohm max 85 C if R71 stays 110")
put("Gnhot", gamma(RT_N_HOT), "%.3f", "")
put("Gnmin", gamma(RT_N_MIN), "%.3f", "")
VOD_MAX = put("Vodmax", 3.3, "%.1f", "V VOD max, 45-70 ohm load (6.8)")
put("Ikone", VOD_MAX / RT_N_MIN * 1e3, "%.0f", "mA through K1 in normal use")
P_R71 = put("Prsevone", (VOD_MAX / RT_N_MIN) ** 2 * R71N * 1e3, "%.0f", "mW in R71 at 100 % dominant")
put("Prsevonehalf", P_R71 / 2, "%.0f", "mW at 50 % dominant")
P_R71_RATE = put("Prsevonederate", 100 * (155 - 85) / (155 - 70), "%.0f",
                 "mW ERJ-3EK rating at 85 C (linear 70->155 C)")


def can_dominant(fd, n_bytes, f_nom, f_data):
    """Time-weighted dominant fraction of back-to-back worst frames (ISO 11898-1:2015): base ID 0, data all 0x00,
    CRC taken as all 0 (the worst case for this bound). Bit stuffing inserts a recessive bit after five dominant
    bits from SOF to the end of the data (classic: to the end of the CRC); CAN FD's CRC field has a fixed stuff bit
    before it and after every 4 bits. Returns the dominant fraction (0 = dominant bit)."""
    def stuff(bits):
        out, run, last = [], 0, None
        for b in bits:
            out.append(b)
            run = run + 1 if b == last else 1
            last = b
            if run == 5:
                out.append(1 - b)
                run, last = 1, 1 - b
        return out
    dlc = [1, 0, 0, 0] if n_bytes == 8 else [1, 1, 1, 1]
    data = [0] * (8 * n_bytes)
    if not fd:
        nom = stuff([0] + [0] * 11 + [0, 0, 0] + dlc + data + [0] * 15)
        fast = []
    else:
        nom = stuff([0] + [0] * 11 + [0, 0, 1, 0, 1 if f_data != f_nom else 0])   # SOF, ID, RRS, IDE, FDF, res, BRS
        head = stuff([0] + dlc + data)                                           # ESI, DLC, data at the data rate
        crc_len = 17 if n_bytes <= 16 else 21
        fixed = [1] + [0] * 4                                                   # fixed stuff + stuff count (worst)
        for i in range(crc_len):
            if i % 4 == 0:
                fixed.append(1)
            fixed.append(0)
        fast = head + fixed
    tail = [1, 0, 1] + [1] * 7 + [1] * 3                                       # CRC delim, ACK, ACK delim, EOF, IFS
    t_nom = (len(nom) + len(tail)) / f_nom
    t_dom = (nom.count(0) + tail.count(0)) / f_nom + fast.count(0) / f_data
    return t_dom / (t_nom + len(fast) / f_data)


D_CLASSIC = put("Domclassic", 100 * can_dominant(False, 8, 1e6, 1e6), "%.0f", "% dominant, classic 8-byte zero frames")
D_FD_NOBRS = put("Domfdslow", 100 * can_dominant(True, 64, 1e6, 1e6), "%.0f",
                 "% dominant, CAN FD 64-byte zero frames, no bit-rate switch")
D_FD_8M = put("Domfdfast", 100 * can_dominant(True, 64, 1e6, 8e6), "%.0f", "% dominant, CAN FD 64 bytes, 1 / 8 Mbit/s")
D_WORST = max(D_CLASSIC, D_FD_NOBRS, D_FD_8M) / 100
put("Prsevoneworst", P_R71 * D_WORST, "%.0f", "mW in R71, worst frames back to back, VOD max, R min")
put("Domlimit", 100 * P_R71_RATE / P_R71, "%.0f", "% dominant the ERJ-3EK takes at 85 C")
# R71 is now the 0805 ERJ-6ENF1070V (owner, 12 Dec 2026): 0.125 W at 70 C, linear to 0 at 155 C (Panasonic
# AOA0000C304, the same thick-film derating curve as the ERJ-3EK; DigiKey parameters read 12 Dec 2026)
P_R71_RATE_NEW = put("Prsevonederatenew", 125 * (155 - 85) / (155 - 70), "%.0f", "mW ERJ-6EN rating at 85 C")
put("Prsevonemargin", P_R71_RATE_NEW / (P_R71 * D_WORST), "%.2f", "x margin, worst frames")
put("Domlimitnew", min(100, 100 * P_R71_RATE_NEW / P_R71), "%.0f", "% dominant the ERJ-6EN takes at 85 C")

# =========================================================================== RS-422 U8
section("U8 MAX3490E (19-1474 Rev 1)")
put("Rsrate", 12, "%.0f", "Mbit/s guaranteed")
put("Bissclk", 5, "%.0f", "MHz BiSS-C clock max (RLS MBD01_15 p.29)")
put("Uartrate", 1, "%.0f", "Mbaud UART max")
put("Iccrs", 2.2, "%.1f", "mA ICC no load max")
R76 = put("Rsevsix", 120, "%.0f", "ohm R76")
put("Iline", V3_HI / R76 * 1e3, "%.0f", "mA driver line current bound VCC/120")
P_R76 = put("Prsevsix", 5.0 ** 2 / R76 * 1e3, "%.0f", "mW in R76 if the encoder swings a full 5 V")
put("Prsevsixrate", 333, "%.0f", "mW ERJ-PA3 rating")
VTH = put("Vth", 0.2, "%.1f", "V receiver threshold max magnitude")
put("Vhys", 50, "%.0f", "mV hysteresis typ")
RIN = put("Rin", 12e3, "%.0f", "ohm receiver input R min")
VID_T = put("Vidtarget", 0.25, "%.2f", "V target idle VID")
RT = R76 * (1 - TOL) * (2 * RIN) / (R76 * (1 - TOL) + 2 * RIN)
put("Rtrs", RT, "%.1f", "ohm effective termination")
RB_MAX = put("Rbmax", (V3_LO * RT / VID_T - RT) / 2 / (1 + TOL), "%.0f", "ohm largest bias R")
RB = put("Rb", 680, "%.0f", "ohm chosen bias R")
VID = put("Vid", V3_LO * RT / (2 * RB * (1 + TOL) + RT), "%.3f", "V idle VID with bias, worst")
put("Ib", V3_HI / (2 * RB * (1 - TOL) + RT) * 1e3, "%.1f", "mA bias current")
put("Pb", (V3_HI / (2 * RB * (1 - TOL) + RT)) ** 2 * RB * 1e3, "%.1f", "mW per bias resistor")
put("Vodmin", 2.0, "%.1f", "V RS-422 VOD min into 100 ohm")
put("Vidlow", -(2.0 - VID), "%.2f", "V VID in a driven low with bias")
put("Esdrscontact", 6, "%.0f", "kV IEC contact MAX3490E")
put("Esdrsair", 15, "%.0f", "kV air")
put("Trshi", 85, "%.0f", "C MAX3490EESA max ambient")
put("Aksimimax", 150, "%.0f", "mA AksIM-2 max supply (no load)")
put("Aksimityp", 130, "%.0f", "mA typ")
VOD_ENC = 3.0  # V: ASSUMED differential swing of the AksIM-2 driver into R76
I_AKS = put("Aksimtot", 150 + VOD_ENC / R76 * 1e3, "%.0f", "mA AksIM-2 with its driver into R76 (VOD 3 V ASSUMED)")

# =========================================================================== U7 AS5147P
section("U7 AS5147P (Infineon datasheet V1.00 2026-10-23)")
put("Vddlo", 3.0, "%.1f", "V VDD3V3 min, 3.3 V mode")
put("Vddhi", 3.6, "%.1f", "V max")
put("Idd", 15, "%.0f", "mA IDD max")
put("Tencmax", 125, "%.0f", "C 3.3 V mode NOISESET=0")
# as found (BOARD at 85cb311)
put("Dcseven", 14.9, "%.1f", "mm U7.11 to C72 (BOARD, as found)")
put("Dcseventhree", 18.6, "%.1f", "mm U7.11 to C73, as found")
put("Dcsevone", 3.3, "%.1f", "mm U7.11 to C71 (U6's VIO cap), as found")
put("Dcsevoneu", 18.5, "%.1f", "mm U6.5 to C71, as found")
put("Dcseventyu", 1.1, "%.1f", "mm U6.3 to C70, as found")
# the board now (change list sec. 11 moved C72 to U7, C71 to U6 and C73 to U8; KiCad pad centres, read-only,
# 13 Dec 2026; review N5)
put("Dcsevennow", 2.589, "%.2f", "mm U7.11 to C72.1 now")
put("Dcsevonenow", 14.953, "%.2f", "mm U7.11 to C71.1 now")
put("Dcseventhreenow", 21.022, "%.2f", "mm U7.11 to C73.1 now")
put("Dcsevoneunow", 1.852, "%.2f", "mm U6.5 to C71.1 now")
put("Dcseventhreeunow", 2.892, "%.2f", "mm U8.1 to C73.1 now")
TCLK_MIN = put("Tclkmin", 100, "%.0f", "ns tclk min")
TMISO = put("Tmiso", 51, "%.0f", "ns tMISO max")
TSU = put("Tsu", 4, "%.0f", "ns STM32 tsu(MI) (DS13122 Table 83)")
put("Thd", 5.5, "%.1f", "ns th(MI)")
DUTY_ERR = put("Duty", 1, "%.0f", "ns SCK high/low error")
L_SPI = put("Lspi", 35.7, "%.1f", "mm SPI3_MISO routed length (BOARD)")
T_TR = put("Ttrace", L_SPI * 6.7e-3, "%.2f", "ns trace delay at 6.7 ps/mm (ASSUMED er 4.3 stripline)")
TCLK_REQ = put("Tclkreq", 2 * (TMISO + TSU + T_TR + DUTY_ERR), "%.0f", "ns minimum SCK period, mode 1")
put("Fspimax", 1e3 / TCLK_REQ, "%.1f", "MHz highest SPI clock")
F_APB = 160e6
for div, nm in ((16, "Ften"), (32, "Ffive")):
    f = F_APB / div
    put(nm, f / 1e6, "%.0f", "MHz SPI3 at /%d" % div)
put("Mten", 1e9 / 10e6 / 2 - DUTY_ERR - (TMISO + TSU + T_TR), "%.1f", "ns margin at 10 MHz")
put("Mfive", 1e9 / 5e6 / 2 - DUTY_ERR - (TMISO + TSU + T_TR), "%.1f", "ns margin at 5 MHz")
T_FRAME = put("Tframe", 16 * 200 + 350 + 100 + 350, "%.0f", "ns one 16-bit frame at 5 MHz incl. tL, tH, tCSn")
T_LOOP_CTRL = 1 / (RI["f_torque_loop"]["value"])
put("Tctrl", T_LOOP_CTRL * 1e6, "%.0f", "us torque loop period")
put("Frameshare", T_FRAME * 1e-9 / T_LOOP_CTRL * 100, "%.0f", "% of the loop period")
# Delay and DAE
TD = put("Tdelay", 110, "%.0f", "us core delay max")
TDD = put("Tdaec", 1.9, "%.1f", "us residual delay after DAEC max")
put("Thetanodae", 360 * F_E * TD * 1e-6, "%.1f", "deg elec error without DAEC")
put("Thetanodaemech", 360 * F_MECH * TD * 1e-6, "%.2f", "deg mech")
TH_DAEC = put("Thetadaec", 360 * F_E * TDD * 1e-6, "%.2f", "deg elec residual")
DAE_MAX = 0.36
DAE_E = put("Daee", DAE_MAX * (F_MECH * 60) / 28000 * PP, "%.2f", "deg elec, DAEmax scaled to rpm")
put("Daem", DAE_MAX * (F_MECH * 60) / 28000, "%.3f", "deg mech")
put("Cosloss", (1 - math.cos(math.radians(DAE_E))) * 100, "%.3f", "% torque loss")
put("Sincross", math.sin(math.radians(DAE_E)) * 100, "%.1f", "% of Iq appearing as Id")
N_ANG = 3.5                                       # PWM periods, encoder angle to the middle of the voltage (block 07)
T_ANG = N_ANG / RI["f_pwm"]["value"]
put("Nang", N_ANG, "%.1f", "PWM periods from the encoder angle to the middle of the voltage")
put("Tang", T_ANG * 1e6, "%.0f", "us, the same")
put("Thetaloop", 360 * F_E * T_ANG, "%.0f", "deg elec in that time")
put("Onl", 0.068, "%.3f", "deg rms noise mech")
put("Onle", 0.068 * PP, "%.2f", "deg rms elec")
put("Inl", 1.2, "%.1f", "deg INL mech (0.5 mm displacement)")
put("Inle", 1.2 * PP, "%.0f", "deg elec")
put("Rpmmax", 28000, "%.0f", "rpm AS5147P max")

# Magnet: diametrically magnetised cylinder, surface-charge model, Bz at the Hall radius.
section("magnet")
# PUBLISHED: MAB documentation, "Auxiliary Encoders" page, axial configuration (all MD variants), read 22 Dec 2026:
# magnet 6 mm dia. x 2.5 mm, diametric; magnet to IC 1.2 +/-0.2 mm; magnet to PCB 2.4 mm; axis offset 0.5 mm max;
# tilt 0.2 deg max. The grade is not given. Until 22 Dec 2026: 8 x 3 mm reference magnet, 1.0 mm gap (ASSUMED).
A_MAG, H_MAG = 3.0e-3, 2.5e-3          # m, radius and height
put("Dmag", 2 * A_MAG * 1e3, "%.0f", "mm magnet diameter, PUBLISHED")
put("Hmag", H_MAG * 1e3, "%.1f", "mm magnet height, PUBLISHED")
BR = put("Br", 1.19, "%.2f", "T Br N35H mid, ASSUMED")
R_HALL = 1.1e-3
GAP = put("Gap", 1.2, "%.1f", "mm magnet to package top, PUBLISHED")
GAP_TOL = put("Gaptol", 0.2, "%.1f", "mm gap tolerance, PUBLISHED")
put("Gappcb", 2.4, "%.1f", "mm magnet to PCB, PUBLISHED (= gap 1.2 + package 1.2)")
DIE = put("Die", 0.306, "%.3f", "mm package top to die surface (Fig. 17)")
DIE_TOL = put("Dietol", 0.1, "%.1f", "mm")


def bz(z):
    """Bz (T) at radius R_HALL in the magnetisation plane, height z above the magnet top face."""
    phi = np.linspace(0, 2 * np.pi, 721)[:-1]
    zz = np.linspace(-H_MAG, 0, 301)
    dphi, dz = phi[1] - phi[0], zz[1] - zz[0]
    P, Z = np.meshgrid(phi, zz)
    dx = R_HALL - A_MAG * np.cos(P)
    dy = -A_MAG * np.sin(P)
    dzz = z - Z
    rr = (dx ** 2 + dy ** 2 + dzz ** 2) ** 1.5
    w = np.ones_like(zz)
    w[0] = w[-1] = 0.5
    integ = (np.cos(P) * dzz / rr * A_MAG).sum(axis=1) * dphi
    return BR / (4 * np.pi) * (integ * w).sum() * dz


Z_NOM = (GAP + DIE) * 1e-3
Z_LO = (GAP - GAP_TOL + DIE - DIE_TOL) * 1e-3
Z_HI = (GAP + GAP_TOL + DIE + DIE_TOL) * 1e-3
put("Znom", Z_NOM * 1e3, "%.2f", "mm magnet to die nominal")
put("Zlo", Z_LO * 1e3, "%.2f", "mm min")
put("Zhi", Z_HI * 1e3, "%.2f", "mm max")
B_NOM = put("Bznom", bz(Z_NOM) * 1e3, "%.0f", "mT at nominal")
M_DIP = BR / (4e-7 * math.pi) * math.pi * A_MAG ** 2 * H_MAG
ZC = 20e-3 + H_MAG / 2
put("Bzcheck", bz(20e-3) * 1e3, "%.3f", "mT model at 20 mm")
put("Bzdipole", 1e-7 * M_DIP * 3 * R_HALL * ZC / (R_HALL ** 2 + ZC ** 2) ** 2.5 * 1e3, "%.3f", "mT point dipole at 20 mm")
B_LO = put("Bzfar", bz(Z_HI) * 1e3, "%.0f", "mT at max distance")
B_HI = put("Bznear", bz(Z_LO) * 1e3, "%.0f", "mT at min distance")
KT = 0.0012
put("Ktemp", KT * 100, "%.2f", "%/K Br tempco ASSUMED")
put("Bzfarhot", B_LO * (1 - KT * (125 - 25)), "%.0f", "mT far, 125 C")
put("Bznearcold", B_HI * (1 + KT * (25 + 40)), "%.0f", "mT near, -40 C")
# Bz is proportional to Br: the remanence that just meets each end of 35-70 mT
put("Brmax", BR * 70e-3 / (bz(Z_LO) * (1 + KT * 65)), "%.2f", "T largest Br (25 C value) for 70 mT, nearest, -40 C")
put("Brmaxroom", BR * 70e-3 / bz(Z_LO), "%.2f", "T largest Br for 70 mT, nearest, 25 C")
put("Brmin", BR * 35e-3 / (bz(Z_HI) * (1 - KT * 100)), "%.2f", "T smallest Br (25 C value) for 35 mT, farthest, 125 C")
zs = np.linspace(0.2e-3, 3.0e-3, 57)
bzs = np.array([bz(z) for z in zs]) * 1e3
# distances where Bz = 70 and 35 mT
ipk = int(np.argmax(bzs))
put("Bzpeak", bzs[ipk], "%.0f", "mT highest Bz on the curve")
put("Zpeak", zs[ipk] * 1e3, "%.2f", "mm where it peaks")
tail = slice(ipk, None)
z35 = float(np.interp(-35, -bzs[tail], zs[tail])) * 1e3
put("Zthirtyfive", z35, "%.2f", "mm where Bz falls to 35 mT")
put("Gapmax", z35 - DIE - DIE_TOL, "%.2f", "mm largest gap for 35 mT (deepest die)")
put("Gapmaxhot", float(np.interp(-35 / (1 - KT * 100), -bzs[tail], zs[tail])) * 1e3 - DIE - DIE_TOL, "%.2f",
    "mm largest gap for 35 mT at 125 C")
put("Bzmin", 35, "%.0f", "mT")
put("Bzmax", 70, "%.0f", "mT")

fig, ax = plt.subplots(figsize=(6.4, 3.4))
ax.plot(zs * 1e3, bzs, color="#2a6fb0", lw=2, label="MAB's 6 x 2.5 mm magnet, Br %.2f T" % BR)
ax.axhspan(35, 70, color="#2a6fb0", alpha=0.10, label="AS5147P Bz range, 35-70 mT")
ax.axvspan(Z_LO * 1e3, Z_HI * 1e3, color="#d08020", alpha=0.18, label="this board, gap and die tolerance")
ax.axvline(Z_NOM * 1e3, color="#d08020", lw=1)
ax.set_xlabel("magnet top face to die surface (mm)")
ax.set_ylabel("Bz at 1.1 mm radius (mT)")
ax.set_ylim(0, max(120, bzs.max() * 1.05))
ax.grid(alpha=0.3)
ax.legend(fontsize=8, loc="upper right")
fig.tight_layout()
fig.savefig(os.path.join(FIG, "08_magnet.png"), dpi=200, facecolor="white")
plt.close(fig)

# =========================================================================== AUX ports
section("AUX ports")
I_IO_MAX = put("Iiomax", 20, "%.0f", "mA STM32 IIO abs max per pin (Table 15)")
R_AUX_OLD = put("Rauxold", 33, "%.0f", "ohm R72-R75")
R_GPIO_OLD = put("Rgpioold", 100, "%.0f", "ohm R77/R78")
put("Ignd", V3_HI / R_AUX_OLD * 1e3, "%.0f", "mA 33 ohm, output high shorted to GND (Rout 0)")
put("Igndrout", V3_HI / (R_AUX_OLD + ROUT) * 1e3, "%.0f", "mA same with Rout 50")
put("Ifive", V5_HI / R_AUX_OLD * 1e3, "%.0f", "mA 33 ohm, output low shorted to +5V")
put("Igpiognd", V3_HI / R_GPIO_OLD * 1e3, "%.0f", "mA 100 ohm to GND")
put("Igpiofive", V5_HI / R_GPIO_OLD * 1e3, "%.0f", "mA 100 ohm to +5V")
R_MIN_PROT = put("Rprot", V5_HI / (I_IO_MAX * 1e-3), "%.0f", "ohm min series R for a +5V short")
R_AUX_FIRST = put("Rauxfirst", 270, "%.0f", "ohm first choice (second check), replaced after the Codex review")
R_AUX_NEW = put("Rauxnew", 470, "%.0f", "ohm chosen (R72, R74, R75, R77, R78; same part as R73)")
put("Ignew", V3_HI / R_AUX_NEW * 1e3, "%.1f", "mA 470 to GND")
put("Ifivenew", V5_HI / R_AUX_NEW * 1e3, "%.1f", "mA 470 to +5V")
put("Ifivehigh", (V5_HI - V3_HI) / R_AUX_NEW * 1e3, "%.1f", "mA into the pin, high and shorted to +5V")
# a +5V short while the MCU is in reset: PB3 (JTDO) and PB5 are not driven, so U7's CLK / MOSI input clamp
# (AS Table 3: VIN <= VDD + 0.3 V) takes the current, as U7's MISO does through R73 (Iinjnew below)
P_ERJ2_85 = put("Perjtwoderate", 100 * (155 - 85) / (155 - 70), "%.0f",
                "mW ERJ-2RK (0.1 W at 70 C, linear to 0 at 155 C) at 85 C")
put("Iinjsckfirst", (V5_HI - (V3_LO + 0.3)) / (R_AUX_FIRST * (1 - TOL)) * 1e3, "%.1f",
    "mA into U7 CLK/MOSI clamp, +5V short in reset, 270 ohm -1 %")
put("Iinjsck", (V5_HI - (V3_LO + 0.3)) / (R_AUX_NEW * (1 - TOL)) * 1e3, "%.1f", "mA same, 470 ohm -1 %")
put("Pauxfirst", V5_HI ** 2 / (R_AUX_FIRST * (1 - TOL)) * 1e3, "%.0f",
    "mW in 270 ohm -1 %, output low shorted to +5V, Rout 0")
put("Pauxnew", V5_HI ** 2 / (R_AUX_NEW * (1 - TOL)) * 1e3, "%.0f", "mW same, 470 ohm -1 %")
# cable (ASSUMED): discrete PicoBlade wires, Z0 100 ohm to the return, 0.3 m, 5 ns/m, device input 10 pF
Z_C = put("Zcab", 100, "%.0f", "ohm cable Z0 ASSUMED")
L_C = put("Lcab", 0.3, "%.1f", "m cable ASSUMED")
TD_C = put("Tdcab", L_C * 5, "%.1f", "ns one-way delay (5 ns/m)")
C_DEV = put("Cdev", 10, "%.0f", "pF device input ASSUMED")
C_CAB = put("Ccab", TD_C / Z_C * 1e3, "%.0f", "pF cable C = td / Z0")
C_TOT = C_CAB + C_DEV
put("Ctot", C_TOT, "%.0f", "pF cable + device")
ROUT_TYP = put("Routtyp", 25, "%.0f", "ohm GPIO output R typ ASSUMED")
RS_OLD = R_AUX_OLD + ROUT_TYP
G_S = put("Gsrc", (RS_OLD - Z_C) / (RS_OLD + Z_C), "%.2f", "source reflection 33 ohm")
V_FIRST = put("Vfirst", 2 * V3_NOM * Z_C / (Z_C + RS_OLD), "%.2f", "V first far-end arrival (overshoot)")
put("Vover", V_FIRST - V3_NOM, "%.2f", "V above 3.3 V")
put("Vfarabs", V3_NOM + 0.3, "%.1f", "V abs max of a 3.3 V device input")
RS_NEW = R_AUX_NEW + ROUT_TYP
put("Gsrcnew", (RS_NEW - Z_C) / (RS_NEW + Z_C), "%.2f", "source reflection 470 ohm")
TAU_OLD = put("Tauauxold", RS_OLD * C_TOT * 1e-3, "%.1f", "ns RC 33 ohm")
TAU_NEW = put("Tauauxnew", RS_NEW * C_TOT * 1e-3, "%.1f", "ns RC 470 ohm")
put("Trauxnew", 2.2 * TAU_NEW, "%.0f", "ns 10-90 % with 470 ohm")
put("Tdauxnew", 0.69 * TAU_NEW, "%.1f", "ns 50 % delay with 470 ohm")
put("Twotd", 2 * TD_C, "%.1f", "ns round trip")
# MISO
R73N = put("Rsevthreenew", 470, "%.0f", "ohm R73 new")
C_MISO = put("Cmiso", 5 + 5 + L_SPI * 0.1, "%.1f", "pF SPI3_MISO net: MCU 5 + U7 5 + trace 0.1 pF/mm (ASSUMED)")
put("Cutseven", C_MISO + C_TOT, "%.0f", "pF load on U7 MISO with R73 = 33 ohm")
put("Cutsevenlong", C_MISO + 1.0 / 0.3 * C_CAB + C_DEV, "%.0f", "pF with a 1 m cable")
put("Climit", 50, "%.0f", "pF AS5147P C_L max")
put("Iinj", (V5_HI - (V3_LO + 0.3)) / R_AUX_OLD * 1e3, "%.0f", "mA into U7 MISO clamp from a 5 V device, 33 ohm")
put("Iinjnew", (V5_HI - (V3_LO + 0.3)) / R73N * 1e3, "%.1f", "mA with 470 ohm")
TAU_MISO = put("Taumiso", R73N * C_MISO * 1e-3, "%.1f", "ns R73 x MISO net")
RT_EXT = put("Rtext", 0.69 * TAU_NEW + 2 * TD_C + TMISO + 0.69 * TAU_MISO + TSU, "%.1f",
             "ns external-encoder round trip at 5 MHz (ext tMISO = 51 ns ASSUMED)")
put("Rtextlim", 1e9 / 5e6 / 2 - DUTY_ERR, "%.0f", "ns available")
# 5 V output
section("AUX 5 V")
put("Ilimflo", 1.45, "%.2f", "A TPS62163 ILIMF min")
put("Ilimfhi", 2.45, "%.2f", "A ILIMF max")
put("Ilimvalley", 1.2, "%.1f", "A low-side limit typ")
put("Picoamp", 1.0, "%.1f", "A PicoBlade per contact ASSUMED")
I_LOAD_AUX = put("Iauxneed", I_AKS, "%.0f", "mA AUX load to support (AksIM-2 with driver)")
I_LIM_MIN_REQ = put("Ilimreq", I_LOAD_AUX * 1.1, "%.0f", "mA required minimum limit (+10 %)")
R_ILIM = put("Rilim", 100, "%.0f", "kohm RILIM")
I_OS_MIN = put("Iosmin", 25230 / (R_ILIM * 1.01) ** 1.016, "%.0f", "mA IOS min (TPS2552 eq. 3, R +1 %)")
I_OS_NOM = put("Iosnom", 23950 / R_ILIM ** 0.977, "%.0f", "mA IOS nom (eq. 2)")
I_OS_MAX = put("Iosmax", 22980 / (R_ILIM * 0.99) ** 0.94, "%.0f", "mA IOS max (eq. 1, R -1 %)")
put("Rilimmax", (25230 / I_LIM_MIN_REQ) ** (1 / 1.016) / 1.01, "%.0f", "kohm largest RILIM for the minimum")
put("Rdsls", 135, "%.0f", "mohm rDS(on) max")
put("Vdropls", 0.135 * I_LOAD_AUX, "%.0f", "mV drop at the AUX load")
put("Pshortls", V5_HI * I_OS_MAX / 1e3, "%.2f", "W in the switch, output shorted")
# U2 is the TPS62932 now (block 06, owner decision D3), rated 2 A; the +5V design current is block 06's. Both are read
# from calc/out/06_numbers.tex (build.sh runs block 06 first). Until 13 Dec 2026 this used the TPS62163's 1 A and an
# older 399 mA (review N4). _B6 is read at the top (rails).
I_U2 = put("Ifiverate", float(_B6["rlTpsIout"]), "%.0f", "A TPS62932 rating (block 06)")
put("Ifiveratema", I_U2 * 1e3, "%.0f", "mA same")
I5_B6 = put("Ifivesix", float(_B6["rlIfive"]), "%.0f", "mA +5V design current (block 06)")
I_AUX_B6 = put("Iauxsix", float(_B6["rlIaux"]), "%.0f", "mA AUX share of it (block 06)")
I_INT = put("Iinternal", I5_B6 - I_AUX_B6, "%.0f", "mA +5V internal load (block 06 design current less AUX)")
put("Iheadroom", I_U2 * 1e3 - I_INT - I_OS_MAX, "%.0f", "mA left on +5V with AUX at current limit")
put("CbypW", float(_B6["rlCbypFiveW"]), "%.0f", "nF C79 effective at 5.17 V worst (block 06 table)")
put("Cbyp", float(_B6["rlCbypFive"]), "%.1f", "nF C79 at 5.17 V, 25 C")
put("Dcsevnine", 1.862, "%.2f", "mm U9.1 to C79.1 (BOARD now)")
put("Dcthirteen", 31.707, "%.1f", "mm U9.1 to C13.1 (BOARD now)")
put("Dctwentyone", 33.536, "%.1f", "mm U9.1 to C21.1 (BOARD now)")
put("Lcsevenfive", 10.54, "%.1f", "mm of track PB1 to C75.1 through R80 (BOARD now, layout review F5)")

# =========================================================================== thermistors
section("thermistors")
R25 = put("Rntc", 10e3, "%.0f", "ohm R25")
B2550 = put("Bfifty", 3380, "%.0f", "K B25/50")
B2585 = put("Beightyfive", 3434, "%.0f", "K B25/85 typ")
B25100 = put("Bhundred", 3455, "%.0f", "K B25/100 typ")
RP = put("Rpull", 10e3, "%.0f", "ohm R33 / R79")
R80 = put("Reighty", 1e3, "%.0f", "ohm R80")
C_F = put("Cf", 100, "%.0f", "nF C32 / C75")
T0 = 273.15


def r_b(t, b):
    return R25 * math.exp(b * (1 / (t + T0) - 1 / (25 + T0)))


R50, R85, R100 = r_b(50, B2550), r_b(85, B2585), r_b(100, B25100)
put("Rfifty", R50, "%.0f", "ohm R(50)")
put("Reightyfiveval", R85, "%.0f", "ohm R(85) from B25/85")
put("Rhundredval", R100, "%.0f", "ohm R(100)")
# Steinhart-Hart through 25, 50, 100 C
pts = [(25, R25), (50, R50), (100, R100)]
A_ = np.array([[1, math.log(r), math.log(r) ** 3] for t, r in pts])
y_ = np.array([1 / (t + T0) for t, r in pts])
SHA, SHB, SHC = np.linalg.solve(A_, y_)


def t_of_r(r):
    lr = math.log(r)
    return 1 / (SHA + SHB * lr + SHC * lr ** 3) - T0


def r_of_t(t):
    lo, hi = 10.0, 1e7
    for _ in range(200):
        mid = math.sqrt(lo * hi)
        if t_of_r(mid) > t:
            lo = mid
        else:
            hi = mid
    return math.sqrt(lo * hi)


put("Shcheck", t_of_r(R85) - 85, "%+.2f", "K: SH fit at the B25/85 point")
NB = 4096


def code(r, rp=RP):
    return NB * r / (r + rp)


def slope(t, rp=RP):
    r = r_of_t(t)
    dr = (r_of_t(t + 0.01) - r_of_t(t - 0.01)) / 0.02
    return NB * rp / (r + rp) ** 2 * dr


for t, nm in ((25, "Twentyfive"), (80, "Eighty"), (100, "Hundred"), (140, "Fourty"), (-40, "Cold")):
    r = r_of_t(t)
    put("R" + nm, r, "%.0f", "ohm R(%d C)" % t)
    put("V" + nm, V3_NOM * r / (r + RP), "%.3f", "V at %d C" % t)
    put("C" + nm, code(r), "%.0f", "code at %d C" % t)
    put("S" + nm, -slope(t), "%.2f", "codes/K at %d C" % t)
    put("K" + nm, -1 / slope(t), "%.3f", "K/LSB at %d C" % t)
# tolerance at 100 C: R25 +/-1 %, B +/-1 %, Rp +/-1 %; read with nominal curve


def t_read(t, kr25, kb, krp):
    r = R25 * kr25 * math.exp(B25100 * kb * (1 / (t + T0) - 1 / (25 + T0)))
    x = r / (r + RP * krp)
    rr = x * RP / (1 - x)
    return t_of_r(rr)


errs = [t_read(100, a, b, c) - 100 for a in (0.99, 1.01) for b in (0.99, 1.01) for c in (0.99, 1.01)]
put("Errlo", min(errs), "%+.1f", "K at 100 C, tolerance corners")
put("Errhi", max(errs), "%+.1f", "K")
errs140 = [t_read(140, a, b, c) - 140 for a in (0.99, 1.01) for b in (0.99, 1.01) for c in (0.99, 1.01)]
put("Errfortyhi", max(abs(e) for e in errs140), "%.1f", "K at 140 C (same family ASSUMED)")
# self-heating (dissipation constant 1.0 mW/K unmounted, Murata NCU18 spec P2)
for t, nm in ((25, "Twentyfive"), (100, "Hundred")):
    r = r_of_t(t)
    p = V3_NOM ** 2 * r / (r + RP) ** 2
    put("Psh" + nm, p * 1e3, "%.3f", "mW at %d C" % t)
    put("Dtsh" + nm, p * 1e3 / 1.0, "%.2f", "K self-heating at %d C" % t)
# source impedance, filter, ADC charge sharing
for t, nm in ((25, "Twentyfive"), (100, "Hundred"), (140, "Fourty")):
    r = r_of_t(t)
    rth = RP * r / (RP + r)
    put("Rth" + nm, rth, "%.0f", "ohm FET-channel source R at %d C" % t)
    put("Rthm" + nm, rth + R80, "%.0f", "ohm motor channel at %d C" % t)
    put("Fc" + nm, 1 / (2 * math.pi * rth * C_F * 1e-9), "%.0f", "Hz corner FET channel %d C" % t)
RTH_MAX = put("Rthmax", RP / 2, "%.0f", "ohm max (R = Rp)")
RTHM_MAX = put("Rthmmax", RP / 2 + R80, "%.0f", "ohm max motor channel")
put("Tauf", RTH_MAX * C_F * 1e-9 * 1e3, "%.2f", "ms tau max")
put("Fcmin", 1 / (2 * math.pi * RTH_MAX * C_F * 1e-9), "%.0f", "Hz lowest corner")
put("Attfifty", -20 * math.log10(1 / (2 * math.pi * 50e3 * RTH_MAX * C_F * 1e-9)), "%.0f", "dB attenuation at 50 kHz, worst")
CADC = put("Cadc", 5, "%.0f", "pF STM32 CADC (DS13122 Table 60)")
LSB = V3_NOM / NB
put("Lsb", LSB * 1e3, "%.2f", "mV LSB")
put("Dvshare", V3_NOM * CADC / (C_F * 1e3) * 1e3, "%.3f", "mV per-sample charge-share step")
put("Dvsharelsb", V3_NOM * CADC / (C_F * 1e3) / LSB, "%.2f", "LSB")
for fs, nm in ((1e3, "One"), (50e3, "Fifty")):
    dv = fs * CADC * 1e-12 * V3_NOM * RTHM_MAX
    put("Dvavg" + nm, dv * 1e3, "%.2f", "mV average-current error at %g Hz" % fs)
    put("Dvavglsb" + nm, dv / LSB, "%.1f", "LSB")
put("Rain", 50, "%.0f", "kohm STM32 RAIN max")
put("Intcfault", (V_BUS_MAX - (V3_HI + 0.3)) / R80 * 1e3, "%.0f", "mA into PB1 if 60 V reaches J5")
# coupling of TEMP_FET over phase copper (review finding 14)
EPS = 8.854e-12 * 4.3
FR = 2.0
put("Eps", 4.3, "%.1f", "er ASSUMED")
put("Fringe", FR, "%.0f", "fringe factor ASSUMED")
C_TF = put("Ctf", FR * EPS * 0.2e-3 * 18.8e-3 / 0.2e-3 * 1e12, "%.2f", "pF TEMP_FET over phase copper (18.8 mm, 0.2 mm)")
DV_TF = put("Dvtf", C_TF * 1e-12 * V_BUS_MAX / (C_F * 1e-9) * 1e3, "%.2f", "mV step per phase edge on C32")
put("Dvtflsb", DV_TF * 1e-3 / LSB, "%.1f", "LSB")
put("Dvtfk", DV_TF * 1e-3 / LSB / -slope(100), "%.2f", "K at 100 C")
L_CLV = put("Lclvbus", 14.8 + 1.4, "%.1f", "mm CANL over VBUS (In3 14.8 + B.Cu 1.4, BOARD)")
C_CL = put("Ccl", FR * EPS * 0.2e-3 * L_CLV * 1e-3 / 0.2e-3 * 1e12, "%.2f", "pF CANL over VBUS")
put("Vclcoup", ZODD2 * C_CL * 1e-12 * 1e9, "%.3f", "V on CANL per V/ns of VBUS slew")
put("Vitmin", 0.5, "%.1f", "V TCAN VIT min")
C_IN = put("Cinhb", FR * EPS * 0.15e-3 * 16e-3 / 0.2e-3 * 1e12, "%.2f", "pF INHB under CAN_TERM_EN")
put("Vterm", ROUT * C_IN * 1e-12 * (3.3 / 2e-9), "%.3f", "V glitch on CAN_TERM_EN, 3.3 V in 2 ns")
# ground pad distances (BOARD, KiCad python) for finding 15
for nm, v in (("Gusixtwo", 3.47), ("Gusixeight", 4.51), ("Gcseventy", 3.61), ("Gueighttwo", 3.53),
              ("Guseven", 1.69), ("Gcsevenfive", 5.26)):
    put(nm, v, "%.2f", "mm to nearest GND via")
L_PER_MM = 0.5
put("Lgnd", 3.47 * L_PER_MM, "%.1f", "nH U6 ground path ASSUMED 0.5 nH/mm")
put("Vgnd", 3.47 * L_PER_MM * 1e-9 * ICC_DOM50 * 1e-3 / 28e-9 * 1e3, "%.0f", "mV bounce on a dominant edge")
put("Viaclr", 0.150, "%.3f", "mm CANL via to VBUS on F.Cu and In4")
put("Clrbtwo", RD["clr_B2_mm"], "%.1f", "mm IPC B2")
put("Clrbfour", RD["clr_B4_mm"], "%.2f", "mm IPC B4")
put("Lcanh", 51.3, "%.1f", "mm CANH on In2")
put("Lcanl", 57.8, "%.1f", "mm CANL on In3")
# ---- CAN layout, the board now (hardware/better-md80.kicad_pcb after change list sec. 11 and the 13 Dec 2026 fixes;
# KiCad python, read-only, 13 Dec 2026). The CANL via at (137.9, 103.5) and the CANL run on In3 above are as found;
# neither exists now. CANH and CANL run together on In2, 0.20 mm wide, between In1 GND and In3 GND.
put("Clrbone", RD["clr_B1_mm"], "%.1f", "mm IPC B1 (inner layers)")
put("Viaclrnowout", 1.537, "%.2f", "mm CANL via (133.4, 97.3) to VBUS copper, outer layers")
put("Viaclrnowin", 0.200, "%.2f", "mm same via to the In4 VBUS pour")
put("Viaclrnowtwo", 11.07, "%.1f", "mm CANL via (157.75, 85.235) to VBUS copper, all layers")
put("Lcanhnow", 56.74, "%.1f", "mm CANH on In2 (plus 11.68 on B.Cu)")
put("Lcanlnow", 58.17, "%.1f", "mm CANL on In2 (plus 10.77 on B.Cu)")
# differential impedance of the In2 pair, IPC-2141 asymmetric stripline (layout review S7.3): w 0.20, t 0.07 (2 oz),
# H1 0.20 mm to In1, H2 0.36 mm to In3, er 4.5 (tools/stackup.py); Zdiff = 2 Z0 (1 - 0.374 exp(-2.9 s / B)), with B the
# plane spacing H1 + t + H2. Accuracy of the formulas about +/-15 % (ASSUMED). s: the pair's edge gaps on In2.
W_C, T_C, H1_C, H2_C, ER_C = 0.20, 0.07, 0.20, 0.36, 4.5
put("Wcan", W_C, "%.2f", "mm CAN track width"); put("Hcanone", H1_C, "%.2f", "mm In2 to In1")
put("Hcantwo", H2_C, "%.2f", "mm In2 to In3")
Z0_C = put("Zocan", 80 / math.sqrt(ER_C) * math.log(1.9 * (2 * H1_C + T_C) / (0.8 * W_C + T_C)) * (1 - H1_C / (4 * H2_C)),
           "%.0f", "ohm single-ended, In2")
for s_, nm in ((0.45, "Wide"), (0.25, "Narrow")):
    put("Zdiff" + nm, 2 * Z0_C * (1 - 0.374 * math.exp(-2.9 * s_ / (H1_C + T_C + H2_C))), "%.0f",
        "ohm differential at s = %.2f mm" % s_)
put("Tdcan", 58.17 * math.sqrt(ER_C) / 299.792458, "%.2f", "ns delay of the In2 run (er 4.5)")
put("Konexnow", 133.4, "%.1f", "K1 x on the board now (B.Cu)")
put("Koneynow", 91.8, "%.1f", "K1 y")

# NTC plot
ts = np.linspace(-40, 150, 191)
codes = np.array([code(r_of_t(t)) for t in ts])
kpl = np.array([-1 / slope(t) for t in ts])
fig, ax = plt.subplots(1, 2, figsize=(7.2, 3.0))
ax[0].plot(ts, codes, color="#2a6fb0", lw=2)
ax[0].axhline(4095, color="#b03030", lw=1, ls="--")
ax[0].text(-35, 3850, "open NTC: 4095", fontsize=7, color="#b03030")
ax[0].axhline(0, color="#b03030", lw=1, ls="--")
ax[0].text(60, 120, "shorted NTC: 0", fontsize=7, color="#b03030")
for t in (100, 140):
    ax[0].axvline(t, color="#888888", lw=0.8)
ax[0].set_xlabel("NTC temperature (C)")
ax[0].set_ylabel("ADC code (12 bit, ratiometric)")
ax[0].grid(alpha=0.3)
ax[1].plot(ts, kpl, color="#2a6fb0", lw=2)
for t in (100, 140):
    ax[1].axvline(t, color="#888888", lw=0.8)
ax[1].set_xlabel("NTC temperature (C)")
ax[1].set_ylabel("resolution (K per LSB)")
ax[1].set_ylim(0, None)
ax[1].grid(alpha=0.3)
fig.tight_layout()
fig.savefig(os.path.join(FIG, "08_ntc.png"), dpi=200, facecolor="white")
plt.close(fig)

# =========================================================================== stock (DigiKey API, 11 Dec 2026)
section("stock, DigiKey 11 Dec 2026")
for nm, v in (("Skone", 7032), ("Sdseventy", 4644), ("Sthone", 412654), ("Sltwo", 9648), ("Sreseventy", 84903),
              ("Sresevone", 52661), ("Sbias", 185881), ("Srilim", 2557659), ("Srsep", 7706), ("Saux", 84903),
              ("Srseventhree", 845091), ("Scpcold", 128328), ("Sthold", 153037), ("Spesdold", 0)):
    put(nm, "{:,}".format(v), "%s", "units")

with open(os.path.join(OUTD, "08_numbers.tex"), "w", encoding="utf-8") as f:
    f.write("% written by docs/design/calc/b08_interfaces.py; do not edit\n")
    for k, v in M.items():
        f.write("\\newcommand{\\io%s}{%s}\n" % (k, v.replace("%", "\\%")))
print("\nwrote", len(M), "macros")
