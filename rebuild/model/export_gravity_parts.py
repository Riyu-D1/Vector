"""rebuild/model/export_gravity_parts.py - write the REBUILD 'real' mass
model (torque_env.load_model(real=True, cyclo6 module [UPGRADE], rebuild wrist,
Stage C lightened links rebuild/lighten/mass_lt.py)) into
software/robot-os/soma_arm/gravity.py (PARTS + _ORIGIN_AB_MM) so the
planner's torque gate uses the same masses as the design analysis."""
import os, re, sys
H = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(H))
sys.path.insert(0, H); sys.path.insert(0, os.path.join(H, "..", "wrist")); sys.path.insert(0, os.path.join(H, "..", "lighten"))
import torque_env as TE, mass_rb, mass_lt
loc, G1 = TE.load_model(True, mass_rb.ACT_KG, wrist=mass_rb.PLASTIC, replace=mass_lt.REPLACE)
rows = "PARTS = [\n" + "".join("    (%-13s %.8f, (%9.4f, %9.4f, %9.4f)),\n" % ('"%s",' % b, m, *c) for b, m, c in G1.PARTS) + "]\n"
orig = "_ORIGIN_AB_MM = {\n" + "".join('    "%s": (%s),\n' % (b, ", ".join("%.1f" % v for v in o)) for b, o in G1._ORIGIN_AB_MM.items()) + "}\n"
p = os.path.join(ROOT, "software", "robot-os", "soma_arm", "gravity.py")
s = open(p).read()
s = re.sub(r"PARTS = \[\n.*?\n\]\n", rows, s, count=1, flags=re.S)
s = re.sub(r"_ORIGIN_AB_MM = \{\n.*?\n\}\n", orig, s, count=1, flags=re.S)
open(p, "w").write(s)
print("wrote %d parts, total %.4f kg" % (len(G1.PARTS), sum(m for _, m, _ in G1.PARTS)))
