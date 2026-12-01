"""Shared bring-up plumbing: bench I/O over the real host link, operator
prompts, result files and the config.h <-> config.py mirror editor."""

import datetime as _dt
import json
import math
import os
import re
import struct
import time

from soma_arm import config, link
from soma_arm.arm import Arm
from soma_arm.can_proto import SDO
from soma_arm.feetech import Reg

HERE = os.path.dirname(os.path.abspath(__file__))
ROBOT_OS = os.path.dirname(HERE)
REPO = os.path.abspath(os.path.join(ROBOT_OS, "..", ".."))
CONFIG_PY = os.path.join(ROBOT_OS, "soma_arm", "config.py")
CONFIG_H = os.path.join(REPO, "firmware", "base-node", "src", "config.h")
RESULTS_DIR = os.path.join(REPO, "docs", "bringup_results")

CAN_CHAN = {2: 1, 3: 2}                  # CAN node -> STATE channel (J2, J3)
SERVO_CHAN = {sid: ch for ch, sid in config.SERVO_IDS.items()}   # servo id -> channel
SERVO_NAME = {1: "J1", 4: "J4", 5: "J5", 6: "J6", 7: "GRIP"}
SERVO_STALL_NM = {1: 4.90, 4: 4.90, 5: 2.94, 6: 2.94, 7: 2.94}   # STS3250 / STS3215 [S]
G = 9.80665


class BringupError(RuntimeError):
    pass


def decode_load(raw):
    """STS Present_Load as sent in STATE tau (raw u16, sign bit 0x400)."""
    raw = int(round(raw)) & 0xFFFF
    return -(raw & 0x3FF) if raw & 0x400 else (raw & 0x3FF)


class Clock:
    """Wall clock; the mock hardware supplies a virtual one."""

    def sleep(self, dt):
        time.sleep(dt)

    def now(self):
        return time.monotonic()


class BenchIO:
    """Thin bench layer over soma_arm.Arm (same frames as the product)."""

    def __init__(self, arm, clock=None):
        self.arm = arm
        self.clock = clock or Clock()

    # ---------------------------------------------------------- reads
    def state(self):
        self.arm.state = None
        return self.arm.sense()

    def can_pos(self, node):
        return self.state()["pos"][CAN_CHAN[node]]

    def can_sample(self, node):
        s = self.state()
        ch = CAN_CHAN[node]
        return s["pos"][ch], s["vel"][ch], s["tau"][ch]      # rad, rad/s, iq A

    def read_iq(self, node):
        r = self.arm.read_param(0, node, int(SDO.IQ_MEAS_A))
        if r is None:
            raise BringupError("no SDO IQ_MEAS_A reply from CAN node %d" % node)
        return struct.unpack("<f", bytes(r[:4]))[0]

    def servo_sample(self, sid):
        s = self.state()
        ch = SERVO_CHAN[sid]
        return s["pos"][ch], s["vel"][ch], decode_load(s["tau"][ch])

    def servo_read_u16(self, sid, addr):
        r = self.arm.read_param(1, sid, addr)
        if r is None:
            raise BringupError("no reply from servo %d reg %d" % (sid, addr))
        return r[0] | (r[1] << 8)

    def servo_load(self, sid):
        return decode_load(self.servo_read_u16(sid, int(Reg.PRESENT_LOAD)))

    # -------------------------------------------------------- commands
    def command(self, q7):
        self.arm._send(link.T.SET_JOINT_POS, link.p_set_joint_pos(list(q7)))

    def set_torque_ff(self, tau_j2, tau_j3=0.0):
        self.arm._send(link.T.SET_TORQUE, link.p_set_torque([tau_j2, tau_j3]))

    def servo_write_u16(self, sid, addr, value):
        self.arm.set_servo_reg(sid, addr, [value & 0xFF, (value >> 8) & 0xFF])

    def heartbeat(self):
        self.arm.heartbeat()

    def wait(self, dt, step=0.1):
        """Sleep while keeping the 500 ms host watchdog fed."""
        t = 0.0
        while t < dt - 1e-9:
            d = min(step, dt - t)
            self.clock.sleep(d)
            self.heartbeat()
            t += d


def require_armed(io):
    s = io.state()
    if not (s["flags"] & link.FLAG_ARMED and s["flags"] & link.FLAG_MOTOR_EN):
        raise BringupError("joints not armed: run `python -m soma_arm.cli --port ... arm-motors` then `enable` first")
    return s


