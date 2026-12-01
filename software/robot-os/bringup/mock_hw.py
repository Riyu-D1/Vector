"""Simulated bench hardware for the bring-up tools and their tests.

MockBaseNode speaks the real host-link frames (soma_arm.link) and talks
to its devices through the real codecs: CAN ESCs get can_proto SDO/PDO
frames, STS servos get feetech packets.  Each device has a small
quasi-static physics model with KNOWN truth values so the tools can be
checked end-to-end (they must recover the truth from the wire data):

  MockESC   J2/J3: gearbox lost motion + stiffness, Coulomb friction,
            forward/back efficiency, position-hold controller, current
            clamp, optional output clamp or gravity lever.
  MockServo STS3250/STS3215: goal tracking at the goal speed with an
            acceleration ramp, inertia + friction load, torque-limit
            register (non-ideal gain), Present_Load with a gain error,
            optional spring-scale stop.
"""

import math
import random
import struct

from soma_arm import can_proto as cp, config, feetech as ft, link
from soma_arm.can_proto import SDO
from soma_arm.feetech import Inst, Reg
from soma_arm.sim import SimBaseNode

from .common import BenchIO, G
from soma_arm.arm import Arm

KT = config.KT_MOTOR
RATIO = config.GEAR_RATIO


def _dz(x, half):
    """Dead zone: 0 inside +-half."""
    return x - half if x > half else (x + half if x < -half else 0.0)


class MockESC:
    """B-G431B-ESC1 + 4008 + printed 40:1 cycloid (output units)."""

    def __init__(self, node, backlash_deg=0.60, k_nm_rad=60.0, eta_fwd=0.72, eta_back=0.60,
                 fric_nm=0.04, kp=40.0, noise_a=0.005, seed=1):
        self.node = node
        self.half = math.radians(backlash_deg) / 2.0
        self.k, self.eta_f, self.eta_b, self.fric, self.kp = k_nm_rad, eta_fwd, eta_back, fric_nm, kp
        self.noise_a = noise_a
        self.i_lim = 5.0
        self.th_m = 0.0          # motor-side angle, output rad (the ESC encoder)
        self.th_out = 0.0        # true output angle
        self.cmd = 0.0
        self.tau_ff = 0.0
        self.iq = 0.0
        self.vel = 0.0
        self.enabled = False
        self.clamp_out = None    # output clamped at this angle (locked-output backlash)
        self.lever = None        # (m_kg, r_m, th_h): gravity lever on the output
        self.ext_tau = 0.0       # operator torque on the output (locked-motor backlash)
        self.rng = random.Random(seed)

    # ------------------------------------------------------------ CAN
    def can_rx(self, can_id, data):
        fc, node = cp.id_fc(can_id), cp.id_node(can_id)
        if fc == cp.FC.NMT:
            cmd, tgt = cp.dec_nmt(data)
            if tgt in (0, self.node):
                self.enabled = cmd == cp.NMT.ENABLE
            return []
        if node != self.node:
            return []
        if fc == cp.FC.RPDO2:
            self.cmd = cp.dec_pdo2(data)[0]
        elif fc == cp.FC.RPDO3:
            self.tau_ff = cp.dec_pdo3(data)
        elif fc == cp.FC.RSDO:
            addr = struct.unpack("<H", bytes(data[1:3]))[0]
            if data[0] == cp.SDO_CMD_DOWNLOAD and addr == SDO.CURRENT_LIMIT_A:
                self.i_lim = struct.unpack("<f", bytes(data[4:8]))[0]
                return []
            val = {SDO.IQ_MEAS_A: self.iq, SDO.VELOCITY_RADS: self.vel, SDO.TEMPERATURE_C: 31.0,
                   SDO.BUS_VOLTAGE_V: 12.0}.get(addr, 0.0)
            return [(cp.can_id(cp.FC.TSDO, self.node), struct.pack("<f", float(val)))]
        return []

    # --------------------------------------------------------- physics
    def _ctrl_iq(self, th_m):
        u = self.kp * (self.cmd - th_m) + self.tau_ff          # output-equivalent N.m
        return max(-self.i_lim, min(self.i_lim, u / (KT * RATIO)))

    def step(self, dt):
        if not self.enabled:
            self.iq = 0.0
            return
        noise = self.rng.gauss(0.0, self.noise_a) if self.noise_a else 0.0
        if self.clamp_out is not None:
            # output clamped: motor turns freely inside the lost motion, then
            # stalls on the mesh stiffness; solve kp(cmd-th) = tau_g/eta + fric*sgn
            self.th_out = self.clamp_out

            def resid(th):
                tg = self.k * _dz(th - self.th_out, self.half)
                drive = self._ctrl_iq(th) * KT * RATIO
                return drive - (tg / self.eta_f if tg * (self.cmd - th) >= 0 else tg * self.eta_b) - \
                    math.copysign(self.fric, self.cmd - th) * (abs(self.cmd - th) > 1e-9)
            lo, hi = min(self.cmd, self.th_m) - 0.2, max(self.cmd, self.th_m) + 0.2
            for _ in range(80):
                mid = 0.5 * (lo + hi)
                if resid(mid) > 0:
                    lo = mid
                else:
                    hi = mid
            new = 0.5 * (lo + hi)
            self.vel = (new - self.th_m) / dt
            self.th_m = new
            self.iq = self._ctrl_iq(self.th_m) + noise
            return
        if self.lever is not None:
            # gravity lever: the output follows the (rate-limited) command;
            # motor current from the power-flow direction
            m, r, th_h = self.lever
            vmax = config.JOINT_VEL_MAX[1]
            d = max(-vmax * dt, min(vmax * dt, self.cmd - self.th_m))
            self.vel = 0.7 * self.vel + 0.3 * d / dt          # ESC velocity estimate (filtered)
            self.th_m += d
            tl = m * G * r * math.cos(self.th_m - th_h)        # load torque, + = needs + drive
            self.th_out = self.th_m - math.copysign(self.half, tl)
            if self.vel * tl > 1e-9:          # raising: motor drives the load
                t_m = (tl + math.copysign(self.fric, tl)) / self.eta_f
            elif self.vel * tl < -1e-9:       # lowering: load back-drives
                t_m = (tl - math.copysign(self.fric, tl)) * self.eta_b
            else:                              # hold: inside the static friction band
                t_m = tl * 0.5 * (1.0 / self.eta_f + self.eta_b)
            self.iq = t_m / (KT * RATIO) + noise
            return
        # locked motor (position hold), operator torque on the output
        t = self.ext_tau
        # the output carries t; the mesh passes it to the motor, whose position
        # loop deflects by t/kp (the encoder sees that, not the lost motion)
        self.th_m = self.cmd + t / self.kp
        defl = 0.0 if t == 0 else math.copysign(self.half + abs(t) / self.k, t)
        self.th_out = self.th_m + defl
        self.vel = 0.0
        self.iq = -t / (KT * RATIO) + noise


