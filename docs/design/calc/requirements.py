"""System requirements for better-md80 and the operating points every block is checked at.

  python -X utf8 docs/design/calc/requirements.py

Prints every number in docs/design/00_requirements.md and writes
  docs/design/calc/out/requirements.json   (read by the block calculation scripts)
  docs/design/calc/out/req_numbers.tex     (LaTeX macros, read by the block PDFs)

Every input carries a tag:
  PUBLISHED   MAB Robotics' own MD80 / MD80 60V documentation (the product this board replaces)
  DATASHEET   a maker's datasheet or product page
  DECISION    chosen by the board owner; the date is given
  STUDY       an earlier result in this repo (docs/simulation.md, sim/), quoted, not re-derived
  ASSUMED     no source yet; listed again at the end of 00_requirements.md for the owner to confirm
Derived numbers are CALC: worked here from the equations shown in the comments.
"""
import json
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
os.makedirs(OUT, exist_ok=True)

INPUTS = {}   # name -> (value, unit, tag, source)


def inp(name, value, unit, tag, source):
    INPUTS[name] = (value, unit, tag, source)
    return value


MAB = "mabrobotics.github.io/MD80-x-CANdle-Documentation, MD80.html (read 11 Dec 2026)"
MABHV = "mabrobotics.github.io/MD80-x-CANdle-Documentation, MD80HV.html"

# ---------------- R1 supply ----------------
V_MIN = inp("V_bus_min", 12.0, "V", "DECISION", "11 Dec 2026: keep MAB's 60 V variant range, 12-60 V (" + MABHV + ")")
V_NOM = inp("V_bus_nom", 48.0, "V", "PUBLISHED", MABHV + ": 48 V nominal")
V_MAX = inp("V_bus_max", 60.0, "V", "PUBLISHED", MABHV + ": 60 V maximum")
V_PART = inp("V_part_class", 100.0, "V", "DECISION", "docs/architecture.md: every part on the bus is a 100 V class part")
I_IN = inp("I_in_max", 10.0, "A rms", "PUBLISHED", MAB + ": max input current (connector) 10.0 A RMS")

# ---------------- R2 phase current ----------------
I_CONT = inp("I_cont", 20.0, "A", "PUBLISHED", MAB + ": max continuous phase current w/o cooling 20 A (basis not stated; read as rms)")
I_PK = inp("I_peak", 80.0, "A", "PUBLISHED", MAB + ": max peak phase current (t = 2 s) 80 A (basis not stated)")
T_PK = inp("t_peak", 2.0, "s", "PUBLISHED", MAB + ": t = 2 s")
inp("peak_policy", "derate", "", "DECISION",
    "11 Dec 2026: the board will not reach MAB's 80 A / 2 s without overheating, and neither do the target motors, "
    "which have poor cooling of their own: 'it can be derated'. The board's peak rating is the 2 s limit block 01 "
    "derives (with the thermal-via arrays), enforced by a firmware junction-temperature estimate. 80 A stays the "
    "MD80 benchmark, not a requirement.")
inp("heat_path", "separate heat sink, designed later", "", "DECISION",
    "11 Dec 2026: 'a heat sink that is separate can be designed later'. Block 01's required thermal resistances "
    "are the inputs to that design.")

# ---------------- R3 thermal limits ----------------
T_FET_OFF = inp("T_fet_shutdown", 100.0, "degC", "PUBLISHED", MAB + ": driver shutdown fixed at 100 C, hysteresis 20 C, thermistor under the power stage")
T_MOT_OFF = inp("T_motor_shutdown_max", 140.0, "degC", "PUBLISHED", MAB + ": motor shutdown configurable up to 140 C")
T_AMB_TEST = inp("T_amb_test", 25.0, "degC", "PUBLISHED", MAB + ": thermal tests in still air at 25 C, 22 uH coupled inductors as load, 120 s per step")
T_AMB_MAX = inp("T_amb_max", 40.0, "degC", "ASSUMED", "air inside the actuator; MAB publishes no ambient rating")
TJ_LIM = inp("Tj_design", 150.0, "degC", "DECISION", "design limit for FET junctions, 25 K under the 175 C absolute maximum (Infineon ISC022N10NM6 datasheet)")

