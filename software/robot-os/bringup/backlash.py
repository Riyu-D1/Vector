"""Actuator backlash test (J2/J3 printed cycloid) vs the print-list gate.

  python -m bringup.backlash --port /dev/ttyUSB0 --joint J2 [--method locked-motor]
  python -m bringup.backlash --sim --joint J2 --method locked-output

locked-motor (default, as the print list specifies): the ESC holds the
motor in position; the operator hangs known masses on a lever on the
output (+ side, then - side, then + again: one hysteresis loop) and reads
an output-side sensor (dial indicator at a known radius, or a digital
inclinometer).  The joint encoder is motor-side, so it is logged at every
step and subtracted: lost motion = theta_out(sensor) - theta_motor(encoder).

locked-output (automatic cross-check, encoder only): the output is clamped;
the motor position is swept slowly through the lost motion at a reduced
current clamp while the motor-side encoder and iq are logged.

Both fit straight lines to the loaded branches (|T| above a threshold) and
take backlash = the distance between the two branch intercepts (at T = 0
for locked-motor, at T = +-free-running friction for locked-output), so
mesh compliance is not counted as backlash.  Verdict against
config.BACKLASH_ACCEPT_DEG / BACKLASH_REJECT_DEG (= the print-list gate):
PASS <= accept, FAIL > reject, MARGINAL in between (rework per the print
list; not accepted).
"""

import argparse
import math
import sys

from soma_arm import config

from .common import (require_armed, G, BringupError, add_conn_args, ask_float, confirm, connect, fit_line,
                     write_result)

NODE = {"J2": 2, "J3": 3}


def branch_intercepts(points, t_fit, t_zero=0.0):
    """points [(T, theta)] -> (theta+ at +t_zero, theta- at -t_zero, k+, k-).
    Straight-line fits of theta vs T on T >= t_fit and T <= -t_fit."""
    pos = [(t, th) for t, th in points if t >= t_fit]
    neg = [(t, th) for t, th in points if t <= -t_fit]
    if len(pos) < 2 or len(neg) < 2:
        raise BringupError("need >= 2 loaded points on each side (|T| >= %.3f N.m); got %d / %d"
                           % (t_fit, len(pos), len(neg)))
    ap_, bp, r2p = fit_line([p[0] for p in pos], [p[1] for p in pos])
    an, bn, r2n = fit_line([p[0] for p in neg], [p[1] for p in neg])
    return dict(theta_pos=ap_ + bp * t_zero, theta_neg=an - bn * t_zero,
                k_pos=1.0 / bp if bp else float("inf"), k_neg=1.0 / bn if bn else float("inf"), r2_pos=r2p, r2_neg=r2n)


def verdict(bl_deg, accept=None, reject=None):
    accept = config.BACKLASH_ACCEPT_DEG if accept is None else accept
    reject = config.BACKLASH_REJECT_DEG if reject is None else reject
    if bl_deg <= accept:
        return "PASS"
    return "FAIL" if bl_deg > reject else "MARGINAL"


def _hold_vector(io):
    return list(io.state()["pos"])


def run_locked_motor(io, joint, input_fn=input, t_max=1.0, n_steps=4, sensor="dial"):
    node = NODE[joint]
    print("== %s locked-motor backlash: motor held by the ESC, masses on the output lever" % joint)
    r_lever = ask_float("[lever m] lever radius where the masses hang (m): ", input_fn, 0.02, 1.0)
    if sensor == "dial":
        r_dial = ask_float("[dial radius m] dial-indicator radius from the joint axis (m): ", input_fn, 0.01, 1.0)
    q = _hold_vector(io)
    io.command(q)                                  # hold every channel where it is
    io.wait(0.5)
    steps = [t_max * k / n_steps for k in range(1, n_steps + 1)]
    seq = [0.0] + steps + steps[-2::-1] + [0.0] + [-s for s in steps] + [-s for s in steps[-2::-1]] + [0.0] + steps
    pts, raw = [], []
    th0 = None
    for T in seq:
        m_g = abs(T) / (G * r_lever) * 1000.0
        side = "+" if T > 0 else ("-" if T < 0 else "no")
        input_fn("[hang] {T=%+.4f} set the load to %.0f g on the %s side (T = %+.3f N.m), let it settle, press Enter: "
                 % (T, m_g, side, T))
        io.wait(0.5)
        if sensor == "dial":
            mm = ask_float("[dial mm] dial-indicator reading (mm, + = output turning +): ", input_fn)
            th_out = math.asin(max(-1.0, min(1.0, mm / 1000.0 / r_dial)))
        else:
            th_out = math.radians(ask_float("[incl deg] inclinometer reading on the output (deg): ", input_fn))
        th_m = io.can_pos(node)
        if th0 is None:
            th0 = th_out - th_m
        lost = th_out - th_m - th0
        pts.append((T, lost))
        raw.append(dict(T_nm=T, mass_g=m_g, theta_out_rad=th_out, theta_motor_rad=th_m, lost_rad=lost))
    fit = branch_intercepts(pts, t_fit=0.4 * t_max, t_zero=0.0)
    lock_motion = max(r["theta_motor_rad"] for r in raw) - min(r["theta_motor_rad"] for r in raw)
    return dict(points=raw, fit=fit, lock_motion_deg=math.degrees(lock_motion),
                inputs=dict(r_lever_m=r_lever, sensor=sensor, t_max_nm=t_max, n_steps=n_steps))