class MockServo:
    """Feetech STS3250 / STS3215 on bus A."""

    def __init__(self, sid, stall_nm, j_kgm2=0.0, fric_nm=0.0, load_gain=1.0, limit_gain=1.0,
                 acc_cps2=6000.0, seed=2):
        self.id, self.stall = sid, stall_nm
        self.J, self.fric, self.load_gain, self.limit_gain, self.acc = j_kgm2, fric_nm, load_gain, limit_gain, acc_cps2
        self.regs = {int(Reg.TORQUE_LIMIT): 1000, int(Reg.TORQUE_EN): 1}
        self.pos = 2048.0
        self.vel = 0.0           # counts/s
        self.goal = 2048.0
        self.speed = 600
        self.tau = 0.0           # true shaft torque N.m
        self.scale_stop = None   # spring-scale stop (counts) and push direction
        self.scale_dir = 1
        self.rng = random.Random(seed + sid)

    def handle(self, pkt):
        r = ft.parse_response(pkt)           # same frame shape as a request
        inst, p = r["err"], r["params"]
        if inst == Inst.WRITE:
            addr, data = p[0], p[1:]
            if addr == Reg.GOAL_POS and len(data) >= 6:
                self.goal = float(data[0] | (data[1] << 8))
                self.speed = (data[4] | (data[5] << 8)) or 600
            elif len(data) == 2:
                self.regs[addr] = data[0] | (data[1] << 8)
            elif len(data) == 1:
                self.regs[addr] = data[0]
            return ft.build(self.id, 0)
        if inst == Inst.READ:
            addr, n = p[0], p[1]
            vals = {int(Reg.PRESENT_POS): int(round(self.pos)), int(Reg.PRESENT_LOAD): self.load_raw(),
                    int(Reg.PRESENT_SPEED): int(abs(self.vel)) | (0x8000 if self.vel < 0 else 0)}
            v = vals.get(addr, self.regs.get(addr, 0))
            out = bytes([v & 0xFF, (v >> 8) & 0xFF] + [0] * max(0, n - 2))
            return ft.build(self.id, 0, out[:n])
        return ft.build(self.id, 0)

    def load_raw(self):
        u = self.tau / self.stall * 1000.0 * self.load_gain + self.rng.gauss(0.0, 1.5)
        u = max(-1023, min(1023, int(round(u))))
        return (abs(u) | 0x400) if u < 0 else u

    def step(self, dt):
        t_lim = self.regs.get(int(Reg.TORQUE_LIMIT), 1000) / 1000.0 * self.stall * self.limit_gain
        if self.scale_stop is not None and (self.goal - self.scale_stop) * self.scale_dir > 0 \
                and (self.pos - self.scale_stop) * self.scale_dir >= -0.5:
            # horn arm against a spring scale: stalls at min(limit, P-gain x error)
            self.pos, self.vel = float(self.scale_stop), 0.0
            self.tau = self.scale_dir * min(t_lim, abs(self.goal - self.scale_stop) * 0.05)
            return
        err = self.goal - self.pos
        v_target = math.copysign(min(self.speed, abs(err) / max(dt, 1e-6)), err) if abs(err) > 0.5 else 0.0
        dv = max(-self.acc * dt, min(self.acc * dt, v_target - self.vel))
        a = dv / dt
        self.vel += dv
        self.pos += self.vel * dt
        alpha = a * 2 * math.pi / 4096.0
        t = self.J * alpha + (math.copysign(self.fric, self.vel) if abs(self.vel) > 1 else 0.0)
        self.tau = max(-t_lim, min(t_lim, t))


