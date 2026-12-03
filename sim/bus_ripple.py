"""DC-bus / supply-cable resonance and PWM ripple for the MD80-compatible board
(MNA network, poles and Q from the generalised eigenproblem, ripple from the switched SVPWM
DC-link current solved per harmonic, least-damped corners, carriers aligned for daisy chains).

Network = series R-L-C branches between nodes (ground = 0). One description gives:
  poles / Q:  descriptor system E x' = A x + B u, finite generalised eigenvalues of (A, E)
  Z(f):       (j w E - A) x = B u
The inverter's DC-link current comes from sim/inverter_ripple.py (checked against Kolar & Round, within 0.7 %).

Inputs and sources (tags: DATASHEET, PUBLISHED-DESIGN, ASSUMED) are in INPUTS below and in docs/simulation.md.

  python -X utf8 sim/bus_ripple.py poles        modes (f, Q) of every network at every corner
  python -X utf8 sim/bus_ripple.py xcheck       |Z| of one network vs LTspice AC
  python -X utf8 sim/bus_ripple.py sweep        joint sweep: motor x fsw x network corners -> JSON + figures
"""
import itertools
import json
import math
import os
import subprocess
import sys

import numpy as np
import scipy.linalg

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import inverter_ripple as ir  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")

INPUTS = {
    # board DC link: 24x TDK C3216X7S2A225K160AB. C at bias from TDK Product Center characteristic data
    # (reference data, read 3 Dec 2026): 0.80 uF at 48 V, 0.62 uF at 60 V; 0.90 uF upper corner (+12 %: AC level and
    # temperature, ASSUMED). ESR 27 mOhm at 40 kHz, 14 mOhm at 100 kHz (TDK graph). ESL per part from Murata SimSurfing data for 1206 100 V parts.
    "bank_n": 24, "bank_c": (0.62e-6, 0.80e-6, 0.90e-6), "bank_esr": (14e-3, 27e-3, 40e-3), "bank_esl": 0.55e-9,
    "board_l": 3e-9, "board_r": 0.5e-3,                       # J1/J2 to the DC-link rows (ASSUMED, rev C copper)
    # cable: Micro-Fit 3.0 harness, 2x 18 AWG per pole (Molex 43030 crimp range 18-24 AWG); loop L' from
    # (mu0/pi) acosh(D/2a) x 1.138 (FHWA measured / formula); R' = 20.9 mOhm/m per wire, 2 in parallel
    "cable_l_per_m": (0.50e-6, 0.75e-6, 1.30e-6), "cable_r_per_m": 20.9e-3,
    "contacts": (4e-3, 8e-3, 20e-3),                          # two Micro-Fit pairs per end, 10 mOhm max each (DATASHEET)
    "lengths": (0.3, 1.0, 2.0),
    # sources
    "battery_r": (0.025, 0.040, 0.080), "battery_l": (0.4e-6, 1.0e-6, 3.0e-6),          # 13S Li-ion pack (ASSUMED)
    "pds_c": 282e-6, "pds_esr": (3e-3, 5e-3, 8e-3), "pds_esl": 10e-9, "pds_r": 1.35e-3, # MAB PDS (PUBLISHED-DESIGN; ESR ASSUMED)
    "pds_lead_l": 0.3e-6, "pds_lead_r": 6e-3,                                           # battery -> PDS lead (ASSUMED)
    "bench_c": (0.72e-3, 6.12e-3), "bench_esr": (3e-3, 30e-3), "bench_l": (0.1e-6, 0.6e-6),  # EA PSI 9000 datasheet
    "bench_reg_r": 5e-3, "bench_reg_l": 1e-6,
}


