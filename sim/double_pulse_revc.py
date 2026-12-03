"""Rev C double-pulse test in LTspice, with the loop and gate inductances extracted from the rev C copper
by sim/loop_revc.py (FastHenry, two ports).

Circuit (one half-bridge, high side off, low side switched twice):
  - power loop L11 and low-side turn-on gate loop L22, coupled by the common-source inductance M = L12,
    as the exact T-equivalent: L11 - M on the drain side, M between the low-side source and ground,
    L22 - M in the gate trace. FastHenry's L11 already includes both MOSFET packages, every DC-link
    and commutation capacitor, so the MOSFET subcircuit adds no package inductance.
  - DRV8353 IDRIVE as Thevenin sources at the Miller plateau. Turn-on current comes from VGLS, which
    is ground referenced (C45 to GND), so it returns through M. Turn-off current sinks into SPx: the
    low-side source (Kelvin) on phases A and C, ground on phase B (SPB is tied to GND at U4).
  - ISC022N10NM6 VDMOS model fitted to the datasheet (Rev 2.1). Its body diode is checked against
    Table 7 by the 'diode' run (VR 50 V, IF 25 A, 1000 A/us); TT is bracketed in the sweep because
    a SPICE diode's recovery charge does not follow di/dt as the real one does.

  python -X utf8 sim/double_pulse_revc.py diode
  python -X utf8 sim/double_pulse_revc.py gatecharge
  python -X utf8 sim/double_pulse_revc.py run <phase> <L11_nH> <L22_nH> <M_nH> [label]
Environment: LTSPICE (LTspice.exe, default under %LOCALAPPDATA%), OPTIMOS5_LIB (vendor library, optional).
"""
import os
import subprocess
import sys

import numpy as np
from spicelib import RawRead

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
LTSPICE = os.environ.get("LTSPICE", os.path.expandvars(r"%LOCALAPPDATA%\Programs\ADI\LTspice\LTspice.exe"))


def fet_model(tt=12e-9):
    # Vto / Kp fitted to the switching-relevant points, not the 147 uA threshold: Miller plateau 4.4 V at 25 A
    # (Table 6) and gfs ~ 90 S at 50 A (Table 4: 97 typ, 48.5 min). The rev A / B fit (Vto 2.8, Kp 180) put the
    # plateau at 3.35 V, which made turn-off too slow. Checked by the 'gatecharge' run.
    return (".model ISC022 VDMOS(Rg=1.4 Vto=3.6 Rd=0.9m Rs=0.4m Rb=1.5m Kp=85 lambda=0.02 "
            "Cgdmax=1.5n Cgdmin=19p a=0.45 Cgs=5.2n Cjo=11.5n m=0.55 VJ=0.9 Is=5p N=1.05 TT=%g "
            "BV=100 mfg=fit Vds=100 Ron=2.24m Qg=73n)" % tt)


# Infineon's own LTspice library for OptiMOS 5 100 V (OptiMOS5_100V_LTSpice.lib, version 240725, from
# infineon.com; not redistributed here). Point OPTIMOS5_LIB at it to run the vendor-model cases.
# BSC027N10NS5: SuperSO8, 100 V, 2.7 mOhm, the nearest OptiMOS 5 part. Its body diode has no reverse-recovery
# charge (static exponential), so it bounds the ringing from below: capacitive (Coss) ringing only.
VENDOR_LIB = os.environ.get("OPTIMOS5_LIB", "")


def subckt(tt=12e-9, l_s=0.0, fet="vdmos"):
    if fet == "bsc027":
        if not os.path.isfile(VENDOR_LIB):
            raise SystemExit("set OPTIMOS5_LIB to Infineon's OptiMOS5_100V_LTSpice.lib for the vendor-model cases")
        # package L is in the FastHenry loop: zero the model's own Ls / Ld (1 pH), keep its 2.2 nH internal gate L
        return ('.lib "%s"\n.subckt ISC022P D G S\nX1 D G S BSC027N10NS5_L1 Ls=1p Ld=1p\n.ends\n' % VENDOR_LIB)
    ls = "Ls si S %g" % l_s if l_s else "Ls si S 1p"
    return ".subckt ISC022P D G S\n%s\nM1 D G si si ISC022\n.ends\n%s\n" % (ls, fet_model(tt))


