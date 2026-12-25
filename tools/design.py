"""Netlist-level description of the better-md80 controller.

Every part lists its pins by pin number -> net name. Pins listed in `nc` get a
no-connect flag. The schematic generator refuses unmapped pins, so this file is
the single source of truth for connectivity.
"""

NC = None

FP = dict(
    R0402="Resistor_SMD:R_0402_1005Metric",
    R0603="Resistor_SMD:R_0603_1608Metric",
    R0805="Resistor_SMD:R_0805_2012Metric",
    R1206="Resistor_SMD:R_1206_3216Metric",
    C0402="Capacitor_SMD:C_0402_1005Metric",
    C0603="Capacitor_SMD:C_0603_1608Metric",
    C0805="Capacitor_SMD:C_0805_2012Metric",
    C1206="Capacitor_SMD:C_1206_3216Metric",
    C1210="Capacitor_SMD:C_1210_3225Metric",
    LED0603="LED_SMD:LED_0603_1608Metric",
    FET="better_md80:Infineon_PG-TSON-8",
    SHUNT="better_md80:R_Shunt_Bourns_CSS2H-2512_Kelvin",
    GH2="Connector_JST:JST_GH_SM02B-GHS-TB_1x02-1MP_P1.25mm_Horizontal",
    GH6="Connector_JST:JST_GH_SM06B-GHS-TB_1x06-1MP_P1.25mm_Horizontal",
    GH10="Connector_JST:JST_GH_SM10B-GHS-TB_1x10-1MP_P1.25mm_Horizontal",
    MICROFIT="better_md80:MD80_MicroFit_2x03_RA",
    PHASE="better_md80:MD80_Phase_Pad",
    NTC="better_md80:MD80_NTC_Pads",
    AUX1="Connector_Molex:Molex_PicoBlade_53048-0610_1x06_P1.25mm_Horizontal",
    AUX2="Connector_Molex:Molex_PicoBlade_53048-0810_1x08_P1.25mm_Horizontal",
)


class Part:
    def __init__(self, ref, lib_id, value, pins, fp=None, mpn="", nc=(), dnp=False, note=""):
        self.ref, self.lib_id, self.value = ref, lib_id, value
        self.pins = dict(pins)
        for n in nc:
            self.pins[n] = NC
        self.fp, self.mpn, self.dnp, self.note = fp, mpn, dnp, note


def R(ref, value, a, b, size="0402", mpn="", dnp=False, note=""):
    return Part(ref, "Device:R_Small", value, {"1": a, "2": b}, FP["R" + size], mpn, dnp=dnp, note=note)


def C(ref, value, a, b, size="0402", mpn="", dnp=False, note=""):
    return Part(ref, "Device:C_Small", value, {"1": a, "2": b}, FP["C" + size], mpn, dnp=dnp, note=note)


def FLAG(ref, net):
    return Part(ref, "power:PWR_FLAG", "PWR_FLAG", {"1": net})


# Soft-termination AE part: the AB part had 0 stock; same DC-bias data, 1.08x the ESR, 1.9 mm max (block 03 bank)
BULK_MPN = "TDK C3216X7S2A225K160AE"
# Generic small parts. X7R or C0G throughout; 1 uF is the 10 V part so it also serves the +5 V rails (C80).
MLCC_100N = "Murata GRM155R71C104KA88J"     # 100 nF 16 V X7R 0402
MLCC_1U = "Cal-Chip GMC04X7R105K10NT"       # 1 uF 10 V X7R 0402
MLCC_1U_25V = "Yageo CC0603KRX7R8BB105"     # 1 uF 25 V X7R 0603
R_0R = "Panasonic ERJ-2GE0R00X"
R_10K = "Vishay CRCW040210K0FKED"
R_GATE = "Vishay CRCW04022R20FKED"          # 2.2 ohm 1 % 0402
R_270 = "Panasonic ERJ-2RKF2700X"
R_470 = "Panasonic ERJ-2RKF4700X"
VM_MPN = "Murata GRM31CD71H106KE11L"        # 10 uF 50 V X7T +-10 % 1206, 1.8 mm max (block 02 VM capacitor)

# Micro-Fit 2x3 R/A. Pads 1-3: row nearest board edge (housing bottom row),
# 4-6: rear row. Column order CAN / GND / VBUS, per MAB's connector diagram.
MICROFIT_PINS = {"1": "CANH", "2": "GND", "3": "VBUS", "4": "CANL", "5": "GND", "6": "VBUS"}

SHEETS = []


def sheet(name, title, parts):
    SHEETS.append(dict(file=name + ".kicad_sch", title=title, parts=parts))


