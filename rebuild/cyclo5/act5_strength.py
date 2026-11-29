"""rebuild/cyclo5/act5_strength.py - strength of the REBUILD cycloid module
(and, with --geom cyclo4, the D4 baseline) at the rebuild design torques.

For each effective flank clearance:
  * ring-pin lobe contact (load_model.py Hertz/Blanche-Yang solve, n_theta)
    -> SF vs the 50 MPa [U] PETG-CF contact allowable (0.6 p0 convention)
  * SF-2 bisection torque T_SF2 (largest output torque with SF >= 2)
  * eccentric-bearing (6702) radial load = |ring-pin net + output-pin net|
    per disc, max over the crank rev -> static SF vs C0 = 0.29 kN
    (SKF W 61702-2RS1 stainless, the lowest published C0 for 15x21x4)
  * output-pin bearing pressure in the printed disc (load_model)
Usage: python act5_strength.py [--geom cyclo4] [--T 3.1] [--ntheta 25]
"""
import argparse, math, os, sys, json
from multiprocessing import Pool
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
C0_6702 = 290.0


def setup(geom):
    if geom == "cyclo4":
        sys.path.insert(0, os.path.join(HERE, "..", "..", "cyclo4"))
    else:
        sys.path.insert(0, HERE)
    import ap, cyc, load_model as L
    return ap, cyc, L


def tdisc(geom):
    ap, _, _ = setup(geom)
    return ap.Z_DISC1[1] - ap.Z_DISC1[0]


def sf_at(args):
    geom, clr, T, nth = args
    ap, cyc, L = setup(geom)
    ap.CLR_TOOTH = clr
    mat = L.MATS["PETG-CF"]
    t = ap.Z_DISC1[1] - ap.Z_DISC1[0]
    rows = L.sweep(T, mat, t, None, None, n_theta=nth)
    pk = max(rows, key=lambda r: r["Fmax"])
    return mat[2] / (0.6 * pk["p0"]), pk


def brg(args):
    geom, clr, T, nth = args
    ap, cyc, L = setup(geom)
    ap.CLR_TOOTH = clr
    mat = L.MATS["PETG-CF"]
    t = ap.Z_DISC1[1] - ap.Z_DISC1[0]
    N, NP, R, RP, E = cyc.gear()
    worst, pb = 0.0, 0.0
    for i in range(nth):
        th = 2 * math.pi * i / nth
        r = L.ring_pass(T, th, False, t, mat)
        Fr = (r["F"][:, None] * r["st"]["u"]).sum(0)
        op = L.solve_outpins(T, th, False, t, mat[0], mat[1])
        # out-pin forces act on the disc along the eccentricity line
        # (uh = +x in the disc frame rotated by the crank angle th)
        ue = np.array([math.cos(th), math.sin(th)])
        Fo = -op["F"].sum() * ue
        worst = max(worst, float(np.hypot(*(Fr + Fo))), float(np.hypot(*Fr)) + float(op["F"].sum()) * 0.0)
        pb = max(pb, float(op["p"].max()))
    return worst, pb


def bisect(geom, clr, nth, lo=1.0, hi=8.0):
    for _ in range(9):
        mid = 0.5 * (lo + hi)
        sf, _ = sf_at((geom, clr, mid, nth))
        lo, hi = (mid, hi) if sf >= 2.0 else (lo, mid)
    return lo


def one(args):
    geom, clr, T, nth = args
    sf, pk = sf_at(args)
    fb, pb = brg(args)
    t2 = bisect(geom, clr, max(9, nth // 2))
    return dict(clr=clr, T=T, sf=sf, p0=pk["p0"], F=pk["Fmax"], rho=pk["rho"], n_med=sorted(int(r["n"]) for r in [pk])[0],
                T_sf2=t2, F_ecc=fb, sf_6702=C0_6702 / fb, p_outpin=pb)


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--geom", default="cyclo5")
    a.add_argument("--T", type=float, default=3.1)
    a.add_argument("--ntheta", type=int, default=25)
    a.add_argument("--clr", default="0.01,0.03,0.05,0.08")
    a.add_argument("--json")
    o = a.parse_args()
    clrs = [float(c) for c in o.clr.split(",")]
    with Pool(len(clrs)) as p:
        res = p.map(one, [(o.geom, c, o.T, o.ntheta) for c in clrs])
    print("geometry %s  disc t %.2f  T %.2f N.m  n_theta %d" % (o.geom, tdisc(o.geom), o.T, o.ntheta))
    print("%5s %6s %6s %6s %6s %8s %8s %8s %8s" % ("clr", "SF", "p0", "Fmax", "rho", "T_SF2", "F_6702", "SF_C0", "p_opin"))
    for r in res:
        print("%5.2f %6.2f %6.1f %6.1f %6.1f %8.2f %8.1f %8.2f %8.2f" % (r["clr"], r["sf"], r["p0"], r["F"], r["rho"], r["T_sf2"], r["F_ecc"], r["sf_6702"], r["p_outpin"]))
    if o.json:
        json.dump(res, open(o.json, "w"), indent=1)
