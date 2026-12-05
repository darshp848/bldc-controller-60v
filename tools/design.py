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
    FET="Package_TO_SOT_SMD:TDSON-8-1",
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


BULK_MPN = "TDK C3216X7S2A225K160AB"
# Generic small parts. X7R or C0G throughout; 1 uF is the 10 V part so it also serves the +5 V rail (C14).
MLCC_100N = "Murata GRM155R71C104KA88J"     # 100 nF 16 V X7R 0402
MLCC_1U = "Cal-Chip GMC04X7R105K10NT"       # 1 uF 10 V X7R 0402
MLCC_1U_25V = "Yageo CC0603KRX7R8BB105"     # 1 uF 25 V X7R 0603
R_0R = "Panasonic ERJ-2GE0R00X"
R_10K = "Vishay CRCW040210K0FKED"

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
         "Littelfuse 5.0SMDJ60A", note="5 kW TVS, VRWM 60 V, VC 96.8 V @ 51.6 A; sized by sim/bus_surge.py"),
] + [C("C%d" % (100 + k), "2.2u 100V", "VBUS", "GND", "1206", BULK_MPN,
        note="DC-link row, 12 top + 12 bottom as on MD80" if k == 0 else "") for k in range(24)] + [
    R("R1", "100k", "VBUS", "VBUS_SENSE", "0603", "Vishay CRCW0603100KFKEA",
      note="VBUS divider 20.6:1, 68 V -> 3.30 V; 0603 for its 75 V rating"),
    R("R2", "5.1k", "VBUS_SENSE", "GND", "0402", "Panasonic ERJ-2RKF5101X"),
    C("C4", "10n", "VBUS_SENSE", "GND", mpn="Murata GRM155R71H103KA88D"),
    FLAG("#FLG01", "VBUS"),
    FLAG("#FLG02", "GND"),
])