# --------------------------------------------------------------------------- 1. power input
sheet("power_input", "Power input, protection, bulk capacitance", [
    Part("J1", "Connector_Generic:Conn_02x03_Odd_Even", "Micro-Fit 2x3",
         MICROFIT_PINS, FP["MICROFIT"], "Molex 0430450600",
         note="Power + CAN daisy-chain, MD80 position; pinout see docs/mechanical.md"),
    Part("J2", "Connector_Generic:Conn_02x03_Odd_Even", "Micro-Fit 2x3",
         MICROFIT_PINS, FP["MICROFIT"], "Molex 0430450600"),
    Part("D1", "Device:D_Zener", "5.0SMDJ60A", {"1": "VBUS", "2": "GND"}, "Diode_SMD:D_SMC",
         "Littelfuse 5.0SMDJ60A", note="5 kW TVS, VRWM 60 V, VC 96.8 V @ 51.7 A; sized by sim/bus_surge.py"),
] + [C("C%d" % (100 + k), "2.2u 100V", "VBUS", "GND", "1206", BULK_MPN,
        note="DC-link row, 12 top + 12 bottom as on MD80" if k == 0 else "") for k in range(24)] + [
    R("R1", "100k", "VBUS", "VBUS_SENSE", "0603", "Vishay CRCW0603100KFKEA",
      note="VBUS divider 28.4:1 with R2 (block 03), 93.7 V -> 3.30 V; 0603 for its 75 V rating"),
    R("R2", "3.65k", "VBUS_SENSE", "GND", "0402", "Panasonic ERJ-2RKF3651X",
      note="Block 03 VBUS sense: PA3 stays <= 4.0 V with the TVS clamping (104.3 V hot); 4.3k fails"),
    C("C4", "10n", "VBUS_SENSE", "GND", mpn="Murata GRM155R71H103KA88D"),
    FLAG("#FLG01", "VBUS"),
    FLAG("#FLG02", "GND"),
])

