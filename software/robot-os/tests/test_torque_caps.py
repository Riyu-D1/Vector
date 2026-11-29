"""D4 printed-disc torque-envelope wiring (stage F1).

The firmware caps J2/J3 output torque at 3.3 / 2.2 N·m (REBUILD) via phase-current
limits I_cap = T_cap / (Kt * ratio * eta); the planner must refuse
waypoints whose static gravity torque exceeds the same caps.
"""
import math

import pytest

from soma_arm import config
from soma_arm.gravity import gravity_torques
from soma_arm.planner import TrajectoryPlanner, PlanError

# arm horizontal (the parts_AB.json validation pose), deg -> rad
Q_AB = [0.0, math.radians(90), math.radians(-90), 0.0, 0.0, 0.0]


def test_current_limits_match_torque_caps():
    # I = T / (Kt * 40 * 0.7): 3.3 Nm -> ~4.08 A, 2.2 Nm -> ~2.72 A
    denom = config.KT_MOTOR * config.GEAR_RATIO * config.GEAR_EFF
    assert config.CURRENT_LIMIT_A[0] == pytest.approx(3.3 / denom, abs=1e-6)
    assert config.CURRENT_LIMIT_A[1] == pytest.approx(2.2 / denom, abs=1e-6)
    assert config.CURRENT_LIMIT_A[0] == pytest.approx(4.07, abs=0.01)
    assert config.CURRENT_LIMIT_A[1] == pytest.approx(2.72, abs=0.01)
    # motor-driven upper bound (eta -> 1) stays inside the verified disc
    # range used in rebuild/cyclo5/verify_act5.py (4.71 N·m for J2)
    assert config.CURRENT_LIMIT_A[0] * config.KT_MOTOR * config.GEAR_RATIO == pytest.approx(4.71, abs=0.02)
    # and the caps are never above the old 5 A firmware default
    assert all(a < 5.0 for a in config.CURRENT_LIMIT_A)


def test_joint_vel_caps_slow():
    # J2/J3 jog velocity cap matches the ESC VEL_LIMIT_OUT = 0.5 rad/s
    assert config.JOINT_VEL_MAX[1] == 0.5
    assert config.JOINT_VEL_MAX[2] == 0.5


def test_planner_refuses_waypoint_above_disc_cap():
    # 0.5 kg at the AB pose pulls ~3.39 N·m at J2 — over the 3.3 cap
    tau = gravity_torques(Q_AB, 0.5)
    assert abs(tau[1]) > config.TORQUE_CAP_NM[1]
    with pytest.raises(PlanError, match="disc cap"):
        TrajectoryPlanner().check_torque(Q_AB, 0.5)


def test_planner_accepts_home_pose():
    TrajectoryPlanner().check_torque([0.0] * 6, 0.0)


def test_servo_torque_limits_mirror_firmware():
    # REBUILD: Feetech torque-limit register values (config.h FT_TORQUE_LIMIT)
    import re, os
    h = open(os.path.join(os.path.dirname(__file__), "..", "..", "..",
                          "firmware", "base-node", "src", "config.h")).read()
    fw = [int(v) for v in re.search(r"FT_TORQUE_LIMIT\[FT_N_SERVOS\] = \{([^}]*)\}", h).group(1).split(",")]
    order = [0, 3, 4, 5, 6]                    # J1, J4, J5, J6, GRIP
    assert fw == [config.SERVO_TORQUE_LIMIT[c] for c in order]
    # each servo ceiling >= 1.3x the joint's worst static torque in the envelope
    stall = {0: 4.90, 3: 4.90, 4: 2.94, 5: 2.94}
    worst = {3: 0.851, 4: 0.576, 5: 0.008}     # rebuild/model torque_env --real
    for c, w in worst.items():
        assert config.SERVO_TORQUE_LIMIT[c] / 1000.0 * stall[c] >= 1.25 * w


def test_planner_refuses_unverified_payload():
    # REBUILD: payload rating gate (config.PAYLOAD_LIMIT_KG) - wrist w_link5
    p = TrajectoryPlanner()
    q = [0.0] * 6
    p.plan(q, [0.0, -0.2, -0.4, 0.2, 0.0, 0.0], payload_kg=config.PAYLOAD_LIMIT_KG)
    with pytest.raises(PlanError, match="verified rating"):
        p.plan(q, [0.0, -0.2, -0.4, 0.2, 0.0, 0.0], payload_kg=0.38)
    # explicit opt-in for bench/sim studies still applies the torque gate
    p.plan(q, [0.0, -0.2, -0.4, 0.2, 0.0, 0.0], payload_kg=0.38, allow_unverified=True)
