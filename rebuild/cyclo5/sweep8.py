"""rebuild/cyclo5/sweep8.py - robust profile search: for each (E, tip
relief h, start fraction) report min lobe-contact SF over T in TS and
clearance in CLRS (t = 5.0 discs, N40 R23.5 RP1.5)."""
import sys, itertools, json
from multiprocessing import Pool
TS = (0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5)
CLRS = (0.01, 0.03, 0.05, 0.08)
def run(cfg):
    import ap, cyc, load_model as L
    E, h, fr, clr, T = cfg
    ap.GEAR[999] = dict(N=40, R=23.5, RP=1.5, E=E); ap.RATIO = 999; ap.CLR_TOOTH = clr; ap.TIP_RELIEF = (h, fr)
    mat = L.MATS["PETG-CF"]
    rows = L.sweep(T, mat, 5.0, None, 999, n_theta=13)
    pk = max(rows, key=lambda r: r["Fmax"])
    return cfg, mat[2] / (0.6 * pk["p0"])
if __name__ == "__main__":
    geos = [(E, h, fr) for E in (0.44, 0.46, 0.48) for h, fr in ((0.06, 0.6), (0.03, 0.5), (0.06, 0.45), (0.10, 0.45), (0.10, 0.6), (0.15, 0.5))]
    cfgs = [g + (c, T) for g in geos for c in CLRS for T in TS]
    with Pool(11) as p:
        res = dict(p.map(run, cfgs))
    out = []
    for g in geos:
        m = {c: min(res[g + (c, T)] for T in TS) for c in CLRS}
        out.append((g, m))
        print("E%.2f h%.2f fr%.2f  minSF(T<=3.5): clr.01 %.2f  .03 %.2f  .05 %.2f  .08 %.2f   | worst(.01-.05) %.2f" % (*g, m[0.01], m[0.03], m[0.05], m[0.08], min(m[0.01], m[0.03], m[0.05])))
    json.dump([[list(g), {str(k): v for k, v in m.items()}] for g, m in out], open("sweep8.json", "w"))
