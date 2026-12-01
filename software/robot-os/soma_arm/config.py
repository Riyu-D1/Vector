"""Robot configuration — SOMA v3 hybrid arm (carrier v1.3 hardware).

Real geometry from sim/STATUS-sim.md (home pose, all joints 0 = the
"L" folded pose, mm) with the D6 wrist2 redesign (wrist2/STATUS-wrist2.md):
  J1 (0,0,80.8) axis z | J2 (-20,0,143.5) y | J3 (-20,0,270.2) y
  J4 (96.4,0,216.2) y | J5 (127.0,0,223.8) z | J6 (149.4,0,199.2) x
  TCP home (233.8, 0, 199.2). Pitch joints: + angle = tip DOWN.
Anything marked UNVERIFIED could not be sourced yet and MUST be confirmed
before driving real hardware (see docs/STATUS-fw2.md).
"""

import math

# ---------------------------------------------------------------- geometry
# Rest-pose (q=0) translations between consecutive joint frames, metres.
# Frame chain (see kinematics.py):
#   T(0,0,BASE_Z) Rz(q1) T(D_J2) Ry(q2) T(U_J3) Ry(q3) T(F_J4) Ry(q4)
#   T(W_J5) Rz(q5) T(W_J6) Rx(q6) T(T_J6)
BASE_Z = 0.0808                     # J1 output plane height
D_J2 = (-0.020, 0.0, 0.0627)        # J1 -> J2  (J2 sits behind J1 axis)
U_J3 = (0.0, 0.0, 0.1267)           # J2 -> J3  (upper arm, vertical at 0)
F_J4 = (0.1164, 0.0, -0.0540)       # J3 -> J4  (forearm dogleg)
W_J5 = (0.0306, 0.0, 0.0076)        # J4 -> J5  (dorsal fin yaw, D6)
W_J6 = (0.0224, 0.0, -0.0246)       # J5 -> J6  (ventral keel roll, D6)
T_TCP = (0.0844, 0.0, 0.0)          # J6 -> TCP (on the J6 axis, D6)
# derived: J4 -> TCP vector at q=0 = (0.1374, 0, -0.017) m — the TCP line
# rides 17 mm below the J4 tool axis, so IK uses the 2D vector, not a scalar

L_UPPER = 0.1267                    # |U_J3|
L_FORE = (0.1164**2 + 0.0540**2) ** 0.5   # |F_J4| = 0.12833
F_REST_ANG = math.atan2(-0.0540, 0.1164)  # forearm rest droop = -24.90 deg
L_WRIST = (0.1374**2 + 0.0170**2) ** 0.5  # |W_J5+W_J6+T_TCP| at q=0 = 0.13845

# Pitch sign convention (sim): +q about +Y moves the tool tip DOWN.
# Pose.pitch = tool elevation (+up) = -(q2+q3+q4). Pose.roll = q6.

# ------------------------------------------------------------------ limits
# Mechanical joint limits (rad) — sim/STATUS-sim.md swept ranges.
JOINT_MIN = [
    math.radians(-150),     # J1 base yaw  -150..+180 (printed yaw hard
                          #  stop engages at -152.5 - keep 2.5 deg clear)
    math.radians(-120),     # J2 shoulder  -120..+70
    -math.pi,               # J3 elbow     -180..+30
    math.radians(-70),      # J4 wrist pitch ±70
    math.radians(-70),      # J5 wrist yaw   ±70
    -math.pi,               # J6 gripper twist ±180
]
JOINT_MAX = [
    math.radians(150),      # J1 max +150: the yaw stop is SYMMETRIC -
                          #  measured engagement beyond +-152.5 both
                          #  directions (fc_collision arm-fullfix), so
                          #  +180 would drive into the same printed stop
    math.radians(70),
    math.radians(30),
    math.radians(70),
    math.radians(70),
    math.pi,
]
GRIP_MIN = 0.0                        # jaw open (rad) — UNVERIFIED
GRIP_MAX = 1.4                        # jaw closed — calibrate on bench

# D9 conditional J6 sublimit (cradlefix/STATUS-cradlefix.md residual):
# with J5 < 0 the gripper servo cable-plug lump rolls up at |J6| > ~110 deg
# into the J5 vendor case rear-bottom edge — a vendor-pair collision that
# printed geometry cannot fix. Firmware-side sublimit; J6 keeps its full
# +-180 deg mechanical range whenever J5 >= 0.
J6_SUBLIM_J5_NEG = math.radians(110)

# Velocity limits (rad/s) — J2/J3 capped at the ESC's VEL_LIMIT_OUT
# (0.5 rad/s ~ 29 deg/s, slow/smooth for the printed cycloidal discs);
# the base node clamps jog velocity to the same bound.
JOINT_VEL_MAX = [1.5, 0.5, 0.5, 2.0, 2.5, 2.5]
JOINT_ACC_MAX = [4.0, 3.0, 3.0, 8.0, 8.0, 12.0]