# --------------------------------------------------------------------------- 2. regulators
sheet("regulators", "Auxiliary supplies: 60V->12V->5V->3.3V", [
    # LM5017 (TI SNVS783): the LM5164 had no stock at DigiKey, Mouser, Arrow or TI on 5 Dec 2026. Same DDA
    # (SO PowerPAD-8) package and pins 1-5, 7, 8; pin 6 is VCC (7.6 V bias, 1 uF) where the LM5164 had PGOOD, and RON
    # goes to VIN instead of GND. 100 V, 600 mA; current limit 0.70 / 1.02 / 1.30 A min / typ / max.
    Part("U1", "Regulator_Switching:LM5017MR", "LM5017",
         {"2": "VBUS", "3": "UVLO12", "4": "RON12", "1": "GND", "9": "GND", "7": "BST12", "8": "SW12",
          "5": "FB12", "6": "VCC12"}, "Package_SO:Texas_HSOP-8-1EP_3.9x4.9mm_P1.27mm", "TI LM5017MRE/NOPB",
         note="100 V, 600 mA COT sync buck; 12 V rail for gate drive. Load about 0.2 A (gate drive ~30 mA, 5 V "
              "rail ~0.3 A at 5 V)"),
    C("C5", "2.2u 100V", "VBUS", "GND", "1206", BULK_MPN),
    C("C6", "100n 100V", "VBUS", "GND", "0603", "Murata GRM188R72A104KA35D"),
    R("R3", "100k", "VBUS", "UVLO12", "0603", "Vishay CRCW0603100KFKEA",
      note="UVLO on at 1.225*(1+100/12.7) = 10.9 V; 20 uA hysteresis current gives off at 8.9 V"),
    R("R4", "12.7k", "UVLO12", "GND", mpn="Panasonic ERJ-2RKF1272X"),
    # fsw = Vout / (K RON), K = 9e-11 (eq. 12): 178k gives 749 kHz; the tON table's typical values (250 ns at 48 V,
    # 100k) give K = 1.2e-10, 560 kHz. tON at 100 V = K RON / VIN = 160 ns > 100 ns minimum; tOFF at 14 V in =
    # 191 ns > 144 ns minimum. Ripple 0.78 A p-p at 60 V and 560 kHz: peak 0.25 + 0.39 = 0.64 A < 0.70 A min limit.
    R("R5", "178k", "VBUS", "RON12", "0603", "Panasonic ERJ-3EKF1783V",
      note="RON to VIN (LM5017 pin 4); up to 60 V across it, 0603 is rated 75 V"),
    C("C7", "10n 50V", "BST12", "SW12", "0402", "Murata GRM155R71H103KA88D", note="LM5017 datasheet: 0.01 uF"),
    C("C3", "1u 25V", "VCC12", "GND", "0603", MLCC_1U_25V, note="LM5017 VCC (7.6 V, 8.55 V max): 1 uF"),
    Part("L1", "Device:L", "22u", {"1": "SW12", "2": "+12V"}, "Inductor_SMD:L_Wuerth_MAPI-4020",
         "Wurth 74438356220", note="WE-MAPI 4020, 22 uH, Isat 1.1 A (10 % drop) / 2.45 A (30 %), Irms 1.85 A, "
                                   "2.1 mm tall; about 12 % drop at the 1.3 A max current limit"),
    R("R6", "422k", "+12V", "FB12", mpn="Panasonic ERJ-2RKF4223X",
      note="Vout = (1.225 + FB ripple / 2) x (1 + 422/49.9): 11.9 V at 48 V in, 11.7 V at 18 V"),
    R("R7", "49.9k", "FB12", "GND", mpn="Panasonic ERJ-2RKF4992X"),
    R("R8", "56.2k", "SW12", "RIPL12", "0603", "Vishay CRCW060356K2FKEA",
      note="Type 3 ripple (LM5017 eq. 7): Rr Cr <= (VIN(min) - VOUT) tON / 25 mV = 214 us at 18 V in, so Rr <= "
           "64.7k with Cr 3.3 nF. FB ripple 29 mV at 18 V, 65-86 mV at 48 V. Up to 48 V across it; 0603 is 75 V"),
    C("C8", "3.3n", "RIPL12", "+12V", mpn="Murata GRM1555C1H332JE01D", note="Cr"),
    C("C9", "100n 25V", "RIPL12", "FB12", mpn="Murata GRM155R71E104KE14J", note="Cac; ~10.8 V DC across it"),
    C("C10", "22u 25V", "+12V", "GND", "1210", "Taiyo Yuden TMK325B7226KMHT"),
    C("C11", "1u 25V", "+12V", "GND", "0603", MLCC_1U_25V),
    Part("U2", "Regulator_Switching:TPS62163DSG", "TPS62163DSGT",
         {"2": "+12V", "3": "+12V", "1": "GND", "4": "GND", "9": "GND", "7": "SW5", "6": "+5V", "5": "GND"},
         "Package_SON:Texas_DSG0008A_WSON-8-1EP_2x2mm_P0.5mm_EP0.9x1.6mm", "TI TPS62163DSGT",
         nc=["8"], note="Fixed 5.0 V, 1 A; FB tied to GND for fixed version. DSGT = 250-piece reel of the same "
                        "part (DSGR, the 3000 reel, had no DigiKey or Mouser stock on 5 Dec 2026)"),
    C("C12", "10u 25V", "+12V", "GND", "0805", "Cal-Chip GMC21X7R106K25NT",
      note="X7R; Murata GRM21BZ71E106KE15L is the same grade"),
    Part("L2", "Device:L", "2.2u", {"1": "SW5", "2": "+5V"}, "Inductor_SMD:L_1008_2520Metric",
         "Murata DFE252012F-2R2M"),
    C("C13", "22u 10V", "+5V", "GND", "0805", "Cal-Chip GMC21X7R226M10NT",
      note="X7R; Murata GRM21BZ71A226ME15L is the same grade"),
    Part("U3", "Regulator_Linear:TLV75533PDBV", "TLV75533PDBVR",
         {"1": "+5V", "3": "+5V", "2": "GND", "5": "+3V3"}, "Package_TO_SOT_SMD:SOT-23-5", "TI TLV75533PDBVR",
         nc=["4"]),
    C("C14", "1u", "+5V", "GND", mpn=MLCC_1U),
    C("C15", "2.2u", "+3V3", "GND", "0603", "Murata GRM188R71A225KE15D"),
    Part("FB1", "Device:FerriteBead_Small", "BLM18PG221", {"1": "+3V3", "2": "+3V3A"}, "Inductor_SMD:L_0603_1608Metric",
         "Murata BLM18PG221SN1D"),
    C("C16", "1u", "+3V3A", "GND", mpn=MLCC_1U),
    C("C17", "100n", "+3V3A", "GND", mpn=MLCC_100N),
    FLAG("#FLG03", "+12V"),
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
             FP["FET"], "Infineon ISC022N10NM6ATMA1", note="100 V, 2.2 mOhm, SuperSO8"),
        Part("Q%d" % (n + 2), "Transistor_FET:Q_NMOS_SSSGD_AvalancheRated", "ISC022N10NM6",
             {"4": "GL%s_G" % ph, "5": "PH%s" % ph, "1": ls, "2": ls, "3": ls},
             FP["FET"], "Infineon ISC022N10NM6ATMA1"),
        R("R%d" % (20 + n), "0", "GH%s" % ph, "GH%s_G" % ph, mpn=R_0R, note="Gate resistor, tune for ringing"),
        R("R%d" % (21 + n), "0", "GL%s" % ph, "GL%s_G" % ph, mpn=R_0R),
        C("C%d" % (22 + i * 4), "100n 100V", "VBUS", "GND", "0603", "Murata GRM188R72A104KA35D",
          note="Place across HS drain / LS source"),
        R("R%d" % (30 + i), "2.2", "PH%s" % ph, "SNUB%s" % ph, "1206", "Vishay CRCW12062R20FKEAHP", dnp=True,
          note="RC snubber; fit on first boards (sim/double_pulse.py); dissipates 0.32 W (2.2n, 60 V, 40 kHz), "
               "part rated 0.75 W"),
        C("C%d" % (23 + i * 4), "2.2n 100V", "SNUB%s" % ph, "GND", "0603", dnp=True),
        Part("J%d" % (10 + i), "Connector_Generic:Conn_01x01", "Phase %s" % ph, {"1": "PH%s" % ph}, FP["PHASE"],
             "", note="Motor lead solder pad"),
    ]
    if ph in SHUNTED:
        stage.append(Part("RS%d" % (i + 1), "Device:R_Shunt", "0.5m",
                          {"1": "LS%s" % ph, "4": "GND", "2": "SP%s" % ph, "3": "SN%s" % ph}, FP["SHUNT"],
                          "Bourns CSS2H-2512R-L500FE",
                          note="Top side between the FETs. 2-terminal metal strip, 6 W (70 C terminal), +/-100 ppm/K "
                               "with terminals; Kelvin taps on the inner pad edges (Bourns recommended pad layout). "
                               "The 0.5 mOhm Vishay WSK2512 had no DigiKey / Mouser / Arrow stock on 5 Dec 2026"))