# --------------------------------------------------------------------------- 2. regulators
sheet("regulators", "Auxiliary supplies: 60V->16V->5V->3.3V", [
    # LM5017 (TI SNVS783): the LM5164 had no stock at DigiKey, Mouser, Arrow or TI on 5 Dec 2026. Same DDA
    # (SO PowerPAD-8) package and pins 1-5, 7, 8; pin 6 is VCC (7.6 V bias, 1 uF) where the LM5164 had PGOOD, and RON
    # goes to VIN instead of GND. 100 V, 600 mA; current limit 0.70 / 1.02 / 1.30 A min / typ / max.
    # The rail is +16V (owner decision D3, block 05 sec. 4.7): 15.16-16.64 V over tolerance, 15.96 V typical at 48 V.
    # No VCC diode: at this rail it would put VCC over its 13 V absolute maximum (block 05, VCC).
    Part("U1", "Regulator_Switching:LM5017MR", "LM5017",
         {"2": "VBUS", "3": "UVLO12", "4": "RON12", "1": "GND", "9": "GND", "7": "BST12", "8": "SW12",
          "5": "FB12", "6": "VCC12"}, "Package_SO:Texas_HSOP-8-1EP_3.9x4.9mm_P1.27mm", "TI LM5017MRE/NOPB",
         note="100 V, 600 mA COT sync buck; +16V rail for the gate drive and the 5 V buck (block 05)"),
    C("C2", "100n 100V", "VBUS", "GND", "0603", "Murata GRM188R72A104KA35D",
      note="Block 05 sec. 4.9: directly across U1 pin 2 (VIN) and pin 1 (RTN), two GND vias at its RTN pad"),
    C("C5", "2.2u 100V", "VBUS", "GND", "1206", BULK_MPN, note="Block 05 sec. 4.9: GND pad faces U1 pin 1"),
    C("C6", "100n 100V", "VBUS", "GND", "0603", "Murata GRM188R72A104KA35D"),
    R("R3", "100k", "VBUS", "UVLO12", "0603", "Vishay CRCW0603100KFKEA",
      note="UVLO on at 1.225*(1+100/12.7) = 10.9 V; 20 uA hysteresis current gives off at 8.9 V (block 05, UVLO)"),
    R("R4", "12.7k", "UVLO12", "GND", mpn="Panasonic ERJ-2RKF1272X"),
    R("R5", "130k", "VBUS", "RON12", "0603", "Panasonic ERJ-3EKF1303V",
      note="Block 05 sec. 4.4: RON to VIN (LM5017 pin 4), 1023 kHz typical (723-1576 kHz); up to 60 V across it, "
           "0603 is rated 75 V"),
    C("C7", "10n 50V", "BST12", "SW12", "0402", "Murata GRM155R71H103KA88D", note="LM5017 datasheet: 0.01 uF"),
    C("C3", "1u 25V", "VCC12", "GND", "0603", MLCC_1U_25V,
      note="LM5017 VCC (7.6 V, 8.55 V max): 1 uF; GND via at pad 2 (block 05 sec. 4.9)"),
    Part("L1", "Device:L", "100u", {"1": "SW12", "2": "+16V"}, "better_md80:L_Panasonic_PCC-M1040M-LP_ETQP4M",
         "Panasonic ETQ-P4M101KVC",
         note="Block 05 sec. Lrep (D12): 100 uH +/-20 %, Isat 3.5 A (-30 %), rated 2.0 A (4-layer FR4, dT 40 K), "
              "DCR 242 / 266 mOhm typ / max, 80 V0-p, 10.7 x 10.0 x 4.0 mm max (Panasonic AGL0000C63 p.6-11). "
              "Footprint: Panasonic's recommended land pattern (p.11), F.Cu keep-out under the body (p.15)"),
    R("R6", "576k", "+16V", "FB12", "0603", "Yageo RT0603BRD07576KL",
      note="Block 05 sec. 4.7: 0.1 %; Vout 15.16-16.64 V, 15.96 V typical"),
    R("R7", "49.9k", "FB12", "GND", mpn="Vishay TNPW040249K9BEED", note="Block 05 sec. 4.7: 0.1 %"),
    R("R8", "33.2k", "SW12", "RIPL12", "0603", "Vishay CRCW060333K2FKEA",
      note="Block 05 sec. 4.6, eq. 7: type 3 ripple, >= 25 mV at FB from a 16 V bus. At U1's SW pin. Up to 60 V "
           "across it; 0603 is 75 V"),
    C("C8", "3.3n", "RIPL12", "+16V", mpn="Murata GRM1555C1H332JE01D", note="Cr"),
    C("C9", "2.2n 50V", "RIPL12", "FB12", mpn="Murata GRM155R71H222KA01D",
      note="Cac; ~15 V DC across it. 2.2 nF, not TI's 100 nF: with R6 = 576k, 100 nF slows the rail's start to "
           "about 0.2 s and pulls FB below -0.3 V when the rail falls (block 05, Ripple injection)"),
    C("C10", "10u 35V", "+16V", "GND", "1206", "Samsung CL31B106KLHNNNE",
      note="Block 05 sec. 4.8: X7R 1.8 mm max; top side since the L1 re-layout (4.0 mm top envelope, R6), beside L1 pad 2"),
    C("C11", "1u 25V", "+16V", "GND", "0603", MLCC_1U_25V),
    # TPS62932 (TI SLUSEA4D): 3.8-30 V in, 2 A, peak-current mode with internal compensation, 1.2 MHz with RT to
    # GND. Replaces the 17 V TPS62163 (owner decision D3; block 06 sec. 3-12).
    Part("U2", "Regulator_Switching:TPS62932", "TPS62932DRLR",
         {"1": "GND", "2": "EN5", "3": "+16V", "4": "GND", "5": "SW5", "6": "BST5", "7": "SS5", "8": "FB5"},
         "Package_TO_SOT_SMD:SOT-583-8", "TI TPS62932DRLR",
         note="Block 06: 5 V, 1.2 MHz (RT pin 1 to GND); layout per SLUSEA4D 12.1, C18 across pins 3 / 4"),
    C("C12", "10u 25V", "+16V", "GND", "0805", "Cal-Chip GMC21X7R106K25NT",
      note="X7R; Murata GRM21BZ71E106KE15L is the same grade"),
    C("C18", "100n 50V", "+16V", "GND", mpn="Murata GRM155R71H104KE14J",
      note="Block 06 input-cap rule: directly across U2 pin 3 (VIN) and pin 4 (GND), same side as U2"),
    C("C19", "100n", "BST5", "SW5", mpn="Murata GRM155R71C104KA88J", note="Block 06: BST, X7R 16 V"),
    C("C20", "10n 50V", "SS5", "GND", mpn="Murata GRM155R71H103KA88D", note="Block 06 eq. 6: 1.45 ms soft start"),
    R("R9", "52.3k", "+5V", "FB5", mpn="Panasonic ERJ-2RKF5232X", note="Block 06 eq. 1: 4.98 V with R10"),
    R("R10", "10.0k", "FB5", "GND", mpn="Vishay CRCW040210K0FKED"),
    R("R11", "383k", "+16V", "EN5", mpn="Panasonic ERJ-2RKF3833X",
      note="Block 06 eq. 3-5: start 7.58 V, stop 6.79 V on +16V, with R12"),
    R("R12", "69.8k", "EN5", "GND", mpn="Vishay CRCW040269K8FKED"),
    Part("L2", "Device:L", "3.3u", {"1": "SW5", "2": "+5V"}, "Inductor_SMD:L_Wuerth_MAPI-3020",
         "Wurth 74438336033", note="Block 06 eq. 15-18: WE-MAPI 3020, 3.3 uH, 2.0 mm tall"),
    C("C13", "22u 10V", "+5V", "GND", "0805", "Cal-Chip GMC21X7R226M10NT",
      note="Block 06, TI Table 10-2: C13 + C21 for >= 10 uF effective"),
    C("C21", "22u 10V", "+5V", "GND", "0805", "Cal-Chip GMC21X7R226M10NT"),
    Part("U3", "Regulator_Linear:TLV75733PDBV", "TLV75733PDBVR",
         {"1": "+5V", "3": "+5V", "2": "GND", "5": "+3V3"}, "Package_TO_SOT_SMD:SOT-23-5", "TI TLV75733PDBVR",
         nc=["4"], note="Block 06 sec. 12: the 1 A member of the TLV755 family, same pinout (TLV75533 had 0 stock)"),
    C("C14", "2.2u", "+5V", "GND", "0603", "Murata GRM188R71A225KE15D", note="Block 06 sec. 10: 0.47 uF effective"),
    C("C15", "2.2u", "+3V3", "GND", "0603", "Murata GRM188R71A225KE15D"),
    Part("FB1", "Device:FerriteBead_Small", "BLM18PG221", {"1": "+3V3", "2": "+3V3A"}, "Inductor_SMD:L_0603_1608Metric",
         "Murata BLM18PG221SN1D"),
    C("C16", "1u", "+3V3A", "GND", mpn=MLCC_1U),
    C("C17", "100n", "+3V3A", "GND", mpn=MLCC_100N),
    # +3V3A damper (block 06 sec. 13): series R-C across the FB1 / cap resonance, Q 9.2 -> damped, 11.1 -> 1.3 ohm
    R("R13", "1.0", "+3V3A", "DAMP3V3A", mpn="Vishay CRCW04021R00FKED",
      note="Block 06 sec. 13: +3V3A damper, near C16 / C65"),
    C("C1", "4.7u", "DAMP3V3A", "GND", "0603", "Cal-Chip GMC10X7R475K10NT", note="Block 06 sec. 13: damper"),
    FLAG("#FLG03", "+16V"),
    FLAG("#FLG04", "+5V"),
    FLAG("#FLG05", "+3V3A"),
])

