"""J2 actuator efficiency on the bench: 0.5 kg at 0.20 m on the output.

  python -m bringup.efficiency --port /dev/ttyUSB0 [--mass 0.5 --radius 0.20]
  python -m bringup.efficiency --sim

The J2 module is clamped with its output lever horizontal at the
reference angle.  The tool logs iq (STATE tau = ESC TPDO3, A) at

  hold   - holding the lever horizontal,
  raise  - slow sweep through horizontal against gravity,
  lower  - slow sweep through horizontal with gravity,

and computes, per direction, eta = T / (iq * Kt * 40) with
T = (m g r + M_lever) cos(theta - theta_h) at every sample used
(|theta - theta_h| <= 5 deg, steady speed).  The sweep with the larger
|iq| is "raise" (motor driving the load); for "lower" the same formula is
> 1 when the load back-drives (eta_back = 1 / value).

If eta_fwd > 0.75 the [U] GEAR_EFF = 0.7 used to size the phase-current
clamp under-states the torque the joint really delivers at the clamp:
eta_fwd * I_cap * Kt * 40 > the verified cap.  The tool then recommends

  J2_TORQUE_CAP_NM_new = cap * GEAR_EFF / eta_fwd

which keeps the delivered torque at the clamp equal to the SF-2 verified
cap and I_cap * Kt * 40 = cap_new / GEAR_EFF <= 4.71 N.m (motor-driven
bound), and offers it (or, alternatively, GEAR_EFF = eta_fwd with the cap
unchanged) as a config.h / config.py mirror edit after confirmation.
"""

import argparse
import math
import sys

from soma_arm import config

from .common import (require_armed, G, BringupError, Mirror, add_conn_args, ask_float, confirm, connect,
                     write_result)

NODE, CH = 2, 1
MOTOR_BOUND_NM = 4.71        # J2 motor-driven bound verified in the actuator model


def _sweep(io, q, th_from, th_to, v, window, th_h, M, dt=0.02):
    """Stream a constant-speed sweep; return the samples inside +-window of
    horizontal, skipping the first/last 15 % of the sweep (speed ramps)."""
    q[CH] = th_from
    io.command(q)
    io.wait(abs(th_to - th_from) / config.JOINT_VEL_MAX[1] + 1.0)
    n = int(abs(th_to - th_from) / (v * dt))
    out = []
    for k in range(1, n + 1):
        q[CH] = th_from + (th_to - th_from) * k / n
        io.command(q)
        io.clock.sleep(dt)
        if k % 5 == 0:
            io.heartbeat()
        th, vel, iq = io.can_sample(NODE)
        if 0.15 * n <= k <= 0.85 * n and abs(th - th_h) <= window:
            out.append(dict(theta=th, vel=vel, iq=iq, T=M * math.cos(th - th_h)))
    if out:
        vm = sum(abs(x["vel"]) for x in out) / len(out)
        if vm < 0.5 * v:
            raise BringupError("J2 did not follow the sweep (mean speed %.3f rad/s vs %.3f)" % (vm, v))
    return out


def analyse(hold, sw_a, sw_b, kt=None, ratio=None):
    kt = config.KT_MOTOR if kt is None else kt
    ratio = config.GEAR_RATIO if ratio is None else ratio
    for name, s in (("hold", hold), ("sweep +", sw_a), ("sweep -", sw_b)):
        if len(s) < 5:
            raise BringupError("too few usable %s samples (%d)" % (name, len(s)))

    def eta(s):
        T = sum(x["T"] for x in s) / len(s)
        i = sum(abs(x["iq"]) for x in s) / len(s)
        return T / (i * kt * ratio), T, i
    e_a, e_b, e_h = eta(sw_a), eta(sw_b), eta(hold)
    raise_, lower = (e_a, e_b) if e_a[2] > e_b[2] else (e_b, e_a)
    return dict(eta_fwd=raise_[0], eta_lower=lower[0], eta_back=1.0 / lower[0] if lower[0] else float("inf"),
                eta_hold=e_h[0], T_nm=dict(hold=e_h[1], raise_=raise_[1], lower=lower[1]),
                iq_a=dict(hold=e_h[2], raise_=raise_[2], lower=lower[2]),
                raise_is=("+" if raise_ is e_a else "-"))


def recommend(eta_fwd, cap=None, eff=None, kt=None, ratio=None):
    cap = config.TORQUE_CAP_NM[1] if cap is None else cap
    eff = config.GEAR_EFF if eff is None else eff
    kt = config.KT_MOTOR if kt is None else kt
    ratio = config.GEAR_RATIO if ratio is None else ratio
    i_cap = cap / (kt * ratio * eff)
    rec = dict(current_cap_nm=cap, i_cap_a=i_cap, delivered_at_clamp_nm=eta_fwd * i_cap * kt * ratio,
               motor_bound_nm=i_cap * kt * ratio, change=False)
    if eta_fwd > 0.75:
        new = math.floor(cap * eff / eta_fwd * 100.0) / 100.0
        i_new = new / (kt * ratio * eff)
        rec.update(change=True, new_cap_nm=new, new_i_cap_a=i_new, new_motor_bound_nm=i_new * kt * ratio,
                   new_delivered_at_clamp_nm=eta_fwd * i_new * kt * ratio, alt_gear_eff=round(eta_fwd, 3))
        assert rec["new_motor_bound_nm"] <= MOTOR_BOUND_NM + 1e-9
    return rec