class MockBaseNode(SimBaseNode):
    """SimBaseNode with device models behind real CAN / Feetech codecs."""

    def __init__(self):
        super().__init__()
        self.fw_version = 0x000300
        self.esc = {2: MockESC(2), 3: MockESC(3, backlash_deg=0.55)}
        self.servo = {1: MockServo(1, 4.90, j_kgm2=0.020, fric_nm=0.35), 4: MockServo(4, 4.90),
                      5: MockServo(5, 2.94), 6: MockServo(6, 2.94), 7: MockServo(7, 2.94)}
        self.can_log = []

    def can_send(self, can_id, data):
        self.can_log.append((can_id, bytes(data)))
        out = []
        for e in self.esc.values():
            out += e.can_rx(can_id, data)
        return out

    def ft_txrx(self, pkt):
        sid = pkt[2]
        return self.servo[sid].handle(pkt) if sid in self.servo else None

    def step(self, dt):
        for e in self.esc.values():
            e.step(dt)
        for s in self.servo.values():
            s.step(dt)

    def _state_payload(self):
        pos, vel, tau = [0.0] * 7, [0.0] * 7, [0.0] * 7
        for node, ch in ((2, 1), (3, 2)):
            e = self.esc[node]
            pos[ch], vel[ch], tau[ch] = e.th_m, e.vel, e.iq
        for ch, sid in config.SERVO_IDS.items():
            s = self.servo[sid]
            pos[ch] = ft.counts_to_rad(s.pos)
            vel[ch] = s.vel * (2 * math.pi / 4096.0)
            tau[ch] = float(s.load_raw())
        flags = link.FLAG_CAN_ONLINE | (link.FLAG_ARMED if self.armed else 0) | (link.FLAG_MOTOR_EN if self.motor_en else 0)
        return struct.pack("<7f", *pos) + struct.pack("<7f", *vel) + struct.pack("<7f", *tau) + bytes([flags, 0x03])

    def _handle(self, seq, ftype, p):
        if ftype == link.T.SET_JOINT_POS and len(p) == 28:
            q = struct.unpack("<7f", p)
            for node, ch in ((2, 1), (3, 2)):
                self.can_send(*cp.enc_rpdo2_cmd(node, q[ch], 0.0))
            for ch, sid in config.SERVO_IDS.items():
                self.ft_txrx(ft.build_goal(sid, ft.rad_to_counts(q[ch]), 600))
        elif ftype == link.T.SET_TORQUE and len(p) == 8:
            t2, t3 = struct.unpack("<2f", p)
            self.can_send(*cp.enc_rpdo3_torque(2, t2))
            self.can_send(*cp.enc_rpdo3_torque(3, t3))
        elif ftype == link.T.SET_MODE and len(p) >= 2:
            super()._handle(seq, ftype, p)
            self.can_send(*cp.enc_nmt(p[1], p[0]))
        elif ftype == link.T.READ_PARAM and len(p) == 4:
            bus, node, addr = p[0], p[1], p[2] | (p[3] << 8)
            if bus == 0:
                resp = self.can_send(*cp.enc_rsdo_read(node, addr))
                val = cp.dec_tsdo_resp(resp[0][1]) if resp else None
            else:
                r = self.ft_txrx(ft.build_read(node, addr & 0xFF, 4))
                val = ft.parse_response(r)["params"][:4] if r else None
            if val is None:
                self._emit(link.T.PARAM, bytes(p[:4]))
            else:
                self._emit(link.T.PARAM, bytes(p[:4]) + bytes(val).ljust(4, b"\0"))
        elif ftype == link.T.SET_CURRENT_LIM and len(p) == 5:
            self.can_send(*cp.enc_rsdo_write_f32(p[0], SDO.CURRENT_LIMIT_A, struct.unpack("<f", p[1:5])[0]))
        elif ftype == link.T.SET_SERVO_REG and len(p) >= 3:
            self.ft_txrx(ft.build_write(p[0], p[1], bytes(p[3:3 + p[2]])))
        else:
            super()._handle(seq, ftype, p)


