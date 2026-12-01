"""rebuild/model/torque_env.py - vectorised static-torque envelope for the
SOMA arm under the REBUILD payload rules.

Payload envelope (design rules, REPORT_REBUILD.md sec. 1):
  * 0.25 kg  normal / continuous (thermal + duty)            -> PL_NORM
  * 0.38 kg  anywhere in the workspace, incl. full horizontal reach -> PL_FAR
  * 0.50 kg  close-in: TCP within R_NEAR of the J1 axis       -> PL_NEAR
Real worst-case static torque per joint = max over all poses inside the
joint limits of |tau(q, payload(q))|, payload(q) = PL_NEAR if the TCP radius
<= R_NEAR else PL_FAR.  Design torque for SF2 = 2 x that.

Mass model: the repo model (upgrade1/gravity_up1 + refine/mass_r9) is the
'as-modelled' baseline.  `--real` applies the audit corrections:
  - actuator module masses from the measured cyclo CAD (not the 0.300 [U]
    placeholder), passed in with --act-kg
  - fasteners/inserts/cable allowance per body (HW_ALLOW, estimated)
The model is evaluated with numpy over ~10^5 poses (exact same chain as
software/robot-os kinematics.py; checked against ArmKinematics.fk at
random poses on every run).
"""
import argparse, json, math, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "software", "robot-os"))
sys.path.insert(0, os.path.join(ROOT, "upgrade1"))
sys.path.insert(0, os.path.join(ROOT, "refine"))

PL_NORM, PL_FAR, PL_NEAR = 0.25, 0.38, 0.50
R_NEAR = 0.200            # m, "close-in" radius of the TCP from the J1 axis
G = 9.81
BODIES = ["upper_base", "upper", "fore", "wrist4", "wrist5", "grip"]
DOWN = [BODIES[i:] for i in range(6)]

# estimated hardware not in the CAD mass model (kg, body, AB-pose mm)
# M3 screws ~0.45 g (ISO 7380 x8), heat-set insert ~0.35 g, servo/phase
# cables ~12 g/m (3-core 0.2 mm2 + sheath).  Placed at each body's span
# midpoint; numbers are estimates and are labelled as such in the report.
HW_ALLOW = [
    ("upper", 0.030, (43.3, 0.0, 143.5)),    # 2 module bolt rings, plate screws, J3 phase+enc cable 0.25 m
    ("fore", 0.020, (165.0, 0.0, 110.0)),    # dogleg/fore screws, wrist bus cable 0.25 m
    ("wrist4", 0.004, (255.0, 0.0, 105.0)),  # horn screws, cable loop
    ("wrist5", 0.004, (262.0, 0.0, 70.0)),
    ("grip", 0.006, (320.0, 0.0, 72.0)),
]


def load_model(real=False, act_kg=None, extra=None, wrist=None, j4_kg=None, replace=None):
    import gravity_up1 as G1
    import mass_r9
    mass_r9.apply(G1)
    G1.PARTS = [p for p in G1.PARTS if not (p[0] == "fore" and abs(p[1] - 0.02186139) < 2e-5)]
    parts = list(G1.PARTS)
    if wrist is not None:                       # replace the wrist plastic rows
        rm = {("fore", 0.01222), ("fore", 0.00095), ("wrist4", 0.01392), ("wrist5", 0.01121), ("grip", 0.01598)}
        parts = [p for p in parts if not any(p[0] == b and abs(p[1] - m) < 2e-5 for b, m in rm)]
        parts += wrist
    if act_kg is not None:                      # the two 0.300 [U] module rows
        parts = [(b, (act_kg if (b == "upper" and abs(m - 0.3) < 1e-9) else m), c) for b, m, c in parts]
    if j4_kg is not None:
        parts = [(b, (j4_kg if (b == "fore" and abs(m - 0.0745) < 1e-9) else m), c) for b, m, c in parts]
    if replace:                                 # [UPGRADE] lightened links: (body, old kg, new kg, new AB centroid, old AB centroid)
        for b, m0, m1, c1, c0 in replace:
            hit = [i for i, (bb, m, c) in enumerate(parts) if bb == b and abs(m - m0) < 1e-7
                   and max(abs(x - y) for x, y in zip(c, c0)) < 1e-3]
            assert len(hit) == 1, ("replace row not unique", b, m0, hit)
            parts[hit[0]] = (b, m1, c1)
    if real:
        parts += HW_ALLOW
    if extra:
        parts += extra
    G1.PARTS = parts
    G1._LOCAL = G1._local_parts()
    loc = {b: (np.array([m for m, _ in G1._LOCAL[b]]), np.array([c for _, c in G1._LOCAL[b]])) for b in BODIES}
    return loc, G1


