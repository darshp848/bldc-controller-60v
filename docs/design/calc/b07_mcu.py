"""Block 07: STM32G491 MCU (U5). Supply and decoupling, ADC reference, HSE crystal, PLL, reset and boot, GPIO
currents, ADC channels and sampling, UCPD dead-battery pull-downs, temperature grade, SWD.

Run: python -X utf8 docs/design/calc/b07_mcu.py
Prints every number and writes calc/out/07_numbers.tex (macros \\mc...), plus tex/fig/07_*.png plots.
Board values are read from tools/design.py (parts, values, MPNs, nets). Copper distances were measured from
hardware/better-md80.kicad_pcb (main @ 85cb311) with KiCad 10 pcbnew and are typed below as BOARD inputs.
"""
import importlib.util
import json
import math
import os
import re

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
OUTD = os.path.join(HERE, "out")
FIGD = os.path.normpath(os.path.join(HERE, "..", "tex", "fig"))
os.makedirs(FIGD, exist_ok=True)

REQ = json.load(open(os.path.join(OUTD, "requirements.json")))
RI = REQ["inputs"]

# --------------------------------------------------------------------------- design.py (BOARD)
DPATH = os.path.join(ROOT, "tools", "design.py")
spec = importlib.util.spec_from_file_location("design", DPATH)
design = importlib.util.module_from_spec(spec)
spec.loader.exec_module(design)
PARTS = {p.ref: p for s in design.SHEETS for p in s["parts"]}
DLINES = open(DPATH, encoding="utf-8").read().splitlines()


def line_of(ref):
    pat = re.compile(r'\(\s*"%s"\s*,' % re.escape(ref))
    for i, s in enumerate(DLINES):
        if pat.search(s):
            return i + 1
    raise KeyError(ref)


OUT = {}
WORDS = "Zero One Two Three Four Five Six Seven Eight Nine".split()


def w(s):
    """digits to words so macro names are letters only"""
    return "".join(WORDS[int(c)] if c.isdigit() else c for c in s)


def put(name, value, fmt="%s", label=""):
    name = "mc" + w(name)
    assert re.fullmatch(r"[A-Za-z]+", name), name
    txt = fmt % value if not isinstance(value, str) else value
    OUT[name] = txt
    print("%-34s %-14s %s" % (name, txt, label))
    return value


def val(ref):
    return PARTS[ref].value


def si(s):
    """'100n' -> 1e-7, '4.7u' -> 4.7e-6, '12p' -> 1.2e-11, '1k' -> 1e3, '10k' -> 1e4"""
    s = s.split()[0]
    m = re.fullmatch(r"([0-9.]+)([pnumkM]?)", s)
    k = dict(p=1e-12, n=1e-9, u=1e-6, m=1e-3, k=1e3, M=1e6).get(m.group(2), 1.0)
    return float(m.group(1)) * k


print("=== board parts (tools/design.py)")
for ref in ["U5", "C60", "C61", "C62", "C63", "C64", "C65", "C66", "C16", "C17", "C47", "C67", "R60", "Y1", "C68",
            "C69", "J6", "R61", "D60", "R62", "D61", "R42", "R1", "R2", "C4", "R33", "TH1", "C32", "R79", "R80", "C75",
            "C48", "C50", "FB1", "U3", "C15", "U4"]:
    put("Ln" + ref, line_of(ref), "%d", "design.py line of %s (%s, %s)" % (ref, val(ref), PARTS[ref].mpn))
put("LnPins", [i + 1 for i, s in enumerate(DLINES) if s.startswith("mcu_pins")][0], "%d", "design.py mcu_pins")

# --------------------------------------------------------------------------- 1. supply rail
V_NOM = 3.3
ACC_85 = 0.01           # TLV755P output accuracy, -40..85 C TJ, DBV (TI SBVS320D sec. 5.5, p.5)
ACC_FULL = 0.015        # same, full TJ range
VDD_MIN = V_NOM * (1 - ACC_FULL)
VDD_MAX = V_NOM * (1 + ACC_FULL)
print("=== supply")
put("VddMin", VDD_MIN, "%.2f", "V, +3V3 low (TLV755P -1.5 %)")
put("VddMax", VDD_MAX, "%.2f", "V, +3V3 high (+1.5 %)")
put("AccEightyfive", ACC_85 * 100, "%.1f", "% TLV755P to 85 C")
put("AccFull", ACC_FULL * 100, "%.1f", "% TLV755P full range")

# --------------------------------------------------------------------------- 2. decoupling
print("=== decoupling values vs DS13122 Figure 16")
C100 = 100e-9
vdd_caps = ["C60", "C61", "C62", "C63"]
n_vdd_pins = 3          # LQFP48 VDD pins 24, 36, 48 (DS13122 Table 12)
n_100n = sum(1 for r in vdd_caps if math.isclose(si(val(r)), C100, rel_tol=1e-6))
put("NVddPins", n_vdd_pins, "%d", "VDD pins on LQFP48 (+ VBAT tied to VDD)")
put("NHundredN", n_100n, "%d", "100 nF on +3V3 at U5 (C60-C63)")
put("Bulk", si(val("C64")) * 1e6, "%.1f", "uF C64")
cdda = si(val("C65")) + si(val("C16"))
cddahf = si(val("C66")) + si(val("C17"))
put("CddaBulk", cdda * 1e6, "%.1f", "uF on +3V3A: C65 + C16")
put("CddaHf", cddahf * 1e9, "%.0f", "nF on +3V3A: C66 + C17")
need_bulk = 1e-6 + 1e-6     # VDDA 1 uF + VREF+ 1 uF (Figure 16)
need_hf = 10e-9 + 100e-9    # VDDA 10 nF + VREF+ 100 nF
put("NeedDdaBulk", need_bulk * 1e6, "%.1f", "uF Figure 16 VDDA+VREF+")
put("NeedDdaHf", need_hf * 1e9, "%.0f", "nF Figure 16 VDDA+VREF+")

