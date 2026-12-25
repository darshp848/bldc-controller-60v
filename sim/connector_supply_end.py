"""What must be at the supply end of a board's lead for the 10 A connector rule (D18) to hold.

  python -X utf8 sim/connector_supply_end.py             short grid, under a minute on 4 cores; writes sim/out/connector_supply_end.txt
  python -X utf8 sim/connector_supply_end.py --full      the whole grid, of the order of an hour on 4 cores (not timed); writes sim/out/connector_supply_end_full.txt
  options: --jobs N (processes, default 4), --esr MILLIOHM (one supply-end capacitor resistance instead of the grid's), --out FILE

Three ways to wire the supply:
  own      the board on its own lead; 0, 1, 3 or 6 other boards, idle, on the same supply, each on its own lead.
           Supplies: battery, bench supply, 282 uF distribution board (sim/bus_ripple.py INPUTS)
  cap      a battery with one capacitor where the lead starts; 0 or 1 other board on a 0.3 uH lead
  through  2 or 3 boards in a chain, each fed through the J2 of the one before; one of them switches

What is worked out, for every motor, voltage M = 2|v|/VBUS and angle between phase voltage and current:
  b       lead current per A of phase amplitude, A rms: bridge current spectrum x network, least damped
  est     the firmware's estimate of b for its lead setting: k0 + kv M + kq M |sin phi|
  i       the largest phase amplitude the firmware allows: the smallest of
            45 A; the bus-ripple cap at this bus voltage; 9.85 / sqrt((0.75 M cos phi)^2 + est^2); 8.4 / (0.75 M |cos phi|)
  result  i sqrt((0.75 M cos phi)^2 + b^2), the real connector current. It must not pass 10 A.

Assumed: ideal switches, sinusoidal phase current, the same bank on every board, one board switching at a time. Supplies with several
boards switching at once are not covered. Calculated, not measured.
"""
import argparse
import itertools
import math
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor

for _k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_k, "1")
import numpy as np  # noqa: E402
from scipy.signal import lfilter  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bus_ripple as br  # noqa: E402
import inverter_ripple as ir  # noqa: E402

I = br.INPUTS
FE, PTS, NH = 200.0, 200, 5000                                      # electrical Hz; points per PWM period; harmonics of FE (to 1 MHz)
ARR = {50: 1600, 60: 1333, 38: 2106}                                # timer period per PWM rate, kHz; duty cap = 1 - 148 / ARR (block 07)
SETTINGS = {0.3: (0.0, 2.05, 1.325), 0.5: (0.0, 0.85, 1.425), 1.2: (0.11, 0.0, 0.33)}   # lead setting, uH: k0, kv, kq (connector_short_leads.py)
BANK = {22.0: (35.6, 47.6), 36.0: (24.5, 32.7), 48.0: (17.8, 23.8), 60.0: (13.7, 18.3)}  # uF per board at this bus, low / high corner
RIPPLE_CAP = {22.0: 45.0, 36.0: 45.0, 48.0: 45.0, 60.0: 12.5}       # A: 45 A or block 03's bus-ripple table, whichever is less
OFF_AXIS = 0.566                                                    # firmware: bus-ripple cap factor more than 30 deg off the torque axis
LIMIT, AIM, DC_MAX, AMP_MAX = 10.0, 9.85, 8.4, 45.0                 # A rms, A rms (1.5 % under), A, A amplitude
CAP_ESL = 5e-9                                                      # H, supply-end capacitor and its connections (ASSUMED)
DAMP = {"least": (I["bank_esr"][0], I["contacts"][0], 1.0), "nominal": (I["bank_esr"][1], I["contacts"][1], 1.5)}   # ESR, contacts, wire R factor
SUPPLY = [("pds", dict(r=I["battery_r"][0], l=I["battery_l"][1], esr=I["pds_esr"][0]))]
SUPPLY += [("battery", dict(r=I["battery_r"][0], l=x)) for x in I["battery_l"]]
SUPPLY += [("bench", dict(c=c, l=x, esr=I["bench_esr"][0])) for c, x in itertools.product(I["bench_c"], I["bench_l"])]
NAME = {"pds": "282 uF distribution board", "battery": "bare battery", "bench": "bench supply"}

