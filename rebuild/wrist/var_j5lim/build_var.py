"""rebuild/wrist/var_j5lim/build_var.py - fix-candidate study for issue #1:
w_link5 WITHOUT the swept-envelope relief (full 4.0 mm plate), valid only
with J5 limited to +-23 deg (loft_diag.txt: no J4xJ5 phantom intrusion for
|J5| <= 23 at any J4).  Exports fix_w_link5 for the FEA focus set."""
import os, sys
H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(H))
import build_wrist_rb  # noqa: sets sys.path like the main build
import ap_rb
ap_rb.L5_RELIEF = "none"
import p_wrist_rb as R
from build123d import export_step, export_stl
s = R.w_link5()
export_step(s, os.path.join(H, "out", "fix_w_link5.step")); export_stl(s, os.path.join(H, "out", "fix_w_link5.stl"), tolerance=0.01)
print("var w_link5 vol %.2f cc" % (s.volume / 1000))