# --------------------------------------------------------------------------- 3. power stage
# Two-shunt current sensing (phases A and C, the same scheme as ODrive v3): with only two
# shunts both fit on the top side in the gaps between the high-side FETs, which halves the
# commutation loop (5.0 -> ~2.7 nH, sim/loop_inductance.py). Phase B's low side goes
# straight to GND and ib = -(ia + ic).
SHUNTED = "AC"
stage = []
for i, ph in enumerate("ABC"):
    n = i * 2
    ls = "LS%s" % ph if ph in SHUNTED else "GND"
    stage += [
        Part("Q%d" % (n + 1), "Transistor_FET:Q_NMOS_SSSGD_AvalancheRated", "ISC022N10NM6",
             {"4": "GH%s_G" % ph, "5": "VBUS", "1": "PH%s" % ph, "2": "PH%s" % ph, "3": "PH%s" % ph},
             FP["FET"], "Infineon ISC022N10NM6ATMA1", note="100 V, 2.2 mOhm, PG-TSON-8"),
        Part("Q%d" % (n + 2), "Transistor_FET:Q_NMOS_SSSGD_AvalancheRated", "ISC022N10NM6",
             {"4": "GL%s_G" % ph, "5": "PH%s" % ph, "1": ls, "2": ls, "3": ls},
             FP["FET"], "Infineon ISC022N10NM6ATMA1"),
        R("R%d" % (20 + n), "2.2", "GH%s" % ph, "GH%s_G" % ph, mpn=R_GATE,
          note="Blocks 01, 02 gate loop: Q 2.5-3.4 at 0 ohm, >= 1.43 ohm for Q <= 1"),
        R("R%d" % (21 + n), "2.2", "GL%s" % ph, "GL%s_G" % ph, mpn=R_GATE),
        C("C%d" % (22 + i * 4), "100n 100V", "VBUS", "GND", "0603", "Murata GRM188R72A104KA35D",
          note="Place across HS drain / LS source"),
        R("R%d" % (30 + i), "2.2", "PH%s" % ph, "SNUB%s" % ph, "1206", "Vishay CRCW12062R20FKEAHP", dnp=True,
          note="DNP; fit with C23, C27, C31 only for the first double-pulse comparison; 0.40 W at 60 V, 50 kHz"),
        C("C%d" % (23 + i * 4), "2.2n 100V", "SNUB%s" % ph, "GND", "0603", "TDK C1608C0G2A222J080AA", dnp=True,
          note="Block 01 snubbers: C0G, still DNP; orderable if fitted"),
        Part("J%d" % (10 + i), "Connector_Generic:Conn_01x01", "Phase %s" % ph, {"1": "PH%s" % ph}, FP["PHASE"],
             "", note="Motor lead solder pad"),
    ]
    if ph in SHUNTED:
        # D36 (24 Dec 2026): from the high-side drain to the low-side source BEFORE the shunt, so the fast current at
        # high-side turn-off does not cross the shunt and pull SHx (U4) under its -10 V rating. C25 / R34, C33 / R36.
        stage += [
            C("C%d" % (25 + i * 4), "220n 100V", "VBUS", "DMP%s" % ph, "0805", "Murata GRM21AR72A224KAC5L",
              note="Change list 18 (D36): VBUS to the low-side source before the shunt, in series with 47 mohm; "
                   "X7R, about 0.12 uF at 60 V (ASSUMED)"),
            R("R%d" % (34 + i), "47m", "DMP%s" % ph, ls, "0603", "Vishay WSLP0603R0470FEA",
              note="Change list 18 (D36): damps the 220 nF beside it; 0.4 W metal strip for the pulse at every edge "
                   "(1.1 uJ, 23 A at 45 A)"),
        ]
        stage.append(Part("RS%d" % (i + 1), "Device:R_Shunt", "0.5m",
                          {"1": "LS%s" % ph, "4": "GND", "2": "SP%s" % ph, "3": "SN%s" % ph}, FP["SHUNT"],
                          "Bourns CSS2H-2512R-L500FE",
                          note="Top side between the FETs. 2-terminal metal strip, 6 W (70 C terminal), +/-100 ppm/K "
                               "with terminals; Kelvin taps on the inner pad edges (Bourns recommended pad layout). "
                               "The 0.5 mOhm Vishay WSK2512 had no DigiKey / Mouser / Arrow stock on 5 Dec 2026"))
stage += [
    Part("TH1", "Device:Thermistor_NTC", "10k NTC", {"1": "TEMP_FET", "2": "GND"}, "Resistor_SMD:R_0603_1608Metric",
         "Murata NCU18XH103F60RB", note="Block 08 thermistors: NCU18 replaces the NFND NCP18, same R25 and B"),
    R("R33", "10k", "+3V3A", "TEMP_FET", mpn=R_10K),
    C("C32", "100n", "TEMP_FET", "GND", mpn=MLCC_100N),
]
sheet("power_stage", "Three-phase bridge, shunts, motor pads", stage)

