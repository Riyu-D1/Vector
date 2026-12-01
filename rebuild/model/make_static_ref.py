"""rebuild/model/make_static_ref.py - envelope-worst poses + torques of the
REBUILD real mass model -> rebuild/sim/static_ref.json (sim cross-check)."""
import json, os, sys
H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, H); sys.path.insert(0, os.path.join(H, "..", "wrist")); sys.path.insert(0, os.path.join(H, "..", "lighten"))
import torque_env as TE, mass_rb, mass_lt
loc, _ = TE.load_model(True, mass_rb.ACT_KG, wrist=mass_rb.PLASTIC, replace=mass_lt.REPLACE)   # [UPGRADE] cyclo6 + lightened links
env, *_ = TE.envelope(loc, TE.pose_set(4.0))
ref = [dict(name="env_J%d" % (j + 1), joint=j, q_deg=env["envelope"][j]["q"], payload=env["envelope"][j]["pl"],
            tau=env["envelope"][j]["tau"]) for j in (1, 2, 3, 4)]
ref += [dict(name="norm_J%d" % (j + 1), joint=j, q_deg=env["norm"][j]["q"], payload=0.25, tau=env["norm"][j]["tau"]) for j in (1, 2, 3)]
json.dump(ref, open(os.path.join(H, "..", "sim", "static_ref.json"), "w"), indent=1)
print(json.dumps(ref, indent=0)[:1500])