class Net:
    """Series R-L-C branches. C=None means no capacitor (DC path)."""

    def __init__(self):
        self.br = []          # (a, b, R, L, C)
        self.nodes = {0}

    def add(self, a, b, R=0.0, L=0.0, C=None):
        self.br.append((a, b, R, L, C))
        self.nodes |= {a, b}

    def matrices(self):
        nn = max(self.nodes)                  # node voltages 1..nn
        nb = len(self.br)
        ncap = sum(1 for b in self.br if b[4] is not None)
        n = nn + nb + ncap
        A = np.zeros((n, n)); E = np.zeros((n, n))
        ci = nn + nb
        for k, (a, b, R, L, C) in enumerate(self.br):
            ib = nn + k
            for node, sgn in ((a, -1.0), (b, 1.0)):   # branch current leaves a, enters b
                if node:
                    A[node - 1, ib] += sgn
            # v_a - v_b - R i - vc = L di/dt
            if a:
                A[ib, a - 1] += 1
            if b:
                A[ib, b - 1] -= 1
            A[ib, ib] -= R
            E[ib, ib] = L
            if C is not None:
                A[ib, ci] -= 1
                A[ci, ib] = 1.0               # C dvc/dt = i
                E[ci, ci] = C
                ci += 1
        return A, E, nn

    def poles(self):
        A, E, _ = self.matrices()
        w = scipy.linalg.eigvals(A, E)
        w = w[np.isfinite(w)]
        w = w[(w.imag > 0) & (np.abs(w) > 2 * math.pi * 100)]
        return sorted((abs(s) / (2 * math.pi), abs(s) / (-2 * s.real) if s.real < 0 else float("inf")) for s in w)

    def zmat(self, f, ports):
        """Transfer impedances between injection nodes `ports` (current drawn from each port node)."""
        A, E, nn = self.matrices()
        n = A.shape[0]
        B = np.zeros((n, len(ports)))
        for j, p in enumerate(ports):
            B[p - 1, j] = 1.0
        out = []
        for fi in np.atleast_1d(f):
            x = np.linalg.solve(1j * 2 * math.pi * fi * E - A, B)
            out.append(x[[p - 1 for p in ports], :])
        return np.array(out)                  # [f, port_out, port_in]

    def branch_i(self, f, ports, k):
        """Current in branch k per unit current at each port."""
        A, E, nn = self.matrices()
        n = A.shape[0]
        B = np.zeros((n, len(ports)))
        for j, p in enumerate(ports):
            B[p - 1, j] = 1.0
        res = []
        for fi in np.atleast_1d(f):
            x = np.linalg.solve(1j * 2 * math.pi * fi * E - A, B)
            res.append(x[nn + k, :])
        return np.array(res)


def build(source, length, n_boards=1, hop=0.3, c=None, esr=None, lpm=None, contacts=None, src=None, rfac=1.0,
          damping=None):
    """Source -> cable -> board 1 [-> hop -> board 2 ...]. Returns net, list of board port nodes, cable branch index."""
    I = INPUTS
    c = c if c is not None else I["bank_c"][1]
    esr = esr if esr is not None else I["bank_esr"][1]
    lpm = lpm if lpm is not None else I["cable_l_per_m"][1]
    contacts = contacts if contacts is not None else I["contacts"][1]
    src = src or {}
    net = Net()
    S = 1
    if source == "battery":
        net.add(S, 0, R=src.get("r", I["battery_r"][1]), L=src.get("l", I["battery_l"][1]))
    elif source == "pds":
        net.add(S, 0, R=I["pds_esr"][1] if "esr" not in src else src["esr"], L=I["pds_esl"], C=I["pds_c"])
        net.add(S, 2, R=I["pds_r"] + I["pds_lead_r"], L=I["pds_lead_l"])
        net.add(2, 0, R=src.get("r", I["battery_r"][1]), L=src.get("l", I["battery_l"][1]))
    elif source == "bench":
        net.add(S, 0, R=src.get("esr", I["bench_esr"][0]), L=src.get("l", I["bench_l"][0]), C=src.get("c", I["bench_c"][0]))
        net.add(S, 0, R=I["bench_reg_r"], L=I["bench_reg_l"])
    else:
        raise ValueError(source)
    nxt = max(net.nodes) + 1
    ports = []
    prev = S
    cable_k = None
    for b in range(n_boards):
        seg = length if b == 0 else hop
        j = nxt; nxt += 1                      # connector node at the board
        p = nxt; nxt += 1                      # DC-link node
        if b == 0:
            cable_k = len(net.br)
        net.add(prev, j, R=seg * I["cable_r_per_m"] * rfac + contacts, L=seg * lpm)
        net.add(j, p, R=I["board_r"], L=I["board_l"])
        net.add(p, 0, R=esr / I["bank_n"], L=I["bank_esl"] / I["bank_n"], C=c * I["bank_n"])
        ports.append(p)
        prev = j                               # daisy chain continues from this board's second connector
    return net, ports, cable_k