FULL = dict(
    bus=[(r, v) for r in (50, 60) for v in (36.0, 48.0, 60.0)] + [(38, 22.0)], motors=tuple(ir.MOTORS),
    m=(0.05, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 0.95, 1.0), phi=tuple(range(0, 181, 15)),
    leads=tuple(np.round(np.concatenate([np.arange(0.30, 1.301, 0.04), [1.2, 1.6, 2.0]]), 3)), banks=3, damping=("least", "nominal"),
    others=(1, 3, 6), other_lead=(0.3, 0.6, 1.2), cap=(10, 15, 22, 33, 47, 68, 100, 150, 220, 330, 470), esr=(1, 5), battery=(1e-6, 3e-6),
    chain=[(n, h) for n in (2, 3) for h in (0.3, 0.6, 1.2)])
SHORT = dict(                                                       # holds the full grid's worst case of each setting for own, and for cap at 22 uF and from 100 uF
    bus=[(50, 60.0), (60, 60.0), (50, 48.0), (38, 22.0)], motors=("AK70-10 KV100", "AK60-6 V3 KV80"),
    m=(0.1, 0.2, 0.4, 0.7), phi=(0, 90, 150, 180), leads=(0.30, 0.34, 0.50, 0.54, 0.58, 1.20, 1.22, 1.30), banks=2, damping=("least",),
    others=(1, 6), other_lead=(0.3, 0.6), cap=(10, 22, 47, 68, 100, 150, 220, 470), esr=(1,), battery=(1e-6, 3e-6), chain=[(2, 0.3), (2, 0.6), (3, 1.2)])


