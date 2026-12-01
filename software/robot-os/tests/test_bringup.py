"""Bring-up tools against simulated hardware (bringup.mock_hw: real host-link
frames, mock CAN ESCs behind can_proto, mock STS servos behind feetech).
Each test checks that a tool recovers the mock's KNOWN truth from the wire
data, writes its results file, and only edits the config mirror after an
explicit confirmation (on temp copies of config.h / config.py)."""
import json
import math
import os
import re
import shutil

import pytest

from bringup import backlash, common, efficiency, j1_friction, servo_load
from bringup.common import BringupError, Mirror
from bringup.mock_hw import MockBench
from soma_arm import config

REPO = common.REPO


@pytest.fixture
def mirror(tmp_path):
    py, h = tmp_path / "config.py", tmp_path / "config.h"
    shutil.copy(common.CONFIG_PY, py)
    shutil.copy(common.CONFIG_H, h)
    return Mirror(str(py), str(h))


def _runs(d):
    (f,) = [p for p in os.listdir(d) if p.endswith(".json")]
    return json.load(open(os.path.join(d, f)))["runs"]


# ----------------------------------------------------------- common
def test_real_config_mirror_agrees():
    r = Mirror().check()
    assert r["j2_cap_h"] == pytest.approx(config.TORQUE_CAP_NM[1])
    assert r["gear_eff_h"] == pytest.approx(config.GEAR_EFF)


def test_backlash_gate_matches_print_list():
    txt = open(os.path.join(REPO, config.BACKLASH_GATE_SOURCE)).read()
    acc = float(re.search(r"accept total ≤ ([0-9.]+)°", txt).group(1))
    rej = float(re.search(r"reject\s*>\s*([0-9.]+)°", txt).group(1))
    assert (acc, rej) == (config.BACKLASH_ACCEPT_DEG, config.BACKLASH_REJECT_DEG)


def test_write_result_appends(tmp_path):
    common.write_result({"test": "a"}, str(tmp_path), date="2027-01-01")
    common.write_result({"test": "b", "x": 1}, str(tmp_path), date="2027-01-01")
    runs = _runs(str(tmp_path))
    assert [r["test"] for r in runs] == ["a", "b"]
    assert common.latest_result("b", str(tmp_path))["x"] == 1


def test_decode_load_sign_bit():
    assert common.decode_load(300) == 300
    assert common.decode_load(300 | 0x400) == -300


def test_tools_refuse_unarmed_joints(tmp_path):
    mb = MockBench()
    mb.node.armed = False
    mb.setup_backlash("J2", "locked-motor", "dial")
    with pytest.raises(BringupError, match="not armed"):
        backlash.main(["--results-dir", str(tmp_path)], input_fn=mb.operator, io=mb.io)


# ---------------------------------------------------------- backlash
def test_branch_intercepts_synthetic():
    half, k = math.radians(0.4), 50.0
    pts = [(t, math.copysign(half + abs(t) / k, t)) for t in (-1, -0.75, -0.5, 0.5, 0.75, 1)]
    f = backlash.branch_intercepts(pts, 0.4)
    assert math.degrees(f["theta_pos"] - f["theta_neg"]) == pytest.approx(0.8, abs=1e-9)
    assert f["k_pos"] == pytest.approx(k)


@pytest.mark.parametrize("truth,verdict,code", [(0.60, "PASS", 0), (0.80, "MARGINAL", 2), (1.10, "FAIL", 1)])
def test_backlash_locked_motor(tmp_path, truth, verdict, code):
    mb = MockBench()
    mb.node.esc[2].half = math.radians(truth) / 2
    mb.setup_backlash("J2", "locked-motor", "dial")
    rc = backlash.main(["--results-dir", str(tmp_path)], input_fn=mb.operator, io=mb.io)
    (r,) = _runs(str(tmp_path))
    assert r["test"] == "backlash" and r["method"] == "locked-motor"
    assert r["backlash_deg"] == pytest.approx(truth, abs=0.02)
    assert (r["verdict"], rc) == (verdict, code)
    assert r["stiffness_nm_rad"]["pos"] == pytest.approx(60.0, rel=0.05)
    # the motor-side lock compliance is measured and NOT counted as backlash
    assert r["lock_motion_deg"] > 0.5