def corners(source, damping="least"):
    """Corners over bank C and cable L'. damping 'least' (every loss term at its minimum, DC wire
    resistance) or 'nominal' (mid ESR and contacts, cable R x 1.5 for skin + proximity at 30-60 kHz on 18 AWG,
    ASSUMED; mid source values)."""
    I = INPUTS
    lo = damping == "least"
    j = 0 if lo else 1
    out = []
    for c, lpm in itertools.product(I["bank_c"], I["cable_l_per_m"]):
        base = dict(c=c, lpm=lpm, esr=I["bank_esr"][j], contacts=I["contacts"][j], rfac=1.0 if lo else 1.5,
                    damping=damping)
        if source == "battery":
            for l in I["battery_l"]:
                out.append(dict(base, src=dict(r=I["battery_r"][j], l=l)))
        elif source == "pds":
            out.append(dict(base, src=dict(r=I["battery_r"][j], l=I["battery_l"][1], esr=I["pds_esr"][j])))
        elif source == "bench":
            for cc, ll in itertools.product(I["bench_c"], I["bench_l"]):
                out.append(dict(base, src=dict(c=cc, l=ll, esr=I["bench_esr"][0] if lo else 10e-3)))
    return out


NETS = [("battery", 1), ("pds", 1), ("bench", 1), ("pds", 2), ("pds", 4)]


def selftest():
    """Guard D2: series R-L-C to ground fed from a parallel C: one mode, f and Q against the closed form."""
    net = Net()
    L, C1, C2, R = 1e-6, 20e-6, 1e-3, 0.05             # cable L into a 20 uF bank, stiff 1 mF source cap
    net.add(1, 0, R=0.0, L=0.0, C=C2)
    net.add(1, 2, R=R, L=L)
    net.add(2, 0, C=C1)
    ceq = C1 * C2 / (C1 + C2)
    f0 = 1 / (2 * math.pi * math.sqrt(L * ceq)); q0 = math.sqrt(L / ceq) / R
    (f, q), = net.poles()
    z = abs(net.zmat([f0], [2])[0, 0, 0])
    print("selftest: f %.3f kHz (closed form %.3f), Q %.3f (closed form %.3f); |Z| at f0 %.3f Ohm (Q*Z0 %.3f)"
          % (f / 1e3, f0 / 1e3, q, q0, z, q0 * math.sqrt(L / C1)))


def poles_report():
    selftest()
    rows = []
    for (source, nb), length in itertools.product(NETS, INPUTS["lengths"]):
        worst = None
        for cor in corners(source):
            net, ports, _ = build(source, length, n_boards=nb, **cor)
            for f, q in net.poles():
                if f > 5e3 and (worst is None or q > worst[1]):
                    worst = (f, q, cor)
        modes = [(f, q) for f, q in build(source, length, n_boards=nb, rfac=1.5)[0].poles() if f > 1e3]
        rows.append(dict(source=source, boards=nb, length=length, worst_f=worst[0], worst_q=worst[1],
                         nominal=modes))
        print("%-8s x%d  %.1f m  worst mode %.1f kHz Q %.2f | nominal: %s" % (
            source, nb, length, worst[0] / 1e3, worst[1],
            ", ".join("%.1f kHz Q %.2f" % (f / 1e3, q) for f, q in modes if f < 1e6)), flush=True)
    json.dump(rows, open(os.path.join(OUT, "bus_poles.json"), "w"), indent=1, default=str)