# Rated joint torques (N·m) — REBUILD (REPORT_REBUILD.md sec. 6):
#   J1/J4 Feetech STS3250 rated 16 kg·cm = 1.569 N·m (stall 4.90) [S ds A/0]
#   J5/J6 Feetech STS3215-C018 rated 10 kg·cm = 0.981 N·m (stall 2.94) [S]
#   J2/J3 = the printed-cycloid output torque caps below (not a servo
#   rating): the planner may use the full cap, servos keep the 80 % derate.
RATED_TORQUE_NM = [1.569, 3.3, 2.2, 1.569, 0.981, 0.981]
TORQUE_DERATE = 0.80                  # planner refuses >80% of servo rated
JOINT_DERATE = [0.80, 1.0, 1.0, 0.80, 0.80, 0.80]   # per joint (J2/J3 = cap)
# REBUILD verified payload rating (REPORT_FIXES.md): the actuators, links,
# servos and fixed wrist/forearm parts carry the 0.5 kg close-in envelope at
# SF 2. The pose-dependent torque gate still refuses payloads that exceed the
# actuator/static torque budget (about 0.38 kg at full horizontal reach), so
# this constant is the structural rating, not an everywhere torque guarantee.
# Raise only with new FEA evidence.
PAYLOAD_LIMIT_KG = 0.5

# Locked-motor actuator backlash acceptance gate (bring-up, bringup/backlash.py):
# must equal rebuild/PRINT_LIST_REBUILD.md "Actuator build actions" step 3
# (tests/test_bringup.py checks the print list text).
BACKLASH_ACCEPT_DEG = 0.65      # cyclo6: flank 0.42 @0.05 mm + out-pin 0.24 (rebuild/cyclo6/verify_act6.txt)
BACKLASH_REJECT_DEG = 0.87      # cyclo6: flank 0.63 @0.08 mm + out-pin 0.24
BACKLASH_GATE_SOURCE = "rebuild/PRINT_LIST_REBUILD.md"

# ------------------------------------------------------------- CAN (J2-J3)
CAN_NODE_IDS = {1: 2, 2: 3}           # joint index -> CAN node id
CAN_BITRATE = 1_000_000

# REBUILD torque caps (REPORT_REBUILD.md sec. 4/6), UPGRADE cyclo6 modules (rebuild/cyclo6):
# joint index -> output torque the planner may command.  J2 3.3 N·m = the
# real worst static torque 3.05 N·m (0.38 kg at full horizontal reach, real
# mass model) + 8 % for the dynamic share seen in the MuJoCo routines; J3
# 2.2 = 1.95 N·m (0.5 kg close-in) + 13 %.  The ESC phase-current clamp
# below is sized at the [U] efficiency 0.7 so the arm can LIFT these loads;
# the motor-driven upper bound (eta -> 1, stall into an obstacle) is
# I_cap*Kt*40 = 4.71 / 3.14 N·m, a fault case: cyclo6 lobe SF 1.69-1.95 at
# <= 0.05 mm clearance (rebuild/cyclo6/motor_bound.txt).
TORQUE_CAP_NM = {1: 3.3, 2: 2.2}      # J2, J3 (0-based joint index)
GEAR_RATIO = 40.0                     # cycloidal 40:1
GEAR_EFF = 0.7                        # UNVERIFIED
MOTOR_POLE_PAIRS = 7                  # 4008 assumed 12N14P (UNVERIFIED)
KT_MOTOR = 60.0 / (2.0 * math.pi * 330.0)   # ~0.0289 N·m/A, Tarot 4008
                                          # 330KV estimate (UNVERIFIED)
# Driver phase-current caps (A), CAN order [J2, J3]:
#   I_cap = T_cap / (KT_MOTOR * GEAR_RATIO * GEAR_EFF)
#   J2 3.3 N·m -> 4.08 A, J3 2.2 N·m -> 2.72 A
CURRENT_LIMIT_A = [TORQUE_CAP_NM[1] / (KT_MOTOR * GEAR_RATIO * GEAR_EFF),
                   TORQUE_CAP_NM[2] / (KT_MOTOR * GEAR_RATIO * GEAR_EFF)]

# ------------------------------------------------------ Feetech (bus A)
# channel index -> servo id: J1 STS3250, J4 STS3250, J5/J6 STS3215, GRIP STS3215
SERVO_IDS = {0: 1, 3: 4, 4: 5, 5: 6, 6: 7}
# REBUILD: Feetech torque-limit register 48 (0..1000 = 0..100 % of stall),
# written by the base node at boot and on every ARM (mirror of
# firmware/base-node/src/config.h FT_TORQUE_LIMIT).  Each is >= 1.3x the
# joint's worst static torque in the payload envelope and keeps a stalled
# servo from loading the printed wrist far past its FEA load case.
#   J1 40 % of 4.90 = 1.96 N·m (no gravity load; inertia + friction)
#   J4 22 % of 4.90 = 1.08 N·m (worst static 0.85 @ 0.5 kg close-in)
#   J5 26 % of 2.94 = 0.76 N·m (worst static 0.58)
#   J6 20 % of 2.94 = 0.59 N·m (worst static 0.01)
#   GRIP 15 % of 2.94 = 0.44 N·m -> ~27 N per finger (m1 16T pinion r 8 mm)
SERVO_TORQUE_LIMIT = {0: 400, 3: 220, 4: 260, 5: 200, 6: 150}
SERVO_BAUD = 1_000_000                # factory default; UNVERIFIED on
                                      # this wiring — confirm on bench
SERVO_COUNTS_PER_RAD = 4096.0 / (2.0 * math.pi)
SERVO_CENTER = 2048

# --------------------------------------------------------------- host link
LINK_BAUD = 115200
LINK_TIMEOUT_S = 0.5
HEARTBEAT_PERIOD_S = 0.1
STREAM_DT_S = 0.02

JOINT_NAMES = ["J1", "J2", "J3", "J4", "J5", "J6"]
N_CHAN = 7                            # J1..J6 + GRIP on the wire
