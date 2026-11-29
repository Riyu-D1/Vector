import sys
from multiprocessing import Pool
from sweep5 import run
if __name__ == "__main__":
    T = float(sys.argv[1]); cfgs = []
    for E in (0.44, 0.46):
        for t in (5.0, 5.5, 6.0):
            for h, fr in ((0.06, 0.6), (0.08, 0.6)):
                for clr in (0.01, 0.03, 0.05, 0.08):
                    cfgs.append((40, 23.5, 1.5, E, t, clr, T, h, fr))
    with Pool(11) as p:
        res = p.map(run, cfgs)
    for cfg, r in res:
        print("E%.2f t%.1f clr%.2f relief h%.2f -> SF %.2f F %.0f p0 %.0f n %d rho %.1f" % (cfg[3], cfg[4], cfg[5], cfg[7], r["sf"], r["F"], r["p0"], r["n"], r["rho"]))
