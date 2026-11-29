import sys
from multiprocessing import Pool
def run(cfg):
    import ap, cyc, load_model as L
    N, R, RP, E, t, clr, T, h, fr = cfg
    ap.GEAR[999] = dict(N=N, R=R, RP=RP, E=E); ap.RATIO = 999; ap.CLR_TOOTH = clr; ap.TIP_RELIEF = (h, fr)
    mat = L.MATS["PETG-CF"]
    rows = L.sweep(T, mat, t, None, 999, n_theta=int(sys.argv[2]) if len(sys.argv) > 2 else 13)
    pk = max(rows, key=lambda r: r["Fmax"])
    return cfg, dict(sf=mat[2] / (0.6 * pk["p0"]), F=pk["Fmax"], p0=pk["p0"], n=min(r["n"] for r in rows), rho=pk["rho"])
if __name__ == "__main__":
    T = float(sys.argv[1]); cfgs = []
    for R, E in ((23.5, 0.44), (23.5, 0.46), (25.5, 0.52), (27.0, 0.55)):
        for h, fr in ((0.0, 0.7), (0.06, 0.6), (0.12, 0.6), (0.2, 0.5)):
            for clr in (0.03, 0.05, 0.08):
                cfgs.append((40, R, 1.5, E, 6.0, clr, T, h, fr))
    with Pool(11) as p:
        res = p.map(run, cfgs)
    for cfg, r in res:
        print("R%.1f E%.2f clr%.2f relief h%.2f fr%.1f -> SF %.2f F %.0f p0 %.0f n %d rho %.1f" % (cfg[1], cfg[3], cfg[5], cfg[7], cfg[8], r["sf"], r["F"], r["p0"], r["n"], r["rho"]))
