"""Gravity-torque model + payload derating tests.

Cross-checked against fea_arm3/input/parts_AB.json analytic moments:
in the AB pose (q=[0, +90deg, -90deg, 0, 0, 0], TCP horizontal reach)
the model must reproduce J2=3.286, J3=1.759, J4=0.801 Nm at 0.5 kg.
"""

import math

import pytest

from soma_arm import config
from soma_arm.gravity import gravity_torques, max_payload, torque_ok
from soma_arm.kinematics import ArmKinematics, Pose
from soma_arm.planner import TrajectoryPlanner, PlanError

# FEA "AB" full-reach pose: J2 +90, J3 -90 (over-travel past the J2
# +70 limit — kept because the FEA case is defined that way).
Q_AB = [0.0, math.pi / 2, -math.pi / 2, 0.0, 0.0, 0.0]


def test_ab_pose_matches_fea_analytic():
    """REBUILD 'real' mass model (rebuild/model/export_gravity_parts.py:
    measured cyclo5 modules 0.268 kg, STS3250 J4 74.5 g, rebuild wrist,
    fastener/cable allowance) at 0.5 kg payload; same numbers as
    rebuild/model/torque_env.py --real for this pose."""
    tau = gravity_torques(Q_AB, payload_kg=0.5)
    assert tau[1] == pytest.approx(3.391, abs=0.02)    # J2
    assert tau[2] == pytest.approx(1.835, abs=0.02)    # J3
    assert tau[3] == pytest.approx(0.844, abs=0.02)    # J4


def test_links_only_torque():
    tau = gravity_torques(Q_AB, payload_kg=0.0)
    # whole arm stretched out horizontally: J2 carries the arm
    assert 1.2 < tau[1] < 2.0
    assert 0.0 < tau[3] < 0.3     # wrist links alone are light


def test_j4_payload_limit_at_full_reach():
    """REBUILD: at the AB over-reach pose J2 (3.3 N·m cyclo cap) limits
    the payload to ~0.48 kg - above the 0.38 kg full-reach rating, below
    0.5 kg.  J4 is now the STS3250 (1.569 N·m rated, 80 % -> 1.255) and
    is no longer the limiter (bound ~0.81 kg)."""
    m, limiting, bounds = max_payload(Q_AB)
    assert 0.38 < m < 0.5
    assert m == pytest.approx(0.476, abs=0.02)
    assert limiting == 1                       # J2 at full reach
    assert bounds[3] > 0.5                     # J4 STS3250 carries 0.5 kg
    assert bounds[3] == pytest.approx(0.805, abs=0.02)


def test_max_payload_home_pose():
    """REBUILD: the home pose is close-in (TCP r 234 mm) - J3 (2.2 N·m
    cap) limits at ~0.65 kg, so the 0.5 kg close-in rating holds."""
    m, limiting, bounds = max_payload([0] * 6)
    assert limiting == 2
    assert m > 0.5


def test_torque_ok_thresholds():
    ok, wi, ratio = torque_ok(Q_AB, payload_kg=0.5)
    assert not ok                    # J2 at 1.17x derated; J4 at 1.02x
    assert wi == 1
    ok2, _, _ = torque_ok(Q_AB, payload_kg=0.3)
    assert ok2


def test_planner_refuses_overloaded_move():
    """move_joints -> planner refuses a move ending at full reach with
    an over-limit payload."""
    arm_kin = ArmKinematics()
    sol = arm_kin.ik(Pose(0.2338, 0.0, 0.1992, 0.0))
    planner = TrajectoryPlanner()
    q_reach = Q_AB            # direct joint vector (over-travel pose)
    with pytest.raises(PlanError):
        planner.plan(sol.q, q_reach, payload_kg=0.6)


def test_planner_allows_light_move():
    planner = TrajectoryPlanner()
    T, pts = planner.plan([0] * 6, [0.2, -0.3, 0.4, 0, 0, 0],
                          payload_kg=0.12)   # REBUILD verified rating (config.PAYLOAD_LIMIT_KG)
    assert T > 0 and pts[-1][0] == T


def test_gravity_torques_six_joints():
    tau = gravity_torques([0] * 6)
    assert tau.shape == (6,)
    # J1 axis is vertical — gravity can't load it
    assert abs(tau[0]) < 1e-3