# MAB's 42 V 'no cooling' plot (MD80.html, image 42V.png), read by eye from the 1009 x 624 image, +/- 3 s / +/- 2 C.
# Kept only as the benchmark the board should match on the bench; no number below depends on them.
MAB_42V = inp("mab_42V_no_cooling", {"18 A": "86 C at 120 s, still rising", "22 A": "100 C at about 107 s",
                                      "26 A": "100 C at about 54 s", "30 A": "100 C at about 37 s",
                                      "78 A": "100 C in about 3 s"},
              "", "PUBLISHED", MAB + ", plot '42V' (read by eye)")

# ---------------- R4 control ----------------
F_PWM = inp("f_pwm", 50e3, "Hz", "STUDY", "docs/simulation.md 'DC-bus resonance and PWM frequency' and docs/firmware.md: 50 kHz")
F_TORQUE = inp("f_torque_loop", 40e3, "Hz", "PUBLISHED", MAB + ": torque control execution frequency 40 kHz")
BW_TORQUE = inp("torque_bw_max", 2.5e3, "Hz", "PUBLISHED", MAB + ": torque bandwidth 50 Hz - 2.5 kHz")
# Usable modulation (O12, closed 11 Dec 2026). Phases A and C are measured by low-side shunts, so each PWM period must
# leave the low-side FET on for at least the window block 04 needs to sample settled current. Block 04 runs after this
# script and reads M_MAX back, so the window is copied here by hand: update it if block 04's \cswinFw changes.
T_WIN_LS = inp("t_ls_window_min", 2800e-9, "s", "STUDY",
               "block 04, calc/out/04_numbers.tex \\cswinFw = 2800 ns (D37, was 1843): shortest low-side window that still samples "
               "settled current, late trigger, G = 20 (also firmware params.h P_LS_WINDOW_MIN_NS)")
# m = 1 - t_win x f_pwm = 1 - 2800 ns x 50 kHz = 0.860, block 04's A/C duty cap (\cscapFw = 86.0 %). Was 0.908 until D37 (24 Dec 2026).
M_MAX = inp("m_svpwm_usable", 1 - T_WIN_LS * F_PWM, "", "CALC",
            "m = 1 - t_win f_pwm = 1 - 2800 ns x 50 kHz: block 04's duty cap on phases A and C (O12; was 0.95 ASSUMED)")

# ---------------- R5 interfaces ----------------
inp("can_fd_rate", 8e6, "bit/s", "PUBLISHED", MAB + ": FDCAN 1/2/5/8 Mbps")
inp("can_termination", "software switched", "", "PUBLISHED", MAB + ": built-in software-controlled termination resistor")
I_AUX5 = inp("I_aux_5V", 0.150, "A", "PUBLISHED", MAB + ": external 5 V power supply max current 150 mA")
inp("aux_ports", "AUX1 SPI encoder; AUX2 RS-422 + 2 GPIO", "", "PUBLISHED", MAB + ": Aux connectors")
inp("encoder", "14 bit on axis, same magnet gap", "", "PUBLISHED", MAB + " and docs/mechanical.md")

# ---------------- R6 mechanics ----------------
inp("outline", "MD80 v3.0: 55 mm, 7 holes, same connectors", "", "PUBLISHED", "MAB MD80_V3.0_simplified.step; docs/mechanical.md")
H_TOP = inp("h_top", 4.0, "mm", "PUBLISHED", "MAB STEP, docs/mechanical.md: parts reach 4.0 mm above the top copper")
H_BOT = inp("h_bottom", 2.3, "mm", "PUBLISHED", "MAB STEP, docs/mechanical.md: parts reach 2.3 mm below the bottom copper")
inp("screw", "M2.5 DIN912, head inside the white hole outline", "", "PUBLISHED", MAB + ": mechanical integration")

# ---------------- R7 representative motors (the board names no motor) ----------------
MOTORS = inp("motors", {
    "AK70-10 KV100": dict(R_LL=0.272, L_LL=113e-6, pp=21, gear=10, nl_rpm_out_48=480, I_rated=7.2, I_peak=23.2),
    "AK10-9 V2 KV60": dict(R_LL=0.195, L_LL=181e-6, pp=21, gear=9, nl_rpm_out_48=320, I_rated=10.6, I_peak=29.8),
    "AK70-9 V3 KV60": dict(R_LL=0.475, L_LL=408e-6, pp=21, gear=9, nl_rpm_out_48=320, I_rated=6.25, I_peak=23.8),
    "AK60-6 V3 KV80": dict(R_LL=0.595, L_LL=676e-6, pp=14, gear=6, nl_rpm_out_48=640, I_rated=3.8, I_peak=11.2),
}, "", "DATASHEET", "cubemars.com product pages, as used in sim/inverter_ripple.py; examples only, not a requirement")

