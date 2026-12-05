# Firmware notes

MAB's MD80 firmware is closed and built for MAB's hardware, so it will not run on this
board. The firmware has to be written (or ported from an open FOC stack such as the
moteus, ODrive or SimpleFOC code bases) against the pin map below. To keep working with
MAB's CANdle and actuators, it also has to speak MAB's CAN-FD frame and register
protocol, which is documented on the MAB site.

## Pin map (STM32G491CCT6, LQFP-48)

The G474CEU6 (QFN-48) of the earlier layouts had no distributor stock; the G491CCT6 is the stocked 170 MHz
G4 with the same peripherals this board uses (TIM1, SPI1 / SPI3, USART3, FDCAN1, ADC1 / ADC2, CORDIC,
FMAC). It has 256 KB flash, 112 KB RAM, three ADCs and two FDCANs. LQFP-48 has no PC4 / PC6 / PC10 / PC11,
so DRV_EN, DRV_nFAULT and the red LED moved.

| Function | Pin | Peripheral |
|---|---|---|
| INHA / INHB / INHC | PA8 / PA9 / PA10 | TIM1_CH1 / CH2 / CH3 (AF6) |
| INLA / INLB / INLC | PB13 / PB14 / PB15 | TIM1_CH1N / CH2N / CH3N (AF6) |
| SOA / SOC | PA0 / PA2 | ADC12_IN1 / ADC1_IN3 (SOB on PA1 reads the unused CSA, ignore it) |
| VBUS_SENSE | PA3 | ADC1_IN4 (100k / 5.1k, 20.6:1) |
| TEMP_FET / TEMP_MOTOR | PB0 / PB1 | ADC1_IN15 / ADC1_IN12 (10k pull-up to 3V3A) |
| DRV8353 SPI | PA5 SCK, PA6 MISO, PA7 MOSI, PA4 nCS | SPI1 (AF5), mode 1, <= 10 MHz |
| DRV_EN / DRV_nFAULT | PC15 / PB2 | GPIO out (100k pull-down; PC15 is a low-drive pin, enough for the DRV8353 ENABLE input) / EXTI in (10k pull-up) |
| Encoder + AUX1 SPI | PB3 SCK, PB4 MISO, PB5 MOSI | SPI3 (AF6), mode 1 |
| Encoder nCS / AUX1 nCS | PA15 / PB9 | GPIO |
| RS-422 TX / RX | PB10 / PB11 | USART3 (AF7), or TIM for BiSS/SSI clocking |
| AUX GPIO A / B | PB6 / PB7 | GPIO / TIM4_CH1-2 (brake PWM on GPIO B as MD80) |
| CAN RX / TX | PA11 / PA12 | FDCAN1 (AF9) |
| CAN termination | PB12 | GPIO, high = termination on (R71 110 Ohm + relay on-resistance, <= 126 Ohm) |
| LED green / red | PC13 / PC14 | GPIO; both active low (the pins sink, PC13-PC15 must not source current; 3 mA max) |
| HSE 8 MHz | PF0 / PF1 | |
| SWD | PA13 / PA14, NRST | Tag-Connect TC2030-NL (SWO not connected; PB3 is SPI3) |
| BOOT0 | PB8 | 10k pull-down; set nSWBOOT0 in option bytes |

Confirm the ADC channel numbers in CubeMX before writing drivers; they were taken from the
STM32G491 datasheet (DS13122) pin table, not generated. PC13-PC15 are in the backup domain: at most
2 MHz and 3 mA, and they may only sink.

## Clocks

HSE 8 MHz -> PLL (M = 2, N = 80) -> VCO 320 MHz; R = 2 gives SYSCLK 160 MHz, Q = 4 gives
FDCAN 80 MHz. 80 MHz divides evenly into 1, 2, 5 and 8 Mbit/s (10 time quanta at 8 Mbit/s),
which 170 MHz would not.

## PWM, sensing, control