# --------------------------------------------------------------------------- 4. gate driver
sheet("gate_driver", "DRV8353S gate driver and current-sense amplifiers", [
    Part("U4", "better_md80:DRV8353SRTA", "DRV8353FSRTAR",
         {"3": "+16V", "4": "VDRAIN", "2": "CPH", "1": "CPL", "5": "VCP", "40": "VGLS", "38": "DVDD", "24": "+3V3A",
          "32": "INHA", "33": "INLA", "34": "INHB", "35": "INLB", "36": "INHC", "37": "INLC", "31": "DRV_EN",
          "30": "DRV_nCS", "29": "DRV_SCK", "28": "DRV_MOSI", "27": "DRV_MISO", "26": "DRV_nFAULT",
          "39": "GND", "25": "GND", "41": "GND",
          "6": "GHA", "7": "PHA", "8": "GLA", "9": "SPA", "10": "SNA",
          "15": "GHB", "14": "PHB", "13": "GLB", "12": "GND", "11": "GND",
          "16": "GHC", "17": "PHC", "18": "GLC", "19": "SPC", "20": "SNC",
          "23": "SOA_DRV", "22": "SOB_DRV", "21": "SOC_DRV"},
         "Package_DFN_QFN:Texas_RHA0040B_VQFN-40-1EP_6x6mm_P0.5mm_EP4.15x4.15mm", "TI DRV8353FSRTAR",
         note="VM from the +16V rail (block 05) so gate-drive losses do not scale with VBUS. DRV8353FS: the functional-safety "
              "DRV8353S, same 40-pin map and IDRIVE codes (TI SLVSFV1); the DRV8353SRTAR had no stock"),
    *[C(ref, "10u 50V", "+16V", "GND", "1206", VM_MPN,
        note="Block 02 VM capacitor: one of three in parallel within about 10 mm of U4 pin 3. TI asks >= 10 uF on VM; "
             "read as effective at 16.64 V over -40 to 125 C, each part keeps 4.26 uF worst, three give 12.8 uF")
      for ref in ("C40", "C77", "C78")],
    C("C41", "100n 50V", "+16V", "GND", mpn="Murata GRM155R71H104KE14J"),
    C("C42", "100n 100V", "VBUS", "GND", "0603", "Murata GRM188R72A104KA35D",
      note="VBUS HF bypass on the bottom beside C6, near the bus input J1 / D1 (block 05). U1's input capacitor is C2"),
    C("C43", "47n 100V", "CPH", "CPL", "0603", "Yageo CC0603KRX7R0BB473"),
    C("C44", "1u 25V", "VCP", "VDRAIN", "0603", MLCC_1U_25V),
    # VDRAIN (block 02 VDRAIN): the charge-pump current flows through R82, so it stays small (22 ohm put 0.27-0.41 V
    # on the high-side VDS monitor, against a 100 mV budget). tau = R82 C76 is 4 ns; block 02 needs <= 8.4 ns
    # for VDRAIN to track the bus ripple (13 Dec 2026 review S1/P7; was 50 ns). The 2 V/us VDRAIN
    # slew limit is met by the system pre-charge requirement, not by this filter.
    R("R82", "1.8", "VBUS", "VDRAIN", "0603", "Rohm ESR03EZPF1R80",
      note="Block 02 VDRAIN: tau about 4 ns with C76 (needs <= 8.4 ns to track bus ripple); owner 13 Dec 2026, "
           "was 1 ohm / 47 nF"),
    C("C76", "2.2n 100V", "VDRAIN", "GND", "1206", "KEMET C1206C222J1GACTU",
      note="Block 02 VDRAIN: C0G; owner 13 Dec 2026, was 47 nF"),
    FLAG("#FLG06", "VDRAIN"),
    C("C45", "1u 25V", "VGLS", "GND", "0603", MLCC_1U_25V),
    C("C46", "1u 25V", "DVDD", "GND", "0603", MLCC_1U_25V, note="Block 02: 25 V 0603 for DC-bias margin"),
    C("C47", "100n", "+3V3A", "GND", mpn=MLCC_100N, note="VREF"),
    R("R40", "10k", "+3V3", "DRV_nFAULT", mpn=R_10K),
    R("R41", "1.0k", "+3V3", "DRV_MISO", mpn="Panasonic ERJ-2RKF1001X",
      note="Block 02 logic pins: SDO open-drain rise allows 5 MHz SPI (10k limited it to 2.3 MHz)"),
    R("R42", "100k", "DRV_EN", "GND", mpn="Panasonic ERJ-2RKF1003X"),
    # CSA output filter (block 04 SOx filter): 47 ohm at U4 isolates the amplifier from the 470 pF at U5's ADC pin
    R("R43", "47", "SOA_DRV", "SOA", mpn="Panasonic ERJ-2RKF47R0X", note="Block 04 output filter: at U4 pin 23"),
    R("R44", "47", "SOB_DRV", "SOB", mpn="Panasonic ERJ-2RKF47R0X", note="Block 04 output filter: at U4 pin 22"),
    R("R45", "47", "SOC_DRV", "SOC", mpn="Panasonic ERJ-2RKF47R0X", note="Block 04 output filter: at U4 pin 21"),
    C("C48", "470p", "SOA", "GND", mpn="Murata GRM1555C1H471JA01D",
      note="CSA output filter at U5 pin 8 (2.34 mm, pad to pin centre), behind R43 (block 04 SOx filter)"),
    C("C49", "470p", "SOB", "GND", mpn="Murata GRM1555C1H471JA01D",
      note="At U5 pin 9 (4.97 mm), behind R44 (block 04)"),
    C("C50", "470p", "SOC", "GND", mpn="Murata GRM1555C1H471JA01D",
      note="At U5 pin 10 (3.88 mm), behind R45 (block 04); move closer on the next layout pass"),
])