def sim(tag, text):
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, tag + ".net")
    open(path, "w").write(text)
    subprocess.run([LTSPICE, "-b", path], check=True, timeout=900)
    return RawRead(path.replace(".net", ".raw"))


def diode_test():
    """Datasheet Table 7: VR = 50 V, IF = 25 A, diF/dt = 1000 A/us -> trr 28 ns, Qrr 325 nC (typ)."""
    text = f"""* ISC022 body-diode recovery at the datasheet test condition
Vr top 0 50
I1 top sw 25
XD top sw sw ISC022P
Ls sw x 50n
S1 x 0 ctl 0 SW1
Vc ctl 0 PULSE(0 1 100n 1n 1n 1u 2u 1)
.model SW1 SW(Ron=1m Roff=1Meg Vt=0.5 Vh=0)
{subckt(l_s=0.3e-9)}
.tran 0 300n 50n 0.02n
.options plotwinsize=0
.end
"""
    raw = sim("revc_diode_test", text)
    t = np.abs(raw.get_trace("time").get_wave())
    idio = 25.0 - raw.get_trace("I(Ls)").get_wave()
    k0 = np.argmax(idio < 0)
    rev, tr = idio[k0:], t[k0:]
    kpk = np.argmin(rev)
    irrm = -rev[kpk]
    after = np.where((np.arange(len(rev)) > kpk) & (rev > -0.25 * irrm))[0]
    k_end = after[0] if len(after) else len(rev) - 1
    trr = tr[k_end] - tr[0]
    qrr = -np.trapezoid(rev[:k_end + 1], tr[:k_end + 1])
    didt = (idio[k0 - 5] - idio[k0 + 5]) / (t[k0 + 5] - t[k0 - 5])
    line = ("diode test (VR 50 V, IF 25 A): di/dt %.0f A/us, IRRM %.1f A, trr %.1f ns, Qrr %.0f nC "
            "(datasheet typ 28 ns, 325 nC; max 42 ns, 488 nC)" % (didt / 1e6, irrm, trr * 1e9, qrr * 1e9))
    print(line)
    open(os.path.join(OUT, "revc_diode_test.txt"), "w").write(line + "\n")


def gate_charge_test():
    """Datasheet Table 6 / Diagram 'gate charge': VDD 50 V, ID 25 A, VGS 0-10 V -> Qgs 24 nC, Qgd 11.9 nC,
    Qg 73 nC, plateau 4.4 V. Constant 10 mA into the gate; clamped inductive load (25 A source + diode to VDD)."""
    rows = []
    for fet in ("vdmos", "bsc027"):
        text = f"""* gate charge test, {fet}
Vdd vdd 0 50
I1 vdd d 25
Dcl d vdd Dideal
.model Dideal D(Ron=1m Vfwd=0.01)
XQ d g 0 ISC022P
Ig 0 g PULSE(0 10m 10n 1n 1n 20u 40u 1)
{"Rleak g 0 100Meg" if fet == "vdmos" else ""}
Dz g zc Dideal
Vz zc 0 10
{subckt(fet=fet)}
.tran 0 12u 0 2n
.options plotwinsize=0
.end
"""
        raw = sim("revc_gatecharge_" + fet, text)
        t = np.abs(raw.get_trace("time").get_wave())
        vg = raw.get_trace("V(g)").get_wave()
        vd = raw.get_trace("V(d)").get_wave()
        q = np.clip(t - 10e-9, 0, None) * 10e-3
        k_fall = np.argmax(vd < 49.0)                  # drain starts to fall: end of Qgs
        k_low = np.argmax(vd < 1.0)                    # drain down: end of Qgd
        k10 = np.argmax(vg > 9.99) if (vg > 9.99).any() else len(vg) - 1
        plateau = np.median(vg[k_fall:k_low]) if k_low > k_fall else float("nan")
        rows.append("%s: Qgs %.1f nC, Qgd %.1f nC, Qg(10 V) %.1f nC, plateau %.2f V"
                    % (fet, q[k_fall] * 1e9, (q[k_low] - q[k_fall]) * 1e9, q[k10] * 1e9, plateau))
    rows.append("datasheet ISC022N10NM6 (typ): Qgs 24 nC, Qgd 11.9 nC, Qg 73 nC, plateau 4.4 V")
    print("\n".join(rows))
    open(os.path.join(OUT, "revc_gatecharge.txt"), "w").write("\n".join(rows) + "\n")


