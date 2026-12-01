"""rebuild/cyclo5/sweep_geom.py - geometry sweep of the printed cycloid
(ring-pin contact only, load_model.py physics unchanged) at several
effective flank clearances.  Output: SF (allow 50 MPa vs 0.6 p0) at T."""
import sys, math, itertools, json
from multiprocessing import Pool
import numpy as np

def run(cfg):
    import ap, cyc, load_model as L
    N, R, RP, E, t, clr, T = cfg
    ap.GEAR[999] = dict(N=N, R=R, RP=RP, E=E); ap.RATIO = 999
    ap.CLR_TOOTH = clr
    try:
        c = cyc.checks(999)
        if c["k1"] >= 0.95 or c["gap"] < 0.3 or c["rho_min"] <= RP + clr:
            return cfg, None
        mat = L.MATS["PETG-CF"]
        rows = L.sweep(T, mat, t, None, 999, n_theta=9)
        pk = max(rows, key=lambda r: r["Fmax"])
        sf = mat[2] / (0.6 * pk["p0"])
        return cfg, dict(sf=sf, F=pk["Fmax"], p0=pk["p0"], n=min(r["n"] for r in rows), rho=pk["rho"], k1=c["k1"], gap=c["gap"])
    except Exception as e:
        return cfg, dict(err=str(e))

if __name__ == "__main__":
    T = float(sys.argv[1]) if len(sys.argv) > 1 else 3.3
    cfgs = []
    for (N, R, RP) in [(40, 23.5, 1.5), (30, 23.5, 2.0), (35, 23.5, 1.5), (30, 23.5, 1.5)]:
        for E in (0.42, 0.55, 0.7, 0.85):
            for t in (4.25, 6.0):
                for clr in (0.03, 0.05):
                    cfgs.append((N, R, RP, E, t, clr, T))
    with Pool(11) as p:
        res = p.map(run, cfgs)
    for cfg, r in res:
        if r is None: print(cfg, "geometry gate fail"); continue
        if "err" in r: print(cfg, "ERR", r["err"]); continue
        print("N%d R%.1f RP%.2f E%.2f t%.2f clr%.2f T%.1f -> SF %.2f F %.0f p0 %.0f n %d rho %.1f K1 %.2f gap %.2f" % (*cfg, r["sf"], r["F"], r["p0"], r["n"], r["rho"], r["k1"], r["gap"]))