class VirtualClock:
    def __init__(self, node):
        self.node, self.t = node, 0.0

    def sleep(self, dt):
        n = max(1, int(round(dt / 0.01)))
        for _ in range(n):
            self.node.step(dt / n)
        self.t += dt

    def now(self):
        return self.t


class MockBench:
    """Mock base node + virtual clock + a scripted operator.

    `operator(prompt)` answers the tools' prompts from the device truth:
    prompts carry a [tag] the operator recognises."""

    def __init__(self):
        self.node = MockBaseNode()
        self.clock = VirtualClock(self.node)
        self.io = BenchIO(Arm(link.SimTransport(self.node)), self.clock)
        self.node.motor_en = self.node.armed = True       # operator ran arm-motors + enable
        for e in self.node.esc.values():
            e.enabled = True
        self.answers = {}          # tag -> value or callable(prompt)
        self.confirm = "n"
        self.log = []

    def operator(self, prompt):
        self.log.append(prompt)
        for tag, v in self.answers.items():
            if "[" + tag + "]" in prompt:
                return str(v(prompt) if callable(v) else v)
        if "[y/N]" in prompt:
            return self.confirm
        return ""                  # plain "press Enter" prompts


def _tagval(prompt, key):
    i = prompt.index("{" + key + "=") + len(key) + 2
    return float(prompt[i:prompt.index("}", i)])


def _setup_backlash(self, joint, method, sensor, r_lever=0.15, r_dial=0.10):
    e = self.node.esc[{"J2": 2, "J3": 3}[joint]]
    if method == "locked-motor":
        def hang(p):
            e.ext_tau = _tagval(p, "T")
            return ""
        self.answers.update({"lever m": r_lever, "dial radius m": r_dial, "hang": hang,
                             "dial mm": lambda p: "%.4f" % (r_dial * math.sin(e.th_out) * 1000.0),
                             "incl deg": lambda p: "%.4f" % math.degrees(e.th_out)})
    else:
        def clamp(p):
            e.clamp_out = e.th_out
            return ""
        self.answers.update({"clamp": clamp})


def _setup_efficiency(self, mass, radius, lever_nm=0.0):
    e = self.node.esc[2]
    e.lever = (mass + lever_nm / (G * radius), radius, 0.0)
    self.answers.update({"lever Nm": lever_nm, "horizontal": ""})


def _setup_servo_load(self, ids, r, scale_err=0.0):
    def hook(p):
        sid = int(p.split("[scale ")[1].split("]")[0])
        s = self.node.servo[sid]
        s.scale_stop, s.scale_dir = s.pos, 1
        return ""

    def read(p):
        sid = int(p.split("[scale reading ")[1].split("]")[0])
        s = self.node.servo[sid]
        return "%.3f" % (abs(s.tau) / r * (1.0 + scale_err))
    self.answers.update({"scale %d" % i: hook for i in ids})
    self.answers.update({"scale reading %d" % i: read for i in ids})


def _setup_j1(self, q2_deg=60.16, q3_deg=-75.06):
    self.node.esc[2].th_m = math.radians(q2_deg)
    self.node.esc[2].cmd = math.radians(q2_deg)
    self.node.esc[3].th_m = math.radians(q3_deg)
    self.node.esc[3].cmd = math.radians(q3_deg)
    for e in self.node.esc.values():
        e.enabled = True
    self.node.servo[1].scale_stop = None           # spring scale removed
    self.answers.update({"clear": ""})


MockBench.setup_backlash = _setup_backlash
MockBench.setup_efficiency = _setup_efficiency
MockBench.setup_servo_load = _setup_servo_load
MockBench.setup_j1 = _setup_j1