def xcheck():
    """|Z| at the board for 'battery, 1 m, nominal' from this MNA vs an LTspice AC run of the same branches."""
    net, ports, _ = build("battery", 1.0)
    f = np.logspace(3, 6, 61)
    z = np.abs(net.zmat(f, ports)[:, 0, 0])
    lines = ["* bus xcheck", "I1 0 n%d AC 1" % ports[0]]
    for k, (a, b, R, L, C) in enumerate(net.br):
        na = "n%d" % a if a else "0"
        nb = "n%d" % b if b else "0"
        mids = [na]
        parts = []
        if R:
            parts.append(("R", R))
        if L:
            parts.append(("L", L))
        if C is not None:
            parts.append(("C", C))
        for j, (kind, val) in enumerate(parts):
            nxt = nb if j == len(parts) - 1 else "m%d_%d" % (k, j)
            lines.append("%s%d_%d %s %s %g%s" % (kind, k, j, mids[-1], nxt, val,
                                                 " Rser=0" if kind == "L" else ""))  # LTspice default L Rser is 1 mOhm
            mids.append(nxt)
        if not parts:
            lines.append("R%d %s %s 1e-9" % (k, na, nb))
    lines += [".ac dec 400 1k 1Meg", ".end"]
    path = os.path.join(OUT, "bus_xcheck.net")
    open(path, "w").write("\n".join(lines) + "\n")
    lts = os.environ.get("LTSPICE", os.path.expandvars(r"%LOCALAPPDATA%\Programs\ADI\LTspice\LTspice.exe"))
    subprocess.run([lts, "-b", path], check=True, timeout=300)
    from spicelib import RawRead
    raw = RawRead(path.replace(".net", ".raw"))
    fs = np.abs(raw.get_trace("frequency").get_wave())
    vs = np.abs(raw.get_trace("V(n%d)" % ports[0]).get_wave())
    f = fs                                     # compare at LTspice's own frequency points
    z = np.abs(net.zmat(f, ports)[:, 0, 0])
    err = np.max(np.abs(vs / z - 1))
    k = int(np.argmax(z))
    line = ("battery 1 m nominal: MNA peak %.2f kHz %.1f mOhm; LTspice %.2f kHz %.1f mOhm; max |Z| difference %.2f %%"
            % (f[k] / 1e3, z[k] * 1e3, fs[np.argmax(vs)] / 1e3, vs.max() * 1e3, 100 * err))
    print(line)
    open(os.path.join(OUT, "bus_xcheck.txt"), "w").write(line + "\n")


def solve_stack(net, f, ports, inj):
    """All node / branch quantities for current `inj[k]` drawn at every port at frequency f[k] (aligned carriers)."""
    A, E, nn = net.matrices()
    n = A.shape[0]
    B = np.zeros(n)
    for p in ports:
        B[p - 1] = 1.0
    w = 2 * math.pi * np.asarray(f)
    Mx = 1j * w[:, None, None] * E[None] - A[None]
    x = np.linalg.solve(Mx, np.broadcast_to(B, (len(f), n))[..., None])[..., 0]
    return x * inj[:, None], nn


FE = 200.0          # electrical frequency of the ripple runs (fsw / FE integer, exactly periodic window)
VDC = 48.0
FMAX = 1e6          # harmonics solved up to 1 MHz (bank impedance is ESL-dominated above ~1 MHz)
FSW_LIST = (20e3, 24e3, 28e3, 32e3, 36e3, 40e3, 48e3, 60e3)
FE_MAX = {"AK70-10 KV100": 480 * 10 * 21 / 60, "AK10-9 V2 KV60": 320 * 9 * 21 / 60,
          "AK70-9 V3 KV60": 320 * 9 * 21 / 60, "AK60-6 V3 KV80": 640 * 6 * 14 / 60}   # no-load at 48 V (DATASHEET)


def sw_loss(i_pk, fsw, vdc=VDC):
    """Board switching loss, hand estimate from the rev C double pulse at IDRIVE 150 / 300 mA (CALC): voltage edges
    Qgd / IDRIVE (79 / 40 ns), current edges at ~1.3 / 3 A/ns; per phase 0.5 V I_avg (t_on + t_off) fsw."""
    i_avg = 2 / math.pi * i_pk
    t = 11.9e-9 / 0.15 + i_avg / 1.3e9 + 11.9e-9 / 0.3 + i_avg / 3e9
    return 3 * 0.5 * vdc * i_avg * t * fsw


def net_cases():
    for damping in ("nominal", "least"):
        for (source, nb), length in itertools.product(NETS, INPUTS["lengths"]):
            for ci, cor in enumerate(corners(source, damping)):
                yield "%s %s x%d %.1fm c%d" % (damping, source, nb, length, ci), source, nb, length, cor