def netlist(vbus, ipk, l11, l22, m, kelvin_off, idrive=(0.3, 0.6), tt=12e-9, snubber=False, name="dp",
            fet="vdmos"):
    lload = 20e-6
    t1 = ipk * lload / vbus
    r_on = (11 - 4.4) / idrive[0]
    r_off = 4.4 / idrive[1]
    snub = "Rsn sw sn 2.2\nCsn sn 0 2.2n\n" if snubber else ""
    pulse = "PULSE(0 11 1u 2n 2n %g %g 2)" % (t1, t1 + 5e-6)
    off_ref = "s_ls" if kelvin_off else "0"
    return f"""* rev C double pulse {name}
Vbus in 0 {vbus}
Lcab in dc 100n Rser=20m
Cdc dc 0 20u Rser=2m
Lvb dc d_hs {l11 - m}
XQH d_hs gh sw ISC022P
Lload d_hs sw {lload} Rser=5m
XQL sw gl s_ls ISC022P
Lcsi s_ls 0 {m}
{snub}Vghs gh sw 0
* turn-on: IDRIVEP from VGLS (ground referenced, returns through Lcsi)
Von drv_on 0 {pulse}
Don drv_on a Dsw
Ron a gl_t {r_on}
* turn-off: IDRIVEN into SPx ({'low-side source, Kelvin' if kelvin_off else 'GND on phase B'})
Voff drv_off {off_ref} {pulse}
Doff gl_t b Dsw
Roff b drv_off {r_off}
Lgate gl_t gl {l22 - m}
.model Dsw D(Ron=0.01 Vfwd=0.05)
{subckt(tt, fet=fet)}
.tran 0 {t1 + 9e-6} {t1 - 0.5e-6} 0.05n
.options plotwinsize=0
.end
"""


def run_case(tag, **kw):
    raw = sim(tag, netlist(name=tag, **kw))
    t = np.abs(raw.get_trace("time").get_wave())
    if t.min() < 1e-9:
        t = t + kw["ipk"] * 20e-6 / kw["vbus"] - 0.5e-6
    vsw = raw.get_trace("V(sw)").get_wave()
    vdhs = raw.get_trace("V(d_hs)").get_wave()
    vsls = raw.get_trace("V(s_ls)").get_wave()
    il = raw.get_trace("I(Lcsi)").get_wave()
    return t, vsw - vsls, vdhs - vsw, il


def ring_freq(t, v, t0, span=150e-9):
    m = (t > t0) & (t < t0 + span)
    tt, vv = t[m], v[m]
    settle = np.median(v[(t > t0 + 1e-6) & (t < t0 + 2e-6)])
    zc = tt[1:][np.diff(np.sign(vv - settle)) != 0]
    return 1 / (2 * np.mean(np.diff(zc[1:9]))) if len(zc) > 4 else float("nan")


