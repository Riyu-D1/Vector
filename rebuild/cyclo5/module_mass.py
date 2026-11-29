"""rebuild/cyclo5/module_mass.py - real module mass (cyclo4 vs cyclo5).
Printed: PETG-CF 1.31 g/cc; housing at 0.80 effective fill (6 walls +
40 % gyroid on a 2-4 mm-walled part), every gear-train part 100 % (print
list).  Bought parts at datasheet / steel-volume masses (cited below)."""
import os, sys, trimesh
RHO = 1.31
FILL = {"housing": 0.80}
VENDOR_G = {  # g
    "motor Tarot 4008 330KV [S study]": 85.0,
    "6808-2RS [S SKF 61808-2RS1 0.031 kg]": 31.0,
    "2x 6702-2RS [S SKF 0.0036 kg]": 7.2,
    "685-2RS [S ~1.3 g]": 1.3,
    "magnet 6x2.5 N35": 0.5,
    "AS5600 board [U]": 1.5,
    "screws/inserts in module (~11 M3) [est]": 5.0,
    "phase leads + encoder lead in module [est]": 5.0,
}
def pins(geom):
    import math
    rp = 41 * math.pi * 1.5 ** 2 * (10 if geom == "cyclo4" else 12) * 7.85e-3
    op = 6 * math.pi * 1.5 ** 2 * (12 if geom == "cyclo4" else 14) * 7.85e-3
    dw = 3 * math.pi * 2.0 ** 2 * 8 * 7.85e-3
    return {"ring pins 41x d3": rp, "output pins 6x d3": op, "locating dowels 3x d4x8": dw}
def mass(d, geom):
    tot, pr = 0.0, {}
    for n in ("housing", "mag_puck", "hub", "disc1", "disc2", "carrier", "out_flange", "pin_ring", "front_ring"):
        v = trimesh.load_mesh(os.path.join(d, n + ".stl")).volume / 1000
        pr[n] = v * RHO * FILL.get(n, 1.0)
    vend = dict(VENDOR_G); vend.update(pins(geom))
    return pr, vend, sum(pr.values()) + sum(vend.values())
if __name__ == "__main__":
    H = os.path.dirname(os.path.abspath(__file__))
    for geom, d in (("cyclo4", os.path.join(H, "..", "..", "cyclo4", "out")), ("cyclo5", os.path.join(H, "out"))):
        pr, vend, tot = mass(d, geom)
        print("%s: printed %.1f g (%s)  bought %.1f g  TOTAL %.1f g" % (geom, sum(pr.values()), ", ".join("%s %.1f" % kv for kv in pr.items()), sum(vend.values()), tot))