def run_locked_output(io, joint, input_fn=input, amp_deg=1.6, step_deg=0.02, i_test=1.0, dwell=0.25):
    node = NODE[joint]
    print("== %s locked-output backlash: output clamped, motor swept through the lost motion" % joint)
    input_fn("[clamp] clamp the %s OUTPUT (link/lever to the bench), motor free, then press Enter: " % joint)
    q = _hold_vector(io)
    ch = {2: 1, 3: 2}[node]
    c0 = q[ch]
    io.arm.set_current_limit(node, i_test)         # protect the clamp and the discs
    try:
        n = int(round(amp_deg / step_deg))
        path = [k for k in range(0, n + 1)] + [k for k in range(n - 1, -n - 1, -1)] + [k for k in range(-n + 1, n + 1)]
        pts, raw = [], []
        kt40 = config.KT_MOTOR * config.GEAR_RATIO
        for k in path:
            q[ch] = c0 + math.radians(k * step_deg)
            io.command(q)
            io.wait(dwell)
            th, _, iq = io.can_sample(node)
            T = iq * kt40                               # motor-side torque, output units (eta not applied)
            pts.append((T, th))
            raw.append(dict(cmd_rad=q[ch], theta_motor_rad=th, iq_a=iq, T_motor_nm=T))
        q[ch] = c0
        io.command(q)
        io.wait(0.5)
    finally:
        io.arm.set_current_limit(node, config.CURRENT_LIMIT_A[0 if node == 2 else 1])
    t_sat = i_test * kt40
    free = sorted(abs(T) for T, _ in pts)[: max(3, len(pts) // 4)]
    f_free = sum(free) / len(free)
    t_fit = max(3.0 * f_free, 0.15 * t_sat)
    loaded = [(T, th) for T, th in pts if abs(T) < 0.95 * t_sat]   # drop current-clamped samples
    fit = branch_intercepts(loaded, t_fit=t_fit, t_zero=f_free)
    return dict(points=raw, fit=fit, f_free_nm=f_free,
                inputs=dict(amp_deg=amp_deg, step_deg=step_deg, i_test_a=i_test))


def main(argv=None, input_fn=input, io=None):
    ap = argparse.ArgumentParser(prog="bringup.backlash", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    add_conn_args(ap)
    ap.add_argument("--joint", choices=sorted(NODE), default="J2")
    ap.add_argument("--method", choices=["locked-motor", "locked-output"], default="locked-motor")
    ap.add_argument("--sensor", choices=["dial", "incl"], default="dial")
    ap.add_argument("--tmax", type=float, default=1.0, help="locked-motor max output torque (N.m)")
    ap.add_argument("--amp", type=float, default=1.6, help="locked-output sweep amplitude (deg, output)")
    a = ap.parse_args(argv)
    mock = None
    if io is None:
        io, mock = connect(a)
        if mock is not None:
            input_fn = mock.operator
            mock.setup_backlash(a.joint, a.method, a.sensor)
    io.arm.ping()
    require_armed(io)
    if a.method == "locked-motor":
        r = run_locked_motor(io, a.joint, input_fn, t_max=a.tmax, sensor=a.sensor)
    else:
        r = run_locked_output(io, a.joint, input_fn, amp_deg=a.amp)
    bl = math.degrees(r["fit"]["theta_pos"] - r["fit"]["theta_neg"])
    v = verdict(bl)
    rec = dict(test="backlash", joint=a.joint, method=a.method, backlash_deg=bl, verdict=v,
               gate=dict(accept_deg=config.BACKLASH_ACCEPT_DEG, reject_deg=config.BACKLASH_REJECT_DEG,
                         source=config.BACKLASH_GATE_SOURCE),
               stiffness_nm_rad=dict(pos=r["fit"]["k_pos"], neg=r["fit"]["k_neg"]), **{k: v_ for k, v_ in r.items() if k != "fit"},
               fit=r["fit"], sim=mock is not None)
    path = write_result(rec, a.results_dir)
    print("%s total backlash %.3f deg  (accept <= %.2f, reject > %.2f)  ->  %s"
          % (a.joint, bl, config.BACKLASH_ACCEPT_DEG, config.BACKLASH_REJECT_DEG, v))
    print("mesh stiffness +%.1f / -%.1f N.m/rad; results -> %s" % (r["fit"]["k_pos"], r["fit"]["k_neg"], path))
    if v != "PASS":
        print("NOT ACCEPTED: rework per rebuild/PRINT_LIST_REBUILD.md (coupon / disc profile offset), "
              "do not load the joint above 0.25 kg until a unit passes.")
    return 0 if v == "PASS" else (2 if v == "MARGINAL" else 1)


if __name__ == "__main__":
    sys.exit(main())