# routed distances (BOARD, KiCad 10 pcbnew shortest copper track path, pad centre to pad centre)
ROUTE = [  # pin, net, cap, direct mm, routed mm, vias
    (24, "VDD", "C61", 4.78, 4.87, 0),
    (36, "VDD", "C60", 0.97, 5.17, 2),
    (36, "VDD", "C64", 2.68, 3.70, 2),
    (48, "VDD", "C62", 1.00, 2.67, 2),
    (1, "VBAT", "C62", 2.27, 5.32, 2),
    (21, "VDDA", "C17", 4.76, 4.48, 0),
    (21, "VDDA", "C65", 4.85, 5.48, 0),
    (20, "VREF+", "C66", 4.97, 6.48, 0),
    # C67: the board now (C67 moved next to pin 7 as this note asked; KiCad pad centres, route 1.1375 F.Cu + 0.3536 +
    # 1.48 + 0.2404 mm through one via; layout review F11, re-measured 13 Dec 2026). As found: C67_AS_FOUND below.
    (7, "NRST", "C67", 2.031, 3.211, 1),
]
C67_AS_FOUND = (18.67, 23.32, 4)   # BOARD at 85cb311: C67 by J6, direct mm, routed mm, vias
put("DirAFCSixSeven", C67_AS_FOUND[0], "%.2f", "mm U5.7-C67 as found")
put("RtAFCSixSeven", C67_AS_FOUND[1], "%.2f", "mm routed as found")
put("NvAFCSixSeven", C67_AS_FOUND[2], "%d", "vias as found")
put("DirPinSevenJSix", 16.23, "%.1f", "mm U5.7 to J6.3 (NRST), straight line, board now")
# microstrip over In1 GND: F.Cu to In1 is 0.2 mm FR4 (er 4.5) in the board stack-up
H = 0.2e-3
ER = 4.5
C0L = 299792458.0


def microstrip(wd, h=H, er=ER):
    """Hammerstad, w/h <= 1: returns Z0 (ohm), eps_eff, L' (H/m), C' (F/m)"""
    u = wd / h
    ee = (er + 1) / 2 + (er - 1) / 2 * ((1 + 12 / u) ** -0.5 + 0.04 * (1 - u) ** 2)
    z0 = 60 / math.sqrt(ee) * math.log(8 / u + u / 4)
    return z0, ee, z0 * math.sqrt(ee) / C0L, math.sqrt(ee) / (C0L * z0)


z25, ee25, L25, C25 = microstrip(0.25e-3)
z15, ee15, L15, C15_ = microstrip(0.15e-3)
z30, ee30, L30, C30 = microstrip(0.30e-3)
put("Zzerotwofive", z25, "%.0f", "ohm microstrip w 0.25 h 0.2")
put("Eefftwofive", ee25, "%.2f", "eps_eff w 0.25")
put("Lptwofive", L25 * 1e6, "%.2f", "nH/mm w 0.25")      # H/m * 1e6 = nH/mm
put("Lponefive", L15 * 1e6, "%.2f", "nH/mm w 0.15")
put("Lpthreezero", L30 * 1e6, "%.2f", "nH/mm w 0.30")
ESL = 0.5e-9            # ASSUMED mounted ESL of a 0402 MLCC (no ESL in the GRM155 / Cal-Chip pages used)
put("Esl", ESL * 1e9, "%.1f", "nH ASSUMED 0402 mounted ESL")
L_LIM = 2 * ESL
LEN_LIM = L_LIM / L25 * 1e3
put("LLim", L_LIM * 1e9, "%.1f", "nH criterion: track <= 2 x ESL")
put("LenLim", LEN_LIM, "%.1f", "mm track length at that inductance")
F_EVAL = 160e6
put("FEval", F_EVAL / 1e6, "%.0f", "MHz SYSCLK, impedance evaluated here")
rows = []
for pin, func, cap, dd, rt, nv in ROUTE:
    key = "Pin%d%s" % (pin, cap)
    Lt = L25 * rt * 1e-3
    c = si(val(cap))
    f0a = 1 / (2 * math.pi * math.sqrt(ESL * c))
    f0b = 1 / (2 * math.pi * math.sqrt((ESL + Lt) * c))
    za = 2 * math.pi * F_EVAL * ESL
    zb = 2 * math.pi * F_EVAL * (ESL + Lt)
    put("Dir" + key, dd, "%.2f", "mm direct U5.%d-%s" % (pin, cap))
    put("Rt" + key, rt, "%.2f", "mm routed")
    put("Nv" + key, nv, "%d", "vias")
    put("Lt" + key, Lt * 1e9, "%.1f", "nH track")
    put("Fo" + key, f0b / 1e6, "%.1f", "MHz series resonance with track")
    put("Zh" + key, zb, "%.1f", "ohm at 160 MHz with track")
    rows.append((pin, func, cap, dd, rt, nv, Lt, f0a, f0b, za, zb))
put("FoBare", 1 / (2 * math.pi * math.sqrt(ESL * C100)) / 1e6, "%.1f", "MHz 100 nF + ESL alone")
put("ZhBare", 2 * math.pi * F_EVAL * ESL, "%.2f", "ohm 0.5 nH at 160 MHz")
# GND side (BOARD): U5 GND pins to nearest GND via, centre distance (mm)
GV = {19: 1.61, 23: 1.82, 35: 2.18, 47: 2.45}
for k, v in GV.items():
    put("GndVia%d" % k, v, "%.2f", "mm U5.%d to nearest GND via" % k)
for cap, v in (("C61", 0.67), ("C60", 1.46), ("C17", 0.74), ("C62", 0.68), ("C66", 0.78), ("C65", 1.10),
               ("C67", 2.20)):        # C67: board now, after the move (0.88 mm as found by J6)
    put("CapVia" + cap, v, "%.2f", "mm %s GND pad to nearest GND via" % cap)

# impedance plot: 100 nF + ESL alone vs with the C61 track
fr = [10 ** (5 + i * 0.01) for i in range(int(4.0 / 0.01) + 1)]
plt.figure(figsize=(6.4, 3.4))
for lab, Lx, ls in (("100 nF, 0.5 nH ESL (cap at the pin)", ESL, "-"),
                    ("+ C61 track to U5.24 (%.1f nH)" % (L25 * 4.87e-3 * 1e9), ESL + L25 * 4.87e-3, "--"),
                    ("+ C60 track to U5.36 (%.1f nH, plus 2 vias not counted)" % (L25 * 5.17e-3 * 1e9),
                     ESL + L25 * 5.17e-3, ":")):
    z = [abs(complex(0.01, 2 * math.pi * f * Lx - 1 / (2 * math.pi * f * C100))) for f in fr]
    plt.loglog([f / 1e6 for f in fr], z, ls, label=lab)
plt.axvline(160, color="0.6", lw=0.8)
plt.text(165, 0.03, "160 MHz", fontsize=8, color="0.4")
plt.xlabel("frequency (MHz)")
plt.ylabel("|Z| of the decoupling path (ohm)")
plt.grid(True, which="both", lw=0.3)
plt.legend(fontsize=7, loc="upper center")
plt.ylim(0.01, 100)
plt.tight_layout()
plt.savefig(os.path.join(FIGD, "07_decoupling_z.png"), dpi=200)
plt.close()

