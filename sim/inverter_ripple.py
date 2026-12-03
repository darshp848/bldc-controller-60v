"""Switched three-phase inverter + motor: phase-current ripple and DC-link current, per motor and PWM frequency.

Ideal switches (no dead time, no device drops), centre-aligned SVPWM (min-max zero-sequence injection),
motor as an equivalent star: R_ph = R_LL / 2, L_ph = L_LL / 2 (holds for star and delta windings), plus a
sinusoidal back-EMF chosen so the fundamental current is I_pk in phase with it (id = 0). The bus is stiff
here; sim/bus_ripple.py takes the DC-link current from this model into the board / cable / supply network.

Outputs per case: peak-to-peak phase-current ripple, DC-link current waveform and spectrum, DC-link
capacitor RMS ripple current (checked against Kolar & Round, IEE Proc. EPA 153(4), 2006, eq. for SVPWM:
I_C,rms = I_ph,rms * sqrt(2 M [sqrt(3)/(4 pi) + cos^2(phi) (sqrt(3)/pi - 9 M / 16)]), M = U_ph,pk / (Vdc/2)).

  python -X utf8 sim/inverter_ripple.py validate
  python -X utf8 sim/inverter_ripple.py sweep
"""
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")

# CubeMars product pages (cubemars.com, read 3 Dec 2026): phase-to-phase R and L.  DATASHEET.
MOTORS = {
    "AK70-10 KV100": dict(R_LL=0.272, L_LL=113e-6, pp=21, gear=10, nl_rpm_48=480, I_rated=7.2, I_peak=23.2),
    "AK10-9 V2 KV60": dict(R_LL=0.195, L_LL=181e-6, pp=21, gear=9, nl_rpm_48=320, I_rated=10.6, I_peak=29.8),
    "AK70-9 V3 KV60": dict(R_LL=0.475, L_LL=408e-6, pp=21, gear=9, nl_rpm_48=320, I_rated=6.25, I_peak=23.8),
    "AK60-6 V3 KV80": dict(R_LL=0.595, L_LL=676e-6, pp=14, gear=6, nl_rpm_48=640, I_rated=3.8, I_peak=11.2),
}


def run(vdc, fsw, L_ph, R_ph, i_pk, M, f_e, pts=200, cycles=2):
    """Simulate `cycles` electrical periods, return the last one. fsw / f_e must be an integer."""
    n_per = int(round(fsw / f_e))
    assert abs(n_per - fsw / f_e) < 1e-9, "fsw must be a multiple of f_e"
    dt = 1.0 / (fsw * pts)
    n = n_per * pts * cycles
    t = np.arange(n) * dt
    w = 2 * math.pi * f_e
    v1 = M * vdc / 2                                   # phase-voltage fundamental amplitude
    xl = w * L_ph * i_pk
    if v1 ** 2 < xl ** 2:
        raise ValueError("modulation too low for this current and speed")
    e_pk = math.sqrt(v1 ** 2 - xl ** 2) - R_ph * i_pk  # back-EMF amplitude, in phase with the current
    phi_v = math.atan2(xl, e_pk + R_ph * i_pk)         # voltage leads current by phi_v
    k = np.arange(3)[:, None] * 2 * math.pi / 3
    th = w * t[None, :]
    vref = v1 * np.cos(th + phi_v - k)
    v0 = -(vref.max(0) + vref.min(0)) / 2              # SVPWM zero sequence
    duty = 0.5 + (vref + v0) / vdc
    car = np.abs(((t * fsw) % 1.0) * 2 - 1)            # triangle 1 -> 0 -> 1 per period (centre aligned)
    s = (duty > car[None, :]).astype(float)
    e = e_pk * np.cos(th - k)
    i = np.zeros((3, n))
    i[:, 0] = i_pk * np.cos(-k[:, 0])
    a = math.exp(-R_ph * dt / L_ph)
    for j in range(1, n):
        vn = vdc * (s[:, j - 1] - s[:, j - 1].mean())  # phase-to-neutral voltage of the star motor
        drive = (vn - e[:, j - 1]) / R_ph
        i[:, j] = drive + (i[:, j - 1] - drive) * a    # exact step of L di/dt = v - R i - e
    keep = slice(n - n_per * pts, n)
    idc = (s * i).sum(0)
    return dict(t=t[keep] - t[keep][0], i=i[:, keep], idc=idc[keep], s=s[:, keep], dt=dt, n_per=n_per,
                phi=0.0, v1=v1, e_pk=e_pk)


def ripple_pp(res, fsw, pts):
    """Peak-to-peak current ripple: per PWM period, max - min of phase A; report the largest over the cycle."""
    ia = res["i"][0]
    per = ia.reshape(-1, pts)
    return float((per.max(1) - per.min(1)).max())


def kolar(i_rms, M, cosphi):
    return i_rms * math.sqrt(2 * M * (math.sqrt(3) / (4 * math.pi) + cosphi ** 2 * (math.sqrt(3) / math.pi - 9 * M / 16)))


def validate():
    """DC-link capacitor RMS current from the switched model vs Kolar's formula, high-L motor (ripple ~0)."""
    rows = []
    L, R, fe = 2e-3, 0.01, 20.0                     # 2 mH: switching ripple ~0.15 A pp on 20 A, as Kolar assumes
    for M in (0.3, 0.6, 0.9, 1.1):
        res = run(48.0, 40e3, L_ph=L, R_ph=R, i_pk=20.0, M=M, f_e=fe, pts=100)
        icap = res["idc"] - res["idc"].mean()
        sim = float(np.sqrt(np.mean(icap ** 2)))
        # current is in phase with the back-EMF; the voltage leads by phi_v, so cos(phi) at the inverter
        phi = math.atan2(2 * math.pi * fe * L * 20, res["e_pk"] + R * 20)
        ana = kolar(20 / math.sqrt(2), M, math.cos(phi))
        rows.append("M %.2f  cos(phi) %.3f  switched model %.2f A rms  Kolar %.2f A rms  (%+.1f %%)"
                    % (M, math.cos(phi), sim, ana, 100 * (sim / ana - 1)))
    print("\n".join(rows))
    open(os.path.join(OUT, "inverter_ripple_validate.txt"), "w").write("\n".join(rows) + "\n")


def sweep():
    """Phase-current ripple per motor and fsw at 48 V, two modulation points, rated current."""
    out = []
    for name, mp in MOTORS.items():
        for fsw in (20e3, 24e3, 30e3, 40e3, 50e3, 60e3):
            for M in (0.5, 0.9):
                res = run(48.0, fsw, mp["L_LL"] / 2, mp["R_LL"] / 2, mp["I_rated"] * math.sqrt(2), M, 200.0, pts=200)
                rp = ripple_pp(res, fsw, 200)
                out.append(dict(motor=name, fsw=fsw, M=M, ripple_pp=rp, ripple_pct_rated=100 * rp / mp["I_rated"]))
                print("%-16s fsw %4.0f kHz  M %.1f  ripple %5.2f A pp  (%4.0f %% of rated %.1f A)"
                      % (name, fsw / 1e3, M, rp, 100 * rp / mp["I_rated"], mp["I_rated"]), flush=True)
    json.dump(out, open(os.path.join(OUT, "inverter_ripple_sweep.json"), "w"), indent=1)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    {"validate": validate, "sweep": sweep}[sys.argv[1]]()