def _rz(a):
    c, s = np.cos(a), np.sin(a); z, o = np.zeros_like(a), np.ones_like(a)
    return np.stack([np.stack([c, -s, z], -1), np.stack([s, c, z], -1), np.stack([z, z, o], -1)], -2)


def _ry(a):
    c, s = np.cos(a), np.sin(a); z, o = np.zeros_like(a), np.ones_like(a)
    return np.stack([np.stack([c, z, s], -1), np.stack([z, o, z], -1), np.stack([-s, z, c], -1)], -2)


def _rx(a):
    c, s = np.cos(a), np.sin(a); z, o = np.zeros_like(a), np.ones_like(a)
    return np.stack([np.stack([o, z, z], -1), np.stack([z, c, -s], -1), np.stack([z, s, c], -1)], -2)


def frames(q):
    """q (N,6) -> dict body -> (O (N,3), R (N,3,3)), joint points (N,7,3), axes (N,6,3)."""
    from soma_arm import config as C
    mv = lambda R, v: np.einsum("nij,j->ni", R, np.asarray(v))
    R_ub = _rz(q[:, 0]); O_ub = np.tile([0, 0, C.BASE_Z], (len(q), 1)).astype(float)
    O_up = O_ub + mv(R_ub, C.D_J2); R_up = R_ub @ _ry(q[:, 1])
    O_fo = O_up + mv(R_up, C.U_J3); R_fo = R_up @ _ry(q[:, 2])
    O_w4 = O_fo + mv(R_fo, C.F_J4); R_w4 = R_fo @ _ry(q[:, 3])
    O_w5 = O_w4 + mv(R_w4, C.W_J5); R_w5 = R_w4 @ _rz(q[:, 4])
    O_g = O_w5 + mv(R_w5, C.W_J6); R_g = R_w5 @ _rx(q[:, 5])
    tcp = O_g + mv(R_g, C.T_TCP)
    F = {"upper_base": (O_ub, R_ub), "upper": (O_up, R_up), "fore": (O_fo, R_fo),
         "wrist4": (O_w4, R_w4), "wrist5": (O_w5, R_w5), "grip": (O_g, R_g)}
    pts = np.stack([O_ub, O_up, O_fo, O_w4, O_w5, O_g, tcp], 1)
    ay = R_ub[:, :, 1]
    axes = np.stack([np.tile([0., 0., 1.], (len(q), 1)), ay, ay, ay, R_w4[:, :, 2], R_w5[:, :, 0]], 1)
    return F, pts, axes


def torques(q, loc, payload):
    """Static gravity torque (N,6); payload scalar or (N,) kg at the TCP."""
    F, pts, ax = frames(q)
    gv = np.array([0, 0, -G])
    cw = {b: F[b][0][:, None, :] + np.einsum("nij,kj->nki", F[b][1], loc[b][1]) for b in BODIES}
    t = np.zeros((len(q), 6))
    pl = np.broadcast_to(np.asarray(payload, float), (len(q),))
    for i in range(6):
        p, a = pts[:, i, :], ax[:, i, :]
        for b in DOWN[i]:
            r = cw[b] - p[:, None, :]
            t[:, i] += np.einsum("k,nk->n", loc[b][0], np.einsum("nkj,nj->nk", np.cross(r, gv), a))
        t[:, i] += pl * np.einsum("nj,nj->n", np.cross(pts[:, 6, :] - p, gv), a)
    return t, pts


