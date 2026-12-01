"""J1 friction + inertia torque at 600 counts/s with the arm extended.

  python -m bringup.j1_friction --port /dev/ttyUSB0 [--swing 60 --cycles 3]
  python -m bringup.j1_friction --sim

The arm must already be in an extended pose (J2->TCP horizontal reach
>= 0.30 m, checked by FK on the measured joint angles).  J1 is stepped
between q1 +- swing (inside the +-150 deg software limit); the base node
moves the STS3250 at its goal speed FT_CMD_SPEED = 600 counts/s.  The tool
logs Present_Load (STATE tau, 25 Hz) and speed, converts load units to N.m
(the latest servo_load calibration for id 1 if there is one, else the
nominal 4.90 N.m / 1000 [U]) and reports cruise friction, the
acceleration (inertia) peak and the overall peak |T|.

New limit = max(1.5 x measured peak, 25 % of stall) -> register (via the
servo_load register fit when available).  After confirmation it is
written to FT_TORQUE_LIMIT[J1] (config.h) and SERVO_TORQUE_LIMIT[0]
(config.py).
"""

import argparse
import math
import sys

from soma_arm import config
from soma_arm.kinematics import ArmKinematics

from .common import (require_armed, SERVO_STALL_NM, BringupError, Mirror, add_conn_args, confirm, connect,
                     latest_result, write_result)

SID, CH = 1, 0
CPS = 600.0


def reach(q6):
    pts = ArmKinematics().joint_positions(q6)
    j2, tcp = pts[1], pts[-1]
    return math.hypot(tcp[0] - j2[0], tcp[1] - j2[1])


def limit_from(peak_nm, cal=None, stall=SERVO_STALL_NM[SID]):
    want = max(1.5 * peak_nm, 0.25 * stall)
    if cal is not None:
        a, b = cal["reg_fit"]["a_nm"], cal["reg_fit"]["b_nm_per_count"]
        reg = (want - a) / b
    else:
        reg = want / stall * 1000.0
    reg = int(math.ceil(reg - 1e-9))
    return want, max(250 if cal is None else 1, min(1000, reg))


def main(argv=None, input_fn=input, io=None, mirror=None):
    ap = argparse.ArgumentParser(prog="bringup.j1_friction", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    add_conn_args(ap)
    ap.add_argument("--swing", type=float, default=60.0, help="J1 swing either side of the start angle (deg)")
    ap.add_argument("--cycles", type=int, default=3)
    a = ap.parse_args(argv)
    mock = None
    if io is None:
        io, mock = connect(a)
        if mock is not None:
            input_fn = mock.operator
            mock.setup_j1()
    mirror = mirror or Mirror()
    io.arm.ping()
    require_armed(io)
    q = list(io.state()["pos"])
    r = reach(q[:6])
    if r < 0.30:
        raise BringupError("arm not extended: J2->TCP horizontal reach %.3f m < 0.30 m" % r)
    q1 = q[CH]
    lo, hi = q1 - math.radians(a.swing), q1 + math.radians(a.swing)
    if lo < config.JOINT_MIN[0] or hi > config.JOINT_MAX[0]:
        raise BringupError("J1 swing %.1f..%.1f deg leaves the +-150 deg limit" % (math.degrees(lo), math.degrees(hi)))
    input_fn("[clear] arm extended (reach %.3f m), sweep J1 %.0f..%.0f deg: clear the area, press Enter: "
             % (r, math.degrees(lo), math.degrees(hi)))
    cal = latest_result("servo_load", a.results_dir)
    cal1 = None
    if cal:
        cal1 = next((s for s in cal["servos"] if s["id"] == SID), None)
    k = cal1["load_nm_per_unit"] if cal1 else SERVO_STALL_NM[SID] / 1000.0
    samples = []
    travel = math.radians(2 * a.swing) * 4096 / (2 * math.pi) / CPS
    for target in [lo] + [hi, lo] * a.cycles + [q1]:
        q[CH] = target
        io.command(q)
        t = 0.0
        while t < travel + 0.6:
            io.clock.sleep(0.04)
            if int(t / 0.04) % 3 == 0:
                io.heartbeat()
            pos, vel, load = io.servo_sample(SID)
            samples.append(dict(t=t, pos=pos, vel_cps=vel * 4096 / (2 * math.pi), load=load))
            t += 0.04
    cruise = [s for s in samples if abs(s["vel_cps"]) >= 0.9 * CPS]
    if len(cruise) < 5:
        raise BringupError("J1 never reached 600 counts/s cruise (check FT_CMD_SPEED / torque limit)")
    v_cruise = sum(abs(s["vel_cps"]) for s in cruise) / len(cruise)
    fric = sum(abs(s["load"]) for s in cruise) / len(cruise) * k
    peak = max(abs(s["load"]) for s in samples) * k
    want, reg = limit_from(peak, cal1)
    old = config.SERVO_TORQUE_LIMIT[CH]
    print("J1 cruise %.0f counts/s; friction %.3f N.m, peak (accel) %.3f N.m [%s]"
          % (v_cruise, fric, peak, "servo_load calibration" if cal1 else "nominal 4.90/1000 [U]"))
    print("limit = max(1.5 x %.3f, 25 %% x %.2f) = %.3f N.m -> register %d (configured %d)"
          % (peak, SERVO_STALL_NM[SID], want, reg, old))
    applied = None
    if reg != old and not a.no_update:
        if confirm("write J1 torque limit %d to config.h AND config.py?" % reg, input_fn):
            mirror.set_servo_limit(SID, reg, "j1_friction peak %.3f N.m" % peak)
            applied = reg
    path = write_result(dict(test="j1_friction", inputs=dict(swing_deg=a.swing, cycles=a.cycles, reach_m=r,
                                                             load_nm_per_unit=k, calibrated=bool(cal1)),
                             result=dict(cruise_cps=v_cruise, friction_nm=fric, peak_nm=peak, limit_nm=want,
                                         register=reg, register_before=old),
                             applied=applied, sim=mock is not None, samples=samples), a.results_dir)
    print("results -> %s%s" % (path, "  (config updated: J1 %d)" % applied if applied else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