# --------------------------------------------------------------------------- 3. ADC reference
print("=== ADC reference = +3V3A")
NBIT = 12
lsb = V_NOM / 2 ** NBIT
put("Lsb", lsb * 1e3, "%.3f", "mV per LSB at 3.3 V")
put("RefErrFull", ACC_FULL * 100, "%.1f", "% VREF+ error, TLV755P full range")
put("RefErrMv", ACC_FULL * V_NOM * 1e3, "%.0f", "mV")
# VBUS reading error from VREF+ alone (absolute channel)
put("VbusRefErr", ACC_FULL * 60, "%.2f", "V error at 60 V bus from VREF+ alone")
# VREFINT-based correction (DS13122 Tables 6 and 20)
CAL_ERR = 0.010 / 3.0
TC = 50e-6
T_CAL = 30.0
T_HI = 105.0
VC = 1200e-6
corr = CAL_ERR + TC * (T_HI - T_CAL) + VC * (VDD_MAX - 3.0)
put("CalErr", CAL_ERR * 100, "%.2f", "% VREFINT_CAL measured at VREF+ = 3.0 V +-10 mV")
put("TcErr", TC * (T_HI - T_CAL) * 100, "%.2f", "% VREFINT tempco 50 ppm/K max over 30->105 C")
put("VcErr", VC * (VDD_MAX - 3.0) * 100, "%.3f", "% VREFINT VDD coefficient 1200 ppm/V max, 3.0->3.35 V")
put("CorrErr", corr * 100, "%.2f", "% VREF+ known to this after VREFINT correction (linear sum)")
ET = 6.9   # LSB total unadjusted error, single-ended, DS13122 Table 62
put("Et", ET, "%.1f", "LSB ADC TUE max, Table 62")
put("EtPct", ET / 4096 * 100, "%.2f", "% of full scale")
# FB1 drop: BLM18PG221SN1D DC resistance, +3V3A load (block 06)
put("FbDrop", 0.10 * 5e-3 * 1e3, "%.1f", "mV FB1 drop: DCR 100 mohm max x 5 mA (load ASSUMED; block 06 owns it)")

# --------------------------------------------------------------------------- 4. HSE crystal and PLL
print("=== HSE")
F_X = 8e6
ESR = 400.0         # ECX-32, 8.000-9.999 MHz, max (ECS ECX-32 datasheet p.1)
C0X = 5e-12         # shunt capacitance max
CLX = 10e-12        # load capacitance in the P/N ECS-80-10-33-CGN-TR3
DLX = 100e-6        # drive level max
C68 = si(val("C68"))
CTOL = 0.05         # GRM1555C1H120JA01D: J = +-5 %
CIO = 5e-12         # DS13122 Table 53, I/O pin capacitance typ
CIO_TOL = 1e-12     # ASSUMED: only a typical is given
LEN_IN, LEN_OUT = 7.42e-3, 7.87e-3      # BOARD: HSE_IN / HSE_OUT copper length (mm -> m)
C_VIA = 0.4e-12     # ASSUMED, one 0.45 mm via F.Cu -> B.Cu
C_PADS = 0.3e-12    # ASSUMED, cap + crystal pads
_, _, _, Cp15 = microstrip(0.15e-3)
_, _, _, Cp20 = microstrip(0.20e-3)
Cpm = (Cp15 + Cp20) / 2
put("Cpm", Cpm * 1e12 * 1e-3, "%.3f", "pF/mm microstrip w 0.15-0.2, h 0.2")
put("LenIn", LEN_IN * 1e3, "%.2f", "mm HSE_IN")
put("LenOut", LEN_OUT * 1e3, "%.2f", "mm HSE_OUT")
Ctr = Cpm * (LEN_IN + LEN_OUT) / 2
put("Ctr", Ctr * 1e12, "%.2f", "pF trace per side (mean)")
Cp_nom = CIO + Ctr + C_VIA + C_PADS
Cp_min = Cp_nom - CIO_TOL
Cp_max = Cp_nom + CIO_TOL
put("CpNom", Cp_nom * 1e12, "%.1f", "pF per-pin stray (pin + trace + via + pads)")
put("CpMin", Cp_min * 1e12, "%.1f", "pF")
put("CpMax", Cp_max * 1e12, "%.1f", "pF")
put("CLoad", C68 * 1e12, "%.0f", "pF C68 = C69")
CL_nom = (C68 + Cp_nom) / 2
CL_min = (C68 * (1 - CTOL) + Cp_min) / 2
CL_max = (C68 * (1 + CTOL) + Cp_max) / 2
put("ClNom", CL_nom * 1e12, "%.1f", "pF CL seen by Y1")
put("ClMin", CL_min * 1e12, "%.1f", "pF")
put("ClMax", CL_max * 1e12, "%.1f", "pF")
put("CsEq", Cp_nom / 2 * 1e12, "%.1f", "pF equivalent AN2867 Cs (= Cp/2 for equal sides)")
put("ClDelta", (CL_nom - CLX) * 1e12, "%.1f", "pF CL error, nominal")
C_ideal = 2 * CLX - Cp_nom
put("CIdeal", C_ideal * 1e12, "%.1f", "pF load cap that would give CL = 10 pF")
gmcrit = 4 * ESR * (2 * math.pi * F_X) ** 2 * (C0X + CLX) ** 2
gmcrit_b = 4 * ESR * (2 * math.pi * F_X) ** 2 * (C0X + max(CLX, CL_max)) ** 2
GM_CRIT_MAX = 1.5e-3     # DS13122 Table 40 'Gm maximum critical crystal transconductance'
GM_MIN = 7.5e-3          # AN2867 Rev 25 Table 6, G0/G4 HSE gm(min)
put("Gmcrit", gmcrit * 1e3, "%.2f", "mA/V crystal gmcrit (ESR 400, C0 5, CL 10)")
put("GmcritB", gmcrit_b * 1e3, "%.2f", "mA/V with CL = max(10, board CL max)")
put("GmRatio", GM_CRIT_MAX / gmcrit, "%.2f", "Gm_crit_max / gmcrit")
put("GainMargin", GM_MIN / gmcrit, "%.1f", "AN2867 gain margin gm/gmcrit (>= 5)")
put("EsrMax", GM_CRIT_MAX / (4 * (2 * math.pi * F_X) ** 2 * (C0X + CLX) ** 2), "%.0f",
    "ohm largest ESR that still meets Gm_crit_max")
