"""rebuild/cyclo5/sf_curve.py - lobe-contact stress SF vs output torque,
per effective clearance (load_model.py physics).  SF = 50/(0.6 p0).
Contact geometry shifts with load, so SF(T) is not monotonic: the design
check is min SF over the whole 0..T_design range, and the load factor to
first yield T(SF=1)/T_design."""
import sys, os, json
from multiprocessing import Pool
from act5_strength import sf_at
TS = [0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 5.0, 6.0, 7.0]
def job(a):
    geom, clr, T = a
    sf, pk = sf_at((geom, clr, T, 17))
    return geom, clr, T, sf, pk["p0"], pk["rho"]
if __name__ == "__main__":
    geoms = sys.argv[1].split(",") if len(sys.argv) > 1 else ["cyclo5", "cyclo4"]
    out = []
    for g in geoms:
        with Pool(4) as p:
            out += p.map(job, [(g, c, T) for c in (0.01, 0.03, 0.05, 0.08) for T in TS])
    json.dump(out, open("sf_curve.json", "w"), indent=0)
    for g in geoms:
        print("== %s  SF(T) rows=clr, cols T=%s" % (g, TS))
        for c in (0.01, 0.03, 0.05, 0.08):
            r = [o for o in out if o[0] == g and o[1] == c]
            print("clr %.2f " % c + " ".join("%5.2f" % o[3] for o in r) + "   rho@max: " + " ".join("%.1f" % o[5] for o in r))
