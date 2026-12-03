"""PWM frequency selection per CubeMars motor from sim/out/bus_sweep.json (sim/bus_ripple.py sweep).

Objective: lowest board switching loss + motor ripple copper loss (both rise / fall monotonically, so the
optimum is the lowest fsw that meets every constraint). Constraints, each on its worst case:
  tone      fsw - 5 fe_max > 20 kHz at the motor's 48 V no-load speed
  10x rule  the motor-inductance / board-bank mode 1 / (2 pi sqrt(L_LL C_bank)) <= fsw / 10 (user's rule, two-sided
            reading: the cable mode can never meet it and is judged on ripple instead)
  bus       ripple <= 2.4 V p-p (5 % of 48 V) at rated current, nominal damping, every supply network
  ripple    phase-current ripple <= 30 % of rated current p-p (ASSUMED design target; 20 % also reported)
Reported, not gated: least-damped bus ripple, cable and capacitor ripple current, modes near fsw / 2 fsw.

  python -X utf8 sim/fsw_select.py
"""
import collections
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bus_ripple as br  # noqa: E402
import inverter_ripple as ir  # noqa: E402

OUT = br.OUT
C_BANK_NOM = br.INPUTS["bank_n"] * br.INPUTS["bank_c"][1]


def main():
    rows = json.load(open(os.path.join(OUT, "bus_sweep.json")))
    by = collections.defaultdict(list)
    for r in rows:
        by[(r["motor"], r["fsw"])].append(r)
    lines = []
    summary = {}
    for mname, mp in ir.MOTORS.items():
        fe_max = br.FE_MAX[mname]
        f_motor_mode = 1 / (2 * math.pi * math.sqrt(mp["L_LL"] * C_BANK_NOM))
        r_ph = mp["R_LL"] / 2
        lines.append("\n%s: L_LL %.0f uH, fe_max %.0f Hz, motor-L / bank mode %.2f kHz (10x rule needs fsw >= %.1f kHz)"
                     % (mname, mp["L_LL"] * 1e6, fe_max, f_motor_mode / 1e3, 10 * f_motor_mode / 1e3))
        lines.append("  fsw   ripple(rated,M1) %rated  P_sw  P_cu,rip  total | bus nominal worst (rated) | least-damped |"
                     " cable A rms (nom) | part A rms | tone | pass")
        best = None
        summary[mname] = []
        for fsw in br.FSW_LIST:
            rs = by[(mname, fsw)]
            rated = [r for r in rs if r["op"].startswith("rated")]
            rip = max(r["rip_pp"] for r in rated)
            rip_rms = max(r["rip_rms"] for r in rated)
            p_sw = br.sw_loss(mp["I_rated"], fsw)
            p_cu = 3 * rip_rms ** 2 * r_ph
            nom = [r for r in rated if r["damping"] == "nominal"]
            v_nom = max(r["v_pp"] for r in nom)
            v_nom_net = max(nom, key=lambda r: r["v_pp"])["net"]
            v_least = max(r["v_pp"] for r in rated if r["damping"] == "least")
            i_cab = max(r["i_cable"] for r in nom)
            i_part = max(r["i_part"] for r in nom)
            v_peak_nom = max(r["v_pp"] for r in rs if r["op"].startswith("peak") and r["damping"] == "nominal")
            ok_tone = fsw - 5 * fe_max > 20e3
            ok_10x = f_motor_mode <= fsw / 10
            ok_bus = v_nom <= 2.4
            ok_rip = rip <= 0.30 * mp["I_rated"]
            ok = ok_tone and ok_10x and ok_bus and ok_rip
            flags = "".join(c if good else "-" for c, good in (("T", ok_tone), ("X", ok_10x), ("B", ok_bus), ("R", ok_rip)))
            lines.append("  %2.0f k  %5.2f A pp  %4.0f %%  %5.2f  %6.3f  %5.2f | %5.2f V (%s) | %6.2f V | %6.2f | %5.2f | %s | %s"
                         % (fsw / 1e3, rip, 100 * rip / mp["I_rated"], p_sw, p_cu, p_sw + p_cu, v_nom, v_nom_net,
                            v_least, i_cab, i_part, "ok" if ok_tone else "no", flags))
            summary[mname].append(dict(fsw=fsw, rip_pp=rip, rip_pct=100 * rip / mp["I_rated"], p_sw=p_sw, p_cu=p_cu,
                                       v_nom=v_nom, v_nom_net=v_nom_net, v_least=v_least, v_peak_nom=v_peak_nom,
                                       i_cable=i_cab, i_part=i_part, flags=flags, ok=ok))
            if ok and best is None:
                best = fsw
        lines.append("  lowest fsw passing every constraint (T tone, X 10x rule, B bus 2.4 V, R ripple 30 %%): %s"
                     % ("%.0f kHz" % (best / 1e3) if best else "none in 20-60 kHz"))
        summary[mname + " best"] = best
    for m in ir.MOTORS:
        lines += network_table(rows, m)
    print("\n".join(lines))
    open(os.path.join(OUT, "fsw_select.txt"), "w").write("\n".join(lines) + "\n")
    json.dump(summary, open(os.path.join(OUT, "fsw_select.json"), "w"), indent=1)
    plot(summary)


