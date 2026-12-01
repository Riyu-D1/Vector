"""rebuild/cyclo5/sweep9.py - verify the sweep8 short-list at n_theta 25 on a
0.25 N.m torque grid: min lobe SF over 0.25..3.5 N.m per clearance."""
import json
from multiprocessing import Pool
TS = [0.25 * i for i in range(1, 15)]
CLRS = (0.01, 0.03, 0.05, 0.08)
GEOS = [(0.46, 0.06, 0.6), (0.46, 0.10, 0.6), (0.48, 0.03, 0.5), (0.46, 0.03, 0.5)]
def run(cfg):
    import ap, cyc, load_model as L
    E, h, fr, clr, T = cfg
    ap.GEAR[999] = dict(N=40, R=23.5, RP=1.5, E=E); ap.RATIO = 999; ap.CLR_TOOTH = clr; ap.TIP_RELIEF = (h, fr)
    mat = L.MATS["PETG-CF"]
    rows = L.sweep(T, mat, 5.0, None, 999, n_theta=25)
    pk = max(rows, key=lambda r: r["Fmax"])
    return cfg, mat[2] / (0.6 * pk["p0"]), min(r["n"] for r in rows)
if __name__ == "__main__":
    cfgs = [g + (c, T) for g in GEOS for c in CLRS for T in TS]
    with Pool(10) as p:
        res = {c: (s, n) for c, s, n in p.map(run, cfgs)}
    for g in GEOS:
        print("E%.2f h%.2f fr%.2f" % g)
        for c in CLRS:
            sf = [res[g + (c, T)][0] for T in TS]
            print("   clr %.2f min %.2f @T=%.2f | SF(T): %s" % (c, min(sf), TS[sf.index(min(sf))], " ".join("%.2f" % s for s in sf)))
    json.dump([[list(k), v[0], v[1]] for k, v in res.items()], open("sweep9.json", "w"))
