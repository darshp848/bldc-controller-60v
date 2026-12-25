"""The 10 A connector rule for short supply leads: ripple estimate per lead setting, and what holding 10 A with it does to the
connector, the bus voltage and the bank.

Estimate, A rms, from the firmware's own dq values (amplitudes):
    I_ripple = |i| (k0 + kv M + kq M |sin phi|) = k0 |i| + 2 kv |v| |i| / VBUS + 2 kq |vd iq - vq id| / VBUS,   M = 2 |v| / VBUS
Rule: sqrt(I_DC^2 + I_ripple^2) <= 10 A, and I_DC <= 8.4 A when motoring.

Network and sources as sim/connector_ripple.py (least damped). Bridge with the firmware's two-shunt shift: when phase A or C
passes its duty cap, all three duties move down together. 50 and 60 kHz on 24-60 V, 38 kHz (low-bus mode) on 12-22 V. Bank
values between 22 and 48 V are interpolated. The lead resonance is narrow, so leads run every 0.02 uH up to 1.2 uH and each bus
has 7 bank values (a first run with 10 leads and 3 banks missed a peak at 0.64 uH). Calculated, not measured.

  python -X utf8 sim/connector_short_leads.py 50|60|38     one PWM rate, about 3 min, writes sim/out/connector_short_<rate>.txt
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
import connector_ripple as cr  # noqa: E402
import inverter_ripple as ir  # noqa: E402

RATE = int(sys.argv[1]) if len(sys.argv) > 1 else 50
FSW = RATE * 1e3
CAP = 1 - 148 / {50: 1600, 60: 1333, 38: 2106}[RATE]               # duty cap of phases A and C
FE, PTS, NH = 200.0, 200, 5000
F = np.arange(1, NH + 1) * FE
BANKS = {24.0: (33.8, 38.7, 45.2), 30.0: (28.8, 33.0, 38.5), 36.0: (24.5, 28.0, 32.7), **cr.BANKS}
if RATE == 38:
    BANKS = {12.0: (44.7, 51.3, 59.8), 22.0: (35.6, 40.8, 47.6)}
BANKS = {v: np.linspace(c[0], c[2], 7) for v, c in BANKS.items()}
LEADS = np.round(np.concatenate([np.arange(0.30, 1.201, 0.02), [1.3, 1.6]]), 3)  # uH
SHOW = (0.3, 0.36, 0.4, 0.5, 0.6, 0.64, 0.7, 0.8, 1.0, 1.2, 1.6)
SETTINGS = {0.3: (0.0, 2.05, 1.325), 0.5: (0.0, 0.85, 1.425), 1.2: (0.11, 0.0, 0.33)}   # smallest lead: k0, kv, kq
MS = (0.05, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0, min(1.0483, CAP * 2 / math.sqrt(3)))
PHI = (0, 15, 30, 45, 60, 90, 120, 150, 180)
AMPS = (5.0, 20.0, 45.0)
V_TVS, I_PART = 66.7, 1.45                                          # block 03: TVS may start to conduct; A rms per part


def spectrum(c):
    """DC-link current harmonics, peak phasors per A of phase amplitude."""
    mot, vdc, amp, M, deg = c
    d = ir.MOTORS[mot]
    L, R, phi = d["L_LL"] / 2, d["R_LL"] / 2, math.radians(deg)
    dt = 1 / (FSW * PTS)
    n = int(round(FSW / FE)) * PTS * 2
    t = np.arange(n) * dt
    w = 2 * math.pi * FE
    k = np.arange(3)[:, None] * 2 * math.pi / 3
    e = M * vdc / 2 * np.exp(1j * phi) - (R + 1j * w * L) * amp
    th = w * t[None, :] - k
    v = M * vdc / 2 * np.cos(th + phi)
    duty = 0.5 + (v - (v.max(0) + v.min(0)) / 2) / vdc
    duty = duty - np.minimum(np.maximum(np.maximum(duty[0], duty[2]) - CAP, 0.0), duty.min(0))
    s = (duty > np.abs(((t * FSW) % 1.0) * 2 - 1)[None, :]).astype(float)
    drive = (vdc * (s - s.mean(0)) - np.real(e * np.exp(1j * th))) / R
    a = math.exp(-R * dt / L)
    i = np.zeros((3, n))
    i[:, 0] = amp * np.cos(-k[:, 0])
    for p in range(3):
        i[p, 1:] = lfilter([1 - a], [1, -a], drive[p, :-1], zi=[a * i[p, 0]])[0]
    return (2 * np.fft.rfft((s * i).sum(0)[n // 2:])[1:NH + 1] / (n // 2) / amp).astype(np.complex64)


def network(job):
    """|lead current|^2, |bank current|^2 and the bus voltage per A of DC-link current."""
    lead, c, (source, src) = job
    n, ports, k = br.build(source, lead / 0.75, c=c * 1e-6 / 24, lpm=0.75e-6, esr=br.INPUTS["bank_esr"][0],
                           contacts=br.INPUTS["contacts"][0], rfac=1.0, src=src)
    x, nn = br.solve_stack(n, F, ports, np.ones(NH))
    return np.abs(x[:, nn + k]) ** 2, np.abs(x[:, nn + k + 2]) ** 2, x[:, ports[0] - 1]


def allowed(M, deg, ks):
    """Phase amplitude the rule leaves, A, at most 45 A."""
    s, c = abs(math.sin(math.radians(deg))), math.cos(math.radians(deg))
    a = min(45.0, 10 / math.hypot(0.75 * M * c, ks[0] + ks[1] * M + ks[2] * M * s))
    return min(a, 8.4 / (0.75 * M * c)) if c > 1e-9 else a


def main():
    out = []

    def say(s):
        print(s, flush=True)
        out.append(s)

    acc = {f: dict(n=0, over=0, real=0.0, part=0.0, peak=(0.0,), need=0.0) for f in SETTINGS}
    big = np.zeros((len(LEADS), 2))
    with ProcessPoolExecutor(max_workers=5) as ex:
        for v, banks in BANKS.items():
            cases = list(itertools.product(ir.MOTORS, [v], AMPS, MS, PHI))
            X = np.array(list(ex.map(spectrum, cases, chunksize=8)))
            W = np.abs(X) ** 2 / 2
            N = list(ex.map(network, [(ld, c, s) for ld in LEADS for c in banks for s in cr.SRC], chunksize=8))
            g, gb, Z = (np.array([x[j] for x in N]).reshape(len(LEADS), -1, NH) for j in range(3))
            b = np.array([np.sqrt((h @ W.T).max(0)) for h in g])
            ib = np.array([np.sqrt((h @ W.T).max(0)) for h in gb])
            axis = np.array([c[4] in (0, 180) for c in cases])
            big = np.maximum(big, np.stack([b[:, axis].max(1), b.max(1)], 1))
            for j, (mot, _, amp, M, deg) in enumerate(cases):
                vpp = None
                if mot in ("AK60-6 V3 KV80", "AK70-10 KV100") and amp == 20.0 and M in (0.3, 0.6, 0.9, MS[-1]):
                    vpp = np.zeros(len(LEADS))                      # the four networks with the largest harmonic sum
                    for il in range(len(LEADS)):
                        r = np.argsort((np.abs(Z[il]) ** 2) @ W[j])[-4:]
                        S = np.zeros((4, 2 * NH + 1), np.complex64)
                        S[:, 1:NH + 1] = Z[il][r] * X[j] * 2 * NH
                        y = np.fft.irfft(S, 4 * NH, axis=1)
                        vpp[il] = (y.max(1) - y.min(1)).max()
                for fl, ks in SETTINGS.items():
                    ok = LEADS >= fl - 1e-9
                    A, a = acc[fl], allowed(M, deg, ks)
                    est = ks[0] + ks[1] * M + ks[2] * M * abs(math.sin(math.radians(deg)))
                    sn = M * abs(math.sin(math.radians(deg)))
                    if sn > 0.05:
                        A["need"] = max(A["need"], (b[ok, j].max() - ks[0] - ks[1] * M) / sn)
                    A["n"] += int(ok.sum())
                    A["over"] += int((b[ok, j] > est + 1e-9).sum())
                    A["real"] = max(A["real"], a * math.hypot(0.75 * M * math.cos(math.radians(deg)), b[ok, j].max()))
                    A["part"] = max(A["part"], ib[ok, j].max() * a / 24)
                    if vpp is not None and v + vpp[ok].max() * a / 2 > A["peak"][0]:
                        A["peak"] = (v + vpp[ok].max() * a / 2, v, M, deg)
    say("%d kHz, two-shunt shift, buses %s V. Calculated, not measured." % (RATE, ", ".join("%g" % v for v in BANKS)))
    say("Largest lead ripple, A rms per A of phase amplitude")
    say("  uH     0 or 180 deg   any angle")
    for ld, r in zip(LEADS, big):
        if ld not in SHOW:
            continue
        say(" %5.2f   %8.2f     %8.2f" % (ld, r[0], r[1]))
    for fl, ks in SETTINGS.items():
        A = acc[fl]
        say("Setting %.1f uH and more, k0 %.2f, kv %.2f, kq %.3f (needed %.3f): %d of %d cases above the estimate; connector %.2f A at most; bus peak"
            " %.1f V (%g V, M %.2f, %g deg; TVS from %.1f V); bank %.2f A per part (limit %.2f A)"
            % (fl, *ks, A["need"], A["over"], A["n"], A["real"], A["peak"][0], A["peak"][1], A["peak"][2], A["peak"][3], V_TVS, A["part"], I_PART))
    if RATE == 50:
        say("Phase amplitude left by the rule, A (45 A = no cut)")
        say("  setting  angle    " + " ".join("M %.1f" % M for M in (0.1, 0.2, 0.3, 0.5, 0.7, 0.9, 1.0)))
        for fl, ks in SETTINGS.items():
            for deg in (0, 30, 180):
                say("  %.1f uH   %4d deg " % (fl, deg) + " ".join("%5.1f" % allowed(M, deg, ks) for M in (0.1, 0.2, 0.3, 0.5, 0.7, 0.9, 1.0)))
    open(os.path.join(br.OUT, "connector_short_%d.txt" % RATE), "w", newline="\n").write("\n".join(out) + "\n")


if __name__ == "__main__":
    main()