def connect(args):
    """(BenchIO, mock-or-None) from --port / --sim."""
    if getattr(args, "port", None) and not getattr(args, "sim", False):
        arm = Arm(link.SerialTransport(args.port, baud=args.baud))
        return BenchIO(arm), None
    from .mock_hw import MockBench
    mb = MockBench()
    return mb.io, mb


def add_conn_args(ap):
    ap.add_argument("--port", help="serial device of the base node (omit with --sim)")
    ap.add_argument("--baud", type=int, default=config.LINK_BAUD)
    ap.add_argument("--sim", action="store_true", help="run against the mock bench (no hardware)")
    ap.add_argument("--results-dir", default=RESULTS_DIR)
    ap.add_argument("--no-update", action="store_true", help="never offer the config mirror update")


# ------------------------------------------------------------ prompts
def ask_float(prompt, input_fn=input, lo=None, hi=None):
    while True:
        s = input_fn(prompt).strip()
        try:
            v = float(s)
        except ValueError:
            print("  not a number: %r" % s)
            continue
        if (lo is not None and v < lo) or (hi is not None and v > hi):
            print("  out of range [%s, %s]" % (lo, hi))
            continue
        return v


def confirm(prompt, input_fn=input):
    return input_fn(prompt + " [y/N] ").strip().lower() in ("y", "yes")


# ------------------------------------------------------------ results
def write_result(record, results_dir=RESULTS_DIR, date=None):
    """Append one run to docs/bringup_results/<YYYY-MM-DD>.json."""
    date = date or _dt.date.today().isoformat()
    os.makedirs(results_dir, exist_ok=True)
    path = os.path.join(results_dir, date + ".json")
    doc = {"date": date, "runs": []}
    if os.path.exists(path):
        with open(path) as f:
            doc = json.load(f)
    record = dict(record)
    record.setdefault("time", _dt.datetime.now().isoformat(timespec="seconds"))
    doc["runs"].append(record)
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(doc, f, indent=1, sort_keys=False)
    os.replace(tmp, path)
    return path


def latest_result(test, results_dir=RESULTS_DIR, **match):
    """Most recent run of `test` (optionally matching keys) or None."""
    if not os.path.isdir(results_dir):
        return None
    for fn in sorted(os.listdir(results_dir), reverse=True):
        if not fn.endswith(".json"):
            continue
        with open(os.path.join(results_dir, fn)) as f:
            runs = json.load(f).get("runs", [])
        for r in reversed(runs):
            if r.get("test") == test and all(r.get(k) == v for k, v in match.items()):
                return r
    return None


