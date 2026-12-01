"""rebuild/cyclo5/interf.py - pairwise interference volume of the module
parts (manifold3d booleans, AABB prefilter; light-weight replacement for
cad/knuckle/gate.py whose min-wall ray pass exhausted RAM on this host).
Designed press fits are reported but not failed: out pins in the carrier
(OUT_PIN_PRESS 2.95 for d3)."""
import glob, itertools, os, sys
import numpy as np, trimesh, manifold3d as m3d
D = sys.argv[1] if len(sys.argv) > 1 else "out"
PRESS = {("carrier", "vendor_outpins")}
ms = {}
for f in sorted(glob.glob(os.path.join(D, "*.stl"))):
    m = trimesh.load_mesh(f, force="mesh"); m.merge_vertices()
    ms[os.path.basename(f)[:-4]] = m
def man(m):
    return m3d.Manifold(m3d.Mesh(vert_properties=np.asarray(m.vertices, np.float32), tri_verts=np.asarray(m.faces, np.uint32)))
mm = {k: man(v) for k, v in ms.items()}
bad = 0
for a, b in itertools.combinations(sorted(ms), 2):
    A, B = ms[a].bounds, ms[b].bounds
    if (A[1] < B[0]).any() or (B[1] < A[0]).any():
        continue
    v = (mm[a] ^ mm[b]).volume()
    if v > 0.5:
        tag = "PRESS (designed)" if (a, b) in PRESS else "INTERFERENCE"
        bad += tag == "INTERFERENCE"
        print("%-16s x %-16s %8.2f mm3  %s" % (a, b, v, tag))
print("watertight:", all(m.is_watertight for m in ms.values()), " undeclared interferences:", bad)
print("INTERF PASS" if bad == 0 else "INTERF FAIL")