# --------------------------------------------------------------------------- 5. MCU
# STM32G491CCT6, LQFP-48 (ST open pin data STM32G491C(C-E)Tx). No STM32G4 in the 48-pin QFN had stock at DigiKey,
# Mouser or Arrow on 5 Dec 2026. Same port pins as the G474 QFN design except that the LQFP has no PC4 / PC6 / PC10 /
# PC11: DRV_EN moves to PC15, DRV_nFAULT to PB2 (In4 lane to the driver), LED_RED to PC14 (active low: PC13-PC15 must
# not source current).
mcu_pins = {
    "1": "+3V3", "24": "+3V3", "36": "+3V3", "48": "+3V3", "21": "+3V3A", "20": "+3V3A",
    "19": "GND", "23": "GND", "35": "GND", "47": "GND",
    "8": "SOA", "9": "SOB", "10": "SOC", "11": "VBUS_SENSE",
    "12": "DRV_nCS", "13": "DRV_SCK", "14": "DRV_MISO", "15": "DRV_MOSI",
    "30": "INHA", "31": "INHB", "32": "INHC", "27": "INLA", "28": "INLB", "29": "INLC",
    "33": "CAN_RX", "34": "CAN_TX", "37": "SWDIO", "38": "SWCLK", "39": "ENC_nCS",
    "16": "TEMP_FET", "17": "TEMP_MOTOR",
    "40": "SPI3_SCK", "41": "SPI3_MISO", "42": "SPI3_MOSI",
    "43": "AUX_GPIO1", "44": "AUX_GPIO2", "45": "BOOT0", "46": "AUX_nCS",
    "22": "RS422_TX", "25": "RS422_RX", "26": "CAN_TERM_EN",
    "4": "DRV_EN", "18": "DRV_nFAULT", "3": "LED_RED", "2": "LED_GREEN",
    "5": "HSE_IN", "6": "HSE_OUT", "7": "NRST",
}
sheet("mcu", "STM32G491 MCU, clock, debug, status LEDs", [
    Part("U5", "MCU_ST_STM32G4:STM32G491CCTx", "STM32G491CCT6", mcu_pins,
         "Package_QFP:LQFP-48_7x7mm_P0.5mm", "ST STM32G491CCT6",
         note="170 MHz M4F, 256 KB flash, FDCAN, CORDIC / FMAC; uses TIM1, ADC1-3, FDCAN1, SPI1, SPI3, USART3"),
    C("C60", "100n", "+3V3", "GND", mpn=MLCC_100N),
    C("C61", "100n", "+3V3", "GND", mpn=MLCC_100N),
    C("C62", "100n", "+3V3", "GND", mpn=MLCC_100N),
    C("C63", "100n", "+3V3", "GND", mpn=MLCC_100N, note="VBAT"),
    C("C64", "4.7u", "+3V3", "GND", "0603", "Cal-Chip GMC10X7R475K10NT"),
    C("C65", "1u", "+3V3A", "GND", mpn=MLCC_1U, note="VDDA"),
    C("C66", "100n", "+3V3A", "GND", mpn=MLCC_100N, note="VREF+"),
    C("C67", "100n", "NRST", "GND", mpn=MLCC_100N),
    R("R60", "10k", "BOOT0", "GND", mpn=R_10K),
    # ECX-32 at 8 MHz: CL 10 pF, ESR 400 ohm max, C0 5 pF max. gm_crit = 4 ESR (2 pi f)^2 (C0 + CL)^2 = 0.91 mA/V,
    # under the STM32G491 HSE Gm(crit) max of 1.5 mA/V (DS13122). Load caps 2 x (CL - ~4 pF stray) = 12 pF.
    Part("Y1", "Device:Crystal_GND24_Small", "8MHz", {"1": "HSE_IN", "3": "HSE_OUT_X", "2": "GND", "4": "GND"},
         "Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm", "ECS ECS-80-10-33-CGN-TR3",
         note="HSE for FDCAN bit timing at 8 Mbit/s; ECX-32, CL 10 pF, -40 to 85 C"),
    C("C68", "12p", "HSE_IN", "GND", mpn="Murata GRM1555C1H120JA01D"),
    C("C69", "12p", "HSE_OUT_X", "GND", mpn="Murata GRM1555C1H120JA01D"),
    R("R63", "0", "HSE_OUT", "HSE_OUT_X", mpn=R_0R,
      note="Block 07 clock, AN2867 sec. 3.5: footprint for a drive-level resistor REXT in series with OSC_OUT"),
    Part("J6", "Connector:Conn_ARM_SWD_TagConnect_TC2030-NL", "TC2030-NL",
         {"1": "+3V3", "5": "GND", "3": "NRST", "4": "SWCLK", "2": "SWDIO"},
         "Connector:Tag-Connect_TC2030-IDC-NL_2x03_P1.27mm_Vertical", "", nc=["6"],
         note="Cable: Tag-Connect TC2030-CTX-NL. Pin 1 senses +3V3 only; the probe must not supply it."),
    # PC13-PC15 sink at most 3 mA and must not source current (STM32G491 datasheet, pinout note 2): both LEDs sink
    # into their pins, active low. Green: 2.65 V typical at 2 mA, so about (3.3 - 2.65 V) / 1k = 0.65 mA. PC15
    # drives DRV_EN, a logic input with a 100k pull-down (33 uA), at low speed.
    R("R61", "1k", "LED_GREEN", "LED_G_K", mpn="Panasonic ERJ-2RKF1001X"),
    Part("D60", "Device:LED", "Green", {"1": "LED_G_K", "2": "+3V3"}, FP["LED0603"], "Kingbright APTD1608LZGCK",
         note="Active low: PC13 sinks about 0.65 mA (forward voltage 2.65 V typical at 2 mA)"),
    # PC14 likewise sinks the red LED (active low)
    R("R62", "1.5k", "LED_RED", "LED_R_K", mpn="Panasonic ERJ-2RKF1501X",
      note="Block 07 GPIO: PC13-PC15 total 3.11 -> 2.49 mA (limit 3 mA)"),
    Part("D61", "Device:LED", "Red", {"1": "LED_R_K", "2": "+3V3"}, FP["LED0603"], "Kingbright APTD1608LSURCK",
         note="Active low: PC14 sinks"),
])