# ------------------------------------------------------ config mirror
class Mirror:
    """Edits the firmware/host constants together (config.h <-> config.py).
    Each setter rewrites both files, then re-reads them to prove the
    mirror still agrees; nothing is written unless every edit matched."""

    def __init__(self, config_py=CONFIG_PY, config_h=CONFIG_H):
        self.py_path, self.h_path = config_py, config_h

    def _load(self):
        with open(self.py_path) as f:
            py = f.read()
        with open(self.h_path) as f:
            h = f.read()
        return py, h

    @staticmethod
    def _sub1(pattern, repl, text, what):
        new, n = re.subn(pattern, repl, text, count=1, flags=re.M)
        if n != 1:
            raise BringupError("mirror edit failed: %s not found" % what)
        return new

    def read(self):
        py, h = self._load()
        lim_h = [int(v) for v in re.search(r"FT_TORQUE_LIMIT\[FT_N_SERVOS\] = \{([^}]*)\}", h).group(1).split(",")]
        lim_py = eval(re.search(r"^SERVO_TORQUE_LIMIT = (\{[^}]*\})", py, re.M).group(1))
        cap_h = float(re.search(r"#define J2_TORQUE_CAP_NM\s+([0-9.]+)f", h).group(1))
        cap_py = eval(re.search(r"^TORQUE_CAP_NM = (\{[^}]*\})", py, re.M).group(1))
        eff_h = float(re.search(r"#define GEAR_EFF\s+([0-9.]+)f", h).group(1))
        eff_py = float(re.search(r"^GEAR_EFF = ([0-9.]+)", py, re.M).group(1))
        return dict(ft_limit_h=lim_h, ft_limit_py=lim_py, j2_cap_h=cap_h, j2_cap_py=cap_py[1],
                    gear_eff_h=eff_h, gear_eff_py=eff_py)

    def check(self):
        r = self.read()
        order = [0, 3, 4, 5, 6]
        ok = (r["ft_limit_h"] == [r["ft_limit_py"][c] for c in order]
              and abs(r["j2_cap_h"] - r["j2_cap_py"]) < 1e-9
              and abs(r["gear_eff_h"] - r["gear_eff_py"]) < 1e-9)
        if not ok:
            raise BringupError("config.h / config.py mirror disagrees: %r" % r)
        return r

    def _write(self, py, h):
        compile(py, self.py_path, "exec")              # host side must still import
        for path, text in ((self.py_path, py), (self.h_path, h)):
            tmp = path + ".tmp"
            with open(tmp, "w") as f:
                f.write(text)
            os.replace(tmp, path)
        return self.check()

    def set_servo_limit(self, sid, reg, note):
        """FT_TORQUE_LIMIT[...] (config.h) and SERVO_TORQUE_LIMIT[ch] (config.py)."""
        reg = int(reg)
        if not 0 < reg <= 1000:
            raise BringupError("torque-limit register out of range: %d" % reg)
        py, h = self._load()
        order = [1, 4, 5, 6, 7]
        cur_h = [int(v) for v in re.search(r"FT_TORQUE_LIMIT\[FT_N_SERVOS\] = \{([^}]*)\}", h).group(1).split(",")]
        cur_h[order.index(sid)] = reg
        h = self._sub1(r"(FT_TORQUE_LIMIT\[FT_N_SERVOS\] = \{)[^}]*(\})",
                       r"\g<1> " + ", ".join(str(v) for v in cur_h) + r" \g<2>", h, "FT_TORQUE_LIMIT")
        ch = SERVO_CHAN[sid]
        cur_py = eval(re.search(r"^SERVO_TORQUE_LIMIT = (\{[^}]*\})", py, re.M).group(1))
        cur_py[ch] = reg
        py = self._sub1(r"^SERVO_TORQUE_LIMIT = \{[^}]*\}.*$",
                        "SERVO_TORQUE_LIMIT = {%s}   # bring-up %s" % (
                            ", ".join("%d: %d" % kv for kv in sorted(cur_py.items())), note), py, "SERVO_TORQUE_LIMIT")
        return self._write(py, h)

    def set_j2_cap(self, cap, note):
        py, h = self._load()
        h = self._sub1(r"^(#define J2_TORQUE_CAP_NM\s+)[0-9.]+f(.*)$", r"\g<1>%.2ff\g<2>  /* bring-up %s */" % (cap, note), h,
                       "J2_TORQUE_CAP_NM")
        cur = eval(re.search(r"^TORQUE_CAP_NM = (\{[^}]*\})", py, re.M).group(1))
        cur[1] = round(cap, 2)
        py = self._sub1(r"^TORQUE_CAP_NM = \{[^}]*\}.*$", "TORQUE_CAP_NM = {1: %.2f, 2: %.2f}   # bring-up %s" % (cur[1], cur[2], note),
                        py, "TORQUE_CAP_NM")
        return self._write(py, h)

    def set_gear_eff(self, eff, note):
        py, h = self._load()
        h = self._sub1(r"^(#define GEAR_EFF\s+)[0-9.]+f(.*)$", r"\g<1>%.3ff\g<2>  /* bring-up %s */" % (eff, note), h, "GEAR_EFF")
        py = self._sub1(r"^GEAR_EFF = [0-9.]+.*$", "GEAR_EFF = %.3f                       # bring-up %s" % (eff, note), py, "GEAR_EFF")
        return self._write(py, h)


def fit_line(xs, ys):
    """Least squares y = a + b x -> (a, b, r2)."""
    n = len(xs)
    if n < 2:
        raise BringupError("need >= 2 points for a fit")
    mx, my = sum(xs) / n, sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    if sxx <= 0:
        raise BringupError("degenerate fit (all x equal)")
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    b = sxy / sxx
    a = my - b * mx
    ss = sum((y - my) ** 2 for y in ys)
    r2 = 1.0 - sum((y - a - b * x) ** 2 for x, y in zip(xs, ys)) / ss if ss > 0 else 1.0
    return a, b, r2


def deg(r):
    return math.degrees(r)