Ctot = C68 * (1 + CTOL) + Cp_max
DL_rail = ESR / 2 * (math.pi * F_X * VDD_MAX * Ctot) ** 2
VPP_LIM = math.sqrt(2 * DLX / ESR) / (math.pi * F_X * Ctot)
put("Ctot", Ctot * 1e12, "%.1f", "pF at OSC_IN (C68 max + Cp max), AN2867 Ctot")
put("DlRail", DL_rail * 1e6, "%.0f", "uW drive level if OSC_IN swings VDD p-p, ESR max")
put("VppLim", VPP_LIM, "%.2f", "V p-p at OSC_IN for 100 uW at ESR 400 ohm")
put("VppLimHundred", math.sqrt(2 * DLX / 100) / (math.pi * F_X * Ctot), "%.2f", "V p-p limit if ESR 100 ohm")
put("Dlx", DLX * 1e6, "%.0f", "uW ECX-32 max")
# frequency budget (ppm), ECS-80-10-33-CGN-TR3: C = +-10 ppm tolerance, G = +-30 ppm stability, aging +-5 ppm/yr
put("PpmTol", 10, "%d", "ppm tolerance")
put("PpmStab", 30, "%d", "ppm stability -40..85 C")
put("PpmAge", 5, "%d", "ppm aging first year")
# PLL
print("=== PLL")
M, N, R, Q = 2, 80, 2, 4
fin = F_X / M
vco = fin * N
sys_ = vco / R
fq = vco / Q
put("PllM", M, "%d")
put("PllN", N, "%d")
put("PllR", R, "%d")
put("PllQ", Q, "%d")
put("PllIn", fin / 1e6, "%.0f", "MHz (2.66-16)")
put("Vco", vco / 1e6, "%.0f", "MHz (96-344)")
put("Sysclk", sys_ / 1e6, "%.0f", "MHz (<= 170)")
put("Fdcan", fq / 1e6, "%.0f", "MHz FDCAN kernel clock")
rates = [1e6, 2e6, 5e6, 8e6]
put("TqEight", fq / 8e6, "%.0f", "time quanta per bit at 8 Mbit/s, 80 MHz")
alt_q = 340e6 / 4
put("FdcanAlt", alt_q / 1e6, "%.0f", "MHz FDCAN with VCO 340 (SYSCLK 170)")
put("TqEightAlt", alt_q / 8e6, "%.3f", "tq per bit at 8 Mbit/s, 85 MHz")
put("TqTwoAlt", alt_q / 2e6, "%.1f", "tq per bit at 2 Mbit/s, 85 MHz")
for r_ in rates:
    put("Tq%dM" % int(r_ / 1e6), fq / r_, "%.0f", "tq/bit at %d Mbit/s" % (r_ / 1e6))
FPWM = RI["f_pwm"]["value"]
ARR = sys_ / (2 * FPWM)
put("Fpwm", FPWM / 1e3, "%.0f", "kHz PWM (requirements.json)")
put("Arr", ARR, "%.0f", "TIM1 ARR, centre-aligned")
put("TickNs", 1e9 / sys_, "%.2f", "ns per TIM1 count")
FADC = sys_ / 4
put("Fadc", FADC / 1e6, "%.0f", "MHz ADC clock HCLK/4 (<= 52 MHz all-ADC, VDDA >= 2.7 V)")

# --------------------------------------------------------------------------- 5. reset and boot
print("=== reset")
RPU = (25e3, 40e3, 55e3)     # DS13122 Table 57
C67 = si(val("C67"))
CT = 0.10                    # GRM155R71C104KA88J: K = +-10 %
VIL_F, VIH_F = 0.3, 0.7
taus = [r * C67 for r in RPU]
put("TauTyp", taus[1] * 1e3, "%.1f", "ms RPU typ x C67")
trise = [r * c * math.log(1 / (1 - VIH_F)) for r, c in ((RPU[0], C67 * (1 - CT)), (RPU[1], C67),
                                                       (RPU[2], C67 * (1 + CT)))]
put("TriseMin", trise[0] * 1e3, "%.1f", "ms NRST release after POR, min")
put("TriseTyp", trise[1] * 1e3, "%.1f", "ms typ")
put("TriseMax", trise[2] * 1e3, "%.1f", "ms max")
T_PULSE = 20e-6              # RM0440 p.270 minimum internal reset pulse on NRST
R_PD_MAX = T_PULSE / (C67 * (1 + CT) * math.log(1 / VIL_F))
put("RpdMax", R_PD_MAX, "%.0f", "ohm pull-down needed to bring C67 below VIL in 20 us")
put("BootV", 10e3 * 100e-9 * 1e3, "%.1f", "mV on BOOT0 with 100 nA leakage through R60 (Ilkg ASSUMED 100 nA)")
put("BootVil", 0.3 * VDD_MIN, "%.2f", "V VIL 0.3 VDD")

# --------------------------------------------------------------------------- 6. GPIO currents
print("=== LEDs and PC13-PC15")
RTOL = 0.01
R61 = si(val("R61"))
# R62: the LED rows and the 3 mA sum are worked "as found" with R62 = 1 k (BOARD at 85cb311), the value this note
# changed; design.py now holds the 1.5 k it asked for (R62N below). Until 13 Dec 2026 this line read design.py, so the
# "as found" rows silently showed the 1.5 k currents (review N4).
R62 = 1e3
R62N = si(val("R62"))
assert R62N == 1.5e3, R62N
put("RSixTwoAF", R62 / 1e3, "%.0f", "kohm R62 as found")
put("RSixTwoNow", R62N / 1e3, "%.1f", "kohm R62 in design.py")
RON = 0.4 / 8e-3             # pin NMOS, from VOL <= 0.4 V at 8 mA (DS13122 Table 54)
VF = {"G": (2.2, 2.65, 3.1), "R": (1.5, 1.75, 2.1)}    # Kingbright, at 2 mA, 25 C
put("Ron", RON, "%.0f", "ohm pin, max, from VOL 0.4 V at 8 mA")


def led(vf, r):
    imax = (VDD_MAX - vf[0]) / (r * (1 - RTOL))
    ityp = (V_NOM - vf[1]) / r
    imin = max(0.0, (VDD_MIN - vf[2]) / (r * (1 + RTOL) + RON))
    return imin, ityp, imax


g = led(VF["G"], R61)
rr = led(VF["R"], R62)
for nm, t in (("Grn", g), ("Red", rr)):
    put("I%sMin" % nm, t[0] * 1e3, "%.2f", "mA")
    put("I%sTyp" % nm, t[1] * 1e3, "%.2f", "mA")
    put("I%sMax" % nm, t[2] * 1e3, "%.2f", "mA")