- TIM1 centre-aligned, ARR = 1600 at 160 MHz -> 50 kHz (was 2000 -> 40 kHz). For the CubeMars
  motors, 48-50 kHz keeps the current ripple at 13-16 % (37 % on the AK70-10) and the bus ripple at
  or below 2.2 V on 1-2 m leads, except the AK10-9 at full current (up to 3.4 V). See
  docs/simulation.md, "DC-bus resonance and PWM frequency". Use 60 kHz (ARR 1333) for the AK70-10 if
  its ripple must stay under 30 %, or for the AK10-9 if its bus ripple must stay under 2.4 V. Keep
  20-32 kHz out. DRV8353 in 6x PWM mode; MCU dead time ~150 ns on top of the
  driver's handshake dead time.
- **Two-shunt sensing (layout rev B):** shunts on phases A and C only; phase B's low side goes
  straight to GND, so ib = -(ia + ic). Sample SOA and SOC at the counter underflow (all
  low-side FETs on), ADC1+ADC2 dual simultaneous, triggered from TIM1 TRGO2. Both measured
  phases need their low side on for about 2 us, so limit the A and C duty to about 90 % at 50 kHz
  (92 % at 40 kHz, 88 % at 60 kHz); phase B can go to 100 %. With 0.5 mOhm shunts and CSA gain 20: 10 mV/A, +/-140 A range,
  ~80 mA per LSB.
- Loop rates to match the MD80: current/torque and impedance 40 kHz, velocity 5 kHz,
  position 1 kHz. CORDIC for sin/cos, FMAC optional.

## DRV8353FS SPI configuration (starting values)

| Register field | Value | Reason |
|---|---|---|
| PWM_MODE | 6x | independent HS/LS from TIM1 |
| IDRIVEP_HS/LS | 150 mA | rev C double pulse (docs/simulation.md): 300 mA lets phase B's diode-recovery spike reach the 100 V clamp at 80 A / 60 V; 150 mA keeps 60-70 V. ~80 ns Miller time (11.9 nC / 150 mA). Raise only after measuring |
| IDRIVEN_HS/LS | 300 mA | at 600 mA the vendor model puts low-side turn-off at 99-101 V (80 A / 60 V); 300 mA keeps 72-87 V |
| TDRIVE | 1000 ns | |
| VDS_LVL | 0.45 V | trips at ~130 A hot / ~200 A cold R_DS(on); VDRAIN sits 40-90 mV below VBUS behind its 22 ohm slew filter (R82), which makes the high-side VDS monitor read that much low |
| OCP_MODE | latched fault | report over CAN, clear with ENABLE pulse |
| CSA_GAIN | 20 V/V | see above |
| VREF_DIV | on | output centred at VREF/2 = 1.65 V |
| DEAD_TIME | 100 ns | plus MCU dead time |

## Protection thresholds (60 V design)

| Condition | Threshold | Action |
|---|---|---|
| Undervoltage | VBUS < 10.5 V | disable bridge (LM5017 UVLO is 10.9 V rising, 8.9 V falling) |
| Regen soft limit | VBUS > 56 V | ramp regenerative (negative-power) current limit to zero |
| Overvoltage fault | VBUS > 63 V | disable bridge, flag fault |
| Hardware | TVS conducts from 66.7 V | last resort only; it cannot absorb braking energy |
| MOSFET temperature | 100 C, 20 C hysteresis | same as MD80 |
| Motor temperature | user limit <= 140 C | same as MD80 |
| Phase overcurrent | software limit from config, DRV VDS OCP as backstop | |

There is no brake resistor on the MD80 or on this board. On a battery bus the battery takes
the regen current; on a lab supply that cannot sink current the bus will pump up during hard
deceleration, which is what the 56 V / 63 V thresholds are for.

## Encoder

AS5147P (the AEC-Q100 AS5047P, same pins and registers) over SPI3 at up to 10 MHz, 14-bit angle (register 0x3FFF, even parity). AUX1 shares
SCK/MOSI/MISO through 33 Ohm series resistors with its own chip select, so external SPI
encoders (MAB ME-am, CubeMars CM) keep working. AUX2 RS-422 serves the RLS AksIM-2 / Orbis.
