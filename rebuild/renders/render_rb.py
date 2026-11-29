"""rebuild/renders/render_rb.py - regenerate the rebuild renders with pyvista.

Reads the per-group STLs + colors that export_assembly_rb.py writes to
renders/_tmp/list.txt (frame/servo/metal/cyc_print/cyc_metal) and renders the
three arm views (front / side / frontiso) + the two wrist views (side /
frontiso, from rebuild/wrist/out/wrist_rb_asm.step tessellated the same way).
Off-screen, 1200x750, matching the committed image sizes.

Run: ../../.venv/bin/python render_rb.py
"""
import os, sys
import pyvista as pv
import trimesh

HERE = os.path.dirname(os.path.abspath(__file__))
TMP = os.path.join(HERE, "_tmp")
pv.OFF_SCREEN = True


def load_groups():
    out = []
    for ln in open(os.path.join(TMP, "list.txt")):
        p, r, g, b = ln.split()
        m = trimesh.load_mesh(p, force="mesh")
        out.append((m, (float(r), float(g), float(b))))
    return out


def mesh_pv(m):
    import numpy as np
    f = np.hstack([np.full((len(m.faces), 1), 3), m.faces]).astype("int64")
    return pv.PolyData(m.vertices, f.ravel())


def shot(groups, path, cpos):
    pl = pv.Plotter(off_screen=True, window_size=(1200, 750))
    pl.set_background((0.85, 0.85, 0.85))
    for m, rgb in groups:
        pl.add_mesh(mesh_pv(m), color=rgb, smooth_shading=True,
                    specular=0.2, specular_power=15)
    pl.camera_position = cpos
    pl.camera.zoom(1.0)
    pl.screenshot(path)
    pl.close()
    print("wrote", path)


def main():
    groups = load_groups()
    # bounds centre for targeting (assembly is in mm, home pose)
    import numpy as np
    pts = np.vstack([m.vertices for m, _ in groups])
    c = (pts.min(0) + pts.max(0)) / 2.0
    # views: front (+y looking -y), side (+x looking -x), front-iso
    arm = os.path.join(HERE, "arm_front.png")
    shot(groups, arm, [(c[0], c[1] - 700.0, c[2] + 90.0), tuple(c), (0, 0, 1)])
    arm = os.path.join(HERE, "arm_side.png")
    shot(groups, arm, [(c[0] + 700.0, c[1], c[2] + 60.0), tuple(c), (0, 0, 1)])
    arm = os.path.join(HERE, "arm_frontiso.png")
    shot(groups, arm, [(c[0] + 330.0, c[1] - 520.0, c[2] + 330.0), tuple(c), (0, 0, 1)])

    # wrist views: the posed wrist assembly STLs
    wdir = os.path.join(HERE, "..", "wrist", "out")
    wg = []
    grp_col = {"w_": (0.30, 0.31, 0.36), "finger": (0.30, 0.31, 0.36),
               "vendor_rack": (0.55, 0.56, 0.60), "vendor_gear": (0.55, 0.56, 0.60),
               "vendor_sts": (0.78, 0.38, 0.12), "wrist_pin": (0.55, 0.56, 0.60)}
    import math
    for f in sorted(os.listdir(wdir)):
        if not f.endswith(".stl") or f.startswith(("fix_", "stock_")):
            continue
        n = f[:-4]
        if n in ("wrist_rb_asm",):
            continue
        col = (0.30, 0.31, 0.36)
        for k, v in grp_col.items():
            if n.startswith(k):
                col = v
        wg.append((trimesh.load_mesh(os.path.join(wdir, f), force="mesh"), col))
    if wg:
        pts = np.vstack([m.vertices for m, _ in wg])
        cw = (pts.min(0) + pts.max(0)) / 2.0
        shot(wg, os.path.join(HERE, "wrist_side.png"),
             [(cw[0] + 260.0, cw[1], cw[2] + 20.0), tuple(cw), (0, 0, 1)])
        shot(wg, os.path.join(HERE, "wrist_frontiso.png"),
             [(cw[0] + 150.0, cw[1] - 190.0, cw[2] + 150.0), tuple(cw), (0, 0, 1)])


if __name__ == "__main__":
    main()