R42 = si(val("R42"))
I_R42 = VDD_MAX / (R42 * (1 - RTOL))
I_EN = 70e-6 * VDD_MAX / 5.0    # DRV8353F IIH 70 uA max at 5 V, scaled (resistive 100 k pull-down)
put("IRFortytwo", I_R42 * 1e6, "%.0f", "uA PC15 into R42")
put("IEn", I_EN * 1e6, "%.0f", "uA PC15 into DRV ENABLE")
I_PC15 = I_R42 + I_EN
put("IPcFifteen", I_PC15 * 1e6, "%.0f", "uA PC15 source")
put("IPcFifteenMa", I_PC15 * 1e3, "%.2f", "mA PC15 source")
put("IRd", V_NOM / 5.1e3 * 1e3, "%.2f", "mA into a 5.1k UCPD Rd at 3.3 V (DS Table 12 note 5)")
SUM_MAX = g[2] + rr[2] + I_PC15
SUM_TYP = g[1] + rr[1] + I_PC15
put("SumMax", SUM_MAX * 1e3, "%.2f", "mA PC13+PC14+PC15 worst")
put("SumTyp", SUM_TYP * 1e3, "%.2f", "mA typ")
put("SwLim", 3.0, "%.0f", "mA power switch (DS13122 Table 12 note 2)")
rn = led(VF["R"], R62N)
put("RedNewMin", rn[0] * 1e3, "%.2f", "mA red with 1.5k")
put("RedNewTyp", rn[1] * 1e3, "%.2f", "mA")
put("RedNewMax", rn[2] * 1e3, "%.2f", "mA")
put("SumNewMax", (g[2] + rn[2] + I_PC15) * 1e3, "%.2f", "mA sum with R62 = 1.5k")
put("VohPc", VDD_MIN - 0.45, "%.2f", "V PC15 high, min (VDD - 0.45 V at 4 mA, Table 54)")
# brightness: Iv min at 2 mA scaled linearly with current (rough)
put("IvGrnMin", 250 * g[0] / 2e-3, "%.0f", "mcd green at its min current, Iv(2 mA) min 250 scaled")
put("IvRedMin", 50 * rr[0] / 2e-3, "%.0f", "mcd red at its min current, Iv(2 mA) min 50 scaled")

# --------------------------------------------------------------------------- 7. ADC
print("=== ADC")
CADC = 5e-12        # DS13122 Table 60
VREF = V_NOM
# sources (ohm, external cap at the pin)
R1, R2, C4 = si(val("R1")), si(val("R2")), si(val("C4"))
R33, C32 = si(val("R33")), si(val("C32"))
R79, R80, C75 = si(val("R79")), si(val("R80")), si(val("C75"))
C48 = si(val("C48"))
rs_vbus = R1 * R2 / (R1 + R2)
rs_vbus_43 = R1 * 4.3e3 / (R1 + 4.3e3)
rs_tf = R33              # 10k || NTC, upper bound as the NTC opens
rs_tm = R80 + R79
put("RsVbus", rs_vbus / 1e3, "%.2f", "kohm VBUS_SENSE source (R1 || R2)")
put("RsVbusAlt", rs_vbus_43 / 1e3, "%.2f", "kohm if R2 = 4.3k (block 03 finding 9)")
put("RsTf", rs_tf / 1e3, "%.0f", "kohm TEMP_FET source, upper bound")
put("RsTm", rs_tm / 1e3, "%.0f", "kohm TEMP_MOTOR source, upper bound")
# RAIN table (12 bit), DS13122 Table 61: (cycles at 60 MHz, ns, fast max, slow max)
RAIN = [(2.5, 41.67, 100, None), (6.5, 108.33, 330, 100), (12.5, 208.33, 680, 470), (24.5, 408.33, 1500, 1200),
        (47.5, 791.67, 2200, 1800), (92.5, 1541.67, 4700, 3900), (247.5, 4125.0, 12000, 10000),
        (640.5, 10675.0, 39000, 33000)]


def need(rs, fast):
    for cyc, ns, rf, rsl in RAIN:
        lim = rf if fast else rsl
        if lim is not None and rs <= lim:
            return cyc, ns
    return None, None


SMP = [2.5, 6.5, 12.5, 24.5, 47.5, 92.5, 247.5, 640.5]     # ADC_SMPRx choices (cycles)
for nm, rs, fast in (("Vbus", rs_vbus, True), ("Tf", rs_tf, False), ("Tm", rs_tm, False)):
    cyc, ns = need(rs, fast)
    put("Rain%sNs" % nm, ns, "%.0f", "ns sampling needed with no external cap (Table 61)")
    pick = min(c for c in SMP if c / FADC >= ns * 1e-9)
    put("Rain%sCyc" % nm, pick, "%.1f", "cycles at 40 MHz, smallest setting that gives that time")
    put("Rain%sUs" % nm, pick / FADC * 1e6, "%.2f", "us")
# charge sharing with the external capacitor (sample cap may hold any earlier voltage: worst step = VREF)
for nm, cx, rs, fs in (("Vbus", C4, rs_vbus, FPWM), ("Tf", C32, rs_tf, 1e3), ("Tm", C75, rs_tm, 1e3),
                       ("So", C48, 100.0, FPWM)):
    kick = VREF * CADC / (CADC + cx)
    drift = CADC * VREF * fs * rs
    put("Kick" + nm, kick * 1e3, "%.2f", "mV one-sample kick")
    put("KickLsb" + nm, kick / lsb, "%.1f", "LSB")
    put("Avg" + nm, drift * 1e3, "%.2f", "mV average shift at fs (CADC VREF fs Rs)")
    put("AvgLsb" + nm, drift / lsb, "%.1f", "LSB")
