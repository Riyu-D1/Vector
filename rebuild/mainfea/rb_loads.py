"""rebuild/mainfea/rb_loads.py - per-part joint wrenches for the REBUILD
main-link FEA (same method as fullcheck/fea/fc_loads.py) under the REBUILD
payload envelope and the 'real' mass model (rebuild/model/torque_env.py:
measured cyclo5 module mass, fastener/cable allowance, rebuild wrist).

For every part the wrench is evaluated at the envelope-worst pose of EACH
of J2, J3, J4 (payload 0.38 kg if TCP radius > 200 mm else 0.50 kg) and at
the 0.25-kg baseline poses; the case with the largest |M| at the part's
interface joint is kept (conservative).
Run: python rb_loads.py [--before]  -> loads.json (or loads_before.json)
"""
import os, sys, json, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(HERE, "..", "model"))
sys.path.insert(0, os.path.join(ROOT, "software", "robot-os"))
import torque_env as TE
from soma_arm.kinematics import ArmKinematics
sys.path.insert(0, os.path.join(ROOT, "fullcheck", "fea"))

before = "--before" in sys.argv
up = "--up" in sys.argv            # [UPGRADE] cyclo6 module mass (mass_rb.ACT_KG) + Stage C lightened links
alt = "--alt" in sys.argv          # [UPGRADE] FULLCHECK pose direction per part, envelope payload at that pose
if before:
    loc, G1 = TE.load_model(False, None)
else:
    sys.path.insert(0, os.path.join(HERE, "..", "wrist"))
    import mass_rb
    rep = None
    if up:
        sys.path.insert(0, os.path.join(HERE, "..", "lighten"))
        import mass_lt
        rep = mass_lt.REPLACE
    loc, G1 = TE.load_model(True, mass_rb.ACT_KG, wrist=mass_rb.PLASTIC, replace=rep)
import fc_loads as FL                      # reuse frames/to_stl/wrench/SPEC
FL.PART = loc
q = TE.pose_set(4.0, n_mc=20000)
env, t0, k, rad = TE.envelope(loc, q)
cands = []
for j in (1, 2, 3):                        # J2, J3, J4 (0-based)
    r = env["envelope"][j] if not before else env["norm"][j]
    cands.append(("env_J%d" % (j + 1), r["q"], r["pl"]))
for kk, p in FL.POSES.items():
    if before:
        pl = 0.25
    else:
        _, pts, _ = TE.frames(np.radians(np.array([p], float)))
        pl = TE.PL_NEAR if np.hypot(pts[0, 6, 0], pts[0, 6, 1]) <= TE.R_NEAR else TE.PL_FAR
    cands.append(("fc_" + kk, p, pl))
out = {}
for name, (body, jj, _pk) in FL.SPEC.items():
    best = None
    for tag, qd, pl in (cands if not alt else [c for c in cands if c[0] == "fc_" + _pk]):
        qq = [math.radians(a) for a in qd]
        F, M, B, g, tau_w = FL.wrench(qq, body, jj, pl)
        if best is None or np.linalg.norm(M) > best[1]:
            best = (tag, float(np.linalg.norm(M)), dict(body=body, joint=jj, pose=list(qd), pose_key=tag, payload=pl,
                    F=F.tolist(), M=M.tolist(), B=B.tolist(), g=g.tolist(), tau_axis=tau_w))
    out[name] = best[2]
    print("%-16s J%d %-8s pl %.2f |F|=%6.2f N |M|=%7.0f N.mm" % (name, jj, best[0], best[2]["payload"],
          np.linalg.norm(best[2]["F"]), best[1]))
fn = "loads_before.json" if before else ("loads%s%s.json" % ("_up" if up else "", "_alt" if alt else ""))
if not up and not before and "--write-base" not in sys.argv:
    fn = "loads_check%s.json" % ("_alt" if alt else "")   # never overwrite the committed REBUILD loads by accident
json.dump(out, open(os.path.join(HERE, fn), "w"), indent=1)
print("->", fn)
