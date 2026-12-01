"""rebuild/cyclo6/arm_interf.py - actuator-module vs arm interference in the
posed REBUILD assembly (rebuild/assembly/export_assembly_rb.build_parts):
every cy2_*/cy3_* module part against every non-module arm part (AABB
prefilter, manifold3d boolean volume, report > 0.5 mm3 = interf.py
threshold).  Run for the module dir in RB_CYC (default rebuild/cyclo6/out)
and, for comparison, the cyclo5 baseline:
  .venv/bin/python arm_interf.py            -> arm_interf.txt
Exit 1 if the module under test has any interference with the arm."""
import os, subprocess, sys
import numpy as np
import manifold3d as m3d

H = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(H))


def run_one(cyc):
    os.environ["RB_CYC"] = cyc
    sys.path.insert(0, os.path.join(ROOT, "rebuild", "assembly"))
    import export_assembly_rb as EA
    parts = EA.build_parts()
    man = lambda m: m3d.Manifold(m3d.Mesh(vert_properties=np.asarray(m.vertices, np.float32), tri_verts=np.asarray(m.faces, np.uint32)))
    cy = [(n, m) for n, g, m in parts if n.startswith(("cy2_", "cy3_"))]
    arm = [(n, m) for n, g, m in parts if not n.startswith(("cy2_", "cy3_"))]
    hits, npair = [], 0
    for a, ma in cy:
        A = ma.bounds
        Ma = None
        for b, mb in arm:
            B = mb.bounds
            if (A[1] < B[0]).any() or (B[1] < A[0]).any():
                continue
            npair += 1
            Ma = Ma or man(ma)
            v = (Ma ^ man(mb)).volume()
            if v > 0.5:
                hits.append((a, b, v))
    return len(cy), len(arm), npair, hits


if __name__ == "__main__":
    if len(sys.argv) > 1:                       # child: one module dir
        nc, na, npair, hits = run_one(sys.argv[1])
        print("%s: %d module parts x %d arm parts, %d AABB-overlapping pairs" % (sys.argv[1], nc, na, npair))
        for a, b, v in hits:
            print("   %-22s x %-22s %8.2f mm3" % (a, b, v))
        print("   interference volume > 0.5 mm3: %d pairs" % len(hits))
        sys.exit(1 if hits else 0)
    lines, rc = [], 0
    for cyc in ("rebuild/cyclo5/out", "rebuild/cyclo6/out"):     # fresh interpreter each (module-level dirs)
        r = subprocess.run([sys.executable, __file__, cyc], capture_output=True, text=True)
        lines.append(r.stdout.strip() or r.stderr[-2000:])
        if cyc.endswith("cyclo6/out"):
            rc = r.returncode
    lines.append("ARM INTERF " + ("PASS (cyclo6: zero interference with the arm)" if rc == 0 else "FAIL"))
    open(os.path.join(H, "arm_interf.txt"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines))
    sys.exit(rc)
