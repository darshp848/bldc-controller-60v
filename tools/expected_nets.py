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
# LM5017 support parts: RON to VIN, UVLO divider, VCC and bootstrap caps, type 3 ripple injection, feedback
PASSIVES = {"R5": ("VBUS", "RON12"), "R3": ("VBUS", "UVLO12"), "R4": ("UVLO12", "GND"), "C3": ("VCC12", "GND"),
            "C7": ("BST12", "SW12"), "R8": ("SW12", "RIPL12"), "C8": ("RIPL12", "+12V"), "C9": ("RIPL12", "FB12"),
            "R6": ("+12V", "FB12"), "R7": ("FB12", "GND"),
            # LEDs sink into PC13 / PC14, anodes on +3V3
            "R61": ("LED_GREEN", "LED_G_K"), "D60": ("LED_G_K", "+3V3"),
            "R62": ("LED_RED", "LED_R_K"), "D61": ("LED_R_K", "+3V3")}

EXPECT = {}
for ref, pins in (("U5", U5), ("U1", U1), ("U6", U6), ("U7", U7), ("RS1", RS1), ("RS3", RS3)):
    EXPECT.update({f"{ref}.{p}": n for p, n in pins.items()})
for ref, (a, b) in PASSIVES.items():
    EXPECT[f"{ref}.1"], EXPECT[f"{ref}.2"] = a, b
