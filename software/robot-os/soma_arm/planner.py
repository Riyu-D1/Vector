"""Joint-space trajectory planner.

Synchronized minimum-jerk (quintic) profiles: zero endpoint velocity and
acceleration, joint limits enforced, per-joint velocity/acceleration caps
from config. Produces a list of (t, q[6]) setpoints at dt spacing for the
base node to stream.
"""

import math

from . import config
from . import gravity
from .kinematics import ArmKinematics


def _minjerk(s):
    """Min-jerk blend 0..1 for normalized time s in [0,1]."""
    s = max(0.0, min(1.0, s))
    return s * s * s * (10.0 + s * (-15.0 + 6.0 * s))


class PlanError(ValueError):
    pass


class TrajectoryPlanner:
    def __init__(self, vel_max=None, acc_max=None, joint_min=None,
                 joint_max=None):
        self.vmax = list(vel_max or config.JOINT_VEL_MAX)
        self.amax = list(acc_max or config.JOINT_ACC_MAX)
        self.jmin = list(joint_min if joint_min is not None
                         else config.JOINT_MIN)
        self.jmax = list(joint_max if joint_max is not None
                         else config.JOINT_MAX)

    def check_in_limits(self, q):
        for i in range(6):
            if not (self.jmin[i] - 1e-9 <= q[i] <= self.jmax[i] + 1e-9):
                raise PlanError(
                    f"joint {i+1} target {q[i]:.4f} outside limits "
                    f"[{self.jmin[i]:.3f}, {self.jmax[i]:.3f}]")
        # [FIX5] desk-obstacle guard (REPORT_REBUILD issue #5): the wrist
        # points J4/J5/J6/TCP must stay off the table plane (z >= 0.020 m -
        # J2 > +60 deg otherwise dips the wrist into the base plate / desk)
        # and out of the carrier-tray volume (x +-0.080, y 0.095..0.300,
        # z 0..0.045 m - the tray bolted to the base plate +y strip).
        pts = ArmKinematics().joint_positions(q)
        names = {3: "J4", 4: "J5", 5: "J6", 6: "TCP"}
        for i in (3, 4, 5, 6):
            x, y, z = (float(v) for v in pts[i])
            if z < 0.020:
                raise PlanError(
                    f"{names[i]} at z {z:.3f} m is below the desk plane "
                    f"guard 0.020 m — refuse move")
            if -0.080 <= x <= 0.080 and 0.095 <= y <= 0.300 \
                    and 0.0 <= z <= 0.045:
                raise PlanError(
                    f"{names[i]} at ({x:.3f}, {y:.3f}, {z:.3f}) m is "
                    f"inside the carrier-tray volume — refuse move")

    def move_time(self, q0, q1, speed_scale=1.0):
        """Min duration for a synchronized min-jerk move.

        Min-jerk peaks: v_peak = 1.875*D/T, a_peak = 5.774*D/T^2.
        """
        if not 0.05 <= speed_scale <= 1.0:
            raise PlanError("speed_scale must be in [0.05, 1.0]")
        t = 0.0
        for i in range(6):
            d = abs(q1[i] - q0[i])
            if d < 1e-12:
                continue
            tv = 1.875 * d / (self.vmax[i] * speed_scale)
            ta = math.sqrt(5.774 * d / (self.amax[i] * speed_scale))
            t = max(t, tv, ta)
        return max(t, 0.05)  # never a zero-length move

    def check_torque(self, q, payload_kg=0.0):
        """Raise PlanError if any joint's static gravity torque at q
        exceeds 80% of rated under payload_kg, or the J2/J3 printed-disc
        torque caps (config.TORQUE_CAP_NM — the firmware enforces the
        same bound, so a waypoint above it cannot physically hold).
        Returns worst ratio."""
        tau = gravity.gravity_torques(q, payload_kg)
        for i, cap in config.TORQUE_CAP_NM.items():
            if abs(tau[i]) > cap:
                raise PlanError(
                    f"joint {i+1} gravity torque {abs(tau[i]):.2f} N·m "
                    f"exceeds the {cap:.2f} N·m disc cap "
                    f"(payload {payload_kg:.2f} kg) — refuse move")
        ok, wi, ratio = gravity.torque_ok(q, payload_kg)
        if not ok:
            raise PlanError(
                f"joint {wi+1} gravity torque exceeds "
                f"{config.TORQUE_DERATE:.0%} of rated "
                f"(worst {ratio:.2f}x) with {payload_kg:.2f} kg payload "
                f"— refuse move or reduce payload")
        return ratio

    def check_payload(self, payload_kg, allow_unverified=False):
        """Refuse payloads above the verified rating (config.PAYLOAD_LIMIT_KG)
        unless the caller explicitly opts in (bench/sim studies only)."""
        if payload_kg > config.PAYLOAD_LIMIT_KG + 1e-9 and not allow_unverified:
            raise PlanError(
                f"payload {payload_kg:.2f} kg exceeds the verified rating "
                f"{config.PAYLOAD_LIMIT_KG:.2f} kg (wrist w_link5 not proven "
                f"at SF 2 above it) — refuse move")

    def plan(self, q0, q1, speed_scale=1.0, dt=config.STREAM_DT_S,
             payload_kg=0.0, allow_unverified=False):
        """-> (T, [(t, q[6]), ...]) synchronized quintic move.

        Includes the endpoint at t=T exactly. Both q0 and q1 must be
        inside joint limits. If payload_kg > 0 every waypoint is also
        checked against the 80%-of-rated gravity-torque derate; the
        whole move is refused if any sample violates.
        """
        self.check_in_limits(q0)
        self.check_in_limits(q1)
        self.check_payload(payload_kg, allow_unverified)
        T = self.move_time(q0, q1, speed_scale)
        n = max(2, int(math.ceil(T / dt)) + 1)
        pts = []
        for k in range(n):
            t = min(T, k * dt)
            s = _minjerk(t / T)
            pts.append((t, [q0[i] + (q1[i] - q0[i]) * s for i in range(6)]))
        pts[-1] = (T, list(q1))
        for (_, q) in pts:
            self.check_torque(q, payload_kg)
        return T, pts

    def plan_via(self, q0, waypoints, speed_scale=1.0,
                 dt=config.STREAM_DT_S, payload_kg=0.0, allow_unverified=False):
        """Multi-segment move through a list of joint targets."""
        traj = []
        t_off = 0.0
        q = list(q0)
        for qn in waypoints:
            T, pts = self.plan(q, qn, speed_scale, dt, payload_kg,
                               allow_unverified)
            for (t, p) in pts:
                traj.append((t + t_off, p))
            t_off += T
            q = list(qn)
        return t_off, traj
