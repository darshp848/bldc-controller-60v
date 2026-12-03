"""Step-size convergence of sim/inverter_ripple.py: AK70-10, 40 kHz, M 0.9, rated current, 100 / 200 / 400 / 800
points per PWM period (ripple and DC-link RMS ripple current)."""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import inverter_ripple as ir  # noqa: E402

mp = ir.MOTORS["AK70-10 KV100"]
for pts in (100, 200, 400, 800):
    res = ir.run(48.0, 40e3, mp["L_LL"] / 2, mp["R_LL"] / 2, mp["I_rated"] * math.sqrt(2), 0.9, 200.0, pts=pts)
    icap = res["idc"] - res["idc"].mean()
    print("pts %4d: ripple %.3f A pp, DC-link ripple %.3f A rms" % (pts, ir.ripple_pp(res, 40e3, pts),
                                                                  float(np.sqrt(np.mean(icap ** 2)))))
