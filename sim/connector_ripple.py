"""Supply-lead (connector) ripple at every modulation and power factor, and the smallest lead inductance the 10 A rule needs.

Block 03's 50 kHz runs used the example motors' own power factor, near unity. Reactive current puts a component at the
PWM frequency itself into the DC-link current; near unity power factor most of it is at twice that. A lead that resonates
with the bank near 50 kHz then carries several times more ripple.

Network: sim/bus_ripple.py (least-damped values). Bridge: the equations of sim/inverter_ripple.py with a free angle between
voltage and current. Four example motors, 48 and 60 V banks (low corner, nominal, high corner), PDS, battery and bench
sources, 50 kHz, f_e 200 Hz, harmonics to 1 MHz. Aligned carriers, ideal switches. Not measured.

  python -X utf8 sim/connector_ripple.py        about 40 s, writes sim/out/connector_ripple.txt
"""
import itertools
import math
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from scipy.signal import lfilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bus_ripple as br  # noqa: E402
import inverter_ripple as ir  # noqa: E402

I = br.INPUTS
FSW, FE, PTS, NH = 50e3, 200.0, 200, 5000
F = np.arange(1, NH + 1) * FE
BANKS = {48.0: (17.8, 20.4, 23.8), 60.0: (13.7, 15.6, 18.3)}      # uF, block 03 section "Capacitance"
SRC = [("pds", dict(r=I["battery_r"][0], l=I["battery_l"][1], esr=I["pds_esr"][0]))]
SRC += [("battery", dict(r=I["battery_r"][0], l=x)) for x in I["battery_l"]]
SRC += [("bench", dict(c=c, l=x, esr=I["bench_esr"][0])) for c, x in itertools.product(I["bench_c"], I["bench_l"])]
LEADS = (0.5, 0.7, 0.8, 0.9, 1.0, 1.1, 1.2, 1.3, 1.6, 2.0, 2.6, 4.0)  # uH, loop inductance of the whole lead
L_MIN = 1.2
MS = (0.05, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0, 1.0483)
PHI = (0, 15, 30, 45, 60, 75, 90, 120, 150, 180)                   # deg, voltage leads current; over 90 = braking
AMPS = (5.0, 20.0, 45.0)
K0, K1 = 0.11, 0.33                                                # bound: ripple <= |i| (K0 + K1 M |sin phi|)


