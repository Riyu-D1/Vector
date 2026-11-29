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

# [RB] w_link5 - NOT CHANGED (R9 geometry kept).  Two attempts on the R9
# binding lip (26.2, +-13, -6.2) were built and FEA'd at 0.5 kg and both
# were WORSE, so both are reverted (evidence: fea/l5_*_rb.txt, fea2/l5_*_rb2.txt):
#   round 1 - cheek detached from the relief lip (top edge (31,-3)->(22,-16)):
#             peak moved to (28.0, 12.4, -6.4); tau 6.47 / comp 14.57 MPa
#   round 2 - 0.6 mm fillet strips in the pocket-ceiling corner:
#             tau 7.09 / comp 15.54 / ten(flop) 15.69 MPa
# The lip is boxed in by the J4xJ5 swept phantom (loft_diag.txt: intrusion
# for |J5| > ~27 deg at almost every J4) above and the J6 case (0.74 mm) below.
# Fix spec: REPORT_REBUILD.md issue #1.
#
# [RB] w_link4 shoulder rib - a tapered rib end (round 2) raised the cheek
# peel to 14.2 MPa (vs 8.5 with the R9 box rib) -> reverted to the R9 box rib.