# --------------------------------------------------------------------------- 6. comms and sensors
sheet("comms_sensors", "CAN-FD, onboard encoder, AUX encoder ports, motor thermistor", [
    Part("U6", "Interface_CAN_LIN:TJA1051T-3", "TCAN1044AEV",
         {"1": "CAN_TX", "4": "CAN_RX", "5": "+3V3", "8": "GND", "3": "+5V", "2": "GND", "7": "CANH", "6": "CANL"},
         "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", "TI TCAN1044AEVDRQ1",
         note="8 Mbit/s CAN-FD, VIO 3.3 V, +/-58 V bus fault; TJA1051T/3 pinout (TXD GND VCC RXD VIO CANL CANH STB)"),
    C("C70", "100n", "+5V", "GND", mpn=MLCC_100N),
    C("C71", "100n", "+3V3", "GND", mpn=MLCC_100N),
    Part("D70", "Device:D_TVS_Dual_AAC", "PESD2CANFD60LT-Q", {"1": "CANH", "2": "CANL", "3": "GND"},
         "Package_TO_SOT_SMD:SOT-23", "Nexperia PESD2CANFD60LT-QR",
         note="Block 08 CAN ESD: 60 V working, <= 6 pF; same SOT-23 pins as the PESD2CAN"),
    Part("K1", "better_md80:G3VM-101UR", "G3VM-101UR",
         {"1": "TERM_LED", "2": "GND", "4": "CANH", "3": "TERM_MID"}, "better_md80:Omron_VSON-4_2.45x1.45mm",
         "Omron G3VM-101UR(TR05)",
         note="Block 08 termination: software termination switch, 100 V MOSFET relay, Ron <= 14 ohm (the CPC1017N "
              "is obsolete). Pins 1 anode, 2 cathode, 3 / 4 output"),
    R("R70", "270", "CAN_TERM_EN", "TERM_LED", mpn=R_270, note="Block 08: K1 LED current 5.4-8.8 mA"),
    R("R71", "107", "TERM_MID", "CANL", "0805", "Panasonic ERJ-6ENF1070V",
      note="Block 08: 107 + K1 on-resistance gives 105.9-128.7 ohm total termination; 0805 for the worst CAN "
           "traffic (84 mW against 103 mW at 85 C)"),
    Part("U7", "Sensor_Magnetic:AS5047D", "AS5147P",
         {"4": "SPI3_MOSI", "3": "SPI3_MISO", "2": "SPI3_SCK", "1": "ENC_nCS", "12": "ENC_V3", "5": "GND",
          "11": "+3V3", "13": "GND"},
         "Package_SO:TSSOP-14_4.4x5mm_P0.65mm", "Infineon AS5147P-HTSM-TSSOP14",
         nc=["7", "6", "14", "10", "9", "8"],
         note="14-bit on-axis encoder, bottom side at rotation axis, same TSSOP-14 height as MD80. AS5147P: the "
              "AEC-Q100 AS5047P, same pins and registers (datasheets compared 5 Dec 2026); the AS5047P had no "
              "DigiKey / Mouser / Arrow stock"),
    R("R81", "0", "+3V3", "ENC_V3", mpn=R_0R, note="3.3 V mode: VDD3V3 tied to VDD"),
    C("C72", "100n", "+3V3", "GND", mpn=MLCC_100N),
    C("C73", "1u", "+3V3", "GND", mpn=MLCC_1U),
    Part("J3", "Connector_Generic:Conn_01x06", "AUX1 SPI enc",
         {"1": "+5V_AUX", "2": "GND", "3": "AUX_nCS_C", "4": "AUX_SCK", "5": "AUX_MOSI", "6": "AUX_MISO"},
         FP["AUX1"], "Molex 0530480610", note="Molex 53048-0610; MD80 AUX1 pinout; tin (the gold -0650 is obsolete)"),
    R("R72", "470", "SPI3_SCK", "AUX_SCK", mpn=R_470,
      note="Block 08 AUX: a +5V short at the connector puts <= 3.5 mA into U7's input clamp and <= 58 mW in "
           "the resistor (82 mW at 85 C)"),
    R("R73", "470", "SPI3_MISO", "AUX_MISO", mpn=R_470, note="Block 08 AUX MISO"),
    R("R74", "470", "SPI3_MOSI", "AUX_MOSI", mpn=R_470, note="Block 08 AUX: as R72"),
    R("R75", "470", "AUX_nCS", "AUX_nCS_C", mpn=R_470, note="Block 08 AUX: <= 58 mW in a +5V short"),
    # AUX 5 V limiter (block 08 AUX 5 V): a shorted encoder cable must not take +5V (and the MCU) down.
    # TPS2552 SOT-23-6 (TI SLVS841): 1 IN, 2 GND, 3 EN (active low), 4 FAULT (open drain), 5 ILIM, 6 OUT.
    Part("U9", "better_md80:TPS2552DBV", "TPS2552DBVR",
         {"1": "+5V", "2": "GND", "3": "GND", "5": "ILIM_AUX", "6": "+5V_AUX"}, "Package_TO_SOT_SMD:SOT-23-6",
         "TI TPS2552DBVR", nc=["4"],
         note="Block 08 AUX 5 V: limit 232-306 mA with R85; EN tied low (on); FAULT unused (no free MCU pin)"),
    R("R85", "100k", "ILIM_AUX", "GND", mpn="Panasonic ERJ-2RKF1003X", note="Block 08: R_ILIM"),
    C("C79", "100n", "+5V", "GND", mpn=MLCC_100N,
      note="Block 08: TPS2552 IN bypass at the pins, 100 nF nominal (TI asks 0.1 uF); "
           "about 70 nF effective at 5.17 V worst"),
    C("C80", "1u", "+5V_AUX", "GND", mpn=MLCC_1U, note="Block 08: TPS2552 OUT"),
    Part("U8", "Interface_UART:MAX3490xSA", "MAX3490EESA+",
         {"1": "+3V3", "4": "GND", "2": "RS422_RX", "3": "RS422_TX", "8": "RS422_A", "7": "RS422_B",
          "6": "RS422_Z", "5": "RS422_Y"}, "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", "Analog MAX3490EESA+",
         note="Full-duplex RS-422 for AksIM-2 / Orbis"),
    # Pulls for inputs that float while the MCU is in reset, blank or has no AksIM-2 configured (22 Dec 2026): the
    # MAX3490's driver has no enable, and the AS5147P's digital inputs must not float.
    R("R86", "100k", "+3V3", "RS422_TX", mpn="Panasonic ERJ-2RKF1003X", note="Holds U8 DI high (idle) until USART3 runs"),
    R("R87", "100k", "SPI3_SCK", "GND", mpn="Panasonic ERJ-2RKF1003X", note="Holds U7 CLK low until SPI3 runs"),
    R("R88", "100k", "SPI3_MOSI", "GND", mpn="Panasonic ERJ-2RKF1003X", note="Holds U7 MOSI low until SPI3 runs"),
    C("C74", "100n", "+3V3", "GND", mpn=MLCC_100N),
    R("R76", "120", "RS422_A", "RS422_B", "0603", "Panasonic ERJ-PA3F1200V",
      note="RX termination; 0.33 W part: a 3 V differential idle line is 75 mW"),
    R("R83", "680", "RS422_A", "+3V3", mpn="Panasonic ERJ-2RKF6800X",
      note="Block 08 RS-422 fail-safe bias with R84: idle input 0.258 V"),
    R("R84", "680", "RS422_B", "GND", mpn="Panasonic ERJ-2RKF6800X", note="Block 08 RS-422 fail-safe bias"),
    Part("J4", "Connector_Generic:Conn_01x08", "AUX2 RS422",
         {"1": "+5V_AUX", "2": "GND", "3": "AUX_GPIO1_C", "4": "AUX_GPIO2_C", "5": "RS422_Y", "6": "RS422_Z",
          "7": "RS422_A", "8": "RS422_B"}, FP["AUX2"], "Molex 0530480810", note="Molex 53048-0810; MD80 AUX2 pinout; tin (the gold -0850 is obsolete)"),
    R("R77", "470", "AUX_GPIO1", "AUX_GPIO1_C", mpn=R_470,
      note="Block 08 AUX: a short at the connector stays <= 11 mA per pin and <= 58 mW"),
    R("R78", "470", "AUX_GPIO2", "AUX_GPIO2_C", mpn=R_470, note="Block 08 AUX: as R77"),
    Part("J5", "Connector_Generic:Conn_01x02", "Motor NTC", {"1": "TEMP_MOTOR_C", "2": "GND"}, FP["NTC"],
         "", note="Solder pads for MAB motor thermistor"),
    R("R79", "10k", "+3V3A", "TEMP_MOTOR_C", mpn=R_10K),
    R("R80", "1k", "TEMP_MOTOR_C", "TEMP_MOTOR", mpn="Panasonic ERJ-2RKF1001X"),
    C("C75", "100n", "TEMP_MOTOR", "GND", mpn=MLCC_100N),
    Part("MECH1", "Mechanical:MountingHole", "MD80 v3 holes", {}, "better_md80:MD80_V3_Mechanical",
         note="4x M2.5 holes + Micro-Fit peg holes at MD80 v3.0 coordinates"),
])