put("AvgVbusBus", CADC * VREF * FPWM * rs_vbus * (R1 + R2) / R2, "%.2f", "V of bus equivalent")
# SO: recovery through an assumed 100 ohm series resistor (block 04 may add one)
tau_so = 100.0 * (C48 + CADC)
k_so = VREF * CADC / (CADC + C48)
t_rec = tau_so * math.log(k_so / (0.5 * lsb))
put("TauSo", tau_so * 1e9, "%.1f", "ns 100 ohm x (470 pF + 5 pF)")
put("TrecSo", t_rec * 1e9, "%.0f", "ns to recover the kick to 0.5 LSB")
# sampling plan
TS_SO = 12.5
TLAT = 3.125            # tLATRINJ max, CKMODE = 11 (HCLK/4), injected aborting a regular (Table 60)
TCONV = 12.5
put("TsSo", TS_SO, "%.1f", "cycles SOA/SOC sampling")
put("TsSoNs", TS_SO / FADC * 1e9, "%.1f", "ns")
put("Tlat", TLAT, "%.3f", "cycles injected trigger latency, max")
put("TlatNs", TLAT / FADC * 1e9, "%.1f", "ns")
put("TlatUs", TLAT / FADC * 1e6, "%.3f", "us")
put("TsSoUs", TS_SO / FADC * 1e6, "%.3f", "us")
put("TinjNs", (TLAT + TS_SO + TCONV) / FADC * 1e9, "%.0f", "ns injected pair total")
T = 1 / FPWM
D_MAX = 0.90
win = (1 - D_MAX) * T
TDT = 100e-9 + 150e-9      # DRV DEAD_TIME 100 ns + MCU 150 ns (docs/firmware.md)
TSET = 1.0e-6              # DRV8353F tSET to 1 %, G = 20 (SLVSFV1B p.11), typical
t_ls = win - TDT
t_need = TSET + (TLAT + TS_SO) / FADC
put("Win", win * 1e6, "%.2f", "us low-side window at 90 % duty")
put("Tdt", TDT * 1e9, "%.0f", "ns dead times")
put("Tls", t_ls * 1e6, "%.2f", "us low side conducting")
put("Tset", TSET * 1e6, "%.1f", "us CSA settling")
put("Tneed", t_need * 1e6, "%.3f", "us settle + latency + sample")
put("Tmarg", (t_ls - t_need) * 1e9, "%.0f", "ns margin")
d_lim = 1 - (t_need + TDT) / T
put("Dlim", d_lim * 100, "%.1f", "% largest A/C duty that still samples settled current")
put("ClsBudget", (TLAT + TS_SO + TCONV) / FADC / T * 100, "%.1f", "% of the period the ADCs are busy (injected)")

# timing figure
fig, ax = plt.subplots(figsize=(6.6, 2.6))
Tu = T * 1e6
tc = Tu / 2
ls_on = tc - win * 1e6 / 2 + TDT * 1e6
ls_off = tc + win * 1e6 / 2
ax.add_patch(plt.Rectangle((tc - win * 1e6 / 2, 2.1), win * 1e6, 0.6, color="0.85"))
ax.text(tc, 2.85, "low-side window (1-D)T = %.1f us at D = %.0f %%" % (win * 1e6, D_MAX * 100), ha="center",
        fontsize=8)
ax.add_patch(plt.Rectangle((ls_on, 1.3), ls_off - ls_on, 0.6, color="#9cc3e5"))
ax.text((ls_on + ls_off) / 2, 1.6, "low side conducting", ha="center", va="center", fontsize=8)
ax.add_patch(plt.Rectangle((ls_on, 0.5), TSET * 1e6, 0.6, color="#f2c48d"))
ax.text(ls_on + TSET * 1e6 / 2, 0.8, "CSA settles (1 us)", ha="center", va="center", fontsize=8)
s0 = ls_on + TSET * 1e6 + TLAT / FADC * 1e6
ax.add_patch(plt.Rectangle((s0, 0.5), TS_SO / FADC * 1e6, 0.6, color="#7fbf7f"))
ax.annotate("sample\n%.0f ns" % (TS_SO / FADC * 1e9), (s0 + TS_SO / FADC * 1e6 / 2, 1.1), (s0 + 0.15, -0.35),
            fontsize=7, ha="left", arrowprops=dict(arrowstyle="-", lw=0.6))
ax.axvline(tc, color="0.4", lw=0.8, ls=":")
ax.text(tc - 0.03, -0.3, "counter peak", fontsize=7, color="0.3", ha="right")
ax.set_xlim(tc - 1.6, tc + 1.6)
ax.set_ylim(-0.5, 3.2)
ax.set_yticks([])
ax.set_xlabel("time in the PWM period (us), 50 kHz, centre-aligned")
plt.tight_layout()
plt.savefig(os.path.join(FIGD, "07_adc_timing.png"), dpi=200)
plt.close()

# --------------------------------------------------------------------------- 8. temperature grade
print("=== temperature")
IDD_CORE = 38e-3     # DS13122 Table 21, 170 MHz, Range 1 boost, max at 105 C (all peripherals disabled)
ALLP = 278e-6        # uA/MHz, all peripherals, Range 1 boost (Table 34, typ)
idd = IDD_CORE + ALLP * sys_ / 1e6
p_mcu = idd * VDD_MAX
THJA = 57.7          # LQFP48, Table 100
dT = THJA * p_mcu
put("IddCore", IDD_CORE * 1e3, "%.0f", "mA")
put("IddPer", ALLP * sys_ / 1e6 * 1e3, "%.1f", "mA all peripherals at 160 MHz (typ)")
put("Idd", idd * 1e3, "%.1f", "mA bound")
put("Pmcu", p_mcu * 1e3, "%.0f", "mW")
put("Thja", THJA, "%.1f", "K/W")
put("DtSelf", dT, "%.0f", "K self-heating bound")
put("TlocSix", 105 - dT, "%.0f", "C local board/air limit, suffix 6 (TJ 105)")
put("TlocThree", 130 - dT, "%.0f", "C local limit, suffix 3 (TJ 130)")
TAMB = RI["T_amb_max"]["value"]
put("Tamb", TAMB, "%.0f", "C O2 ambient (ASSUMED)")
put("RiseSix", 105 - dT - TAMB, "%.0f", "K board rise allowed at U5, suffix 6")
put("RiseThree", 130 - dT - TAMB, "%.0f", "K, suffix 3")
put("RiseXtal", 85 - TAMB, "%.0f", "K board rise allowed at Y1 (ECX-32 N grade, 85 C)")
put("Tfet", RI["T_fet_shutdown"]["value"], "%.0f", "C FET thermistor shutdown")
put("DistFet", math.hypot(160.75 - 160.0, 94.5 - 113.5), "%.0f", "mm U5 centre to Q5 centre (BOARD, after the L1 re-layout)")