def test_backlash_inclinometer_j3(tmp_path):
    mb = MockBench()
    mb.setup_backlash("J3", "locked-motor", "incl")
    backlash.main(["--joint", "J3", "--sensor", "incl", "--results-dir", str(tmp_path)], input_fn=mb.operator, io=mb.io)
    assert _runs(str(tmp_path))[0]["backlash_deg"] == pytest.approx(0.55, abs=0.02)


def test_backlash_locked_output_and_current_restore(tmp_path):
    mb = MockBench()
    mb.node.esc[2].half = math.radians(0.75) / 2
    mb.setup_backlash("J2", "locked-output", "dial")
    rc = backlash.main(["--method", "locked-output", "--results-dir", str(tmp_path)], input_fn=mb.operator, io=mb.io)
    r = _runs(str(tmp_path))[0]
    assert r["backlash_deg"] == pytest.approx(0.75, abs=0.03) and rc == 2
    # the test current clamp is lowered during the sweep and restored after
    assert mb.node.esc[2].i_lim == pytest.approx(config.CURRENT_LIMIT_A[0])


# -------------------------------------------------------- efficiency
def test_efficiency_nominal_no_change(tmp_path, mirror):
    mb = MockBench()
    mb.setup_efficiency(0.5, 0.20)
    before = open(mirror.h_path).read()
    efficiency.main(["--results-dir", str(tmp_path)], input_fn=mb.operator, io=mb.io, mirror=mirror)
    r = _runs(str(tmp_path))[0]
    e = mb.node.esc[2]
    T = 0.5 * common.G * 0.20
    assert r["result"]["eta_fwd"] == pytest.approx(T / ((T + e.fric) / e.eta_f), rel=0.02)
    assert r["result"]["eta_back"] == pytest.approx((T - e.fric) / T * e.eta_b, rel=0.03)
    assert r["recommendation"]["change"] is False and r["applied"] is None
    assert open(mirror.h_path).read() == before


def test_efficiency_high_eta_recommends_cap(tmp_path, mirror):
    mb = MockBench()
    mb.node.esc[2].eta_f, mb.node.esc[2].fric = 0.85, 0.0
    mb.setup_efficiency(0.5, 0.20)
    efficiency.main(["--results-dir", str(tmp_path)], input_fn=mb.operator, io=mb.io, mirror=mirror)   # operator says no
    r = _runs(str(tmp_path))[0]
    rec = r["recommendation"]
    assert r["result"]["eta_fwd"] == pytest.approx(0.85, abs=0.01)
    assert rec["change"] and rec["new_cap_nm"] == pytest.approx(math.floor(3.3 * 0.7 / r["result"]["eta_fwd"] * 100) / 100)
    assert rec["new_motor_bound_nm"] <= 4.71
    assert rec["new_delivered_at_clamp_nm"] == pytest.approx(3.3, abs=0.02)
    assert mirror.check()["j2_cap_h"] == pytest.approx(3.3)              # unchanged without confirmation
    mb2 = MockBench()
    mb2.node.esc[2].eta_f, mb2.node.esc[2].fric = 0.85, 0.0
    mb2.setup_efficiency(0.5, 0.20)
    mb2.confirm = "y"
    efficiency.main(["--results-dir", str(tmp_path)], input_fn=mb2.operator, io=mb2.io, mirror=mirror)
    m = mirror.check()
    assert m["j2_cap_h"] == pytest.approx(rec["new_cap_nm"]) and m["j2_cap_py"] == pytest.approx(rec["new_cap_nm"])


def test_recommend_rule():
    rec = efficiency.recommend(0.80, cap=3.3, eff=0.7)
    assert rec["change"] and rec["new_cap_nm"] == 2.88
    assert rec["new_i_cap_a"] * config.KT_MOTOR * 40 <= 4.71
    assert efficiency.recommend(0.74)["change"] is False