stage += [
    Part("TH1", "Device:Thermistor_NTC", "10k NTC", {"1": "TEMP_FET", "2": "GND"}, "Resistor_SMD:R_0603_1608Metric",
         "Murata NCP18XH103F03RB", note="Place between phase B FETs"),
    R("R33", "10k", "+3V3A", "TEMP_FET", mpn=R_10K),
    C("C32", "100n", "TEMP_FET", "GND", mpn=MLCC_100N),
]
sheet("power_stage", "Three-phase bridge, shunts, motor pads", stage)

# --------------------------------------------------------------------------- 4. gate driver
sheet("gate_driver", "DRV8353S gate driver and current-sense amplifiers", [
    Part("U4", "better_md80:DRV8353SRTA", "DRV8353FSRTAR",
         {"3": "+12V", "4": "VDRAIN", "2": "CPH", "1": "CPL", "5": "VCP", "40": "VGLS", "38": "DVDD", "24": "+3V3A",
          "32": "INHA", "33": "INLA", "34": "INHB", "35": "INLB", "36": "INHC", "37": "INLC", "31": "DRV_EN",
          "30": "DRV_nCS", "29": "DRV_SCK", "28": "DRV_MOSI", "27": "DRV_MISO", "26": "DRV_nFAULT",
          "39": "GND", "25": "GND", "41": "GND",
          "6": "GHA", "7": "PHA", "8": "GLA", "9": "SPA", "10": "SNA",
          "15": "GHB", "14": "PHB", "13": "GLB", "12": "GND", "11": "GND",
          "16": "GHC", "17": "PHC", "18": "GLC", "19": "SPC", "20": "SNC",
          "23": "SOA", "22": "SOB", "21": "SOC"},
         "Package_DFN_QFN:Texas_RHA0040B_VQFN-40-1EP_6x6mm_P0.5mm_EP4.15x4.15mm", "TI DRV8353FSRTAR",
         note="VM from 12 V rail so gate-drive losses do not scale with VBUS. DRV8353FS: the functional-safety "
              "DRV8353S, same 40-pin map and IDRIVE codes (TI SLVSFV1); the DRV8353SRTAR had no stock"),
    C("C40", "10u 25V", "+12V", "GND", "0805", "Cal-Chip GMC21X7R106K25NT",
      note="0805: a 1206 does not fit between K1 and the VDRAIN filter. DRV8353 asks >= 10 uF on VM; C41 and C10 "
           "(22 uF 1210) add to it. No 22 uF 25 V 0805 was in stock at any authorized distributor on 3 Dec 2026 "
           "(the X5R part it replaced is obsolete); Murata GRM21BC81E226ME44L (22 uF X6S) fits when it returns"),
    C("C41", "100n 25V", "+12V", "GND", mpn="Murata GRM155R71E104KE14J"),
    C("C42", "100n 100V", "VBUS", "GND", "0603", "Murata GRM188R72A104KA35D", note="VBUS HF bypass at U1's input"),
    C("C43", "47n 100V", "CPH", "CPL", "0603", "Yageo CC0603KRX7R0BB473"),
    C("C44", "1u 25V", "VCP", "VDRAIN", "0603", MLCC_1U_25V),
    # VDRAIN is rated 2 V/us max (DRV8353 abs. max table); a hot-plug edge reaches ~10 V/us. 22 ohm x ~1 uF
    # (2.2 uF 100 V at 60 V bias) slows it to about that; 1.9-4 mA VDRAIN current puts 40-90 mV on the VDS
    # monitor reference, so set VDS_LVL with that offset in mind.
    R("R82", "22", "VBUS", "VDRAIN", "0603", "Rohm ESR03EZPF22R0", note="VDRAIN slew filter, anti-surge"),
    C("C76", "2.2u 100V", "VDRAIN", "GND", "1206", BULK_MPN, note="VDRAIN slew filter"),
    FLAG("#FLG06", "VDRAIN"),
    C("C45", "1u 25V", "VGLS", "GND", "0603", MLCC_1U_25V),
    C("C46", "1u", "DVDD", "GND", mpn=MLCC_1U),
    C("C47", "100n", "+3V3A", "GND", mpn=MLCC_100N, note="VREF"),
    R("R40", "10k", "+3V3", "DRV_nFAULT", mpn=R_10K),
    R("R41", "10k", "+3V3", "DRV_MISO", mpn=R_10K),
    R("R42", "100k", "DRV_EN", "GND", mpn="Panasonic ERJ-2RKF1003X"),
    C("C48", "470p", "SOA", "GND", mpn="Murata GRM1555C1H471JA01D", note="CSA output filter, at MCU pin"),
    C("C49", "470p", "SOB", "GND", mpn="Murata GRM1555C1H471JA01D"),
    C("C50", "470p", "SOC", "GND", mpn="Murata GRM1555C1H471JA01D"),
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
         note="170 MHz M4F, 256 KB flash, FDCAN, CORDIC / FMAC, ADC1-3; uses TIM1, TIM4, ADC1 / ADC2, FDCAN1, "
              "SPI1, SPI3, USART3"),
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
    Part("Y1", "Device:Crystal_GND24_Small", "8MHz", {"1": "HSE_IN", "3": "HSE_OUT", "2": "GND", "4": "GND"},
         "Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm", "ECS ECS-80-10-33-CGN-TR3",
         note="HSE for FDCAN bit timing at 8 Mbit/s; ECX-32, CL 10 pF, -40 to 85 C"),
    C("C68", "12p", "HSE_IN", "GND", mpn="Murata GRM1555C1H120JA01D"),
    C("C69", "12p", "HSE_OUT", "GND", mpn="Murata GRM1555C1H120JA01D"),
    Part("J6", "Connector:Conn_ARM_SWD_TagConnect_TC2030-NL", "TC2030-NL",
         {"1": "+3V3", "5": "GND", "3": "NRST", "4": "SWCLK", "2": "SWDIO"},
         "Connector:Tag-Connect_TC2030-IDC-NL_2x03_P1.27mm_Vertical", "", nc=["6"]),
    # PC13-PC15 sink at most 3 mA and must not source current (STM32G491 datasheet, pinout note 2): both LEDs sink
    # into their pins, active low, (3.3 - ~2 V) / 1k = 1.3 mA. PC15 drives DRV_EN, a logic input with a 100k
    # pull-down (33 uA), at low speed.
    R("R61", "1k", "LED_GREEN", "LED_G_K", mpn="Panasonic ERJ-2RKF1001X"),
    Part("D60", "Device:LED", "Green", {"1": "LED_G_K", "2": "+3V3"}, FP["LED0603"], "Kingbright APTD1608LZGCK",
         note="Active low: PC13 sinks"),
    # PC14 likewise sinks the red LED (active low)
    R("R62", "1k", "LED_RED", "LED_R_K", mpn="Panasonic ERJ-2RKF1001X"),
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
    Part("D70", "Device:D_TVS_Dual_AAC", "PESD2CAN", {"1": "CANH", "2": "CANL", "3": "GND"},
         "Package_TO_SOT_SMD:SOT-23", "Nexperia PESD2CAN,215"),
    Part("K1", "Relay_SolidState:CPC1017N", "CPC1017N",
         {"1": "TERM_LED", "2": "GND", "4": "CANH", "3": "TERM_MID"}, "Package_SO:SOP-4_3.8x4.1mm_P2.54mm",
         "IXYS CPC1017NTR", note="Software termination switch (60 V PhotoMOS)"),
    R("R70", "680", "CAN_TERM_EN", "TERM_LED", mpn="Panasonic ERJ-2RKF6800X"),
    R("R71", "110", "TERM_MID", "CANL", "0603", "Panasonic ERJ-3EKF1100V",
      note="110 + K1 on-resistance (16 ohm max) <= 130 ohm"),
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
         {"1": "+5V", "2": "GND", "3": "AUX_nCS_C", "4": "AUX_SCK", "5": "AUX_MOSI", "6": "AUX_MISO"},
         FP["AUX1"], "Molex 0530480610", note="Molex 53048-0610; MD80 AUX1 pinout; tin (the gold -0650 is obsolete)"),
    R("R72", "33", "SPI3_SCK", "AUX_SCK", mpn="Panasonic ERJ-2RKF33R0X"),
    R("R73", "33", "SPI3_MISO", "AUX_MISO", mpn="Panasonic ERJ-2RKF33R0X"),
    R("R74", "33", "SPI3_MOSI", "AUX_MOSI", mpn="Panasonic ERJ-2RKF33R0X"),
    R("R75", "33", "AUX_nCS", "AUX_nCS_C", mpn="Panasonic ERJ-2RKF33R0X"),
    Part("U8", "Interface_UART:MAX3490xSA", "MAX3490EESA+",
         {"1": "+3V3", "4": "GND", "2": "RS422_RX", "3": "RS422_TX", "8": "RS422_A", "7": "RS422_B",
          "6": "RS422_Z", "5": "RS422_Y"}, "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", "Analog MAX3490EESA+",
         note="Full-duplex RS-422 for AksIM-2 / Orbis"),
    C("C74", "100n", "+3V3", "GND", mpn=MLCC_100N),
    R("R76", "120", "RS422_A", "RS422_B", "0603", "Panasonic ERJ-PA3F1200V",
      note="RX termination; 0.33 W part: a 3 V differential idle line is 75 mW"),
    Part("J4", "Connector_Generic:Conn_01x08", "AUX2 RS422",
         {"1": "+5V", "2": "GND", "3": "AUX_GPIO1_C", "4": "AUX_GPIO2_C", "5": "RS422_Y", "6": "RS422_Z",
          "7": "RS422_A", "8": "RS422_B"}, FP["AUX2"], "Molex 0530480810", note="Molex 53048-0810; MD80 AUX2 pinout; tin (the gold -0850 is obsolete)"),
    R("R77", "100", "AUX_GPIO1", "AUX_GPIO1_C", mpn="Vishay CRCW0402100RFKED"),
    R("R78", "100", "AUX_GPIO2", "AUX_GPIO2_C", mpn="Vishay CRCW0402100RFKED"),
    Part("J5", "Connector_Generic:Conn_01x02", "Motor NTC", {"1": "TEMP_MOTOR_C", "2": "GND"}, FP["NTC"],
         "", note="Solder pads for MAB motor thermistor"),
    R("R79", "10k", "+3V3A", "TEMP_MOTOR_C", mpn=R_10K),
    R("R80", "1k", "TEMP_MOTOR_C", "TEMP_MOTOR", mpn="Panasonic ERJ-2RKF1001X"),
    C("C75", "100n", "TEMP_MOTOR", "GND", mpn=MLCC_100N),
    Part("MECH1", "Mechanical:MountingHole", "MD80 v3 holes", {}, "better_md80:MD80_V3_Mechanical",
         note="4x M2.5 holes + Micro-Fit peg holes at MD80 v3.0 coordinates"),
])
