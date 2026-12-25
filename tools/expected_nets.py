"""Intended pin -> net table for the parts changed in the orderable-parts revision (netcheck.py format), written
from each part's datasheet pin table and the design's peripheral choices, not copied from the schematic.

  STM32G491CCT6 LQFP-48: ST DS13122 pinout (pins 1 VBAT, 19 VSSA, 20 VREF+, 21 VDDA, 23 / 35 / 47 VSS,
      24 / 36 / 48 VDD; 8-15 PA0-PA7, 16-18 PB0-PB2, 22 PB10, 25-29 PB11-PB15, 30-34 PA8-PA12, 37-39 PA13-PA15,
      40-46 PB3-PB9, 2-4 PC13-PC15, 5 / 6 PF0 / PF1). Functions: PA0-PA3 ADC1_IN1-4, PB0 / PB1 ADC1_IN15 / IN12,
      PA5-PA7 SPI1, PB3-PB5 SPI3, PA8-PA10 TIM1_CH1-3, PB13-PB15 TIM1_CH1N-3N, PA11 / PA12 FDCAN1, PB10 / PB11 USART3,
      PA13 / PA14 SWD, PF0 / PF1 HSE.
  LM5017 HSOP-8 (TI SNVS783): 1 RTN, 2 VIN, 3 UVLO, 4 RON (resistor to VIN), 5 FB, 6 VCC, 7 BST, 8 SW, 9 EP.
  TCAN1044AV SOIC-8 (TI): 1 TXD, 2 GND, 3 VCC, 4 RXD, 5 VIO, 6 CANL, 7 CANH, 8 STB (low: normal mode).
  AS5147P TSSOP-14 (same pins as AS5047P): 1 CSn, 2 CLK, 3 MISO, 4 MOSI, 5 TEST (GND), 6 B, 7 A, 8 W/PWM, 9 V, 10 U,
      11 VDD3V3, 12 VDD, 13 GND, 14 I/PWM (ABI / UVW / PWM unused).
  Bourns CSS2H-2512 shunt, Kelvin footprint: 1 / 4 current pads, 2 / 3 sense taps net-tied to 1 / 4.
"""
U5 = {1: "+3V3", 2: "LED_GREEN", 3: "LED_RED", 4: "DRV_EN", 5: "HSE_IN", 6: "HSE_OUT", 7: "NRST",
      8: "SOA", 9: "SOB", 10: "SOC", 11: "VBUS_SENSE", 12: "DRV_nCS", 13: "DRV_SCK", 14: "DRV_MISO", 15: "DRV_MOSI",
      16: "TEMP_FET", 17: "TEMP_MOTOR", 18: "DRV_nFAULT", 19: "GND", 20: "+3V3A", 21: "+3V3A", 22: "RS422_TX",
      23: "GND", 24: "+3V3", 25: "RS422_RX", 26: "CAN_TERM_EN", 27: "INLA", 28: "INLB", 29: "INLC", 30: "INHA",
      31: "INHB", 32: "INHC", 33: "CAN_RX", 34: "CAN_TX", 35: "GND", 36: "+3V3", 37: "SWDIO", 38: "SWCLK",
      39: "ENC_nCS", 40: "SPI3_SCK", 41: "SPI3_MISO", 42: "SPI3_MOSI", 43: "AUX_GPIO1", 44: "AUX_GPIO2",
      45: "BOOT0", 46: "AUX_nCS", 47: "GND", 48: "+3V3"}
U1 = {1: "GND", 2: "VBUS", 3: "UVLO12", 4: "RON12", 5: "FB12", 6: "VCC12", 7: "BST12", 8: "SW12", 9: "GND"}
U6 = {1: "CAN_TX", 2: "GND", 3: "+5V", 4: "CAN_RX", 5: "+3V3", 6: "CANL", 7: "CANH", 8: "GND"}
U7 = {1: "ENC_nCS", 2: "SPI3_SCK", 3: "SPI3_MISO", 4: "SPI3_MOSI", 5: "GND", 6: "NC", 7: "NC", 8: "NC", 9: "NC",
      10: "NC", 11: "+3V3", 12: "ENC_V3", 13: "GND", 14: "NC"}