# -------------------------------------------------------- servo load
def test_servo_load_recovers_gain_errors(tmp_path, mirror):
    mb = MockBench()
    mb.node.servo[4].limit_gain = 0.80        # register gives 80 % of the assumed torque
    mb.node.servo[4].load_gain = 1.25         # Present_Load reads 25 % high
    mb.setup_servo_load([4, 5], 0.05)
    mb.confirm = "y"
    servo_load.main(["--ids", "4,5", "--results-dir", str(tmp_path)], input_fn=mb.operator, io=mb.io, mirror=mirror)
    r = _runs(str(tmp_path))[0]
    s4, s5 = r["servos"]
    assert s4["ratio_meas_assumed"] == pytest.approx(0.80, abs=0.02)
    assert s4["load_nm_per_unit"] == pytest.approx(4.90 / 1000 / 1.25, rel=0.03)
    assert s4["reg_fit"]["r2"] > 0.999
    assert s4["register_for_design"] == pytest.approx(220 / 0.80, abs=3)
    assert s5["ratio_meas_assumed"] == pytest.approx(1.0, abs=0.02)
    assert r["applied"] == {"J4": s4["register_for_design"]}
    m = mirror.check()
    assert m["ft_limit_h"][1] == s4["register_for_design"] and m["ft_limit_py"][3] == s4["register_for_design"]
    assert m["ft_limit_h"][2] == 260                                       # J5 untouched
    # the configured register is re-written to the servo after the test
    assert mb.node.servo[4].regs[48] == 220


# ------------------------------------------------------- J1 friction
def test_j1_friction_floor_25pct(tmp_path, mirror):
    mb = MockBench()
    mb.setup_j1()
    j1_friction.main(["--results-dir", str(tmp_path)], input_fn=mb.operator, io=mb.io, mirror=mirror)
    r = _runs(str(tmp_path))[0]
    s = mb.node.servo[1]
    assert r["result"]["cruise_cps"] == pytest.approx(600, rel=0.02)
    assert r["result"]["friction_nm"] == pytest.approx(s.fric, rel=0.05)
    assert r["result"]["peak_nm"] == pytest.approx(s.fric + s.J * s.acc * 2 * math.pi / 4096, rel=0.08)
    assert r["result"]["register"] == 250 and r["applied"] is None      # 1.5 x peak < 25 %; not confirmed
    assert mirror.check()["ft_limit_h"][0] == 400


def test_j1_friction_high_uses_calibration_and_updates(tmp_path, mirror):
    mb = MockBench()
    mb.node.servo[1].fric = 1.20
    mb.node.servo[1].load_gain = 0.9
    mb.setup_servo_load([1], 0.05)
    servo_load.main(["--ids", "1", "--results-dir", str(tmp_path)], input_fn=mb.operator, io=mb.io, mirror=mirror)
    mb.setup_j1()
    mb.confirm = "y"
    j1_friction.main(["--results-dir", str(tmp_path)], input_fn=mb.operator, io=mb.io, mirror=mirror)
    r = _runs(str(tmp_path))[-1]
    assert r["inputs"]["calibrated"] is True
    peak = r["result"]["peak_nm"]
    assert peak == pytest.approx(1.20 + 0.020 * 6000 * 2 * math.pi / 4096, rel=0.08)   # load-gain error calibrated out
    assert r["result"]["register"] == math.ceil(1.5 * peak / 4.90 * 1000 - 1e-6) or abs(r["result"]["register"] - 1.5 * peak / 4.90 * 1000) < 3
    m = mirror.check()
    assert m["ft_limit_h"][0] == r["result"]["register"] == m["ft_limit_py"][0]


def test_j1_friction_refuses_folded_arm_and_limit(tmp_path):
    mb = MockBench()
    with pytest.raises(BringupError, match="not extended"):
        j1_friction.main(["--results-dir", str(tmp_path)], input_fn=mb.operator, io=mb.io)
    mb.setup_j1()
    mb.node.servo[1].pos = mb.node.servo[1].goal = 2048 + 120 / 360 * 4096       # J1 at +120 deg
    with pytest.raises(BringupError, match="150"):
        j1_friction.main(["--results-dir", str(tmp_path)], input_fn=mb.operator, io=mb.io)


def test_mock_uses_can_and_feetech_codecs(tmp_path):
    mb = MockBench()
    io = mb.io
    mb.node.esc[2].iq = 1.234
    assert io.read_iq(2) == pytest.approx(1.234, abs=1e-6)          # SDO upload over the mock CAN bus
    io.servo_write_u16(5, 48, 321)                                   # feetech WRITE packet
    assert io.servo_read_u16(5, 48) == 321                           # feetech READ packet
    assert any(cid >> 7 == 0xC for cid, _ in mb.node.can_log)        # RSDO frames were sent