def sweep():
    rows = []
    cases = list(net_cases())
    built = {}
    for name, source, nb, length, cor in cases:
        net, ports, cable_k = build(source, length, n_boards=nb, **cor)
        built[name] = (net, ports, cable_k, cor, net.poles())
    print("networks x corners:", len(built), flush=True)
    for mname, mp in ir.MOTORS.items():
        for fsw in FSW_LIST:
            for op, i_pk, M in (("rated M0.5", mp["I_rated"], 0.5), ("rated M1.0", mp["I_rated"], 1.0),
                                ("peak M0.5", mp["I_peak"], 0.5), ("peak M1.0", mp["I_peak"], 1.0)):
                res = ir.run(VDC, fsw, mp["L_LL"] / 2, mp["R_LL"] / 2, i_pk, M, FE, pts=400)
                ia = res["i"][0]
                tt = res["t"]
                fund = 2 * np.mean(ia * np.cos(2 * math.pi * FE * tt + 0)) * np.cos(2 * math.pi * FE * tt) + \
                    2 * np.mean(ia * np.sin(2 * math.pi * FE * tt)) * np.sin(2 * math.pi * FE * tt)
                rip_rms = float(np.sqrt(np.mean((ia - fund) ** 2)))
                rip_pp = ir.ripple_pp(res, fsw, 400)
                idc = res["idc"]
                N = len(idc)
                spec = np.fft.rfft(idc) / N
                k = np.arange(len(spec))
                f = k * FE
                keep = (k >= 1) & (f <= FMAX)
                fk, Ik = f[keep], spec[keep]
                worst = dict(v_pp=0.0, i_cable=0.0, i_part=0.0, name="", nom_v_pp=0.0, nom_name="")
                for name, (net, ports, cable_k, cor, poles) in built.items():
                    x, nn = solve_stack(net, fk, ports, Ik)
                    full = np.zeros(len(spec), complex)
                    vpp = 0.0
                    for p in ports:
                        full[keep] = x[:, p - 1]
                        v = np.fft.irfft(full, n=N) * N
                        vpp = max(vpp, float(v.max() - v.min()))
                    i_cab = float(np.sqrt(2 * np.sum(np.abs(x[:, nn + cable_k]) ** 2)))
                    zb = cor["esr"] / INPUTS["bank_n"] + 1j * 2 * math.pi * fk * INPUTS["bank_esl"] / INPUTS["bank_n"] + \
                        1 / (1j * 2 * math.pi * fk * cor["c"] * INPUTS["bank_n"])
                    i_part = max(float(np.sqrt(2 * np.sum(np.abs(x[:, p - 1] / zb) ** 2))) / INPUTS["bank_n"] for p in ports)
                    near = [(pf, q) for pf, q in poles if q > 0.7 and (abs(pf / fsw - 1) < 0.1 or abs(pf / (2 * fsw) - 1) < 0.1)]
                    rows.append(dict(motor=mname, fsw=fsw, op=op, net=name, damping=cor["damping"], v_pp=vpp,
                                     i_cable=i_cab, i_part=i_part, near_mode=near, rip_pp=rip_pp, rip_rms=rip_rms,
                                     sw_loss=sw_loss(i_pk, fsw)))
                    if vpp > worst["v_pp"]:
                        worst.update(v_pp=vpp, name=name)
                    if cor["damping"] == "nominal" and vpp > worst["nom_v_pp"]:
                        worst.update(nom_v_pp=vpp, nom_name=name)
                    worst["i_cable"] = max(worst["i_cable"], i_cab)
                    worst["i_part"] = max(worst["i_part"], i_part)
                print("%-15s %2.0f kHz %-10s ripple %5.2f A pp | bus nominal worst %5.2f V pp (%s) | least-damped %5.2f V pp"
                      " (%s), cable %5.2f A rms, part %.2f A rms"
                      % (mname, fsw / 1e3, op, rip_pp, worst["nom_v_pp"], worst["nom_name"], worst["v_pp"], worst["name"],
                         worst["i_cable"], worst["i_part"]), flush=True)
    json.dump(rows, open(os.path.join(OUT, "bus_sweep.json"), "w"))


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    {"poles": poles_report, "xcheck": xcheck, "sweep": sweep}[sys.argv[1]]()
