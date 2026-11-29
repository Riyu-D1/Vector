"""rebuild/wrist/fea/depth_scan.py - [FIX3] interior stress vs depth below the
surface at the w_link4 rib-end hot spot (REPORT_REBUILD 11.3 acceptance:
"converged interior value <= 6.25 MPa at 0.5 mm depth").

For every filtered (non patch-adjacent) frd node within RHO mm horizontally
of the hot spot, compute the distance to the part surface (trimesh closest
point on the STL) and tabulate layer-normal sig_n / in-layer VM / interlayer
tau vs depth.  Reports max sig_n among nodes at depth >= 0.5 mm and the full
depth profile.

Run: python3 depth_scan.py <part>.frd <part>.inp <axis> <part.stl> [hx hy hz]
"""
import math, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from frd2vtu import read_frd, vonmises  # noqa
from analyze_r3 import read_nsets, layer_split, AX  # noqa


def main(frd, inp, laxis, stl, hot=None):
    import trimesh
    nodes, elems, steps = read_frd(frd)
    ns = read_nsets(inp)
    nfix = ns.get("NFIX", set())
    nload = set()
    for k, v in ns.items():
        if k.startswith("NLOAD"):
            nload |= v
    constrained = nfix | nload
    tainted = set(constrained)
    for e in elems:
        if any(n in constrained for n in e):
            tainted.update(e)
    a = AX[laxis]
    TAU_IDX = {0: (3, 5), 1: (3, 4), 2: (4, 5)}
    ta, tb = TAU_IDX[a]
    m = trimesh.load_mesh(stl, force="mesh")
    byname = {}
    for s in steps:
        byname.setdefault(s["name"], []).append(s["data"])
    disp = byname.get("DISP", [])[0]
    stress = byname["STRESS"][0]
    if hot is None:
        # hot spot = node of max tensile sig_n (same scan as sigscan)
        best, hs = -1e9, None
        for n, s in stress.items():
            if n in tainted:
                continue
            sn, vi = layer_split(s[:6], laxis)
            if sn > best:
                best, hs = sn, n
        hot = nodes[hs]
        print("hot node n%d %s sig_n %.2f" % (hs, tuple(round(c, 2) for c in hot), best))
    hot = np.array(hot, dtype=float)
    rows = []
    pts, meta = [], []
    for n, s in stress.items():
        if n in tainted:
            continue
        p = np.array(nodes[n], dtype=float)
        if np.linalg.norm(p - hot) > 6.0:
            continue
        s6 = s[:6]
        sn, vi = layer_split(s6, laxis)
        tsh = math.sqrt(s6[ta] ** 2 + s6[tb] ** 2)
        pts.append(p)
        meta.append((n, sn, vi, tsh, vonmises(s6)))
    pts = np.array(pts)
    # distance to nearest surface point = depth below the surface (nodes are inside)
    _, dists, _ = trimesh.proximity.closest_point(m, pts)
    print("%s axis=%s hot %s : %d nodes within 6 mm" % (os.path.basename(frd), laxis, tuple(round(c, 1) for c in hot), len(pts)))
    rows = sorted(zip(dists, meta), key=lambda r: r[0])
    print("  depth(mm)  sig_n    VMin    tau   node")
    for d, (n, sn, vi, tsh, vm) in rows[:6]:
        print("   %.3f    %+.2f  %6.2f  %5.2f  n%d (surface-most)" % (d, sn, vi, tsh, n))
    deep = [(d, mt) for d, mt in rows if d >= 0.45]
    if deep:
        dd, (n, sn, vi, tsh, vm) = max(deep, key=lambda r: r[1][1])
        print("  max tensile sig_n at depth>=0.45mm: %+.2f MPa @depth %.3f n%d %s (VMin %.2f tau %.2f)"
              % (sn, dd, n, tuple(round(c, 1) for c in nodes[n]), vi, tsh))
    deep5 = [(d, mt) for d, mt in rows if d >= 0.5]
    if deep5:
        dd, (n, sn, vi, tsh, vm) = max(deep5, key=lambda r: r[1][1])
        print("  max tensile sig_n at depth>=0.50mm: %+.2f MPa @depth %.3f n%d %s"
              % (sn, dd, n, tuple(round(c, 1) for c in nodes[n])))
        dd, (n, sn, vi, tsh, vm) = max(deep5, key=lambda r: r[1][2])
        print("  max VMin at depth>=0.50mm: %.2f MPa @depth %.3f n%d %s (sig_n %+.2f tau %.2f)"
              % (vi, dd, n, tuple(round(c, 1) for c in nodes[n]), sn, tsh))
    vmbins = {}
    for d, mt in rows:
        b = round(math.floor(d / 0.25) * 0.25, 2)
        vmbins.setdefault(b, []).append(mt[2])
    print("  VMin depth profile (bin max, count):")
    for b in sorted(vmbins):
        v = vmbins[b]
        print("   %.2f-%.2f mm: maxVMin %.2f n=%d" % (b, b + 0.25, max(v), len(v)))
    # depth profile: max sig_n per 0.25 mm bin
    bins = {}
    for d, mt in rows:
        b = round(math.floor(d / 0.25) * 0.25, 2)
        bins.setdefault(b, []).append(mt[1])
    print("  depth profile (bin: max/mean sig_n, count):")
    for b in sorted(bins):
        v = bins[b]
        print("   %.2f-%.2f mm: max %+.2f mean %+.2f n=%d" % (b, b + 0.25, max(v), sum(v) / len(v), len(v)))


if __name__ == "__main__":
    hot = tuple(float(x) for x in sys.argv[5:8]) if len(sys.argv) > 5 else None
    main(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], hot)