def network_table(rows, motor="AK70-9 V3 KV60", op_prefix="rated"):
    """Worst bus ripple per supply network (source, boards, cable length) at each fsw, nominal damping."""
    import re
    acc = collections.defaultdict(float)
    for r in rows:
        if r["motor"] != motor or not r["op"].startswith(op_prefix) or r["damping"] != "nominal":
            continue
        key = re.sub(r" c\d+$", "", r["net"].replace("nominal ", ""))
        acc[(key, r["fsw"])] = max(acc[(key, r["fsw"])], r["v_pp"])
    nets = sorted({k for k, _ in acc})
    lines = ["\nBus ripple (V p-p) by network, %s, %s current, nominal damping, worst over bank C / cable L' / M:" % (
        motor, op_prefix), "  %-22s " % "network" + " ".join("%6.0fk" % (f / 1e3) for f in br.FSW_LIST)]
    for n in nets:
        lines.append("  %-22s " % n + " ".join("%7.2f" % acc[(n, f)] for f in br.FSW_LIST))
    return lines


def plot(summary):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(2, 2, figsize=(13, 8.5))
    for mname in ir.MOTORS:
        s = summary[mname]
        f = [r["fsw"] / 1e3 for r in s]
        axes[0, 0].plot(f, [r["rip_pct"] for r in s], "o-", label=mname)
        axes[0, 1].plot(f, [r["p_sw"] + r["p_cu"] for r in s], "o-", label=mname)
        axes[1, 0].plot(f, [r["v_nom"] for r in s], "o-", label=mname + " (nominal damping)")
        axes[1, 1].plot(f, [r["v_least"] for r in s], "o-", label=mname)
    axes[0, 0].axhline(30, color="r", ls="--", lw=0.8); axes[0, 0].axhline(20, color="r", ls=":", lw=0.8)
    axes[0, 0].set_ylabel("current ripple, % of rated (p-p)"); axes[0, 0].set_title("Phase-current ripple, M 1.0")
    axes[0, 1].set_ylabel("W"); axes[0, 1].set_title("Board switching + motor ripple copper loss, rated current")
    axes[1, 0].axhline(2.4, color="r", ls="--", lw=0.8)
    axes[1, 0].set_ylabel("V p-p"); axes[1, 0].set_title("Bus ripple at the board, worst network, nominal damping")
    axes[1, 1].axhline(2.4, color="r", ls="--", lw=0.8)
    axes[1, 1].set_ylabel("V p-p"); axes[1, 1].set_title("Same, least-damped corners"); axes[1, 1].set_yscale("log")
    for ax in axes.flat:
        ax.set_xlabel("PWM frequency (kHz)"); ax.grid(alpha=0.3); ax.legend(fontsize=7)
    fig.suptitle("PWM frequency vs CubeMars motor, 48 V, rated current (sim/bus_ripple.py + sim/fsw_select.py)")
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "fsw_select.png"), dpi=105)


if __name__ == "__main__":
    main()
