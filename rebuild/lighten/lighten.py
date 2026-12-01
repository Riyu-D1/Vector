"""rebuild/lighten/lighten.py - Stage C scripted mass reduction of the main
links (parts with SF >= 2.75 in REPORT_REBUILD sec. 8 / REPORT_FIXES).

Every part here is a flat plate printed flat (layer axis = arm Y,
final/PRINT_LIST.md + rebuild/PRINT_LIST_REBUILD.md).  The tool cuts
THROUGH-pockets along Y only, so every new wall is vertical in the print
orientation (no new overhangs, no new supports):

  1. F  = the part's section at mid-plate (x-z), from the STEP solid.
  2. P0 = F's outer outline shrunk by `edge` (rim width).
  3. minus keep-out discs around every hole: fastener holes (d < 8 mm)
     r_hole + `boss`, large bores/seats r_hole + `bore`, plus any extra
     keep-out discs/strips (`keep`: collars, ring grips, ribs).
  4. morphological opening by `fillet` (rounds every pocket corner to
     >= fillet radius, drops slivers), pockets < `min_area` dropped.
  5. pockets extruded through the full Y extent and subtracted.

Checks (lighten_checks.txt): watertight, volume/mass saved, every original
hole present with its boss ring of material untouched (3-D, volume of the
part inside each boss cylinder unchanged), down-facing (overhang > 45 deg)
area unchanged for both "flat side down" choices, bbox unchanged (A1 bed).

Usage (.venv): python lighten.py [part[:variant] ...]   (default: VARIANTS)
Writes out/<part>.step/.stl (+ out/<part>_<variant>.* for alternates)."""
import json, math, os, sys
import numpy as np
from build123d import (import_step, export_step, export_stl, Plane, section, Polygon, extrude, Solid, Location, Pos)
import shapely
from shapely.geometry import Polygon as SPoly, Point, LineString, MultiPolygon
from shapely.ops import unary_union

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(HERE, "out")
RHO_EFF = 1.27e-3 * 0.6          # kg per cm3 x 1000: gravity_up1 convention (PETG 1.27 g/cc x 0.6 fill)

SRC = {"upper_out": "cad/arm2b/out/upper_out.step", "upper_back": "cad/arm2b/out/upper_back.step",
       "dogleg_l": "cad/arm2b/out/dogleg_l.step", "fore_r2": "cad/arm2b/out/fore_r2.step",
       "back_spacer_j2": "cad3/out/back_spacer_j2.step", "back_spacer_j3": "cad3/out/back_spacer_j3.step",
       "front_spacer_j3": "cad/arm2b/out/front_spacer_j3.step", "flange_j3": "cad3/out/flange_j3.step"}

J2, J3 = (-20.0, 143.5), (-20.0, 270.2)
# per-part pocket parameters (mm).  'keep': extra keep-outs, ('disc', x, z, r) or ('strip', x0, z0, x1, z1, w)
VARIANTS = {
    "dogleg_l": dict(edge=10.0, boss=10.0, bore=10.0, fillet=4.0, min_area=30.0, keep=[]),
    "fore_r2": dict(edge=5.0, boss=4.0, bore=4.0, fillet=3.0, min_area=30.0, keep=[]),
}
# TRIED AND REJECTED (rebuild/mainfea/res_up_upper_out_*): upper_out/upper_back
# slot widening (plate layer yband, r33 collar keep-outs, bore margin 0, rails
# edge=8/14/16.5 mm): comp SF 0.95/1.72/1.97 at cl 1.4 vs 3.25 original - the
# slot-end corner by the J3 collar governs.  dogleg_l edge5/boss4/bore4 (SF 1.46) and
# edge10/boss7/bore8 (env 2.85 but FULLCHECK direction 2.29 < 2.3) - adopted edge10/boss10/bore10.
# Not pocketed (reasons in REPORT_UPGRADE.md): back_spacer_j2/j3 (bolted clamp
# ring + 6803 seat: the only pocket region is the clamp face), front_spacer_j3 /
# flange_j3 (clamp discs on the J3 axis, 0.3 g available), dogleg_r (governing
# SF 2.75 coarse-only, ~2.6 fine), fore_l2 (2.47), link1 (3-D bracket on the
# yaw; its mass does not load J2/J3), base parts (static, keep the anti-tip mass),
# upper_out/upper_back (above).


def load(part):
    s = import_step(os.path.join(ROOT, SRC[part]))
    sols = s.solids()
    assert len(sols) == 1, (part, len(sols))
    return sols[0]


def face_poly(f, tol=0.02):
    """build123d planar face (normal Y) -> shapely polygon in (x, z)."""
    verts, tris = f.tessellate(tol, 0.1)
    pts = [(v.X, v.Z) for v in verts]
    return unary_union([SPoly([pts[a], pts[b], pts[c]]) for a, b, c in tris]).buffer(0)


def mid_section(sol, yband=None):
    """Material present at EVERY y of the plate layer (yband, default the
    whole part): a through-pocket there removes plate only."""
    bb = sol.bounding_box()
    y0, y1 = yband or (bb.min.Y, bb.max.Y)
    ys = np.linspace(y0 + 0.25, y1 - 0.25, 7)
    best = None
    for y in ys:                         # the plate layer = the section present at every y (intersection)
        fs = section(sol, Plane(origin=(0, float(y), 0), z_dir=(0, 1, 0))).faces()
        p = unary_union([face_poly(f) for f in fs])
        best = p if best is None else best.intersection(p)
    return best.buffer(0), (bb.min.Y, bb.max.Y)