RS1 = {1: "LSA", 2: "SPA", 3: "SNA", 4: "GND"}
RS3 = {1: "LSC", 2: "SPC", 3: "SNC", 4: "GND"}
# Change-list revision (11 Dec 2026):
#   TPS62932 SOT-583-8 (TI SLUSEA4D Table 7-1): 1 RT, 2 EN, 3 VIN, 4 GND, 5 SW, 6 BST, 7 SS, 8 FB. RT to GND sets
#       1.2 MHz; VIN on the +16V rail.
#   TPS2552 SOT-23-6 (TI SLVS841 Table 5-1): 1 IN, 2 GND, 3 EN (active low), 4 FAULT (open drain), 5 ILIM, 6 OUT.
#   G3VM-101UR VSON-4 (Omron K269 terminal arrangement): 1 LED anode, 2 LED cathode, 3 / 4 MOSFET output.
#   DRV8353 SOA / SOB / SOC (pins 23 / 22 / 21) now reach U5 through 47 ohm series resistors R43-R45.
U2 = {1: "GND", 2: "EN5", 3: "+16V", 4: "GND", 5: "SW5", 6: "BST5", 7: "SS5", 8: "FB5"}
U9 = {1: "+5V", 2: "GND", 3: "GND", 4: "NC", 5: "ILIM_AUX", 6: "+5V_AUX"}
K1 = {1: "TERM_LED", 2: "GND", 3: "TERM_MID", 4: "CANH"}
U4 = {3: "+16V", 23: "SOA_DRV", 22: "SOB_DRV", 21: "SOC_DRV"}
# LM5017 support parts: RON to VIN, UVLO divider, VCC and bootstrap caps, type 3 ripple injection, feedback
PASSIVES = {"R5": ("VBUS", "RON12"), "R3": ("VBUS", "UVLO12"), "R4": ("UVLO12", "GND"), "C3": ("VCC12", "GND"),
            "C7": ("BST12", "SW12"), "R8": ("SW12", "RIPL12"), "C8": ("RIPL12", "+16V"), "C9": ("RIPL12", "FB12"),
            "R6": ("+16V", "FB12"), "R7": ("FB12", "GND"), "L1": ("SW12", "+16V"), "C2": ("VBUS", "GND"),
            "C10": ("+16V", "GND"),
            # TPS62932 support parts (block 06 sec. 12)
            "C18": ("+16V", "GND"), "C19": ("BST5", "SW5"), "C20": ("SS5", "GND"), "R9": ("+5V", "FB5"),
            "R10": ("FB5", "GND"), "R11": ("+16V", "EN5"), "R12": ("EN5", "GND"), "L2": ("SW5", "+5V"),
            "C12": ("+16V", "GND"), "C13": ("+5V", "GND"), "C21": ("+5V", "GND"),
            # AUX 5 V limiter, CSA series resistors, crystal drive-level link, RS-422 bias, +3V3A damper
            "R85": ("ILIM_AUX", "GND"), "C79": ("+5V", "GND"), "C80": ("+5V_AUX", "GND"),
            # VM bulk: three 10 uF in parallel (block 02)
            "C40": ("+16V", "GND"), "C77": ("+16V", "GND"), "C78": ("+16V", "GND"),
            "R43": ("SOA_DRV", "SOA"), "R44": ("SOB_DRV", "SOB"), "R45": ("SOC_DRV", "SOC"),
            "R63": ("HSE_OUT", "HSE_OUT_X"), "C69": ("HSE_OUT_X", "GND"),
            "R83": ("RS422_A", "+3V3"), "R84": ("RS422_B", "GND"),
            "R13": ("+3V3A", "DAMP3V3A"), "C1": ("DAMP3V3A", "GND"),
            # pulls for MAX3490 DI and AS5147P CLK / MOSI while the MCU drives neither (22 Dec 2026)
            "R86": ("+3V3", "RS422_TX"), "R87": ("SPI3_SCK", "GND"), "R88": ("SPI3_MOSI", "GND"),
            # D36 (24 Dec 2026): VBUS to the low-side source, before the shunt (RS1 / RS3 pad 1), through 47 mohm
            "C25": ("VBUS", "DMPA"), "R34": ("DMPA", "LSA"), "C33": ("VBUS", "DMPC"), "R36": ("DMPC", "LSC"),
            # LEDs sink into PC13 / PC14, anodes on +3V3
            "R61": ("LED_GREEN", "LED_G_K"), "D60": ("LED_G_K", "+3V3"),
            "R62": ("LED_RED", "LED_R_K"), "D61": ("LED_R_K", "+3V3")}

EXPECT = {"Y1.3": "HSE_OUT_X", "J3.1": "+5V_AUX", "J4.1": "+5V_AUX"}
for ref, pins in (("U5", U5), ("U1", U1), ("U6", U6), ("U7", U7), ("RS1", RS1), ("RS3", RS3), ("U2", U2),
                  ("U9", U9), ("K1", K1), ("U4", U4)):
    EXPECT.update({f"{ref}.{p}": n for p, n in pins.items()})
for ref, (a, b) in PASSIVES.items():
    EXPECT[f"{ref}.1"], EXPECT[f"{ref}.2"] = a, b
