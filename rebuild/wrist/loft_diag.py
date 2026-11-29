"""rebuild/wrist/loft_diag.py - which (J4, J5) combinations force the
w_link5 plate relief?  Same phantom/gate as refine/checks/bake_loft.py;
reports, per (q4,q5), whether any point of the FULL (unrelieved) plate
band in the relief zone comes within GAP of the cradle/J4 case/fore
plates, and the depth reached."""
import os, sys, math
import numpy as np
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "refine")
sys.path.insert(0, os.path.join(R, "checks")); sys.path.insert(0, R)
import bake_loft as BL
from scipy.spatial import cKDTree

fixed = {"cradle": BL.PW.w_j4_cradle(), "j4case": BL.PW.servo_w("j4"),
         "fore_l": BL.PB.rest(BL.PB.fore2("L")), "fore_r": BL.PB.rest(BL.PB.fore2("R"))}
tr = {nm: cKDTree(BL.mesh_of(s, "fx_" + nm).sample(16000)) for nm, s in fixed.items()}
res = {}
for sg in (1.0, -1.0):
    aa, bb, hh = np.meshgrid(BL.AS, sg * BL.BS, BL.HS, indexing="ij")
    pts = np.stack([aa.ravel(), bb.ravel(), hh.ravel()], 1)
    for q4 in range(-80, 81, 4):
        for q5 in range(-75, 76, 4):
            rp = BL.rot_y(BL.rot_z(pts, q5), q4)
            d = np.full(len(pts), 1e9)
            for t in tr.values():
                d = np.minimum(d, t.query(rp)[0])
            bad = d < BL.GAP
            key = (q4, q5)
            n = int(bad.sum())
            res[key] = res.get(key, 0) + n
hits = sorted((k for k, v in res.items() if v > 0))
print("combos with intrusion: %d of %d" % (len(hits), len(res)))
for q4 in range(-80, 81, 4):
    row = "".join("#" if res[(q4, q5)] > 0 else "." for q5 in range(-75, 76, 4))
    print("J4 %+4d  %s" % (q4, row))
print("J5 axis: -75 .. +75 step 4")