def spectrum(mot, vdc, fsw, cap, M, deg, amp=20.0):
    """DC-link current of the bridge per A of phase amplitude: (A rms)^2 at each harmonic of FE. Two-shunt duty shift as the firmware's."""
    d = ir.MOTORS[mot]
    L, R, phi = d["L_LL"] / 2, d["R_LL"] / 2, math.radians(deg)
    dt = 1 / (fsw * PTS)
    n = int(round(fsw / FE)) * PTS * 2
    t = np.arange(n) * dt
    w = 2 * math.pi * FE
    k = np.arange(3)[:, None] * 2 * math.pi / 3
    e = M * vdc / 2 * np.exp(1j * phi) - (R + 1j * w * L) * amp       # back-EMF phasor that gives this current
    th = w * t[None, :] - k
    v = M * vdc / 2 * np.cos(th + phi)
    duty = 0.5 + (v - (v.max(0) + v.min(0)) / 2) / vdc
    duty = duty - np.minimum(np.maximum(np.maximum(duty[0], duty[2]) - cap, 0.0), duty.min(0))
    s = (duty > np.abs(((t * fsw) % 1.0) * 2 - 1)[None, :]).astype(float)
    drive = (vdc * (s - s.mean(0)) - np.real(e * np.exp(1j * th))) / R
    a = math.exp(-R * dt / L)
    i = np.zeros((3, n))
    i[:, 0] = amp * np.cos(-k[:, 0])
    for p in range(3):
        i[p, 1:] = lfilter([1 - a], [1, -a], drive[p, :-1], zi=[a * i[p, 0]])[0]
    x = np.fft.rfft((s * i).sum(0)[n // 2:])[1:NH + 1]
    return 2 * np.abs(x) ** 2 / (n // 2 * amp) ** 2


def gains(net, f, ports, branches):
    """|current in each branch|^2 per A drawn at each board: [f, branch, board]."""
    A, E, nodes = net.matrices()
    B = np.zeros((A.shape[0], len(ports)))
    for j, p in enumerate(ports):
        B[p - 1, j] = 1.0
    x = np.linalg.solve(2j * math.pi * f[:, None, None] * E[None] - A[None], np.broadcast_to(B, (len(f),) + B.shape))
    return np.abs(x[:, [nodes + b for b in branches], :]) ** 2


def wirings(g, esr):
    """Every wiring as (kind, group for the table, details)."""
    for source, src in SUPPLY:
        yield "own", (NAME[source], 0), dict(source=source, src=src)
        for m, x in itertools.product(g["others"], g["other_lead"]):
            yield "own", (NAME[source], m), dict(source=source, src=src, others=m, other_lead=x)
    for h, e, m, l in itertools.product(g["cap"], esr or g["esr"], (0, 1), g["battery"]):
        yield "cap", (h,), dict(source="battery", src=dict(r=I["battery_r"][0], l=l), others=m, other_lead=0.3, cap=h, esr=e)
    for (n, hop), (source, src) in itertools.product(g["chain"], SUPPLY):
        yield "through", (n,), dict(source=source, src=src, boards=n, hop=hop)


def one_bus(job):
    """Largest connector current per (kind, group, damping, setting) at one PWM rate and bus voltage."""
    (rate, vdc), g, esr = job
    fsw, dcap = rate * 1e3, 1 - 148 / ARR[rate]
    ms = tuple(g["m"]) + (min(1.0483, dcap * 2 / math.sqrt(3)),)       # the last is top speed at this duty cap
    cases = list(itertools.product(g["motors"], ms, g["phi"]))
    W = np.array([spectrum(m, vdc, fsw, dcap, M, p) for m, M, p in cases])
    keep = W.max(0) > 1e-8 * W.sum(1).max()
    f, W = (np.arange(1, NH + 1) * FE)[keep], W[:, keep].T
    M, D = np.array([c[1] for c in cases]), np.radians([c[2] for c in cases])
    s, dc = np.abs(np.sin(D)), 0.75 * M * np.cos(D)
    ripple_cap = RIPPLE_CAP[vdc] * np.where(s <= 0.5 + 1e-9, 1.0, OFF_AXIS)
    amp = {}
    for k, (k0, kv, kq) in SETTINGS.items():
        a = np.minimum(np.minimum(ripple_cap, AMP_MAX), AIM / np.hypot(dc, k0 + kv * M + kq * M * s))
        amp[k] = np.minimum(a, DC_MAX / np.maximum(np.abs(dc), 1e-9))
    best, count = {}, {}
    for dn, (kind, group, t) in itertools.product(g["damping"], wirings(g, esr)):
        res, con, rf = DAMP[dn]
        for lead in g["leads"]:
            top = {}
            for bank in np.linspace(*BANK[vdc], g["banks"]):
                n = t.get("boards", 1)
                # bus_ripple.build takes cable lengths; 0.75 uH/m sets the wire resistance that goes with an inductance
                net, ports, k0 = br.build(t["source"], lead / 0.75, n_boards=n, hop=t.get("hop", 0.3) / 0.75, c=bank * 1e-6 / 24, lpm=0.75e-6, esr=res, contacts=con, rfac=rf, src=t["src"])
                m = t.get("others", 0)
                if m:                                                  # m equal idle boards in parallel, each on its own lead
                    net.add(1, 0, R=(t["other_lead"] / 0.75 * I["cable_r_per_m"] * rf + con + I["board_r"] + res / 24) / m,
                            L=(t["other_lead"] * 1e-6 + I["board_l"] + I["bank_esl"] / 24) / m, C=bank * 1e-6 * m)
                if "cap" in t:
                    net.add(1, 0, R=t["esr"] * 1e-3, L=CAP_ESL, C=t["cap"] * 1e-6)
                H = gains(net, f, ports, [k0 + 3 * j for j in range(n)])
                for j, p in itertools.product(range(n), range(n)):      # link j (0 is the supply lead), switching board p
                    b = np.sqrt(H[:, j, p] @ W)
                    for k in SETTINGS:
                        if min(lead, t["hop"] if j else lead) >= k - 1e-9:     # only links that are as long as the setting says
                            i = amp[k] * np.hypot(dc, b)
                            c = int(i.argmax())
                            if k not in top or i[c] > top[k][0]:
                                top[k] = (float(i[c]), dict(khz=rate, vdc=vdc, lead=float(lead), link=j, board=p, motor=cases[c][0], M=round(cases[c][1], 3), deg=cases[c][2], **{x: y for x, y in t.items() if x != "source"}))
            for k, v in top.items():
                key = (kind, group, dn, k)
                n_, over = count.get(key, (0, 0))
                count[key] = (n_ + 1, over + (v[0] > LIMIT))
                if key not in best or v[0] > best[key][0]:
                    best[key] = v
    return best, count


def where(d):
    """One line on a worst case: supply, wiring, operating point."""
    src, t = d["src"], []
    if "cap" in d:
        t.append("%g uF, %g mOhm on a battery of %.1f uH" % (d["cap"], d["esr"], src["l"] * 1e6))
    elif "c" in src:
        t.append("bench supply %.2f mF, %.1f uH" % (src["c"] * 1e3, src["l"] * 1e6))
    else:
        t.append("%s, %.1f uH" % ("282 uF distribution board on a battery" if "esr" in src else "bare battery", src["l"] * 1e6))
    if d.get("others"):
        t.append("%d other on %g uH" % (d["others"], d["other_lead"]))
    if "boards" in d:
        t.append("%d boards, %g uH between them, board %d switching, current in %s" % (d["boards"], d["hop"], d["board"] + 1, "the link to board %d" % (d["link"] + 1) if d["link"] else "the supply lead"))
    t.append("lead %.2f uH, %d kHz, %g V, %s, M %.2f, %d deg" % (d["lead"], d["khz"], d["vdc"], d["motor"], d["M"], d["deg"]))
    return "; ".join(t)


def report(g, best, count, grid, esr=None):
    """The result table as text."""
    title = {"own": "Own lead for each board: supply, number of other boards on it", "cap": "Battery with a capacitor where the lead starts: uF",
             "through": "One board through another board's J2: boards in the chain"}
    lines = ["Largest connector current the firmware's limit lets through, A rms (limit %g). %s grid. Calculated, not measured." % (LIMIT, grid),
             "One column per firmware lead setting; in brackets how many network cases pass %g A. Bus cases: %s." % (LIMIT, ", ".join("%d kHz %g V" % b for b in g["bus"]))]
    if esr:
        lines.append("Supply-end capacitor resistance: %g mOhm." % esr)
    for dn, kind in itertools.product(g["damping"], title):
        if not any(k[0] == kind and k[2] == dn for k in best):
            continue
        lines += ["", "%s (%s damping)" % (title[kind], dn), "  %-34s" % "" + "".join("%20s" % ("setting %.1f uH" % k) for k in SETTINGS)]
        for group in dict.fromkeys(k[1] for k in best if k[0] == kind and k[2] == dn):
            keys = [(kind, group, dn, k) for k in SETTINGS]
            lines.append("  %-34s" % ", ".join(map(str, group)) + "".join("%20s" % ("%.2f (%d of %d)" % (best[k][0], count[k][1], count[k][0]) if k in best else "-") for k in keys))
        for k in SETTINGS:
            q = [x for x in best if x[0] == kind and x[2] == dn and x[3] == k]
            if q:
                w = best[max(q, key=lambda x: best[x][0])]
                lines.append("  worst at %.1f uH: %.2f A: %s" % (k, w[0], where(w[1])))
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--full", action="store_true")
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--esr", type=float)
    ap.add_argument("--out")
    a = ap.parse_args()
    g, t0 = (FULL if a.full else SHORT), time.time()
    best, count = {}, {}
    with ProcessPoolExecutor(a.jobs) as ex:
        for b, c in ex.map(one_bus, [(bus, g, (a.esr,) if a.esr else None) for bus in g["bus"]]):
            for key, v in b.items():
                if key not in best or v[0] > best[key][0]:
                    best[key] = v
                n, over = count.get(key, (0, 0))
                count[key] = (n + c[key][0], over + c[key][1])
    text = report(g, best, count, "Full" if a.full else "Short", a.esr)
    print(text)
    out = a.out or os.path.join(HERE, "out", "connector_supply_end%s.txt" % ("_full" if a.full else ""))
    with open(out, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text + "\n")
    print("\n%.0f s, written to %s" % (time.time() - t0, os.path.basename(out)))


if __name__ == "__main__":
    main()
