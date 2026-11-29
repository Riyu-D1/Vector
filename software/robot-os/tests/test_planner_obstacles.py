"""[FIX5] planner desk-obstacle guard (REPORT_REBUILD.md issue #5).

The carrier tray (x ±0.080, y 0.095..0.300, z 0..0.045 m) and the table
plane itself are obstacles the planner could not see: J2 > +60 deg dips
the wrist into the base plate / desk (audit A11: 1.8 cm3 overlap at
J2 +60..+70).  check_in_limits now raises PlanError when any of J4/J5/J6/
TCP goes below z 0.020 or inside the tray box.
"""
import math

import pytest

from soma_arm.planner import TrajectoryPlanner, PlanError


def test_j2_68_dips_wrist_below_desk():
    # J2 = +68 deg, J3 = 0: J6 axis lands at z ~7 mm (< 0.020 guard) and the
    # TCP goes negative — inside the base plate / desk.
    q = [0.0, math.radians(68), 0.0, 0.0, 0.0, 0.0]
    with pytest.raises(PlanError, match="desk plane"):
        TrajectoryPlanner().check_in_limits(q)


def test_pose_over_the_tray_refused():
    # q = (-90, -120, -100, 35, 0, 0) deg puts the J5 axis at
    # (0.000, 0.283, 0.036) m — inside the carrier-tray box with z in the
    # 0.020..0.045 band, so it is the tray guard (not the floor guard).
    q = [math.radians(v) for v in (-90, -120, -100, 35, 0, 0)]
    with pytest.raises(PlanError, match="carrier-tray"):
        TrajectoryPlanner().check_in_limits(q)


def test_home_and_fold_poses_stay_legal():
    for qd in ([0, 0, 0, 0, 0, 0], [0, -90, -114, 14, 0, 0],
               [0, 60, -83, 23, 0, 0]):
        q = [math.radians(v) for v in qd]
        TrajectoryPlanner().check_in_limits(q)  # must not raise