def idc_wave(vdc, L, R, amp, M, phi):
    """DC-link current over one electrical period, after one period to settle."""
    dt = 1 / (FSW * PTS)
    n = int(round(FSW / FE)) * PTS * 2
    t = np.arange(n) * dt
    w = 2 * math.pi * FE
    k = np.arange(3)[:, None] * 2 * math.pi / 3
    e = M * vdc / 2 * np.exp(1j * phi) - (R + 1j * w * L) * amp    # back-EMF phasor that holds the current at amp
    th = w * t[None, :] - k
    vref = M * vdc / 2 * np.cos(th + phi)
    duty = 0.5 + (vref - (vref.max(0) + vref.min(0)) / 2) / vdc
    s = (duty > np.abs(((t * FSW) % 1.0) * 2 - 1)[None, :]).astype(float)
    drive = (vdc * (s - s.mean(0)) - np.real(e * np.exp(1j * th))) / R
    a = math.exp(-R * dt / L)
    i = np.zeros((3, n))
    i[:, 0] = amp * np.cos(-k[:, 0])
    for p in range(3):
        i[p, 1:] = lfilter([1 - a], [1, -a], drive[p, :-1], zi=[a * i[p, 0]])[0]
    return (s * i).sum(0)[n // 2:]


def wave(case):
    mot, vdc, amp, M, deg = case
    m = ir.MOTORS[mot]
    x = np.fft.rfft(idc_wave(vdc, m["L_LL"] / 2, m["R_LL"] / 2, amp, M, math.radians(deg)))
    return 2 * np.abs(x[1:NH + 1]) ** 2 / (n_samples() * amp) ** 2  # (rms per A of amplitude) squared, per harmonic


def n_samples():
    return int(round(FSW / FE)) * PTS


def gain2(job):
    """|lead current / DC-link current|^2 per harmonic. Lead resistance as a 0.75 uH/m cable."""
    lead, c, (source, src) = job
    net, ports, k = br.build(source, lead / 0.75, c=c * 1e-6 / 24, lpm=0.75e-6, esr=I["bank_esr"][0],
                             contacts=I["contacts"][0], rfac=1.0, src=src)
    x, nn = br.solve_stack(net, F, ports, np.ones(NH))
    return np.abs(x[:, nn + k]) ** 2


def main():
    out = []

    def say(s):
        print(s, flush=True)
        out.append(s)

    mp = ir.MOTORS["AK60-6 V3 KV80"]
    L, R = mp["L_LL"] / 2, mp["R_LL"] / 2
    ref = ir.run(60.0, FSW, L, R, 20.0, 0.5, FE, pts=PTS)
    d = np.abs(idc_wave(60.0, L, R, 20.0, 0.5, math.atan2(2 * math.pi * FE * L * 20.0, ref["e_pk"] + R * 20.0)) - ref["idc"]).max()
    say("Check against sim/inverter_ripple.py at its own angle: largest difference %.1e A" % d)
    b = {}                                                          # (lead, motor, vdc, amp, M, deg) -> ripple per A
    with ProcessPoolExecutor(max_workers=8) as ex:
        for v, banks in BANKS.items():
            cases = list(itertools.product(ir.MOTORS, [v], AMPS, MS, PHI))
            W = np.array(list(ex.map(wave, cases, chunksize=8)))
            jobs = [(ld, c, s) for ld in LEADS for c in banks for s in SRC]
            H = np.array(list(ex.map(gain2, jobs, chunksize=8))).reshape(len(LEADS), -1, NH)
            for ld, h in zip(LEADS, H):
                for case, x in zip(cases, np.sqrt((h @ W.T).max(0))):
                    b[(ld,) + case] = x
    say("\nLargest lead ripple, A rms per A of phase amplitude. Rows: lead loop inductance, uH. Columns: angle, deg.")
    say("  uH   " + " ".join("%5d" % p for p in PHI) + "    all")
    for ld in LEADS:
        r = [max(x for k, x in b.items() if k[0] == ld and k[5] == p) for p in PHI]
        say("%5.2f  " % ld + " ".join("%5.2f" % x for x in r) + "  %5.3f" % max(r))
    say("\nThe same for leads of %.1f uH and more. Rows: modulation M = 2 |v| / VBUS." % L_MIN)
    say("   M   " + " ".join("%5d" % p for p in PHI))
    for M in MS:
        say("%6.3f " % M + " ".join("%5.3f" % max(x for k, x in b.items() if k[0] >= L_MIN and k[4] == M and k[5] == p) for p in PHI))
    mar = [K0 + K1 * k[4] * abs(math.sin(math.radians(k[5]))) - x for k, x in b.items() if k[0] >= L_MIN]
    say("\nBound %.2f + %.2f M |sin phi| for leads of %.1f uH and more: %d of %d cases above it, smallest margin %.4f"
        % (K0, K1, L_MIN, sum(m < 0 for m in mar), len(mar), min(mar)))
    cs = 13.7 * 282 / (13.7 + 282) * 1e-6
    x = (2 * math.pi * FSW) ** 2 * cs
    say("Hand check (low 60 V bank 13.7 uF, PDS 282 uF): the lead resonates at 50 kHz at %.2f uH; at %.1f uH the gain is"
        " 1 / (w^2 L C - 1) = %.2f" % (1e6 / x, L_MIN, 1 / (x * L_MIN * 1e-6 - 1)))
    open(os.path.join(br.OUT, "connector_ripple.txt"), "w", newline="\n").write("\n".join(out) + "\n")


if __name__ == "__main__":
    main()