def pose_set(step_deg=4.0, n_mc=40000, seed=20261128):
    from soma_arm import config as C
    lo, hi = np.array(C.JOINT_MIN), np.array(C.JOINT_MAX)
    s = math.radians(step_deg)
    g2 = np.arange(lo[1], hi[1] + 1e-9, s); g3 = np.arange(lo[2], hi[2] + 1e-9, s); g4 = np.arange(lo[3], hi[3] + 1e-9, s)
    A, B, Cc = np.meshgrid(g2, g3, g4, indexing="ij")
    grid = np.zeros((A.size, 6)); grid[:, 1] = A.ravel(); grid[:, 2] = B.ravel(); grid[:, 3] = Cc.ravel()
    rng = np.random.default_rng(seed)
    mc = rng.uniform(lo, hi, size=(n_mc, 6))
    # wrist-yaw family: J5 axis horizontal (q2+q3+q4 = +-90) with J5 at limits
    fam = []
    for q2 in np.arange(lo[1], hi[1] + 1e-9, math.radians(10)):
        for q3 in np.arange(lo[2], hi[2] + 1e-9, math.radians(10)):
            for sgn in (1, -1):
                q4 = sgn * math.pi / 2 - q2 - q3
                if lo[3] <= q4 <= hi[3]:
                    for q5 in (lo[4], hi[4]):
                        for q6 in np.radians([-90, 0, 90, 180]):
                            fam.append([0, q2, q3, q4, q5, q6])
    return np.vstack([grid, mc, np.array(fam)])


def envelope(loc, q, spring_k=0.0):
    t0, pts = torques(q, loc, 0.0)
    t1, _ = torques(q, loc, 1.0)
    k = t1 - t0
    rad = np.hypot(pts[:, 6, 0], pts[:, 6, 1])
    pl = np.where(rad <= R_NEAR, PL_NEAR, PL_FAR)
    out = {}
    for name, p in (("norm", PL_NORM), ("far_anywhere", PL_FAR), ("envelope", pl)):
        t = t0 + k * np.asarray(p)[..., None] if np.ndim(p) else t0 + k * p
        if spring_k:
            t[:, 1] -= spring_k * np.clip(q[:, 1], 0, None)
        a = np.abs(t)
        j = a.argmax(0)
        out[name] = [dict(tau=float(a[j[i], i]), q=np.round(np.degrees(q[j[i]]), 1).tolist(),
                          r_mm=float(1000 * rad[j[i]]), pl=float(np.broadcast_to(p, (len(q),))[j[i]]))
                     for i in range(6)]
    return out, t0, k, rad


def payload_bound(t0, k, rad, cap, joint, near_only=False):
    """max payload with |tau| <= cap at every pose (optionally TCP r<=R_NEAR)."""
    m = rad <= R_NEAR if near_only else np.ones_like(rad, bool)
    kk, tt = k[m, joint], t0[m, joint]
    nz = np.abs(kk) > 1e-9
    b = (cap - tt[nz] * np.sign(kk[nz])) / np.abs(kk[nz])
    return float(max(0.0, b.min()))


def check_fk(n=5):
    from soma_arm.kinematics import ArmKinematics
    from soma_arm import config as C
    K = ArmKinematics(); rng = np.random.default_rng(1)
    q = rng.uniform(C.JOINT_MIN, C.JOINT_MAX, size=(n, 6))
    _, pts, _ = frames(q)
    err = max(np.abs(np.asarray(K.joint_positions(list(qq)))[6] - pts[i, 6]).max() for i, qq in enumerate(q))
    return err


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--real", action="store_true")
    ap.add_argument("--act-kg", type=float)
    ap.add_argument("--spring", type=float, default=0.0)
    ap.add_argument("--step", type=float, default=4.0)
    ap.add_argument("--json")
    ap.add_argument("--light", action="store_true", help="[UPGRADE] Stage C lightened links (rebuild/lighten/mass_lt.py)")
    a = ap.parse_args()
    print("FK check vs robot-os ArmKinematics: max TCP err %.2e m" % check_fk())
    rep = None
    if a.light:
        sys.path.insert(0, os.path.join(HERE, "..", "lighten"))
        import mass_lt
        rep = mass_lt.REPLACE
    loc, G1 = load_model(a.real, a.act_kg, replace=rep)
    mt = {b: float(loc[b][0].sum()) for b in BODIES}
    print("body masses kg:", {b: round(v, 4) for b, v in mt.items()}, "total %.3f" % sum(mt.values()))
    q = pose_set(a.step)
    env, t0, k, rad = envelope(loc, q, a.spring)
    print("poses %d, max TCP radius %.1f mm" % (len(q), 1000 * rad.max()))
    for name in env:
        print("== %s ==" % name)
        for i, r in enumerate(env[name]):
            print("  J%d |tau| %.3f N.m  pl %.2f  r %.0f mm  q %s" % (i + 1, r["tau"], r["pl"], r["r_mm"], r["q"]))
    if a.json:
        json.dump(dict(env=env, masses=mt, real=a.real, act_kg=a.act_kg, spring=a.spring), open(a.json, "w"), indent=1)


if __name__ == "__main__":
    main()
