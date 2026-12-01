"""STS servo load calibration: Present_Load vs a spring-scale reading.

  python -m bringup.servo_load --port /dev/ttyUSB0 [--ids 1,4,5,6,7] [--radius 0.05]
  python -m bringup.servo_load --sim

Per servo: a lever on the horn pushes a spring scale (fixed to the bench)
at radius r.  For each torque-limit register step (fractions of the
configured limit) the tool writes register 48, drives the horn into the
scale (the servo stalls at its limit), averages Present_Load (reg 60,
read over the bus) and asks for the scale reading.  It fits

  torque = a_reg + b_reg * register        (register -> N.m linearity)
  torque = b_load * Present_Load           (load units -> N.m)

and reports the measured torque at the configured register against the
assumed value (register / 1000 x stall).  It recommends the register that
gives the DESIGN torque (configured register / 1000 x nominal stall) and,
after confirmation, writes it to FT_TORQUE_LIMIT (config.h) and
SERVO_TORQUE_LIMIT (config.py).  The configured limit is re-written when
the servo is done.
"""

import argparse
import math
import sys

from soma_arm import config
from soma_arm.feetech import Reg

from .common import (require_armed, G, SERVO_CHAN, SERVO_NAME, SERVO_STALL_NM, BringupError, Mirror, add_conn_args,
                     ask_float, confirm, connect, fit_line, write_result)

FRACS = (0.5, 0.75, 1.0, 1.25)


def calibrate_one(io, sid, r, input_fn=input, fracs=FRACS, push=200, n_read=8, unit="N"):
    reg0 = config.SERVO_TORQUE_LIMIT[SERVO_CHAN[sid]]
    name = SERVO_NAME[sid]
    input_fn("[scale %d] %s (id %d): hook the spring scale at r = %.3f m on the horn lever, + direction, press Enter: "
             % (sid, name, sid, r))
    pos0 = io.servo_sample(sid)[0]
    q = list(io.state()["pos"])
    ch = SERVO_CHAN[sid]
    pts = []
    try:
        for f in fracs:
            reg = int(min(1000, round(reg0 * f)))
            io.servo_write_u16(sid, int(Reg.TORQUE_LIMIT), reg)
            q[ch] = pos0 + push * 2 * math.pi / 4096.0
            io.command(q)
            io.wait(1.5)
            loads = []
            for _ in range(n_read):
                loads.append(io.servo_load(sid))
                io.wait(0.05)
            load = sum(loads) / len(loads)
            v = ask_float("[scale reading %d] {reg=%d} spring-scale reading (%s): " % (sid, reg, unit), input_fn, 0.0)
            F = v * G if unit == "kg" else v
            pts.append(dict(register=reg, present_load=load, scale=v, force_n=F, torque_nm=F * r))
            q[ch] = pos0
            io.command(q)
            io.wait(0.8)
    finally:
        io.servo_write_u16(sid, int(Reg.TORQUE_LIMIT), reg0)
    return pts


def analyse(sid, pts):
    reg0 = config.SERVO_TORQUE_LIMIT[SERVO_CHAN[sid]]
    stall = SERVO_STALL_NM[sid]
    a, b, r2 = fit_line([p["register"] for p in pts], [p["torque_nm"] for p in pts])
    loads = [abs(p["present_load"]) for p in pts]
    tq = [p["torque_nm"] for p in pts]
    b_load = sum(l * t for l, t in zip(loads, tq)) / sum(l * l for l in loads)      # through the origin
    t_design = reg0 / 1000.0 * stall
    t_meas = a + b * reg0
    if b <= 0:
        raise BringupError("servo %d: torque does not rise with the register (slope %.4g)" % (sid, b))
    reg_new = int(math.ceil((t_design - a) / b))
    return dict(id=sid, joint=SERVO_NAME[sid], register_cfg=reg0, stall_nominal_nm=stall,
                torque_assumed_nm=t_design, torque_measured_at_cfg_nm=t_meas, ratio_meas_assumed=t_meas / t_design,
                reg_fit=dict(a_nm=a, b_nm_per_count=b, r2=r2), load_nm_per_unit=b_load,
                load_nm_per_unit_nominal=stall / 1000.0, register_for_design=max(1, min(1000, reg_new)))


def main(argv=None, input_fn=input, io=None, mirror=None):
    ap = argparse.ArgumentParser(prog="bringup.servo_load", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    add_conn_args(ap)
    ap.add_argument("--ids", default="1,4,5,6,7")
    ap.add_argument("--radius", type=float, default=0.05, help="scale hook radius on the horn lever (m)")
    ap.add_argument("--unit", choices=["N", "kg"], default="N")
    a = ap.parse_args(argv)
    ids = [int(s) for s in a.ids.split(",")]
    mock = None
    if io is None:
        io, mock = connect(a)
        if mock is not None:
            input_fn = mock.operator
            mock.setup_servo_load(ids, a.radius)
    mirror = mirror or Mirror()
    io.arm.ping()
    require_armed(io)
    results, applied = [], {}
    for sid in ids:
        pts = calibrate_one(io, sid, a.radius, input_fn, unit=a.unit)
        res = analyse(sid, pts)
        res["points"] = pts
        results.append(res)
        print("%-4s id %d: torque@reg %d measured %.3f N.m vs assumed %.3f (x%.2f); fit r2 %.4f; %.5f N.m/load-unit (nominal %.5f)"
              % (res["joint"], sid, res["register_cfg"], res["torque_measured_at_cfg_nm"], res["torque_assumed_nm"],
                 res["ratio_meas_assumed"], res["reg_fit"]["r2"], res["load_nm_per_unit"], res["load_nm_per_unit_nominal"]))
        if abs(res["register_for_design"] - res["register_cfg"]) > max(2, 0.02 * res["register_cfg"]):
            print("     register for the design torque %.3f N.m: %d (configured %d)"
                  % (res["torque_assumed_nm"], res["register_for_design"], res["register_cfg"]))
            if not a.no_update and confirm("write %s torque limit %d to config.h AND config.py?"
                                           % (res["joint"], res["register_for_design"]), input_fn):
                mirror.set_servo_limit(sid, res["register_for_design"], "servo_load %s" % res["joint"])
                applied[res["joint"]] = res["register_for_design"]
    path = write_result(dict(test="servo_load", inputs=dict(ids=ids, radius_m=a.radius, unit=a.unit, fracs=list(FRACS)),
                             servos=results, applied=applied, sim=mock is not None), a.results_dir)
    print("results -> %s%s" % (path, "  (config updated: %r)" % applied if applied else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
