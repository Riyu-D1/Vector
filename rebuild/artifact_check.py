"""rebuild/artifact_check.py - [UPGRADE] release artifact gate (writes
artifact_check_upgrade.txt): every printed part of the current build (cyclo6
modules, Stage C lightened links, 5 mm fore plates, rebuild wrist) has a
watertight STL and a STEP; BOM rows + all-in total; assembly + renders exist.
Run with .venv python (trimesh)."""
import csv, os, sys
import trimesh
H = os.path.dirname(os.path.abspath(__file__))
R = os.path.dirname(H)
LIGHT = os.path.join(H, "lighten", "out")
PARTS = [(n, os.path.join(H, "cyclo6", "out")) for n in
         ("housing", "disc1", "disc2", "hub", "carrier", "out_flange", "pin_ring", "front_ring", "mag_puck")]
for n in ("fore_l2", "fore_r2", "dogleg_l", "upper_out", "upper_back"):
    PARTS.append((n, LIGHT if os.path.exists(os.path.join(LIGHT, n + ".stl")) else os.path.join(R, "cad", "arm2b", "out")))
PARTS += [(n, os.path.join(H, "wrist", "out")) for n in
          ("w_link4", "w_grip_frame", "w_link5_plate", "w_link5_cage", "w_j4_cradle")]
ok, lines = True, ["ARTIFACT CHECK (UPGRADE)"]
for n, d in PARTS:
    stl, step = os.path.join(d, n + ".stl"), os.path.join(d, n + ".step")
    m = trimesh.load_mesh(stl, force="mesh") if os.path.exists(stl) else None
    wt = bool(m is not None and m.is_watertight); st = os.path.exists(step)
    ext = max(m.bounds[1] - m.bounds[0]) if m is not None else 0.0
    ok &= wt and st and ext <= 256.0
    lines.append("%-14s %-24s stl_watertight=%s step=%s vol=%.3f cc max_extent=%.1f mm" % (
        n, os.path.relpath(d, R), wt, st, (m.volume / 1000 if m is not None else 0), ext))
lines.append("printed-part STL/STEP present, watertight, <= 256 mm (A1): %s" % ok)
rows = list(csv.reader(open(os.path.join(H, "BOM_REBUILD_GBP.csv"))))[1:]
tot = sum(float(r[6]) for r in rows if len(r) > 6 and r[6].replace(".", "", 1).isdigit())
lines.append("BOM rows %d all-in GBP %.2f" % (len(rows), tot))
for p in ("assembly/out/assembly.stl", "assembly/out/assembly.step.gz", "renders/arm_front.png", "renders/arm_side.png",
          "renders/arm_frontiso.png", "renders/wrist_side.png", "renders/wrist_frontiso.png", "renders/sim_coordinated_frames.png"):
    e = os.path.exists(os.path.join(H, p)); ok &= e
    lines.append("rebuild/%s exists %s size %d" % (p, e, os.path.getsize(os.path.join(H, p)) if e else 0))
lines.append("ARTIFACT CHECK " + ("PASS" if ok else "FAIL"))
open(os.path.join(H, "artifact_check_upgrade.txt"), "w").write("\n".join(lines) + "\n")
print("\n".join(lines)); sys.exit(0 if ok else 1)