def main(argv=None, input_fn=input, io=None, mirror=None):
    ap = argparse.ArgumentParser(prog="bringup.efficiency", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    add_conn_args(ap)
    ap.add_argument("--mass", type=float, default=0.5, help="hanging mass (kg)")
    ap.add_argument("--radius", type=float, default=0.20, help="mass radius from the J2 axis (m)")
    ap.add_argument("--speed", type=float, default=0.10, help="sweep speed (rad/s output)")
    ap.add_argument("--span", type=float, default=12.0, help="sweep half-span about horizontal (deg)")
    ap.add_argument("--window", type=float, default=5.0, help="samples used within +-window of horizontal (deg)")
    a = ap.parse_args(argv)
    mock = None
    if io is None:
        io, mock = connect(a)
        if mock is not None:
            input_fn = mock.operator
            mock.setup_efficiency(a.mass, a.radius)
    mirror = mirror or Mirror()
    io.arm.ping()
    require_armed(io)
    print("== J2 efficiency: %.3f kg at %.3f m" % (a.mass, a.radius))
    m_lever = ask_float("[lever Nm] lever self-moment about J2 at horizontal (N.m, 0 if negligible): ", input_fn, 0.0, 2.0)
    input_fn("[horizontal] jog J2 until the lever is horizontal (level on the lever), then press Enter: ")
    q = list(io.state()["pos"])
    th_h = q[CH]
    M = a.mass * G * a.radius + m_lever
    io.command(q)
    io.wait(2.0)
    hold = []
    for _ in range(75):                        # 3 s at 25 Hz
        io.clock.sleep(0.04)
        th, vel, iq = io.can_sample(NODE)
        hold.append(dict(theta=th, vel=vel, iq=iq, T=M * math.cos(th - th_h)))
        io.heartbeat()
    span, win = math.radians(a.span), math.radians(a.window)
    sw_p = _sweep(io, q, th_h - span, th_h + span, a.speed, win, th_h, M)
    sw_m = _sweep(io, q, th_h + span, th_h - span, a.speed, win, th_h, M)
    q[CH] = th_h
    io.command(q)
    io.wait(1.0)
    res = analyse(hold, sw_p, sw_m)
    rec = recommend(res["eta_fwd"])
    print("eta_fwd (raise) %.3f | lower T/(iq Kt 40) %.3f (eta_back %.3f) | hold %.3f"
          % (res["eta_fwd"], res["eta_lower"], res["eta_back"], res["eta_hold"]))
    print("T %.3f N.m; iq hold %.3f / raise %.3f / lower %.3f A"
          % (res["T_nm"]["hold"], res["iq_a"]["hold"], res["iq_a"]["raise_"], res["iq_a"]["lower"]))
    print("current clamp %.2f A -> delivered at clamp %.2f N.m (cap %.2f), motor-driven bound %.2f N.m"
          % (rec["i_cap_a"], rec["delivered_at_clamp_nm"], rec["current_cap_nm"], rec["motor_bound_nm"]))
    applied = None
    if rec["change"]:
        print("eta_fwd %.3f > 0.75: RECOMMEND J2_TORQUE_CAP_NM %.2f -> %.2f N.m (I_cap %.2f A, I_cap*Kt*40 = %.2f <= %.2f;"
              " delivered at the clamp %.2f N.m)" % (res["eta_fwd"], rec["current_cap_nm"], rec["new_cap_nm"], rec["new_i_cap_a"],
                                                     rec["new_motor_bound_nm"], MOTOR_BOUND_NM, rec["new_delivered_at_clamp_nm"]))
        print("  note: the planner mirror (config.py TORQUE_CAP_NM[1]) drops too, so poses needing more than %.2f N.m"
              " (e.g. 0.38 kg at full reach, 3.06 N.m) will be refused; the alternative keeps the cap and sets"
              " GEAR_EFF = %.3f (same current clamp)." % (rec["new_cap_nm"], rec["alt_gear_eff"]))
        if not a.no_update:
            if confirm("apply J2_TORQUE_CAP_NM = %.2f to config.h AND config.py?" % rec["new_cap_nm"], input_fn):
                mirror.set_j2_cap(rec["new_cap_nm"], "efficiency eta_fwd %.3f" % res["eta_fwd"])
                applied = dict(J2_TORQUE_CAP_NM=rec["new_cap_nm"])
            elif confirm("apply GEAR_EFF = %.3f instead (cap unchanged)?" % rec["alt_gear_eff"], input_fn):
                mirror.set_gear_eff(rec["alt_gear_eff"], "efficiency eta_fwd %.3f" % res["eta_fwd"])
                applied = dict(GEAR_EFF=rec["alt_gear_eff"])
    else:
        print("eta_fwd <= 0.75: J2_TORQUE_CAP_NM unchanged.")
    out = dict(test="efficiency", joint="J2", inputs=dict(mass_kg=a.mass, radius_m=a.radius, lever_nm=m_lever,
                                                          speed_rads=a.speed, span_deg=a.span, window_deg=a.window,
                                                          kt=config.KT_MOTOR, ratio=config.GEAR_RATIO),
               result=res, recommendation=rec, applied=applied, sim=mock is not None,
               samples=dict(hold=hold, sweep_pos=sw_p, sweep_neg=sw_m))
    path = write_result(out, a.results_dir)
    print("results -> %s%s" % (path, "  (config updated: %r)" % applied if applied else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
