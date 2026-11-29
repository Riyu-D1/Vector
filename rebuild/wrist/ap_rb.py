"""rebuild/wrist/ap_rb.py - REBUILD wrist parameters = refine/ap9.py (R9)
plus the overrides below (each tagged [RB]).  Goal: SF >= 2 at the 0.5 kg
close-in payload (REPORT_REBUILD.md sec. 5), every other interface number
inherited unchanged from R9."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "refine"))
from ap9 import *          # noqa: F401,F403

# [RB] l4 U-yoke arm plate 2.8 -> 4.3 mm, grown OUTWARD (+b).  The R9 bound
# (arm-root vertex in-layer VM 16.9 MPa @ 0.5 kg vs the 12.5 gate) is plate
# bending; the extra band sits between the fin cheek (b 13.5) and the journal
# boss band (14.7..19.2) - nothing else occupies b 16.3..17.8 over the J4/J5
# sweeps (checked by wrist_checks_rb.py).
L4_ARM_B = (13.5, 17.8)

# [RB] grip-frame cheek walls 2.4 -> 3.2 mm outward and the brace rib to
# b 17.8: the R9 lat/roll bound was cheek in-layer bending at the
# (67,+-12.5,-25) notch (14.8 MPa @ 0.5 kg vs 12.5).  At a > 67 only the
# gripper's own racks/fingers share this space (J6 roll checked).
GF_CHEEK_B = (12.51, 15.71)
GF_RIB = (67.5, 74.5, 15.71, 17.8, -51.4, -10.0)

# [RB] w_link5 lip - round 1 tried DETACHING the cheek from the relief lip
# (cheek top (31,-3)->(22,-16)); FEA moved the peak to the new junction start
# at (28.0, 12.4, -6.4) and made it WORSE (tau 6.47 vs 5.34 MPa @ 0.5 kg) -
# reverted to the R9 cage outline.  Round 2: fillet strips in the pocket
# ceiling corner (p_wrist_rb.w_link5) over the plate/cheek junction.
L5_FIL_R = 0.6
L5_FIL_A = (24.0, 41.0)

# [RB] w_link4 shoulder rib: the R9 box rib (a 26..42, h 32..37.8) ended
# square on the -b cheek; its +a/-h corner (42,-15.4,32.5) is the R9
# divergent peel edge (sig_n +10.9 @ 0.5 kg).  Tapered end: the rib bottom
# ramps from h 32 at a 34 to the fin top (37.8) at a 47, so load leaves the
# rib gradually and no corner sits on the cheek face.
L4_RIB_POLY = ((26.0, 32.0), (34.0, 32.0), (47.0, 37.8), (26.0, 37.8))