def main():
    if sys.argv[1] == "diode":
        diode_test()
        return
    if sys.argv[1] == "gatecharge":
        gate_charge_test()
        return
    ph = sys.argv[2]
    l11, l22, m = (float(x) * 1e-9 for x in sys.argv[3:6])
    label = ph + ("_" + sys.argv[6] if len(sys.argv) > 6 else "")
    kelvin = ph in ("A", "C")
    base = dict(l11=l11, l22=l22, m=m, kelvin_off=kelvin)
    cases = []
    for ip, inn in ((0.05, 0.1), (0.1, 0.2), (0.15, 0.3), (0.3, 0.6), (0.45, 0.9)):
        cases.append(("60V_80A_I%d" % (ip * 1000), dict(vbus=60, ipk=80, idrive=(ip, inn))))
    cases += [("60V_20A_I150", dict(vbus=60, ipk=20, idrive=(0.15, 0.3))),
              ("60V_20A_I300", dict(vbus=60, ipk=20, idrive=(0.3, 0.6))),
              ("48V_80A_I300", dict(vbus=48, ipk=80, idrive=(0.3, 0.6))),
              ("60V_80A_I300_snub", dict(vbus=60, ipk=80, idrive=(0.3, 0.6), snubber=True)),
              ("60V_80A_I150_snub", dict(vbus=60, ipk=80, idrive=(0.15, 0.3), snubber=True)),
              ("60V_80A_I300_TT8", dict(vbus=60, ipk=80, idrive=(0.3, 0.6), tt=8e-9)),
              ("60V_80A_I300_TT18", dict(vbus=60, ipk=80, idrive=(0.3, 0.6), tt=18e-9)),
              ("60V_80A_I150_TT18", dict(vbus=60, ipk=80, idrive=(0.15, 0.3), tt=18e-9))]
    for ip, inn in ((0.15, 0.3), (0.3, 0.6), (0.45, 0.9), (1.0, 2.0)):
        cases.append(("60V_80A_I%d_vendor" % (ip * 1000), dict(vbus=60, ipk=80, idrive=(ip, inn), fet="bsc027")))
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.8))
    rows = []
    for tag, kw in cases:
        try:
            t, vls, vhs, il = run_case("revc_%s_%s" % (label, tag), **base, **kw)
        except subprocess.CalledProcessError:
            print("%-20s LTspice did not converge (see sim/out/revc_%s_%s.log)" % (tag, label, tag), flush=True)
            continue
        t_off = kw["ipk"] * 20e-6 / kw["vbus"] + 1e-6
        t_on = t_off + 5e-6
        off = (t > t_off) & (t < t_off + 2e-6)
        on2 = (t > t_on) & (t < t_on + 2e-6)
        pk_ls, pk_hs = vls[off].max(), vhs[on2].max()
        f_on = ring_freq(t, vhs, t[on2][np.argmax(vhs[on2])])
        # current slew at low-side turn-on, 10-90 % of the load current
        ion = il[on2]
        tn = t[on2]
        k10 = np.argmax(ion > 0.1 * kw["ipk"])
        k90 = np.argmax(ion > 0.9 * kw["ipk"])
        didt = 0.8 * kw["ipk"] / max(tn[k90] - tn[k10], 1e-12)
        rows.append((tag, pk_ls, pk_hs, f_on / 1e6, didt / 1e9))
        if tag.startswith("60V_80A_I") and "_" not in tag[9:]:
            mm = (t > t_on - 0.05e-6) & (t < t_on + 0.3e-6)
            axes[0].plot((t[mm] - t_on) * 1e9, vhs[mm], lw=0.9, label="IDRIVEP %s mA: %.0f V" % (tag[9:], pk_hs))
            mm = (t > t_off - 0.05e-6) & (t < t_off + 0.3e-6)
            axes[1].plot((t[mm] - t_off) * 1e9, vls[mm], lw=0.9, label="IDRIVEN %d mA: %.0f V"
                         % (2 * int(tag[9:]), pk_ls))
    for ax, ttl in zip(axes, ("High-side VDS at low-side turn-on (diode recovery)", "Low-side VDS at turn-off")):
        ax.axhline(100, color="r", ls="--", lw=0.8)
        ax.set_title("%s, 60 V 80 A" % ttl, fontsize=10)
        ax.set_xlabel("ns"); ax.set_ylabel("V"); ax.legend(fontsize=7, loc="lower right"); ax.grid(alpha=0.3)
    fig.suptitle("Rev C phase %s: L11 %.2f nH, L22 %.1f nH, common-source %.2f nH (FastHenry, rev C copper)"
                 % (ph, l11 * 1e9, l22 * 1e9, m * 1e9))
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "double_pulse_revc_%s.png" % label), dpi=110)
    with open(os.path.join(OUT, "double_pulse_revc_%s.txt" % label), "w") as fo:
        fo.write("phase %s L11 %.3f nH L22 %.3f nH M %.3f nH\n" % (ph, l11 * 1e9, l22 * 1e9, m * 1e9))
        fo.write("case\tLS_turnoff_peak_V\tHS_recovery_peak_V\tring_MHz\tdi/dt_A/ns\n")
        for r in rows:
            fo.write("%s\t%.1f\t%.1f\t%.0f\t%.2f\n" % r)
            print("%-20s LS turn-off %5.1f V  HS recovery %5.1f V  ring %3.0f MHz  di/dt %.2f A/ns" % r)


if __name__ == "__main__":
    main()