# --------------------------------------------------------------------------- 9. pin table
# DS13122 Rev 4 Table 12 (pp. 52-62), LQFP48 column: pin -> (name, the function this board uses as it appears in the
# alternate- or additional-function column, page). Net and use from design.py mcu_pins and docs/firmware.md.
DSPIN = {
    1: ("VBAT", "supply", 52), 2: ("PC13", "GPIO", 52), 3: ("PC14", "GPIO", 52), 4: ("PC15", "GPIO", 52),
    5: ("PF0-OSC\\_IN", "OSC\\_IN", 53), 6: ("PF1-OSC\\_OUT", "OSC\\_OUT", 53), 7: ("PG10-NRST", "NRST", 53),
    8: ("PA0", "ADC12\\_IN1", 53), 9: ("PA1", "ADC12\\_IN2", 53), 10: ("PA2", "ADC1\\_IN3", 54),
    11: ("PA3", "ADC1\\_IN4", 54), 12: ("PA4", "SPI1\\_NSS", 54), 13: ("PA5", "SPI1\\_SCK", 54),
    14: ("PA6", "SPI1\\_MISO", 54), 15: ("PA7", "SPI1\\_MOSI", 54), 16: ("PB0", "ADC1\\_IN15 / ADC3\\_IN12", 55),
    17: ("PB1", "ADC1\\_IN12 / ADC3\\_IN1", 55), 18: ("PB2", "GPIO (EXTI)", 55), 19: ("VSSA", "supply", 55),
    20: ("VREF+", "supply", 55), 21: ("VDDA", "supply", 55), 22: ("PB10", "USART3\\_TX", 56),
    23: ("VSS", "supply", 56), 24: ("VDD", "supply", 56), 25: ("PB11", "USART3\\_RX", 56),
    26: ("PB12", "GPIO", 56), 27: ("PB13", "TIM1\\_CH1N", 56), 28: ("PB14", "TIM1\\_CH2N", 57),
    29: ("PB15", "TIM1\\_CH3N", 57), 30: ("PA8", "TIM1\\_CH1", 58), 31: ("PA9", "TIM1\\_CH2; UCPD1\\_DBCC1", 58),
    32: ("PA10", "TIM1\\_CH3; UCPD1\\_DBCC2", 58), 33: ("PA11", "FDCAN1\\_RX", 58), 34: ("PA12", "FDCAN1\\_TX", 58),
    35: ("VSS", "supply", 58), 36: ("VDD", "supply", 58), 37: ("PA13", "SWDIO", 59), 38: ("PA14", "SWCLK", 59),
    39: ("PA15", "GPIO (JTDI at reset)", 59), 40: ("PB3", "SPI3\\_SCK", 60), 41: ("PB4", "SPI3\\_MISO; UCPD1\\_CC2", 60),
    42: ("PB5", "SPI3\\_MOSI", 61), 43: ("PB6", "TIM4\\_CH1; UCPD1\\_CC1", 61), 44: ("PB7", "TIM4\\_CH2", 61),
    45: ("PB8-BOOT0", "BOOT0", 61), 46: ("PB9", "GPIO", 61), 47: ("VSS", "supply", 62), 48: ("VDD", "supply", 62),
}
pins = PARTS["U5"].pins
assert len(pins) == 48 and set(int(k) for k in pins) == set(DSPIN), "U5 pin set differs from the datasheet"
rows_t = []
for n in sorted(DSPIN):
    nm, fn, pg = DSPIN[n]
    net = pins[str(n)].replace("_", "\\_")
    rows_t.append("%d & %s & \\texttt{%s} & %s & %d \\\\" % (n, nm, net, fn, pg))
half = 24
tab = []
for i in range(half):
    a = rows_t[i].rstrip("\\ ").rstrip("\\")
    b = rows_t[i + half]
    tab.append(a + " & " + b)
OUT["mcPinRows"] = "\n".join(tab)
print("pin table: 48 rows; all U5 pins present in design.py")

# --------------------------------------------------------------------------- O14: interrupt rates and run time
# Changed 23 Dec 2026. Until then this section was a hand count of one FOC iteration in every PWM period.
print("\n== interrupt rates and run time (O14)")
CS = dict(re.findall(r"\\newcommand\{\\([A-Za-z]+)\}\{([^{}]*)\}",
                     open(os.path.join(OUTD, "04_numbers.tex"), encoding="utf-8").read()))