# =============== derived operating points (CALC) ===============
R = {}
SQ2, SQ3 = math.sqrt(2), math.sqrt(3)

# phase current amplitude at the continuous rating (sinusoidal currents: amplitude = sqrt(2) x rms)
R["I_cont_amp"] = I_CONT * SQ2

# MAB does not say whether 80 A is rms or amplitude. Every block checks the reading that is worse for it:
#   reading 'amp': 80 A amplitude, 56.6 A rms     reading 'rms': 80 A rms, 113 A amplitude
R["I_pk_amp_if_amp"] = I_PK
R["I_pk_rms_if_amp"] = I_PK / SQ2
R["I_pk_amp_if_rms"] = I_PK * SQ2
R["I_pk_rms_if_rms"] = I_PK

# Locked rotor (motor stalled, currents frozen): at the worst rotor angle one leg carries the full amplitude as DC and
# the other two carry half each, returning through it.
R["I_leg_lr_if_amp"] = I_PK
R["I_leg_lr_if_rms"] = I_PK * SQ2
R["I_leg_lr_cont"] = R["I_cont_amp"]

# Largest phase voltage (fundamental amplitude) an SVPWM inverter can make: V_dc / sqrt(3); usable fraction M_MAX
#   V_ph = V_bus / sqrt(3) x 0.860: 5.96 V at 12 V, 23.83 V at 48 V, 29.79 V at 60 V
for v, k in ((V_MIN, "min"), (V_NOM, "nom"), (V_MAX, "max")):
    R["V_ph_amp_" + k] = v / SQ3 * M_MAX

# Power the connector allows: P = V_bus x I_in (DC input current). The connector is rated rms: the lead's ripple
# current adds in rms, I_rms = sqrt(I_DC^2 + I_ac^2), so DC is not the worst case (block 03; review 13 Dec 2026, M2)
for v, k in ((V_MIN, "min"), (V_NOM, "nom"), (V_MAX, "max")):
    R["P_in_max_" + k] = v * I_IN

# Per motor: electrical frequency at no-load speed (48 V), PWM periods per electrical cycle, ripple bound
# Ripple bound for a 3-phase inverter with centre-aligned SVPWM: dI_pp <= V_dc / (6 L_ph f_pwm), L_ph = L_LL / 2
mot = {}
for name, m in MOTORS.items():
    f_e = m["nl_rpm_out_48"] * m["gear"] * m["pp"] / 60.0
    L_ph = m["L_LL"] / 2
    mot[name] = dict(
        f_elec_max_hz=f_e,
        pwm_per_elec_cycle=F_PWM / f_e,
        ripple_pp_bound_48V_A=V_NOM / (6 * L_ph * F_PWM),
        ripple_pp_bound_60V_A=V_MAX / (6 * L_ph * F_PWM),
        # energy stored in the windings: E = 1/2 x L_ph x (iA^2 + iB^2 + iC^2), and for balanced sine currents the
        # sum of squares is 1.5 x I_amp^2 at every instant, so E = 0.75 x L_ph x I_amp^2 (corrected 11 Dec 2026;
        # the first version had 1.5, twice too high, found by block 03)
        E_winding_cont_J=0.75 * L_ph * R["I_cont_amp"] ** 2,
        E_winding_pk_rms_J=0.75 * L_ph * R["I_pk_amp_if_rms"] ** 2,
        # stall current at the bus: the winding resistance alone sets the voltage, V = R_ph x I_amp; duty = V / V_dc
        duty_diff_lr_80A_48V=(m["R_LL"] / 2 * 1.5 * I_PK) / V_NOM,
    )
R["motors"] = mot

# Peak duty limit implied by heating: to hold a long-run rms of I_cont, a burst at I_pk for t_pk needs a rest of
# t_rest = t_pk x (I_pk^2 / I_cont^2 - 1) at zero current (heating goes with I^2). Both readings:
R["t_rest_if_amp"] = T_PK * ((I_PK / SQ2) ** 2 / I_CONT ** 2 - 1)
R["t_rest_if_rms"] = T_PK * (I_PK ** 2 / I_CONT ** 2 - 1)

# Current-sense range the readings ask for (plus 20 % over-current trip margin)
R["sense_range_needed_if_amp"] = 1.2 * I_PK
R["sense_range_needed_if_rms"] = 1.2 * I_PK * SQ2