def hole_polys(poly):
    geoms = poly.geoms if isinstance(poly, MultiPolygon) else [poly]
    return [SPoly(r) for g in geoms for r in g.interiors]


def holes_of(poly):
    """(x, z, d_equiv, circular?) per hole of the section."""
    out = []
    for h in hole_polys(poly):
        c = h.centroid
        d = 2.0 * math.sqrt(h.area / math.pi)
        b = h.bounds
        circ = abs((b[2] - b[0]) - (b[3] - b[1])) < 0.05 * max(b[2] - b[0], 1e-9)
        out.append((c.x, c.y, d, bool(circ)))
    return out


def pockets(part, prm):
    sol = load(part)
    F, yr = mid_section(sol, prm.get("yband"))
    yr = (sol.bounding_box().min.Y, sol.bounding_box().max.Y)
    outer = unary_union([SPoly(g.exterior) for g in (F.geoms if hasattr(F, "geoms") else [F])])
    P = outer.buffer(-prm["edge"], join_style=1)           # rim on the outer outline only
    keep = []
    for h, (x, z, d, circ) in zip(hole_polys(F), holes_of(F)):
        m = prm["boss"] if (d < 8.0 and circ) else prm["bore"]
        if m > 0:                     # margin 0: the pocket may absorb the hole (widen a slot)
            keep.append(h.buffer(m + 0.15, join_style=1))   # +0.15: polygonised arcs stay outside the true boss circle
    for k in prm.get("keep", []):
        if k[0] == "disc":
            keep.append(Point(k[1], k[2]).buffer(k[3]))
        else:
            keep.append(LineString([(k[1], k[2]), (k[3], k[4])]).buffer(k[5] / 2))
    if keep:
        P = P.difference(unary_union(keep))
    r = prm["fillet"]
    P = P.buffer(-r, join_style=1).buffer(r, join_style=1)
    geoms = [g for g in (P.geoms if hasattr(P, "geoms") else [P]) if g.area >= prm["min_area"]]
    return sol, F, yr, [g.simplify(0.02) for g in geoms]


def cut(sol, yr, polys):
    y0, y1 = yr[0] - 1.0, yr[1] + 1.0
    pl = Plane(origin=(0, y1, 0), x_dir=(1, 0, 0), z_dir=(0, -1, 0))     # local (u, v) -> world (u, ., v)
    out = sol
    for g in polys:
        g = shapely.geometry.polygon.orient(g, 1.0)          # CCW -> face normal = plane z (-Y)
        pts = [(x, z) for x, z in list(g.exterior.coords)[:-1]]
        f = Polygon(*pts, align=None)
        prism = extrude(pl * f, amount=y1 - y0)
        assert prism.bounding_box().min.Y < y0 + 0.01, "pocket prism extruded the wrong way"
        out = out - prism
    sols = out.solids()
    assert len(sols) == 1, "pocketing split the part"
    return sols[0]


def build(part, name=None, prm=None):
    prm = prm or VARIANTS[part]
    sol, F, yr, polys = pockets(part, prm)
    new = cut(sol, yr, polys)
    name = name or part
    os.makedirs(OUT, exist_ok=True)
    export_step(new, os.path.join(OUT, name + ".step"))
    export_stl(new, os.path.join(OUT, name + ".stl"), tolerance=0.02, angular_tolerance=0.2)
    v0, v1 = sol.volume / 1000.0, new.volume / 1000.0
    c0, c1 = sol.center(), new.center()
    rec = dict(part=part, name=name, params=prm, n_pockets=len(polys), pocket_area_mm2=sum(g.area for g in polys),
               vol0_cc=v0, vol1_cc=v1, saved_cc=v0 - v1, mass0_g=v0 * RHO_EFF * 1000, mass1_g=v1 * RHO_EFF * 1000,
               saved_g=(v0 - v1) * RHO_EFF * 1000, centroid0=[c0.X, c0.Y, c0.Z], centroid1=[c1.X, c1.Y, c1.Z],
               holes=holes_of(F), section_wkt=F.wkt, pockets_wkt=[g.wkt for g in polys])
    json.dump(rec, open(os.path.join(OUT, name + ".json"), "w"), indent=1)
    print("%-16s %-22s pockets %2d  vol %.2f -> %.2f cc  (-%.2f cc, -%.1f g eff)" % (part, name, len(polys), v0, v1, v0 - v1, rec["saved_g"]))
    return rec


if __name__ == "__main__":
    args = sys.argv[1:] or list(VARIANTS)
    for a in args:
        part, _, var = a.partition(":")
        prm = dict(VARIANTS[part])
        name = part
        if var:                                  # e.g. upper_out:edge=8,boss=5
            for kv in var.split(","):
                k, v = kv.split("=")
                prm[k] = float(v)
            name = part + "_" + var.replace("=", "").replace(",", "_").replace(".", "p")
        build(part, name, prm)