F_LOOP_MD80 = RI["f_torque_loop"]["value"]       # 40 kHz, PUBLISHED (MAB)
F_BW = RI["torque_bw_max"]["value"]               # 2.5 kHz, PUBLISHED (MAB)
T_PWM = 1 / FPWM
put("FloopMD", F_LOOP_MD80 / 1e3, "%.0f", "kHz MD80")
put("Fbw", F_BW / 1e3, "%.1f", "kHz MD80 top torque bandwidth")
put("CyPeriod", sys_ / FPWM, "%.0f", "cycles per PWM period")
# The first plan of 11 Dec 2026: 556 cycles counted by hand for one FOC iteration, times an assumed factor of 2.
put("CyHand", 556 * 2, "%.0f", "cycles, first plan (withdrawn)")
put("Thand", 556 * 2 / sys_ * 1e6, "%.1f", "us, first plan (withdrawn)")
# COUNT = instruction by instruction on the compiled firmware with ST's and Arm's cycle rules; not measured.
put("CyOneLo", 8671, "%d", "COUNT: closed loop, all work in one interrupt, least")
put("CyOneHi", 9305, "%d", "COUNT: the same, most")
# rates of the split
N_CTL, N_SLOW = 2, 6                              # PWM periods per control step, control steps per slow step
put("Fctl", FPWM / N_CTL / 1e3, "%.0f", "kHz control step")
put("Tctl", N_CTL * T_PWM * 1e6, "%.0f", "us control step")
put("Fslow", FPWM / N_CTL / N_SLOW / 1e3, "%.2f", "kHz slow step")
put("Tslow", N_CTL * N_SLOW * T_PWM * 1e6, "%.0f", "us slow step")
ARR_LB = 2106                                     # timer top in the low-bus mode (firmware)
put("ArrLb", ARR_LB, "%d", "TIM1 ARR in the low-bus mode")
put("FpwmLb", sys_ / (2 * ARR_LB) / 1e3, "%.2f", "kHz PWM in the low-bus mode")
# Deadline. All in timer counts = CPU cycles. The low-side window at the duty cap opens half its length before the
# counter peak, the ADC trigger comes t_pre later (block 04), and the conversion takes 27.5 ADC clocks.
# D37: both counts come from block 04 as adopted (\cshalfCnt, \cstrigCnt), no longer from rounded percentages; before D37 trigger = settled time.
N_HALF = int(CS["cshalfCnt"])
N_PRE = int(CS["cstrigCnt"])
N_CONV = 27.5 * sys_ / FADC
N_REQ = N_PRE - N_HALF + N_CONV
put("Nhalf", N_HALF, "%d", "counts, half the low-side window at the cap")
put("Npre", N_PRE, "%d", "counts, window start to trigger")
put("Nconv", N_CONV, "%.0f", "counts, conversion")
put("Nreq", N_REQ, "%.0f", "counts from the counter peak to the interrupt request, latest")
DEAD_ONE = ARR - N_REQ
DEAD = 2 * ARR + DEAD_ONE
DEAD_LB = 3 * ARR_LB - N_REQ
put("CyDeadOne", DEAD_ONE, "%.0f", "cycles to the first underflow after the sample")
put("CyDeadline", DEAD, "%.0f", "cycles to the second underflow after the sample")
put("Tdeadline", DEAD / sys_ * 1e6, "%.2f", "us")
put("CyDeadLb", DEAD_LB, "%.0f", "cycles, low-bus mode")
N_ENTRY = 120                                     # firmware: taken off for the way into the interrupt
put("Nentry", N_ENTRY, "%d", "cycles taken off for the way into the interrupt")
put("CyGuard", DEAD - N_ENTRY, "%.0f", "cycles, limit the firmware checks itself against")
put("CyGuardLb", DEAD_LB - N_ENTRY, "%.0f", "cycles, the same in the low-bus mode")
# COUNT, final firmware
put("Tfoc", 15, "%d", "us, COUNT: control step in ordinary FOC")
CY_OFF, CY_EXP, CY_CUT, CY_HIGH = 2953, 3198, 3602, 4461   # field weakening off; allowed; allowed and cut into; high bound: cycles from the interrupt request, counted (firmware notes of 24 Dec 2026)
LATE_EXP, LATE_HIGH = 71, 104                      # cycles from the request to the start of the firmware's own clock, counted
CY_OFF_HIGH = 4139                                 # high bound with field weakening off
assert CY_OFF < CY_EXP < 2 * ARR < CY_CUT                   # the second fast interrupt comes one PWM period after the first
put("CyOff", CY_OFF, "%d", "cycles, COUNT: longest step with field weakening off, expected")
put("UseOff", 100 * CY_OFF / DEAD, "%.1f", "% of the deadline, COUNT: the same")
put("UseOffHigh", 100 * CY_OFF_HIGH / DEAD, "%.1f", "% of the deadline, COUNT: the same, high bound")
put("RdOff", round(CY_OFF - LATE_EXP, -1), "%d", "cycles, rounded: the same as the firmware reads it")
put("CyCut", round(CY_CUT, -1), "%d", "cycles, COUNT, rounded: the same when the second fast interrupt cuts in")
put("UseCut", 100 * CY_CUT / DEAD, "%.0f", "% of the deadline, COUNT: the same")
put("RdExp", round(CY_EXP - LATE_EXP, -1), "%d", "cycles, rounded: expected longest step as the firmware reads it")
put("RdCut", round(CY_CUT - LATE_EXP, -1), "%d", "cycles, rounded: with the second fast interrupt, as the firmware reads it")
put("RdHigh", CY_HIGH - LATE_HIGH, "%d", "cycles: high bound as the firmware reads it")
put("RdHighMarg", DEAD - N_ENTRY - (CY_HIGH - LATE_HIGH), "%.0f", "cycles, high bound under the firmware's limit")
put("LateExp", LATE_EXP, "%d", "cycles"); put("LateHigh", LATE_HIGH, "%d", "cycles")
USE, USE_HI, USE_TRIP = 100 * CY_EXP / DEAD, 100 * CY_HIGH / DEAD, 85.4
put("CyExp", CY_EXP, "%d", "cycles, COUNT: longest ordinary step, expected")
put("CyHigh", CY_HIGH, "%d", "cycles, COUNT: the same, high bound")
put("UseExp", USE, "%.1f", "% of the deadline, COUNT: longest ordinary step, expected")
put("UseHigh", USE_HI, "%.1f", "% of the deadline, COUNT: the same, high bound")
put("UseTrip", USE_TRIP, "%.0f", "% of the deadline, COUNT: trip in the first 0.6 ms of a weakened start, expected")
put("UseTripHigh", 98.4, "%.1f", "% of the deadline, COUNT: the same, high bound")
put("Texp", USE / 100 * DEAD / sys_ * 1e6, "%.1f", "us, longest ordinary step, expected")
put("CyFastLo", 274, "%d", "cycles, COUNT: fast interrupt in a running drive, least")
put("CyFastHi", 395, "%d", "cycles, COUNT: the same, most")
put("CyFastMost", 523, "%d", "cycles, COUNT: the same, at most")
put("CyFastTrip", 589, "%d", "cycles, COUNT: run that trips, expected")
put("CyFastTripHigh", 844, "%d", "cycles, COUNT: run that trips, high bound")
put("LoadLo", 59, "%d", "% CPU load, COUNT")
put("LoadHi", 62, "%d", "% CPU load, COUNT")
put("LoadMost", 65.2, "%.1f", "% CPU load, COUNT, most expected")
# delay: the new voltage acts from 1.5 to 3.5 periods after the sample; the angle is one period older than the sample
D_I = (1.5 + 3.5) / 2
D_TH = D_I + 1
put("DelayPer", D_I, "%.1f", "PWM periods, sample to the middle of the voltage")
put("DelayUs", D_I * T_PWM * 1e6, "%.0f", "us")
put("DelayAngPer", D_TH, "%.1f", "PWM periods, encoder angle to the middle of the voltage")
put("DelayAngUs", D_TH * T_PWM * 1e6, "%.0f", "us")
BW_FW, BW_DEF = 1500.0, 500.0                     # firmware: highest and default current-loop bandwidth
put("BwFw", BW_FW, "%.0f", "Hz highest bandwidth the firmware sets")
put("BwDef", BW_DEF, "%.0f", "Hz default")
for f, nm in ((BW_DEF, "Def"), (BW_FW, "Fw"), (F_BW, "MD")):
    put("Phase" + nm, 360 * f * D_I * T_PWM, "%.0f", "deg at %.0f Hz" % f)
    put("PhaseOne" + nm, 360 * f * 1.0 * T_PWM, "%.0f", "deg at %.0f Hz, first plan" % f)

with open(os.path.join(OUTD, "07_numbers.tex"), "w", encoding="utf-8") as f:
    f.write("% written by docs/design/calc/b07_mcu.py; do not edit\n")
    for k, v in OUT.items():
        f.write("\\newcommand{\\%s}{%s}\n" % (k, v))
print("wrote", len(OUT), "macros")