# Clearance for 60 V working (51-100 V row of IPC-2221B Table 6-1): B1 internal 0.1 mm, B2 external uncoated 0.6 mm,
# B4 external with permanent polymer coating 0.13 mm. (Table values, quoted; see 00_requirements.md R8.)
R["clr_B1_mm"], R["clr_B2_mm"], R["clr_B4_mm"] = 0.1, 0.6, 0.13

# ---------------- print ----------------
print("INPUTS")
for k, (v, u, t, s) in INPUTS.items():
    if isinstance(v, dict):
        print("  %-22s [%s] %s" % (k, t, s))
        for kk, vv in v.items():
            print("      %-16s %s" % (kk, vv))
    else:
        print("  %-22s %-12s %-6s [%s] %s" % (k, v, u, t, s))
print("\nDERIVED")
for k, v in R.items():
    if k == "motors":
        continue
    print("  %-28s %10.3f" % (k, v))
print("\nPER MOTOR (examples)")
for name, d in mot.items():
    print("  " + name)
    for k, v in d.items():
        print("      %-26s %10.3f" % (k, v))

# R1, power the firmware's connector rule leaves at unity power factor (D18; block 03, Connector current). Print only.
# I_DC = 0.75 M I, I_ripple = I (k0 + kv M / 2), sqrt(I_DC^2 + I_ripple^2) <= I_IN, and I_DC <= 8.4 A. Coefficients
# (lead setting in uH, k0, kv) and the 8.4 A are block 03's (dlSlA.. / dlSlB.. / dlSlC.., dlIinLim).
print("\nCONNECTOR RULE (R1, D18), unity power factor")
for lead, k0, kv in ((0.3, 0.0, 4.10), (0.5, 0.0, 1.70), (1.2, 0.11, 0.0)):
    if k0 == 0:
        c = I_IN / math.hypot(0.75, kv / 2)
        idc = min(0.75 * c, 8.4)
        print("  %.1f uH: I <= %.2f / M A, I_DC <= %.2f A" % (lead, c, idc), end="")
        m20 = c / (SQ2 * I_CONT)
    else:
        idc = 8.4
        print("  %.1f uH: I_DC <= %.2f A" % (lead, idc), end="")
        m20 = min(8.4 / (0.75 * SQ2 * I_CONT), math.sqrt((I_IN / (SQ2 * I_CONT)) ** 2 - k0 ** 2) / 0.75)
    print(", %.0f W at 48 V, %.0f W at 60 V; 20 A rms up to M = %.2f" % (idc * V_NOM, idc * V_MAX, m20))

# ---------------- write ----------------
json.dump({"inputs": {k: dict(value=v, unit=u, tag=t, source=s) for k, (v, u, t, s) in INPUTS.items()},
           "derived": R}, open(os.path.join(OUT, "requirements.json"), "w"), indent=1)


def tex_num(x):
    return ("%.3g" % x) if abs(x) < 1000 else ("%.0f" % x)


macros = {
    "VbusMin": V_MIN, "VbusNom": V_NOM, "VbusMax": V_MAX, "Vpart": V_PART, "Iin": I_IN,
    "Icont": I_CONT, "IcontAmp": R["I_cont_amp"], "Ipk": I_PK, "tpk": T_PK,
    "IpkAmpRms": R["I_pk_amp_if_rms"], "IpkRmsAmp": R["I_pk_rms_if_amp"],
    "ILegLrAmp": R["I_leg_lr_if_amp"], "ILegLrRms": R["I_leg_lr_if_rms"],
    "TfetOff": T_FET_OFF, "TambMax": T_AMB_MAX, "TambTest": T_AMB_TEST, "TjLim": TJ_LIM,
    "fpwmkHz": F_PWM / 1e3, "ftorquekHz": F_TORQUE / 1e3, "Iauxfive": I_AUX5 * 1e3,
    "Htop": H_TOP, "Hbot": H_BOT,
}
with open(os.path.join(OUT, "req_numbers.tex"), "w", encoding="utf-8") as f:
    f.write("% written by docs/design/calc/requirements.py; do not edit\n")
    for k, v in macros.items():
        f.write("\\newcommand{\\req%s}{%s}\n" % (k, tex_num(v)))
print("\nwrote out/requirements.json and out/req_numbers.tex (%d macros)" % len(macros))
