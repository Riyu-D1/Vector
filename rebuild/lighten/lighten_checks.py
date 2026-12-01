"""rebuild/lighten/lighten_checks.py - Stage C geometry gates for every
out/<part>.step from lighten.py:
  * single solid, STL watertight, bbox unchanged (A1 bed 256 mm)
  * every original fastener hole (circular, d < 8) still there with its boss
    ring untouched: volume of the part inside the cylinder r_hole + boss
    (through Y) identical before/after (|dV| < 0.01 mm3)
  * large bores / seats (d >= 8) untouched within r + 1.5 mm unless the part's
    variant absorbs them on purpose (bore margin 0: the R12 lightening slot)
  * no new supports in the print orientation (flat, layer axis Y): the
    down-facing area steeper than 45 deg is unchanged for BOTH flat-side-down
    choices (|dA| < 1 mm2)
Writes lighten_checks.txt; exit 1 on any FAIL."""
import json, math, os, sys
import numpy as np, trimesh
from build123d import import_step, Solid, Plane
import lighten as LT

H = os.path.dirname(os.path.abspath(__file__))


def ycyl(x, z, r, y0, y1):
    return Solid.make_cylinder(r, y1 - y0, Plane(origin=(x, y0, z), z_dir=(0, 1, 0)))


def overhang(m, up):
    n = m.face_normals
    a = m.area_faces
    return float(a[(n @ (-np.asarray(up, float))) > math.cos(math.radians(45.0))].sum())


def main():
    lines, ok_all = [], True
    for part, prm in LT.VARIANTS.items():
        p = os.path.join(H, "out", part + ".step")
        if not os.path.exists(p):
            continue
        rec = json.load(open(os.path.join(H, "out", part + ".json")))
        old = LT.load(part)
        news = import_step(p).solids()
        new = news[0]
        bo, bn = old.bounding_box(), new.bounding_box()
        y0, y1 = bo.min.Y - 1, bo.max.Y + 1
        chk = []
        chk.append(("single solid", len(news) == 1, "%d" % len(news)))
        mo = trimesh.load_mesh(os.path.join(LT.ROOT, LT.SRC[part].replace(".step", ".stl")))
        mn = trimesh.load_mesh(os.path.join(H, "out", part + ".stl"))
        chk.append(("watertight", bool(mn.is_watertight), str(mn.is_watertight)))
        db = max(abs(a - b) for a, b in zip((bo.min.X, bo.max.X, bo.min.Y, bo.max.Y, bo.min.Z, bo.max.Z),
                                            (bn.min.X, bn.max.X, bn.min.Y, bn.max.Y, bn.min.Z, bn.max.Z)))
        ext = max(bn.max.X - bn.min.X, bn.max.Y - bn.min.Y, bn.max.Z - bn.min.Z)
        chk.append(("bbox unchanged, <= 256", db < 0.01 and ext <= 256.0, "dmax %.3f, max extent %.1f" % (db, ext)))
        worst, nb = 0.0, 0
        for (x, z, d, circ) in rec["holes"]:
            if d < 8.0 and circ:
                r = d / 2 + prm["boss"]
            elif prm["bore"] > 0 or circ:      # round bores/seats always; only the non-round slot may be absorbed
                r = d / 2 + 1.5
            else:
                continue
            c = ycyl(x, z, r, y0, y1)
            dv = abs((old & c).volume - (new & c).volume)
            worst = max(worst, dv); nb += 1
        chk.append(("fastener bosses / seats untouched (%d)" % nb, worst < 0.01, "max |dV| %.4f mm3" % worst))
        for up in ((0, 1, 0), (0, -1, 0)):
            a0, a1 = overhang(mo, up), overhang(mn, up)
            chk.append(("no new overhang, up=%s" % (up,), a1 - a0 < 1.0, "%.1f -> %.1f mm2" % (a0, a1)))
        lines.append("== %s  vol %.2f -> %.2f cc (-%.2f cc = -%.1f g at 0.762 g/cc), %d pockets"
                     % (part, rec["vol0_cc"], rec["vol1_cc"], rec["saved_cc"], rec["saved_g"], rec["n_pockets"]))
        for name, good, info in chk:
            ok_all &= bool(good)
            lines.append("   %-44s %s  (%s)" % (name, "PASS" if good else "FAIL", info))
    lines.append("LIGHTEN CHECKS " + ("PASS" if ok_all else "FAIL"))
    open(os.path.join(H, "lighten_checks.txt"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0 if ok_all else 1


if __name__ == "__main__":
    sys.exit(main())
