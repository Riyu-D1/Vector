"""rebuild/model/payload_headroom.py - [UPGRADE] torque-gate payload headroom:
largest far-anywhere payload with J2 worst static <= cap 3.3 N.m and largest
close-in payload with J3 worst <= cap 2.2 / J4 <= 1.12 (STS3250 80 % of 1.569 rated,
config derate) / J5 <= 0.785 (80 % of 0.981), by bisection on torque_env.envelope.
before = REBUILD (cyclo5 268.2 g, original links), after = cyclo6 + Stage C links.
Torque gate only - the structural rating is set separately (FEA at 0.38 / 0.5 kg)."""
import os, sys
H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, H); sys.path.insert(0, os.path.join(H, "..", "lighten"))
import torque_env as TE, mass_lt
CAPS = {1: 3.3, 2: 2.2, 3: 0.8 * 1.569, 4: 0.8 * 0.981}
q = TE.pose_set(4.0)

def worst(loc, far, near):
    TE.PL_FAR, TE.PL_NEAR = far, near
    env, *_ = TE.envelope(loc, q)
    return [r["tau"] for r in env["envelope"]]

def bound(loc, j, which):
    lo, hi = 0.0, 1.5
    for _ in range(16):                      # 1.5 / 2^16 kg resolution
        m = 0.5 * (lo + hi)
        t = worst(loc, m if which == "far" else 0.0, m if which == "near" else 0.0)
        lo, hi = (m, hi) if t[j] <= CAPS[j] else (lo, m)
    return lo

CASES = {"before": ("before (cyclo5, REBUILD links)", 0.2682, None), "after": ("after (cyclo6, Stage C links)", 0.2690, mass_lt.REPLACE)}
if __name__ == "__main__":
    # one case per process: torque_env.load_model edits gravity_up1.PARTS in place, so a
    # second call in the same interpreter would add the hardware allowance twice
    if len(sys.argv) > 1:
        name, kg, rep = CASES[sys.argv[1]]
        loc, _ = TE.load_model(True, kg, replace=rep)
        t = worst(loc, 0.38, 0.50)
        print("%s: envelope J2 %.3f J3 %.3f J4 %.3f J5 %.3f N.m | far-anywhere J2-cap bound %.3f kg | close-in J3 %.3f kg, J4 %.3f kg, J5 %.3f kg"
              % (name, t[1], t[2], t[3], t[4], bound(loc, 1, "far"), bound(loc, 2, "near"), bound(loc, 3, "near"), bound(loc, 4, "near")))
    else:
        import subprocess
        ps = [subprocess.Popen([sys.executable, __file__, k], stdout=subprocess.PIPE, text=True) for k in CASES]
        out = [p.communicate()[0].strip() for p in ps]
        open(os.path.join(H, "payload_headroom.txt"), "w").write("\n".join(out) + "\n")
        print("\n".join(out))
