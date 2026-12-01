"""rebuild/cyclo6/module_mass.py - real module mass, cyclo5 vs cyclo6 (copy of
cyclo5/module_mass.py; pin lengths/diameters now read from each geometry's ap.py).
Printed: PETG-CF 1.31 g/cc; housing at 0.80 effective fill (6 walls +
40 % gyroid on a 2-4 mm-walled part), every gear-train part 100 % (print
list).  Bought parts at datasheet / steel-volume masses (cited below)."""
import importlib.util, math, os, sys, trimesh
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
H = os.path.dirname(os.path.abspath(__file__))


def ap_of(d):
    s = importlib.util.spec_from_file_location("ap_" + os.path.basename(d), os.path.join(d, "ap.py"))
    m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


def pins(ap):
    g = ap.GEAR[ap.RATIO]
    lr = ap.Z_RINGPIN[1] - ap.Z_RINGPIN[0]; lo = ap.Z_OUTPIN[1] - ap.Z_OUTPIN[0]
    rp = (g["N"] + 1) * math.pi * g["RP"] ** 2 * lr * 7.85e-3
    op = ap.OUT_PIN_N * math.pi * (ap.OUT_PIN_D / 2) ** 2 * lo * 7.85e-3
    dw = 3 * math.pi * 2.0 ** 2 * 8 * 7.85e-3
    return {"ring pins %dx d%.1fx%.0f" % (g["N"] + 1, 2 * g["RP"], lr): rp,
            "output pins %dx d%.1fx%.0f" % (ap.OUT_PIN_N, ap.OUT_PIN_D, lo): op, "locating dowels 3x d4x8": dw}


def mass(d):
    ap = ap_of(d)
    tot, pr = 0.0, {}
    for n in ("housing", "mag_puck", "hub", "disc1", "disc2", "carrier", "out_flange", "pin_ring", "front_ring"):
        v = trimesh.load_mesh(os.path.join(d, "out", n + ".stl")).volume / 1000
        pr[n] = v * RHO * FILL.get(n, 1.0)
    vend = dict(VENDOR_G); vend.update(pins(ap))
    return pr, vend, sum(pr.values()) + sum(vend.values())


if __name__ == "__main__":
    for geom, d in (("cyclo5", os.path.join(H, "..", "cyclo5")), ("cyclo6", H)):
        pr, vend, tot = mass(d)
        print("%s: printed %.1f g (%s)  bought %.1f g (%s)  TOTAL %.1f g"
              % (geom, sum(pr.values()), ", ".join("%s %.1f" % kv for kv in pr.items()), sum(vend.values()),
                 ", ".join("%s %.1f" % kv for kv in vend.items() if kv[0].startswith(("ring", "output"))), tot))
